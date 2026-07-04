---
globs: ["tutorial/**"]
---

# Tutorial Structure Rules

## Two-Level Architecture

The tutorial is organized in two progressive levels:

- **`tutorial/level_1/`** — Essentials: understand EvalHub, run evaluations, create collections, build custom providers via BYOF (~6-7 hours)
- **`tutorial/level_2/`** — Practitioner: Evaluation-Driven Development, CI/CD integration, Kueue scaling, production workflows (~5-6 hours)

Always consult `syllabus.md` for the full module/lesson breakdown.

## Lesson Directory Convention

Every lesson lives in `tutorial/<level>/<module>/<lesson>/` and contains exactly:

1. **`pyproject.toml`** — standalone `uv` project. Use `[project]` with `name`, `version`, `description`, `requires-python`, and `dependencies`.
2. **`main.py`** — the working lesson code. This is the primary deliverable.
3. **`README.md`** — lesson guide (see `lesson-content.md` rule for format).
4. **`.gitignore`** — always ignore: `.venv/`, `__pycache__/`, `*.pyc`, `.python-version`.

Some lessons may also include:
- **`eval.yaml`** — EvalHub evaluation configuration
- **`collection.yaml`** — evaluation collection definition

## Directory Structure

```
syllabus.md                                   # Master syllabus — source of truth
infra/                                        # Local setup
  docker-compose.yaml                         #   EvalHub server + MLflow
  verify.py                                   #   Verification script
  pyproject.toml                              #   uv project
  README.md                                   #   Setup guide
tutorial/
  level_1/                                    # Level 1: Essentials
    M1_fundamentals/
      1_what_is_evalhub/
      2_installing_setup/
    M2_running_evaluations/
      1_first_evaluation/
      2_benchmark_providers/
      3_comparing_models/
    M3_evaluation_collections/
      1_creating_collections/
      2_quality_gates/
    M4_byof/
      1_custom_benchmark_providers/
  level_2/                                    # Level 2: Practitioner
    M1_evaluation_driven_development/
      1_edd_workflow/
      2_cicd_integration/
    M2_scaling_production/
      1_kueue_integration/
      2_protected_model_servers/
      3_immutability_audit_trail/
      4_agent_rag_evaluation/
```

## pyproject.toml Template

```toml
[project]
name = "evalhub-tutorial-L<level>-M<module>-<lesson>"
version = "0.1.0"
description = "<Lesson title from syllabus>"
requires-python = ">=3.10"

[project.dependencies]
eval-hub-sdk = ">=0.1"
# Add lesson-specific deps here
```

## .gitignore Template

```
.venv/
__pycache__/
*.pyc
.python-version
```

## Principles

- Each lesson must be fully self-contained — a user should be able to `cd` into it, run `uv sync && uv run python main.py`, and see results.
- Lessons that interact with the EvalHub server assume the infra stack is running (Docker Compose or cluster).
- Print meaningful output to the console so the user sees what's happening.
- Keep `main.py` under ~200 lines. If a lesson needs helper code, put it in a separate module within the same directory.
- Level 1 lessons should be concise and focused on one EvalHub concept.
- Level 2 lessons can be longer and build multi-step production scenarios.
- Include `eval.yaml` and/or `collection.yaml` for lessons that configure evaluation runs or collections.
