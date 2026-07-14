"""L1-M4.1 -- Custom Benchmark Providers (BYOF)

Extend EvalHub with a custom evaluation adapter. Implements a
DomainAccuracyAdapter that evaluates domain-specific Q&A accuracy,
demonstrating the FrameworkAdapter pattern used by all EvalHub providers.
"""

import time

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

# Domain-specific test data: (question, expected_answer, simulated_model_answer)
DOMAIN_QA_PAIRS = [
    ("What is the capital of France?", "Paris", "Paris"),
    ("What is the boiling point of water in Celsius?", "100", "100"),
    ("What is the chemical symbol for gold?", "Au", "Au"),
    ("What year did the Berlin Wall fall?", "1989", "1991"),         # Wrong
    ("What is the speed of light in m/s?", "299792458", "300000000"),  # Wrong
    ("What is the largest planet?", "Jupiter", "Jupiter"),
    ("What element has atomic number 1?", "Hydrogen", "Hydrogen"),
    ("What is the powerhouse of the cell?", "Mitochondria", "Mitochondria"),
]


def _report(cb: JobCallbacks, phase: JobPhase, progress: float) -> None:
    cb.report_status(JobStatusUpdate(
        status=AdapterJobStatus.RUNNING, phase=phase, progress=progress))


# --- Custom FrameworkAdapter ---


class DomainAccuracyAdapter(FrameworkAdapter):
    """Custom adapter for domain-specific Q&A accuracy evaluation.

    In a real adapter you would call the model endpoint; here we use
    hardcoded answers to demonstrate the BYOF pattern.
    """

    def run_benchmark_job(
        self, config: JobSpec, callbacks: JobCallbacks
    ) -> JobResults:
        """Run the domain accuracy benchmark.

        Lifecycle: INITIALIZING -> LOADING_DATA -> RUNNING_EVALUATION
                   -> POST_PROCESSING -> return JobResults
        """
        start = time.time()
        total = len(DOMAIN_QA_PAIRS)

        _report(callbacks, JobPhase.INITIALIZING, 0.0)
        time.sleep(0.3)

        _report(callbacks, JobPhase.LOADING_DATA, 0.1)
        time.sleep(0.3)

        _report(callbacks, JobPhase.RUNNING_EVALUATION, 0.2)

        correct = 0
        for i, (_question, expected, simulated) in enumerate(DOMAIN_QA_PAIRS):
            # In production: simulated = call_model(config.model.url, _question)
            is_correct = simulated.strip().lower() == expected.strip().lower()
            if is_correct:
                correct += 1

            progress = 0.2 + (0.6 * (i + 1) / total)
            _report(callbacks, JobPhase.RUNNING_EVALUATION, progress)
            time.sleep(0.1)

        _report(callbacks, JobPhase.POST_PROCESSING, 0.9)
        time.sleep(0.2)

        # Compute metrics
        accuracy = correct / total if total > 0 else 0.0
        precision = 1.0 if correct > 0 else 0.0  # No false positives
        recall = accuracy  # recall = TP / (TP + FN)
        f1 = (2 * precision * recall / (precision + recall)
              if (precision + recall) > 0 else 0.0)

        return JobResults(
            id=config.id,
            benchmark_id=config.benchmark_id,
            benchmark_index=config.benchmark_index,
            model_name=config.model.name if config.model else "unknown",
            results=[
                EvaluationResult(metric_name="accuracy", metric_value=accuracy),
                EvaluationResult(metric_name="precision", metric_value=precision),
                EvaluationResult(metric_name="recall", metric_value=recall),
                EvaluationResult(metric_name="f1_score", metric_value=f1),
            ],
            overall_score=accuracy,
            num_examples_evaluated=total,
            duration_seconds=time.time() - start,
        )


# --- Local test harness ---


class PrintCallbacks(JobCallbacks):
    """Callbacks that print status to console (replaces server callbacks)."""

    def report_status(self, update: JobStatusUpdate) -> None:
        phase = update.phase.value if update.phase else "n/a"
        pct = f"{update.progress:.0%}" if update.progress is not None else "n/a"
        print(f"  [{phase:<20}] {pct:>5}")

    def report_results(self, results: JobResults) -> None:
        print(f"  Results reported: {len(results.results)} metrics")


def main() -> None:
    """Run the BYOF lesson."""
    print()
    print("L1-M4.1 -- Custom Benchmark Providers (BYOF)")
    print("=" * 45)
    print()

    # Step 1: Instantiate the adapter
    print("=" * 60)
    print("Step 1: Creating the DomainAccuracyAdapter")
    print("=" * 60)
    adapter = DomainAccuracyAdapter.__new__(DomainAccuracyAdapter)
    print("  Adapter class: DomainAccuracyAdapter")
    print("  Base class:    FrameworkAdapter")
    print("  Method:        run_benchmark_job(config, callbacks) -> JobResults")
    print()

    # Step 2: Prepare test inputs
    print("=" * 60)
    print("Step 2: Preparing test inputs")
    print("=" * 60)
    job_spec = JobSpec(
        id="local-test-001",
        provider_id="domain_accuracy",
        benchmark_id="domain_qa",
        benchmark_index=0,
        model=ModelConfig(url="http://localhost:1234/v1", name="gemma-4-e4b"),
        parameters={"domain": "general-knowledge"},
        callback_url="http://localhost:8080/api/v1/callbacks",
    )
    callbacks = PrintCallbacks.__new__(PrintCallbacks)
    print(f"  Job ID:       {job_spec.id}")
    print(f"  Provider:     {job_spec.provider_id}")
    print(f"  Benchmark:    {job_spec.benchmark_id}")
    print(f"  Model:        {job_spec.model.name}")
    print(f"  Q&A pairs:    {len(DOMAIN_QA_PAIRS)}")
    print()

    # Step 3: Run the adapter
    print("=" * 60)
    print("Step 3: Running the adapter locally")
    print("=" * 60)
    print()
    results = adapter.run_benchmark_job(job_spec, callbacks)
    print()

    # Step 4: Display results
    print("=" * 60)
    print("Step 4: Evaluation results")
    print("=" * 60)
    print(f"  Model:              {results.model_name}")
    print(f"  Benchmark:          {results.benchmark_id}")
    print(f"  Examples evaluated: {results.num_examples_evaluated}")
    print(f"  Duration:           {results.duration_seconds:.2f}s")
    print(f"  Overall score:      {results.overall_score:.4f}")
    print()
    print(f"  {'Metric':<16} {'Value':>10}")
    print(f"  {'-' * 28}")
    for r in results.results:
        print(f"  {r.metric_name:<16} {r.metric_value:>10.4f}")
    print()

    # Step 5: Registration (conceptual)
    print("=" * 60)
    print("Step 5: Registering with EvalHub (conceptual)")
    print("=" * 60)
    print("  In production, package your adapter as a container image and")
    print("  register it with the EvalHub server. Once registered, your")
    print("  custom provider works with all EvalHub features: collections,")
    print("  quality gates, CI/CD integration, and Kueue GPU scheduling.")
    print()
    print("=" * 60)
    print("Done! You have built a custom FrameworkAdapter. In Level 2,")
    print("you will use BYOF for agent and RAG evaluation with real")
    print("model endpoints and full server integration.")
    print("=" * 60)


if __name__ == "__main__":
    main()
