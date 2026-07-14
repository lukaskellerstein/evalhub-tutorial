"""L1-M1.2 — Installing and Setting Up EvalHub.

Verifies the SDK installation, connects to the EvalHub server,
checks LMStudio model availability, explores providers and benchmarks,
and prints CLI reference commands.
"""
import importlib.metadata
import urllib.request
import json

from evalhub import SyncEvalHubClient


EVALHUB_URL = "http://localhost:8080"
LMSTUDIO_URL = "http://localhost:1234/v1"


def print_header(title: str) -> None:
    """Print a formatted section header."""
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)


def verify_sdk_installation() -> None:
    """Verify that the EvalHub SDK is installed and print its version."""
    print_header("Step 1: Verify SDK Installation")

    try:
        version = importlib.metadata.version("eval-hub-sdk")
        print(f"  eval-hub-sdk is installed")
        print(f"  Version: {version}")
    except importlib.metadata.PackageNotFoundError:
        print("  ERROR: eval-hub-sdk is not installed.")
        print("  Run: uv add eval-hub-sdk")
        raise SystemExit(1)

    # Verify the import works
    from evalhub import SyncEvalHubClient as _Client  # noqa: F401
    print("  Import check: evalhub.SyncEvalHubClient OK")
    print()
    print("  The SDK provides:")
    print("    - SyncEvalHubClient  — synchronous client")
    print("    - AsyncEvalHubClient — asynchronous client (asyncio)")
    print("    - Data models for jobs, providers, benchmarks, collections")


def check_server_health(client: SyncEvalHubClient) -> dict:
    """Connect to the server and check health."""
    print_header("Step 2: Connect to EvalHub Server")
    print(f"  Server URL: {EVALHUB_URL}")

    health = client.health()
    print(f"  Health response: {health}")
    print("  Server is up and ready.")
    return health


def explore_providers(client: SyncEvalHubClient) -> None:
    """List all available benchmark providers."""
    print_header("Step 3: List Available Providers")

    providers = client.providers.list()
    print(f"  Found {len(providers)} provider(s):\n")

    for provider in providers:
        benchmark_count = len(provider.benchmarks) if provider.benchmarks else 0
        print(f"  [{provider.name}]")
        print(f"    Title:       {provider.title}")
        print(f"    Description: {provider.description}")
        print(f"    Tags:        {', '.join(provider.tags) if provider.tags else 'none'}")
        print(f"    Benchmarks:  {benchmark_count}")
        print()


def explore_benchmarks(client: SyncEvalHubClient) -> None:
    """List available benchmarks with details."""
    print_header("Step 4: Browse Available Benchmarks")

    benchmarks = client.benchmarks.list(limit=20)
    print(f"  Showing first {len(benchmarks)} benchmark(s):\n")

    print(f"  {'ID':<25} {'CATEGORY':<15} {'PRIMARY SCORE':<20} {'PROVIDER'}")
    print(f"  {'-' * 25} {'-' * 15} {'-' * 20} {'-' * 20}")

    for bm in benchmarks:
        category = bm.category if bm.category else "—"
        primary = ""
        if bm.primary_score:
            primary = bm.primary_score.metric
            if bm.primary_score.lower_is_better:
                primary += " (lower=better)"
        else:
            primary = "—"

        # Find which provider this benchmark belongs to
        provider_id = "—"
        tags = bm.tags if bm.tags else []
        for tag in tags:
            if tag in ("lm_evaluation_harness", "garak", "guidellm", "lighteval"):
                provider_id = tag
                break

        print(f"  {bm.id:<25} {category:<15} {primary:<20} {provider_id}")

    total = client.benchmarks.list()
    print(f"\n  Total benchmarks available: {len(total)}")


def demonstrate_provider_detail(client: SyncEvalHubClient) -> None:
    """Show how to get details for a specific provider."""
    print_header("Step 5: Get Provider Details")

    providers = client.providers.list()
    if not providers:
        print("  No providers available to inspect.")
        return

    provider = client.providers.get(providers[0].name)
    print(f"  Name:        {provider.name}")
    print(f"  Title:       {provider.title}")
    print(f"  Description: {provider.description}")
    benchmark_count = len(provider.benchmarks) if provider.benchmarks else 0
    print(f"  Benchmarks:  {benchmark_count} available")

    if provider.benchmarks:
        print(f"\n  First 5 benchmarks:")
        for bm in provider.benchmarks[:5]:
            metrics = ", ".join(bm.metrics) if bm.metrics else "n/a"
            print(f"    - {bm.id}: metrics=[{metrics}]")


def check_lmstudio(url: str) -> None:
    """Check that LMStudio is running and a model is loaded."""
    print_header("Step 2b: Check LMStudio Model Server")
    print(f"  LMStudio URL: {url}")

    try:
        req = urllib.request.Request(f"{url}/models")
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode())
            models = data.get("data", [])
            if models:
                print(f"  Status:      Connected")
                print(f"  Models loaded: {len(models)}")
                for m in models:
                    model_id = m.get("id", "unknown")
                    print(f"    - {model_id}")
            else:
                print("  WARNING: LMStudio is running but no models are loaded.")
                print("  Load a model with: lms load google/gemma-4-e4b")
    except Exception as e:
        print(f"  WARNING: Could not connect to LMStudio at {url}")
        print(f"  Detail: {e}")
        print()
        print("  Make sure LMStudio is running in headless mode:")
        print("    lms server start")
        print("    lms load google/gemma-4-e4b")


def print_cli_reference() -> None:
    """Print CLI commands for reference."""
    print_header("Step 6: CLI Quick Reference")
    commands = [
        ("evalhub config set server <URL>", "Configure server connection"),
        ("evalhub health", "Verify server is reachable"),
        ("evalhub providers list", "List benchmark providers"),
        ("evalhub providers describe <ID>", "Show provider details"),
        ("evalhub eval run --config eval.yaml", "Run evaluation from config"),
        ("evalhub eval status JOB_ID --watch", "Watch job status live"),
        ("evalhub eval results JOB_ID", "Retrieve evaluation results"),
        ("evalhub collections list", "List evaluation collections"),
        ("evalhub collections run --name <N>", "Run a collection"),
    ]
    for cmd, desc in commands:
        print(f"  {cmd:<40} # {desc}")
    print("\n  Tip: Add --format json to list commands for scripted use.")


def print_server_config_overview() -> None:
    """Print an overview of server configuration options."""
    print_header("Step 7: Server Configuration Overview")
    rows = [
        ("Database", "SQLite", "PostgreSQL"),
        ("Result tracking", "MLflow (local)", "MLflow (remote)"),
        ("Scheduling", "Local", "Kueue (GPU-aware)"),
        ("Artifact storage", "Filesystem", "OCI registry"),
        ("Metrics", "Prometheus /metrics", "Prometheus /metrics"),
    ]
    print(f"  {'Setting':<20} {'Development':<20} {'Production'}")
    print(f"  {'-'*20} {'-'*20} {'-'*20}")
    for setting, dev, prod in rows:
        print(f"  {setting:<20} {dev:<20} {prod}")
    print("\n  This tutorial uses Docker Compose (SQLite + local MLflow).")
    print("  See infra/docker-compose.yaml for the full configuration.")


def main() -> None:
    """Verify installation and explore the EvalHub setup."""
    print_header("L1-M1.2 — Installing and Setting Up EvalHub")

    # Step 1: Verify SDK
    verify_sdk_installation()

    # Steps 2-5: Server interaction
    try:
        with SyncEvalHubClient(base_url=EVALHUB_URL) as client:
            check_server_health(client)
            explore_providers(client)
            explore_benchmarks(client)
            demonstrate_provider_detail(client)
    except Exception as e:
        print(f"\n  ERROR: Could not connect to EvalHub server at {EVALHUB_URL}")
        print(f"  Detail: {e}")
        print("\n  Make sure the EvalHub server is running:")
        print("    cd infra && docker compose up -d")
        print("\n  Continuing with non-server steps...\n")

    # Step 2b: Check LMStudio
    check_lmstudio(LMSTUDIO_URL)

    # Steps 6-7: Reference info (no server needed)
    print_cli_reference()
    print_server_config_overview()

    print_header("Setup Complete")
    print("  Your EvalHub environment is configured and ready.")
    print("  Next up: L1-M2.1 — Running Your First Evaluation.")
    print()


if __name__ == "__main__":
    main()
