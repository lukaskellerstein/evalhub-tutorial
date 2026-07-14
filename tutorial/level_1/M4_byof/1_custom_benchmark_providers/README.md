# L1-M4.1 -- Custom Benchmark Providers (BYOF)

**Level:** Essentials
**Duration:** 1 hour

## Overview

EvalHub's built-in providers cover broad evaluation needs, but many teams need domain-specific evaluation -- legal accuracy, medical terminology, financial compliance, or custom agent metrics. Bring Your Own Framework (BYOF) lets you plug any evaluation logic into EvalHub by implementing a single abstract method.

## Prerequisites

- Completed: L1-M3.2 (Quality Gates)
- EvalHub server running (see `infra/README.md`)
- LMStudio running with Gemma 4 E4B loaded (`lms server start && lms load google/gemma-4-e4b`)
- Familiarity with Python abstract base classes

## Concepts

### BYOF Architecture

EvalHub's provider system is pluggable. Each built-in provider (lm-evaluation-harness, Garak, GuideLLM, LightEval) is an implementation of the `FrameworkAdapter` abstract base class. BYOF gives you the same interface.

### The FrameworkAdapter Contract

Implement one abstract method:

```python
from evalhub.adapter import FrameworkAdapter, JobSpec, JobCallbacks, JobResults

class MyAdapter(FrameworkAdapter):
    def run_benchmark_job(self, config: JobSpec, callbacks: JobCallbacks) -> JobResults:
        # Your evaluation logic here
        ...
```

**JobSpec** tells you what to evaluate:
- `config.model` -- the model endpoint (URL, name, auth)
- `config.benchmark_id` -- which benchmark to run
- `config.parameters` -- benchmark-specific configuration

**JobCallbacks** lets you report progress:
- `callbacks.report_status(update)` -- report phase and progress to EvalHub

**JobResults** is what you return:
- Per-metric scores (`EvaluationResult` list)
- Overall score, example count, duration

### Evaluation Lifecycle

Your adapter progresses through phases:
1. `INITIALIZING` -- setup
2. `LOADING_DATA` -- load test data
3. `RUNNING_EVALUATION` -- evaluate the model
4. `POST_PROCESSING` -- compute aggregate metrics
5. Return `JobResults`

### Use Cases

- **Domain-specific evaluation**: legal Q&A accuracy, medical terminology
- **Agent evaluation**: task completion rate, tool calling accuracy
- **RAG evaluation**: faithfulness, context relevance (via RAGAS adapter)
- **Custom benchmarks**: internal quality tests specific to your application

## Step-by-Step

### Step 1: Define the Adapter

The `DomainAccuracyAdapter` in `main.py` evaluates domain-specific Q&A accuracy:

```python
class DomainAccuracyAdapter(FrameworkAdapter):
    def run_benchmark_job(self, config: JobSpec, callbacks: JobCallbacks) -> JobResults:
        # Report progress through phases
        callbacks.report_status(JobStatusUpdate(
            status=AdapterJobStatus.RUNNING,
            phase=JobPhase.RUNNING_EVALUATION,
            progress=0.5,
        ))
        # Evaluate and return results
        return JobResults(
            results=[EvaluationResult(metric_name="accuracy", metric_value=0.75)],
            ...
        )
```

### Step 2: Create Test Data

For this tutorial, we use hardcoded Q&A pairs. In production, you'd load from a dataset.

### Step 3: Run Locally

The lesson includes a `PrintCallbacks` implementation that prints progress to the console, simulating what EvalHub does in production.

### Step 4: Examine Results

The adapter returns structured metrics (accuracy, precision, recall, F1) that EvalHub tracks in MLflow.

### Step 5: Registration

In production, you package your adapter as a container image and register it with EvalHub. Once registered, it works with all EvalHub features: collections, quality gates, CI/CD, and Kueue scheduling.

## Running the Lesson

```bash
cd tutorial/level_1/M4_byof/1_custom_benchmark_providers
uv sync
uv run python main.py
```

## Expected Output

```
L1-M4.1 -- Custom Benchmark Providers (BYOF)
=============================================

============================================================
Step 1: Creating the DomainAccuracyAdapter
============================================================
  Adapter class: DomainAccuracyAdapter
  Base class:    FrameworkAdapter
  Method:        run_benchmark_job(config, callbacks) -> JobResults

============================================================
Step 2: Preparing test inputs
============================================================
  Job ID:       local-test-001
  Provider:     domain_accuracy
  Benchmark:    domain_qa
  Model:        gemma-4-e4b
  Q&A pairs:    8

============================================================
Step 3: Running the adapter locally
============================================================
  [INITIALIZING        ]     0%  Preparing domain accuracy evaluation
  [LOADING_DATA        ]    10%  Loading 8 Q&A pairs
  [RUNNING_EVALUATION  ]    20%  Evaluating model responses
  [RUNNING_EVALUATION  ]    28%  Evaluated 1/8: correct
  ...
  [POST_PROCESSING     ]    90%  Computing metrics

============================================================
Step 4: Evaluation results
============================================================
  Model:             gemma-4-e4b
  Benchmark:         domain_qa
  Examples evaluated: 8
  Duration:          1.52s
  Overall score:     0.7500

  Metric              Value
  ----------------------------
  accuracy            0.7500
  precision           1.0000
  recall              0.7500
  f1_score            0.8571
```

## Key Takeaways

- BYOF lets you extend EvalHub with any evaluation framework by implementing `FrameworkAdapter`
- The single abstract method `run_benchmark_job` receives a `JobSpec` and returns `JobResults`
- Use `JobCallbacks.report_status()` to report progress through evaluation phases
- Return structured `EvaluationResult` metrics that EvalHub tracks in MLflow
- Once registered, custom providers work with collections, quality gates, and CI/CD -- just like built-in providers

## Next Steps

You've completed Level 1! You now understand EvalHub's architecture, can run evaluations, create collections with quality gates, and build custom providers.

In Level 2, you'll apply these skills to production workflows: Evaluation-Driven Development (L2-M1.1), CI/CD integration (L2-M1.2), Kueue GPU scheduling (L2-M2.1), and agent/RAG evaluation (L2-M2.4).
