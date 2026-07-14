# EvalHub Tutorial Project

## Purpose

This is a tutorial for EvalHub — the open-source, framework-agnostic evaluation control plane for AI models, RAG pipelines, and agentic workflows. The full syllabus, module structure, lesson topics, deliverables, and time estimates live in `syllabus.md` — always consult it before creating or modifying any lesson.

## Source of Truth

- **Syllabus**: `syllabus.md` defines all levels, modules, lessons, topics, and deliverables. Never hardcode the tutorial structure anywhere else — always read it from `syllabus.md`.
- **Lesson code**: each lesson directory under `tutorial/` is the source of truth for that lesson's implementation.

## Technology Stack and Local Source Code

When implementing lessons, always verify APIs against source code. Do NOT guess at API names or parameters.

### EvalHub
- **GitHub**: https://github.com/eval-hub/eval-hub
- **Server source (Go)**: /Users/lkellers/Projects/github/eval-hub/eval-hub
- **SDK source (Python)**: /Users/lkellers/Projects/github/eval-hub/eval-hub-sdk
- **SDK import path**: `eval-hub-sdk/src/evalhub/`
- **CLI source**: `eval-hub-sdk/src/evalhub/cli/`

### Model Server
- **LMStudio** in headless mode serving **Gemma4-E4B**
- LMS CLI docs: https://lmstudio.ai/docs/cli
- Headless mode: https://lmstudio.ai/docs/developer/core/headless
- Model: https://lmstudio.ai/models/google/gemma-4-e4b
- OpenAI-compatible endpoint: `http://localhost:1234/v1`

### AI Agent Frameworks
- **Langchain** — source: /Users/lkellers/Projects/github/langchain-ai/langchain, examples: /Users/lkellers/Projects/github/lukaskellerstein/ai-agents-course/Version_2/6_langchain-ai/1_langchain
- **Langgraph** — source: /Users/lkellers/Projects/github/langchain-ai/langgraph, examples: /Users/lkellers/Projects/github/lukaskellerstein/ai-agents-course/Version_2/6_langchain-ai/2_langgraph
- **Deepagents** — source: /Users/lkellers/Projects/github/langchain-ai/deepagents, examples: /Users/lkellers/Projects/github/lukaskellerstein/ai-agents-course/Version_2/6_langchain-ai/3_deepagents
- **Claude Agents SDK** — source: /Users/lkellers/Projects/github/anthropics/claude-agent-sdk-python, examples: /Users/lkellers/Projects/github/lukaskellerstein/vibe-coding-course/5_Claude_Agent_SDK/python

### RAG
- **Qdrant** as the vector database

### Evaluation References
- **SWE-Bench**: https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified (reference for agent evaluation design)

## Starting Infrastructure

```bash
cd infra && docker compose up -d   # EvalHub server + MLflow
uv sync && uv run python verify.py # Verify setup
```

| Service | URL |
|---------|-----|
| EvalHub Server | http://localhost:8080 |
| MLflow | http://localhost:5000 |
| LMStudio (model) | http://localhost:1234/v1 |

## Running a Lesson

```bash
cd tutorial/<level>/<module>/<lesson>
uv sync
uv run python main.py
```

## Rules

Modular instructions are in `.claude/rules/`. They cover:
- `tutorial-structure.md` — lesson directory conventions, file templates, principles
- `coding-standards.md` — Python style for tutorial code
- `evalhub-patterns.md` — EvalHub SDK/CLI API patterns and code templates
- `references.md` — where to find source code, docs, and articles
- `lesson-content.md` — how to write README.md lesson guides

## Agent Workflow Rules

1. **Syllabus first**: before creating or modifying a lesson, read `syllabus.md` to understand what belongs there.
2. **Verify APIs**: before using any EvalHub API, read the SDK source at `/Users/lkellers/Projects/github/eval-hub/eval-hub-sdk/src/evalhub/` to confirm the class, method, and parameter names.
3. **Self-contained lessons**: every lesson must work with just `uv sync && uv run python main.py`.
4. **No structure duplication**: do not hardcode the tutorial directory tree in CLAUDE.md or rules files. The syllabus is the single source of truth for what lessons exist.
5. **Check examples**: when implementing agent or RAG lessons, consult the example repositories listed above for working patterns.
