# L2-M1.2 — CI/CD Integration

**Level:** Practitioner
**Duration:** 1 hour

## Overview

Automating evaluations in CI/CD pipelines ensures every change is tested against quality gates before it ships. This lesson shows how to integrate EvalHub into GitHub Actions, generate evaluation workflows, and implement cost-effective trigger strategies.

## Prerequisites

- Completed: L2-M1.1 (EDD Workflow), L1-M2.1 (Your First Evaluation)
- EvalHub server running (see `infra/README.md`)
- LMStudio running locally with Gemma4-E4B model loaded (serving at `http://localhost:1234/v1`)
- Familiarity with GitHub Actions or similar CI systems

## Concepts

### Why CI/CD Integration?

In L2-M1.1, you ran the EDD cycle manually. In production, evaluations must run automatically:
- **On every PR** that touches prompt templates or model config
- **On merge to main** for comprehensive evaluation
- **Nightly** for full-suite regression testing
- **Pre-deployment** as a final gate

### Configuration as Code

Store evaluation configs (`eval.yaml`) in your repository. This ensures:
- Evaluations are versioned alongside code
- Review changes to evaluation criteria in PRs
- Reproducible evaluation runs

### Cost Management Strategy

Not all evaluations are equal in cost and time:

| Trigger | Benchmarks | Time | Cost |
|---------|-----------|------|------|
| PR | Quick subset (mmlu, hellaswag) | ~5 min | Low |
| Merge to main | Full collection | ~30 min | Medium |
| Nightly | All providers + safety | ~2 hours | High |

### CLI for CI

The `evalhub eval run --config eval.yaml --wait` command:
- Blocks until evaluation completes
- Returns non-zero exit code on failure
- Perfect for CI pipeline steps

## Step-by-Step

### Step 1: Create Evaluation Config

The `eval.yaml` in this directory defines what to evaluate:

```yaml
name: "ci-evaluation"
model:
  url: "http://localhost:1234/v1"
  name: "gemma-4-e4b"
benchmarks:
  - id: mmlu
    provider_id: lm_evaluation_harness
    parameters:
      num_fewshot: 5
  - id: hellaswag
    provider_id: lm_evaluation_harness
```

### Step 2: Generate GitHub Actions Workflows

The script generates two workflow files:
- **PR workflow**: lightweight evaluation on every pull request
- **Nightly workflow**: comprehensive evaluation suite

### Step 3: CI Evaluation Script

The Python evaluation runner:
1. Loads config from `eval.yaml`
2. Submits the job to EvalHub
3. Waits for completion
4. Checks results against quality gates
5. Exits with code 0 (pass) or 1 (fail)

### Step 4: Cost Management

Different trigger points run different evaluation scopes to balance speed and coverage.

## Running the Lesson

```bash
cd tutorial/level_2/M1_evaluation_driven_development/2_cicd_integration
uv sync
uv run python main.py
```

## Expected Output

```
============================================================
L2-M1.2 — CI/CD Integration
============================================================

============================================================
Step 1: Evaluation configuration (eval.yaml)
============================================================
  Loaded config: ci-evaluation
  Model: gemma-4-e4b at http://localhost:1234/v1
  Benchmarks: mmlu, hellaswag

============================================================
Step 2: Generated GitHub Actions — PR Workflow
============================================================
  name: EvalHub PR Evaluation
  on:
    pull_request:
      paths: ['prompts/**', 'model-config/**']
  ...

============================================================
Step 3: Generated GitHub Actions — Nightly Workflow
============================================================
  name: EvalHub Nightly Evaluation
  on:
    schedule:
      - cron: '0 2 * * *'
  ...

============================================================
Step 4: CI evaluation script demo
============================================================
  Submitting CI evaluation job ...
  Job ID: ...
  Waiting for completion ...
  Gate result: PASS / FAIL

============================================================
Step 5: Cost management strategy
============================================================
  PR:     2 benchmarks  (~5 min, low cost)
  Merge:  5 benchmarks  (~30 min, medium cost)
  Nightly: all providers (~2 hours, high cost)
```

## Key Takeaways

- `evalhub eval run --config eval.yaml --wait` is the CI integration point
- Store `eval.yaml` in your repo for versioned, reviewable evaluation configs
- Use different trigger patterns for different cost/coverage tradeoffs
- PR evaluations should be fast and cheap; nightly evaluations should be comprehensive
- Non-zero exit codes from EvalHub CLI block CI pipelines automatically

## Next Steps

In L2-M2.1, you'll learn how Kueue manages GPU scheduling for evaluation workloads so evaluations don't starve your serving infrastructure.
