# L2-M2.2 -- Evaluating RAG with RAGAS via EvalHub

**Level:** Practitioner
**Duration:** 45 min

## Overview

This lesson builds a RAGAS BYOF adapter (`RagasEvalAdapter`) that plugs into EvalHub's `FrameworkAdapter` interface. You will evaluate the RAG pipeline from L2-M2.1 using RAGAS metrics, define a RAG Quality collection with pass/fail thresholds, and compare two RAG configurations to see how chunk size affects evaluation scores.

## Prerequisites

- Completed: L2-M2.1 (RAG Pipeline with Qdrant and Langchain) -- produces `eval_dataset.json`
- Completed: L1-M4.1 (Custom Benchmark Providers) -- introduces the BYOF pattern
- LMStudio running locally with `gemma-4-e4b` loaded at `http://localhost:1234/v1`
- EvalHub server running (see `infra/README.md`)

## Concepts

### RAGAS: RAG Assessment

RAGAS is an evaluation framework designed specifically for RAG pipelines. Unlike general LLM benchmarks (MMLU, HellaSwag), RAGAS measures the interaction between retrieval and generation -- does the retriever find relevant context, and does the generator stay faithful to it?

This lesson uses four RAGAS metrics:

| Metric | What It Measures |
|--------|-----------------|
| **faithfulness** | Does the generated answer stay true to the retrieved context? A low score indicates hallucination. |
| **answer_correctness** | Does the generated answer match the ground truth? Measures factual accuracy. |
| **context_precision** | Is the retrieved context focused and relevant? High noise in retrieved chunks lowers this score. |
| **context_recall** | Did the retriever find all the relevant information? Missing context lowers this score. |

### RAGAS as a BYOF Provider

In L1-M4.1, you learned the BYOF (Bring Your Own Framework) pattern: implement `FrameworkAdapter.run_benchmark_job()` to wrap any evaluation logic. Here, we wrap RAGAS the same way:

```
RagasEvalAdapter(FrameworkAdapter)
  -> receives eval_data via config.parameters
  -> converts to HuggingFace Dataset
  -> calls ragas.evaluate() with metrics
  -> returns EvaluationResult objects
```

Once registered with EvalHub, this adapter works with collections, quality gates, CI/CD pipelines, and Kueue scheduling -- all the infrastructure from earlier lessons.

### Comparing RAG Configurations

Chunk size and overlap are critical RAG parameters. Smaller chunks may improve precision (less noise per chunk) but hurt recall (relevant information gets split across chunks). Larger chunks capture more context but may include irrelevant text. RAGAS metrics quantify these tradeoffs objectively.

## Step-by-Step

### Step 1: Load the Evaluation Dataset

The script loads the `eval_dataset.json` produced by L2-M2.1. If that file is not available, it falls back to an inline dataset so the lesson remains self-contained.

```python
eval_data = json.loads(Path("../1_rag_pipeline_qdrant/eval_dataset.json").read_text())
# Each entry: {"question", "ground_truth", "contexts", "answer"}
```

### Step 2: Run RAGAS via the BYOF Adapter

The `RagasEvalAdapter` implements `FrameworkAdapter` and wraps RAGAS evaluation. It converts the evaluation data into a HuggingFace `Dataset`, runs `ragas.evaluate()`, and returns results as `EvaluationResult` objects.

```python
class RagasEvalAdapter(FrameworkAdapter):
    def run_benchmark_job(self, config: JobSpec, callbacks: JobCallbacks) -> JobResults:
        eval_data = config.parameters["eval_data"]
        hf_dataset = Dataset.from_dict({...})
        ragas_result = evaluate(dataset=hf_dataset, metrics=RAGAS_METRICS, ...)
        return JobResults(
            results=[EvaluationResult(metric_name=m.name, metric_value=score) ...],
            overall_score=average_score,
        )
```

The adapter is run locally using the same test harness pattern from L1-M4.1 (`PrintCallbacks` for console output).

### Step 3: Define a RAG Quality Collection

The lesson shows a collection YAML that combines RAGAS metrics with weights and pass criteria. This is how you would integrate RAG evaluation into EvalHub quality gates:

```yaml
id: rag-quality-gate
pass_criteria:
  threshold: 0.70
benchmarks:
  - id: ragas_faithfulness
    provider_id: ragas
    weight: 0.30
    pass_criteria:
      threshold: 0.75
```

### Step 4: Compare RAG Configurations

The script runs the adapter twice -- once with the original data and once with truncated contexts (simulating smaller chunks). A comparison table shows the delta for each metric, revealing the tradeoffs between chunk sizes.

## Running the Lesson

```bash
# Run Lesson 1 first to generate the evaluation dataset
cd tutorial/level_2/M2_rag_evaluation/1_rag_pipeline_qdrant
uv sync
uv run python main.py

# Then run this lesson
cd ../2_ragas_evaluation
uv sync
uv run python main.py
```

## Expected Output

```
============================================================
L2-M2.2 -- Evaluating RAG with RAGAS via EvalHub
============================================================

============================================================
Step 1: Loading Evaluation Dataset
============================================================
  Loaded dataset from eval_dataset.json
  8 evaluation entries loaded

============================================================
Step 2: Running RAGAS Evaluation (BYOF Adapter)
============================================================
  Metrics: faithfulness, answer_correctness,
           context_precision, context_recall

  [initializing         ]    0%
  [loading_data         ]   10%
  [running_evaluation   ]   30%
  [post_processing      ]   90%

  Metric                      Score
  ----------------------------------
  faithfulness                 0.8234
  answer_correctness           0.7891
  context_precision            0.8456
  context_recall               0.7623
  ----------------------------------
  Overall                      0.8051
  Examples: 8  Duration: 42.3s

============================================================
Step 3: RAG Quality Collection Definition
============================================================
  Example collection YAML for RAG quality gates:

  id: rag-quality-gate
  name: "RAG Quality Gate"
  ...

============================================================
Step 4: Comparing RAG Configurations
============================================================
  Re-running with modified data to simulate different chunk sizes.
  ...

============================================================
Step 5: Configuration Comparison
============================================================
  Metric                    Default     Small     Delta
  -----------------------------------------------------
  faithfulness               0.8234    0.7812   -0.0422
  answer_correctness         0.7891    0.7654   -0.0237
  context_precision          0.8456    0.8712   +0.0256
  context_recall             0.7623    0.6891   -0.0732
  -----------------------------------------------------
  Overall                    0.8051    0.7767   -0.0284

============================================================
Summary
============================================================
  The RagasEvalAdapter wraps RAGAS inside the EvalHub
  FrameworkAdapter interface, making it usable as a BYOF
  provider in collections, quality gates, and CI/CD pipelines.
  ...
```

## Key Takeaways

- RAGAS metrics quantify both retrieval quality (context precision, recall) and generation quality (faithfulness, answer correctness) in a RAG pipeline.
- The `RagasEvalAdapter` wraps RAGAS in EvalHub's `FrameworkAdapter` interface, making it a first-class provider that works with collections, quality gates, and CI/CD.
- A RAG Quality collection defines weighted thresholds for each RAGAS metric, providing automated pass/fail decisions for RAG pipeline deployments.
- Comparing configurations (chunk size, overlap, top-k) with RAGAS metrics turns RAG tuning from guesswork into data-driven decisions.
- The same BYOF pattern from L1-M4.1 scales to any evaluation framework -- RAGAS is just one example.

## Next Steps

Combine RAG evaluation with model benchmarks in a single EvalHub collection for full-stack quality gates. See L2-M2.4 (Agent and RAG Evaluation) for combining model, RAG, and agent evaluation into a comprehensive collection, and L2-M1.2 (CI/CD Integration) for automating these evaluations in deployment pipelines.
