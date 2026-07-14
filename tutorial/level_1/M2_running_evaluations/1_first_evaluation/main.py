"""L1-M2.1 — Your First Evaluation

Run your first evaluation against a model using the EvalHub SDK.
Submits MMLU and HellaSwag benchmarks via lm-evaluation-harness,
waits for completion, and displays results.

Equivalent CLI command:
  evalhub eval run --config eval.yaml

Equivalent eval.yaml (also included in this directory):
  name: "first-evaluation"
  model:
    url: "http://localhost:1234/v1"
    name: "gemma-4-e4b"
  benchmarks:
    - id: mmlu
      provider_id: lm_evaluation_harness
      parameters:
        num_fewshot: 5
    - id: hellaswag
      provider_id: lm_evaluation_harness
"""

import sys

from evalhub import SyncEvalHubClient
from evalhub.models.api import (
    BenchmarkConfig,
    JobSubmissionRequest,
    JobStatus,
    ModelConfig,
)

EVALHUB_URL = "http://localhost:8080"
MODEL_URL = "http://localhost:1234/v1"
MODEL_NAME = "gemma-4-e4b"


def check_server_health(client: SyncEvalHubClient) -> None:
    """Verify the EvalHub server is reachable."""
    print("=" * 60)
    print("Step 1: Checking EvalHub server health")
    print("=" * 60)

    health = client.health()
    print(f"  Server URL:  {EVALHUB_URL}")
    print(f"  Health:      {health}")
    print()


def list_providers(client: SyncEvalHubClient) -> None:
    """List available benchmark providers."""
    print("=" * 60)
    print("Step 2: Available benchmark providers")
    print("=" * 60)

    providers = client.providers.list()
    for provider in providers:
        print(f"  - {provider.name}: {provider.title}")
        print(f"    {provider.description}")
    print()


def submit_evaluation(client: SyncEvalHubClient) -> str:
    """Submit an evaluation job with MMLU and HellaSwag benchmarks."""
    print("=" * 60)
    print("Step 3: Submitting evaluation job")
    print("=" * 60)

    request = JobSubmissionRequest(
        name="first-evaluation",
        description="My first EvalHub evaluation run",
        tags=["tutorial", "level-1"],
        model=ModelConfig(
            url=MODEL_URL,
            name=MODEL_NAME,
        ),
        benchmarks=[
            BenchmarkConfig(
                id="mmlu",
                provider_id="lm_evaluation_harness",
                parameters={"num_fewshot": 5},
            ),
            BenchmarkConfig(
                id="hellaswag",
                provider_id="lm_evaluation_harness",
            ),
        ],
    )

    job = client.jobs.submit(request)
    print(f"  Job ID:      {job.id}")
    print(f"  Job state:   {job.status.state}")
    print(f"  Model:       {MODEL_NAME} @ {MODEL_URL}")
    print(f"  Benchmarks:  mmlu, hellaswag")
    print()
    return job.id


def wait_and_display_results(client: SyncEvalHubClient, job_id: str) -> None:
    """Wait for the job to complete and display results."""
    print("=" * 60)
    print("Step 4: Waiting for job completion")
    print("=" * 60)
    print(f"  Waiting for job {job_id} ...")

    completed_job = client.jobs.wait_for_completion(
        job_id, timeout=600, poll_interval=10.0
    )

    state = completed_job.status.state
    print(f"  Final state: {state}")
    print()

    if state == JobStatus.FAILED:
        print("  Job FAILED. Check server logs for details.")
        print(f"  Benchmark statuses:")
        for bench in completed_job.status.benchmarks:
            print(f"    - {bench.id}: {bench.state}")
        return

    if state == JobStatus.CANCELLED:
        print("  Job was CANCELLED.")
        return

    # Display results
    print("=" * 60)
    print("Step 5: Evaluation results")
    print("=" * 60)

    results = completed_job.results
    if not results or not results.benchmarks:
        print("  No results available yet.")
        return

    for bench_result in results.benchmarks:
        print(f"\n  Benchmark: {bench_result.id} ({bench_result.provider_id})")
        print(f"  {'-' * 40}")

        if bench_result.metrics:
            for metric_name, metric_value in bench_result.metrics.items():
                print(f"    {metric_name}: {metric_value}")
        else:
            print("    No metrics reported.")

        if bench_result.mlflow_run_id:
            print(f"    MLflow run ID: {bench_result.mlflow_run_id}")

    # Show MLflow URL if available
    if results.mlflow_experiment_url:
        print(f"\n  MLflow experiment: {results.mlflow_experiment_url}")

    print()
    print("=" * 60)
    print("Done! View detailed results in MLflow at http://localhost:5000")
    print("=" * 60)


def main() -> None:
    """Run the first evaluation lesson."""
    print()
    print("L1-M2.1 — Your First Evaluation")
    print("================================")
    print()

    try:
        with SyncEvalHubClient(base_url=EVALHUB_URL) as client:
            check_server_health(client)
            list_providers(client)
            job_id = submit_evaluation(client)
            wait_and_display_results(client, job_id)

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
