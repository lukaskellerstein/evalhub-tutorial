# EvalHub Tutorial Project

## Purpose

This is a two-level tutorial for EvalHub — the open-source, framework-agnostic evaluation control plane for AI models, RAG pipelines, and agentic workflows. EvalHub orchestrates evaluation frameworks (lm-evaluation-harness, RAGAS, Garak, GuideLLM, LightEval), tracks results via MLflow, and runs natively on Kubernetes/OpenShift.

The tutorial is structured in two progressive levels:
- **Level 1 — Essentials**: Understand EvalHub, run evaluations, create collections, build a custom provider via BYOF (~6-8 hours).
- **Level 2 — Practitioner**: Evaluation-Driven Development, CI/CD integration, Kueue scaling, production workflows (~5-6 hours).

The full syllabus lives in `syllabus.md` — always consult it for module structure, lesson topics, deliverables, and time estimates before creating or modifying any lesson.

## Technical Stack

- **EvalHub Server**: Go-based API server
- **EvalHub SDK**: `eval-hub-sdk` Python package (import as `evalhub`)
- **CLI**: `evalhub` command-line tool
- **Python**: 3.10+
- **Package manager**: `uv` (every lesson is a standalone `uv` project)
- **Backend**: Kubernetes (OpenShift AI or standalone), Docker Compose (local dev)
- **Evaluation Frameworks**:
  - **lm-evaluation-harness**: 167+ benchmarks (MMLU, HellaSwag, ARC, GSM8K, HumanEval, etc.)
  - **Garak**: adversarial probing and vulnerability scanning
  - **GuideLLM**: inference performance benchmarking (latency, throughput)
  - **LightEval**: lightweight evaluation framework
  - **Contrib adapters**: RAGAS, MTEB, IBM CLEAR
- **Tracking**: MLflow (experiment tracking, result storage)
- **Storage**: SQLite (dev), PostgreSQL (production)
- **Scheduling**: Kueue (GPU-aware workload management)
- **Artifacts**: OCI images (immutable audit trail)
- **MCP Server mode**: EvalHub exposed as an MCP tool provider for agent-driven evaluation workflows
- **REST API**: `/api/v1/evaluations`, `/api/v1/benchmarks`, `/api/v1/collections`
- **Metrics**: Prometheus metrics endpoint for evaluation run counts, durations, pass rates

## Project Layout

```
syllabus.md                                   # Master syllabus — the source of truth
infra/                                        # Local setup: Docker Compose + verification
  docker-compose.yaml                         #   EvalHub server + MLflow + deps
  verify.py                                   #   Verification script
  pyproject.toml                              #   uv project with eval-hub-sdk
  README.md                                   #   Setup guide
tutorial/
  level_1/                                    # Level 1: Essentials
    M1_fundamentals/
      1_what_is_evalhub/
      2_installing_setup/
    M2_running_evaluations/
      1_first_evaluation/
      2_benchmark_providers/
      3_comparing_models/
    M3_evaluation_collections/
      1_creating_collections/
      2_quality_gates/
    M4_byof/
      1_custom_benchmark_providers/
  level_2/                                    # Level 2: Practitioner
    M1_evaluation_driven_development/
      1_edd_workflow/
      2_cicd_integration/
    M2_scaling_production/
      1_kueue_integration/
      2_protected_model_servers/
      3_immutability_audit_trail/
      4_agent_rag_evaluation/
```

Each lesson is a self-contained directory:
```
N_lesson_name/
  pyproject.toml        # uv project — declares dependencies
  main.py               # Working code (the lesson implementation)
  README.md             # Lesson guide with explanation, steps, expected output
  .gitignore            # Ignore .venv, __pycache__
```

## Starting Infrastructure

```bash
# Start EvalHub locally via Docker Compose
cd infra
docker compose up -d

# Verify setup
uv sync
uv run python verify.py
```

| Service | URL |
|---------|-----|
| EvalHub Server | http://localhost:8080 |
| MLflow | http://localhost:5000 |

## Running a Lesson

```bash
cd tutorial/<level>/<module>/<lesson>
uv sync
uv run python main.py
```

## Key Commands

### SDK
```python
from evalhub import SyncEvalHubClient

client = SyncEvalHubClient(base_url="http://localhost:8080")
# client.providers.list()
# client.benchmarks.list()
# client.collections.list() / .create() / .run()
# client.jobs.submit() / .get() / .cancel()
```

### CLI
```bash
evalhub health                                    # Check server status
evalhub config set server http://localhost:8080    # Configure server URL
evalhub providers list                            # List benchmark providers
evalhub eval run --config eval.yaml               # Run evaluation from config
evalhub eval status [JOB_ID] --watch              # Watch job status
evalhub eval results JOB_ID                       # Get results
evalhub collections list                          # List collections
evalhub collections run --name "my-collection"    # Run a collection
```

## Rules

Modular instructions are in `.claude/rules/`. Read them — they cover:
- `tutorial-structure.md` — two-level layout and file conventions
- `coding-standards.md` — Python style for tutorial code
- `evalhub-patterns.md` — EvalHub SDK/CLI APIs, config YAML, and patterns to use
- `references.md` — where to find source code, docs, and articles
- `lesson-content.md` — how to write README.md guides
