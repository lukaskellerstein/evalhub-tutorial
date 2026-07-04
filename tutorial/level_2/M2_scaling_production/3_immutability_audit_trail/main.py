"""
L2-M2.3 — Immutability and Audit Trail

Demonstrates how EvalHub stores evaluation results as immutable OCI
artifacts, tracks experiments in MLflow, and exposes Prometheus metrics.
"""

import json
from datetime import datetime, timezone

from evalhub import SyncEvalHubClient
from evalhub.models.api import (
    BenchmarkConfig,
    EvaluationExports,
    EvaluationExportsOCI,
    ExperimentConfig,
    ExperimentTag,
    JobSubmissionRequest,
    ModelConfig,
    OCICoordinates,
)

EVALHUB_URL = "http://localhost:8080"
MODEL_URL = "http://model-endpoint:8000/v1"
MODEL_NAME = "my-model"


def print_header(title: str) -> None:
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def submit_job_with_oci_export(client: SyncEvalHubClient) -> str:
    """Submit an evaluation job with OCI export and audit tags."""
    print_header("Step 1: Submit Evaluation with OCI Export")
    print("  OCI artifacts create a tamper-proof record of every evaluation.")

    now = datetime.now(timezone.utc)
    oci = OCICoordinates(
        oci_host="registry.example.com",
        oci_repository="evaluations/production",
        oci_tag=f"eval-{now.strftime('%Y%m%d-%H%M%S')}",
        oci_subject=MODEL_NAME,
        annotations={
            "org.opencontainers.image.created": now.isoformat(),
            "com.evalhub.model": MODEL_NAME,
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
            ExperimentTag(key="date", value=now.strftime("%Y-%m-%d")),
        ],
    )
    request = JobSubmissionRequest(
        name=f"audit-trail-demo-{now.strftime('%H%M%S')}",
        model=ModelConfig(url=MODEL_URL, name=MODEL_NAME),
        benchmarks=[
            BenchmarkConfig(id="mmlu", provider_id="lm_evaluation_harness"),
            BenchmarkConfig(id="hellaswag", provider_id="lm_evaluation_harness"),
        ],
        exports=EvaluationExports(oci=EvaluationExportsOCI(coordinates=oci)),
        experiment=experiment,
    )
    job = client.jobs.submit(request)

    print(f"  Job submitted: {job.id}")
    print(f"  OCI:           {oci.oci_host}/{oci.oci_repository}:{oci.oci_tag}")
    print(f"  Experiment:    {experiment.name} ({len(experiment.tags)} tags)")
    return job.id


def show_mlflow_tracking() -> None:
    """Show how MLflow tracks evaluation results for audit."""
    print_header("Step 2: MLflow Experiment Tracking")
    print("  Every run is stored under its experiment name with tags:\n")
    rows = [
        ("run-1", "2026-06-01", "v2.0.0", "0.72", "0.96"),
        ("run-2", "2026-06-15", "v2.0.1", "0.74", "0.95"),
        ("run-3", "2026-07-01", "v2.1.0", "0.78", "0.97"),
    ]
    print(f"  {'Run':<8} {'Date':<12} {'Model':<10} {'MMLU':<8} {'Safety'}")
    for r in rows:
        print(f"  {r[0]:<8} {r[1]:<12} {r[2]:<10} {r[3]:<8} {r[4]}")
    print("\n  Tags (model_version, evaluator, trigger, git_sha) enable")
    print("  filtering and tracing results back to exact code state.")
    print("  MLflow UI: http://localhost:5000")


def show_oci_and_prometheus() -> None:
    """Explain OCI structure and Prometheus metrics."""
    print_header("Step 3: OCI Artifact Structure")
    print("  Each OCI artifact contains:")
    print("    Layer 1: evaluation-config.json (benchmarks, model, params)")
    print("    Layer 2: results.json (scores, metrics, per-example data)")
    print("    Layer 3: metadata.json (timestamps, evaluator, git SHA)")
    print("  Content-addressable digest = SHA256 -> tamper-proof\n")

    print_header("Step 4: Prometheus Metrics")
    metrics = [
        ('evalhub_evaluation_runs_total{provider="lm_eval",status="completed"}', "142"),
        ('evalhub_evaluation_runs_total{provider="garak",status="completed"}', "58"),
        ('evalhub_evaluation_duration_seconds_sum{provider="lm_eval"}', "42150"),
        ('evalhub_evaluation_pass_rate{collection="production-readiness"}', "0.87"),
        ('evalhub_evaluation_pass_rate{collection="safety-certification"}', "0.95"),
    ]
    for name, val in metrics:
        print(f"  {name} {val}")


def show_grafana_dashboard() -> None:
    """Print a Grafana dashboard panel snippet."""
    print_header("Step 5: Grafana Dashboard")
    panel = {
        "title": "Evaluation Pass Rate Over Time",
        "type": "timeseries",
        "datasource": "Prometheus",
        "targets": [
            {"expr": 'evalhub_evaluation_pass_rate{collection="production-readiness"}',
             "legendFormat": "Production Readiness"},
            {"expr": 'evalhub_evaluation_pass_rate{collection="safety-certification"}',
             "legendFormat": "Safety Certification"},
        ],
    }
    print(json.dumps(panel, indent=4))


def list_evaluation_history(client: SyncEvalHubClient) -> None:
    """List past jobs as audit trail."""
    print_header("Step 6: Evaluation History (Audit Trail)")
    jobs = client.jobs.list()
    if not jobs:
        print("  No jobs found yet. Run evaluations to build the trail.")
        return
    print(f"  Found {len(jobs)} job(s):\n")
    for job in jobs[:5]:
        model = job.model.name if job.model else "n/a"
        print(f"  {job.id}  status={job.status}  model={model}")
    if len(jobs) > 5:
        print(f"  ... and {len(jobs) - 5} more")


def show_compliance() -> None:
    """Print compliance use cases."""
    print_header("Step 7: Compliance Use Cases")
    cases = [
        ("WHAT evaluated?", "Model identity and version (MLflow tags)"),
        ("HOW evaluated?", "Benchmarks, params, provider (OCI layer 1)"),
        ("WHAT results?", "Scores, pass/fail, per-example data (OCI layer 2)"),
        ("WHEN and by WHOM?", "Timestamps, evaluator, git SHA (OCI annotations)"),
        ("Tamper-proof?", "OCI digest verification (content-addressable)"),
        ("Trends?", "Prometheus metrics + Grafana dashboards"),
    ]
    for q, a in cases:
        print(f"  {q:<20} {a}")
    print("\n  Applicable to: EU AI Act, SOC 2, internal governance,")
    print("  model approval workflows, regression detection.")


def main() -> None:
    print_header("L2-M2.3 — Immutability and Audit Trail")
    try:
        with SyncEvalHubClient(base_url=EVALHUB_URL) as client:
            print(f"  Connected to EvalHub: {client.health()}")
            submit_job_with_oci_export(client)
            show_mlflow_tracking()
            show_oci_and_prometheus()
            show_grafana_dashboard()
            list_evaluation_history(client)
            show_compliance()
    except Exception as e:
        print(f"\n  ERROR: Could not connect to EvalHub at {EVALHUB_URL}")
        print(f"  Detail: {e}")
        print("  Start the server: cd infra && docker compose up -d")
        return

    print_header("Done")
    print("  Next up: L2-M2.4 — Agent and RAG Evaluation.\n")


if __name__ == "__main__":
    main()
