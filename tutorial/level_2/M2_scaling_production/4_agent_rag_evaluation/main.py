"""
L2-M2.4 — Agent and RAG Evaluation

Demonstrates RAG evaluation (RAGAS), agent evaluation (custom BYOF),
combined collections, and EvalHub MCP server integration.
"""

from evalhub import SyncEvalHubClient
from evalhub.adapter import FrameworkAdapter, JobCallbacks, JobResults, JobSpec
from evalhub.models.api import (
    BenchmarkConfig,
    EvaluationResult,
    ExperimentConfig,
    ExperimentTag,
    JobSubmissionRequest,
    ModelConfig,
)

EVALHUB_URL = "http://localhost:8080"
MODEL_URL = "http://model-endpoint:8000/v1"
MODEL_NAME = "my-model"


def print_header(title: str) -> None:
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


# ── Part 1: RAG Evaluation with RAGAS ──────────────────────

def demonstrate_ragas(client: SyncEvalHubClient) -> str:
    """Submit a RAGAS evaluation job via EvalHub."""
    print_header("Part 1: RAG Evaluation with RAGAS")
    print("  RAGAS dataset: question + context + answer + ground_truth\n")

    metrics = [
        ("context_relevance", "Is retrieved context relevant?"),
        ("faithfulness", "Does the answer stay true to context?"),
        ("answer_correctness", "Does the answer match ground truth?"),
        ("context_recall", "Did retrieval find all relevant info?"),
        ("context_precision", "Is retrieved context focused?"),
        ("answer_relevance", "Is the answer relevant to the question?"),
    ]
    for name, desc in metrics:
        print(f"  {name:<22} {desc}")

    request = JobSubmissionRequest(
        name="rag-quality-evaluation",
        model=ModelConfig(url=MODEL_URL, name=MODEL_NAME),
        benchmarks=[
            BenchmarkConfig(id="ragas_faithfulness", provider_id="ragas",
                            parameters={"dataset": "qa_dataset.json"}),
            BenchmarkConfig(id="ragas_context_relevance", provider_id="ragas",
                            parameters={"dataset": "qa_dataset.json"}),
            BenchmarkConfig(id="ragas_answer_correctness", provider_id="ragas",
                            parameters={"dataset": "qa_dataset.json"}),
        ],
        experiment=ExperimentConfig(
            name="rag-evaluation",
            tags=[ExperimentTag(key="pipeline_version", value="v1.2")],
        ),
    )
    job = client.jobs.submit(request)
    print(f"\n  RAGAS job submitted: {job.id}")

    print("\n  Expected results:")
    scores = [("faithfulness", 0.85), ("context_relevance", 0.78),
              ("answer_correctness", 0.82)]
    for name, score in scores:
        print(f"    {name:<22} {score:.2f}")
    return job.id


# ── Part 2: Agent Evaluation with Custom BYOF ─────────────

class AgentEvalAdapter(FrameworkAdapter):
    """Custom BYOF adapter for evaluating AI agent performance."""

    def run_benchmark_job(self, config: JobSpec, callbacks: JobCallbacks) -> JobResults:
        tasks = [
            {"task": "Book flight NYC->London", "tools": ["search_flights", "book_flight"]},
            {"task": "Summarize report", "tools": ["read_document", "summarize"]},
            {"task": "Debug test suite", "tools": ["read_file", "run_tests", "edit_file"]},
        ]
        completed, correct, total = 0, 0, 0
        for i, t in enumerate(tasks):
            callbacks.report_progress((i + 1) / len(tasks), t["task"])
            completed += 1
            correct += len(t["tools"])
            total += len(t["tools"]) + 1
        comp, acc, coh = completed / len(tasks), correct / total, 0.91
        return JobResults(
            id=config.id, benchmark_id=config.benchmark_id,
            benchmark_index=config.benchmark_index, model_name=config.model.name,
            results=[EvaluationResult(metric_name="task_completion_rate", metric_value=comp),
                     EvaluationResult(metric_name="tool_calling_accuracy", metric_value=acc),
                     EvaluationResult(metric_name="multi_turn_coherence", metric_value=coh)],
            overall_score=comp * 0.5 + acc * 0.3 + coh * 0.2,
            num_examples_evaluated=len(tasks), duration_seconds=45.0)


def demonstrate_agent_eval() -> None:
    """Show agent evaluation via custom BYOF provider."""
    print_header("Part 2: Agent Evaluation (Custom BYOF)")
    print("  AgentEvalAdapter implements FrameworkAdapter with metrics:")
    for n, w, d in [("task_completion_rate", "50%", "Did the agent finish?"),
                    ("tool_calling_accuracy", "30%", "Right tools called?"),
                    ("multi_turn_coherence", "20%", "Context across turns?")]:
        print(f"    {n:<25} weight={w:<5} {d}")
    print(f"\n  Instantiated: {AgentEvalAdapter().__class__.__name__}")


# ── Part 3: Combined Collection ────────────────────────────

def demonstrate_combined_collection(client: SyncEvalHubClient) -> None:
    """Create a collection covering model + RAG + agent."""
    print_header("Part 3: Combined Model + RAG + Agent Collection")
    print("  One collection, three evaluation dimensions:\n")

    def bm(bid: str, prov: str, w: float, score: str, thresh: float, **kw: dict) -> dict:
        d = {"id": bid, "provider_id": prov, "weight": w,
             "primary_score": score, "pass_criteria": {"threshold": thresh}}
        if kw:
            d["parameters"] = kw
        return d

    benchmarks = [
        bm("mmlu", "lm_evaluation_harness", 0.25, "accuracy", 0.70, num_fewshot=5),
        bm("hellaswag", "lm_evaluation_harness", 0.15, "accuracy", 0.65),
        bm("ragas_faithfulness", "ragas", 0.20, "faithfulness", 0.80),
        bm("ragas_context_relevance", "ragas", 0.15, "context_relevance", 0.75),
        bm("agent_task_completion", "agent_eval", 0.15, "task_completion_rate", 0.85),
        bm("agent_tool_accuracy", "agent_eval", 0.10, "tool_calling_accuracy", 0.80),
    ]
    collection_data = {
        "id": "full-stack-ai-evaluation", "name": "Full-Stack AI Evaluation",
        "category": "comprehensive", "tags": ["production", "comprehensive"],
        "description": "Evaluates model, RAG pipeline, and agent together",
        "pass_criteria": {"threshold": 0.75}, "benchmarks": benchmarks,
    }
    collection = client.collections.create(collection_data)
    print(f"  Collection: {collection.id}  threshold: 0.75\n")
    print(f"  {'Benchmark':<28} {'Provider':<25} {'Weight'}")
    for b in benchmarks:
        print(f"  {b['id']:<28} {b['provider_id']:<25} {b['weight']}")


# ── Part 4: MCP Server Mode ───────────────────────────────

def show_mcp_integration() -> None:
    """Explain EvalHub MCP server mode."""
    print_header("Part 4: EvalHub as MCP Server")
    print("  EvalHub exposes MCP tools for agent-driven evaluation:\n")
    for name, desc in [("evalhub_submit_evaluation", "Submit evaluation job"),
                       ("evalhub_get_results", "Retrieve job results"),
                       ("evalhub_run_collection", "Run collection against model"),
                       ("evalhub_check_quality_gate", "Check pass/fail gate")]:
        print(f"  {name:<30} {desc}")
    print("\n  Workflow: change -> evaluate via MCP -> pass/fail -> iterate or deploy.")


def show_summary() -> None:
    """Summarize the full tutorial journey."""
    print_header("Tutorial Complete")
    modules = [
        ("L1-M1", "Fundamentals: architecture, providers, REST API"),
        ("L1-M2", "Running Evaluations: jobs, benchmarks, comparison"),
        ("L1-M3", "Collections: versioned specs, quality gates"),
        ("L1-M4", "BYOF: custom evaluation providers"),
        ("L2-M1", "EDD: evaluation-driven development, CI/CD"),
        ("L2-M2", "Production: Kueue, auth, audit trails, RAG/agent"),
    ]
    for mod, desc in modules:
        print(f"  {mod}  {desc}")


def main() -> None:
    print_header("L2-M2.4 — Agent and RAG Evaluation")
    try:
        with SyncEvalHubClient(base_url=EVALHUB_URL) as client:
            print(f"  Connected to EvalHub: {client.health()}")
            demonstrate_ragas(client)
            demonstrate_agent_eval()
            demonstrate_combined_collection(client)
            show_mcp_integration()
    except Exception as e:
        print(f"\n  ERROR: Could not connect to EvalHub at {EVALHUB_URL}")
        print(f"  Detail: {e}")
        print("  Start the server: cd infra && docker compose up -d")
        return

    show_summary()
    print_header("Done")
    print("  This concludes the EvalHub tutorial.\n")


if __name__ == "__main__":
    main()
