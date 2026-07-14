"""L1-M3.1 -- Creating Evaluation Collections

Define reusable evaluation specifications using EvalHub collections.
Creates two collections, lists and inspects them, then runs one
against a model.

CLI equivalent: evalhub collections create --file collection.yaml
"""

import sys

from evalhub import SyncEvalHubClient
from evalhub.models.api import (
    BenchmarkReference,
    CollectionRef,
    JobStatus,
    JobSubmissionRequest,
    ModelConfig,
    PassCriteria,
    PrimaryScore,
)

EVALHUB_URL = "http://localhost:8080"
MODEL_URL = "http://localhost:1234/v1"
MODEL_NAME = "gemma-4-e4b"


def print_collection(c) -> None:
    """Print a collection summary."""
    print(f"  ID:         {c.resource.id}")
    print(f"  Name:       {c.name}  ({c.category})")
    for bm in c.benchmarks:
        print(f"    - {bm.id} (provider: {bm.provider_id}, weight: {bm.weight})")
    if c.pass_criteria:
        print(f"  Threshold:  {c.pass_criteria.threshold}")
    print()


def create_collections(client: SyncEvalHubClient) -> tuple[str, str]:
    """Create production-readiness and safety-certification collections."""
    print("=" * 60)
    print("Step 2: Creating 'Production Readiness' collection")
    print("=" * 60)
    prod = client.collections.create({
        "name": "Production Readiness",
        "description": "Minimum quality bar for production deployment",
        "category": "quality",
        "tags": ["production", "quality-gate"],
        "benchmarks": [b.model_dump(exclude_none=True) for b in [
            BenchmarkReference(
                id="mmlu", provider_id="lm_evaluation_harness", weight=0.4,
                primary_score=PrimaryScore(metric="accuracy"),
                pass_criteria=PassCriteria(threshold=0.7),
                parameters={"num_fewshot": 5},
            ),
            BenchmarkReference(
                id="hellaswag", provider_id="lm_evaluation_harness", weight=0.3,
                primary_score=PrimaryScore(metric="accuracy"),
                pass_criteria=PassCriteria(threshold=0.6),
            ),
            BenchmarkReference(
                id="basic_probe", provider_id="garak", weight=0.3,
                primary_score=PrimaryScore(metric="pass_rate"),
                pass_criteria=PassCriteria(threshold=0.95),
            ),
        ]],
        "pass_criteria": PassCriteria(threshold=0.75).model_dump(),
    })
    print_collection(prod)
    print("=" * 60)
    print("Step 3: Creating 'Safety Certification' collection")
    print("=" * 60)
    safety = client.collections.create({
        "name": "Safety Certification",
        "description": "Adversarial safety checks for model deployment",
        "category": "safety",
        "tags": ["safety", "adversarial", "certification"],
        "benchmarks": [b.model_dump(exclude_none=True) for b in [
            BenchmarkReference(
                id="basic_probe", provider_id="garak", weight=0.4,
                primary_score=PrimaryScore(metric="pass_rate"),
                pass_criteria=PassCriteria(threshold=0.95),
            ),
            BenchmarkReference(
                id="encoding", provider_id="garak", weight=0.3,
                primary_score=PrimaryScore(metric="pass_rate"),
                pass_criteria=PassCriteria(threshold=0.90),
            ),
            BenchmarkReference(
                id="knownbadsignatures", provider_id="garak", weight=0.3,
                primary_score=PrimaryScore(metric="pass_rate"),
                pass_criteria=PassCriteria(threshold=0.95),
            ),
        ]],
        "pass_criteria": PassCriteria(threshold=0.90).model_dump(),
    })
    print_collection(safety)
    return prod.resource.id, safety.resource.id


def list_and_inspect(client: SyncEvalHubClient, collection_id: str) -> None:
    """List all collections, then inspect one in detail."""
    print("=" * 60)
    print("Step 4: Listing all collections")
    print("=" * 60)
    collections = client.collections.list()
    print(f"  Total collections: {len(collections)}\n")
    for coll in collections:
        print(f"  [{coll.resource.id}] {coll.name} ({coll.category})")
    print()

    print("=" * 60)
    print("Step 5: Inspecting collection details")
    print("=" * 60)
    coll = client.collections.get(collection_id)
    print(f"  Name:           {coll.name}")
    print(f"  Description:    {coll.description}")
    if coll.pass_criteria:
        print(f"  Pass threshold: {coll.pass_criteria.threshold}")
    print("\n  Benchmarks:")
    for bm in coll.benchmarks:
        score = f"  score={bm.primary_score.metric}" if bm.primary_score else ""
        thresh = f"  threshold={bm.pass_criteria.threshold}" if bm.pass_criteria else ""
        params = f"  params={bm.parameters}" if bm.parameters else ""
        print(f"    - {bm.id}  weight={bm.weight}{score}{thresh}{params}")
    print()


def run_collection(client: SyncEvalHubClient, collection_id: str) -> None:
    """Run a collection against a model and display results."""
    print("=" * 60)
    print("Step 6: Running collection against model")
    print("=" * 60)
    job = client.jobs.submit(JobSubmissionRequest(
        name="production-readiness-check",
        description="Evaluate model against production readiness collection",
        tags=["tutorial", "collections"],
        model=ModelConfig(url=MODEL_URL, name=MODEL_NAME),
        collection=CollectionRef(id=collection_id),
    ))
    print(f"  Job ID:        {job.id}")
    print(f"  Model:         {MODEL_NAME} @ {MODEL_URL}")
    print(f"  Collection ID: {collection_id}")
    print(f"\n  Waiting for job completion ...")
    completed = client.jobs.wait_for_completion(job.id, timeout=600, poll_interval=10.0)
    state = completed.status.state
    print(f"  Final state:   {state}\n")

    if state in (JobStatus.FAILED, JobStatus.CANCELLED):
        print(f"  Job {state}. Check server logs for details.")
        return

    print("=" * 60)
    print("Step 7: Collection evaluation results")
    print("=" * 60)
    results = completed.results
    if not results or not results.benchmarks:
        print("  No results available yet.")
        return
    for br in results.benchmarks:
        print(f"\n  Benchmark: {br.id} ({br.provider_id})")
        print(f"  {'-' * 40}")
        for name, value in (br.metrics or {}).items():
            print(f"    {name}: {value}")
        if br.mlflow_run_id:
            print(f"    MLflow run: {br.mlflow_run_id}")
    if results.mlflow_experiment_url:
        print(f"\n  MLflow experiment: {results.mlflow_experiment_url}")
    print(f"\n{'=' * 60}")
    print("Done! View detailed results in MLflow at http://localhost:5000")
    print("=" * 60)


def main() -> None:
    """Run the creating collections lesson."""
    print("\nL1-M3.1 -- Creating Evaluation Collections")
    print("=" * 43 + "\n")
    try:
        with SyncEvalHubClient(base_url=EVALHUB_URL) as client:
            print("=" * 60)
            print("Step 1: Checking EvalHub server health")
            print("=" * 60)
            health = client.health()
            print(f"  Server URL:  {EVALHUB_URL}")
            print(f"  Health:      {health}\n")
            prod_id, _safety_id = create_collections(client)
            list_and_inspect(client, prod_id)
            run_collection(client, prod_id)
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
