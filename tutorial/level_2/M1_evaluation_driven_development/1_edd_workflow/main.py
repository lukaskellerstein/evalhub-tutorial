"""L2-M1.1 -- EDD Workflow: define quality, baseline, change, evaluate, decide."""

import sys

from evalhub import SyncEvalHubClient
from evalhub.models.api import (
    CollectionRef,
    ExperimentConfig,
    ExperimentTag,
    JobSubmissionRequest,
    JobStatus,
    ModelConfig,
)

EVALHUB_URL = "http://localhost:8080"
MODEL_URL = "http://localhost:1234/v1"
BASELINE_MODEL = "gemma-4-e4b"
CHANGED_MODEL = "gemma-4-e4b"
THRESHOLDS = {"mmlu": 0.65, "hellaswag": 0.60, "basic_probe": 0.90}


def print_header(title: str) -> None:
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)


def define_quality_collection(client: SyncEvalHubClient) -> str:
    """Step 1: Create a collection that defines what 'good' means."""
    print_header("Step 1: Define -- Create Quality Collection")
    print("  Define what 'good' means BEFORE making any changes.")

    collection = client.collections.create({
        "id": "edd-quality-gate",
        "name": "EDD Quality Gate",
        "category": "quality",
        "description": "Minimum quality bar for the EDD workflow",
        "tags": ["edd", "tutorial"],
        "pass_criteria": {"threshold": 0.70},
        "benchmarks": [
            {"id": "mmlu", "provider_id": "lm_evaluation_harness",
             "weight": 0.5, "primary_score": "accuracy",
             "pass_criteria": {"threshold": 0.65},
             "parameters": {"num_fewshot": 5}},
            {"id": "hellaswag", "provider_id": "lm_evaluation_harness",
             "weight": 0.3, "primary_score": "accuracy",
             "pass_criteria": {"threshold": 0.60}},
            {"id": "basic_probe", "provider_id": "garak",
             "weight": 0.2, "primary_score": "pass_rate",
             "pass_criteria": {"threshold": 0.90}},
        ],
    })

    print(f"  Collection: {collection.name} ({collection.id})")
    print(f"  Benchmarks: {len(collection.benchmarks)}")
    print(f"  Pass threshold: {collection.pass_criteria.threshold}")
    for bm in collection.benchmarks:
        print(f"    - {bm.id} (weight={bm.weight}, min={bm.pass_criteria.threshold})")
    return collection.id


def run_collection(
    client: SyncEvalHubClient,
    collection_id: str,
    model_name: str,
    version_tag: str,
) -> dict[str, float]:
    """Run a collection against a model and return benchmark scores."""
    job = client.jobs.submit(JobSubmissionRequest(
        name=f"edd-{version_tag}",
        model=ModelConfig(url=MODEL_URL, name=model_name),
        collection=CollectionRef(id=collection_id),
        experiment=ExperimentConfig(
            name="edd-workflow",
            tags=[
                ExperimentTag(key="version", value=version_tag),
                ExperimentTag(key="workflow", value="edd"),
            ],
        ),
    ))
    print(f"  Job: {job.id}  Model: {model_name}  State: {job.status.state}")
    print(f"  Waiting for completion ...")

    completed = client.jobs.wait_for_completion(
        job.id, timeout=600, poll_interval=10.0
    )
    if completed.status.state == JobStatus.FAILED:
        print("  Job FAILED.")
        return {}

    scores: dict[str, float] = {}
    if completed.results and completed.results.benchmarks:
        for br in completed.results.benchmarks:
            score = br.metrics.get("accuracy") or br.metrics.get("pass_rate", 0.0)
            scores[br.id] = float(score)
            print(f"    {br.id}: {score}")
    return scores


def compare_and_decide(
    baseline: dict[str, float], changed: dict[str, float],
) -> bool:
    """Step 5: Compare scores and make a ship/iterate decision."""
    print_header("Step 5: Decide -- Ship or Iterate?")
    all_pass = True
    header = f"  {'Benchmark':<20} {'Baseline':>9} {'Changed':>9} {'Threshold':>9} {'Delta':>8} {'Gate':>6}"
    print(header)
    print(f"  {'-'*20} {'-'*9} {'-'*9} {'-'*9} {'-'*8} {'-'*6}")

    for bm_id in baseline:
        base = baseline.get(bm_id, 0.0)
        new = changed.get(bm_id, 0.0)
        thresh = THRESHOLDS.get(bm_id, 0.0)
        delta = new - base
        passed = new >= thresh
        if not passed:
            all_pass = False
        d = f"+{delta:.4f}" if delta >= 0 else f"{delta:.4f}"
        g = "PASS" if passed else "FAIL"
        print(f"  {bm_id:<20} {base:>9.4f} {new:>9.4f} {thresh:>9.4f} {d:>8} {g:>6}")

    print()
    if all_pass:
        print("  Decision: SHIP -- all benchmarks meet the quality bar.")
    else:
        print("  Decision: ITERATE -- benchmarks below threshold.")
        print("  Go back to Step 3, adjust, and re-evaluate.")
    return all_pass


def print_collection_evolution() -> None:
    """Step 6: Show how collections evolve over time."""
    print_header("Step 6: Evolve -- Update the Quality Bar")
    print("  Collections are living documents. Raise the bar as")
    print("  your product matures:")
    print()
    print(f"  {'Sprint':<22} {'MMLU':>8} {'HellaSwag':>10} {'Garak':>8}")
    print(f"  {'-'*22} {'-'*8} {'-'*10} {'-'*8}")
    print(f"  {'Sprint 1 (launch)':<22} {'>= 0.65':>8} {'>= 0.60':>10} {'>= 0.90':>8}")
    print(f"  {'Sprint 3 (stability)':<22} {'>= 0.70':>8} {'>= 0.70':>10} {'>= 0.95':>8}")
    print(f"  {'Sprint 6 (excellence)':<22} {'>= 0.75':>8} {'>= 0.75':>10} {'>= 0.98':>8}")
    print()
    print("  Create new collection versions for each evolution.")
    print("  Old versions remain for historical comparison.")


def main() -> None:
    """Run the full EDD workflow."""
    print_header("L2-M1.1 -- Evaluation-Driven Development Workflow")
    print("  EDD = TDD for AI: define quality, then build to pass it.")

    try:
        with SyncEvalHubClient(base_url=EVALHUB_URL) as client:
            # Step 1: Define
            collection_id = define_quality_collection(client)

            # Step 2: Baseline
            print_header("Step 2: Baseline -- Evaluate Current Model")
            baseline = run_collection(client, collection_id, BASELINE_MODEL, "v1-baseline")

            # Step 3: Change
            print_header("Step 3: Change -- Simulate a Model Update")
            print(f"  Before: {BASELINE_MODEL} (current production)")
            print(f"  After:  {CHANGED_MODEL} (updated candidate)")
            print("  Same collection runs against both models.")

            # Step 4: Re-evaluate
            print_header("Step 4: Evaluate -- Run Collection on Changed Model")
            changed = run_collection(client, collection_id, CHANGED_MODEL, "v2-candidate")

            # Step 5: Decide
            shipped = compare_and_decide(baseline, changed)

            # Step 6: Evolve
            print_collection_evolution()

            # Summary
            print_header("EDD Cycle Complete")
            r = "PASSED" if shipped else "FAILED (iterate needed)"
            print(f"  {BASELINE_MODEL} -> {CHANGED_MODEL}: {r}")
            print("  Next: L2-M1.2 -- CI/CD Integration\n")

    except ConnectionError:
        print(f"\nERROR: Cannot connect to EvalHub at {EVALHUB_URL}")
        print("  cd infra && docker compose up -d")
        sys.exit(1)
    except Exception as e:
        print(f"\nERROR: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
