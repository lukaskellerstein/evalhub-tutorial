# L2-M3.3 — SWE-Bench Agent Evaluation

**Level:** Practitioner
**Duration:** 1.5 hours (includes ~15 min evaluation runtime)

## Overview

Evaluate coding agents against real-world GitHub issues using [SWE-bench Verified](https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified) — a curated set of 500 tasks from 12 popular Python repositories. This lesson builds a BYOF adapter that wraps the SWE-bench harness, runs both Claude Agents SDK and Langchain agents against 15 tasks, and compares their resolve rates through EvalHub.

## Prerequisites

- Completed: L2-M3.1 (Langchain/Langgraph Agent Eval), L2-M3.2 (Claude SDK Eval)
- **Docker running** — SWE-bench uses Docker containers for test isolation
- **~30 GB free disk space** — for SWE-bench Docker images
- `ANTHROPIC_API_KEY` environment variable set (for the Claude agent)
- LMStudio running with Gemma4-E4B (for the Langchain agent)
- EvalHub server running (see `infra/README.md`)

> **macOS ARM note:** SWE-bench Docker support on Apple Silicon is experimental. You may need to add `--namespace ''` to build images locally. See the [SWE-bench Docker setup guide](https://www.swebench.com/SWE-bench/guides/docker_setup/) for details.

## Concepts

### What is SWE-Bench?

SWE-bench is a benchmark for evaluating AI agents on real software engineering tasks. Each task consists of:

- **A GitHub issue** — the problem description (what the user reports)
- **A repository snapshot** — the codebase at the commit before the fix
- **Test cases** — tests that fail before the fix and must pass after

The agent's job: read the issue, explore the code, and produce a **patch** (unified diff) that fixes the bug. The SWE-bench harness then applies the patch and runs the test suite to verify correctness.

### Evaluation Flow

```
Agent receives: repo + issue description
        ↓
Agent explores code, produces a patch (git diff)
        ↓
SWE-bench harness: apply patch → run tests → grade
        ↓
Metrics: resolve rate, submitted rate, patch size
```

### Key Metrics

| Metric | Description |
|--------|-------------|
| **Resolve rate** | Fraction of tasks where the agent's patch makes all failing tests pass |
| **Submitted rate** | Fraction of tasks where the agent produced a non-empty patch |
| **Avg patch lines** | Average size of patches (smaller = more targeted fixes) |

### Why BYOF?

SWE-bench is not a built-in EvalHub provider. By wrapping it in a `FrameworkAdapter`, we can:
- Track SWE-bench results alongside model benchmarks in MLflow
- Include SWE-bench metrics in evaluation collections
- Compare agent frameworks through the same EvalHub interface

## Step-by-Step

### Step 1: Load the SWE-bench Dataset

We load a subset of SWE-bench Verified from HuggingFace:

```python
from datasets import load_dataset

dataset = load_dataset("princeton-nlp/SWE-bench_Verified", split="test")
subset = dataset.select(range(15))
```

Each entry contains `instance_id`, `repo`, `base_commit`, `problem_statement`, and test patches for grading.

### Step 2: Define Agent Runners

Both agents share the same tool interface — file operations and shell commands on the cloned repository:

```python
def run_claude_agent(repo_dir: Path, problem_statement: str) -> str:
    """Claude Agents SDK agent with file/shell tools. Returns a diff."""
    agent = Agent(model="claude-sonnet-4-20250514", tools=[read_file, write_file, ...])
    result = asyncio.run(agent.run(prompt))
    return get_patch_from_diff(repo_dir)

def run_langchain_agent(repo_dir: Path, problem_statement: str) -> str:
    """Langchain v1.0+ agent with Gemma4-E4B via LMStudio. Returns a diff."""
    agent = create_agent(llm, tools, system_prompt="Fix the bug...")
    result = agent.invoke({"messages": [("human", prompt)]})
    return get_patch_from_diff(repo_dir)
```

### Step 3: Build the SWEBenchEvalAdapter

The BYOF adapter wraps the full pipeline — clone, run agent, collect patch, invoke harness:

```python
class SWEBenchEvalAdapter(FrameworkAdapter):
    def run_benchmark_job(self, config: JobSpec, callbacks: JobCallbacks) -> JobResults:
        for task in subset:
            clone_repo_at_commit(task["repo"], task["base_commit"], work_dir)
            patch = runner(work_dir, task["problem_statement"])
            predictions.append({"instance_id": ..., "model_patch": patch})

        # Invoke SWE-bench harness for grading
        harness_results = run_evaluation(predictions_path=pred_file, ...)

        return JobResults(results=[
            EvaluationResult(metric_name="resolve_rate", metric_value=...),
            EvaluationResult(metric_name="submitted_rate", metric_value=...),
        ], ...)
```

### Step 4: Run and Compare

The lesson runs both agents against the same 15 tasks and produces a comparison table.

### Step 5: Define a Collection

A SWE-bench quality gate for coding agents:

```
resolve_rate    >= 0.20  (at least 20% of issues fixed)
submitted_rate  >= 0.80  (agent attempts most tasks)
avg_patch_lines <= 50    (concise, targeted fixes)
```

## Running the Lesson

```bash
cd tutorial/level_2/M3_agent_evaluation/3_swe_bench_evaluation
uv sync
export ANTHROPIC_API_KEY="your-key-here"
uv run python main.py
```

## Expected Output

```
============================================================
L2-M3.3 -- SWE-Bench Agent Evaluation
============================================================

  Checking prerequisites...
  Docker:       OK
  ANTHROPIC_API_KEY: set
  LMStudio:     OK

============================================================
SWE-Bench: Claude Agent (15 tasks)
============================================================
  Loading SWE-bench Verified (first 15 tasks)...

  Task 1/15: django__django-11583
    Cloning django/django@a1b2c3d4...
    Running claude agent...
    Patch: 12 lines

  Task 2/15: sympy__sympy-20590
    ...

  Running SWE-bench harness (this may take several minutes)...

  Overall score:  0.38
  Duration:       847s
  resolve_rate         0.27
  submitted_rate       0.87
  avg_patch_lines      18.30

============================================================
SWE-Bench: Langchain Agent (15 tasks)
============================================================
  ...

============================================================
Comparison: SWE-Bench Resolve Rates
============================================================
  Framework       Resolve  Submitted  Avg Patch  Overall    Time
  ------------------------------------------------------------
  claude            27%        87%       18.3     0.38    847s
  langchain          7%        60%       24.1     0.15    623s

============================================================
SWE-Bench Evaluation Collection (conceptual)
============================================================
  A production collection for code-agent quality:
    resolve_rate    >= 0.20  (at least 20% of issues fixed)
    submitted_rate  >= 0.80  (agent attempts most tasks)
    avg_patch_lines <= 50    (concise, targeted fixes)
```

## Key Takeaways

- **SWE-bench evaluates real coding ability** — not toy tasks, but actual GitHub issues with test suites that verify correctness
- **EvalHub's BYOF pattern** wraps any evaluation harness, including SWE-bench's Docker-based grading pipeline
- **The adapter pattern is reusable** — swap the agent runner function to evaluate any coding agent framework
- **Resolve rate is the gold metric** — it measures whether the agent's patch actually fixes the bug, not just whether it produces plausible-looking code
- **Cross-framework comparison** reveals capability gaps — larger models (Claude) typically outperform smaller local models (Gemma4-E4B) on complex code tasks

## Next Steps

Continue to **L2-M4.1 — EvalHub MCP Server** to learn how agents can trigger their own evaluations via MCP, creating autonomous evaluation loops.
