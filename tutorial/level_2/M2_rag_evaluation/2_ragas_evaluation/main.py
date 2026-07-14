"""L2-M2.2 -- Evaluating RAG with RAGAS via EvalHub

Builds a RAGAS BYOF adapter (RagasEvalAdapter) that evaluates RAG pipeline
output using RAGAS metrics: faithfulness, answer_correctness, context_precision,
and context_recall. Compares two RAG configurations (different chunk sizes)
and prints a summary table.
"""

import json
import sys
import time
from pathlib import Path

from datasets import Dataset
from ragas import evaluate
from ragas.metrics import (
    answer_correctness,
    context_precision,
    context_recall,
    faithfulness,
)

from evalhub.adapter import (
    FrameworkAdapter,
    JobCallbacks,
    JobPhase,
    JobResults,
    JobSpec,
    JobStatus as AdapterJobStatus,
    JobStatusUpdate,
)
from evalhub.models.api import EvaluationResult, ModelConfig

MODEL_URL = "http://localhost:1234/v1"
MODEL_NAME = "gemma-4-e4b"
DATASET_PATH = Path(__file__).parent.parent / "1_rag_pipeline_qdrant" / "eval_dataset.json"

RAGAS_METRICS = [faithfulness, answer_correctness, context_precision, context_recall]


def print_header(title: str) -> None:
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)


# -- Inline fallback dataset -------------------------------------------------

def create_fallback_dataset() -> list[dict]:
    """Fallback evaluation data if Lesson 1 dataset is not available."""
    entries = [
        ("What is EvalHub?",
         "EvalHub is a framework-agnostic evaluation orchestration layer for AI models.",
         "EvalHub is a framework-agnostic evaluation orchestration layer for AI models. "
         "It coordinates multiple evaluation frameworks including lm-evaluation-harness, "
         "Garak, GuideLLM, and LightEval.",
         "EvalHub is an evaluation orchestration layer for AI models that coordinates "
         "frameworks like lm-evaluation-harness and Garak."),
        ("What are evaluation collections?",
         "Evaluation collections are named, versioned evaluation specifications with "
         "benchmarks, weights, and pass/fail thresholds.",
         "Evaluation collections in EvalHub are named, versioned evaluation specifications. "
         "They define which benchmarks to run, weights for aggregate scoring, and pass/fail "
         "thresholds for quality gates.",
         "Evaluation collections are versioned specs that define benchmarks, scoring weights, "
         "and pass/fail thresholds for automated quality gates."),
        ("What is BYOF in EvalHub?",
         "BYOF lets you extend EvalHub with custom evaluation adapters by implementing "
         "FrameworkAdapter.",
         "The BYOF feature allows extending EvalHub with custom evaluation adapters. You "
         "implement the FrameworkAdapter abstract base class.",
         "BYOF stands for Bring Your Own Framework. It lets you create custom evaluation "
         "providers by implementing FrameworkAdapter."),
    ]
    return [{"question": q, "ground_truth": gt, "contexts": [ctx], "answer": a}
            for q, gt, ctx, a in entries]


def load_dataset() -> list[dict]:
    """Load evaluation dataset from Lesson 1 or use fallback."""
    if DATASET_PATH.exists():
        print(f"  Loaded dataset from {DATASET_PATH.name}")
        return json.loads(DATASET_PATH.read_text())

    print(f"  Dataset not found at {DATASET_PATH}")
    print("  Using inline fallback dataset (run L2-M2.1 first for full data)")
    return create_fallback_dataset()


# -- RAGAS BYOF Adapter ------------------------------------------------------

class RagasEvalAdapter(FrameworkAdapter):
    """EvalHub BYOF adapter that runs RAGAS metrics on RAG pipeline output.

    This adapter wraps RAGAS evaluation in the FrameworkAdapter interface
    so it can be registered as an EvalHub provider.
    """

    def run_benchmark_job(
        self, config: JobSpec, callbacks: JobCallbacks,
    ) -> JobResults:
        start = time.time()

        callbacks.report_status(JobStatusUpdate(
            status=AdapterJobStatus.RUNNING,
            phase=JobPhase.INITIALIZING, progress=0.0))

        eval_data = config.parameters.get("eval_data", [])
        if not eval_data:
            return JobResults(
                id=config.id, benchmark_id=config.benchmark_id,
                benchmark_index=config.benchmark_index,
                model_name=config.model.name if config.model else "unknown",
                results=[], overall_score=0.0, num_examples_evaluated=0,
                duration_seconds=0.0,
            )

        callbacks.report_status(JobStatusUpdate(
            status=AdapterJobStatus.RUNNING,
            phase=JobPhase.LOADING_DATA, progress=0.1))

        hf_dataset = Dataset.from_dict({
            "question": [e["question"] for e in eval_data],
            "ground_truth": [e["ground_truth"] for e in eval_data],
            "contexts": [e["contexts"] for e in eval_data],
            "answer": [e["answer"] for e in eval_data],
        })

        callbacks.report_status(JobStatusUpdate(
            status=AdapterJobStatus.RUNNING,
            phase=JobPhase.RUNNING_EVALUATION, progress=0.3))

        from langchain_community.chat_models import ChatOpenAI
        from langchain_huggingface import HuggingFaceEmbeddings
        from ragas.llms import LangchainLLMWrapper
        from ragas.embeddings import LangchainEmbeddingsWrapper

        llm = LangchainLLMWrapper(ChatOpenAI(
            base_url=MODEL_URL, api_key="lm-studio",
            model=MODEL_NAME, temperature=0.0, max_tokens=512,
        ))
        embeddings = LangchainEmbeddingsWrapper(
            HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2"))

        ragas_result = evaluate(
            dataset=hf_dataset,
            metrics=RAGAS_METRICS,
            llm=llm,
            embeddings=embeddings,
        )

        callbacks.report_status(JobStatusUpdate(
            status=AdapterJobStatus.RUNNING,
            phase=JobPhase.POST_PROCESSING, progress=0.9))

        results = []
        score_sum = 0.0
        for metric in RAGAS_METRICS:
            name = metric.name
            value = float(ragas_result.get(name, 0.0))
            results.append(EvaluationResult(
                metric_name=name, metric_value=value))
            score_sum += value

        overall = score_sum / len(RAGAS_METRICS) if RAGAS_METRICS else 0.0

        return JobResults(
            id=config.id,
            benchmark_id=config.benchmark_id,
            benchmark_index=config.benchmark_index,
            model_name=config.model.name if config.model else "unknown",
            results=results,
            overall_score=overall,
            num_examples_evaluated=len(eval_data),
            duration_seconds=time.time() - start,
        )


# -- Local test harness -------------------------------------------------------

class PrintCallbacks(JobCallbacks):
    """Callbacks that print status updates to the console."""

    def report_status(self, update: JobStatusUpdate) -> None:
        phase = update.phase.value if update.phase else "n/a"
        pct = f"{update.progress:.0%}" if update.progress is not None else "n/a"
        print(f"  [{phase:<20}] {pct:>5}")

    def report_results(self, results: JobResults) -> None:
        print(f"  Results reported: {len(results.results)} metrics")


def run_ragas_evaluation(
    eval_data: list[dict], label: str,
) -> JobResults:
    """Run the RAGAS adapter locally and return results."""
    adapter = RagasEvalAdapter.__new__(RagasEvalAdapter)
    callbacks = PrintCallbacks.__new__(PrintCallbacks)

    job_spec = JobSpec(
        id=f"ragas-eval-{label}",
        provider_id="ragas",
        benchmark_id="ragas_combined",
        benchmark_index=0,
        model=ModelConfig(url=MODEL_URL, name=MODEL_NAME),
        parameters={"eval_data": eval_data},
        callback_url="http://localhost:8080/api/v1/callbacks",
    )

    return adapter.run_benchmark_job(job_spec, callbacks)


def print_results_table(results: JobResults, label: str) -> None:
    """Print a formatted table of RAGAS metrics."""
    print(f"\n  {'Metric':<24} {'Score':>8}")
    print(f"  {'-' * 34}")
    for r in results.results:
        print(f"  {r.metric_name:<24} {r.metric_value:>8.4f}")
    print(f"  {'-' * 34}")
    print(f"  {'Overall':<24} {results.overall_score:>8.4f}")
    print(f"  Examples: {results.num_examples_evaluated}  "
          f"Duration: {results.duration_seconds:.1f}s")


def show_collection_definition() -> None:
    """Show how to define a RAG Quality collection for EvalHub."""
    print("  RAG Quality Gate collection definition:\n")
    benchmarks = [
        ("ragas_faithfulness", 0.30, "faithfulness", 0.75),
        ("ragas_answer_correctness", 0.30, "answer_correctness", 0.70),
        ("ragas_context_precision", 0.20, "context_precision", 0.65),
        ("ragas_context_recall", 0.20, "context_recall", 0.65),
    ]
    print(f"  Collection: rag-quality-gate  threshold: 0.70\n")
    print(f"  {'Benchmark':<28} {'Weight':>7} {'Score':>18} {'Min':>6}")
    print(f"  {'-' * 61}")
    for bid, w, score, thresh in benchmarks:
        print(f"  {bid:<28} {w:>7.2f} {score:>18} {thresh:>6.2f}")


def main() -> None:
    print_header("L2-M2.2 -- Evaluating RAG with RAGAS via EvalHub")

    # Step 1: Load dataset
    print_header("Step 1: Loading Evaluation Dataset")
    eval_data = load_dataset()
    print(f"  {len(eval_data)} evaluation entries loaded")

    # Step 2: Run RAGAS via BYOF adapter
    print_header("Step 2: Running RAGAS Evaluation (BYOF Adapter)")
    print("  Metrics: faithfulness, answer_correctness,")
    print("           context_precision, context_recall\n")
    results_default = run_ragas_evaluation(eval_data, "default-chunks")
    print_results_table(results_default, "Default chunks")

    # Step 3: Show collection definition
    print_header("Step 3: RAG Quality Collection Definition")
    show_collection_definition()

    # Step 4: Compare configurations
    print_header("Step 4: Comparing RAG Configurations")
    print("  Re-running with modified data to simulate different chunk sizes.")
    print("  In practice, you would rebuild the pipeline with different")
    print("  chunk_size and chunk_overlap, then re-generate answers.\n")

    # Simulate a second configuration by truncating contexts
    eval_data_small = []
    for entry in eval_data:
        modified = dict(entry)
        modified["contexts"] = [c[:150] for c in entry["contexts"]]
        eval_data_small.append(modified)

    results_small = run_ragas_evaluation(eval_data_small, "small-chunks")
    print_results_table(results_small, "Small chunks")

    # Comparison table
    print_header("Step 5: Configuration Comparison")
    print(f"  {'Metric':<24} {'Default':>9} {'Small':>9} {'Delta':>9}")
    print(f"  {'-' * 53}")
    for rd, rs in zip(results_default.results, results_small.results):
        delta = rs.metric_value - rd.metric_value
        sign = "+" if delta >= 0 else ""
        print(f"  {rd.metric_name:<24} {rd.metric_value:>9.4f} "
              f"{rs.metric_value:>9.4f} {sign}{delta:>8.4f}")
    print(f"  {'-' * 53}")
    d_overall = results_small.overall_score - results_default.overall_score
    sign = "+" if d_overall >= 0 else ""
    print(f"  {'Overall':<24} {results_default.overall_score:>9.4f} "
          f"{results_small.overall_score:>9.4f} {sign}{d_overall:>8.4f}")

    # Summary
    print_header("Summary")
    print("  The RagasEvalAdapter wraps RAGAS inside the EvalHub")
    print("  FrameworkAdapter interface, making it usable as a BYOF")
    print("  provider in collections, quality gates, and CI/CD pipelines.")
    print()
    print("  Key integration points:")
    print("    - Register as provider: ragas")
    print("    - Benchmark IDs: ragas_faithfulness, ragas_answer_correctness,")
    print("      ragas_context_precision, ragas_context_recall")
    print("    - Combine with model benchmarks (MMLU, HellaSwag) in a")
    print("      single collection for full-stack quality gates")
    print()


if __name__ == "__main__":
    main()
