# EvalHub Tutorial: Syllabus

## Purpose

Learn EvalHub — the open-source, framework-agnostic evaluation control plane for AI models, RAG pipelines, and agentic workflows. EvalHub orchestrates evaluation frameworks (lm-evaluation-harness, RAGAS, Garak, GuideLLM), tracks results via MLflow, and runs natively on Kubernetes/OpenShift.

## Why a Separate Tutorial?

EvalHub is deployed as part of the `trustyai` DSC component on OpenShift AI (not a separate component). As of OpenShift AI 3.5, EvalHub is **officially documented** in the [Evaluating AI systems](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/evaluating_ai_systems/index) docs. It has significant depth: its own SDK and CLI, evaluation collections, benchmark providers, Bring-Your-Own-Framework (BYOF) support, Kueue integration, CI/CD integration, and OCI artifact storage. Understanding EvalHub independently gives you the foundation to build evaluation-driven development workflows on OpenShift AI.

> **Installation on OpenShift AI:** EvalHub is part of the `trustyai` Tier 1 DSC component. Set `trustyai.managementState: Managed` in the DataScienceCluster CR to deploy it. The TrustyAI operator manages EvalHub server, LMEval driver, Guardrails orchestrator, and sidecar gateway together.

## Target Audience

- ML engineers responsible for model quality and safety
- Anyone preparing for OpenShift AI L3-M2 (Agent Evaluation & Benchmarking)
- Teams implementing evaluation-driven development (EDD)

## Technical Stack

- **EvalHub**: Latest (Go server + Python SDK)
- **EvalHub SDK**: `eval-hub-sdk` Python package
- **CLI**: `evalhub` command-line tool
- **Backend**: Kubernetes (OpenShift AI or standalone)
- **Evaluation Frameworks**: lm-evaluation-harness, Garak, GuideLLM, RAGAS, LightEval
- **Tracking**: MLflow (experiment tracking, result storage)
- **Storage**: SQLite (dev), PostgreSQL (production)
- **Scheduling**: Kueue (workload management)
- **Artifacts**: OCI images (immutable audit trail)

## Reference Sources

- **EvalHub GitHub**: https://github.com/eval-hub/eval-hub
- **EvalHub SDK**: Part of the eval-hub repository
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

*Goal: Understand EvalHub, run evaluations, create collections, use the SDK.*
*Estimated time: ~6-8 hours*

---

## L1-M1: EvalHub Fundamentals

### L1-1.1 — What is EvalHub? Architecture Overview
**Duration:** 30 min
**Topics:**
- EvalHub's role: framework-agnostic evaluation orchestration layer
- What EvalHub is NOT: not a benchmark leaderboard, not a replacement for lm-eval or RAGAS
- Architecture:
  - **EvalHub Server** (Go): API, scheduling, result aggregation
  - **EvalHub SDK** (Python): client library and CLI
  - **Benchmark Providers**: pluggable frameworks that do the actual evaluation
  - **MLflow**: experiment tracking and result storage
  - **Kueue**: GPU-aware job scheduling
  - **OCI Storage**: immutable artifact trail
- Two-layer Kubernetes control plane:
  - Layer 1: EvalHub manages evaluation lifecycle (create, schedule, track)
  - Layer 2: Kubernetes manages pod execution (scheduling, resources, cleanup)
- Built-in benchmark providers:
  - **lm-evaluation-harness**: 167 benchmarks (MMLU, HellaSwag, ARC, GSM8K, HumanEval, etc.)
  - **Garak**: adversarial probing and vulnerability scanning
  - **GuideLLM**: inference performance benchmarking (latency, throughput)
  - **LightEval**: lightweight evaluation framework
- Contrib adapters: RAGAS, MTEB, IBM CLEAR
- Deployment: component of TrustyAI stack on OpenShift AI
- EvalHub MCP Server mode: expose EvalHub as an MCP tool provider
  - Agents can trigger evaluations, check results, and manage collections via MCP
  - Enables AI-driven evaluation workflows (agent decides when to evaluate)
- REST API overview: `/api/v1/evaluations`, `/api/v1/benchmarks`, `/api/v1/collections`

**Deliverables:**
- Architecture diagram: EvalHub components and data flow
- Benchmark provider overview table
- REST API endpoint reference

---

### L1-1.2 — Installing and Setup
**Duration:** 45 min
**Topics:**
- Installation options:
  - On OpenShift AI: enabled via TrustyAI component in DataScienceCluster
  - Standalone on Kubernetes: Helm chart or operator
  - Local development: Docker Compose
- EvalHub SDK: `pip install eval-hub-sdk`
- CLI: `evalhub` commands overview
- Connecting to the EvalHub server: `evalhub config set-server <url>`
- Verifying: `evalhub benchmark list` (list available benchmarks)
- Server configuration:
  - SQLite (development) vs PostgreSQL (production)
  - MLflow connection
  - Prometheus metrics endpoint

**Deliverables:**
- EvalHub accessible (local or cluster)
- SDK and CLI configured
- Available benchmarks listed

---

## L1-M2: Running Evaluations

### L1-2.1 — Your First Evaluation
**Duration:** 45 min
**Topics:**
- Evaluation concepts:
  - **Benchmark**: a specific test (e.g., MMLU, HumanEval)
  - **Provider**: the framework that runs the benchmark (e.g., lm-evaluation-harness)
  - **Evaluation Run**: a single execution of one or more benchmarks against a model
  - **Result**: scores, metrics, artifacts from a run
- Running via SDK:
  ```python
  import evalhub
  client = evalhub.Client("http://evalhub-server:8080")
  run = client.eval.run(
      model="vllm://my-model-endpoint",
      benchmarks=["mmlu", "hellaswag"],
      provider="lm-evaluation-harness"
  )
  result = client.eval.wait(run.id)
  ```
- Running via CLI:
  ```bash
  evalhub eval run --model vllm://my-model-endpoint \
    --benchmark mmlu --benchmark hellaswag \
    --provider lm-evaluation-harness --wait
  ```
- Connecting to model endpoints:
  - No auth (internal models on trusted networks)
  - ServiceAccount token (OpenShift AI models)
  - API key (external APIs via Kubernetes secrets)
- Viewing results: SDK, CLI, MLflow UI

**Deliverables:**
- Evaluation run against a deployed model
- Results viewed in MLflow

---

### L1-2.2 — Benchmark Providers Deep Dive
**Duration:** 1 hour
**Topics:**
- **lm-evaluation-harness** (EleutherAI):
  - 167 benchmarks across categories: language understanding, reasoning, code, safety
  - Key benchmarks: MMLU, HellaSwag, ARC, TruthfulQA, GSM8K, HumanEval, MBPP
  - Custom task configuration
  - Few-shot evaluation settings
- **Garak** (adversarial scanning):
  - Automated jailbreak testing
  - Prompt injection probing
  - Vulnerability categories: encoding attacks, role-playing, indirect injection
  - Interpreting Garak reports: risk scores, successful attacks
- **GuideLLM** (inference performance):
  - Latency profiling: TTFT, ITL, E2E
  - Throughput measurement
  - SLO compliance checking
  - Load patterns: constant, ramp, burst
- **LightEval** (lightweight evaluation):
  - Fast evaluation for quick feedback loops
  - Custom metric support
- Running different providers against the same model

**Deliverables:**
- Evaluation runs using all 4 built-in providers
- Understanding of when to use which provider

---

### L1-2.3 — Comparing Models and Versions
**Duration:** 30 min
**Topics:**
- Running the same benchmarks against multiple models
- Comparing results:
  - Base model vs fine-tuned model
  - Different quantization levels (FP16 vs FP8 vs INT4)
  - Different model sizes
- MLflow experiment comparison: side-by-side metrics
- Statistical significance: is the difference real or noise?
- Tracking model quality over time: regression detection

**Deliverables:**
- Comparison report: 2+ models on shared benchmarks
- Regression analysis between model versions

---

## L1-M3: Evaluation Collections

### L1-3.1 — Creating Evaluation Collections
**Duration:** 45 min
**Topics:**
- What is a collection? A named, versioned evaluation specification:
  - Which benchmarks to run (benchmark ID + provider)
  - How to weight them (numerical weights for aggregate score)
  - What thresholds define a pass (per-benchmark and collection-level)
- Use cases:
  - "Production readiness" collection: MMLU > 0.7, Garak pass rate > 95%, TTFT < 500ms
  - "Safety certification" collection: ToxiGen, BBQ, CrowS-Pairs, Garak
  - "RAG quality" collection: faithfulness, relevance, context recall (via RAGAS)
- Creating collections via SDK and CLI
- Collection versioning: updating thresholds or adding benchmarks
- Running a collection against a model: pass/fail result

**Deliverables:**
- 2 evaluation collections: "production readiness" and "safety certification"
- Model evaluated against both collections

---

### L1-3.2 — Quality Gates
**Duration:** 30 min
**Topics:**
- Quality gates: automated pass/fail decisions based on collection results
- Per-benchmark thresholds: minimum score for each benchmark
- Collection-level threshold: weighted aggregate minimum
- Use case: model must pass quality gate before deployment
- Gate results: pass, fail, warning (close to threshold)
- Integration with model promotion workflows

**Deliverables:**
- Quality gate blocking a model that fails thresholds
- Quality gate passing a model that meets all criteria

---

## L1-M4: Bring Your Own Framework (BYOF)

### L1-4.1 — Custom Benchmark Providers
**Duration:** 1 hour
**Topics:**
- BYOF architecture: extending EvalHub with custom evaluation frameworks
- Implementing a custom provider:
  ```python
  from eval_hub_sdk import FrameworkAdapter
  
  class MyCustomEval(FrameworkAdapter):
      def run(self, model, benchmark, config):
          # Run your evaluation logic
          # Return results in EvalHub format
          return results
  ```
- Registering custom providers with EvalHub
- Use cases:
  - Domain-specific evaluation (legal, medical, financial accuracy)
  - Agent evaluation (task completion, tool accuracy)
  - RAG evaluation with RAGAS
- Creating custom benchmarks within a provider
- Testing custom providers locally before deployment

**Deliverables:**
- Custom evaluation provider for a domain-specific task
- Provider registered and running via EvalHub

---

### Level 1 Summary

| Module | Lessons | Estimated Time |
|--------|---------|---------------|
| M1: Fundamentals | 2 lessons | ~1.25 hours |
| M2: Running Evaluations | 3 lessons | ~2.25 hours |
| M3: Evaluation Collections | 2 lessons | ~1.25 hours |
| M4: BYOF | 1 lesson | ~1 hour |
| **Total** | **8 lessons** | **~6-7 hours** |

---

# LEVEL 2 — PRACTITIONER

*Goal: CI/CD integration, scaling with Kueue, production workflows.*
*Estimated time: ~5-6 hours*

---

## L2-M1: Evaluation-Driven Development (EDD)

### L2-1.1 — EDD Workflow
**Duration:** 45 min
**Topics:**
- Evaluation-Driven Development: test before ship (TDD for AI)
- EDD cycle:
  1. Define evaluation collections (what "good" means)
  2. Make a change (prompt, model, retrieval config)
  3. Run evaluation collection
  4. Check pass/fail
  5. Iterate or ship
- Starting with evaluations before building features
- Collection evolution: updating criteria as requirements change
- Team workflows: shared collections, per-team thresholds

**Deliverables:**
- EDD workflow documented for a sample AI application
- Collection-first approach demonstrated

---

### L2-1.2 — CI/CD Integration
**Duration:** 1 hour
**Topics:**
- Adding EvalHub to CI/CD pipelines:
  - GitHub Actions, GitLab CI, Tekton
  - `evalhub eval run --config eval.yaml --wait` (blocks until complete, non-zero on failure)
- Trigger patterns:
  - Every PR that touches prompt templates
  - Every PR that changes retrieval config
  - Nightly full evaluation suite
  - Pre-deployment gate
- Configuration as code: `eval.yaml` in the repo
- Evaluation results as PR comments
- Blocking merges on evaluation failure
- Cost management: running expensive benchmarks only on merge, cheap ones on every PR

**Deliverables:**
- CI/CD pipeline (GitHub Actions or Tekton) with EvalHub integration
- PR blocked by failing evaluation gate

---

## L2-M2: Scaling and Production

### L2-2.1 — Kueue Integration for GPU Scheduling
**Duration:** 45 min
**Topics:**
- EvalHub + Kueue: managing GPU resources for evaluation workloads
- Challenge: evaluations compete with training and serving for GPU resources
- Kueue configuration:
  - ClusterQueue with evaluation quota
  - Priority classes: production evaluation > PR evaluation
  - Fair sharing: evaluation doesn't starve serving workloads
- Concurrent evaluation management: max parallel evaluation jobs
- Resource requests per benchmark type:
  - lm-eval: GPU-intensive, scales with model size
  - Garak: moderate GPU, many small requests
  - GuideLLM: load testing, needs dedicated endpoint
- Queue monitoring and optimization

**Deliverables:**
- Kueue configured for evaluation workloads
- Priority-based scheduling demonstrated

---

### L2-2.2 — Connecting to Protected Model Servers
**Duration:** 30 min
**Topics:**
- Authentication modes:
  - No auth: internal models on trusted networks
  - Implicit: ServiceAccount tokens (OpenShift AI Authorino)
  - Explicit: API keys via Kubernetes Secrets
- Configuring EvalHub to reach Authorino-protected endpoints
- Evaluating external APIs (OpenAI, Anthropic) with API key secrets
- Network policies: evaluation pods need access to model endpoints
- TLS configuration for secure connections

**Deliverables:**
- EvalHub evaluating an Authorino-protected model endpoint
- API key-based evaluation of an external model

---

### L2-2.3 — Immutability and Audit Trail
**Duration:** 30 min
**Topics:**
- OCI artifacts: every evaluation result packaged as an immutable OCI image
- Audit trail: who evaluated what, when, with what results
- Compliance use cases: proving model quality for regulatory requirements
- MLflow experiment tracking: structured result history
- Prometheus metrics: evaluation run counts, durations, pass rates
- Grafana dashboards for evaluation trends

**Deliverables:**
- OCI artifact storage for evaluation results
- Grafana dashboard showing evaluation trends over time

---

### L2-2.4 — Agent and RAG Evaluation
**Duration:** 1 hour
**Topics:**
- Evaluating RAG pipelines with RAGAS via EvalHub:
  - RAGAS as a contrib adapter: how EvalHub integrates the RAGAS framework
  - Key RAGAS metrics:
    - **Context relevance**: is the retrieved context relevant to the question?
    - **Faithfulness**: does the answer stay true to the retrieved context?
    - **Answer correctness**: does the answer match the ground truth?
    - **Context recall/precision**: retrieval quality metrics
    - **Answer relevance**: is the answer relevant to the question?
  - Creating RAGAS evaluation datasets: question + context + answer + ground truth
  - Running RAGAS benchmarks via EvalHub CLI and SDK
  - Comparing RAG configurations: different chunking, embedding, retrieval strategies
  - Tracking RAGAS results in MLflow for trend analysis
- Evaluating agents:
  - Custom BYOF provider for agent task completion
  - Tool calling accuracy benchmarks
  - Multi-turn conversation evaluation
- EvalHub MCP server integration:
  - Using EvalHub as an MCP tool provider
  - Agents triggering their own evaluations via MCP
  - Automated evaluation loops: agent runs → evaluation → feedback
- Combining model eval + RAG eval + agent eval in one collection
- Reference: OpenShift AI L3-M2 (Agent Evaluation & Benchmarking)

**Deliverables:**
- RAG evaluation via RAGAS provider with multiple metrics
- Agent evaluation via custom provider
- Combined evaluation collection covering model + RAG + agent quality

---

### Level 2 Summary

| Module | Lessons | Estimated Time |
|--------|---------|---------------|
| M1: Evaluation-Driven Development | 2 lessons | ~1.75 hours |
| M2: Scaling & Production | 4 lessons | ~2.75 hours |
| **Total** | **6 lessons** | **~4.5-5.5 hours** |

---

# Complete Course Summary

| Level | Focus | Lessons | Time |
|-------|-------|---------|------|
| **Level 1 — Essentials** | Benchmarks, providers, collections, BYOF | 8 lessons | ~6-7 hours |
| **Level 2 — Practitioner** | EDD, CI/CD, Kueue, production, RAG/agent eval | 6 lessons | ~4.5-5.5 hours |
| **Total** | | **14 lessons** | **~10.5-12.5 hours** |
