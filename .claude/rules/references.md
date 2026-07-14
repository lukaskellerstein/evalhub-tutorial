---
globs: ["tutorial/**"]
---

# Reference Sources

Always consult these sources when building lessons. Do NOT guess at APIs — read the source code first.

## EvalHub
- **GitHub**: https://github.com/eval-hub/eval-hub
- **Local Source Code (Server)**: /Users/lkellers/Projects/github/eval-hub/eval-hub
- **Local Source Code (SDK)**: /Users/lkellers/Projects/github/eval-hub/eval-hub-sdk
- **SDK source path**: `eval-hub-sdk/src/evalhub/`
- Check for the latest API signatures before writing code

## Model Server
- **LMStudio CLI**: https://lmstudio.ai/docs/cli
- **LMStudio Headless**: https://lmstudio.ai/docs/developer/core/headless
- **Gemma4-E4B**: https://lmstudio.ai/models/google/gemma-4-e4b

## AI Agent Frameworks (source code and examples)
- **Langchain** — source: /Users/lkellers/Projects/github/langchain-ai/langchain, examples: /Users/lkellers/Projects/github/lukaskellerstein/ai-agents-course/Version_2/6_langchain-ai/1_langchain
- **Langgraph** — source: /Users/lkellers/Projects/github/langchain-ai/langgraph, examples: /Users/lkellers/Projects/github/lukaskellerstein/ai-agents-course/Version_2/6_langchain-ai/2_langgraph
- **Deepagents** — source: /Users/lkellers/Projects/github/langchain-ai/deepagents, examples: /Users/lkellers/Projects/github/lukaskellerstein/ai-agents-course/Version_2/6_langchain-ai/3_deepagents
- **Claude Agents SDK** — source: /Users/lkellers/Projects/github/anthropics/claude-agent-sdk-python, examples: /Users/lkellers/Projects/github/lukaskellerstein/vibe-coding-course/5_Claude_Agent_SDK/python

## RAG
- **Qdrant** (vector database): https://qdrant.tech/documentation/

## Evaluation References
- **SWE-Bench**: https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified

## Red Hat Developer Articles (9-part series, May-June 2026)
- [EvalHub Introduction](https://developers.redhat.com/articles/2026/05/19/evalhub-because-looks-good-me-isnt-benchmark)
- [Two-Layer Kubernetes Control Planes](https://developers.redhat.com/articles/2026/05/12/how-evalhub-manages-two-layer-kubernetes-control-planes)
- [Evaluation-Driven Development](https://developers.redhat.com/articles/2026/06/02/evaluation-driven-development-evalhub)
- [Evaluation Collections](https://developers.redhat.com/articles/2026/06/04/understanding-evaluation-collections-evalhub)
- [CI/CD Integration](https://developers.redhat.com/articles/2026/06/11/add-automated-ai-evaluations-your-cicd-pipeline)
- [EvalHub + Kueue at Scale](https://developers.redhat.com/articles/2026/06/18/manage-llm-evaluation-workloads-scale-evalhub-and-kueue)
- [Protected Model Servers](https://developers.redhat.com/articles/2026/06/23/connect-evalhub-protected-production-model-servers)

## OpenShift AI Documentation
- [Evaluating AI systems](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/evaluating_ai_systems/index) (EvalHub is part of TrustyAI component)

## Evaluation Frameworks (Built-in Providers)
- **lm-evaluation-harness** (EleutherAI): https://github.com/EleutherAI/lm-evaluation-harness
- **Garak** (adversarial probing): https://github.com/NVIDIA/garak
- **GuideLLM** (inference performance): https://github.com/neuralmagic/guidellm
- **LightEval**: https://github.com/huggingface/lighteval
- **RAGAS** (RAG evaluation, contrib): https://docs.ragas.io/
- **MTEB** (Massive Text Embedding Benchmark, contrib): https://github.com/embeddings-benchmark/mteb

## Experiment Tracking
- **MLflow**: https://mlflow.org/docs/latest/

## Kubernetes / Scheduling
- **Kueue**: https://kueue.sigs.k8s.io/docs/

## How to Use References

1. **Before implementing a lesson**: read the EvalHub SDK source to understand the relevant API
2. **Before using an API**: check `/Users/lkellers/Projects/github/eval-hub/eval-hub-sdk/src/evalhub/` for the correct class and method signatures
3. **Check the server source**: browse `/Users/lkellers/Projects/github/eval-hub/eval-hub` for server-side behavior (Go)
4. **Check for deprecations**: EvalHub is actively developed — verify APIs against the latest source
5. **CLI commands**: check `eval-hub-sdk/src/evalhub/cli/` for available commands and flags
6. **Agent frameworks**: consult the local source code and examples listed above for working patterns before writing agent-related lessons
