# EvalHub Tutorial — Infrastructure Setup

## Prerequisites

- **Docker** and **Docker Compose** installed
- **Python 3.10+**
- **uv** package manager ([install guide](https://docs.astral.sh/uv/getting-started/installation/))

## Quick Start

### 1. Start the Services

```bash
cd infra
docker compose up -d
```

This starts:

| Service | URL | Purpose |
|---------|-----|---------|
| EvalHub Server | http://localhost:8080 | Evaluation API server |
| MLflow | http://localhost:5000 | Experiment tracking UI |

### 2. Verify the Setup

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
  - lm_evaluation_harness: LM Evaluation Harness (167 benchmarks)
  - garak: Garak (12 benchmarks)
  - guidellm: GuideLLM (3 benchmarks)
  - lighteval: LightEval (45 benchmarks)
Checking MLflow at http://localhost:5000...
  MLflow is healthy

============================================================
All checks passed! Infrastructure is ready.
============================================================
```

### 3. Configure the CLI

```bash
pip install eval-hub-sdk
evalhub config set server http://localhost:8080
evalhub health
```

## Stopping the Services

```bash
docker compose down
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
