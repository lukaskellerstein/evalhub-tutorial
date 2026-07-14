# L2-M4.2 — Scaling and Audit Trail

**Level:** Practitioner
**Duration:** 45 min

## Overview

Production evaluation workloads need GPU-aware scheduling, secure model access, and a tamper-proof record of every result. This lesson consolidates three production concerns into one: Kueue integration for GPU scheduling, authentication modes for protected model servers, and the immutable audit trail provided by OCI artifacts, MLflow tracking, and Prometheus metrics.

## Prerequisites

- Completed: L1-M2 (Running Evaluations), L1-M3 (Evaluation Collections), L2-M4.1 (MCP Agent-Driven Evaluation)
- EvalHub server running (see `infra/README.md`)
- LMStudio running with `gemma-4-e4b` at `http://localhost:1234/v1`

## Concepts

### Kueue: GPU-Aware Workload Scheduling

In a production Kubernetes cluster, GPUs are shared between model serving, training, and evaluations. Without coordination, evaluation batches can starve inference of GPUs, or evaluations get stuck waiting indefinitely.

Kueue solves this with three abstractions:

| Resource | Purpose |
|----------|---------|
| **ResourceFlavor** | Describes a class of hardware (e.g., A100 80GB GPUs) |
| **ClusterQueue** | Cluster-wide GPU quota -- how many GPUs each workload type can consume |
| **LocalQueue** | Namespace-scoped queue that maps to a ClusterQueue |

When you submit an evaluation job with a `QueueConfig`, EvalHub creates a Kubernetes Job annotated with the Kueue queue name. Kueue holds the job until GPU quota is available, then admits it. On completion, the quota is released.

Priority classes ensure critical evaluations run first:

- **Production gates** (pre-deployment): high priority, `prod-eval-queue`
- **PR checks** (developer workflow): low priority, `pr-eval-queue`
- **Nightly batches** (regression testing): lowest priority, `nightly-queue`

Different providers have different GPU requirements:

| Provider | GPU Needs | Why |
|----------|-----------|-----|
| `lm_evaluation_harness` | 1-2x A100 | Loads model weights for local inference |
| `garak` | None (endpoint) | Sends adversarial prompts to a running model server |
| `guidellm` | None (endpoint) | Benchmarks inference throughput against a model endpoint |
| `lighteval` | 1x A100 | Loads model weights, similar to lm-eval |

### Protected Model Server Authentication

Production model endpoints are rarely open. EvalHub supports three authentication modes via `ModelAuth` on `ModelConfig`:

| Mode | `ModelAuth` | Use Case | Security |
|------|-------------|----------|----------|
| **No Auth** | `None` | Dev/test, local endpoints | Low |
| **ServiceAccount** | `ModelAuth(secret_ref="sa-token-secret")` | OpenShift AI models (Authorino) | High -- auto-rotated |
| **API Key** | `ModelAuth(secret_ref="api-key-secret")` | External APIs (OpenAI, Anthropic) | Medium -- manual rotation |

The `secret_ref` field references a Kubernetes Secret by name. EvalHub mounts it into the evaluation pod at runtime. For Authorino-protected endpoints, the Secret contains a ServiceAccount token that Kubernetes auto-rotates. For external APIs, the Secret contains the API key.

### Immutable Audit Trail

EvalHub creates a tamper-proof record of every evaluation through three systems:

**OCI Artifacts** -- Evaluation results are exported as OCI (Open Container Initiative) artifacts to any container registry. Each artifact contains:
- Layer 1: evaluation configuration (benchmarks, model, parameters)
- Layer 2: results (scores, metrics, per-example data)
- Layer 3: metadata (timestamps, evaluator identity, git SHA)

The content-addressable digest (SHA256) means any modification changes the hash, making tampering detectable.

**MLflow Experiment Tracking** -- Every evaluation run is stored as an MLflow experiment with structured tags for filtering: model version, evaluator, trigger, git SHA. Browse evaluation history at `http://localhost:5000`.

**Prometheus Metrics** -- EvalHub exposes a `/metrics` endpoint with:
- `evalhub_evaluation_runs_total` -- total runs by provider and status
- `evalhub_evaluation_duration_seconds` -- how long evaluations take
- `evalhub_evaluation_pass_rate` -- quality gate pass rates by collection

These feed into Grafana dashboards for real-time monitoring.

### Compliance

Together, OCI artifacts, MLflow tracking, and Prometheus metrics address regulatory requirements:
- **EU AI Act** -- documented evaluation history
- **SOC 2** -- evaluation controls and change tracking
- **Internal governance** -- model approval workflows backed by evidence
- **Regression detection** -- trend monitoring catches degradation early

## Step-by-Step

### Step 1: Kueue Queue Configuration

The lesson prints the YAML for a `ClusterQueue` with GPU quota and shows resource requirements by provider type.

```python
from evalhub.models.api import QueueConfig

job = client.jobs.submit(JobSubmissionRequest(
    name="prod-eval-mmlu",
    model=ModelConfig(url=MODEL_URL, name=MODEL_NAME),
    benchmarks=[BenchmarkConfig(id="mmlu", provider_id="lm_evaluation_harness")],
    queue=QueueConfig(kind="LocalQueue", name="prod-eval-queue"),
))
```

### Step 2: Submit Jobs with Different Priorities

High-priority production evaluation and low-priority PR evaluation are submitted to different queues. Kueue admits the production job first when GPUs are scarce.

### Step 3: Authentication Mode Comparison

Jobs are submitted using all three auth modes: no auth (local LMStudio), ServiceAccount (Authorino), and API key. Each uses the same benchmark to highlight the configuration differences.

```python
from evalhub.models.api import ModelAuth

# No auth (development)
model = ModelConfig(url="http://localhost:1234/v1", name="gemma-4-e4b")

# ServiceAccount (Authorino)
model = ModelConfig(
    url="https://model.apps.cluster.example.com/v1",
    name="prod-model",
    auth=ModelAuth(secret_ref="sa-token-secret"),
)

# API key
model = ModelConfig(
    url="https://api.openai.com/v1",
    name="gpt-4o",
    auth=ModelAuth(secret_ref="api-key-secret"),
)
```

### Step 4: Submit Job with OCI Export

An evaluation job is submitted with `EvaluationExports` configured to push results to an OCI registry. Rich `ExperimentConfig` tags attach audit metadata (model version, evaluator, trigger, git SHA).

```python
from evalhub.models.api import (
    EvaluationExports, EvaluationExportsOCI, OCICoordinates,
)

oci = OCICoordinates(
    oci_host="registry.example.com",
    oci_repository="evaluations/production",
    oci_tag="eval-20260714-100000",
    oci_subject="gemma-4-e4b",
)

request = JobSubmissionRequest(
    ...,
    exports=EvaluationExports(oci=EvaluationExportsOCI(coordinates=oci)),
    experiment=ExperimentConfig(name="production-readiness", tags=[...]),
)
```

### Step 5: Review MLflow, Prometheus, and Compliance

The lesson prints MLflow experiment history, Prometheus metric examples, a Grafana dashboard panel configuration, and maps the audit trail components to compliance use cases.

## Running the Lesson

```bash
cd tutorial/level_2/M4_production_integration/2_scaling_audit_trail
uv sync
uv run python main.py
```

## Expected Output

```
============================================================
L2-M4.2 — Scaling and Audit Trail
============================================================

============================================================
Part 1: Kueue Integration for GPU Scheduling
============================================================
  Kueue queue hierarchy:
    ClusterQueue (cluster-wide GPU quota)
      -> LocalQueue 'prod-eval-queue'  (high priority)
      -> LocalQueue 'pr-eval-queue'    (low priority)
  ...

  Resource requirements by provider:
    lm_evaluation_harness         GPU: 1-2x A100 80GB  Loads model weights locally
    garak                         GPU: 0 (endpoint)    Queries model endpoint, no local GPU
    ...

============================================================
Part 2: Protected Model Server Authentication
============================================================

  No Auth
    ModelAuth:   None
    When to use: Dev/test, local endpoints (LMStudio, vLLM, Ollama)
    Security:    Low -- endpoint is open

  ServiceAccount (Authorino)
    ModelAuth:   ModelAuth(secret_ref="sa-token-secret")
    When to use: OpenShift AI managed models, Authorino-protected endpoints
    Security:    High -- auto-rotated tokens

  API Key
    ModelAuth:   ModelAuth(secret_ref="api-key-secret")
    When to use: External APIs (OpenAI, Anthropic), third-party services
    Security:    Medium -- manual rotation

============================================================
Connecting to EvalHub server...
============================================================
  Connected to http://localhost:8080

============================================================
Submitting Jobs with Queue Assignment
============================================================
  [HIGH PRIORITY] Submitting prod-eval-mmlu...
    Job ID:     <id>
    Queue:      prod-eval-queue
    Benchmarks: mmlu
    Status:     pending

  [LOW PRIORITY] Submitting pr-eval-hellaswag...
    ...

============================================================
Submitting Jobs with Different Auth Modes
============================================================
  [no_auth]
    Model: gemma-4-e4b at http://localhost:1234/v1
    Auth:  None
    Job:   <id>  status=pending

  [serviceaccount]
    ...

  [api_key]
    ...

============================================================
Part 3: Immutable Audit Trail
============================================================
  OCI artifacts create a tamper-proof record of every evaluation.

  Job submitted: <id>
  OCI:           registry.example.com/evaluations/production:eval-...
  Experiment:    production-readiness (5 audit tags)

============================================================
OCI Artifact Structure
============================================================
  Each OCI artifact contains three layers:
  ...

============================================================
MLflow Experiment Tracking
============================================================
  ...

============================================================
Prometheus Metrics
============================================================
  ...

============================================================
Compliance Use Cases
============================================================
  ...

============================================================
Done
============================================================
  This concludes the EvalHub tutorial.
```

## Key Takeaways

- **Kueue** integrates with EvalHub via `QueueConfig` for GPU-aware scheduling with priority classes and fair sharing across evaluation workloads.
- **Three authentication modes** cover the full spectrum: no auth for development, ServiceAccount/Authorino for OpenShift AI, and API keys for external services -- all configured via `ModelAuth(secret_ref=...)`.
- **OCI artifacts** make evaluation results immutable and tamper-proof through content-addressable digests.
- **MLflow experiment tags** create a searchable audit trail: who evaluated what, when, and why.
- **Prometheus metrics** enable real-time monitoring of evaluation trends, and Grafana dashboards provide operational visibility.
- Together, these features address compliance requirements (EU AI Act, SOC 2) by providing documented, verifiable evidence of model quality.

## Next Steps

This is the final lesson of the EvalHub tutorial. You now have the knowledge to:

- Build domain-specific evaluation collections for your AI applications (L1-M3).
- Create custom BYOF providers for any evaluation domain (L1-M4).
- Integrate EvalHub into CI/CD pipelines for automated quality gates (L2-M1).
- Use EvalHub MCP mode for agent-driven evaluation workflows (L2-M4.1).
- Scale evaluations with Kueue and maintain a production audit trail (this lesson).

For production deployment on OpenShift AI, see the [Evaluating AI systems](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/evaluating_ai_systems/index) documentation.
