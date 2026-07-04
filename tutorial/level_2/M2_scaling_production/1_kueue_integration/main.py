"""L2-M2.1 — Kueue Integration for GPU Scheduling.

Demonstrates EvalHub + Kueue for GPU-aware workload scheduling: queue
assignment, priority classes, and resource configuration by provider.
"""

import yaml

from evalhub import SyncEvalHubClient
from evalhub.models.api import (
    BenchmarkConfig,
    ExperimentConfig,
    ExperimentTag,
    JobSubmissionRequest,
    ModelConfig,
    QueueConfig,
)

EVALHUB_URL = "http://localhost:8080"
MODEL_URL = "http://model-endpoint:8000/v1"
MODEL_NAME = "my-model"

CLUSTER_QUEUE = {
    "apiVersion": "kueue.x-k8s.io/v1beta1",
    "kind": "ClusterQueue",
    "metadata": {"name": "gpu-cluster-queue"},
    "spec": {
        "namespaceSelector": {},
        "resourceGroups": [{"coveredResources": ["cpu", "memory", "nvidia.com/gpu"],
            "flavors": [{"name": "gpu-a100", "resources": [
                {"name": "cpu", "nominalQuota": 32},
                {"name": "memory", "nominalQuota": "128Gi"},
                {"name": "nvidia.com/gpu", "nominalQuota": 4}]}]}],
        "fairSharing": {"weight": 1}},
}

LOCAL_QUEUE = {
    "apiVersion": "kueue.x-k8s.io/v1beta1",
    "kind": "LocalQueue",
    "metadata": {"name": "eval-queue", "namespace": "evalhub"},
    "spec": {"clusterQueue": "gpu-cluster-queue"},
}

RESOURCE_FLAVOR = {
    "apiVersion": "kueue.x-k8s.io/v1beta1",
    "kind": "ResourceFlavor",
    "metadata": {"name": "gpu-a100"},
    "spec": {"nodeLabels": {"nvidia.com/gpu.product": "NVIDIA-A100-SXM4-80GB"}},
}

RESOURCE_REQUIREMENTS = {
    "lm_evaluation_harness": ("GPU-intensive: loads model weights", "1-2x A100 80GB"),
    "garak":                 ("Queries endpoint, no local GPU",     "0 (endpoint)"),
    "guidellm":              ("Benchmarks endpoint throughput",     "0 (endpoint)"),
    "lighteval":             ("GPU-intensive: similar to lm-eval",  "1x A100 80GB"),
}


def print_kueue_resources() -> None:
    """Print Kueue resource configuration examples."""
    print("=" * 60)
    print("Kueue Resource Configuration Reference")
    print("=" * 60)
    for name, resource in [("ClusterQueue", CLUSTER_QUEUE),
                           ("LocalQueue", LOCAL_QUEUE),
                           ("ResourceFlavor", RESOURCE_FLAVOR)]:
        print(f"\n--- {name} ---")
        print(yaml.dump(resource, default_flow_style=False, sort_keys=False))


def print_resource_requirements() -> None:
    """Print resource requirements by provider type."""
    print("=" * 60)
    print("Resource Requirements by Provider")
    print("=" * 60)
    for provider, (desc, gpu) in RESOURCE_REQUIREMENTS.items():
        print(f"  {provider:30s} GPU: {gpu:20s} ({desc})")


def submit_job(
    client: SyncEvalHubClient,
    name: str,
    benchmarks: list[BenchmarkConfig],
    queue_name: str,
    label: str,
    tags: list[ExperimentTag] | None = None,
) -> str:
    """Submit a single evaluation job with queue assignment."""
    print(f"\n[{label}] Submitting {name}...")
    job = client.jobs.submit(JobSubmissionRequest(
        name=name,
        model=ModelConfig(url=MODEL_URL, name=MODEL_NAME),
        benchmarks=benchmarks,
        queue=QueueConfig(kind="LocalQueue", name=queue_name),
        experiment=ExperimentConfig(name="kueue-demo", tags=tags or []),
    ))
    bm_ids = ", ".join(b.id for b in benchmarks)
    print(f"  Job ID:     {job.id}")
    print(f"  Queue:      {queue_name} (LocalQueue)")
    print(f"  Benchmarks: {bm_ids}")
    print(f"  Status:     {job.status}")
    return job.id


def submit_evaluation_jobs(client: SyncEvalHubClient) -> list[str]:
    """Submit evaluation jobs with different queue configurations."""
    print("=" * 60)
    print("Step 1: Submitting Jobs with Kueue Queue Assignment")
    print("=" * 60)

    ids: list[str] = []

    ids.append(submit_job(
        client, "prod-eval-mmlu",
        [BenchmarkConfig(id="mmlu", provider_id="lm_evaluation_harness",
                         parameters={"num_fewshot": 5})],
        "prod-eval-queue", "HIGH PRIORITY",
        [ExperimentTag(key="priority", value="high"),
         ExperimentTag(key="trigger", value="pre-deploy")],
    ))

    ids.append(submit_job(
        client, "pr-eval-hellaswag",
        [BenchmarkConfig(id="hellaswag", provider_id="lm_evaluation_harness")],
        "pr-eval-queue", "LOW PRIORITY",
        [ExperimentTag(key="priority", value="low"),
         ExperimentTag(key="trigger", value="pull-request")],
    ))

    ids.append(submit_job(
        client, "batch-eval-multi",
        [BenchmarkConfig(id="mmlu", provider_id="lm_evaluation_harness"),
         BenchmarkConfig(id="hellaswag", provider_id="lm_evaluation_harness")],
        "prod-eval-queue", "BATCH",
    ))

    return ids


def monitor_jobs(client: SyncEvalHubClient, job_ids: list[str]) -> None:
    """Monitor submitted jobs to observe queuing behavior."""
    print()
    print("=" * 60)
    print("Step 2: Monitoring Queue Behavior")
    print("=" * 60)
    for job_id in job_ids:
        job = client.jobs.get(job_id)
        print(f"  {job.id}  {job.name:30s}  {job.status}")


def print_scheduling_summary() -> None:
    """Print a summary of how Kueue scheduling works with EvalHub."""
    print()
    print("=" * 60)
    print("Summary: Kueue Scheduling with EvalHub")
    print("=" * 60)
    print("""
  Flow: submit with QueueConfig -> Kueue holds until GPU quota
  available -> pod runs -> results flow back to EvalHub

  Benefits: GPU fair sharing, priority scheduling, quota mgmt

  Queue hierarchy:
    ClusterQueue (cluster-wide GPU quota)
      -> LocalQueue "prod-eval-queue" (high priority)
      -> LocalQueue "pr-eval-queue"   (low priority)
      -> LocalQueue "nightly-queue"   (batch, lowest priority)
""")


def main() -> None:
    """Run the Kueue integration lesson."""
    print()
    print("=" * 60)
    print("L2-M2.1 -- Kueue Integration for GPU Scheduling")
    print("=" * 60)

    print_kueue_resources()
    print_resource_requirements()

    print()
    print("=" * 60)
    print("Connecting to EvalHub server...")
    print("=" * 60)
    try:
        with SyncEvalHubClient(base_url=EVALHUB_URL) as client:
            print(f"  Connected to {EVALHUB_URL}")
            job_ids = submit_evaluation_jobs(client)
            monitor_jobs(client, job_ids)
    except Exception as e:
        print(f"\n  Could not connect to EvalHub at {EVALHUB_URL}: {e}")
        print("  Make sure the EvalHub server is running (see infra/README.md).")
        print("  The Kueue resource examples above are still valid reference.")

    print_scheduling_summary()
    print("Done.")


if __name__ == "__main__":
    main()
