# EvalHub Tutorial: Syllabus

## Purpose

Learn EvalHub — the open-source, framework-agnostic evaluation control plane for AI models, RAG pipelines, and agentic workflows. EvalHub orchestrates evaluation frameworks (lm-evaluation-harness, RAGAS, Garak, GuideLLM), tracks results via MLflow, and runs natively on Kubernetes/OpenShift.

This tutorial is tailored to a specific technology stack:
- **LMStudio** (headless mode) serving **Gemma4-E4B** as the local model
- **Langchain / Langgraph** for AI agent development and evaluation
- **Claude Agents SDK** for AI agent development and evaluation
- **Qdrant** as the vector database for RAG pipelines
- **RAGAS** for RAG evaluation metrics
- **SWE-Bench** as a reference for agent evaluation design

## Why a Separate Tutorial?

EvalHub is deployed as part of the `trustyai` DSC component on OpenShift AI (not a separate component). As of OpenShift AI 3.5, EvalHub is **officially documented** in the [Evaluating AI systems](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/evaluating_ai_systems/index) docs. It has significant depth: its own SDK and CLI, evaluation collections, benchmark providers, Bring-Your-Own-Framework (BYOF) support, Kueue integration, CI/CD integration, and OCI artifact storage. Understanding EvalHub independently gives you the foundation to build evaluation-driven development workflows on OpenShift AI.

> **Installation on OpenShift AI:** EvalHub is part of the `trustyai` Tier 1 DSC component. Set `trustyai.managementState: Managed` in the DataScienceCluster CR to deploy it. The TrustyAI operator manages EvalHub server, LMEval driver, Guardrails orchestrator, and sidecar gateway together.

## Target Audience

- ML engineers responsible for model quality and safety
- Developers building RAG pipelines and AI agents who need systematic evaluation
- Anyone preparing for OpenShift AI L3-M2 (Agent Evaluation & Benchmarking)
- Teams implementing evaluation-driven development (EDD)

## Technical Stack

- **EvalHub**: Latest (Go server + Python SDK)
- **EvalHub SDK**: `eval-hub-sdk` Python package
- **CLI**: `evalhub` command-line tool
- **Model Server**: LMStudio (headless mode) with Gemma4-E4B
- **Backend**: Kubernetes (OpenShift AI or standalone)
- **Evaluation Frameworks**: lm-evaluation-harness, Garak, GuideLLM, LightEval, IBM CLEAR
- **RAG**: Langchain + Qdrant + RAGAS
- **Agents**: Langchain, Langgraph, Claude Agents SDK
- **Tracking**: MLflow (experiment tracking, result storage)
- **Storage**: SQLite (dev), PostgreSQL (production)
- **Scheduling**: Kueue (workload management)
- **Artifacts**: OCI images (immutable audit trail)

## Reference Sources

- **EvalHub GitHub**: https://github.com/eval-hub/eval-hub
- **EvalHub SDK**: Part of the eval-hub repository
- **LMStudio CLI**: https://lmstudio.ai/docs/cli
- **LMStudio Headless**: https://lmstudio.ai/docs/developer/core/headless
- **Gemma4-E4B**: https://lmstudio.ai/models/google/gemma-4-e4b
- **SWE-Bench**: https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified
- **Red Hat Developer Articles** (9-part series, May-June 2026):
  - [EvalHub Introduction](https://developers.redhat.com/articles/2026/05/19/evalhub-because-looks-good-me-isnt-benchmark)
  - [Two-Layer Kubernetes Control Planes](https://developers.redhat.com/articles/2026/05/12/how-evalhub-manages-two-layer-kubernetes-control-planes)
  - [Evaluation-Driven Development](https://developers.redhat.com/articles/2026/06/02/evaluation-driven-development-evalhub)
  - [Evaluation Collections](https://developers.redhat.com/articles/2026/06/04/understanding-evaluation-collections-evalhub)
  - [CI/CD Integration](https://developers.redhat.com/articles/2026/06/11/add-automated-ai-evaluations-your-cicd-pipeline)
  - [EvalHub + Kueue at Scale](https://developers.redhat.com/articles/2026/06/18/manage-llm-evaluation-workloads-scale-evalhub-and-kueue)
  - [Protected Model Servers](https://developers.redhat.com/articles/2026/06/23/connect-evalhub-protected-production-model-servers)

---

# LEVEL 1 — ESSENTIALS

*Goal: Understand EvalHub, run evaluations against Gemma4-E4B via LMStudio, create collections, build a custom provider via BYOF.*
*Estimated time: ~6 hours*

---

## L1-M1: EvalHub Fundamentals

### L1-1.1 — What is EvalHub? Architecture Overview
**Duration:** 30 min
**Topics:**
- EvalHub's role: framework-agnostic evaluation orchestration layer
- What EvalHub is NOT: not a benchmark leaderboard, not a replacement for lm-eval or RAGAS
- Architecture:
  - **EvalHub Server** (Go): API, scheduling, result aggregation
  - **EvalHub SDK** (Python): client library (`eval-hub-sdk`, import as `evalhub`)
  - **CLI**: `evalhub` command-line tool
  - **Benchmark Providers**: pluggable frameworks that do the actual evaluation
  - **MLflow**: experiment tracking and result storage
  - **Kueue**: GPU-aware job scheduling (production)
  - **OCI Storage**: immutable artifact trail
- Two-layer Kubernetes control plane:
  - Layer 1: EvalHub manages evaluation lifecycle (create, schedule, track)
  - Layer 2: Kubernetes manages pod execution (scheduling, resources, cleanup)
- Built-in providers:
  - **lm-evaluation-harness**: 180+ benchmarks (MMLU, HellaSwag, ARC, GSM8K, HumanEval, etc.)
  - **Garak**: adversarial probing and vulnerability scanning
  - **GuideLLM**: inference performance benchmarking (latency, throughput)
  - **LightEval**: lightweight evaluation framework
  - **IBM CLEAR**: agentic error analysis
- Contrib adapters: RAGAS, MTEB
- BYOF (Bring Your Own Framework): extend EvalHub with custom providers
- MCP Server mode: expose EvalHub as an MCP tool provider for agent-driven evaluation
- REST API overview: `/api/v1/evaluations/jobs`, `/api/v1/evaluations/providers`, `/api/v1/evaluations/collections`
- Where LMStudio fits: OpenAI-compatible API endpoint that EvalHub evaluates against

**Deliverables:**
- `main.py` that connects to EvalHub, lists providers and benchmarks
- Console output showing the EvalHub architecture in action

---

### L1-1.2 — Installing and Setup
**Duration:** 45 min
**Topics:**
- Local development stack:
  - **Docker Compose**: EvalHub server (port 8080) + MLflow (port 5000)
  - **LMStudio**: headless mode serving Gemma4-E4B (port 1234)
    - `lms server start` — start LMStudio as a headless service
    - `lms load google/gemma-4-e4b` — load the model
    - OpenAI-compatible endpoint: `http://localhost:1234/v1`
  - **EvalHub SDK**: `uv add eval-hub-sdk`
  - **CLI**: `evalhub` commands via the SDK package
- Connecting and verifying:
  - `evalhub health` — check server status
  - `evalhub config set server http://localhost:8080`
  - `evalhub providers list` — list available providers
  - Verify LMStudio endpoint responds: `curl http://localhost:1234/v1/models`
- Server configuration overview: SQLite (dev), PostgreSQL (production), MLflow connection

**Deliverables:**
- EvalHub server + MLflow running via Docker Compose
- LMStudio serving Gemma4-E4B in headless mode
- SDK and CLI configured and verified
- All providers and benchmarks listed

---

## L1-M2: Running Evaluations

### L1-2.1 — Your First Evaluation
**Duration:** 45 min
**Topics:**
- Core concepts:
  - **Benchmark**: a specific test (e.g., MMLU, HellaSwag)
  - **Provider**: the framework that runs the benchmark (e.g., lm-evaluation-harness)
  - **Evaluation Job**: a single execution of benchmarks against a model
  - **Result**: scores, metrics, artifacts from a run
- Running via SDK against Gemma4-E4B on LMStudio:
  ```python
  from evalhub import SyncEvalHubClient
  from evalhub.models.api import JobSubmissionRequest, ModelConfig, BenchmarkConfig

  with SyncEvalHubClient(base_url="http://localhost:8080") as client:
      job = client.jobs.submit(JobSubmissionRequest(
          name="first-eval-gemma4",
          model=ModelConfig(url="http://localhost:1234/v1", name="gemma-4-e4b"),
          benchmarks=[
              BenchmarkConfig(id="mmlu", provider_id="lm_evaluation_harness"),
              BenchmarkConfig(id="hellaswag", provider_id="lm_evaluation_harness"),
          ],
      ))
      result = client.jobs.wait_for_completion(job.id)
  ```
- Running via CLI:
  ```bash
  evalhub eval run --config eval.yaml --wait
  ```
- Viewing results: SDK (`client.jobs.get()`), CLI (`evalhub eval results`), MLflow UI
- Understanding metrics: accuracy, normalized accuracy, per-subject scores

**Deliverables:**
- Evaluation run against Gemma4-E4B via LMStudio
- Results viewed in SDK output and MLflow UI

---

### L1-2.2 — Benchmark Providers Deep Dive
**Duration:** 1 hour
**Topics:**
- **lm-evaluation-harness** (EleutherAI):
  - 180+ benchmarks: language understanding, reasoning, code, safety
  - Key benchmarks: MMLU, HellaSwag, ARC, TruthfulQA, GSM8K, IFEval
  - Few-shot evaluation settings (`num_fewshot` parameter)
- **Garak** (adversarial scanning):
  - Automated jailbreak and prompt injection testing
  - Vulnerability categories: OWASP LLM Top 10, encoding attacks, role-playing
  - Interpreting Garak reports: risk scores, successful attacks
- **GuideLLM** (inference performance):
  - Latency profiling: TTFT, ITL, end-to-end
  - Throughput measurement against LMStudio
  - Load patterns: sweep, constant, poisson
- **LightEval** (lightweight evaluation):
  - Fast evaluation for quick feedback loops
  - Suites: commonsense_reasoning, math, knowledge, coding
- Running each provider against Gemma4-E4B
- When to use which: quality vs safety vs performance

**Deliverables:**
- Evaluation runs using all 4 providers against Gemma4-E4B
- Comparison table of provider capabilities and use cases

---

### L1-2.3 — Comparing Models and Versions
**Duration:** 30 min
**Topics:**
- Running the same benchmarks against multiple models on LMStudio:
  - Load different models via `lms load <model>` / `lms unload`
  - Compare: different model sizes, quantization levels
- Comparing results side-by-side with percentage changes
- Using `ExperimentConfig` tags for MLflow grouping
- Regression detection: is the difference real?
- MLflow experiment comparison: side-by-side metrics view

**Deliverables:**
- Comparison report: 2+ models on shared benchmarks via LMStudio
- Regression analysis between model versions

---

## L1-M3: Evaluation Collections

### L1-3.1 — Creating Evaluation Collections
**Duration:** 45 min
**Topics:**
- What is a collection? A named, versioned evaluation specification:
  - Which benchmarks to run (benchmark ID + provider)
  - Weights for aggregate scoring
  - Pass/fail thresholds (per-benchmark and collection-level)
- Use cases:
  - "Production readiness": MMLU > 0.7, Garak pass rate > 95%, latency SLOs
  - "Safety certification": adversarial probing, toxicity, ethical principles
- Creating collections via SDK (`client.collections.create()`) and CLI
- Exploring built-in collections: `standard-llm-evals-v1`, `safety-and-fairness-v1`, `reasoning-v1`
- Collection versioning: updating thresholds or adding benchmarks
- Running a collection against Gemma4-E4B

**Deliverables:**
- 2 custom collections: "production readiness" and "safety certification"
- Gemma4-E4B evaluated against both collections

---

### L1-3.2 — Quality Gates
**Duration:** 30 min
**Topics:**
- Quality gates: automated pass/fail decisions based on collection results
- Per-benchmark thresholds: minimum score for each benchmark
- Collection-level threshold: weighted aggregate minimum
- Gate outcomes: PASS, FAIL, WARNING (close to threshold)
- Use case: model must pass quality gate before deployment
- Demonstrating pass and fail scenarios with strict vs relaxed thresholds

**Deliverables:**
- Quality gate blocking a model that fails thresholds
- Quality gate passing a model that meets criteria

---

## L1-M4: Bring Your Own Framework (BYOF)

### L1-4.1 — Custom Benchmark Providers
**Duration:** 1 hour
**Topics:**
- BYOF architecture: extending EvalHub with custom evaluation logic
- Implementing the `FrameworkAdapter` abstract class:
  ```python
  from evalhub.adapter.models.adapter import FrameworkAdapter
  from evalhub.adapter.models import JobSpec, JobCallbacks, JobResults

  class MyDomainEval(FrameworkAdapter):
      def run_benchmark_job(self, config: JobSpec, callbacks: JobCallbacks) -> JobResults:
          # config.model — model connection info
          # config.benchmark_id — which benchmark to run
          # config.parameters — benchmark-specific params
          # callbacks.report_status() — progress reporting
          # callbacks.report_results() — send results
          ...
          return JobResults(...)
  ```
- Building a domain-specific evaluation provider (e.g., Q&A accuracy)
- Lifecycle phases: `JobPhase.INITIALIZING` → `LOADING_DATA` → `RUNNING_EVALUATION` → `POST_PROCESSING` → `COMPLETED`
- Returning structured results: `EvaluationResult` with metrics
- Foundation for Level 2: this pattern is reused for RAG and agent evaluation

**Deliverables:**
- Custom `FrameworkAdapter` for domain-specific evaluation
- Provider running against Gemma4-E4B via LMStudio

---

### Level 1 Summary

| Module | Lessons | Estimated Time |
|--------|---------|---------------|
| M1: Fundamentals | 2 lessons | ~1.25 hours |
| M2: Running Evaluations | 3 lessons | ~2.25 hours |
| M3: Evaluation Collections | 2 lessons | ~1.25 hours |
| M4: BYOF | 1 lesson | ~1 hour |
| **Total** | **8 lessons** | **~6 hours** |

---

# LEVEL 2 — PRACTITIONER

*Goal: Evaluate RAG pipelines (Qdrant + RAGAS), AI agents (Langchain/Langgraph + Claude Agents SDK), CI/CD integration, MCP-driven evaluation, and production workflows.*
*Estimated time: ~7 hours*

---

## L2-M1: Evaluation-Driven Development (EDD)

### L2-1.1 — EDD Workflow
**Duration:** 45 min
**Topics:**
- Evaluation-Driven Development: TDD for AI
- EDD cycle:
  1. Define evaluation collections (what "good" means)
  2. Make a change (prompt, model, retrieval config)
  3. Run evaluation collection
  4. Check pass/fail
  5. Iterate or ship
- Example: evolving a Gemma4-E4B deployment through prompt tuning
- Collection evolution: updating criteria as requirements change
- Baseline → candidate comparison workflow
- Ship/iterate decision framework

**Deliverables:**
- EDD workflow demonstrated end-to-end
- Baseline vs candidate evaluation comparison

---

### L2-1.2 — CI/CD Integration
**Duration:** 1 hour
**Topics:**
- Adding EvalHub to CI/CD pipelines:
  - GitHub Actions workflow generation
  - `evalhub eval run --config eval.yaml --wait` (blocks until complete, non-zero exit on failure)
- Trigger patterns:
  - Every PR that touches prompt templates or retrieval config
  - Nightly full evaluation suite
  - Pre-deployment gate
- Configuration as code: `eval.yaml` in the repository
- Evaluation results as PR comments
- Blocking merges on evaluation failure
- Cost management: expensive benchmarks on merge only, cheap ones on every PR

**Deliverables:**
- GitHub Actions workflow with EvalHub integration
- PR evaluation gate configuration

---

## L2-M2: RAG Evaluation

### L2-2.1 — RAG Pipeline with Qdrant and Langchain
**Duration:** 45 min
**Topics:**
- Building a reference RAG pipeline to evaluate:
  - **Qdrant** as vector store (in-memory mode for tutorial simplicity)
  - **Langchain** for orchestration: document loading, splitting, embedding, retrieval, generation
  - **Gemma4-E4B** via LMStudio as the generation model
- Pipeline components:
  - Document ingestion: `RecursiveCharacterTextSplitter`
  - Embedding: sentence-transformers or LMStudio embeddings
  - Vector store: `QdrantVectorStore`
  - Retrieval chain via LCEL (LangChain Expression Language)
- Creating an evaluation dataset: questions + ground truth answers + retrieved contexts
- Running the pipeline to generate answers for evaluation
- Why separate pipeline from evaluation: build first, measure second

**Deliverables:**
- Working RAG pipeline with Qdrant + Langchain + Gemma4-E4B
- Evaluation dataset with questions, ground truth, and generated answers

---

### L2-2.2 — Evaluating RAG with RAGAS via EvalHub
**Duration:** 1 hour
**Topics:**
- RAGAS framework: Retrieval Augmented Generation Assessment
- Key RAGAS metrics:
  - **Faithfulness**: does the answer stay true to the retrieved context?
  - **Answer correctness**: does the answer match the ground truth?
  - **Context precision**: is the retrieved context relevant?
  - **Context recall**: does retrieval find all necessary information?
  - **Answer relevance**: is the answer relevant to the question?
- Building a RAGAS BYOF provider using `FrameworkAdapter`:
  - Accept evaluation dataset as input
  - Run RAGAS metrics against the pipeline
  - Return scores in EvalHub format
- Running RAGAS evaluation via EvalHub SDK
- Comparing RAG configurations: different chunk sizes, embedding models, retrieval top-k
- Tracking RAGAS results in MLflow for trend analysis
- Creating a "RAG Quality" evaluation collection with RAGAS thresholds

**Deliverables:**
- RAGAS evaluation via custom BYOF provider
- RAG quality collection with pass/fail thresholds
- MLflow tracking of RAG metrics across configurations

---

## L2-M3: Agent Evaluation

### L2-3.1 — Evaluating Langchain and Langgraph Agents
**Duration:** 1 hour
**Topics:**
- Agent evaluation challenges: non-deterministic, multi-step, tool-dependent
- Building a reference agent to evaluate:
  - **Langchain ReAct agent** with custom tools
  - **Langgraph agent** with graph-based control flow
  - Both using Gemma4-E4B via LMStudio
- Agent evaluation dimensions:
  - **Task completion**: did the agent achieve the goal?
  - **Tool calling accuracy**: did it call the right tools with correct arguments?
  - **Step efficiency**: how many steps did it take?
  - **Error handling**: did it recover from failures?
- Building an Agent Evaluation BYOF provider:
  - Define evaluation tasks with expected outcomes
  - Run agents against tasks, capture tool call traces
  - Score on completion, tool accuracy, and efficiency
  - Return metrics in EvalHub format
- SWE-Bench reference: how code-generation agents are evaluated at scale
  - Task format: repository + issue description + expected patch
  - Metrics: resolve rate, partial credit
  - Inspiration for custom agent benchmarks

**Deliverables:**
- Langchain/Langgraph agent evaluation via custom BYOF provider
- Agent quality metrics: task completion rate, tool accuracy, step efficiency
- Agent evaluation collection with pass criteria

---

### L2-3.2 — Evaluating Claude Agents SDK Agents
**Duration:** 45 min
**Topics:**
- Claude Agents SDK architecture recap: agents, tools, hooks, sub-agents
- Building a reference Claude agent to evaluate:
  - Single agent with custom tools
  - Agent with sub-agents (delegation pattern)
- Evaluation approach:
  - Wrap agent execution in a BYOF provider
  - Capture agent traces: tool calls, sub-agent delegations, final output
  - Score on task completion, output quality, and tool usage
- Comparing agent frameworks: Langchain vs Claude SDK evaluation patterns
  - Different tool calling conventions
  - Different trace formats
  - Unified scoring via EvalHub
- Combined agent collection: evaluate both Langchain and Claude agents in one collection

**Deliverables:**
- Claude Agents SDK evaluation via BYOF provider
- Cross-framework comparison: Langchain vs Claude agents on shared tasks
- Unified agent evaluation collection

---

### L2-3.3 — SWE-Bench Agent Evaluation
**Duration:** 1.5 hours (includes ~15 min evaluation runtime)
**Topics:**
- SWE-Bench: real-world code evaluation benchmark
  - Dataset: SWE-bench Verified (500 tasks from 12 Python repos)
  - Each task: GitHub issue + repo snapshot + test suite for grading
  - Agent produces a patch → harness applies it → tests verify correctness
- Evaluation flow: agent receives issue → explores code → produces patch → harness grades via tests
- Building a `SWEBenchEvalAdapter` (BYOF) wrapping the `swebench` harness:
  - Clone repo at base commit, run agent, capture patch as unified diff
  - Write predictions JSONL, invoke `swebench.harness.run_evaluation`
  - Parse results into EvalHub metrics
- Running Claude Agents SDK and Langchain agents against 15 SWE-bench tasks
- Metrics: resolve rate, submitted rate, average patch size
- Cross-framework comparison on real code tasks
- Requirements: Docker (for test isolation), ~30 GB disk, ANTHROPIC_API_KEY
- macOS ARM: experimental Docker support with `--namespace ''`

**Deliverables:**
- SWE-Bench evaluation via custom BYOF provider
- Both Claude and Langchain agents evaluated on 15 real GitHub issues
- Cross-framework resolve rate comparison

---

## L2-M4: Production and Integration

### L2-4.1 — EvalHub MCP Server — Agent-Driven Evaluation
**Duration:** 45 min
**Topics:**
- EvalHub as an MCP tool provider:
  - `evalhub mcp start` — start MCP server (HTTP transport, port 3001)
  - MCP endpoint: `http://localhost:3001/mcp`
  - Available MCP tools: submit evaluations, check status, get results, manage collections
- Connecting Claude Agents SDK to EvalHub MCP:
  - Configure agent with EvalHub MCP server as a tool source
  - Agent can trigger evaluations, check results, and make decisions
- Autonomous evaluation workflows:
  - Agent detects a model change → triggers evaluation → checks pass/fail → reports result
  - Self-evaluation: agent evaluates its own performance via EvalHub
- Connecting Langchain agents to EvalHub MCP:
  - MCP tools as Langchain tools
  - Agent-driven evaluation pipelines
- Use case: evaluation orchestration agent that manages the full EDD cycle

**Deliverables:**
- EvalHub MCP server running and connected to an agent
- Claude agent triggering evaluations via MCP
- Autonomous evaluation workflow demonstrated

---

### L2-4.2 — Scaling and Audit Trail
**Duration:** 45 min
**Topics:**
- Kueue integration for GPU scheduling:
  - `QueueConfig` in job submissions
  - Priority classes: production > PR > nightly evaluations
  - Resource requirements by provider type
- Connecting to protected model servers:
  - Authentication modes: no auth, ServiceAccount/Authorino, API key secrets
  - `ModelAuth(secret_ref="...")` for API key-based evaluation
- OCI artifacts for immutable audit trail:
  - Every evaluation result packaged as an immutable OCI image
  - Content-addressable, tamper-proof
- MLflow experiment tracking: structured result history
- Prometheus metrics: `/metrics` endpoint for evaluation run counts, durations, pass rates
- Compliance mapping: EU AI Act, SOC 2

**Deliverables:**
- Kueue configuration for evaluation workloads
- OCI artifact storage for evaluation results
- Prometheus metrics exploration

---

### Level 2 Summary

| Module | Lessons | Estimated Time |
|--------|---------|---------------|
| M1: Evaluation-Driven Development | 2 lessons | ~1.75 hours |
| M2: RAG Evaluation (Qdrant + RAGAS) | 2 lessons | ~1.75 hours |
| M3: Agent Evaluation (Langchain + Claude SDK + SWE-Bench) | 3 lessons | ~3.25 hours |
| M4: Production & Integration | 2 lessons | ~1.5 hours |
| **Total** | **9 lessons** | **~8.25 hours** |

---

# Complete Tutorial Summary

| Level | Focus | Lessons | Time |
|-------|-------|---------|------|
| **Level 1 — Essentials** | EvalHub fundamentals, evaluations with LMStudio + Gemma4-E4B, collections, BYOF | 8 | ~6 hours |
| **Level 2 — Practitioner** | EDD, RAG eval (Qdrant + RAGAS), Agent eval (Langchain + Claude SDK + SWE-Bench), MCP, production | 9 | ~8.25 hours |
| **Total** | | **17** | **~14.25 hours** |
