# L2-M1.1 — EDD Workflow

**Level:** Practitioner
**Duration:** 45 min

## Overview

Evaluation-Driven Development (EDD) is TDD for AI: you define what "good" means via evaluation collections *before* making changes, then run evaluations to verify each iteration. This lesson walks through the full EDD cycle using EvalHub.

## Prerequisites

- Completed: L1-M3.1 (Creating Collections), L1-M3.2 (Quality Gates)
- EvalHub server running (see `infra/README.md`)
- LMStudio running locally with Gemma4-E4B model loaded (serving at `http://localhost:1234/v1`)

## Concepts

### What is Evaluation-Driven Development?

Traditional software uses unit tests to verify behavior. AI systems need evaluation suites — collections of benchmarks that define the quality bar. EDD makes this systematic:

1. **Define** — Create evaluation collections that encode what "good" means
2. **Change** — Modify the model, prompt, retrieval config, or fine-tuning data
3. **Evaluate** — Run the collection against the changed system
4. **Check** — Did it pass the quality gate?
5. **Iterate or Ship** — If pass → deploy. If fail → iterate.

### Collection-First Approach

Start with evaluations before building features. In L1-M3.1, you learned to create collections with thresholds. EDD makes this the *first* step, not an afterthought.

### Collection Evolution

As requirements change, collections evolve:
- Tighten thresholds after improving model quality
- Add new benchmarks for new capabilities
- Adjust weights to reflect changing priorities

### Team Workflows

- **Shared collections**: the whole team agrees on quality bar
- **Per-team thresholds**: ML team vs product team may have different gates
- **Version tracking**: ExperimentConfig tags track which collection version was used

## Step-by-Step

### Step 1: Define Quality Standards

Create a collection that encodes what "good" means for your model:

```python
collection_data = {
    "name": "EDD Quality Gate",
    "description": "Evaluation-driven development quality standard",
    "category": "quality",
    "benchmarks": [
        {"id": "mmlu", "provider_id": "lm_evaluation_harness", "weight": 0.5, ...},
        {"id": "hellaswag", "provider_id": "lm_evaluation_harness", "weight": 0.5, ...},
    ],
    "pass_criteria": {"threshold": 0.65},
}
```

### Step 2: Establish Baseline

Run the collection against your current model to record baseline scores.

### Step 3: Simulate a Change

Submit the same collection against a different model endpoint (representing a prompt change, fine-tune, or version bump).

### Step 4: Compare and Decide

Compare results between baseline and candidate. The script checks:
- Did each benchmark pass its individual threshold?
- Does the overall weighted score meet the collection threshold?
- Is the candidate better than or equal to the baseline?

### Step 5: Iterate

If the candidate fails, investigate which benchmarks regressed, adjust, and re-evaluate.

## Running the Lesson

```bash
cd tutorial/level_2/M1_evaluation_driven_development/1_edd_workflow
uv sync
uv run python main.py
```

## Expected Output

```
============================================================
L2-M1.1 — Evaluation-Driven Development (EDD) Workflow
============================================================

============================================================
Step 1: Define quality standards (create collection)
============================================================
  Created collection: EDD Quality Gate (id: ...)

============================================================
Step 2: Establish baseline — evaluate current model
============================================================
  Submitting baseline evaluation ...
  Baseline complete. State: COMPLETED

  Baseline Results:
    mmlu:      0.7200  (threshold: 0.60)  PASS
    hellaswag: 0.6800  (threshold: 0.55)  PASS
    Weighted score: 0.7000 (threshold: 0.65)  PASS

============================================================
Step 3: Make a change — evaluate candidate model
============================================================
  Submitting candidate evaluation ...
  Candidate complete. State: COMPLETED

============================================================
Step 4: Compare — did quality improve or regress?
============================================================
  Benchmark       Baseline    Candidate   Change
  mmlu            0.7200      0.7500      +4.2%
  hellaswag       0.6800      0.7000      +2.9%

============================================================
Step 5: Decision
============================================================
  Gate result: PASS
  Recommendation: Candidate improves over baseline. Safe to ship.
```

## Key Takeaways

- EDD makes evaluation the *first* step in AI development, not an afterthought
- Collections encode what "good" means — define them before making changes
- The EDD cycle (define → change → evaluate → check → iterate) is repeatable and automatable
- Use ExperimentConfig tags to track which collection version and model variant was tested
- Collections evolve as requirements change — tighten thresholds, add benchmarks

## Next Steps

In L2-M1.2, you'll integrate EDD into CI/CD pipelines so evaluations run automatically on every PR and block merges when quality gates fail.
