"""L2-M4.2 — Scaling and Audit Trail.

Consolidates Kueue GPU scheduling, protected model server authentication,
and immutable audit trail (OCI, MLflow, Prometheus) into one lesson.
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
    ModelAuth,
    ModelConfig,
    OCICoordinates,
    QueueConfig,
)

EVALHUB_URL = "http://localhost:8080"
MODEL_URL = "http://localhost:1234/v1"
MODEL_NAME = "gemma-4-e4b"


def print_header(title: str) -> None:
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


# ── Part 1: Kueue Integration ───────────────────────────────


def show_kueue_config() -> None:
    """Print Kueue queue hierarchy and provider resource requirements."""
    print_header("Part 1: Kueue Integration for GPU Scheduling")
    print("\n  Queue hierarchy:")
    print("    ClusterQueue 'gpu-cluster-queue' (4x A100, fair sharing)")
    print("      -> LocalQueue 'prod-eval-queue'  (high priority)")
    print("      -> LocalQueue 'pr-eval-queue'    (low priority)")
    print("\n  Resource requirements by provider:")
    for prov, gpu, desc in [
        ("lm_evaluation_harness", "1-2x A100 80GB", "Loads model weights"),
        ("garak",                 "0 (endpoint)",    "Queries model endpoint"),
        ("guidellm",              "0 (endpoint)",    "Benchmarks throughput"),
        ("lighteval",             "1x A100 80GB",    "Loads model weights"),
    ]:
        print(f"    {prov:<25} GPU: {gpu:<15} {desc}")


def submit_queued_jobs(client: SyncEvalHubClient) -> list[str]:
    """Submit jobs with different queue priorities."""
    print_header("Submitting Jobs with Queue Assignment")
    job_ids: list[str] = []
    for name, queue, label, bm_id, tags in [
        ("prod-eval-mmlu", "prod-eval-queue", "HIGH", "mmlu",
         [ExperimentTag(key="priority", value="high")]),
        ("pr-eval-hellaswag", "pr-eval-queue", "LOW", "hellaswag",
         [ExperimentTag(key="priority", value="low")]),
    ]:
        print(f"\n  [{label} PRIORITY] Submitting {name}...")
        job = client.jobs.submit(JobSubmissionRequest(
            name=name,
            model=ModelConfig(url=MODEL_URL, name=MODEL_NAME),
            benchmarks=[BenchmarkConfig(id=bm_id, provider_id="lm_evaluation_harness")],
            queue=QueueConfig(kind="LocalQueue", name=queue),
            experiment=ExperimentConfig(name="kueue-demo", tags=tags),
        ))
        print(f"    Job: {job.id}  queue={queue}  status={job.status}")
        job_ids.append(job.id)
    return job_ids


# ── Part 2: Protected Model Servers ─────────────────────────


def show_auth_modes() -> None:
    """Print the three authentication modes."""
    print_header("Part 2: Protected Model Server Authentication")
    for mode, auth, use_case in [
        ("No Auth", "None", "Dev/test, local endpoints (LMStudio, vLLM)"),
        ("ServiceAccount", 'ModelAuth(secret_ref="sa-token-secret")',
         "OpenShift AI / Authorino (auto-rotated)"),
        ("API Key", 'ModelAuth(secret_ref="api-key-secret")',
         "External APIs -- OpenAI, Anthropic (manual rotation)"),
    ]:
        print(f"\n  {mode}")
        print(f"    Auth:  {auth}")
        print(f"    Use:   {use_case}")


def submit_auth_demo_jobs(client: SyncEvalHubClient) -> None:
    """Submit one job per auth mode."""
    print_header("Submitting Jobs with Different Auth Modes")
    models = [
        ("no_auth", ModelConfig(url=MODEL_URL, name=MODEL_NAME)),
        ("serviceaccount", ModelConfig(
            url="https://model.apps.cluster.example.com/v1",
            name="prod-model-authorino",
            auth=ModelAuth(secret_ref="sa-token-secret"))),
        ("api_key", ModelConfig(
            url="https://api.openai.com/v1", name="gpt-4o",
            auth=ModelAuth(secret_ref="api-key-secret"))),
    ]
    bm = BenchmarkConfig(id="mmlu", provider_id="lm_evaluation_harness")
    for mode_key, model in models:
        auth_str = "None" if model.auth is None else f"secret_ref={model.auth.secret_ref!r}"
        job = client.jobs.submit(JobSubmissionRequest(
            name=f"auth-demo-{mode_key}", model=model, benchmarks=[bm],
            experiment=ExperimentConfig(
                name="auth-comparison",
                tags=[ExperimentTag(key="auth_mode", value=mode_key)]),
        ))
        print(f"  [{mode_key}] {model.name} auth={auth_str} -> {job.id}")


# ── Part 3: Immutability and Audit Trail ────────────────────


def submit_with_oci_export(client: SyncEvalHubClient) -> str:
    """Submit a job with OCI export for immutable audit trail."""
    print_header("Part 3: Immutable Audit Trail via OCI")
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
        ],
    )
    job = client.jobs.submit(JobSubmissionRequest(
        name=f"audit-trail-{now.strftime('%H%M%S')}",
        model=ModelConfig(url=MODEL_URL, name=MODEL_NAME),
        benchmarks=[BenchmarkConfig(id="mmlu", provider_id="lm_evaluation_harness")],
        exports=EvaluationExports(oci=EvaluationExportsOCI(coordinates=oci)),
        experiment=experiment,
    ))
    print(f"  Job: {job.id}")
    print(f"  OCI: {oci.oci_host}/{oci.oci_repository}:{oci.oci_tag}")
    print(f"  Experiment: {experiment.name} ({len(experiment.tags)} audit tags)")
    return job.id


def show_observability() -> None:
    """Print OCI structure, MLflow tracking, and Prometheus metrics."""
    print_header("Observability: OCI + MLflow + Prometheus")
    print("\n  OCI artifact layers:")
    print("    Layer 1: evaluation-config.json (benchmarks, model, params)")
    print("    Layer 2: results.json (scores, metrics, per-example data)")
    print("    Layer 3: metadata.json (timestamps, evaluator, git SHA)")
    print("    Digest: SHA256 content-addressable -> tamper-proof\n")
    print("  MLflow experiment tracking (http://localhost:5000):")
    print(f"    {'Run':<8} {'Date':<12} {'Model':<15} {'MMLU':<8} {'Safety'}")
    for run, date, model, mmlu, safety in [
        ("run-1", "2026-06-01", MODEL_NAME, "0.72", "0.96"),
        ("run-2", "2026-06-15", MODEL_NAME, "0.74", "0.95"),
        ("run-3", "2026-07-01", MODEL_NAME, "0.78", "0.97"),
    ]:
        print(f"    {run:<8} {date:<12} {model:<15} {mmlu:<8} {safety}")
    print("\n  Prometheus metrics (GET /metrics):")
    for metric, val in [
        ('evalhub_evaluation_runs_total{provider="lm_eval"}', "142"),
        ('evalhub_evaluation_pass_rate{collection="prod"}', "0.87"),
    ]:
        print(f"    {metric}  {val}")


def show_compliance() -> None:
    """Print compliance use cases."""
    print_header("Compliance Use Cases")
    for q, a in [
        ("WHAT evaluated?", "Model identity + version (MLflow tags)"),
        ("HOW evaluated?", "Benchmarks, params, provider (OCI layer 1)"),
        ("WHAT results?", "Scores, pass/fail (OCI layer 2)"),
        ("WHEN / by WHOM?", "Timestamps, evaluator, git SHA (OCI layer 3)"),
        ("Tamper-proof?", "OCI digest verification"),
        ("Trends?", "Prometheus + Grafana dashboards"),
    ]:
        print(f"  {q:<20} {a}")
    print("\n  Applicable to: EU AI Act, SOC 2, internal governance.")


# ── Main ─────────────────────────────────────────────────────


def main() -> None:
    """Run the scaling and audit trail lesson."""
    print_header("L2-M4.2 — Scaling and Audit Trail")
    show_kueue_config()
    show_auth_modes()

    print_header("Connecting to EvalHub server...")
    try:
        with SyncEvalHubClient(base_url=EVALHUB_URL) as client:
            print(f"  Connected to {EVALHUB_URL}")
            submit_queued_jobs(client)
            submit_auth_demo_jobs(client)
            submit_with_oci_export(client)
    except Exception as e:
        print(f"\n  Could not connect to EvalHub at {EVALHUB_URL}: {e}")
        print("  Start the server: cd infra && docker compose up -d")

    show_observability()
    show_compliance()
    print_header("Done")
    print("  This concludes the EvalHub tutorial.\n")


if __name__ == "__main__":
    main()
