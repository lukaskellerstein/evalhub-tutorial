# L2-M2.2 — Connecting to Protected Model Servers

**Level:** Practitioner
**Duration:** 30 min

## Overview

Production model endpoints are rarely open to the world. They sit behind authentication gateways, require API keys, or use Kubernetes service accounts for identity. This lesson shows how to configure EvalHub to evaluate models across all three authentication modes: no auth, ServiceAccount/Authorino, and API keys stored in Kubernetes Secrets.

## Prerequisites

- Completed: L1-M2.1 (First Evaluation — model connection basics), L2-M2.1 (Kueue Integration)
- EvalHub server running (see `infra/README.md`)
- Understanding of Kubernetes Secrets (helpful but not required)

## Concepts

### The Problem: Evaluating Protected Models

In L1-M2.1, you connected to an open model endpoint — no authentication required. That works for development, but production models are protected:

- **OpenShift AI models** use Authorino (an authentication proxy) that requires a ServiceAccount token.
- **External APIs** like OpenAI or Anthropic require an API key.
- **Internal production models** may use mTLS, network policies, or custom auth.

EvalHub handles this through `ModelAuth` on `ModelConfig`, which tells the evaluation pod how to authenticate with the model server.

### Three Authentication Modes

| Mode | `ModelAuth` | Credential Source | Rotation |
|------|-------------|-------------------|----------|
| **No Auth** | `None` | N/A | N/A |
| **ServiceAccount** | `ModelAuth(secret_ref="sa-token-secret")` | K8s SA token (auto-projected) | Automatic |
| **API Key** | `ModelAuth(secret_ref="api-key-secret")` | K8s Secret (manually created) | Manual |

### How It Works

1. You create a Kubernetes Secret containing the credential (token or API key).
2. In `ModelConfig`, you set `auth=ModelAuth(secret_ref="<secret-name>")`.
3. EvalHub mounts the referenced Secret into the evaluation pod.
4. The evaluation framework reads the credential and includes it in requests to the model.

### Authorino Integration (OpenShift AI)

Authorino is the default authentication layer for model serving in OpenShift AI. When a model is deployed with authentication enabled:

1. Authorino sits in front of the model endpoint as a proxy.
2. Incoming requests must include a valid bearer token.
3. EvalHub pods use their ServiceAccount token — automatically projected by Kubernetes.
4. The `secret_ref` points to a Secret of type `kubernetes.io/service-account-token`.

This is the most secure mode: tokens are short-lived and auto-rotated by Kubernetes.

### API Key Authentication

For external model APIs (OpenAI, Anthropic, etc.), you store the API key in a Kubernetes Secret:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: api-key-secret
  namespace: evalhub
type: Opaque
stringData:
  api-key: "sk-proj-your-api-key-here"
```

EvalHub mounts this into the evaluation pod, and the framework reads it to authenticate API requests.

### Network and TLS Considerations

Authentication is only part of the picture. Evaluation pods also need:

- **Network egress**: pods must reach the model endpoint (internal or external).
- **TLS**: external APIs always use HTTPS; internal endpoints may use self-signed certs.
- **Network policies**: restrict evaluation pod egress to only the required endpoints.

## Step-by-Step

### Step 1: No Authentication (Development)

The simplest mode — just provide the model URL and name:

```python
model = ModelConfig(
    url="http://vllm-dev.internal:8000/v1",
    name="dev-model",
)
```

No `auth` field means EvalHub sends requests without credentials. Use this for local development with vLLM, Ollama, or similar.

### Step 2: ServiceAccount / Authorino Authentication

For OpenShift AI models protected by Authorino, reference a ServiceAccount token Secret:

```python
model = ModelConfig(
    url="https://model.apps.cluster.example.com/v1",
    name="prod-model-authorino",
    auth=ModelAuth(secret_ref="sa-token-secret"),
)
```

The cluster admin creates the Secret:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: sa-token-secret
  namespace: evalhub
  annotations:
    kubernetes.io/service-account.name: evalhub-evaluator
type: kubernetes.io/service-account-token
```

Kubernetes automatically populates the Secret with a signed JWT token for the `evalhub-evaluator` ServiceAccount.

### Step 3: API Key Authentication

For external APIs, create a Secret with the API key and reference it:

```python
model = ModelConfig(
    url="https://api.openai.com/v1",
    name="gpt-4o",
    auth=ModelAuth(secret_ref="api-key-secret"),
)
```

The Secret:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: api-key-secret
  namespace: evalhub
type: Opaque
stringData:
  api-key: "sk-proj-your-api-key-here"
```

### Step 4: Submit and Compare

The lesson submits one evaluation job per auth mode, all running the same benchmark (MMLU). This lets you see the configuration differences side by side, tagged in MLflow for comparison:

```python
job = client.jobs.submit(
    JobSubmissionRequest(
        name=f"auth-demo-{mode_key}",
        model=model_config,
        benchmarks=[benchmark],
        experiment=ExperimentConfig(
            name="auth-mode-comparison",
            tags=[ExperimentTag(key="auth_mode", value=mode_key)],
        ),
    )
)
```

## Running the Lesson

```bash
cd tutorial/level_2/M2_scaling_production/2_protected_model_servers
uv sync
uv run python main.py
```

## Expected Output

```
============================================================
L2-M2.2 -- Connecting to Protected Model Servers
============================================================
============================================================
Authentication Mode Comparison
============================================================

  No Auth
    ModelAuth:    None
    When to use:  Dev/test, internal endpoints, no auth gateway
    Security:     Low -- endpoint is open
    Example:      vLLM on localhost, Kind cluster

  ServiceAccount (Authorino)
    ModelAuth:    ModelAuth(secret_ref="sa-token-secret")
    When to use:  OpenShift AI managed models, Authorino-protected endpoints
    Security:     High -- implicit identity, auto-rotated tokens
    Example:      OpenShift AI model serving with TrustyAI

  API Key
    ModelAuth:    ModelAuth(secret_ref="api-key-secret")
    When to use:  External APIs (OpenAI, Anthropic), third-party services
    Security:     Medium -- explicit secret, must be rotated manually
    Example:      OpenAI GPT-4o, Anthropic Claude

============================================================
Kubernetes Secret Configuration Reference
============================================================

--- API Key Secret ---
apiVersion: v1
kind: Secret
metadata:
  name: api-key-secret
  namespace: evalhub
...

============================================================
TLS and Network Considerations
============================================================
  ...

============================================================
Connecting to EvalHub server...
============================================================
  Connected to http://localhost:8080

============================================================
Step 1: Submitting Jobs with Different Auth Modes
============================================================

  [No Authentication]
    Model URL:  http://vllm-dev.internal:8000/v1
    Model Name: dev-model
    Auth:       None
    Job ID:     abc-123
    Status:     pending

  [ServiceAccount / Authorino]
    Model URL:  https://model.apps.cluster.example.com/v1
    Model Name: prod-model-authorino
    Auth:       secret_ref='sa-token-secret'
    Job ID:     def-456
    Status:     pending

  [API Key via K8s Secret]
    Model URL:  https://api.openai.com/v1
    Model Name: gpt-4o
    Auth:       secret_ref='api-key-secret'
    Job ID:     ghi-789
    Status:     pending

============================================================
Step 2: Verifying Job Submissions
============================================================
  ...

============================================================
Summary: Connecting to Protected Model Servers
============================================================
  ...
```

## Key Takeaways

- EvalHub supports three authentication modes via `ModelAuth` on `ModelConfig`: no auth, ServiceAccount (Authorino), and API key.
- The `secret_ref` field in `ModelAuth` references a Kubernetes Secret by name. EvalHub mounts it into the evaluation pod at runtime.
- ServiceAccount tokens (used with Authorino) are the most secure option: automatically issued and rotated by Kubernetes.
- API keys for external services must be stored in Kubernetes Secrets and rotated manually.
- Network policies and TLS configuration are essential complements to authentication in production.

## Next Steps

In [L2-M2.3 — Immutability and Audit Trail](../3_immutability_audit_trail/), you will learn how EvalHub stores evaluation results as OCI artifacts, creating an immutable audit trail for compliance and reproducibility.
