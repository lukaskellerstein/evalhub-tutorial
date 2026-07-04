---
globs: ["tutorial/**/*.py"]
---

# Python Coding Standards for Tutorial Code

## Style

- Target Python 3.10+. Use type hints on function signatures.
- Use `if __name__ == "__main__":` guard in every `main.py`.
- Use `asyncio.run(main())` for async lessons (e.g., when using `AsyncEvalHubClient`).
- Import order: stdlib, third-party, local — separated by blank lines.
- Use f-strings for string formatting.
- Keep functions short and focused — this is tutorial code, readability is paramount.

## Complexity by Level

- **Level 1**: Simple, single-concept scripts. Minimal abstraction. One main function.
- **Level 2**: Multi-step projects. Helper functions OK. Can import from local modules.

## EvalHub SDK Setup

EvalHub is used via the Python SDK (`eval-hub-sdk`) and CLI (`evalhub`):

```python
from evalhub import SyncEvalHubClient
from evalhub.models.api import JobSubmissionRequest, ModelConfig, BenchmarkConfig

with SyncEvalHubClient(base_url="http://localhost:8080") as client:
    # List providers
    providers = client.providers.list()

    # Submit a job
    job = client.jobs.submit(JobSubmissionRequest(
        name="my-eval",
        model=ModelConfig(url="http://model:8000/v1", name="my-model"),
        benchmarks=[
            BenchmarkConfig(id="mmlu", provider_id="lm_evaluation_harness"),
        ],
    ))

    # Check results
    results = client.jobs.results(job.id)
```

## Async Client

For async lessons (L2 and above):

```python
import asyncio

from evalhub import AsyncEvalHubClient

async def main():
    async with AsyncEvalHubClient(base_url="http://localhost:8080") as client:
        providers = await client.providers.list()

asyncio.run(main())
```

## Error Handling

- Check EvalHub server connectivity before running evaluations.
- Print clear error messages if the server is not running.
- Do not silently swallow exceptions — this is educational code.

## Dependencies

- Use `uv add` to add dependencies, never `pip install`.
- Common dependencies by topic:
  - All lessons: `eval-hub-sdk`
  - BYOF lessons: `eval-hub-sdk` (includes adapter base classes)
  - RAG evaluation: `ragas`
  - Data processing: `pandas`
  - CI/CD lessons: may reference `pyyaml` for config file generation
  - MLflow viewing: `mlflow`

## Console Output

Print section headers and results so users can follow along:

```python
print("=" * 60)
print("Step 1: Connecting to EvalHub server")
print("=" * 60)
```

Print key results inline — benchmark scores, pass/fail status, provider details.
