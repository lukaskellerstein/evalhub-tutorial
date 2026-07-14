"""L2-M3.2 -- Evaluating Claude Agents SDK Agents

Builds a ClaudeAgentEvalAdapter (BYOF) that evaluates Claude agents on the same
task suite from L2-M3.1, enabling cross-framework comparison between Langchain,
Langgraph, and Claude Agents SDK.
"""

import asyncio
import os
import time
from typing import Any

from claude_agent_sdk import (
    ClaudeAgentOptions, ClaudeSDKClient, create_sdk_mcp_server, tool,
)

from evalhub.adapter import (
    FrameworkAdapter, JobCallbacks, JobPhase, JobResults, JobSpec,
    JobStatus as AdapterJobStatus, JobStatusUpdate,
)
from evalhub.models.api import EvaluationResult, ModelConfig

CLAUDE_MODEL = "claude-sonnet-4-20250514"


def print_header(title: str) -> None:
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


@tool("calculator", "Calculate a mathematical expression", {"expression": str})
async def calculator_tool(args: dict) -> dict:
    try:
        result = str(eval(args["expression"]))
    except Exception as e:
        result = f"Error: {e}"
    return {"content": [{"type": "text", "text": result}]}


@tool("weather", "Get current weather for a city", {"city": str})
async def weather_tool(args: dict) -> dict:
    data = {"Paris": "22C, sunny with light breeze", "London": "15C, overcast",
            "Tokyo": "28C, humid and partly cloudy", "New York": "18C, clear"}
    return {"content": [{"type": "text", "text": data.get(args["city"], "No data")}]}


@tool("search", "Search for factual information", {"query": str})
async def search_tool(args: dict) -> dict:
    facts = {"python creator": "Python was created by Guido van Rossum in 1991.",
             "largest ocean": "The Pacific Ocean is the largest ocean on Earth.",
             "speed of light": "The speed of light is approximately 299,792,458 m/s."}
    q = args["query"].lower()
    answer = next((v for k, v in facts.items() if k in q), f"No results for: {args['query']}")
    return {"content": [{"type": "text", "text": answer}]}


AGENT_TOOLS = [calculator_tool, weather_tool, search_tool]

EVAL_TASKS = [
    {"input": "What is 15 * 23?", "expected_tool": "calculator", "expected_contains": "345"},
    {"input": "What is 144 / 12?", "expected_tool": "calculator", "expected_contains": "12"},
    {"input": "What's the weather in Paris?", "expected_tool": "weather", "expected_contains": "sunny"},
    {"input": "What's the weather in Tokyo?", "expected_tool": "weather", "expected_contains": "humid"},
    {"input": "Who created Python?", "expected_tool": "search", "expected_contains": "Guido"},
    {"input": "What is the largest ocean?", "expected_tool": "search", "expected_contains": "Pacific"},
]


async def run_claude_agent(task_input: str) -> dict[str, Any]:
    """Run a Claude agent task and capture the execution trace."""
    mcp_server = create_sdk_mcp_server(AGENT_TOOLS)
    options = ClaudeAgentOptions(model=CLAUDE_MODEL, mcp_servers=[mcp_server],
                                 system_prompt="Use tools to answer accurately and concisely.")
    tools_called: list[str] = []
    output = ""
    async with ClaudeSDKClient(options=options) as client:
        await client.query(task_input)
        async for msg in client.receive_response():
            if hasattr(msg, "content"):
                for block in msg.content:
                    if getattr(block, "type", None) == "tool_use":
                        tools_called.append(block.name)
                    elif getattr(block, "type", None) == "text":
                        output = block.text
    return {"output": output, "tools_called": tools_called,
            "steps": max(len(tools_called), 1)}


def _report(cb: JobCallbacks, phase: JobPhase, progress: float) -> None:
    cb.report_status(JobStatusUpdate(
        status=AdapterJobStatus.RUNNING, phase=phase, progress=progress))


class ClaudeAgentEvalAdapter(FrameworkAdapter):
    """BYOF adapter for evaluating Claude Agents SDK agents."""

    def run_benchmark_job(self, config: JobSpec, callbacks: JobCallbacks) -> JobResults:
        start = time.time()
        _report(callbacks, JobPhase.RUNNING_EVALUATION, 0.1)

        correct, tool_hits, total_steps = 0, 0, 0
        for i, task in enumerate(EVAL_TASKS):
            try:
                trace = asyncio.run(run_claude_agent(task["input"]))
                passed = task["expected_contains"].lower() in trace["output"].lower()
                if passed:
                    correct += 1
                if task["expected_tool"] in trace["tools_called"]:
                    tool_hits += 1
                total_steps += trace["steps"]
                print(f"    Task {i + 1}/{len(EVAL_TASKS)}: {'PASS' if passed else 'FAIL'}"
                      f" | {task['input'][:40]}")
            except Exception as e:
                print(f"    Task {i + 1}/{len(EVAL_TASKS)}: ERROR"
                      f" | {task['input'][:40]} ({e})")
                total_steps += 1
            _report(callbacks, JobPhase.RUNNING_EVALUATION,
                    0.1 + 0.8 * (i + 1) / len(EVAL_TASKS))

        n = len(EVAL_TASKS)
        completion, tool_acc, avg_steps = correct / n, tool_hits / n, total_steps / n
        overall = completion * 0.5 + tool_acc * 0.3 + min(1.0, 1.0 / avg_steps) * 0.2

        return JobResults(
            id=config.id, benchmark_id=config.benchmark_id,
            benchmark_index=config.benchmark_index, model_name=CLAUDE_MODEL,
            results=[
                EvaluationResult(metric_name="task_completion_rate", metric_value=completion),
                EvaluationResult(metric_name="tool_accuracy", metric_value=tool_acc),
                EvaluationResult(metric_name="avg_steps", metric_value=avg_steps,
                                 metadata={"lower_is_better": True}),
            ],
            overall_score=overall, num_examples_evaluated=n,
            duration_seconds=time.time() - start,
        )


class PrintCallbacks(JobCallbacks):
    """Print-based callbacks for local testing."""
    def report_status(self, update: JobStatusUpdate) -> None:
        phase = update.phase.value if update.phase else "n/a"
        pct = f"{update.progress:.0%}" if update.progress is not None else "n/a"
        print(f"  [{phase:<20}] {pct:>5}")

    def report_results(self, results: JobResults) -> None:
        print(f"  Results reported: {len(results.results)} metrics")


# Reference scores from L2-M3.1 -- replace with your actual results.
REFERENCE_SCORES: dict[str, dict[str, float]] = {
    "Langchain ReAct": {"task_completion_rate": 0.83, "tool_accuracy": 0.83,
                        "avg_steps": 1.5, "overall": 0.73},
    "Langgraph":       {"task_completion_rate": 0.83, "tool_accuracy": 1.00,
                        "avg_steps": 1.0, "overall": 0.82},
}


def main() -> None:
    print_header("L2-M3.2 -- Evaluating Claude Agents SDK Agents")

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("\n  ERROR: ANTHROPIC_API_KEY environment variable not set.")
        print("  export ANTHROPIC_API_KEY='sk-ant-...'")
        return
    print(f"  Model: {CLAUDE_MODEL}")
    print(f"  Tasks: {len(EVAL_TASKS)}")

    adapter = ClaudeAgentEvalAdapter.__new__(ClaudeAgentEvalAdapter)
    callbacks = PrintCallbacks.__new__(PrintCallbacks)
    spec = JobSpec(
        id="agent-eval-claude", provider_id="agent_eval",
        benchmark_id="agent_tasks_claude", benchmark_index=0,
        model=ModelConfig(url="https://api.anthropic.com", name=CLAUDE_MODEL),
        parameters={}, callback_url="http://localhost:8080/api/v1/callbacks",
    )

    print_header("Running Claude Agent Evaluation")
    results = adapter.run_benchmark_job(spec, callbacks)
    claude_metrics = {r.metric_name: r.metric_value for r in results.results}
    claude_metrics["overall"] = results.overall_score
    print(f"\n  Overall score: {results.overall_score:.2f}")
    for r in results.results:
        print(f"  {r.metric_name:<24} {r.metric_value:.2f}")

    print_header("Cross-Framework Comparison")
    all_scores = {**REFERENCE_SCORES, "Claude Agents SDK": claude_metrics}
    print(f"  {'Framework':<20} {'Completion':>11} {'Tool Acc':>9}"
          f" {'Avg Steps':>10} {'Overall':>8}")
    print(f"  {'-' * 60}")
    for fw, m in all_scores.items():
        print(f"  {fw:<20} {m['task_completion_rate']:>10.0%}"
              f" {m['tool_accuracy']:>8.0%} {m['avg_steps']:>9.1f}"
              f" {m['overall']:>7.2f}")

    print_header("Unified Agent Evaluation Collection")
    print("  A single EvalHub collection can evaluate agents across frameworks:")
    print("    - langchain_agent_tasks  (provider: agent_eval)")
    print("    - langgraph_agent_tasks  (provider: agent_eval)")
    print("    - claude_agent_tasks     (provider: agent_eval)")
    print("  Pass criteria: task_completion >= 0.85, tool_accuracy >= 0.90")

    print_header("Done")
    print("  Evaluated agents across three frameworks with EvalHub BYOF.\n")


if __name__ == "__main__":
    main()
