# L1-M2.1 — Your First Evaluation

**Level:** Essentials
**Duration:** 45 min

## Overview

In this lesson you will submit your first evaluation job to EvalHub. You will run two well-known benchmarks -- MMLU and HellaSwag -- against a model endpoint using the `lm_evaluation_harness` provider, then inspect the results programmatically and in MLflow. By the end you will understand the core evaluation workflow: connect, submit, wait, read results.

## Prerequisites

- Completed: L1-M1.1 (What is EvalHub?) and L1-M1.2 (Installing and Setup)
- EvalHub server running (see `infra/README.md`)
- LMStudio running with Gemma 4 E4B loaded (`lms server start && lms load google/gemma-4-e4b`)

## Concepts

### Evaluation vocabulary

| Term | Meaning |
|------|---------|
| **Benchmark** | A specific test that measures one capability (e.g., MMLU for knowledge, HellaSwag for reasoning). |
| **Provider** | The framework that actually runs the benchmark. EvalHub delegates the work to providers like `lm_evaluation_harness`. |
| **Evaluation Run (Job)** | A single execution of one or more benchmarks against a model. Tracked by a unique job ID. |
| **Result** | Scores, metrics, and optional artifacts produced by a completed run. |

### Two ways to run evaluations

EvalHub supports two equivalent interfaces:

1. **SDK (Python)** -- used in this lesson's `main.py`. Best for scripting, automation, and programmatic access to results.
2. **CLI** -- the `evalhub` command-line tool. Best for quick ad-hoc runs from the terminal.

The CLI equivalent of this lesson is:

```bash
evalhub eval run --config eval.yaml
```

The `eval.yaml` file included in this directory defines the same job.

### Model connection modes

EvalHub connects to model endpoints over HTTP using the OpenAI-compatible API:

- **No auth** -- for models on trusted internal networks (used in this tutorial).
- **ServiceAccount token** -- for OpenShift AI models protected by Authorino.
- **API key** -- for external APIs, stored as Kubernetes Secrets.

### Viewing results in MLflow

Every evaluation run is recorded in MLflow. After the job completes, open `http://localhost:5000` to see:

- Experiment runs grouped by name
- Per-benchmark metrics (accuracy, pass rate, etc.)
- Tags you attached to the run

## Step-by-Step

### Step 1: Connect and check health

The script creates a `SyncEvalHubClient` and calls `client.health()` to verify the server is reachable before doing anything else.

```python
with SyncEvalHubClient(base_url="http://localhost:8080") as client:
    health = client.health()
```

### Step 2: List available providers

Before submitting, the script calls `client.providers.list()` to show which benchmark providers are registered. This confirms the server is configured correctly.

### Step 3: Submit the evaluation job

A `JobSubmissionRequest` bundles the model endpoint, the benchmarks to run, and optional metadata:

```python
request = JobSubmissionRequest(
    name="first-evaluation",
    model=ModelConfig(url="http://localhost:1234/v1", name="gemma-4-e4b"),
    benchmarks=[
        BenchmarkConfig(id="mmlu", provider_id="lm_evaluation_harness",
                        parameters={"num_fewshot": 5}),
        BenchmarkConfig(id="hellaswag", provider_id="lm_evaluation_harness"),
    ],
)
job = client.jobs.submit(request)
```

### Step 4: Wait for completion

`wait_for_completion` polls the server until the job reaches a terminal state (COMPLETED, FAILED, or CANCELLED):

```python
completed_job = client.jobs.wait_for_completion(job.id, timeout=600)
```

### Step 5: Read results

The completed job object contains per-benchmark metrics. The script iterates over `completed_job.results.benchmarks` and prints each metric.

## Running the Lesson

```bash
cd tutorial/level_1/M2_running_evaluations/1_first_evaluation
uv sync
uv run python main.py
```

Alternatively, run via the CLI with the included config file:

```bash
evalhub eval run --config eval.yaml
```

## Expected Output

```
L1-M2.1 — Your First Evaluation
================================

============================================================
Step 1: Checking EvalHub server health
============================================================
  Server URL:  http://localhost:8080
  Health:      {'status': 'ok'}

============================================================
Step 2: Available benchmark providers
============================================================
  - lm_evaluation_harness: LM Evaluation Harness
    EleutherAI lm-evaluation-harness — 167+ benchmarks
  - garak: Garak
    Adversarial probing and vulnerability scanning
  ...

============================================================
Step 3: Submitting evaluation job
============================================================
  Job ID:      abc123-...
  Job state:   PENDING
  Model:       gemma-4-e4b @ http://localhost:1234/v1
  Benchmarks:  mmlu, hellaswag

============================================================
Step 4: Waiting for job completion
============================================================
  Waiting for job abc123-... ...
  Final state: COMPLETED

============================================================
Step 5: Evaluation results
============================================================
  Benchmark: mmlu (lm_evaluation_harness)
  ----------------------------------------
    accuracy: 0.6234
    ...

  Benchmark: hellaswag (lm_evaluation_harness)
  ----------------------------------------
    accuracy: 0.7521
    ...

============================================================
Done! View detailed results in MLflow at http://localhost:5000
============================================================
```

## Key Takeaways

- An **evaluation job** targets one model with one or more benchmarks from a provider.
- The SDK workflow is: connect, submit, wait, read results.
- `eval.yaml` is the declarative alternative -- same job, defined as a config file.
- Every run is automatically tracked in MLflow for later comparison.
- Always check server health before submitting jobs to get a clear error early.

## Next Steps

In **L1-M2.2 -- Benchmark Providers Deep Dive** you will explore all four built-in providers (lm-evaluation-harness, Garak, GuideLLM, LightEval), understand what each one measures, and run benchmarks across providers against the same model.
