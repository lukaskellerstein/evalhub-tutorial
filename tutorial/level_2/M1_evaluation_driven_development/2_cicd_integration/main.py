"""L2-M1.2 -- CI/CD Integration: GitHub Actions workflows, CI runner, cost tiers."""

import sys
import textwrap

import yaml

from evalhub import SyncEvalHubClient
from evalhub.models.api import (
    BenchmarkConfig,
    ExperimentConfig,
    ExperimentTag,
    JobSubmissionRequest,
    JobStatus,
    ModelConfig,
)

EVALHUB_URL = "http://localhost:8080"
MODEL_URL = "http://localhost:1234/v1"
MODEL_NAME = "gemma-4-e4b"

PR_WORKFLOW = textwrap.dedent("""\
    # .github/workflows/eval-pr.yaml
    name: PR Evaluation Gate
    on:
      pull_request:
        paths: ["prompts/**", "model-config/**", "eval.yaml"]
    jobs:
      evaluate:
        runs-on: ubuntu-latest
        steps:
          - uses: actions/checkout@v4
          - uses: astral-sh/setup-uv@v4
          - run: uv sync
          - name: Run PR evaluation
            env:
              EVALHUB_URL: ${{ secrets.EVALHUB_URL }}
              MODEL_URL: ${{ secrets.MODEL_URL }}
            run: uv run python ci/run_eval.py --tier pr
          - name: Post results as PR comment
            if: always()
            uses: actions/github-script@v7
            with:
              script: |
                const fs = require('fs');
                const body = fs.readFileSync('eval-results.md', 'utf8');
                github.rest.issues.createComment({
                  issue_number: context.issue.number,
                  owner: context.repo.owner, repo: context.repo.repo, body });
""")

NIGHTLY_WORKFLOW = textwrap.dedent("""\
    # .github/workflows/eval-nightly.yaml
    name: Nightly Full Evaluation
    on:
      schedule:
        - cron: "0 2 * * *"
      workflow_dispatch: {}
    jobs:
      evaluate:
        runs-on: ubuntu-latest
        steps:
          - uses: actions/checkout@v4
          - uses: astral-sh/setup-uv@v4
          - run: uv sync
          - name: Run full evaluation
            env:
              EVALHUB_URL: ${{ secrets.EVALHUB_URL }}
              MODEL_URL: ${{ secrets.MODEL_URL }}
            run: uv run python ci/run_eval.py --tier nightly
          - uses: actions/upload-artifact@v4
            with: { name: eval-results-${{ github.run_id }}, path: eval-results.md }
""")

CI_SCRIPT = textwrap.dedent("""\
    #!/usr/bin/env python3
    # ci/run_eval.py -- exits non-zero on quality gate failure
    import argparse, os, sys
    from evalhub import SyncEvalHubClient
    from evalhub.models.api import (
        CollectionRef, ExperimentConfig, ExperimentTag,
        JobSubmissionRequest, JobStatus, ModelConfig)
    TIERS = {
        "pr":      {"collection": "pr-quick-check",     "timeout": 300},
        "merge":   {"collection": "merge-quality-gate",  "timeout": 1800},
        "nightly": {"collection": "nightly-full-suite",  "timeout": 7200},
    }
    def main():
        p = argparse.ArgumentParser()
        p.add_argument("--tier", choices=TIERS, required=True)
        args = p.parse_args()
        tier, sha = TIERS[args.tier], os.environ.get("GITHUB_SHA","local")[:8]
        with SyncEvalHubClient(base_url=os.environ["EVALHUB_URL"]) as c:
            job = c.jobs.submit(JobSubmissionRequest(
                name=f"ci-{args.tier}-{sha}",
                model=ModelConfig(url=os.environ["MODEL_URL"],
                    name=os.environ.get("MODEL_NAME", "default")),
                collection=CollectionRef(id=tier["collection"]),
                experiment=ExperimentConfig(name="ci-evaluation", tags=[
                    ExperimentTag(key="trigger", value=args.tier),
                    ExperimentTag(key="commit", value=sha)])))
            done = c.jobs.wait_for_completion(job.id, timeout=tier["timeout"])
            if done.status.state != JobStatus.COMPLETED:
                print(f"FAIL: {done.status.state}"); sys.exit(1)
            print(f"PASS: {args.tier} evaluation succeeded")
    if __name__ == "__main__":
        main()
""")


def print_header(title: str) -> None:
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)


def demonstrate_ci_evaluation(client: SyncEvalHubClient) -> None:
    """Run a simulated CI evaluation to show the end-to-end flow."""
    print_header("Step 5: Live CI Evaluation (simulated PR trigger)")
    job = client.jobs.submit(JobSubmissionRequest(
        name="ci-pr-tutorial-demo",
        model=ModelConfig(url=MODEL_URL, name=MODEL_NAME),
        benchmarks=[
            BenchmarkConfig(id="mmlu", provider_id="lm_evaluation_harness",
                            parameters={"num_fewshot": 5}),
            BenchmarkConfig(id="hellaswag", provider_id="lm_evaluation_harness"),
        ],
        experiment=ExperimentConfig(name="ci-evaluation", tags=[
            ExperimentTag(key="trigger", value="pull-request"),
            ExperimentTag(key="commit", value="abc1234"),
        ]),
    ))
    print(f"  Job: {job.id}  Model: {MODEL_NAME}  State: {job.status.state}")
    print("  Waiting for completion ...")

    completed = client.jobs.wait_for_completion(job.id, timeout=600, poll_interval=10.0)
    print(f"  Final state: {completed.status.state}")
    if completed.status.state == JobStatus.FAILED:
        print("  CI result: BLOCKED -- exit code 1, merge blocked")
        return
    print("\n  --- CI Evaluation Report ---")
    if completed.results and completed.results.benchmarks:
        for br in completed.results.benchmarks:
            print(f"    {br.id}: {br.metrics.get('accuracy', 'N/A')}")
    print("\n  CI result: PASSED -- exit code 0, merge allowed")


def main() -> None:
    print_header("L2-M1.2 -- CI/CD Integration")
    print("  Automate evaluations so every code change is evaluated")
    print("  before it reaches production.")

    print_header("Step 1: PR Evaluation Workflow (GitHub Actions)")
    print("  Triggers on PRs changing prompts or model config.\n")
    print(PR_WORKFLOW)

    print_header("Step 2: Nightly Full Evaluation Workflow")
    print("  Comprehensive suite on a cron schedule.\n")
    print(NIGHTLY_WORKFLOW)

    print_header("Step 3: CI Runner Script (ci/run_eval.py)")
    print("  Exits non-zero on failure to block merges.\n")
    print(CI_SCRIPT)

    print_header("Step 4: Cost Management Strategy")
    print(f"  {'Trigger':<10} {'Collection':<24} {'Benchmarks':<18} {'Time':<9} {'Cost'}")
    print(f"  {'-'*10} {'-'*24} {'-'*18} {'-'*9} {'-'*6}")
    print(f"  {'PR':<10} {'pr-quick-check':<24} {'mmlu, hellaswag':<18} {'~5 min':<9} Low")
    print(f"  {'Merge':<10} {'merge-quality-gate':<24} {'+ garak':<18} {'~30 min':<9} Med")
    print(f"  {'Nightly':<10} {'nightly-full-suite':<24} {'all providers':<18} {'~2 hrs':<9} High")
    print("\n  Match evaluation cost to decision importance.")

    try:
        with SyncEvalHubClient(base_url=EVALHUB_URL) as client:
            client.health()
            demonstrate_ci_evaluation(client)
    except ConnectionError:
        print(f"\nERROR: Cannot connect to EvalHub at {EVALHUB_URL}")
        print("  cd infra && docker compose up -d")
        sys.exit(1)
    except Exception as e:
        print(f"\nERROR: {e}")
        sys.exit(1)

    print_header("Step 6: Config as Code -- eval.yaml")
    print("  CLI: evalhub eval run --config eval.yaml --wait")
    print("  --wait blocks until done; non-zero exit on failure.\n")

    print_header("Summary")
    print("  1. PR workflow -- fast checks on every pull request")
    print("  2. Nightly     -- comprehensive evaluation overnight")
    print("  3. CI runner   -- non-zero exit on fail blocks merges")
    print("  4. Cost tiers  -- match depth to trigger importance")
    print("  5. eval.yaml   -- config as code, versioned in repo")
    print("\n  Next: L2-M2.1 -- Kueue Integration\n")


if __name__ == "__main__":
    main()
