"""L1-M2.2 — Benchmark Providers Deep Dive

Explore all built-in EvalHub providers, list their benchmarks by category,
and run one benchmark from each provider against the same model.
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

# One representative benchmark per provider: (provider_id, benchmark_id, description, params)
PROVIDER_BENCHMARKS = [
    ("lm_evaluation_harness", "mmlu", "Multitask language understanding", {"num_fewshot": 5}),
    ("garak", "basic_probe", "Adversarial probing for vulnerabilities", {}),
    ("guidellm", "throughput", "Inference throughput measurement", {}),
    ("lighteval", "hellaswag", "Commonsense reasoning (lightweight)", {}),
]


def explore_providers(client: SyncEvalHubClient) -> None:
    """List all providers and their benchmark catalogs."""
    print("=" * 60)
    print("Step 1: Exploring benchmark providers")
    print("=" * 60)

    providers = client.providers.list()
    print(f"\n  Found {len(providers)} providers:\n")

    for provider in providers:
        print(f"  Provider: {provider.name}")
        print(f"  Title:    {provider.title}")
        print(f"  Description: {provider.description}")

        # Get benchmarks for this provider
        benchmarks = client.benchmarks.list(provider_id=provider.name)
        print(f"  Benchmarks:  {len(benchmarks)} available")

        # Group benchmarks by category
        categories: dict[str, list[str]] = {}
        for bench in benchmarks:
            cat = bench.category or "uncategorized"
            categories.setdefault(cat, []).append(bench.id)

        if categories:
            print("  Categories:")
            for cat, bench_ids in sorted(categories.items()):
                examples = ", ".join(bench_ids[:3])
                suffix = f" (+ {len(bench_ids) - 3} more)" if len(bench_ids) > 3 else ""
                print(f"    - {cat}: {examples}{suffix}")

        print()


def run_provider_benchmarks(client: SyncEvalHubClient) -> list[dict]:
    """Submit one evaluation job per provider and collect results."""
    print("=" * 60)
    print("Step 2: Running one benchmark from each provider")
    print("=" * 60)

    model = ModelConfig(url=MODEL_URL, name=MODEL_NAME)
    jobs: list[tuple[str, str, str]] = []  # (provider_id, benchmark_id, job_id)

    for provider_id, benchmark_id, desc, params in PROVIDER_BENCHMARKS:
        print(f"\n  Submitting: {benchmark_id} via {provider_id} -- {desc}")
        request = JobSubmissionRequest(
            name=f"provider-test-{provider_id}",
            tags=["tutorial", "provider-comparison"],
            model=model,
            benchmarks=[BenchmarkConfig(id=benchmark_id, provider_id=provider_id, parameters=params)],
        )
        job = client.jobs.submit(request)
        print(f"    Job ID: {job.id} (state: {job.status.state})")
        jobs.append((provider_id, benchmark_id, job.id))

    return jobs


def collect_results(client: SyncEvalHubClient, jobs: list[tuple[str, str, str]]) -> None:
    """Wait for all jobs and display a comparison table."""
    print()
    print("=" * 60)
    print("Step 3: Waiting for all jobs to complete")
    print("=" * 60)

    rows: list[tuple[str, str, str, dict]] = []  # (provider, benchmark, state, metrics)

    for provider_id, benchmark_id, job_id in jobs:
        print(f"\n  Waiting for {provider_id}/{benchmark_id} ...")
        completed = client.jobs.wait_for_completion(job_id, timeout=600, poll_interval=10.0)
        state = completed.status.state
        print(f"    State: {state}")

        metrics = {}
        if state == JobStatus.COMPLETED and completed.results:
            for br in completed.results.benchmarks:
                if br.id == benchmark_id:
                    metrics = br.metrics or {}

        rows.append((provider_id, benchmark_id, str(state), metrics))

    # Print comparison table
    print()
    print("=" * 60)
    print("Step 4: Provider comparison summary")
    print("=" * 60)

    print(f"\n  {'Provider':<28} {'Benchmark':<15} {'State':<12} {'Key Metrics'}")
    print(f"  {'-' * 75}")

    for prov, bench, state, metrics in rows:
        m = ", ".join(f"{k}={v}" for k, v in list(metrics.items())[:3]) if metrics else "N/A"
        print(f"  {prov:<28} {bench:<15} {state:<12} {m}")

    print()
    print("=" * 60)
    print("Provider capabilities summary")
    print("=" * 60)
    print("  lm_evaluation_harness  Quality & knowledge (167+ benchmarks)")
    print("  garak                  Adversarial probing & vulnerability scanning")
    print("  guidellm               Inference performance (latency, throughput)")
    print("  lighteval              Lightweight evaluation for fast iteration")
    print()


def main() -> None:
    """Run the benchmark providers deep-dive lesson."""
    print()
    print("L1-M2.2 — Benchmark Providers Deep Dive")
    print("========================================")
    print()

    try:
        with SyncEvalHubClient(base_url=EVALHUB_URL) as client:
            client.health()
            print(f"  Connected to EvalHub at {EVALHUB_URL}\n")

            explore_providers(client)
            jobs = run_provider_benchmarks(client)
            collect_results(client, jobs)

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
