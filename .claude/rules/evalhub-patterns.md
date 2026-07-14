---
globs: ["tutorial/**"]
---

# EvalHub API Patterns and Code Templates

Use these patterns when writing lesson code. Always verify API signatures against the SDK source before using them — these are templates, not guarantees.

## SDK Client Pattern

```python
from evalhub import SyncEvalHubClient

# Context manager pattern (recommended)
with SyncEvalHubClient(base_url="http://localhost:8080") as client:
    # List available providers
    providers = client.providers.list()

    # List benchmarks
    benchmarks = client.benchmarks.list()

    # Submit an evaluation job
    from evalhub.models.api import JobSubmissionRequest, ModelConfig, BenchmarkConfig

    job = client.jobs.submit(JobSubmissionRequest(
        name="my-eval-run",
        model=ModelConfig(url="http://localhost:1234/v1", name="gemma-4-e4b"),
        benchmarks=[
            BenchmarkConfig(id="mmlu", provider_id="lm_evaluation_harness"),
            BenchmarkConfig(id="hellaswag", provider_id="lm_evaluation_harness"),
        ],
    ))

    # Check job status
    status = client.jobs.get(job.id)

    # Get results
    results = client.jobs.results(job.id)
```

### Async Client

```python
from evalhub import AsyncEvalHubClient

async with AsyncEvalHubClient(base_url="http://localhost:8080") as client:
    providers = await client.providers.list()
```

## CLI Pattern

```bash
# Server connection
evalhub config set server http://localhost:8080
evalhub health

# List resources
evalhub providers list
evalhub providers list --format json
evalhub providers describe lm_evaluation_harness

# Run evaluation (inline)
evalhub eval run \
  --name "my-eval" \
  --model-url http://localhost:1234/v1 \
  --model-name gemma-4-e4b \
  --provider lm_evaluation_harness \
  -b mmlu -b hellaswag

# Run evaluation (from config file)
evalhub eval run --config eval.yaml

# Monitor and results
evalhub eval status JOB_ID --watch
evalhub eval status --provider lm_evaluation_harness --status running
evalhub eval results JOB_ID
evalhub eval cancel JOB_ID

# Collections
evalhub collections list
evalhub collections describe my-collection
evalhub collections create --file collection.yaml
evalhub collections run --name my-collection --model-url http://localhost:1234/v1
```

## Evaluation Config YAML Pattern

```yaml
# eval.yaml — passed to `evalhub eval run --config eval.yaml`
name: "model-quality-check"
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
experiment:
  name: "model-quality"
  tags:
    version: "1.0"
```

## Collection YAML Pattern

```yaml
# collection.yaml — a versioned evaluation specification
id: production-readiness
name: "Production Readiness"
category: "quality"
description: "Minimum quality bar for production deployment"
tags:
  - production
  - quality-gate
pass_criteria:
  threshold: 0.75
benchmarks:
  - id: mmlu
    provider_id: lm_evaluation_harness
    weight: 0.4
    primary_score: accuracy
    pass_criteria:
      threshold: 0.7
    parameters:
      num_fewshot: 5
  - id: hellaswag
    provider_id: lm_evaluation_harness
    weight: 0.3
    primary_score: accuracy
    pass_criteria:
      threshold: 0.6
  - id: basic_probe
    provider_id: garak
    weight: 0.3
    primary_score: pass_rate
    pass_criteria:
      threshold: 0.95
```

## BYOF — Custom Provider Pattern

```python
from evalhub.adapter.models.adapter import FrameworkAdapter
from evalhub.adapter.models import JobSpec, JobCallbacks, JobResults

class MyDomainEval(FrameworkAdapter):
    def run_benchmark_job(
        self, config: JobSpec, callbacks: JobCallbacks
    ) -> JobResults:
        # config.model — model connection info
        # config.benchmark — which benchmark to run
        # config.parameters — benchmark-specific params

        # Run your evaluation logic here
        scores = run_my_evaluation(config.model, config.parameters)

        # Report progress via callbacks
        callbacks.report_progress(0.5, "Halfway done")

        # Return results in EvalHub format
        return JobResults(
            scores=scores,
            metadata={"custom_key": "value"},
        )
```

## API Verification Rule

Before using any EvalHub API in lesson code:
1. Read the SDK source at `/Users/lkellers/Projects/github/eval-hub/eval-hub-sdk/src/evalhub/`
2. Check the server source at `/Users/lkellers/Projects/github/eval-hub/eval-hub` for server-side behavior
3. Verify CLI commands at `eval-hub-sdk/src/evalhub/cli/`
4. EvalHub is actively developed — always check for renamed or deprecated APIs
