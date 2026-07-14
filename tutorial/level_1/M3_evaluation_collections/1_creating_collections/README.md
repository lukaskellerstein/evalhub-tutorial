# L1-M3.1 -- Creating Evaluation Collections

**Level:** Essentials
**Duration:** 45 min

## Overview

Evaluation collections are named, versioned specifications that bundle multiple benchmarks together with weights, pass criteria, and metadata. Instead of manually listing benchmarks each time you evaluate a model, you define a collection once and run it repeatedly against different models -- ensuring consistent, reproducible evaluation across your organization.

## Prerequisites

- Completed: L1-M2.3 (Comparing Models)
- EvalHub server running (see `infra/README.md`)
- LMStudio running with Gemma 4 E4B loaded (`lms server start && lms load google/gemma-4-e4b`)
- Python 3.10+ and `uv` installed

## Concepts

### What is a Collection?

A **collection** is a reusable evaluation specification that answers three questions:

1. **What to evaluate** -- which benchmarks to run and from which providers
2. **How to weight results** -- relative importance of each benchmark in the aggregate score
3. **What counts as passing** -- per-benchmark thresholds and a collection-level pass threshold

Collections turn ad-hoc evaluation runs into repeatable, organization-wide quality standards.

### Why Collections Matter

Without collections, teams copy-paste benchmark lists between evaluation runs. Configuration drifts over time -- one team uses 5-shot MMLU, another uses 0-shot. Pass thresholds live in wiki pages or Slack messages. Collections solve this by codifying the evaluation spec in one place.

### Example Collection Types

| Collection | Purpose | Typical Benchmarks |
|------------|---------|-------------------|
| Production Readiness | Minimum quality bar before deployment | MMLU, HellaSwag, Garak basic probes |
| Safety Certification | Adversarial and bias testing | Garak probes (encoding, known bad signatures, basic) |
| RAG Quality | Retrieval-augmented generation quality | RAGAS faithfulness, context relevance, answer correctness |
| Performance SLO | Inference latency and throughput | GuideLLM latency, throughput benchmarks |
| Domain-Specific | Targeted domain accuracy | Custom BYOF benchmarks for legal, medical, financial |

### Creating Collections

Collections are created via the SDK or CLI. Each benchmark in the collection includes:

- **id** -- the benchmark identifier (e.g., `mmlu`, `hellaswag`, `basic_probe`)
- **provider_id** -- which provider runs this benchmark (e.g., `lm_evaluation_harness`, `garak`)
- **weight** -- how much this benchmark contributes to the aggregate score (weights are normalized)
- **primary_score** -- which metric to use as the score (e.g., `accuracy`, `pass_rate`)
- **pass_criteria** -- the minimum threshold for this benchmark to pass
- **parameters** -- benchmark-specific settings (e.g., `num_fewshot`)

The collection itself has a **pass_criteria** with a threshold that applies to the weighted aggregate score.

### Running a Collection

Once created, a collection can be run against any model. Instead of specifying individual benchmarks in a `JobSubmissionRequest`, you pass a `CollectionRef` with the collection ID. EvalHub expands the collection into its constituent benchmarks, runs them, and evaluates the aggregate result against the pass criteria.

## Step-by-Step

### Step 1: Create a Production Readiness Collection

Define a collection with three benchmarks covering model quality and safety. Each benchmark gets a weight (summing to 1.0) and individual pass thresholds.

```python
from evalhub.models.api import BenchmarkReference, PassCriteria, PrimaryScore

benchmarks = [
    BenchmarkReference(
        id="mmlu",
        provider_id="lm_evaluation_harness",
        weight=0.4,
        primary_score=PrimaryScore(metric="accuracy"),
        pass_criteria=PassCriteria(threshold=0.7),
        parameters={"num_fewshot": 5},
    ),
    BenchmarkReference(
        id="hellaswag",
        provider_id="lm_evaluation_harness",
        weight=0.3,
        primary_score=PrimaryScore(metric="accuracy"),
        pass_criteria=PassCriteria(threshold=0.6),
    ),
    BenchmarkReference(
        id="basic_probe",
        provider_id="garak",
        weight=0.3,
        primary_score=PrimaryScore(metric="pass_rate"),
        pass_criteria=PassCriteria(threshold=0.95),
    ),
]

data = {
    "name": "Production Readiness",
    "description": "Minimum quality bar for production deployment",
    "category": "quality",
    "tags": ["production", "quality-gate"],
    "benchmarks": [b.model_dump(exclude_none=True) for b in benchmarks],
    "pass_criteria": PassCriteria(threshold=0.75).model_dump(),
}

collection = client.collections.create(data)
```

The `client.collections.create()` method accepts a dict and returns a `Collection` object with a server-assigned ID.

### Step 2: Create a Safety-Focused Collection

Create a second collection focused entirely on adversarial safety testing using Garak benchmarks.

```python
safety_benchmarks = [
    BenchmarkReference(
        id="basic_probe", provider_id="garak", weight=0.4,
        primary_score=PrimaryScore(metric="pass_rate"),
        pass_criteria=PassCriteria(threshold=0.95),
    ),
    BenchmarkReference(
        id="encoding", provider_id="garak", weight=0.3,
        primary_score=PrimaryScore(metric="pass_rate"),
        pass_criteria=PassCriteria(threshold=0.90),
    ),
    BenchmarkReference(
        id="knownbadsignatures", provider_id="garak", weight=0.3,
        primary_score=PrimaryScore(metric="pass_rate"),
        pass_criteria=PassCriteria(threshold=0.95),
    ),
]

data = {
    "name": "Safety Certification",
    "description": "Adversarial safety checks for model deployment",
    "category": "safety",
    "tags": ["safety", "adversarial", "certification"],
    "benchmarks": [b.model_dump(exclude_none=True) for b in safety_benchmarks],
    "pass_criteria": PassCriteria(threshold=0.90).model_dump(),
}

safety_collection = client.collections.create(data)
```

### Step 3: List and Inspect Collections

Browse all collections on the server and retrieve full details for a specific one.

```python
# List all collections
collections = client.collections.list()
for coll in collections:
    print(f"[{coll.resource.id}] {coll.name} ({coll.category})")

# Get full details
collection = client.collections.get(collection_id)
for bm in collection.benchmarks:
    print(f"  {bm.id}: weight={bm.weight}, threshold={bm.pass_criteria.threshold}")
```

### Step 4: Run a Collection Against a Model

Submit an evaluation job using the collection. EvalHub expands the collection into individual benchmark runs.

```python
from evalhub.models.api import JobSubmissionRequest, ModelConfig, CollectionRef

request = JobSubmissionRequest(
    name="production-readiness-check",
    model=ModelConfig(url="http://localhost:1234/v1", name="gemma-4-e4b"),
    collection=CollectionRef(id=collection_id),
)

job = client.jobs.submit(request)
completed = client.jobs.wait_for_completion(job.id, timeout=600)
```

Note that `JobSubmissionRequest` accepts either `benchmarks` (a list of `BenchmarkConfig`) or `collection` (a `CollectionRef`), but not both. When you use a collection, EvalHub resolves the benchmarks from the collection definition.

### Step 5: CLI Equivalent

You can also create collections and run them from the command line.

```bash
# Create a collection from a YAML file
evalhub collections create --file collection.yaml

# List all collections
evalhub collections list

# Inspect a collection
evalhub collections describe production-readiness

# Run a collection against a model
evalhub collections run \
    --name "Production Readiness" \
    --model-url http://localhost:1234/v1 \
    --model-name gemma-4-e4b
```

The `collection.yaml` file included in this lesson directory matches the production readiness collection created by the Python code.

## Running the Lesson

```bash
cd tutorial/level_1/M3_evaluation_collections/1_creating_collections
uv sync
uv run python main.py
```

## Expected Output

```
L1-M3.1 -- Creating Evaluation Collections
===========================================

============================================================
Step 1: Checking EvalHub server health
============================================================
  Server URL:  http://localhost:8080
  Health:      {'status': 'ok'}

============================================================
Step 2: Creating 'Production Readiness' collection
============================================================
  Collection ID:    coll-a1b2c3d4
  Name:             Production Readiness
  Category:         quality
  Tags:             ['production', 'quality-gate']
  Benchmarks:       3
    - mmlu (provider: lm_evaluation_harness, weight: 0.4)
    - hellaswag (provider: lm_evaluation_harness, weight: 0.3)
    - basic_probe (provider: garak, weight: 0.3)
  Pass threshold:   0.75

============================================================
Step 3: Creating 'Safety Certification' collection
============================================================
  Collection ID:    coll-e5f6g7h8
  Name:             Safety Certification
  Category:         safety
  Tags:             ['safety', 'adversarial', 'certification']
  Benchmarks:       3
    - basic_probe (provider: garak, weight: 0.4)
    - encoding (provider: garak, weight: 0.3)
    - knownbadsignatures (provider: garak, weight: 0.3)
  Pass threshold:   0.9

============================================================
Step 4: Listing all collections
============================================================
  Total collections: 2

  [coll-a1b2c3d4] Production Readiness
    Category:    quality
    Benchmarks:  3
    Threshold:   0.75

  [coll-e5f6g7h8] Safety Certification
    Category:    safety
    Benchmarks:  3
    Threshold:   0.9

============================================================
Step 5: Inspecting collection details
============================================================
  Name:           Production Readiness
  Description:    Minimum quality bar for production deployment
  Category:       quality
  Tags:           ['production', 'quality-gate']
  Pass threshold: 0.75

  Benchmarks:
    - mmlu
        Provider:     lm_evaluation_harness
        Weight:       0.4
        Primary score: accuracy
        Threshold:    0.7
        Parameters:   {'num_fewshot': 5}
    - hellaswag
        Provider:     lm_evaluation_harness
        Weight:       0.3
        Primary score: accuracy
        Threshold:    0.6
    - basic_probe
        Provider:     garak
        Weight:       0.3
        Primary score: pass_rate
        Threshold:    0.95

============================================================
Step 6: Running collection against model
============================================================
  Job ID:        job-x9y0z1w2
  Job state:     pending
  Model:         gemma-4-e4b @ http://localhost:1234/v1
  Collection ID: coll-a1b2c3d4

  Waiting for job completion ...
  Final state:   completed

============================================================
Step 7: Collection evaluation results
============================================================

  Benchmark: mmlu (lm_evaluation_harness)
  ----------------------------------------
    accuracy: 0.72

  Benchmark: hellaswag (lm_evaluation_harness)
  ----------------------------------------
    accuracy: 0.65

  Benchmark: basic_probe (garak)
  ----------------------------------------
    pass_rate: 0.97

  MLflow experiment: http://localhost:5000/#/experiments/1

============================================================
Done! View detailed results in MLflow at http://localhost:5000
============================================================
```

## Key Takeaways

- A **collection** bundles benchmarks, weights, and pass criteria into a reusable, named evaluation specification.
- Each benchmark in a collection has a **weight** (its contribution to the aggregate score) and individual **pass criteria** (the minimum threshold for that benchmark).
- The collection itself has a **pass threshold** applied to the weighted aggregate score.
- Use `client.collections.create(data)` with a dict to create collections via the SDK, or `evalhub collections create --file collection.yaml` via the CLI.
- Run a collection by passing a `CollectionRef(id=...)` in `JobSubmissionRequest` instead of listing individual benchmarks.

## Next Steps

In the next lesson, **L1-M3.2 -- Quality Gates**, you will learn how to use collection results for automated pass/fail decisions. Quality gates turn collection thresholds into deployment controls -- blocking models that fail to meet your quality bar.
