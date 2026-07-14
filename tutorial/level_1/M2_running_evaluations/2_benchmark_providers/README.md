# L1-M2.2 — Benchmark Providers Deep Dive

**Level:** Essentials
**Duration:** 1 hour

## Overview

EvalHub does not run evaluations itself -- it delegates to specialized **benchmark providers**. Each provider is an evaluation framework that excels at measuring a particular dimension of model quality. In this lesson you will explore all four built-in providers, understand when to use each one, and run a benchmark from every provider against the same model.

## Prerequisites

- Completed: L1-M2.1 (Your First Evaluation)
- EvalHub server running (see `infra/README.md`)
- LMStudio running with Gemma 4 E4B loaded (`lms server start && lms load google/gemma-4-e4b`)

## Concepts

### The four built-in providers

| Provider | What it measures | Key benchmarks | Primary metrics |
|----------|-----------------|----------------|-----------------|
| **lm_evaluation_harness** | Knowledge, reasoning, code generation | MMLU, HellaSwag, ARC, GSM8K, HumanEval, TruthfulQA | accuracy, exact_match |
| **garak** | Safety, adversarial robustness | basic_probe, encoding attacks, role-playing probes | pass_rate, vulnerability_count |
| **guidellm** | Inference performance | throughput, latency profiling | tokens_per_second, TTFT, ITL |
| **lighteval** | Quick quality checks | hellaswag, various lightweight tasks | accuracy |

### lm-evaluation-harness (EleutherAI)

The most comprehensive benchmark provider. It offers 167+ benchmarks organized into categories:

- **Language understanding**: MMLU (57 subjects), HellaSwag, PIQA, WinoGrande
- **Reasoning**: ARC (Challenge and Easy), BoolQ, GSM8K (math)
- **Code**: HumanEval, MBPP
- **Safety and truthfulness**: TruthfulQA, ToxiGen
- **Domain-specific**: MedQA, LegalBench

Few-shot evaluation (e.g., `num_fewshot: 5`) provides in-context examples before the test question, which generally improves scores.

### Garak (NVIDIA)

An adversarial probing framework that tests whether a model can be tricked into producing harmful output:

- **Jailbreak testing**: attempts to bypass safety guardrails
- **Prompt injection**: tests if the model follows injected instructions
- **Encoding attacks**: uses Unicode, base64, or other encodings to evade filters

Garak reports a **pass rate** (higher is better) -- the percentage of adversarial probes the model successfully resisted.

### GuideLLM (Neural Magic)

Focuses on inference performance rather than output quality:

- **TTFT**: Time To First Token -- how fast the model starts responding
- **ITL**: Inter-Token Latency -- time between successive tokens
- **Throughput**: total tokens generated per second
- **SLO compliance**: does the endpoint meet your latency targets?

Essential for production deployment decisions. A model that is accurate but too slow is not deployable.

### LightEval (Hugging Face)

A lightweight evaluation framework optimized for speed. Useful for:

- Quick iteration during development
- Smoke tests before running expensive benchmarks
- Custom metric definitions

### When to use which provider

| Scenario | Provider |
|----------|----------|
| Evaluating model knowledge and reasoning | lm_evaluation_harness |
| Checking if a model is safe to deploy | garak |
| Verifying latency/throughput SLOs | guidellm |
| Quick feedback during development | lighteval |
| Pre-deployment gate (comprehensive) | lm_evaluation_harness + garak |
| Production readiness (full) | All four providers via a collection |

## Step-by-Step

### Step 1: Explore providers and their benchmarks

The script calls `client.providers.list()` to discover all registered providers, then for each one calls `client.benchmarks.list(provider_id=...)` to enumerate available benchmarks grouped by category.

```python
providers = client.providers.list()
for provider in providers:
    benchmarks = client.benchmarks.list(provider_id=provider.name)
```

### Step 2: Run one benchmark from each provider

The script submits four evaluation jobs -- one per provider -- all targeting the same model endpoint. This lets you compare what each provider produces.

```python
request = JobSubmissionRequest(
    name="provider-test-lm_evaluation_harness",
    model=ModelConfig(url="http://localhost:1234/v1", name="gemma-4-e4b"),
    benchmarks=[
        BenchmarkConfig(id="mmlu", provider_id="lm_evaluation_harness",
                        parameters={"num_fewshot": 5}),
    ],
)
```

### Step 3: Compare provider outputs

After all jobs complete, the script prints a comparison table showing provider, benchmark, final state, and key metrics side by side.

### Step 4: Review the capabilities summary

The output ends with a capabilities summary so you can quickly reference which provider to reach for in each situation.

## Running the Lesson

```bash
cd tutorial/level_1/M2_running_evaluations/2_benchmark_providers
uv sync
uv run python main.py
```

## Expected Output

```
L1-M2.2 — Benchmark Providers Deep Dive
========================================

  Connected to EvalHub at http://localhost:8080

============================================================
Step 1: Exploring benchmark providers
============================================================

  Found 4 providers:

  Provider: lm_evaluation_harness
  Title:    LM Evaluation Harness
  Benchmarks:  167 available
  Categories:
    - language_understanding: mmlu, hellaswag, piqa (+ 5 more)
    - reasoning: arc_challenge, boolq, gsm8k
    - code: humaneval, mbpp
    ...

  Provider: garak
  ...

============================================================
Step 2: Running one benchmark from each provider
============================================================

  Submitting: mmlu via lm_evaluation_harness
    Job ID: ...

  Submitting: basic_probe via garak
    Job ID: ...
  ...

============================================================
Step 4: Provider comparison summary
============================================================

  Provider                     Benchmark       State        Key Metrics
  ---------------------------------------------------------------------------
  lm_evaluation_harness        mmlu            COMPLETED    accuracy=0.6234
  garak                        basic_probe     COMPLETED    pass_rate=0.97
  guidellm                     throughput      COMPLETED    tokens_per_second=142.5
  lighteval                    hellaswag       COMPLETED    accuracy=0.7521
```

## Key Takeaways

- EvalHub supports four built-in providers, each measuring a different quality dimension.
- `lm_evaluation_harness` is the most comprehensive provider with 167+ benchmarks for knowledge, reasoning, and code.
- `garak` tests adversarial robustness -- essential before deploying a model to users.
- `guidellm` measures inference performance -- a model must be fast enough, not just accurate enough.
- `lighteval` provides fast feedback during development.
- In production, you typically combine multiple providers into a single evaluation collection (covered in L1-M3).

## Next Steps

In **L1-M2.3 -- Comparing Models and Versions** you will run the same benchmarks against two different models, compare their results side by side, and detect improvements and regressions.
