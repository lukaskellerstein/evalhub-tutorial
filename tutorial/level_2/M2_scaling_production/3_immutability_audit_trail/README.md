# L2-M2.3 — Immutability and Audit Trail

**Level:** Practitioner
**Duration:** 30 min

## Overview

This lesson demonstrates how EvalHub creates an immutable, auditable record of every evaluation. You will learn how OCI artifact storage, MLflow experiment tracking, and Prometheus metrics work together to provide a tamper-proof audit trail for compliance, governance, and trend analysis.

## Prerequisites

- Completed: L1-M2.1 (Your First Evaluation), L1-M3.2 (Quality Gates), L2-M2.2 (Protected Model Servers)
- EvalHub server running (see `infra/README.md`)

## Concepts

### OCI Artifacts: Immutable Evaluation Records

Every evaluation result in EvalHub can be exported as an OCI (Open Container Initiative) artifact. OCI is the same standard used for container images, which means evaluation results are:

- **Content-addressable** — the artifact's digest is a SHA256 hash of its content, so any modification changes the digest.
- **Versioned** — each evaluation creates a new tagged artifact in the registry.
- **Portable** — standard OCI format works with any container registry (Quay, Docker Hub, ECR, etc.).
- **Tamper-proof** — you can verify that results have not been altered by checking the digest.

An OCI evaluation artifact contains multiple layers: the evaluation configuration (which benchmarks, which model, what parameters), the results (scores, metrics, per-example outputs), and metadata (timestamps, evaluator identity, git SHA).

### Audit Trail: Who Evaluated What, When?

EvalHub tracks every evaluation run with structured metadata. By attaching tags to experiment configurations, you create a searchable audit trail:

| Tag | Purpose |
|-----|---------|
| `model_version` | Which version of the model was evaluated |
| `evaluator` | Who or what triggered the evaluation (CI pipeline, manual, agent) |
| `trigger` | Why the evaluation ran (pre-deployment, nightly, PR) |
| `git_sha` | Trace results back to the exact code state |
| `date` | When the evaluation was performed |

### MLflow Experiment Tracking

MLflow stores every evaluation as a tracked experiment run. This gives you:

- **Structured history** — browse all evaluation runs for a model over time.
- **Tag-based filtering** — find all pre-deployment evaluations, or all evaluations for a specific model version.
- **Metric comparison** — compare scores across runs side by side.
- **Artifact storage** — detailed results and logs attached to each run.

### Prometheus Metrics and Grafana

EvalHub exposes a `/metrics` endpoint with Prometheus-format metrics:

- `evalhub_evaluation_runs_total` — total runs by provider and status.
- `evalhub_evaluation_duration_seconds` — how long evaluations take.
- `evalhub_evaluation_pass_rate` — quality gate pass rates by collection.

These metrics feed into Grafana dashboards for real-time monitoring of evaluation trends, failure rates, and performance over time.

### Compliance Use Cases

The combination of OCI artifacts, MLflow tracking, and Prometheus metrics addresses several regulatory and governance requirements:

- **EU AI Act** — prove model quality through documented evaluation history.
- **SOC 2** — demonstrate evaluation controls and change tracking.
- **Internal governance** — model approval workflows backed by evidence.
- **Regression detection** — track quality trends and catch degradation early.

## Step-by-Step

### Step 1: Submit a Job with OCI Export Configuration

The lesson submits an evaluation job that includes OCI export coordinates and rich experiment tags. The `OCICoordinates` specify where the immutable artifact will be stored, and `ExperimentConfig` tags attach audit metadata.

```python
from evalhub.models.api import (
    EvaluationExports, EvaluationExportsOCI, ExperimentConfig,
    ExperimentTag, JobSubmissionRequest, ModelConfig,
    BenchmarkConfig, OCICoordinates,
)

oci_coordinates = OCICoordinates(
    oci_host="registry.example.com",
    oci_repository="evaluations/production",
    oci_tag="eval-20260704-100000",
    oci_subject="my-model",
    annotations={
        "com.evalhub.model": "my-model",
        "com.evalhub.evaluator": "ci-pipeline",
    },
)

experiment = ExperimentConfig(
    name="production-readiness",
    tags=[
        ExperimentTag(key="model_version", value="v2.1.0"),
        ExperimentTag(key="evaluator", value="ci-pipeline"),
        ExperimentTag(key="trigger", value="pre-deployment"),
        ExperimentTag(key="git_sha", value="abc123def456"),
    ],
)

request = JobSubmissionRequest(
    name="audit-trail-demo",
    model=ModelConfig(url="http://model:8000/v1", name="my-model"),
    benchmarks=[BenchmarkConfig(id="mmlu", provider_id="lm_evaluation_harness")],
    exports=EvaluationExports(oci=EvaluationExportsOCI(coordinates=oci_coordinates)),
    experiment=experiment,
)
```

### Step 2: Review MLflow Experiment Tracking

Results are stored in MLflow under the experiment name, with all tags searchable. Open the MLflow UI at `http://localhost:5000` to browse evaluation history.

### Step 3: Understand OCI Artifact Structure

Each OCI artifact contains the full evaluation record in separate layers: configuration, results, and metadata. The artifact digest provides tamper-proof verification.

### Step 4: Prometheus Metrics for Monitoring

EvalHub exposes metrics at `GET /metrics` that Prometheus can scrape. These metrics track run counts, durations, and pass rates.

### Step 5: Grafana Dashboard

A Grafana panel configuration is printed showing how to visualize evaluation pass rates over time. Additional panels can track failure rates, duration trends, and score distributions.

### Step 6: Evaluation History

The lesson lists past evaluation jobs to show the audit trail that builds up over time — each job records what was evaluated, by whom, and what the results were.

### Step 7: Compliance Use Cases

The lesson maps the audit trail components to specific regulatory and governance requirements, showing how EvalHub provides the evidence needed for compliance.

## Running the Lesson

```bash
cd tutorial/level_2/M2_scaling_production/3_immutability_audit_trail
uv sync
uv run python main.py
```

## Expected Output

```
============================================================
L2-M2.3 — Immutability and Audit Trail
============================================================
  Connected to EvalHub: {'status': 'ok'}

============================================================
Step 1: Submit Evaluation with OCI Export
============================================================

  Every evaluation result can be exported as an immutable OCI
  artifact. ...

  Job submitted: <job-id>
  Name:          audit-trail-demo-...
  OCI host:      registry.example.com
  OCI repo:      evaluations/production
  OCI tag:       eval-20260704-...
  Experiment:    production-readiness
  Tags:          6 audit tags attached

============================================================
Step 2: MLflow Experiment Tracking
============================================================
  ...

============================================================
Step 3: OCI Artifact Storage
============================================================
  ...

============================================================
Step 4: Prometheus Metrics
============================================================
  ...

============================================================
Step 5: Grafana Dashboard for Evaluation Trends
============================================================
  ...

============================================================
Step 6: Evaluation History (Audit Trail)
============================================================
  Found N evaluation job(s):
  ...

============================================================
Step 7: Compliance and Regulatory Use Cases
============================================================
  ...

============================================================
Done
============================================================
  You have learned how EvalHub provides immutability and
  audit trails via OCI artifacts, MLflow, and Prometheus.
  Next up: L2-M2.4 — Agent and RAG Evaluation.
```

## Key Takeaways

- OCI artifacts make evaluation results **immutable and tamper-proof** — any modification changes the content-addressable digest.
- Rich **experiment tags** in MLflow create a searchable audit trail: who evaluated what, when, and why.
- **Prometheus metrics** enable real-time monitoring of evaluation trends, pass rates, and failure rates.
- **Grafana dashboards** visualize evaluation health over time for operational awareness.
- Together, these features address **compliance requirements** (EU AI Act, SOC 2) by providing documented, verifiable evidence of model quality.

## Next Steps

In the next lesson, **L2-M2.4 — Agent and RAG Evaluation**, you will evaluate RAG pipelines using RAGAS, build a custom BYOF provider for agent evaluation, and combine model, RAG, and agent evaluations into a single collection. That lesson is the final lesson in the tutorial.
