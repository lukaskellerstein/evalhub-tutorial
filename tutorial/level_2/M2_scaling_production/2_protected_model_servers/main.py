"""L2-M2.2 — Connecting to Protected Model Servers

Demonstrates three authentication modes for connecting EvalHub to model
servers: no auth, ServiceAccount/Authorino, and API key via K8s Secrets.
"""

from evalhub import SyncEvalHubClient
from evalhub.models.api import (
    BenchmarkConfig,
    ExperimentConfig,
    ExperimentTag,
    JobSubmissionRequest,
    ModelAuth,
    ModelConfig,
)

EVALHUB_URL = "http://localhost:8080"

MODELS = {
    "no_auth": {
        "label": "No Authentication",
        "config": ModelConfig(
            url="http://vllm-dev.internal:8000/v1",
            name="dev-model",
        ),
    },
    "serviceaccount": {
        "label": "ServiceAccount / Authorino",
        "config": ModelConfig(
            url="https://model.apps.cluster.example.com/v1",
            name="prod-model-authorino",
            auth=ModelAuth(secret_ref="sa-token-secret"),
        ),
    },
    "api_key": {
        "label": "API Key via K8s Secret",
        "config": ModelConfig(
            url="https://api.openai.com/v1",
            name="gpt-4o",
            auth=ModelAuth(secret_ref="api-key-secret"),
        ),
    },
}

SECRET_YAML = {
    "API Key Secret": (
        "apiVersion: v1\nkind: Secret\nmetadata:\n  name: api-key-secret\n"
        "  namespace: evalhub\ntype: Opaque\nstringData:\n"
        '  api-key: "sk-proj-your-api-key-here"\n'),
    "ServiceAccount Token Secret": (
        "apiVersion: v1\nkind: Secret\nmetadata:\n  name: sa-token-secret\n"
        "  namespace: evalhub\n  annotations:\n"
        "    kubernetes.io/service-account.name: evalhub-evaluator\n"
        "type: kubernetes.io/service-account-token\n"),
}

AUTH_COMPARISON = [
    ("No Auth",
     "None",
     "Dev/test, internal endpoints",
     "Low -- endpoint is open"),
    ("ServiceAccount (Authorino)",
     'ModelAuth(secret_ref="sa-token-secret")',
     "OpenShift AI managed models",
     "High -- auto-rotated tokens"),
    ("API Key",
     'ModelAuth(secret_ref="api-key-secret")',
     "External APIs (OpenAI, Anthropic)",
     "Medium -- manual rotation"),
]


def print_auth_comparison() -> None:
    """Print a comparison table of authentication modes."""
    print("=" * 60)
    print("Authentication Mode Comparison")
    print("=" * 60)
    for mode, auth, use_case, security in AUTH_COMPARISON:
        print(f"\n  {mode}")
        print(f"    ModelAuth:   {auth}")
        print(f"    When to use: {use_case}")
        print(f"    Security:    {security}")


def print_secret_examples() -> None:
    """Print Kubernetes Secret YAML examples."""
    print()
    print("=" * 60)
    print("Kubernetes Secret Configuration Reference")
    print("=" * 60)
    for name, yaml_str in SECRET_YAML.items():
        print(f"\n--- {name} ---")
        print(yaml_str)


def print_network_considerations() -> None:
    """Print TLS and network policy considerations."""
    print("=" * 60)
    print("TLS and Network Considerations")
    print("=" * 60)
    print("""
  TLS: Internal endpoints may use HTTP; external APIs always HTTPS.
  Network Policies: eval pods need egress to the model endpoint.
  Authorino: proxies model endpoint, validates SA token, forwards request.
""")


def submit_jobs_all_auth_modes(client: SyncEvalHubClient) -> None:
    """Submit evaluation jobs using each authentication mode."""
    print("=" * 60)
    print("Step 1: Submitting Jobs with Different Auth Modes")
    print("=" * 60)

    benchmark = BenchmarkConfig(
        id="mmlu", provider_id="lm_evaluation_harness",
        parameters={"num_fewshot": 5},
    )

    for mode_key, entry in MODELS.items():
        model = entry["config"]
        print(f"\n  [{entry['label']}]")
        print(f"    Model URL:  {model.url}")
        print(f"    Model Name: {model.name}")
        auth_str = "None" if model.auth is None else f"secret_ref={model.auth.secret_ref!r}"
        print(f"    Auth:       {auth_str}")

        job = client.jobs.submit(JobSubmissionRequest(
            name=f"auth-demo-{mode_key}",
            model=model,
            benchmarks=[benchmark],
            experiment=ExperimentConfig(
                name="auth-mode-comparison",
                tags=[ExperimentTag(key="auth_mode", value=mode_key)],
            ),
        ))
        print(f"    Job ID:     {job.id}")
        print(f"    Status:     {job.status}")

    print()
    print("=" * 60)
    print("Step 2: Verifying Job Submissions")
    print("=" * 60)
    jobs = client.jobs.list(limit=10)
    print(f"\n  Recent jobs ({len(jobs)} returned):")
    for job in jobs:
        print(f"    {job.id}  {job.name:30s}  {job.status}")


def print_summary() -> None:
    """Print lesson summary."""
    print()
    print("=" * 60)
    print("Summary: Connecting to Protected Model Servers")
    print("=" * 60)
    print("""
  1. No Auth        -> ModelConfig(url=..., name=...)
  2. ServiceAccount -> ModelAuth(secret_ref=...) -- auto-rotated
  3. API Key        -> ModelAuth(secret_ref=...) -- manual rotation

  secret_ref references a K8s Secret. EvalHub mounts it into the
  evaluation pod at runtime.
""")


def main() -> None:
    """Run the protected model servers lesson."""
    print()
    print("=" * 60)
    print("L2-M2.2 -- Connecting to Protected Model Servers")
    print("=" * 60)

    print_auth_comparison()
    print_secret_examples()
    print_network_considerations()

    print("=" * 60)
    print("Connecting to EvalHub server...")
    print("=" * 60)

    try:
        with SyncEvalHubClient(base_url=EVALHUB_URL) as client:
            print(f"  Connected to {EVALHUB_URL}")
            submit_jobs_all_auth_modes(client)
    except Exception as e:
        print(f"\n  Could not connect to EvalHub at {EVALHUB_URL}: {e}")
        print("  Make sure the EvalHub server is running (see infra/README.md).")
        print("  The auth configuration examples above are still valid reference.")

    print_summary()
    print("Done.")


if __name__ == "__main__":
    main()
