# L2-M2.1 — Kueue Integration for GPU Scheduling

**Level:** Practitioner
**Duration:** 45 min

## Overview

GPU resources are scarce and expensive. When multiple teams run evaluations alongside model training and serving, contention for GPUs becomes a bottleneck. This lesson shows how EvalHub integrates with Kueue — the Kubernetes-native workload queuing system — to schedule evaluation jobs fairly and efficiently across a shared GPU cluster.

## Prerequisites

- Completed: L1-M2 (Running Evaluations), L2-M1 (Evaluation-Driven Development)
- EvalHub server running (see `infra/README.md`)
- Familiarity with Kubernetes resource concepts (pods, resource requests/limits)

## Concepts

### The Problem: GPU Contention

In a production Kubernetes cluster, GPUs are shared between:
- **Model serving** (inference endpoints)
- **Model training** (fine-tuning jobs)
- **Evaluations** (benchmarking and quality checks)

Without coordination, an evaluation batch can starve model serving of GPUs, causing inference latency spikes. Conversely, always deferring evaluations means quality gates never complete on time.

### Kueue: Kubernetes-Native Workload Queuing

Kueue solves this with three key abstractions:

| Resource | Purpose |
|----------|---------|
| **ResourceFlavor** | Describes a class of hardware (e.g., A100 80GB GPUs) |
| **ClusterQueue** | Cluster-wide GPU quota — how many GPUs each workload type can consume |
| **LocalQueue** | Namespace-scoped queue that maps to a ClusterQueue — what users submit to |

### How EvalHub Uses Kueue

When you submit an evaluation job with a `QueueConfig`, EvalHub:

1. Creates a Kubernetes Job annotated with the Kueue queue name
2. Kueue holds the job until GPU quota is available in that queue
3. When admitted, the evaluation pod runs and results flow back to EvalHub
4. On completion, the GPU quota is released for other workloads

### Priority and Fair Sharing

Kueue supports priority classes so you can ensure critical evaluations run first:

- **Production gates** (pre-deployment): high priority, `prod-eval-queue`
- **PR checks** (developer workflow): low priority, `pr-eval-queue`
- **Nightly batches** (regression testing): lowest priority, `nightly-queue`

Fair sharing prevents any single queue from consuming all GPUs indefinitely.

### Resource Requirements by Provider

Different evaluation providers have very different resource needs. In L1-M2.2 you learned about benchmark providers. Here is how their resource requirements differ:

| Provider | GPU Needs | Why |
|----------|-----------|-----|
| `lm_evaluation_harness` | 1-2x A100 | Loads model weights for local inference |
| `garak` | None (endpoint) | Sends adversarial prompts to a running model server |
| `guidellm` | None (endpoint) | Benchmarks inference throughput against a model endpoint |
| `lighteval` | 1x A100 | Loads model weights, similar to lm-eval |

This means Kueue queue configuration should account for the mix of providers in your evaluation workload.

## Step-by-Step

### Step 1: Configure Kueue Resources

Before EvalHub can use Kueue, a cluster admin creates the queue hierarchy. The lesson prints the YAML for these resources:

- A `ResourceFlavor` identifying A100 GPUs
- A `ClusterQueue` with GPU quota (e.g., 4 GPUs total for evaluations)
- A `LocalQueue` in the `evalhub` namespace

```python
CLUSTER_QUEUE = {
    "apiVersion": "kueue.x-k8s.io/v1beta1",
    "kind": "ClusterQueue",
    "metadata": {"name": "gpu-cluster-queue"},
    "spec": {
        "resourceGroups": [{
            "coveredResources": ["cpu", "memory", "nvidia.com/gpu"],
            "flavors": [{
                "name": "gpu-a100",
                "resources": [
                    {"name": "nvidia.com/gpu", "nominalQuota": 4},
                ],
            }],
        }],
    },
}
```

### Step 2: Submit Jobs with Queue Assignment

When submitting an evaluation through the SDK, pass a `QueueConfig` to assign the job to a specific Kueue LocalQueue:

```python
from evalhub.models.api import QueueConfig

job = client.jobs.submit(
    JobSubmissionRequest(
        name="prod-eval-mmlu",
        model=ModelConfig(url=MODEL_URL, name=MODEL_NAME),
        benchmarks=[
            BenchmarkConfig(id="mmlu", provider_id="lm_evaluation_harness"),
        ],
        queue=QueueConfig(
            kind="LocalQueue",
            name="prod-eval-queue",
        ),
    )
)
```

The `kind` field specifies the Kueue resource type (typically `LocalQueue`), and `name` references the queue created by the cluster admin.

### Step 3: Use Priority to Differentiate Workloads

Submit a high-priority production evaluation and a low-priority PR evaluation to different queues:

```python
# High priority — production gate
prod_job = client.jobs.submit(JobSubmissionRequest(
    name="prod-eval-mmlu",
    queue=QueueConfig(kind="LocalQueue", name="prod-eval-queue"),
    ...
))

# Low priority — PR check
pr_job = client.jobs.submit(JobSubmissionRequest(
    name="pr-eval-hellaswag",
    queue=QueueConfig(kind="LocalQueue", name="pr-eval-queue"),
    ...
))
```

Kueue will admit the production job first when GPUs are scarce.

### Step 4: Monitor Queuing Behavior

After submission, check job status to see whether jobs are queued, admitted, or running:

```python
job = client.jobs.get(job_id)
print(f"Status: {job.status}")  # e.g., "pending", "running", "completed"
```

When GPU quota is full, jobs remain in `pending` status until capacity frees up.

## Running the Lesson

```bash
cd tutorial/level_2/M2_scaling_production/1_kueue_integration
uv sync
uv run python main.py
```

## Expected Output

```
============================================================
L2-M2.1 -- Kueue Integration for GPU Scheduling
============================================================
============================================================
Kueue Resource Configuration Reference
============================================================

--- ClusterQueue ---
apiVersion: kueue.x-k8s.io/v1beta1
kind: ClusterQueue
metadata:
  name: gpu-cluster-queue
...

============================================================
Resource Requirements by Provider
============================================================

  lm_evaluation_harness:
    description          GPU-intensive: loads model weights for inference
    typical_gpu          1-2x A100 80GB
    ...

============================================================
Connecting to EvalHub server...
============================================================
  Connected to http://localhost:8080

============================================================
Step 1: Submitting Jobs with Kueue Queue Assignment
============================================================

[HIGH PRIORITY] Submitting production evaluation...
  Job ID:    abc-123
  Queue:     prod-eval-queue (LocalQueue)
  Priority:  HIGH (production gate)
  Status:    pending

[LOW PRIORITY] Submitting PR evaluation...
  Job ID:    def-456
  Queue:     pr-eval-queue (LocalQueue)
  Priority:  LOW (PR check)
  Status:    pending

[BATCH] Submitting concurrent multi-benchmark evaluation...
  Job ID:    ghi-789
  Queue:     prod-eval-queue (LocalQueue)
  Benchmarks: mmlu, hellaswag
  Status:    pending

============================================================
Step 2: Monitoring Queue Behavior
============================================================
  ...

============================================================
Summary: Kueue Scheduling with EvalHub
============================================================
  ...
```

## Key Takeaways

- EvalHub integrates with Kueue via `QueueConfig` on `JobSubmissionRequest` to enable GPU-aware scheduling.
- Kueue uses three abstractions: `ResourceFlavor` (hardware types), `ClusterQueue` (cluster-wide quota), and `LocalQueue` (namespace-scoped submission point).
- Priority queues ensure production evaluation gates run before lower-priority PR checks.
- Different evaluation providers have vastly different GPU requirements — `lm_evaluation_harness` and `lighteval` need GPUs, while `garak` and `guidellm` only need network access to a model endpoint.
- Fair sharing prevents evaluation workloads from starving model serving or training.

## Next Steps

In [L2-M2.2 — Protected Model Servers](../2_protected_model_servers/), you will learn how to connect EvalHub to production model endpoints that require authentication, including Authorino-protected OpenShift AI models and external APIs.
