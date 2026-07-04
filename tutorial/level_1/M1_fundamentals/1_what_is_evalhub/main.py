"""
L1-M1.1 — What is EvalHub? Architecture Overview

Connects to EvalHub, explores its architecture by querying available
providers and benchmarks, and prints a high-level component overview.
"""

from evalhub import SyncEvalHubClient


EVALHUB_URL = "http://localhost:8080"


def print_header(title: str) -> None:
    """Print a formatted section header."""
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)


def print_architecture_overview() -> None:
    """Print a high-level overview of EvalHub's architecture."""
    print_header("EvalHub Architecture Overview")
    print(
        """
EvalHub is a framework-agnostic evaluation orchestration layer
for AI models, RAG pipelines, and agentic workflows.

Key components:

  +------------------+     +------------------+
  |  EvalHub Server  |<--->|     MLflow        |
  |  (Go API)        |     |  (Tracking)       |
  +--------+---------+     +------------------+
           |
     +-----+-----+
     |           |
  +--+--+   +---+---+
  | SDK |   |  CLI  |
  | (Py)|   |       |
  +-----+   +-------+

  Server (Go)       — API, scheduling, result aggregation
  SDK (Python)       — eval-hub-sdk client library
  CLI                — evalhub command-line tool
  Benchmark Providers— pluggable frameworks (lm-eval, Garak, ...)
  MLflow             — experiment tracking and result storage
  Kueue              — GPU-aware job scheduling (Kubernetes)
  OCI Storage        — immutable artifact trail

Two-layer Kubernetes control plane:
  Layer 1: EvalHub manages evaluation lifecycle
           (create, schedule, track)
  Layer 2: Kubernetes manages pod execution
           (scheduling, resources, cleanup)
"""
    )


def print_rest_api_overview() -> None:
    """Print an overview of the REST API endpoints."""
    print_header("REST API Endpoints")
    endpoints = [
        ("GET  /api/v1/evaluations", "List and manage evaluation runs"),
        ("GET  /api/v1/benchmarks", "Browse available benchmarks"),
        ("GET  /api/v1/collections", "Manage evaluation collections"),
        ("GET  /health", "Server health check"),
        ("GET  /metrics", "Prometheus metrics endpoint"),
    ]
    for endpoint, description in endpoints:
        print(f"  {endpoint:<35} {description}")


def explore_providers(client: SyncEvalHubClient) -> None:
    """List all available benchmark providers with details."""
    print_header("Available Benchmark Providers")

    providers = client.providers.list()

    if not providers:
        print("  No providers found. Is the EvalHub server configured?")
        return

    for provider in providers:
        benchmark_count = len(provider.benchmarks) if provider.benchmarks else 0
        print(f"\n  Provider: {provider.name}")
        print(f"    Title:       {provider.title}")
        print(f"    Description: {provider.description}")
        print(f"    Tags:        {', '.join(provider.tags) if provider.tags else 'none'}")
        print(f"    Benchmarks:  {benchmark_count}")

    print(f"\n  Total providers: {len(providers)}")


def explore_benchmarks_by_provider(client: SyncEvalHubClient) -> None:
    """List benchmarks grouped by provider, showing category and metrics."""
    print_header("Benchmarks by Provider")

    providers = client.providers.list()

    for provider in providers:
        benchmarks = client.benchmarks.list(provider_id=provider.name)
        print(f"\n  --- {provider.title} ({len(benchmarks)} benchmarks) ---")

        if not benchmarks:
            print("    (no benchmarks registered)")
            continue

        # Show up to 10 benchmarks per provider to keep output manageable
        display_benchmarks = benchmarks[:10]
        for bm in display_benchmarks:
            category = bm.category if bm.category else "uncategorized"
            metrics = ", ".join(bm.metrics) if bm.metrics else "n/a"
            print(f"    {bm.id:<30} category={category:<15} metrics=[{metrics}]")

        if len(benchmarks) > 10:
            print(f"    ... and {len(benchmarks) - 10} more benchmarks")


def main() -> None:
    """Explore EvalHub architecture by connecting to the server."""
    print_header("L1-M1.1 — What is EvalHub? Architecture Overview")

    # --- Architecture overview (no server needed) ---
    print_architecture_overview()

    # --- Connect to EvalHub server ---
    print_header("Connecting to EvalHub Server")
    print(f"  Server URL: {EVALHUB_URL}")

    try:
        with SyncEvalHubClient(base_url=EVALHUB_URL) as client:
            # Health check
            health = client.health()
            print(f"  Health:     {health}")
            print("  Status:     Connected successfully")

            # Explore providers
            explore_providers(client)

            # Explore benchmarks
            explore_benchmarks_by_provider(client)

    except Exception as e:
        print(f"\n  ERROR: Could not connect to EvalHub server at {EVALHUB_URL}")
        print(f"  Detail: {e}")
        print("\n  Make sure the EvalHub server is running:")
        print("    cd infra && docker compose up -d")
        return

    # --- REST API overview (no server needed) ---
    print_rest_api_overview()

    print_header("Done")
    print("  You have explored EvalHub's architecture, providers,")
    print("  and benchmarks. Next up: L1-M1.2 — Installing and Setup.")
    print()


if __name__ == "__main__":
    main()
