"""L2-M3.3 -- SWE-Bench Agent Evaluation via EvalHub

Evaluates coding agents against real GitHub issues from SWE-bench Verified.
Wraps the SWE-bench harness in a BYOF FrameworkAdapter, runs both Claude
Agents SDK and Langchain agents, and compares resolve rates.
"""

import asyncio
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from datasets import load_dataset

from evalhub.adapter import (
    FrameworkAdapter,
    JobCallbacks,
    JobPhase,
    JobResults,
    JobSpec,
    JobStatus as AdapterJobStatus,
    JobStatusUpdate,
)
from evalhub.models.api import EvaluationResult, ModelConfig

EVALHUB_URL = "http://localhost:8080"
LMSTUDIO_URL = "http://localhost:1234/v1"
MODEL_NAME = "gemma-4-e4b"
NUM_TASKS = 15
AGENT_TIMEOUT_SECONDS = 300


def print_header(title: str) -> None:
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def check_docker() -> bool:
    try:
        result = subprocess.run(
            ["docker", "info"], capture_output=True, timeout=10,
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def clone_repo_at_commit(repo: str, commit: str, dest: Path) -> bool:
    """Shallow-clone a GitHub repo and checkout a specific commit."""
    url = f"https://github.com/{repo}.git"
    try:
        subprocess.run(
            ["git", "clone", "--depth", "100", url, str(dest)],
            capture_output=True, timeout=120, check=True,
        )
        subprocess.run(
            ["git", "checkout", commit],
            cwd=str(dest), capture_output=True, timeout=30, check=True,
        )
        return True
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return False


def get_patch_from_diff(repo_dir: Path) -> str:
    """Capture the current diff as a unified patch."""
    result = subprocess.run(
        ["git", "diff"], cwd=str(repo_dir), capture_output=True, text=True,
    )
    return result.stdout


# ---------------------------------------------------------------------------
# Agent Runners — both return a unified diff string
# ---------------------------------------------------------------------------

def run_claude_agent(repo_dir: Path, problem_statement: str) -> str:
    """Run a Claude Agents SDK agent to fix the issue. Returns a diff."""
    from claude_agent_sdk import Agent, tool

    @tool
    def read_file(path: str) -> str:
        """Read a file from the repository."""
        full = repo_dir / path
        if not full.exists():
            return f"File not found: {path}"
        return full.read_text(errors="replace")[:10000]

    @tool
    def write_file(path: str, content: str) -> str:
        """Write content to a file in the repository."""
        full = repo_dir / path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(content)
        return f"Written {len(content)} chars to {path}"

    @tool
    def list_directory(path: str = ".") -> str:
        """List files in a directory."""
        full = repo_dir / path
        if not full.is_dir():
            return f"Not a directory: {path}"
        entries = sorted(full.iterdir())[:50]
        return "\n".join(
            f"{'[DIR] ' if e.is_dir() else ''}{e.name}" for e in entries
        )

    @tool
    def run_shell(command: str) -> str:
        """Run a shell command in the repository."""
        try:
            result = subprocess.run(
                command, shell=True, cwd=str(repo_dir),
                capture_output=True, text=True, timeout=60,
            )
            output = result.stdout[-3000:] if result.stdout else ""
            if result.stderr:
                output += f"\nSTDERR: {result.stderr[-1000:]}"
            return output or "(no output)"
        except subprocess.TimeoutExpired:
            return "Command timed out after 60s"

    agent = Agent(
        model="claude-sonnet-4-20250514",
        tools=[read_file, write_file, list_directory, run_shell],
        instructions=(
            "You are a software engineer fixing a bug in a Python repository. "
            "Read the relevant code, understand the issue, and make the minimal "
            "fix. Only edit the files necessary to resolve the issue. "
            "Do NOT modify test files."
        ),
    )

    prompt = (
        f"Fix the following issue in this repository:\n\n{problem_statement}\n\n"
        "The repository is already cloned locally. Use the tools to explore "
        "the code and make the fix. Start by understanding the project structure."
    )

    try:
        result = asyncio.run(asyncio.wait_for(
            agent.run(prompt), timeout=AGENT_TIMEOUT_SECONDS,
        ))
    except (asyncio.TimeoutError, Exception) as e:
        print(f"    Claude agent error: {e}")
        return ""

    return get_patch_from_diff(repo_dir)


def run_langchain_agent(repo_dir: Path, problem_statement: str) -> str:
    """Run a Langchain v1.0+ agent to fix the issue. Returns a diff."""
    from langchain.agents import create_agent
    from langchain.tools import tool as langchain_tool
    from langchain_openai import ChatOpenAI

    @langchain_tool
    def read_file(path: str) -> str:
        """Read a file from the repository."""
        full = repo_dir / path
        if not full.exists():
            return f"File not found: {path}"
        return full.read_text(errors="replace")[:10000]

    @langchain_tool
    def write_file(path: str, content: str) -> str:
        """Write content to a file in the repository."""
        full = repo_dir / path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(content)
        return f"Written {len(content)} chars to {path}"

    @langchain_tool
    def list_directory(path: str = ".") -> str:
        """List files in a directory."""
        full = repo_dir / path
        if not full.is_dir():
            return f"Not a directory: {path}"
        entries = sorted(full.iterdir())[:50]
        return "\n".join(
            f"{'[DIR] ' if e.is_dir() else ''}{e.name}" for e in entries
        )

    @langchain_tool
    def run_shell(command: str) -> str:
        """Run a shell command in the repository."""
        try:
            result = subprocess.run(
                command, shell=True, cwd=str(repo_dir),
                capture_output=True, text=True, timeout=60,
            )
            output = result.stdout[-3000:] if result.stdout else ""
            if result.stderr:
                output += f"\nSTDERR: {result.stderr[-1000:]}"
            return output or "(no output)"
        except subprocess.TimeoutExpired:
            return "Command timed out after 60s"

    llm = ChatOpenAI(
        base_url=LMSTUDIO_URL, api_key="lm-studio",
        model=MODEL_NAME, temperature=0,
    )
    tools = [read_file, write_file, list_directory, run_shell]
    agent = create_agent(
        llm, tools,
        system_prompt=(
            "You are a software engineer fixing a bug in a Python repository. "
            "Read the relevant code, understand the issue, and make the minimal "
            "fix. Only edit the files necessary to resolve the issue. "
            "Do NOT modify test files."
        ),
    )

    prompt = (
        f"Fix the following issue in this repository:\n\n{problem_statement}\n\n"
        "The repository is already cloned locally. Use the tools to explore "
        "the code and make the fix."
    )

    try:
        result = agent.invoke({"messages": [("human", prompt)]})
    except Exception as e:
        print(f"    Langchain agent error: {e}")
        return ""

    return get_patch_from_diff(repo_dir)


RUNNERS = {
    "claude": run_claude_agent,
    "langchain": run_langchain_agent,
}


# ---------------------------------------------------------------------------
# BYOF Adapter
# ---------------------------------------------------------------------------

class SWEBenchEvalAdapter(FrameworkAdapter):
    """BYOF adapter wrapping the SWE-bench evaluation harness."""

    def run_benchmark_job(
        self, config: JobSpec, callbacks: JobCallbacks,
    ) -> JobResults:
        start = time.time()
        framework = config.parameters.get("framework", "claude")
        num_tasks = config.parameters.get("num_tasks", NUM_TASKS)
        runner = RUNNERS[framework]

        callbacks.report_status(JobStatusUpdate(
            status=AdapterJobStatus.RUNNING,
            phase=JobPhase.LOADING_DATA, progress=0.05,
        ))

        print(f"  Loading SWE-bench Verified (first {num_tasks} tasks)...")
        dataset = load_dataset(
            "princeton-nlp/SWE-bench_Verified", split="test",
        )
        subset = dataset.select(range(min(num_tasks, len(dataset))))

        callbacks.report_status(JobStatusUpdate(
            status=AdapterJobStatus.RUNNING,
            phase=JobPhase.RUNNING_EVALUATION, progress=0.1,
        ))

        predictions: list[dict[str, str]] = []
        resolved = 0
        submitted = 0
        total_patch_lines = 0

        for i, task in enumerate(subset):
            instance_id = task["instance_id"]
            print(f"\n  Task {i + 1}/{num_tasks}: {instance_id}")

            work_dir = Path(tempfile.mkdtemp(prefix=f"swe_{instance_id}_"))
            try:
                print(f"    Cloning {task['repo']}@{task['base_commit'][:8]}...")
                if not clone_repo_at_commit(
                    task["repo"], task["base_commit"], work_dir / "repo",
                ):
                    print("    SKIP: clone failed")
                    predictions.append({
                        "instance_id": instance_id,
                        "model_name_or_path": f"evalhub-{framework}",
                        "model_patch": "",
                    })
                    continue

                print(f"    Running {framework} agent...")
                patch = runner(work_dir / "repo", task["problem_statement"])

                patch_lines = len(patch.strip().splitlines()) if patch else 0
                predictions.append({
                    "instance_id": instance_id,
                    "model_name_or_path": f"evalhub-{framework}",
                    "model_patch": patch,
                })

                if patch.strip():
                    submitted += 1
                    total_patch_lines += patch_lines
                    print(f"    Patch: {patch_lines} lines")
                else:
                    print("    No patch produced")
            finally:
                shutil.rmtree(work_dir, ignore_errors=True)

            callbacks.report_status(JobStatusUpdate(
                status=AdapterJobStatus.RUNNING,
                phase=JobPhase.RUNNING_EVALUATION,
                progress=0.1 + 0.6 * (i + 1) / num_tasks,
            ))

        # Write predictions for the harness
        callbacks.report_status(JobStatusUpdate(
            status=AdapterJobStatus.RUNNING,
            phase=JobPhase.POST_PROCESSING, progress=0.75,
        ))

        pred_dir = Path(tempfile.mkdtemp(prefix="swe_preds_"))
        pred_file = pred_dir / "predictions.jsonl"
        with open(pred_file, "w") as f:
            for p in predictions:
                f.write(json.dumps(p) + "\n")

        # Run the SWE-bench harness (if Docker is available)
        harness_results: dict[str, Any] = {}
        if check_docker():
            print("\n  Running SWE-bench harness (this may take several minutes)...")
            try:
                from swebench.harness.run_evaluation import run_evaluation

                harness_results = run_evaluation(
                    dataset_name="princeton-nlp/SWE-bench_Verified",
                    predictions_path=str(pred_file),
                    max_workers=4,
                    run_id=f"evalhub_{framework}_{int(time.time())}",
                )
                resolved = harness_results.get("resolved", 0)
            except Exception as e:
                print(f"  Harness error: {e}")
                print("  Continuing with patch-submission metrics only.")
        else:
            print("\n  Docker not available — skipping harness grading.")
            print("  Showing patch-submission metrics only.")

        resolve_rate = resolved / num_tasks if num_tasks > 0 else 0.0
        submitted_rate = submitted / num_tasks if num_tasks > 0 else 0.0
        avg_patch = total_patch_lines / max(submitted, 1)

        callbacks.report_status(JobStatusUpdate(
            status=AdapterJobStatus.RUNNING,
            phase=JobPhase.COMPLETED, progress=1.0,
        ))

        shutil.rmtree(pred_dir, ignore_errors=True)

        overall = resolve_rate * 0.6 + submitted_rate * 0.3 + min(1.0, 10.0 / max(avg_patch, 1)) * 0.1

        return JobResults(
            id=config.id,
            benchmark_id=config.benchmark_id,
            benchmark_index=config.benchmark_index,
            model_name=config.model.name,
            results=[
                EvaluationResult(
                    metric_name="resolve_rate",
                    metric_value=resolve_rate,
                    metadata={"resolved": resolved, "total": num_tasks},
                ),
                EvaluationResult(
                    metric_name="submitted_rate",
                    metric_value=submitted_rate,
                    metadata={"submitted": submitted, "total": num_tasks},
                ),
                EvaluationResult(
                    metric_name="avg_patch_lines",
                    metric_value=avg_patch,
                ),
            ],
            overall_score=overall,
            num_examples_evaluated=num_tasks,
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


def main() -> None:
    print_header("L2-M3.3 -- SWE-Bench Agent Evaluation")

    # --- Prerequisite checks ---
    print("\n  Checking prerequisites...")

    docker_ok = check_docker()
    print(f"  Docker:       {'OK' if docker_ok else 'NOT AVAILABLE (harness grading will be skipped)'}")

    has_anthropic_key = bool(os.environ.get("ANTHROPIC_API_KEY"))
    print(f"  ANTHROPIC_API_KEY: {'set' if has_anthropic_key else 'NOT SET (Claude agent will be skipped)'}")

    lmstudio_ok = False
    try:
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(
            base_url=LMSTUDIO_URL, api_key="lm-studio",
            model=MODEL_NAME, temperature=0,
        )
        llm.invoke("Say OK")
        lmstudio_ok = True
    except Exception:
        pass
    print(f"  LMStudio:     {'OK' if lmstudio_ok else 'NOT AVAILABLE (Langchain agent will be skipped)'}")

    if not has_anthropic_key and not lmstudio_ok:
        print("\n  ERROR: Need at least one agent to run.")
        print("  Set ANTHROPIC_API_KEY or start LMStudio with gemma-4-e4b.")
        return

    if not docker_ok:
        print("\n  WARNING: Docker is required for full SWE-bench grading.")
        print("  Without Docker, only patch-submission metrics will be reported.")
        print("  On macOS ARM, add --namespace '' for local image builds.\n")

    # --- Run agents ---
    adapter = SWEBenchEvalAdapter.__new__(SWEBenchEvalAdapter)
    callbacks = PrintCallbacks.__new__(PrintCallbacks)
    all_results: dict[str, dict[str, float]] = {}

    frameworks_to_run = []
    if has_anthropic_key:
        frameworks_to_run.append("claude")
    if lmstudio_ok:
        frameworks_to_run.append("langchain")

    for framework in frameworks_to_run:
        print_header(f"SWE-Bench: {framework.title()} Agent ({NUM_TASKS} tasks)")

        spec = JobSpec(
            id=f"swebench-{framework}",
            provider_id="swebench_eval",
            benchmark_id="swe_bench_verified",
            benchmark_index=0,
            model=ModelConfig(
                url=LMSTUDIO_URL if framework == "langchain" else "https://api.anthropic.com",
                name=MODEL_NAME if framework == "langchain" else "claude-sonnet-4-20250514",
            ),
            parameters={"framework": framework, "num_tasks": NUM_TASKS},
            callback_url=f"{EVALHUB_URL}/api/v1/callbacks",
        )

        results = adapter.run_benchmark_job(spec, callbacks)
        metrics = {r.metric_name: r.metric_value for r in results.results}
        metrics["overall"] = results.overall_score
        metrics["duration"] = results.duration_seconds
        all_results[framework] = metrics

        print(f"\n  Overall score:  {results.overall_score:.2f}")
        print(f"  Duration:       {results.duration_seconds:.0f}s")
        for r in results.results:
            print(f"  {r.metric_name:<20} {r.metric_value:.2f}")

    # --- Comparison ---
    if len(all_results) > 1:
        print_header("Comparison: SWE-Bench Resolve Rates")
        print(f"  {'Framework':<14} {'Resolve':>8} {'Submitted':>10}"
              f" {'Avg Patch':>10} {'Overall':>8} {'Time':>7}")
        print(f"  {'-' * 60}")
        for fw, m in all_results.items():
            print(
                f"  {fw:<14}"
                f" {m.get('resolve_rate', 0):>7.0%}"
                f" {m.get('submitted_rate', 0):>9.0%}"
                f" {m.get('avg_patch_lines', 0):>9.1f}"
                f" {m.get('overall', 0):>7.2f}"
                f" {m.get('duration', 0):>5.0f}s"
            )

    # --- Collection definition ---
    print_header("SWE-Bench Evaluation Collection (conceptual)")
    print("  A production collection for code-agent quality:")
    print("    resolve_rate    >= 0.20  (at least 20% of issues fixed)")
    print("    submitted_rate  >= 0.80  (agent attempts most tasks)")
    print("    avg_patch_lines <= 50    (concise, targeted fixes)")

    print_header("Done")
    print("  Next: L2-M4.1 -- EvalHub MCP Server for agent-driven evaluation\n")


if __name__ == "__main__":
    main()
