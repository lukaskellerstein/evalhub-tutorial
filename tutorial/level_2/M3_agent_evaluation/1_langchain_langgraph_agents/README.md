# L2-M3.1 -- Evaluating Langchain and Langgraph Agents

**Level:** Practitioner
**Duration:** 1 hour

## Overview

Agent evaluation is harder than model evaluation because agents make multi-step decisions: choosing tools, ordering actions, and synthesizing results. This lesson builds an `AgentEvalAdapter` using EvalHub's BYOF pattern to evaluate Langchain and Langgraph agents on a shared task suite, scoring task completion, tool accuracy, and step efficiency -- an approach inspired by SWE-Bench's task-based evaluation methodology.

## Prerequisites

- Completed: L1-M4.1 (Custom Benchmark Providers / BYOF)
- LMStudio running locally with `gemma-4-e4b` loaded (`http://localhost:1234/v1`)
- Familiarity with Langchain and Langgraph agent concepts

## Concepts

### Why agent evaluation is different

Standard LLM benchmarks (MMLU, HellaSwag) test knowledge and reasoning in isolation. Agents operate in a loop -- they observe, decide which tool to call, interpret results, and iterate. This creates three evaluation dimensions that don't exist for bare models:

1. **Task completion**: Did the agent produce the correct final answer?
2. **Tool accuracy**: Did the agent call the right tool for each task?
3. **Step efficiency**: How many steps did the agent take? Fewer is better -- unnecessary steps waste tokens, increase latency, and risk compounding errors.

### The evaluation approach

We define a task suite with expected outcomes (similar to SWE-Bench, where each task has a known correct result). Each task specifies:
- The input prompt
- Which tool the agent should use
- What the output should contain

The `AgentEvalAdapter` extends `FrameworkAdapter` -- the same BYOF pattern from L1-M4.1 -- so these agent evaluations integrate with EvalHub collections, quality gates, and CI/CD pipelines.

### Langchain create_agent vs Langgraph create_react_agent

Both frameworks build on the same LLM and tools, but differ in API level and configuration:
- **Langchain `create_agent`** (v1.0+): higher-level API with built-in middleware support, system prompts, and structured output
- **Langgraph `create_react_agent`**: lower-level graph-based agent with direct control over state and message flow

Both use native tool calling under the hood. Running both against the same evaluation suite reveals how API-level differences affect agent behavior.

## Step-by-Step

### Step 1: Define shared tools

Three mock tools simulate real-world capabilities. Using mocks keeps the lesson self-contained and deterministic -- the tools always return the same data, so differences in scores come from agent behavior, not tool variability.

```python
@langchain_tool
def calculator(expression: str) -> str:
    """Calculate a mathematical expression."""
    return str(eval(expression))

@langchain_tool
def weather(city: str) -> str:
    """Get current weather for a city."""
    data = {"Paris": "22C, sunny with light breeze", ...}
    return data.get(city, f"No data for {city}")

@langchain_tool
def search(query: str) -> str:
    """Search for factual information."""
    ...
```

### Step 2: Define evaluation tasks

Six tasks cover all three tools. Each task specifies the expected tool and a substring that must appear in the output:

```python
EVAL_TASKS = [
    {"input": "What is 15 * 23?", "expected_tool": "calculator", "expected_contains": "345"},
    {"input": "What's the weather in Paris?", "expected_tool": "weather", "expected_contains": "sunny"},
    {"input": "Who created Python?", "expected_tool": "search", "expected_contains": "Guido"},
    ...
]
```

### Step 3: Build the AgentEvalAdapter

The adapter extends `FrameworkAdapter` and accepts a `framework` parameter to select Langchain or Langgraph. For each task, it runs the agent, captures the execution trace (tools called, output, step count), and computes three metrics:

```python
class AgentEvalAdapter(FrameworkAdapter):
    def run_benchmark_job(self, config: JobSpec, callbacks: JobCallbacks) -> JobResults:
        framework = config.parameters.get("framework", "langgraph")
        runner = RUNNERS[framework]
        # Run each task, score completion/tool accuracy/steps
        ...
        return JobResults(
            results=[
                EvaluationResult(metric_name="task_completion_rate", metric_value=completion),
                EvaluationResult(metric_name="tool_accuracy", metric_value=tool_acc),
                EvaluationResult(metric_name="avg_steps", metric_value=avg_steps),
            ],
            overall_score=overall,
            ...
        )
```

### Step 4: Run and compare

The lesson runs the adapter twice -- once for each framework -- then prints a side-by-side comparison table showing where each framework excels.

## Running the Lesson

```bash
cd tutorial/level_2/M3_agent_evaluation/1_langchain_langgraph_agents
uv sync
uv run python main.py
```

Make sure LMStudio is running with `gemma-4-e4b` loaded before starting.

## Expected Output

```
============================================================
L2-M3.1 -- Evaluating Langchain and Langgraph Agents
============================================================
  Connected to LMStudio: http://localhost:1234/v1 (gemma-4-e4b)

============================================================
Evaluating Langchain agent
============================================================
  [running_evaluation ] 10%
    Task 1/6: PASS | What is 15 * 23?
    Task 2/6: PASS | What is 144 / 12?
    Task 3/6: PASS | What's the weather in Paris?
    Task 4/6: PASS | What's the weather in Tokyo?
    Task 5/6: FAIL | Who created Python?
    Task 6/6: PASS | What is the largest ocean?

  Overall score: 0.73

============================================================
Evaluating Langgraph agent
============================================================
  [running_evaluation ] 10%
    Task 1/6: PASS | What is 15 * 23?
    Task 2/6: PASS | What is 144 / 12?
    Task 3/6: PASS | What's the weather in Paris?
    Task 4/6: PASS | What's the weather in Tokyo?
    Task 5/6: PASS | Who created Python?
    Task 6/6: PASS | What is the largest ocean?

  Overall score: 0.82

============================================================
Comparison: Langchain create_agent vs Langgraph create_react_agent
============================================================
  Framework       Completion  Tool Acc  Avg Steps  Overall
  ------------------------------------------------------
  langchain              83%      83%       1.5     0.73
  langgraph             100%     100%       1.0     0.82
```

Note: Actual scores will vary depending on model behavior.

## Key Takeaways

- Agent evaluation requires dimensions beyond accuracy: tool selection and step efficiency matter as much as final answers.
- The BYOF adapter pattern from L1-M4 extends naturally to agent evaluation -- the same `FrameworkAdapter` interface works for any evaluation logic.
- Running the same tasks across frameworks reveals behavioral differences that benchmarks alone cannot capture.
- Mock tools keep evaluations deterministic. In production, swap mocks for real tool endpoints and add latency/error rate metrics.
- Agent evaluation results integrate with EvalHub collections and quality gates, enabling automated agent deployment decisions.

## Next Steps

In L2-M3.2, you will evaluate Claude Agents SDK agents using the same task suite and compare results across all three frameworks (Langchain, Langgraph, Claude Agents SDK) in a unified cross-framework evaluation.
