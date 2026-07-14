# L1-M1.1 — What is EvalHub? Architecture Overview

**Level:** Essentials
**Duration:** 30 min

## Overview

This lesson introduces EvalHub — the open-source, framework-agnostic evaluation control plane for AI models, RAG pipelines, and agentic workflows. You will learn what EvalHub does, how its components fit together, and explore the providers and benchmarks available out of the box.

## Prerequisites

- EvalHub server running locally (see `infra/README.md`)
- LMStudio running with Gemma 4 E4B loaded (see L1-M1.2 for setup)
- Python 3.10+ and `uv` installed

## Concepts

### What is EvalHub?

EvalHub is an **evaluation orchestration layer** for AI systems. It does not run evaluations itself — instead, it coordinates pluggable **benchmark providers** (like lm-evaluation-harness, Garak, GuideLLM, and LightEval) and manages the full evaluation lifecycle: submission, scheduling, execution, result collection, and tracking.

Think of EvalHub as the air-traffic controller for AI evaluations. The planes (benchmarks) land and take off, but EvalHub manages the runways, scheduling, and flight records.

### What EvalHub is NOT

- **Not a benchmark leaderboard.** EvalHub does not host public scores or rankings.
- **Not a replacement for lm-eval or RAGAS.** Those are evaluation frameworks. EvalHub orchestrates them.
- **Not a model training tool.** EvalHub evaluates models — it does not train or fine-tune them.

### Architecture

EvalHub is built from these components:

| Component | Role |
|-----------|------|
| **EvalHub Server** (Go) | API server — scheduling, result aggregation, REST endpoints |
| **EvalHub SDK** (Python) | Client library (`eval-hub-sdk`, imported as `evalhub`) |
| **CLI** | `evalhub` command-line tool for interactive and scripted use |
| **Benchmark Providers** | Pluggable evaluation frameworks that do the actual work |
| **MLflow** | Experiment tracking and result storage |
| **Kueue** | GPU-aware workload scheduling on Kubernetes |
| **OCI Storage** | Immutable artifact trail for audit and reproducibility |

### Two-Layer Kubernetes Control Plane

When deployed on Kubernetes (or OpenShift AI), EvalHub operates as a two-layer control plane:

- **Layer 1 — EvalHub**: manages the evaluation lifecycle (create, schedule, track, aggregate results).
- **Layer 2 — Kubernetes**: manages pod execution (resource allocation, scheduling, cleanup).

This separation means EvalHub handles the "what" (which benchmarks, which model, what thresholds) while Kubernetes handles the "how" (where to run it, how many GPUs, when to clean up).

### Built-in Providers

EvalHub ships with these benchmark providers:

| Provider | Focus | Examples |
|----------|-------|---------|
| **lm_evaluation_harness** | General model quality | MMLU, HellaSwag, ARC, GSM8K, HumanEval (167+ benchmarks) |
| **garak** | Adversarial probing | Prompt injection, toxicity, jailbreak detection |
| **guidellm** | Inference performance | Latency, throughput, requests per second |
| **lighteval** | Lightweight evaluation | Fast benchmark subsets |

Contrib adapters extend EvalHub further:
- **RAGAS** — RAG pipeline evaluation (context relevance, faithfulness)
- **MTEB** — Massive Text Embedding Benchmark
- **IBM CLEAR** — IBM's evaluation framework

### MCP Server Mode

EvalHub can be exposed as an **MCP (Model Context Protocol) tool provider**, enabling AI agents to trigger evaluations, check results, and manage collections programmatically. This supports agent-driven evaluation workflows where the agent decides when and what to evaluate.

### REST API

EvalHub exposes a REST API for all operations:

- `GET /api/v1/evaluations` — list and manage evaluation runs
- `GET /api/v1/benchmarks` — browse available benchmarks
- `GET /api/v1/collections` — manage evaluation collections
- `GET /health` — server health check
- `GET /metrics` — Prometheus metrics for monitoring

## Step-by-Step

### Step 1: Connect to the EvalHub Server

The lesson starts by connecting to the EvalHub server and checking its health. This verifies that the server is running and accessible.

```python
from evalhub import SyncEvalHubClient

with SyncEvalHubClient(base_url="http://localhost:8080") as client:
    health = client.health()
    print(f"Health: {health}")
```

### Step 2: Explore Benchmark Providers

Next, we list all available benchmark providers. Each provider wraps an evaluation framework and exposes its benchmarks through EvalHub's unified API.

```python
providers = client.providers.list()
for provider in providers:
    print(f"Provider: {provider.name}")
    print(f"  Title:       {provider.title}")
    print(f"  Description: {provider.description}")
    print(f"  Benchmarks:  {len(provider.benchmarks)}")
```

### Step 3: Browse Benchmarks by Provider

Finally, we list benchmarks grouped by provider. Each benchmark has an ID, category, and set of metrics it measures.

```python
benchmarks = client.benchmarks.list(provider_id=provider.name)
for bm in benchmarks:
    print(f"  {bm.id}  category={bm.category}  metrics={bm.metrics}")
```

## Running the Lesson

```bash
cd tutorial/level_1/M1_fundamentals/1_what_is_evalhub
uv sync
uv run python main.py
```

## Expected Output

```
============================================================
L1-M1.1 — What is EvalHub? Architecture Overview
============================================================

============================================================
EvalHub Architecture Overview
============================================================

EvalHub is a framework-agnostic evaluation orchestration layer
for AI models, RAG pipelines, and agentic workflows.
...

============================================================
Connecting to EvalHub Server
============================================================
  Server URL: http://localhost:8080
  Health:     {'status': 'ok'}
  Status:     Connected successfully

============================================================
Available Benchmark Providers
============================================================

  Provider: lm_evaluation_harness
    Title:       LM Evaluation Harness
    Description: EleutherAI's evaluation framework ...
    Tags:        ...
    Benchmarks:  167

  Provider: garak
    ...

  Total providers: 4

============================================================
Benchmarks by Provider
============================================================

  --- LM Evaluation Harness (167 benchmarks) ---
    mmlu                           category=knowledge        metrics=[accuracy]
    hellaswag                      category=reasoning        metrics=[accuracy]
    ...

============================================================
REST API Endpoints
============================================================
  GET  /api/v1/evaluations              List and manage evaluation runs
  GET  /api/v1/benchmarks               Browse available benchmarks
  ...

============================================================
Done
============================================================
  You have explored EvalHub's architecture, providers,
  and benchmarks. Next up: L1-M1.2 — Installing and Setup.
```

## Key Takeaways

- EvalHub is an **orchestration layer**, not an evaluation framework — it coordinates providers like lm-evaluation-harness, Garak, GuideLLM, and LightEval.
- The architecture separates concerns: EvalHub manages the evaluation lifecycle while Kubernetes manages execution.
- Providers are pluggable — built-in providers cover model quality, adversarial probing, and performance benchmarking, with contrib adapters for RAG and embeddings.
- Everything is accessible via the Python SDK, CLI, and REST API.
- MLflow tracks all evaluation results for experiment comparison and reproducibility.

## Next Steps

In the next lesson, **L1-M1.2 — Installing and Setup**, you will install the EvalHub SDK, configure the CLI, and verify your local development environment is ready for running evaluations.
