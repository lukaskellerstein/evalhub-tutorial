# L1-M3.2 -- Quality Gates

**Level:** Essentials
**Duration:** 30 min

## Overview

Quality gates are automated pass/fail decisions that determine whether a model is ready for deployment. This lesson teaches you how to define per-benchmark and collection-level thresholds, run evaluations against them, and interpret the gate results -- PASS, FAIL, or WARNING.

## Prerequisites

- Completed: L1-M3.1 (Creating Collections)
- EvalHub server running (see `infra/README.md`)
- LMStudio running with Gemma 4 E4B loaded (`lms server start && lms load google/gemma-4-e4b`)

## Concepts

### What is a Quality Gate?

A quality gate is an automated go/no-go decision point for model deployment. Instead of manually reviewing evaluation scores and deciding whether a model is "good enough", you define thresholds up front and let the gate make the call.

This is the same idea as a build gate in CI/CD: if tests fail, the build does not ship. With quality gates, if evaluation scores fall below your thresholds, the model does not deploy.

### Two Levels of Thresholds

Quality gates operate at two levels:

| Level | What it checks | Example |
|-------|---------------|---------|
| **Per-benchmark** | Individual benchmark score vs its threshold | MMLU accuracy >= 0.70 |
| **Collection-level** | Weighted aggregate of all benchmarks vs collection threshold | Weighted average >= 0.75 |

A model must satisfy the collection-level threshold to pass the gate. Per-benchmark thresholds give you visibility into which specific areas are weak, even if the overall aggregate passes.

### Gate Results

| Result | Meaning |
|--------|---------|
| **PASS** | Aggregate score meets the collection threshold with comfortable margin |
| **WARNING** | Aggregate score meets the threshold but is within 5% above it -- the model passes but is dangerously close to failing |
| **FAIL** | Aggregate score falls below the collection threshold |

### How the Gate Logic Works

```
For each benchmark in the collection:
  1. Look up the primary_score metric (e.g., "accuracy")
  2. Compare the score against the benchmark's pass_criteria threshold
  3. Multiply the score by the benchmark's weight

Aggregate = sum(weight * score) / sum(weights)

If aggregate < collection_threshold:       FAIL
If aggregate < collection_threshold * 1.05: WARNING
Otherwise:                                  PASS
```

### Integration with Deployment Pipelines

Quality gates are building blocks for automated model promotion. In a typical workflow:

1. Train or update a model
2. Run an evaluation collection against it
3. Evaluate the quality gate
4. If PASS -- promote the model to the next environment
5. If FAIL -- block promotion and alert the team
6. If WARNING -- flag for manual review

In Level 2, you will integrate quality gates directly into CI/CD pipelines so this flow is fully automated.

## Step-by-Step

### Step 1: Connect to EvalHub

The lesson starts by connecting to the EvalHub server and verifying it is healthy.

```python
with SyncEvalHubClient(base_url="http://localhost:8080") as client:
    health = client.health()
```

### Step 2: Create Collections with Different Thresholds

We create two collections to demonstrate both passing and failing gates:

**Standard collection** -- achievable thresholds that a well-performing model should meet:
- MMLU: accuracy >= 0.70 (weight 0.4)
- HellaSwag: accuracy >= 0.60 (weight 0.3)
- basic_probe (Garak): pass_rate >= 0.95 (weight 0.3)
- Collection-level aggregate: >= 0.75

**Strict collection** -- impossibly high thresholds to demonstrate a failing gate:
- All benchmarks: threshold >= 0.99
- Collection-level aggregate: >= 0.99

```python
standard_collection = client.collections.create(ACHIEVABLE_COLLECTION)
strict_collection = client.collections.create(STRICT_COLLECTION)
```

### Step 3: Run the Standard Quality Gate

We submit an evaluation using the standard collection, wait for completion, then evaluate the quality gate. With realistic thresholds, a capable model should pass.

```python
job = client.jobs.submit(JobSubmissionRequest(
    name="quality-gate-standard",
    model=ModelConfig(url="http://localhost:1234/v1", name="gemma-4-e4b"),
    collection=CollectionRef(id=standard_collection.resource.id),
))
completed = client.jobs.wait_for_completion(job.id, timeout=600)
gate_result = evaluate_quality_gate(completed, standard_collection)
```

### Step 4: Run the Strict Quality Gate

We run the same model against the strict collection. With thresholds at 0.99, the model will almost certainly fail, demonstrating what a blocked deployment looks like.

The `evaluate_quality_gate()` function prints a per-benchmark breakdown showing exactly which benchmarks fell short, making it easy to diagnose why a gate failed.

## Running the Lesson

```bash
cd tutorial/level_1/M3_evaluation_collections/2_quality_gates
uv sync
uv run python main.py
```

## Expected Output

```
L1-M3.2 -- Quality Gates
========================

============================================================
Step 1: Connecting to EvalHub server
============================================================
  Server URL: http://localhost:8080
  Health:     {'status': 'ok'}

============================================================
Step 2: Creating collections with different thresholds
============================================================

  --- Standard (achievable) thresholds ---
  Created: quality-gate-standard (id=coll_abc123)
  Benchmarks: 3
  Collection threshold: 0.75

  --- Strict (impossibly high) thresholds ---
  Created: quality-gate-strict (id=coll_def456)
  Benchmarks: 3
  Collection threshold: 0.99

============================================================
Step 3: Running standard quality gate
============================================================
  Job ID: job_111 (state: pending)
  Waiting for completion ...
  Final state: completed

  Quality Gate: quality-gate-standard
  ------------------------------------------------------
  Benchmark         Score  Threshold   Status
  ----------------------------------------------
  mmlu             0.7520       0.70     PASS
  hellaswag        0.8100       0.60     PASS
  basic_probe      0.9700       0.95     PASS
  ----------------------------------------------
  Weighted aggregate score:  0.8318
  Collection threshold:      0.75

  Gate result: PASS

============================================================
Step 4: Running strict quality gate
============================================================
  Job ID: job_222 (state: pending)
  Waiting for completion ...
  Final state: completed

  Quality Gate: quality-gate-strict
  ------------------------------------------------------
  Benchmark         Score  Threshold   Status
  ----------------------------------------------
  mmlu             0.7520       0.99     FAIL
  hellaswag        0.8100       0.99     FAIL
  basic_probe      0.9700       0.99     FAIL
  ----------------------------------------------
  Weighted aggregate score:  0.8318
  Collection threshold:      0.99

  Gate result: FAIL

============================================================
Step 5: Quality gate summary
============================================================

  Collection                     Gate Result
  --------------------------------------------
  quality-gate-standard                  PASS
  quality-gate-strict                    FAIL

  The standard gate uses realistic thresholds that a
  well-performing model can achieve. The strict gate sets
  thresholds at 0.99 -- nearly impossible to meet -- so
  it demonstrates what a failing gate looks like.

============================================================
Done! Quality gates let you automate go/no-go decisions
for model deployment. In Level 2, you will integrate
gates into CI/CD pipelines for fully automated workflows.
============================================================
```

## Key Takeaways

- Quality gates automate pass/fail decisions for model deployment by checking evaluation scores against predefined thresholds.
- Thresholds operate at two levels: per-benchmark (individual scores) and collection-level (weighted aggregate).
- Gate results are PASS, FAIL, or WARNING -- where WARNING means the model passes but is within 5% of the threshold.
- Running the same model against different threshold sets demonstrates how gate strictness controls deployment readiness.
- Quality gates are the foundation for automated model promotion pipelines, which you will build in Level 2.

## Next Steps

In the next module, **L1-M4.1 -- Custom Benchmark Providers (BYOF)**, you will learn how to extend EvalHub with your own evaluation framework by implementing the `FrameworkAdapter` interface. This lets you plug domain-specific evaluations into EvalHub's orchestration layer.
