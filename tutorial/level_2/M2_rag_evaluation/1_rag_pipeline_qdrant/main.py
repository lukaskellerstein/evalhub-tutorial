"""L2-M2.1 -- RAG Pipeline with Qdrant and Langchain

Builds a retrieval-augmented generation pipeline using Langchain, Qdrant
(in-memory), and a local LLM via LMStudio. Creates an evaluation dataset
of questions, retrieved contexts, generated answers, and ground truths
for use in the next lesson (RAGAS evaluation).
"""

import json
import sys
from pathlib import Path

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.chat_models import ChatOpenAI
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

MODEL_URL = "http://localhost:1234/v1"
MODEL_NAME = "gemma-4-e4b"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
COLLECTION_NAME = "evalhub_docs"
DATASET_PATH = Path(__file__).parent / "eval_dataset.json"


def print_header(title: str) -> None:
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)


def create_knowledge_base() -> list[Document]:
    """Create a small knowledge base about EvalHub features."""
    texts = [
        "EvalHub is a framework-agnostic evaluation orchestration layer for AI models. "
        "It coordinates multiple evaluation frameworks including lm-evaluation-harness, "
        "Garak, GuideLLM, and LightEval to provide comprehensive model assessment.",

        "EvalHub uses a two-layer Kubernetes control plane. Layer 1 manages the evaluation "
        "lifecycle including creation, scheduling, and tracking. Layer 2 uses Kubernetes "
        "to manage pod execution, resource allocation, and cleanup.",

        "Evaluation collections in EvalHub are named, versioned evaluation specifications. "
        "They define which benchmarks to run, weights for aggregate scoring, and pass/fail "
        "thresholds for automated quality gates.",

        "The BYOF (Bring Your Own Framework) feature allows extending EvalHub with custom "
        "evaluation adapters. You implement the FrameworkAdapter abstract base class and "
        "its run_benchmark_job method to create a custom provider.",

        "EvalHub tracks all evaluation results through MLflow integration. Results include "
        "scores, metrics, and artifacts from each evaluation run, providing full experiment "
        "tracking and historical comparison.",

        "Kueue integration in EvalHub enables GPU-aware workload scheduling. It manages fair "
        "sharing of GPU resources across evaluation jobs, ensuring efficient utilization of "
        "expensive compute resources.",

        "EvalHub supports quality gates through evaluation collections. Each benchmark can "
        "have individual pass criteria, and the collection has an overall threshold. Gate "
        "results are pass, fail, or warning.",

        "The EvalHub CLI provides commands for managing evaluations. Key commands include "
        "evalhub health for checking server status, evalhub eval run for submitting jobs, "
        "and evalhub collections list for viewing available collections.",

        "Protected model servers in EvalHub are accessed through Authorino integration or "
        "API keys stored in Kubernetes Secrets. This supports evaluation of production "
        "models behind authentication without exposing credentials.",

        "EvalHub produces OCI artifacts for every evaluation run, creating an immutable "
        "audit trail. These artifacts are stored in an OCI-compatible registry and can be "
        "used for compliance, reproducibility, and historical analysis.",
    ]
    return [Document(page_content=t, metadata={"source": f"doc_{i}"})
            for i, t in enumerate(texts)]


def get_eval_questions() -> list[dict[str, str]]:
    """Return evaluation questions with ground truth answers."""
    return [
        {
            "question": "What is EvalHub and what does it do?",
            "ground_truth": "EvalHub is a framework-agnostic evaluation orchestration "
                "layer for AI models that coordinates multiple evaluation frameworks "
                "including lm-evaluation-harness, Garak, GuideLLM, and LightEval.",
        },
        {
            "question": "How does EvalHub use Kubernetes?",
            "ground_truth": "EvalHub uses a two-layer Kubernetes control plane. Layer 1 "
                "manages evaluation lifecycle (creation, scheduling, tracking). Layer 2 "
                "uses Kubernetes for pod execution, resource allocation, and cleanup.",
        },
        {
            "question": "What are evaluation collections in EvalHub?",
            "ground_truth": "Evaluation collections are named, versioned evaluation "
                "specifications that define which benchmarks to run, weights for aggregate "
                "scoring, and pass/fail thresholds for automated quality gates.",
        },
        {
            "question": "How do you extend EvalHub with custom evaluations?",
            "ground_truth": "EvalHub supports BYOF (Bring Your Own Framework) which lets "
                "you implement the FrameworkAdapter abstract base class and its "
                "run_benchmark_job method to create custom evaluation providers.",
        },
        {
            "question": "How does EvalHub track evaluation results?",
            "ground_truth": "EvalHub tracks all evaluation results through MLflow "
                "integration, including scores, metrics, and artifacts from each run, "
                "providing full experiment tracking and historical comparison.",
        },
        {
            "question": "What is the purpose of quality gates in EvalHub?",
            "ground_truth": "Quality gates use evaluation collections with per-benchmark "
                "pass criteria and an overall threshold. Gate results are pass, fail, or "
                "warning, providing automated go/no-go decisions.",
        },
        {
            "question": "How does EvalHub handle GPU scheduling?",
            "ground_truth": "EvalHub integrates with Kueue for GPU-aware workload "
                "scheduling, managing fair sharing of GPU resources across evaluation "
                "jobs for efficient utilization.",
        },
        {
            "question": "How does EvalHub ensure evaluation reproducibility?",
            "ground_truth": "EvalHub produces OCI artifacts for every evaluation run, "
                "creating an immutable audit trail stored in an OCI-compatible registry "
                "for compliance, reproducibility, and historical analysis.",
        },
    ]


def check_lmstudio() -> bool:
    """Verify LMStudio is reachable."""
    import openai
    try:
        c = openai.OpenAI(base_url=MODEL_URL, api_key="lm-studio")
        c.models.list()
        return True
    except Exception:
        return False


def build_rag_pipeline(
    documents: list[Document],
    chunk_size: int = 300,
    chunk_overlap: int = 50,
) -> tuple:
    """Build a RAG pipeline: split, embed, store, chain."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    chunks = splitter.split_documents(documents)
    print(f"  Split {len(documents)} documents into {len(chunks)} chunks")
    print(f"  Chunk size: {chunk_size}, overlap: {chunk_overlap}")

    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

    qdrant = QdrantClient(location=":memory:")
    qdrant.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=384, distance=Distance.COSINE),
    )

    vector_store = QdrantVectorStore(
        client=qdrant,
        collection_name=COLLECTION_NAME,
        embedding=embeddings,
    )
    vector_store.add_documents(chunks)
    print(f"  Stored {len(chunks)} chunks in Qdrant (in-memory)")

    retriever = vector_store.as_retriever(search_kwargs={"k": 3})

    llm = ChatOpenAI(
        base_url=MODEL_URL, api_key="lm-studio",
        model=MODEL_NAME, temperature=0.0, max_tokens=256,
    )

    prompt = ChatPromptTemplate.from_template(
        "Answer the question based only on the following context.\n\n"
        "Context:\n{context}\n\n"
        "Question: {question}\n\n"
        "Answer:"
    )

    def format_docs(docs: list[Document]) -> str:
        return "\n\n".join(d.page_content for d in docs)

    chain = (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | prompt
        | llm
        | StrOutputParser()
    )

    return chain, retriever


def run_evaluation_dataset(
    chain, retriever, questions: list[dict[str, str]],
) -> list[dict]:
    """Run each question through the pipeline and collect results."""
    dataset = []
    for i, item in enumerate(questions):
        q = item["question"]
        print(f"  [{i + 1}/{len(questions)}] {q}")

        contexts = retriever.invoke(q)
        context_texts = [doc.page_content for doc in contexts]

        answer = chain.invoke(q)

        entry = {
            "question": q,
            "ground_truth": item["ground_truth"],
            "contexts": context_texts,
            "answer": answer.strip(),
        }
        dataset.append(entry)
        print(f"           Answer: {answer.strip()[:80]}...")

    return dataset


def main() -> None:
    print_header("L2-M2.1 -- RAG Pipeline with Qdrant and Langchain")

    # Check LMStudio
    print_header("Step 1: Checking LMStudio connectivity")
    if not check_lmstudio():
        print(f"  ERROR: Cannot connect to LMStudio at {MODEL_URL}")
        print("  Start LMStudio and load a model (e.g., gemma-4-e4b).")
        sys.exit(1)
    print(f"  LMStudio reachable at {MODEL_URL}")
    print(f"  Model: {MODEL_NAME}")

    # Build knowledge base
    print_header("Step 2: Building Knowledge Base and RAG Pipeline")
    documents = create_knowledge_base()
    print(f"  Created {len(documents)} knowledge base documents")

    chain, retriever = build_rag_pipeline(documents)
    print("  RAG pipeline ready: Qdrant retriever -> Gemma4-E4B")

    # Run evaluation questions
    print_header("Step 3: Running Evaluation Questions")
    questions = get_eval_questions()
    print(f"  {len(questions)} questions with ground truth answers\n")

    dataset = run_evaluation_dataset(chain, retriever, questions)

    # Save dataset
    print_header("Step 4: Saving Evaluation Dataset")
    DATASET_PATH.write_text(json.dumps(dataset, indent=2))
    print(f"  Saved {len(dataset)} entries to {DATASET_PATH.name}")
    print("  Each entry contains: question, ground_truth, contexts, answer")
    print(f"  File: {DATASET_PATH}")

    # Summary
    print_header("Summary")
    print(f"  Documents:  {len(documents)}")
    print(f"  Questions:  {len(questions)}")
    print(f"  Embeddings: {EMBEDDING_MODEL}")
    print(f"  Vector DB:  Qdrant (in-memory)")
    print(f"  LLM:        {MODEL_NAME} via LMStudio")
    print(f"  Dataset:    {DATASET_PATH.name}")
    print()
    print("  Next: L2-M2.2 -- Evaluate this pipeline with RAGAS via EvalHub")
    print()


if __name__ == "__main__":
    main()
