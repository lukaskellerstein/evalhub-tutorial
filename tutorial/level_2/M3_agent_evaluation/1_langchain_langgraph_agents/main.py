"""L2-M3.1 -- Evaluating Langchain and Langgraph Agents

Builds an AgentEvalAdapter (BYOF) that evaluates AI agents on task completion,
tool accuracy, and step efficiency. Compares Langchain ReAct and Langgraph agents
side-by-side -- inspired by SWE-Bench's task-based evaluation approach.
"""

import time
from typing import Any, Callable

from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.prompts import PromptTemplate
from langchain_core.tools import tool as langchain_tool
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent as create_langgraph_agent

from evalhub.adapter import (
    FrameworkAdapter, JobCallbacks, JobPhase, JobResults, JobSpec,
    JobStatus as AdapterJobStatus, JobStatusUpdate,
)
from evalhub.models.api import EvaluationResult, ModelConfig

LMSTUDIO_URL = "http://localhost:1234/v1"
MODEL_NAME = "gemma-4-e4b"


def print_header(title: str) -> None:
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


@langchain_tool
def calculator(expression: str) -> str:
    """Calculate a math expression. Input: valid Python math expression."""
    try:
        return str(eval(expression))
    except Exception as e:
        return f"Error: {e}"


@langchain_tool
def weather(city: str) -> str:
    """Get current weather for a city. Input: city name."""
    data = {"Paris": "22C, sunny with light breeze", "London": "15C, overcast",
            "Tokyo": "28C, humid and partly cloudy", "New York": "18C, clear"}
    return data.get(city, f"No weather data for {city}")


@langchain_tool
def search(query: str) -> str:
    """Search for factual information. Input: search query."""
    facts = {"python creator": "Python was created by Guido van Rossum in 1991.",
             "largest ocean": "The Pacific Ocean is the largest ocean on Earth.",
             "speed of light": "The speed of light is approximately 299,792,458 m/s."}
    q = query.lower()
    return next((v for k, v in facts.items() if k in q), f"No results for: {query}")


TOOLS = [calculator, weather, search]

EVAL_TASKS = [
    {"input": "What is 15 * 23?", "expected_tool": "calculator", "expected_contains": "345"},
    {"input": "What is 144 / 12?", "expected_tool": "calculator", "expected_contains": "12"},
    {"input": "What's the weather in Paris?", "expected_tool": "weather", "expected_contains": "sunny"},
    {"input": "What's the weather in Tokyo?", "expected_tool": "weather", "expected_contains": "humid"},
    {"input": "Who created Python?", "expected_tool": "search", "expected_contains": "Guido"},
    {"input": "What is the largest ocean?", "expected_tool": "search", "expected_contains": "Pacific"},
]

REACT_PROMPT = PromptTemplate.from_template(
    "Answer using tools.\n\n{tools}\n\nFormat:\nQuestion: the question\n"
    "Thought: reasoning\nAction: one of [{tool_names}]\nAction Input: input\n"
    "Observation: result\n(repeat as needed)\nThought: I know the answer\n"
    "Final Answer: the answer\n\nQuestion: {input}\nThought:{agent_scratchpad}")


def run_langchain(task_input: str, llm: ChatOpenAI) -> dict[str, Any]:
    """Run a task with a Langchain ReAct agent."""
    agent = create_react_agent(llm, TOOLS, REACT_PROMPT)
    executor = AgentExecutor(agent=agent, tools=TOOLS, verbose=False,
                             max_iterations=5, handle_parsing_errors=True)
    result = executor.invoke({"input": task_input})
    tools_called = [step[0].tool for step in result.get("intermediate_steps", [])]
    return {"output": result.get("output", ""), "tools_called": tools_called,
            "steps": max(len(tools_called), 1)}


def run_langgraph(task_input: str, llm: ChatOpenAI) -> dict[str, Any]:
    """Run a task with a Langgraph react agent."""
    agent = create_langgraph_agent(llm, TOOLS)
    result = agent.invoke({"messages": [("human", task_input)]})
    tools_called, output = [], ""
    for msg in result.get("messages", []):
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            tools_called.extend(tc["name"] for tc in msg.tool_calls)
        if hasattr(msg, "content") and not hasattr(msg, "tool_call_id"):
            output = str(msg.content)
    return {"output": output, "tools_called": tools_called,
            "steps": max(len(tools_called), 1)}


AgentRunner = Callable[[str, ChatOpenAI], dict[str, Any]]
RUNNERS: dict[str, AgentRunner] = {"langchain": run_langchain, "langgraph": run_langgraph}


def _report(cb: JobCallbacks, phase: JobPhase, progress: float) -> None:
    cb.report_status(JobStatusUpdate(
        status=AdapterJobStatus.RUNNING, phase=phase, progress=progress))


class AgentEvalAdapter(FrameworkAdapter):
    """BYOF adapter: evaluates agents on task completion, tool accuracy, step efficiency."""

    def run_benchmark_job(self, config: JobSpec, callbacks: JobCallbacks) -> JobResults:
        start = time.time()
        framework = config.parameters.get("framework", "langgraph")
        runner = RUNNERS[framework]
        llm = ChatOpenAI(base_url=config.model.url, api_key="lm-studio",
                         model=config.model.name, temperature=0)
        _report(callbacks, JobPhase.RUNNING_EVALUATION, 0.1)

        correct, tool_hits, total_steps = 0, 0, 0
        for i, task in enumerate(EVAL_TASKS):
            try:
                trace = runner(task["input"], llm)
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
            benchmark_index=config.benchmark_index, model_name=config.model.name,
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
    """Print-based callbacks for local testing (replaces server callbacks)."""
    def report_status(self, update: JobStatusUpdate) -> None:
        phase = update.phase.value if update.phase else "n/a"
        pct = f"{update.progress:.0%}" if update.progress is not None else "n/a"
        print(f"  [{phase:<20}] {pct:>5}")

    def report_results(self, results: JobResults) -> None:
        print(f"  Results reported: {len(results.results)} metrics")


def main() -> None:
    print_header("L2-M3.1 -- Evaluating Langchain and Langgraph Agents")

    llm = ChatOpenAI(base_url=LMSTUDIO_URL, api_key="lm-studio",
                     model=MODEL_NAME, temperature=0)
    try:
        llm.invoke("Say OK")
        print(f"  Connected to LMStudio: {LMSTUDIO_URL} ({MODEL_NAME})")
    except Exception as e:
        print(f"\n  ERROR: Cannot connect to LMStudio at {LMSTUDIO_URL}")
        print(f"  Detail: {e}")
        print("  Start LMStudio and load the gemma-4-e4b model.")
        return

    adapter = AgentEvalAdapter.__new__(AgentEvalAdapter)
    callbacks = PrintCallbacks.__new__(PrintCallbacks)
    all_results: dict[str, dict[str, float]] = {}

    for framework in ["langchain", "langgraph"]:
        print_header(f"Evaluating {framework.title()} agent")
        spec = JobSpec(
            id=f"agent-eval-{framework}", provider_id="agent_eval",
            benchmark_id=f"agent_tasks_{framework}", benchmark_index=0,
            model=ModelConfig(url=LMSTUDIO_URL, name=MODEL_NAME),
            parameters={"framework": framework},
            callback_url="http://localhost:8080/api/v1/callbacks",
        )
        results = adapter.run_benchmark_job(spec, callbacks)
        metrics = {r.metric_name: r.metric_value for r in results.results}
        metrics["overall"] = results.overall_score
        all_results[framework] = metrics
        print(f"\n  Overall score: {results.overall_score:.2f}")
        for r in results.results:
            print(f"  {r.metric_name:<24} {r.metric_value:.2f}")

    print_header("Comparison: Langchain ReAct vs Langgraph")
    print(f"  {'Framework':<14} {'Completion':>11} {'Tool Acc':>9}"
          f" {'Avg Steps':>10} {'Overall':>8}")
    print(f"  {'-' * 54}")
    for fw, m in all_results.items():
        print(f"  {fw:<14} {m['task_completion_rate']:>10.0%}"
              f" {m['tool_accuracy']:>8.0%} {m['avg_steps']:>9.1f}"
              f" {m['overall']:>7.2f}")

    print_header("Agent Evaluation Collection (conceptual)")
    print("  A production collection would define pass criteria per metric:")
    print("    task_completion_rate  >= 0.80")
    print("    tool_accuracy        >= 0.85")
    print("    avg_steps            <= 3.0")

    print_header("Done")
    print("  Next: L2-M3.2 -- Evaluate Claude Agents SDK agents\n")


if __name__ == "__main__":
    main()
