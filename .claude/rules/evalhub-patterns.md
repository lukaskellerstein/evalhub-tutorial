# EvalHub Patterns and APIs

## Core Concepts by Level

### Level 1 — Essentials

#### Fundamentals (L1-M1)
- EvalHub = framework-agnostic evaluation orchestration layer for AI
- EvalHub is NOT: a benchmark leaderboard, not a replacement for lm-eval or RAGAS
- Architecture components:
  - **EvalHub Server** (Go): API, scheduling, result aggregation
  - **EvalHub SDK** (Python): client library (`eval-hub-sdk`, import as `evalhub`)
  - **CLI**: `evalhub` command-line tool
  - **Benchmark Providers**: pluggable frameworks that do the actual evaluation
  - **MLflow**: experiment tracking and result storage
  - **Kueue**: GPU-aware job scheduling
  - **OCI Storage**: immutable artifact trail
- Two-layer Kubernetes control plane:
  - Layer 1: EvalHub manages evaluation lifecycle (create, schedule, track)
  - Layer 2: Kubernetes manages pod execution (scheduling, resources, cleanup)
- Built-in providers: `lm_evaluation_harness`, `garak`, `guidellm`, `lighteval`
- Contrib adapters: `ragas`, `mteb`, `ibm-clear`
- Deployment: component of TrustyAI stack on OpenShift AI (`trustyai.managementState: Managed`)
- MCP Server mode: expose EvalHub as an MCP tool provider
  - Agents can trigger evaluations, check results, and manage collections via MCP
  - Enables AI-driven evaluation workflows (agent decides when to evaluate)
- REST API endpoints: `/api/v1/evaluations`, `/api/v1/benchmarks`, `/api/v1/collections`
- Server configuration: SQLite (dev) vs PostgreSQL (production), MLflow connection, Prometheus metrics endpoint

#### Running Evaluations (L1-M2)
- **Benchmark**: a specific test (e.g., MMLU, HumanEval)
- **Provider**: the framework that runs the benchmark (e.g., lm-evaluation-harness)
- **Evaluation Run / Job**: a single execution of benchmarks against a model
- **Result**: scores, metrics, artifacts from a run
- Model connection modes: no auth, ServiceAccount token, API key via K8s Secret
- Results viewable via SDK, CLI, or MLflow UI

#### Evaluation Collections (L1-M3)
- A **collection** = named, versioned evaluation specification:
  - Which benchmarks to run (benchmark ID + provider)
  - Weights for aggregate scoring
  - Pass/fail thresholds (per-benchmark and collection-level)
- Quality gates: automated pass/fail decisions based on collection results
- Gate results: pass, fail, warning

#### BYOF — Bring Your Own Framework (L1-M4)
- Extend EvalHub with custom evaluation frameworks
- Implement `FrameworkAdapter` abstract base class
- One abstract method: `run_benchmark_job(config: JobSpec, callbacks: JobCallbacks) -> JobResults`
- Register custom providers with EvalHub server

### Level 2 — Practitioner

#### Evaluation-Driven Development (L2-M1)
- EDD cycle: define collections → make changes → run evaluation → check pass/fail → iterate or ship
- CI/CD integration: `evalhub eval run --config eval.yaml` in pipelines
- Trigger patterns: every PR, nightly, pre-deployment gate

#### Scaling and Production (L2-M2)
- Kueue integration for GPU scheduling and fair sharing
- Connecting to protected model servers (Authorino, API keys)
- OCI artifacts for immutable audit trail
- Prometheus metrics: evaluation run counts, durations, pass rates
- Grafana dashboards for evaluation trends
- Agent and RAG evaluation:
  - RAGAS as a contrib adapter for RAG pipeline evaluation
  - Key RAGAS metrics: context relevance, faithfulness, answer correctness, context recall/precision, answer relevance
  - RAGAS evaluation datasets: question + context + answer + ground truth
  - Custom BYOF provider for agent task completion and tool calling accuracy
  - EvalHub MCP server integration: agents triggering their own evaluations
  - Combined model + RAG + agent evaluation collections

## SDK Client Pattern

```python
from evalhub import SyncEvalHubClient

# Context manager pattern (recommended)
with SyncEvalHubClient(base_url="http://localhost:8080") as client:
    # List available providers
    providers = client.providers.list()

    # List benchmarks
    benchmarks = client.benchmarks.list()

    # Submit an evaluation job
    from evalhub.models.api import JobSubmissionRequest, ModelConfig, BenchmarkConfig

    job = client.jobs.submit(JobSubmissionRequest(
        name="my-eval-run",
        model=ModelConfig(url="http://model-endpoint:8000/v1", name="my-model"),
        benchmarks=[
            BenchmarkConfig(id="mmlu", provider_id="lm_evaluation_harness"),
            BenchmarkConfig(id="hellaswag", provider_id="lm_evaluation_harness"),
        ],
    ))

    # Check job status
    status = client.jobs.get(job.id)

    # Get results
    results = client.jobs.results(job.id)
```

### Async Client

```python
from evalhub import AsyncEvalHubClient

async with AsyncEvalHubClient(base_url="http://localhost:8080") as client:
    providers = await client.providers.list()
```

## CLI Pattern

```bash
# Server connection
evalhub config set server http://localhost:8080
evalhub health

# List resources
evalhub providers list
evalhub providers list --format json
evalhub providers describe lm_evaluation_harness

# Run evaluation (inline)
evalhub eval run \
  --name "my-eval" \
  --model-url http://model-endpoint:8000/v1 \
  --model-name my-model \
  --provider lm_evaluation_harness \
  -b mmlu -b hellaswag

# Run evaluation (from config file)
evalhub eval run --config eval.yaml

# Monitor and results
evalhub eval status JOB_ID --watch
evalhub eval status --provider lm_evaluation_harness --status running
evalhub eval results JOB_ID
evalhub eval cancel JOB_ID

# Collections
evalhub collections list
evalhub collections describe my-collection
evalhub collections create --file collection.yaml
evalhub collections run --name my-collection --model-url http://model:8000/v1
```

## Evaluation Config YAML Pattern

```yaml
# eval.yaml — passed to `evalhub eval run --config eval.yaml`
name: "model-quality-check"
model:
  url: "http://model-endpoint:8000/v1"
  name: "my-model"
benchmarks:
  - id: mmlu
    provider_id: lm_evaluation_harness
    parameters:
      num_fewshot: 5
  - id: hellaswag
    provider_id: lm_evaluation_harness
experiment:
  name: "model-quality"
  tags:
    version: "1.0"
```

## Collection YAML Pattern

```yaml
# collection.yaml — a versioned evaluation specification
id: production-readiness
name: "Production Readiness"
category: "quality"
description: "Minimum quality bar for production deployment"
tags:
  - production
  - quality-gate
pass_criteria:
  threshold: 0.75
benchmarks:
  - id: mmlu
    provider_id: lm_evaluation_harness
    weight: 0.4
    primary_score: accuracy
    pass_criteria:
      threshold: 0.7
    parameters:
      num_fewshot: 5
  - id: hellaswag
    provider_id: lm_evaluation_harness
    weight: 0.3
    primary_score: accuracy
    pass_criteria:
      threshold: 0.6
  - id: basic_probe
    provider_id: garak
    weight: 0.3
    primary_score: pass_rate
    pass_criteria:
      threshold: 0.95
```

## BYOF — Custom Provider Pattern

```python
from evalhub.adapter.models.adapter import FrameworkAdapter
from evalhub.adapter.models import JobSpec, JobCallbacks, JobResults

class MyDomainEval(FrameworkAdapter):
    def run_benchmark_job(
        self, config: JobSpec, callbacks: JobCallbacks
    ) -> JobResults:
        # config.model — model connection info
        # config.benchmark — which benchmark to run
        # config.parameters — benchmark-specific params

        # Run your evaluation logic here
        scores = run_my_evaluation(config.model, config.parameters)

        # Report progress via callbacks
        callbacks.report_progress(0.5, "Halfway done")

        # Return results in EvalHub format
        return JobResults(
            scores=scores,
            metadata={"custom_key": "value"},
        )
```

## Always Check the EvalHub Source Code

When implementing EvalHub features, verify the API exists and its signature by consulting:
- **EvalHub Server**: /Users/lkellers/Projects/github/eval-hub/eval-hub
- **EvalHub SDK**: /Users/lkellers/Projects/github/eval-hub/eval-hub-sdk
- **SDK source**: `eval-hub-sdk/src/evalhub/`

Do NOT guess at API names or parameters. Read the source code if unsure.
