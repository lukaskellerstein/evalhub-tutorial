# EvalHub Tutorial — Infrastructure Setup

## Prerequisites

- **Docker** and **Docker Compose** installed
- **Python 3.10+**
- **uv** package manager ([install guide](https://docs.astral.sh/uv/getting-started/installation/))
- **LMStudio** installed ([download](https://lmstudio.ai/))

## Quick Start

### 1. Start the EvalHub Services

```bash
cd infra
docker compose up -d
```

This starts:

| Service | URL | Purpose |
|---------|-----|---------|
| EvalHub Server | http://localhost:8080 | Evaluation API server |
| MLflow | http://localhost:5000 | Experiment tracking UI |

### 2. Start LMStudio with Gemma4-E4B

Start LMStudio in headless mode and load the model:

```bash
lms server start
lms load google/gemma-4-e4b
```

Verify the model is serving:

```bash
curl http://localhost:1234/v1/models
```

You should see `gemma-4-e4b` in the response. LMStudio provides an OpenAI-compatible API at `http://localhost:1234/v1`.

| Service | URL | Purpose |
|---------|-----|---------|
| LMStudio | http://localhost:1234/v1 | OpenAI-compatible model endpoint |

> **Tip:** To run LMStudio fully headless (no GUI), see the [headless mode docs](https://lmstudio.ai/docs/developer/core/headless). For CLI reference, see the [LMS CLI docs](https://lmstudio.ai/docs/cli).

### 3. Verify the Setup

```bash
uv sync
uv run python verify.py
```

You should see:

```
============================================================
EvalHub Tutorial — Infrastructure Verification
============================================================
Checking EvalHub server...
  Status: ok
  EvalHub server is healthy at http://localhost:8080
Checking benchmark providers...
  - lm_evaluation_harness: LM Evaluation Harness (180 benchmarks)
  - garak: Garak (7 benchmarks)
  - guidellm: GuideLLM (7 benchmarks)
  - lighteval: LightEval (25 benchmarks)
Checking MLflow at http://localhost:5000...
  MLflow is healthy

============================================================
All checks passed! Infrastructure is ready.
============================================================
```

### 4. Configure the CLI

```bash
pip install eval-hub-sdk
evalhub config set server http://localhost:8080
evalhub health
```

## Service Summary

| Service | URL | Purpose |
|---------|-----|---------|
| EvalHub Server | http://localhost:8080 | Evaluation API server |
| MLflow | http://localhost:5000 | Experiment tracking UI |
| LMStudio | http://localhost:1234/v1 | Model endpoint (Gemma4-E4B) |

## Stopping the Services

```bash
# Stop EvalHub + MLflow
docker compose down

# Stop LMStudio
lms server stop
```

To also remove stored data:

```bash
docker compose down -v
```

## Troubleshooting

**Services won't start:**
- Check Docker is running: `docker info`
- Check port availability: `lsof -i :8080` and `lsof -i :5000`

**EvalHub health check fails:**
- Wait 30 seconds for startup, then retry
- Check logs: `docker compose logs evalhub-server`

**MLflow not accessible:**
- Check logs: `docker compose logs mlflow`

**LMStudio not responding:**
- Check LMStudio is running: `lms status`
- Check port availability: `lsof -i :1234`
- Verify a model is loaded: `lms ls --loaded`
- Reload the model: `lms load google/gemma-4-e4b`
