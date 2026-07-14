# L2-M3.2 -- Evaluating Claude Agents SDK Agents

**Level:** Practitioner
**Duration:** 45 min

## Overview

This lesson evaluates Claude Agents SDK agents using the same BYOF pattern and task suite from L2-M3.1. By running identical evaluations across Langchain, Langgraph, and Claude Agents SDK, you get an apples-to-apples comparison of agent behavior across frameworks -- all tracked through EvalHub.

## Prerequisites

- Completed: L2-M3.1 (Evaluating Langchain and Langgraph Agents)
- `ANTHROPIC_API_KEY` environment variable set
- Familiarity with the Claude Agents SDK

## Concepts

### Claude Agents SDK for evaluation

The Claude Agents SDK wraps the Claude Code CLI, giving Python code access to tool execution, multi-step reasoning, and MCP server integration. For evaluation, the key pattern is:

1. Define tools using the `@tool` decorator
2. Bundle tools into an in-process MCP server with `create_sdk_mcp_server()`
3. Run the agent via `ClaudeSDKClient` and capture the response stream
4. Extract tool calls and final output from the event stream

### Cross-framework comparison

Running the same evaluation tasks across frameworks answers important questions:

| Question | What it reveals |
|----------|----------------|
| Which framework completes more tasks? | Raw capability differences |
| Which calls the right tools more often? | Tool selection quality |
| Which uses fewer steps? | Token efficiency and latency impact |

These comparisons matter in production: a framework that uses 50% fewer steps on the same tasks translates directly to lower API costs and faster response times.

### Unified evaluation collections

EvalHub collections can include benchmarks from multiple BYOF providers. A unified agent evaluation collection might include `langchain_agent_tasks`, `langgraph_agent_tasks`, and `claude_agent_tasks` -- all scored by the same metrics, with a single pass/fail gate for deployment readiness.

## Step-by-Step

### Step 1: Define tools for the Claude agent

The tools mirror L2-M3.1 exactly, but use the Claude Agent SDK's `@tool` decorator and async pattern:

```python
from claude_agent_sdk import tool, create_sdk_mcp_server

@tool("calculator", "Calculate a mathematical expression", {"expression": str})
async def calculator_tool(args: dict) -> dict:
    result = str(eval(args["expression"]))
    return {"content": [{"type": "text", "text": result}]}
```

### Step 2: Run the Claude agent

The `ClaudeSDKClient` manages the agent lifecycle. The response stream contains both tool use events and text output:

```python
async def run_claude_agent(task_input: str) -> dict[str, Any]:
    mcp_server = create_sdk_mcp_server(AGENT_TOOLS)
    options = ClaudeAgentOptions(model=CLAUDE_MODEL, mcp_servers=[mcp_server])

    async with ClaudeSDKClient(options=options) as client:
        await client.query(task_input)
        async for msg in client.receive_response():
            # Extract tool calls and final text from the event stream
            ...
```

### Step 3: Build the ClaudeAgentEvalAdapter

The adapter follows the same structure as L2-M3.1's `AgentEvalAdapter`. The `run_benchmark_job` method runs each task through the Claude agent, scores the results, and returns `JobResults`:

```python
class ClaudeAgentEvalAdapter(FrameworkAdapter):
    def run_benchmark_job(self, config: JobSpec, callbacks: JobCallbacks) -> JobResults:
        for task in EVAL_TASKS:
            trace = asyncio.run(run_claude_agent(task["input"]))
            # Score task_completion_rate, tool_accuracy, avg_steps
        ...
```

### Step 4: Compare across frameworks

The lesson loads reference scores from L2-M3.1 and prints a unified comparison table. Update the `REFERENCE_SCORES` dictionary with your actual L2-M3.1 results for an accurate comparison.

## Running the Lesson

```bash
export ANTHROPIC_API_KEY='sk-ant-...'
cd tutorial/level_2/M3_agent_evaluation/2_claude_agents_sdk
uv sync
uv run python main.py
```

## Expected Output

```
============================================================
L2-M3.2 -- Evaluating Claude Agents SDK Agents
============================================================
  Model: claude-sonnet-4-20250514
  Tasks: 6

============================================================
Running Claude Agent Evaluation
============================================================
  [running_evaluation ] 10%
    Task 1/6: PASS | What is 15 * 23?
    Task 2/6: PASS | What is 144 / 12?
    Task 3/6: PASS | What's the weather in Paris?
    Task 4/6: PASS | What's the weather in Tokyo?
    Task 5/6: PASS | Who created Python?
    Task 6/6: PASS | What is the largest ocean?

  Overall score: 0.90

============================================================
Cross-Framework Comparison
============================================================
  Framework             Completion  Tool Acc  Avg Steps  Overall
  ------------------------------------------------------------
  Langchain                    83%      83%       1.5     0.73
  Langgraph                    83%     100%       1.0     0.82
  Claude Agents SDK           100%     100%       1.0     0.90

============================================================
Unified Agent Evaluation Collection
============================================================
  A single EvalHub collection can evaluate agents across frameworks:
    - langchain_agent_tasks  (provider: agent_eval)
    - langgraph_agent_tasks  (provider: agent_eval)
    - claude_agent_tasks     (provider: agent_eval)
  Each benchmark shares the same task suite and scoring metrics.
  Pass criteria: task_completion >= 0.85, tool_accuracy >= 0.90
```

Note: Actual scores depend on model behavior. The reference scores for Langchain/Langgraph are placeholders -- update `REFERENCE_SCORES` in `main.py` with your actual L2-M3.1 results.

## Key Takeaways

- The same BYOF adapter pattern works across agent frameworks -- `FrameworkAdapter` is framework-agnostic by design.
- Cross-framework evaluation on identical tasks reveals behavioral differences that are invisible when evaluating frameworks in isolation.
- Claude Agents SDK agents use native tool calling via MCP servers, which tends to produce accurate tool selection with minimal steps.
- A unified EvalHub collection can enforce a single quality bar across all agent frameworks, simplifying deployment decisions.
- The `@tool` decorator + `create_sdk_mcp_server()` pattern makes Claude agents easy to instrument for evaluation.

## Next Steps

Continue to **L2-M3.3 — SWE-Bench Agent Evaluation** to evaluate coding agents against real GitHub issues using the SWE-bench benchmark. You'll wrap the SWE-bench harness in a BYOF adapter and compare both Claude and Langchain agents on their ability to fix real bugs in open-source Python repositories.
