# L2-M4.1 — EvalHub MCP Server — Agent-Driven Evaluation

**Level:** Practitioner
**Duration:** 45 min

## Overview

EvalHub can expose its evaluation capabilities as MCP (Model Context Protocol) tools, allowing AI agents to autonomously submit evaluations, check results, and enforce quality gates. This lesson shows how to start the EvalHub MCP server, connect it to an agent built with the Claude Agents SDK, and run autonomous evaluation workflows where the agent reasons about results and decides next steps.

## Prerequisites

- Completed: L1-M2 (Running Evaluations), L1-M3 (Evaluation Collections), L2-M1 (Evaluation-Driven Development)
- EvalHub server running (see `infra/README.md`)
- EvalHub MCP server started: `evalhub mcp start`
- LMStudio running with `gemma-4-e4b` at `http://localhost:1234/v1`

## Concepts

### What is MCP?

The Model Context Protocol (MCP) is an open standard for connecting AI models to external tools and data sources. Instead of building custom integrations for every tool, an MCP server advertises its capabilities and any MCP-compatible client can discover and use them automatically.

### EvalHub as an MCP Server

EvalHub includes a built-in MCP server (a Go binary) that exposes evaluation operations as MCP tools. When running, any MCP-compatible client — Claude Desktop, Claude Agents SDK, LangChain, or custom agents — can:

- List available providers and benchmarks
- Submit evaluation jobs
- Check job status and retrieve results
- Run evaluation collections
- Check quality gate pass/fail decisions

The MCP server is managed via the CLI:

```bash
evalhub mcp start    # Start on port 3001
evalhub mcp status   # Check if running
evalhub mcp stop     # Stop the server
```

The MCP endpoint is `http://localhost:3001/mcp`.

### Why Agent-Driven Evaluation?

Traditional evaluation workflows are scripted: a CI/CD pipeline runs a fixed set of benchmarks and checks thresholds. Agent-driven evaluation adds a reasoning layer:

- The agent **decides** which evaluations to run based on context (e.g., what changed in the code).
- The agent **interprets** results, not just checks thresholds — it can explain *why* a model failed.
- The agent **iterates** autonomously — if a gate fails, it can suggest fixes or run additional diagnostics.

This is especially powerful for complex evaluation scenarios where the right benchmarks depend on the situation.

### Claude Agents SDK Integration

The Claude Agents SDK provides a Python framework for building agents that use MCP tools. The agent connects to the EvalHub MCP server and can call any of its tools:

```python
from agents import Agent, Runner
from agents.mcp import MCPServerHTTP

mcp_server = MCPServerHTTP(
    url="http://localhost:3001/mcp",
    name="evalhub",
)

agent = Agent(
    name="EvalHub Evaluator",
    model="claude-sonnet-4-20250514",
    instructions="You are an AI evaluation specialist...",
    mcp_servers=[mcp_server],
)

result = await Runner.run(agent, "Evaluate gemma-4-e4b on MMLU")
```

### LangChain MCP Integration

LangChain can also connect to EvalHub MCP via the `langchain-mcp` package, making EvalHub tools available to any LangChain agent.

## Step-by-Step

### Step 1: Check MCP Server Status

The lesson first checks whether the EvalHub MCP server is reachable at `http://localhost:3001/mcp`. If not, it prints instructions for starting it.

```python
# Check connectivity
try:
    req = Request(MCP_URL, method="GET")
    with urlopen(req, timeout=5) as resp:
        print(f"Status: {resp.status} -- MCP server is running")
except URLError:
    print("Start it with: evalhub mcp start")
```

### Step 2: Explore Available MCP Tools

EvalHub exposes eight MCP tools covering the full evaluation lifecycle:

| Tool | Description |
|------|-------------|
| `evalhub_list_providers` | List available benchmark providers |
| `evalhub_list_benchmarks` | List benchmarks for a provider |
| `evalhub_submit_evaluation` | Submit an evaluation job |
| `evalhub_get_job_status` | Check job status by ID |
| `evalhub_get_results` | Retrieve evaluation results |
| `evalhub_list_collections` | List evaluation collections |
| `evalhub_run_collection` | Run a collection against a model |
| `evalhub_check_quality_gate` | Check pass/fail gate for a collection run |

### Step 3: Autonomous Evaluation with Claude Agents SDK

An agent is created with the EvalHub MCP server as its tool source. It receives a natural language task — "Evaluate gemma-4-e4b on MMLU" — and autonomously:

1. Discovers available EvalHub tools via MCP
2. Submits an evaluation job using `evalhub_submit_evaluation`
3. Checks job status with `evalhub_get_job_status`
4. Retrieves results via `evalhub_get_results`
5. Reports findings in natural language

### Step 4: Quality Gate Check via Agent

A more complex scenario: the agent is asked to check whether `gemma-4-e4b` passes a production readiness collection. If the model fails, the agent explains which specific benchmarks did not meet their thresholds and by how much.

### Step 5: LangChain MCP Integration

The lesson shows how to connect LangChain to EvalHub MCP using the `langchain-mcp` package. This demonstrates that EvalHub MCP works with any MCP-compatible framework, not just the Claude Agents SDK.

### Step 6: Orchestration Workflow Summary

The full agent-driven evaluation workflow is printed: deploy model, trigger agent, agent discovers tools via MCP, submits evaluation, polls for results, checks quality gate, and either approves deployment or reports failures.

## Running the Lesson

```bash
cd tutorial/level_2/M4_production_integration/1_mcp_agent_driven_evaluation
uv sync
uv run python main.py
```

Make sure the EvalHub MCP server is running before executing:

```bash
evalhub mcp start
```

## Expected Output

```
============================================================
L2-M4.1 — EvalHub MCP Server — Agent-Driven Evaluation
============================================================

============================================================
Step 1: Check EvalHub MCP Server Status
============================================================
  MCP endpoint: http://localhost:3001/mcp
  Status: 200 -- MCP server is running

============================================================
Step 2: EvalHub MCP Tools
============================================================
  EvalHub exposes these tools via the MCP protocol:

  evalhub_list_providers              List available benchmark providers
  evalhub_list_benchmarks             List benchmarks for a provider
  evalhub_submit_evaluation           Submit an evaluation job
  evalhub_get_job_status              Check job status by ID
  evalhub_get_results                 Retrieve evaluation results
  evalhub_list_collections            List evaluation collections
  evalhub_run_collection              Run a collection against a model
  evalhub_check_quality_gate          Check pass/fail gate for a collection run

============================================================
Step 3: Autonomous Evaluation with Claude Agents SDK
============================================================
  Building an agent that uses EvalHub MCP tools...

  Agent task: Evaluate the model 'gemma-4-e4b' served at
  'http://localhost:1234/v1' on the MMLU benchmark...

  Running agent...

  Agent response:
  --------------------------------------------------------
  I submitted an evaluation of gemma-4-e4b on MMLU using
  lm_evaluation_harness. The job has been submitted with
  ID <job-id> and is currently pending...
  --------------------------------------------------------

============================================================
Step 4: Quality Gate Check via Agent
============================================================
  A more complex scenario: agent checks a safety collection
  ...

============================================================
Step 5: LangChain MCP Integration
============================================================
  EvalHub MCP works with any MCP-compatible framework.
  ...

============================================================
Step 6: Agent-Driven Evaluation Workflow
============================================================
  1. Developer deploys new model version
  2. CI/CD triggers agent with evaluation task
  3. Agent discovers EvalHub tools via MCP
  ...

============================================================
Done
============================================================
  Next: L2-M4.2 — Scaling and Audit Trail
```

## Key Takeaways

- EvalHub includes a built-in MCP server (`evalhub mcp start`) that exposes evaluation capabilities as discoverable tools on port 3001.
- The Claude Agents SDK connects to EvalHub MCP via `MCPServerHTTP`, enabling agents to autonomously submit evaluations, check results, and enforce quality gates.
- Agent-driven evaluation adds a reasoning layer on top of scripted pipelines: the agent decides what to evaluate, interprets results, and can iterate autonomously.
- EvalHub MCP works with any MCP-compatible client, including Claude Desktop, LangChain, and custom agent frameworks.
- The full workflow — deploy, evaluate via agent, pass/fail gate, approve or report — enables intelligent, autonomous evaluation pipelines.

## Next Steps

In [L2-M4.2 — Scaling and Audit Trail](../2_scaling_audit_trail/), you will learn how to scale evaluations with Kueue GPU scheduling, connect to protected model servers with authentication, and build an immutable audit trail using OCI artifacts, MLflow, and Prometheus metrics.
