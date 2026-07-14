# L1-M1.2 — Installing and Setting Up EvalHub

**Level:** Essentials
**Duration:** 45 min

## Overview

This lesson walks you through installing the EvalHub SDK, configuring the CLI, and verifying that your local development environment is ready for running evaluations. By the end, you will have a working setup with a connected EvalHub server, MLflow for result tracking, and familiarity with the basic SDK and CLI workflows.

## Prerequisites

- Completed: L1-M1.1 — What is EvalHub?
- Python 3.10+ installed
- `uv` package manager installed ([install guide](https://docs.astral.sh/uv/getting-started/installation/))
- Docker and Docker Compose installed (for local EvalHub server)
- LMStudio installed ([download](https://lmstudio.ai/))

## Concepts

### Installation Options

EvalHub can be deployed in three ways:

| Method | Use Case | Setup Time |
|--------|----------|------------|
| **OpenShift AI** | Production on Red Hat OpenShift. EvalHub is part of the TrustyAI component — enable it with `trustyai.managementState: Managed`. | Varies (cluster required) |
| **Standalone Kubernetes** | Production on any K8s cluster. Deploy EvalHub server, MLflow, and Kueue via Helm or manifests. | ~30 min |
| **Docker Compose** | Local development and this tutorial. Runs EvalHub server and MLflow in containers. | ~5 min |

For this tutorial, we use **Docker Compose**. The configuration lives in `infra/docker-compose.yaml`.

### The EvalHub SDK

The Python SDK is the package `eval-hub-sdk`, imported as `evalhub`. Install it with:

```bash
# Using uv (recommended for this tutorial)
uv add eval-hub-sdk

# Using pip
pip install eval-hub-sdk
```

The SDK provides:
- **`SyncEvalHubClient`** — synchronous client for scripts and notebooks
- **`AsyncEvalHubClient`** — asynchronous client for async applications
- **Data models** — typed classes for jobs, providers, benchmarks, collections, and results

### The EvalHub CLI

The `evalhub` CLI is installed alongside the SDK. It mirrors the SDK's functionality for interactive and scripted use:

```bash
evalhub health                          # Check server status
evalhub providers list                  # List benchmark providers
evalhub eval run --config eval.yaml     # Run evaluation from config
evalhub eval status JOB_ID --watch      # Watch job status live
evalhub eval results JOB_ID             # Get evaluation results
evalhub collections list                # List evaluation collections
```

### Server Configuration

The EvalHub server supports different backends depending on the deployment:

- **Database**: SQLite (development) or PostgreSQL (production)
- **Result tracking**: MLflow — stores experiment data, metrics, and artifacts
- **Scheduling**: Local (dev) or Kueue for GPU-aware workload management (production)
- **Metrics**: Prometheus endpoint at `/metrics` for evaluation run counts, durations, and pass rates
- **Artifact storage**: Local filesystem (dev) or OCI registry (production, immutable audit trail)

## Step-by-Step

### Step 1: Start the Infrastructure

If you have not already started the local EvalHub stack:

```bash
cd infra
docker compose up -d
```

This starts:
- **EvalHub Server** at `http://localhost:8080`
- **MLflow** at `http://localhost:5000`

Verify with the infra verification script:

```bash
cd infra
uv sync
uv run python verify.py
```

### Step 1b: Set Up LMStudio with Gemma 4 E4B

This tutorial uses [LMStudio](https://lmstudio.ai/) as the local model server. LMStudio provides an OpenAI-compatible API at `http://localhost:1234/v1`, which EvalHub connects to for running evaluations.

Start LMStudio in headless (server) mode and load the Gemma 4 E4B model:

```bash
# Start the LMStudio server
lms server start

# Load the Gemma 4 E4B model
lms load google/gemma-4-e4b
```

Verify the model is available:

```bash
curl http://localhost:1234/v1/models
```

You should see a JSON response listing the loaded model. The lesson script also checks LMStudio connectivity automatically.

| Service | URL |
|---------|-----|
| EvalHub Server | http://localhost:8080 |
| MLflow | http://localhost:5000 |
| LMStudio (model server) | http://localhost:1234/v1 |

### Step 2: Verify SDK Installation

The lesson script checks that the `eval-hub-sdk` package is installed and importable:

```python
import importlib.metadata

version = importlib.metadata.version("eval-hub-sdk")
print(f"eval-hub-sdk version: {version}")
```

### Step 3: Connect and Check Health

Using the SDK, connect to the server and check its health status:

```python
from evalhub import SyncEvalHubClient

with SyncEvalHubClient(base_url="http://localhost:8080") as client:
    health = client.health()
    print(f"Health: {health}")
```

### Step 4: List Providers

List all registered benchmark providers:

```python
providers = client.providers.list()
for provider in providers:
    print(f"{provider.name}: {provider.title}")
```

### Step 5: Browse Benchmarks

Browse available benchmarks, viewing their categories and primary scores:

```python
benchmarks = client.benchmarks.list(limit=20)
for bm in benchmarks:
    print(f"{bm.id}  category={bm.category}  score={bm.primary_score}")
```

### Step 6: Get Provider Details

Fetch detailed information about a specific provider using `providers.get()`:

```python
provider = client.providers.get("lm_evaluation_harness")
print(f"{provider.title}: {len(provider.benchmarks)} benchmarks")
```

## Running the Lesson

```bash
cd tutorial/level_1/M1_fundamentals/2_installing_setup
uv sync
uv run python main.py
```

## Expected Output

```
============================================================
L1-M1.2 — Installing and Setting Up EvalHub
============================================================

============================================================
Step 1: Verify SDK Installation
============================================================
  eval-hub-sdk is installed
  Version: 0.1.x
  Import check: evalhub.SyncEvalHubClient OK

  The SDK provides:
    - SyncEvalHubClient  — synchronous client
    - AsyncEvalHubClient — asynchronous client (asyncio)
    - Data models for jobs, providers, benchmarks, collections

============================================================
Step 2: Connect to EvalHub Server
============================================================
  Server URL: http://localhost:8080
  Health response: {'status': 'ok'}
  Server is up and ready.

============================================================
Step 3: List Available Providers
============================================================
  Found 4 provider(s):

  [lm_evaluation_harness]
    Title:       LM Evaluation Harness
    Description: EleutherAI's evaluation framework ...
    Tags:        ...
    Benchmarks:  167

  [garak]
    ...

============================================================
Step 4: Browse Available Benchmarks
============================================================
  Showing first 20 benchmark(s):

  ID                        CATEGORY        PRIMARY SCORE        PROVIDER
  ------------------------- --------------- -------------------- ----------
  mmlu                      knowledge       accuracy             lm_evaluation_harness
  hellaswag                 reasoning       accuracy             lm_evaluation_harness
  ...

  Total benchmarks available: 167+

============================================================
Step 5: Get Provider Details
============================================================
  Fetching details for provider: lm_evaluation_harness

  Name:        lm_evaluation_harness
  Title:       LM Evaluation Harness
  Benchmarks:  167 available

  First 5 benchmarks:
    - mmlu: metrics=[accuracy]
    - hellaswag: metrics=[accuracy]
    ...

============================================================
Step 2b: Check LMStudio Model Server
============================================================
  LMStudio URL: http://localhost:1234/v1
  Status:      Connected
  Models loaded: 1
    - gemma-4-e4b

============================================================
Step 6: CLI Quick Reference
============================================================
  evalhub config set server http://localhost:8080
  evalhub health
  evalhub providers list
  ...

============================================================
Step 7: Server Configuration Overview
============================================================
  +---------------------+-------------------+-------------------+
  | Setting             | Development       | Production        |
  +---------------------+-------------------+-------------------+
  | Database            | SQLite            | PostgreSQL        |
  ...

============================================================
Setup Complete
============================================================
  Your EvalHub environment is configured and ready.
  Next up: L1-M2.1 — Running Your First Evaluation.
```

## Key Takeaways

- The EvalHub SDK (`eval-hub-sdk`) is a Python package that provides both sync and async clients.
- The `evalhub` CLI mirrors the SDK for interactive use and scripting.
- For local development, Docker Compose runs EvalHub Server (port 8080) and MLflow (port 5000).
- LMStudio provides a local model server at `http://localhost:1234/v1` with an OpenAI-compatible API. Start it with `lms server start` and load a model with `lms load google/gemma-4-e4b`.
- The `client.health()` call is the quickest way to verify your connection.
- `client.providers.list()` and `client.benchmarks.list()` let you discover what evaluations are available.
- Production deployments use PostgreSQL, Kueue for GPU scheduling, and OCI registries for immutable artifacts.

## Next Steps

Your environment is set up and verified. In the next lesson, **L1-M2.1 — Running Your First Evaluation**, you will submit your first evaluation job, monitor its progress, and view the results in both the SDK and MLflow.
