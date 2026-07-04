# L1-M2.3 — Comparing Models and Versions

**Level:** Essentials
**Duration:** 30 min

## Overview

A single evaluation score is useful, but the real power of systematic evaluation is **comparison**. In this lesson you will run the same benchmarks against two models -- simulating a base model versus a fine-tuned model -- compare results side by side, and use EvalHub's experiment tagging to organize the comparison in MLflow. You will learn to detect improvements and regressions before promoting a model.

## Prerequisites

- Completed: L1-M2.1 (Your First Evaluation) and L1-M2.2 (Benchmark Providers Deep Dive)
- EvalHub server running (see `infra/README.md`)
- Two model endpoints accessible (or adjust `MODELS` in `main.py` to point to your endpoints)

## Concepts

### Why compare models?

Every model change -- fine-tuning, quantization, prompt template updates, new training data -- is a hypothesis: "this change makes the model better." Evaluation turns that hypothesis into evidence. Without comparison, you are guessing.

### Common comparison scenarios

| Scenario | What you are comparing | What to watch for |
|----------|----------------------|-------------------|
| **Base vs fine-tuned** | Same architecture, different training | Improvement on target task, regression on general knowledge |
| **Different quantization** | FP16 vs FP8 vs INT4 | Accuracy drop from compression, latency improvement |
| **Different model sizes** | 7B vs 13B vs 70B | Cost-performance tradeoff |
| **Version upgrades** | v1.0 vs v1.1 | Regressions introduced by new training data |

### Experiment tagging with ExperimentConfig

EvalHub lets you attach metadata to evaluation runs via `ExperimentConfig`. This groups related runs together in MLflow so you can filter and compare them later:

```python
experiment=ExperimentConfig(
    name="model-comparison-base-vs-finetuned",
    tags=[
        ExperimentTag(key="comparison_group", value="base-vs-finetuned"),
        ExperimentTag(key="model_variant", value="base-model"),
    ],
)
```

All runs with the same `comparison_group` tag appear together in MLflow's comparison view.

### Detecting regressions

A model may improve on the target task but regress on other capabilities. For example, fine-tuning on medical data might improve MedQA scores but hurt general reasoning (HellaSwag). Always evaluate on a broad set of benchmarks, not just the target domain.

## Step-by-Step

### Step 1: Define model configurations

The script defines two models -- a "base" and a "fine-tuned" variant -- each with its own endpoint URL:

```python
MODELS = [
    {"name": "base-model",      "url": "http://localhost:8000/v1", "label": "Base Model (FP16)"},
    {"name": "finetuned-model", "url": "http://localhost:8001/v1", "label": "Fine-tuned Model (FP16)"},
]
```

### Step 2: Submit evaluations for both models

Each model is evaluated on the same benchmarks (MMLU, HellaSwag) with an `ExperimentConfig` that tags the run for easy comparison in MLflow:

```python
request = JobSubmissionRequest(
    name=f"compare-{model_info['name']}",
    model=ModelConfig(url=model_info["url"], name=model_info["name"]),
    benchmarks=BENCHMARKS,
    experiment=ExperimentConfig(
        name=run_label,
        tags=[ExperimentTag(key="comparison_group", value=run_label)],
    ),
)
```

### Step 3: Compare results side by side

After both jobs complete, the script prints a comparison table showing each benchmark's metrics for both models, plus the percentage change:

```
  Benchmark       Metric    Base Model    Fine-tuned    Change
  mmlu            accuracy  0.6234        0.6891        +10.5%
  hellaswag       accuracy  0.7521        0.7312        -2.8%
```

### Step 4: Review the summary

The script counts how many metrics improved, regressed, or stayed the same, and prints a recommendation -- for example, warning you when regressions are detected.

## Running the Lesson

```bash
cd tutorial/level_1/M2_running_evaluations/3_comparing_models
uv sync
uv run python main.py
```

## Expected Output

```
L1-M2.3 — Comparing Models and Versions
========================================

  Connected to EvalHub at http://localhost:8080

============================================================
Step 1: Submitting evaluations for both models
============================================================

  Submitting evaluation for: Base Model (FP16)
    Endpoint: http://localhost:8000/v1
    Job ID: abc123-...

  Submitting evaluation for: Fine-tuned Model (FP16)
    Endpoint: http://localhost:8001/v1
    Job ID: def456-...

============================================================
Step 2: Collecting results
============================================================

  Waiting for: Base Model (FP16) ...
    State: COMPLETED
  Waiting for: Fine-tuned Model (FP16) ...
    State: COMPLETED

============================================================
Step 3: Side-by-side comparison
============================================================

  Benchmark       Metric               Base Model (FP16)  Fine-tuned ...   Change
  -------------------------------------------------------------------------------------
  hellaswag       accuracy             0.7521             0.7312           -2.8%
  mmlu            accuracy             0.6234             0.6891           +10.5%

============================================================
Step 4: Summary and recommendation
============================================================

  Metrics improved:  1/2
  Metrics regressed: 1/2
  Metrics unchanged: 0/2

  Recommendation: Fine-tuned Model (FP16) shows regressions on
  1 metric(s). Investigate before promoting.

============================================================
View detailed comparison in MLflow at http://localhost:5000
  Filter by experiment tag: comparison_group=model-comparison-base-vs-finetuned
============================================================
```

## Key Takeaways

- Always compare models on the **same benchmarks** to get a fair comparison.
- Use `ExperimentConfig` with tags to group comparison runs in MLflow.
- Calculate improvement/regression percentages to quantify the impact of changes.
- A model that improves on one benchmark but regresses on another needs further investigation -- do not blindly promote.
- MLflow's experiment comparison view is your best friend for tracking model quality over time.

## Next Steps

In **L1-M3.1 -- Creating Evaluation Collections** you will learn how to bundle multiple benchmarks into a reusable, versioned collection with weights and pass/fail thresholds -- turning ad-hoc comparisons into automated quality gates.
