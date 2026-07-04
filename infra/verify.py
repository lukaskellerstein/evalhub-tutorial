"""Verify that the EvalHub tutorial infrastructure is running correctly."""

import sys

from evalhub import SyncEvalHubClient
from evalhub.client.base import ClientError

EVALHUB_URL = "http://localhost:8080"
MLFLOW_URL = "http://localhost:5000"


def check_evalhub(client: SyncEvalHubClient) -> bool:
    print("Checking EvalHub server...")
    try:
        health = client.health()
        print(f"  Status: {health.get('status', 'unknown')}")
        print(f"  EvalHub server is healthy at {EVALHUB_URL}")
        return True
    except ClientError as e:
        print(f"  ERROR: Cannot connect to EvalHub at {EVALHUB_URL}")
        print(f"  {e}")
        return False
    except Exception as e:
        print(f"  ERROR: Cannot connect to EvalHub at {EVALHUB_URL}")
        print(f"  {e}")
        return False


def check_providers(client: SyncEvalHubClient) -> bool:
    print("\nChecking benchmark providers...")
    try:
        providers = client.providers.list()
        if not providers:
            print("  WARNING: No providers registered yet")
            return True
        for p in providers:
            benchmark_count = len(p.benchmarks) if p.benchmarks else 0
            print(f"  - {p.name}: {p.title} ({benchmark_count} benchmarks)")
        return True
    except Exception as e:
        print(f"  ERROR: Cannot list providers: {e}")
        return False


def check_mlflow() -> bool:
    print(f"\nChecking MLflow at {MLFLOW_URL}...")
    try:
        import urllib.request
        with urllib.request.urlopen(f"{MLFLOW_URL}/health", timeout=5) as resp:
            if resp.status == 200:
                print("  MLflow is healthy")
                return True
    except Exception as e:
        print(f"  ERROR: Cannot connect to MLflow at {MLFLOW_URL}")
        print(f"  {e}")
    return False


def main() -> None:
    print("=" * 60)
    print("EvalHub Tutorial — Infrastructure Verification")
    print("=" * 60)

    results: list[bool] = []

    with SyncEvalHubClient(base_url=EVALHUB_URL) as client:
        results.append(check_evalhub(client))
        results.append(check_providers(client))

    results.append(check_mlflow())

    print("\n" + "=" * 60)
    if all(results):
        print("All checks passed! Infrastructure is ready.")
        print("=" * 60)
    else:
        print("Some checks failed. Please ensure Docker Compose is running:")
        print("  cd infra && docker compose up -d")
        print("=" * 60)
        sys.exit(1)


if __name__ == "__main__":
    main()
