# EvalHub Tutorial

> A hands-on, two-level tutorial for [EvalHub](https://github.com/eval-hub/eval-hub) — the open-source, framework-agnostic evaluation control plane for AI models, RAG pipelines, and agentic workflows.

EvalHub orchestrates evaluation frameworks (lm-evaluation-harness, RAGAS, Garak, GuideLLM, LightEval), tracks results via MLflow, and runs natively on Kubernetes/OpenShift. This tutorial takes you from zero to production-ready evaluation workflows across **14 lessons** and **~11 hours** of content.

## Features

- **Two progressive levels** — Essentials (L1) and Practitioner (L2), each self-contained
- **14 hands-on lessons** — every lesson is a standalone `uv` project you can run immediately
- **Real SDK code** — all examples use the official `eval-hub-sdk` Python package
- **Local infrastructure** — Docker Compose stack with EvalHub Server + MLflow
- **Production patterns** — CI/CD integration, Kueue GPU scheduling, OCI audit trails, quality gates
- **BYOF support** — build and register custom evaluation providers
- **Agent & RAG evaluation** — RAGAS metrics, agent task completion, MCP server integration

## Architecture

```mermaid
graph TD
    subgraph Tutorial
        L1[Level 1: Essentials]
        L2[Level 2: Practitioner]
    end

    subgraph Infrastructure
        EH[EvalHub Server<br/>Go API :8080]
        ML[MLflow<br/>Tracking :5000]
    end

    subgraph Providers
        LME[lm-evaluation-harness]
        GAR[Garak]
        GUI[GuideLLM]
        LE[LightEval]
        RAG[RAGAS]
        BYOF[Custom BYOF]
    end

    L1 --> EH
    L2 --> EH
    EH --> ML
    EH --> LME
    EH --> GAR
    EH --> GUI
    EH --> LE
    EH --> RAG
    EH --> BYOF
```

## Quick Start

### Prerequisites

- **Docker** and **Docker Compose**
- **Python 3.10+**
- **[uv](https://docs.astral.sh/uv/getting-started/installation/)** package manager

### 1. Clone and start infrastructure

```bash
git clone https://github.com/lukaskellerstein/evalhub-tutorial.git
cd evalhub-tutorial/infra
docker compose up -d
```

### 2. Verify the setup

```bash
uv sync
uv run python verify.py
```

### 3. Run your first lesson

```bash
cd ../tutorial/level_1/M1_fundamentals/1_what_is_evalhub
uv sync
uv run python main.py
```

| Service | URL |
|---------|-----|
| EvalHub Server | http://localhost:8080 |
| MLflow UI | http://localhost:5000 |

## Curriculum

### Level 1 — Essentials (~6-7 hours)

*Understand EvalHub, run evaluations, create collections, build custom providers.*

| Module | Lesson | Duration | Topics |
|--------|--------|----------|--------|
| **M1: Fundamentals** | [1.1 What is EvalHub?](tutorial/level_1/M1_fundamentals/1_what_is_evalhub/) | 30 min | Architecture, providers, two-layer K8s control plane |
| | [1.2 Installing & Setup](tutorial/level_1/M1_fundamentals/2_installing_setup/) | 45 min | SDK, CLI, server connection, benchmarks |
| **M2: Running Evaluations** | [2.1 Your First Evaluation](tutorial/level_1/M2_running_evaluations/1_first_evaluation/) | 45 min | Submit jobs, view results, MLflow tracking |
| | [2.2 Benchmark Providers](tutorial/level_1/M2_running_evaluations/2_benchmark_providers/) | 1 hr | lm-eval, Garak, GuideLLM, LightEval deep dive |
| | [2.3 Comparing Models](tutorial/level_1/M2_running_evaluations/3_comparing_models/) | 30 min | Side-by-side comparison, regression detection |
| **M3: Collections** | [3.1 Creating Collections](tutorial/level_1/M3_evaluation_collections/1_creating_collections/) | 45 min | Weighted benchmarks, thresholds, versioning |
| | [3.2 Quality Gates](tutorial/level_1/M3_evaluation_collections/2_quality_gates/) | 30 min | Pass/fail/warning gates, deployment integration |
| **M4: BYOF** | [4.1 Custom Providers](tutorial/level_1/M4_byof/1_custom_benchmark_providers/) | 1 hr | FrameworkAdapter, custom benchmarks, registration |

### Level 2 — Practitioner (~5-6 hours)

*Evaluation-Driven Development, CI/CD integration, scaling, production workflows.*

| Module | Lesson | Duration | Topics |
|--------|--------|----------|--------|
| **M1: EDD** | [1.1 EDD Workflow](tutorial/level_2/M1_evaluation_driven_development/1_edd_workflow/) | 45 min | Define → change → evaluate → check → ship cycle |
| | [1.2 CI/CD Integration](tutorial/level_2/M1_evaluation_driven_development/2_cicd_integration/) | 1 hr | GitHub Actions, trigger strategies, cost management |
| **M2: Scaling & Production** | [2.1 Kueue Integration](tutorial/level_2/M2_scaling_production/1_kueue_integration/) | 45 min | GPU scheduling, priority classes, fair sharing |
| | [2.2 Protected Model Servers](tutorial/level_2/M2_scaling_production/2_protected_model_servers/) | 30 min | Authorino, API keys, TLS, network policies |
| | [2.3 Immutability & Audit](tutorial/level_2/M2_scaling_production/3_immutability_audit_trail/) | 30 min | OCI artifacts, Prometheus metrics, Grafana |
| | [2.4 Agent & RAG Evaluation](tutorial/level_2/M2_scaling_production/4_agent_rag_evaluation/) | 1 hr | RAGAS, agent BYOF, combined collections, MCP |

## Project Structure

```
syllabus.md                              # Full syllabus — source of truth
infra/                                   # Local development infrastructure
├── docker-compose.yaml                  #   EvalHub Server + MLflow
├── verify.py                            #   Setup verification script
├── pyproject.toml                       #   uv project
└── README.md                            #   Setup guide
tutorial/
├── level_1/                             # Level 1: Essentials (8 lessons)
│   ├── M1_fundamentals/
│   ├── M2_running_evaluations/
│   ├── M3_evaluation_collections/
│   └── M4_byof/
└── level_2/                             # Level 2: Practitioner (6 lessons)
    ├── M1_evaluation_driven_development/
    └── M2_scaling_production/
```

Each lesson directory contains:

| File | Purpose |
|------|---------|
| `pyproject.toml` | Standalone uv project with dependencies |
| `main.py` | Working lesson code — the primary deliverable |
| `README.md` | Lesson guide with concepts, steps, expected output |
| `.gitignore` | Ignores `.venv/`, `__pycache__/` |
| `eval.yaml` | *(some lessons)* Evaluation configuration |
| `collection.yaml` | *(some lessons)* Collection definition |

## Usage

Every lesson is self-contained. Navigate to any lesson and run:

```bash
cd tutorial/<level>/<module>/<lesson>
uv sync
uv run python main.py
```

### SDK Quick Reference

```python
from evalhub import SyncEvalHubClient
from evalhub.models.api import JobSubmissionRequest, ModelConfig, BenchmarkConfig

with SyncEvalHubClient(base_url="http://localhost:8080") as client:
    # List providers and benchmarks
    providers = client.providers.list()
    benchmarks = client.benchmarks.list()

    # Submit an evaluation job
    job = client.jobs.submit(JobSubmissionRequest(
        name="my-eval",
        model=ModelConfig(url="http://model:8000/v1", name="my-model"),
        benchmarks=[
            BenchmarkConfig(id="mmlu", provider_id="lm_evaluation_harness"),
        ],
    ))

    # Wait for results
    completed = client.jobs.wait_for_completion(job.id)
```

### CLI Quick Reference

```bash
evalhub health                                   # Check server
evalhub providers list                           # List providers
evalhub eval run --config eval.yaml --wait       # Run evaluation
evalhub eval results JOB_ID                      # Get results
evalhub collections list                         # List collections
evalhub collections run COLLECTION_ID \
  --model-url http://model:8000/v1 \
  --model-name my-model                          # Run collection
```

## Target Audience

- ML engineers responsible for model quality and safety
- Teams implementing Evaluation-Driven Development (EDD)
- Anyone preparing for OpenShift AI evaluation workflows

## References

- [EvalHub GitHub](https://github.com/eval-hub/eval-hub)
- [EvalHub on OpenShift AI](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/evaluating_ai_systems/index)
- Red Hat Developer Articles:
  [Introduction](https://developers.redhat.com/articles/2026/05/19/evalhub-because-looks-good-me-isnt-benchmark) ·
  [Two-Layer Control Planes](https://developers.redhat.com/articles/2026/05/12/how-evalhub-manages-two-layer-kubernetes-control-planes) ·
  [EDD](https://developers.redhat.com/articles/2026/06/02/evaluation-driven-development-evalhub) ·
  [Collections](https://developers.redhat.com/articles/2026/06/04/understanding-evaluation-collections-evalhub) ·
  [CI/CD](https://developers.redhat.com/articles/2026/06/11/add-automated-ai-evaluations-your-cicd-pipeline) ·
  [Kueue](https://developers.redhat.com/articles/2026/06/18/manage-llm-evaluation-workloads-scale-evalhub-and-kueue) ·
  [Protected Servers](https://developers.redhat.com/articles/2026/06/23/connect-evalhub-protected-production-model-servers)