"""L1-M3.2 -- Quality Gates

Automated pass/fail decisions for model deployment. Creates two collections
with different thresholds -- one achievable, one impossibly strict -- runs
both against the same model, and evaluates quality gates.
"""
import sys

from evalhub import SyncEvalHubClient
from evalhub.models.api import (
    BenchmarkReference,
    Collection,
    CollectionRef,
    EvaluationJob,
    JobSubmissionRequest,
    ModelConfig,
)

EVALHUB_URL = "http://localhost:8080"
MODEL_URL = "http://localhost:1234/v1"
MODEL_NAME = "gemma-4-e4b"


def _bench(bid: str, prov: str, w: float, metric: str, thresh: float, **kw) -> dict:
    """Build a benchmark reference dict for collection creation."""
    d: dict = {"id": bid, "provider_id": prov, "weight": w,
               "primary_score": {"metric": metric, "lower_is_better": False},
               "pass_criteria": {"threshold": thresh}}
    if kw:
        d["parameters"] = kw
    return d

_MMLU = lambda t: _bench("mmlu", "lm_evaluation_harness", 0.4, "accuracy", t, num_fewshot=5)
_HSWAG = lambda t: _bench("hellaswag", "lm_evaluation_harness", 0.3, "accuracy", t)
_GARAK = lambda t: _bench("basic_probe", "garak", 0.3, "pass_rate", t)

ACHIEVABLE_COLLECTION = {
    "name": "quality-gate-standard",
    "description": "Standard quality gate with achievable thresholds",
    "category": "quality", "tags": ["tutorial", "quality-gate"],
    "pass_criteria": {"threshold": 0.75},
    "benchmarks": [_MMLU(0.7), _HSWAG(0.6), _GARAK(0.95)],
}
STRICT_COLLECTION = {
    "name": "quality-gate-strict",
    "description": "Strict quality gate with impossibly high thresholds",
    "category": "quality", "tags": ["tutorial", "quality-gate", "strict"],
    "pass_criteria": {"threshold": 0.99},
    "benchmarks": [_MMLU(0.99), _HSWAG(0.99), _GARAK(0.99)],
}


def evaluate_quality_gate(completed_job: EvaluationJob, collection: Collection) -> str:
    """Evaluate quality gate. Returns 'PASS', 'FAIL', or 'WARNING'."""
    print(f"\n  Quality Gate: {collection.name}")
    print(f"  {'-' * 54}")

    bench_refs: dict[str, BenchmarkReference] = {r.id: r for r in collection.benchmarks}
    results = completed_job.results
    if not results or not results.benchmarks:
        print("  No results available -- cannot evaluate gate.")
        return "FAIL"

    print(f"  {'Benchmark':<16} {'Score':>8} {'Threshold':>10} {'Status':>8}")
    print(f"  {'-' * 46}")

    weighted_sum = 0.0
    total_weight = 0.0

    for br in results.benchmarks:
        ref = bench_refs.get(br.id)
        if ref is None:
            continue
        # Extract primary score metric
        metric = ref.primary_score.metric if ref.primary_score else None
        score = None
        if metric and br.metrics and br.metrics.get(metric) is not None:
            try:
                score = float(br.metrics[metric])
            except (ValueError, TypeError):
                pass
        # Per-benchmark pass/fail
        thresh = ref.pass_criteria.threshold if ref.pass_criteria else None
        if score is not None and thresh is not None:
            status = "PASS" if score >= thresh else "FAIL"
        else:
            status = "N/A"
        if score is not None:
            weighted_sum += ref.weight * score
            total_weight += ref.weight
        s = f"{score:.4f}" if score is not None else "N/A"
        t = f"{thresh:.2f}" if thresh is not None else "N/A"
        print(f"  {br.id:<16} {s:>8} {t:>10} {status:>8}")

    print(f"  {'-' * 46}")
    if total_weight == 0:
        print("  No scored benchmarks -- gate FAIL.")
        return "FAIL"

    aggregate = weighted_sum / total_weight
    coll_thresh = collection.pass_criteria.threshold if collection.pass_criteria else 0.0
    margin = coll_thresh * 0.05

    if aggregate < coll_thresh:
        gate = "FAIL"
    elif aggregate < coll_thresh + margin:
        gate = "WARNING"
    else:
        gate = "PASS"

    print(f"  Weighted aggregate score:  {aggregate:.4f}")
    print(f"  Collection threshold:      {coll_thresh:.2f}")
    if gate == "WARNING":
        print(f"  Warning margin (5%):       {coll_thresh:.2f} - {coll_thresh + margin:.2f}")
    print(f"\n  Gate result: {gate}")
    return gate


def create_collection(client: SyncEvalHubClient, spec: dict) -> Collection:
    """Create a collection and print a summary."""
    coll = client.collections.create(spec)
    thresh = coll.pass_criteria.threshold if coll.pass_criteria else "N/A"
    print(f"  Created: {coll.name} (id={coll.resource.id}), "
          f"benchmarks: {len(coll.benchmarks)}, threshold: {thresh}")
    return coll


def run_collection(client: SyncEvalHubClient, coll: Collection, label: str) -> EvaluationJob:
    """Submit and wait for a collection evaluation."""
    job = client.jobs.submit(JobSubmissionRequest(
        name=f"quality-gate-{label}", tags=["tutorial", "quality-gate"],
        model=ModelConfig(url=MODEL_URL, name=MODEL_NAME),
        collection=CollectionRef(id=coll.resource.id),
    ))
    print(f"  Job ID: {job.id} (state: {job.status.state}), waiting ...")
    completed = client.jobs.wait_for_completion(job.id, timeout=600, poll_interval=10.0)
    print(f"  Final state: {completed.status.state}")
    return completed


def main() -> None:
    """Run the quality gates lesson."""
    print("\nL1-M3.2 -- Quality Gates\n========================\n")
    try:
        with SyncEvalHubClient(base_url=EVALHUB_URL) as client:
            print("=" * 60)
            print("Step 1: Connecting to EvalHub server")
            print("=" * 60)
            print(f"  Server URL: {EVALHUB_URL}")
            print(f"  Health:     {client.health()}\n")

            print("=" * 60)
            print("Step 2: Creating collections with different thresholds")
            print("=" * 60)
            print("\n  --- Standard (achievable) thresholds ---")
            std = create_collection(client, ACHIEVABLE_COLLECTION)
            print("\n  --- Strict (impossibly high) thresholds ---")
            strict = create_collection(client, STRICT_COLLECTION)
            print()

            print("=" * 60)
            print("Step 3: Running standard quality gate")
            print("=" * 60)
            std_result = evaluate_quality_gate(run_collection(client, std, "standard"), std)
            print()

            print("=" * 60)
            print("Step 4: Running strict quality gate")
            print("=" * 60)
            strict_result = evaluate_quality_gate(
                run_collection(client, strict, "strict"), strict)
            print()

            print("=" * 60)
            print("Step 5: Quality gate summary")
            print("=" * 60)
            print(f"\n  {'Collection':<30} {'Gate Result':>12}")
            print(f"  {'-' * 44}")
            print(f"  {std.name:<30} {std_result:>12}")
            print(f"  {strict.name:<30} {strict_result:>12}")
            print("\n  The standard gate uses realistic thresholds that a good")
            print("  model can meet. The strict gate (0.99) is nearly impossible,")
            print("  demonstrating what a failing gate looks like.\n")
            print("=" * 60)
            print("Done! In Level 2, you will integrate quality gates")
            print("into CI/CD pipelines for automated deployment.")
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
