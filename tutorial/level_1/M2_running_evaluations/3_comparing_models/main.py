"""L1-M2.3 — Comparing Models and Versions

Evaluate two models (base vs fine-tuned) on the same benchmarks, compare
results side by side, and calculate improvement/regression percentages.

Uses ExperimentConfig with tags so results are organized in MLflow for
easy comparison.
"""

import sys

from evalhub import SyncEvalHubClient
from evalhub.models.api import (
    BenchmarkConfig,
    ExperimentConfig,
    ExperimentTag,
    JobSubmissionRequest,
    JobStatus,
    ModelConfig,
)

EVALHUB_URL = "http://localhost:8080"

# Two model configurations to compare: (name, url, label)
# In LMStudio, load one model at a time via `lms load` / `lms unload`.
# Both evaluations use the same LMStudio endpoint but with different models loaded.
MODELS = [
    ("gemma-4-e4b", "http://localhost:1234/v1", "Gemma 4 E4B"),
    ("gemma-4-e4b-ft", "http://localhost:1234/v1", "Gemma 4 E4B Fine-tuned"),
]

# Benchmarks to run against both models
BENCHMARKS = [
    BenchmarkConfig(id="mmlu", provider_id="lm_evaluation_harness", parameters={"num_fewshot": 5}),
    BenchmarkConfig(id="hellaswag", provider_id="lm_evaluation_harness"),
]


def submit_model_evaluation(
    client: SyncEvalHubClient, name: str, url: str, label: str, run_label: str
) -> str:
    """Submit evaluation for a single model."""
    print(f"\n  Submitting evaluation for: {label}")
    print(f"    Endpoint: {url}")
    request = JobSubmissionRequest(
        name=f"compare-{name}",
        description=f"Model comparison: {label}",
        tags=["tutorial", "model-comparison"],
        model=ModelConfig(url=url, name=name),
        benchmarks=BENCHMARKS,
        experiment=ExperimentConfig(
            name=run_label,
            tags=[
                ExperimentTag(key="comparison_group", value=run_label),
                ExperimentTag(key="model_variant", value=name),
            ],
        ),
    )
    job = client.jobs.submit(request)
    print(f"    Job ID: {job.id} (state: {job.status.state})")
    return job.id


def collect_model_results(
    client: SyncEvalHubClient, job_id: str, model_label: str
) -> dict[str, dict[str, float]]:
    """Wait for a job and extract per-benchmark metrics."""
    print(f"\n  Waiting for: {model_label} ...")
    completed = client.jobs.wait_for_completion(
        job_id, timeout=600, poll_interval=10.0
    )

    state = completed.status.state
    print(f"    State: {state}")

    benchmark_metrics: dict[str, dict[str, float]] = {}
    if state == JobStatus.COMPLETED and completed.results:
        for bench in completed.results.benchmarks:
            metrics = {}
            for k, v in (bench.metrics or {}).items():
                try:
                    metrics[k] = float(v)
                except (ValueError, TypeError):
                    metrics[k] = v
            benchmark_metrics[bench.id] = metrics

    return benchmark_metrics


def print_comparison_and_summary(
    results: dict[str, dict[str, dict[str, float]]]
) -> None:
    """Print a side-by-side comparison table and summary."""
    names = list(results.keys())
    if len(names) < 2:
        print("  Not enough results to compare.")
        return

    model_a, model_b = results[names[0]], results[names[1]]
    all_benchmarks = sorted(set(list(model_a.keys()) + list(model_b.keys())))

    print(f"\n  {'Benchmark':<15} {'Metric':<20} {names[0]:<18} {names[1]:<18} {'Change'}")
    print(f"  {'-' * 85}")

    improvements = regressions = total = 0

    for bench_id in all_benchmarks:
        ma, mb = model_a.get(bench_id, {}), model_b.get(bench_id, {})
        all_metrics = sorted(set(list(ma.keys()) + list(mb.keys())))
        for i, metric in enumerate(all_metrics):
            va, vb = ma.get(metric), mb.get(metric)
            va_s = f"{va:.4f}" if isinstance(va, float) else str(va or "N/A")
            vb_s = f"{vb:.4f}" if isinstance(vb, float) else str(vb or "N/A")
            change = ""
            if isinstance(va, (int, float)) and isinstance(vb, (int, float)):
                total += 1
                if vb > va:
                    improvements += 1
                elif vb < va:
                    regressions += 1
                if va != 0:
                    pct = ((vb - va) / abs(va)) * 100
                    change = f"{'+' if pct >= 0 else ''}{pct:.1f}%"
            label = bench_id if i == 0 else ""
            print(f"  {label:<15} {metric:<20} {va_s:<18} {vb_s:<18} {change}")

    print(f"\n  Metrics improved:  {improvements}/{total}")
    print(f"  Metrics regressed: {regressions}/{total}")
    print(f"  Metrics unchanged: {total - improvements - regressions}/{total}")

    if regressions == 0 and improvements > 0:
        print(f"\n  Recommendation: {names[1]} improves with no regressions. Safe to promote.")
    elif regressions > 0:
        print(f"\n  Recommendation: {names[1]} shows {regressions} regression(s). Investigate.")
    else:
        print("\n  Recommendation: No significant differences detected.")


def main() -> None:
    """Run the model comparison lesson."""
    print()
    print("L1-M2.3 — Comparing Models and Versions")
    print("========================================")
    print()

    try:
        with SyncEvalHubClient(base_url=EVALHUB_URL) as client:
            client.health()
            print(f"  Connected to EvalHub at {EVALHUB_URL}")

            # Step 1: Submit evaluations for both models
            print()
            print("=" * 60)
            print("Step 1: Submitting evaluations for both models")
            print("=" * 60)

            run_label = "model-comparison-base-vs-finetuned"
            job_ids = {}
            for name, url, label in MODELS:
                job_id = submit_model_evaluation(client, name, url, label, run_label)
                job_ids[label] = job_id

            # Step 2: Collect results
            print()
            print("=" * 60)
            print("Step 2: Collecting results")
            print("=" * 60)

            all_results: dict[str, dict[str, dict[str, float]]] = {}
            for label, job_id in job_ids.items():
                all_results[label] = collect_model_results(client, job_id, label)

            # Step 3: Compare and summarize
            print()
            print("=" * 60)
            print("Step 3: Side-by-side comparison and summary")
            print("=" * 60)
            print_comparison_and_summary(all_results)

            print()
            print("=" * 60)
            print("View detailed comparison in MLflow at http://localhost:5000")
            print("  Filter by experiment tag: comparison_group=" + run_label)
            print("=" * 60)

    except ConnectionError:
        print(f"\nERROR: Cannot connect to EvalHub server at {EVALHUB_URL}")
        print("Make sure the server is running:")
        print("  cd infra && docker compose up -d")
        sys.exit(1)
    except Exception as e:
        print(f"\nERROR: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
