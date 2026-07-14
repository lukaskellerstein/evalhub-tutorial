"""L2-M4.1 — EvalHub MCP Server — Agent-Driven Evaluation.

Demonstrates how EvalHub exposes evaluation capabilities via MCP,
enabling AI agents to autonomously submit evaluations, check results,
and enforce quality gates.
"""

import asyncio
from urllib.error import URLError
from urllib.request import Request, urlopen

from agents import Agent, Runner
from agents.mcp import MCPServerHTTP

MCP_URL = "http://localhost:3001/mcp"
MODEL_URL = "http://localhost:1234/v1"
MODEL_NAME = "gemma-4-e4b"


def print_header(title: str) -> None:
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def check_mcp_server() -> bool:
    """Check if the EvalHub MCP server is reachable."""
    print_header("Step 1: Check EvalHub MCP Server Status")
    print(f"  MCP endpoint: {MCP_URL}")
    try:
        req = Request(MCP_URL, method="GET")
        with urlopen(req, timeout=5) as resp:
            print(f"  Status: {resp.status} -- MCP server is running")
            return True
    except (URLError, Exception) as e:
        reason = getattr(e, "reason", e)
        print(f"  Status: NOT REACHABLE -- {reason}")
        print("  Start it with: evalhub mcp start")
        print("  Check status:  evalhub mcp status")
        return False


def show_mcp_tools() -> None:
    """Print the MCP tools that EvalHub exposes."""
    print_header("Step 2: EvalHub MCP Tools")
    tools = [
        ("evalhub_list_providers", "List available benchmark providers"),
        ("evalhub_list_benchmarks", "List benchmarks for a provider"),
        ("evalhub_submit_evaluation", "Submit an evaluation job"),
        ("evalhub_get_job_status", "Check job status by ID"),
        ("evalhub_get_results", "Retrieve evaluation results"),
        ("evalhub_list_collections", "List evaluation collections"),
        ("evalhub_run_collection", "Run a collection against a model"),
        ("evalhub_check_quality_gate", "Check pass/fail gate result"),
    ]
    for name, desc in tools:
        print(f"  {name:<35} {desc}")
    print("\n  Any MCP-compatible client can discover and call these.")


async def run_agent_task(name: str, instructions: str, task: str) -> None:
    """Build an agent with EvalHub MCP and run a task."""
    mcp_server = MCPServerHTTP(url=MCP_URL, name="evalhub")
    agent = Agent(
        name=name,
        model="claude-sonnet-4-20250514",
        instructions=instructions,
        mcp_servers=[mcp_server],
    )
    print(f"  Task: {task}\n")
    print("  Running agent...\n")
    result = await Runner.run(agent, task)
    print("  Agent response:")
    print("  " + "-" * 56)
    for line in result.final_output.split("\n"):
        print(f"  {line}")
    print("  " + "-" * 56)


async def run_simple_evaluation() -> None:
    """Agent submits an evaluation and reports results."""
    print_header("Step 3: Autonomous Evaluation with Claude Agents SDK")
    await run_agent_task(
        "EvalHub Evaluator",
        "You are an AI evaluation specialist. Use EvalHub MCP tools "
        "to submit evaluations, monitor progress, and report results.",
        f"Evaluate '{MODEL_NAME}' at '{MODEL_URL}' on MMLU using "
        "lm_evaluation_harness. Submit, check status, and report.",
    )


async def run_quality_gate_check() -> None:
    """Agent checks a quality gate and explains pass/fail."""
    print_header("Step 4: Quality Gate Check via Agent")
    await run_agent_task(
        "Quality Gate Inspector",
        "You are a quality gate inspector. Use EvalHub MCP tools to run "
        "collections and analyze pass/fail. When a model fails, explain "
        "which benchmarks failed and by how much.",
        f"Check if '{MODEL_NAME}' at '{MODEL_URL}' passes the production "
        "readiness collection. If it fails, explain exactly why.",
    )


def show_langchain_integration() -> None:
    """Show LangChain MCP integration pattern."""
    print_header("Step 5: LangChain MCP Integration")
    print("  EvalHub MCP works with any MCP-compatible framework.\n")
    code = [
        '  from langchain_mcp import MCPToolkit',
        '  toolkit = MCPToolkit(servers={',
        '      "evalhub": {"type": "http", "url": "http://localhost:3001/mcp"}',
        '  })',
        '  tools = toolkit.get_tools()',
        '',
        '  from langchain.agents import create_tool_calling_agent',
        '  from langchain_openai import ChatOpenAI',
        '  llm = ChatOpenAI(model="gpt-4o")',
        '  agent = create_tool_calling_agent(llm, tools, prompt)',
    ]
    for line in code:
        print(f"  {line}")
    print("\n  Also: Claude Desktop, any MCP-compatible agent framework.")


def show_workflow_summary() -> None:
    """Print the agent-driven evaluation workflow."""
    print_header("Step 6: Agent-Driven Evaluation Workflow")
    steps = [
        "1. Developer deploys new model version",
        "2. CI/CD triggers agent with evaluation task",
        "3. Agent discovers EvalHub tools via MCP",
        "4. Agent submits evaluation (MMLU, safety, etc.)",
        "5. Agent polls for completion",
        "6. Agent retrieves results and checks quality gate",
        "7. PASS -> approve deployment / FAIL -> report failures",
    ]
    for s in steps:
        print(f"  {s}")
    print("\n  The agent reasons about results, not just reports them.")


async def async_main() -> None:
    """Run all lesson steps."""
    print_header("L2-M4.1 — EvalHub MCP Server — Agent-Driven Evaluation")

    mcp_running = check_mcp_server()
    show_mcp_tools()

    if mcp_running:
        await run_simple_evaluation()
        await run_quality_gate_check()
    else:
        print_header("Skipping agent steps -- MCP server is not running")
        print("  Start it with: evalhub mcp start")
        print("  Then re-run this lesson.")

    show_langchain_integration()
    show_workflow_summary()

    print_header("Done")
    print("  Next: L2-M4.2 — Scaling and Audit Trail\n")


def main() -> None:
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
