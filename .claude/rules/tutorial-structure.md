---
globs: ["tutorial/**"]
---

# Tutorial Structure Rules

## Source of Truth

The tutorial structure (levels, modules, lessons) is defined in `syllabus.md`. Always read it before creating or modifying lessons. Do not hardcode the directory tree in this file or any other rules file.

## Lesson Directory Convention

Every lesson lives in `tutorial/<level>/<module>/<lesson>/` and contains exactly:

1. **`pyproject.toml`** — standalone `uv` project. Use `[project]` with `name`, `version`, `description`, `requires-python`, and `dependencies`.
2. **`main.py`** — the working lesson code. This is the primary deliverable.
3. **`README.md`** — lesson guide (see `lesson-content.md` rule for format).
4. **`.gitignore`** — always ignore: `.venv/`, `__pycache__/`, `*.pyc`, `.python-version`.

Some lessons may also include:
- **`eval.yaml`** — EvalHub evaluation configuration
- **`collection.yaml`** — evaluation collection definition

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
