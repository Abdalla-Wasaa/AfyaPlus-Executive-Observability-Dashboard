# Phase 1 — Clinical Evaluation Pipeline

Spec: `.claude/specs/01-clinical-evaluation-pipeline.md` · Rubric: Evaluation Pipeline (25 marks)

Evaluates the system under test (the Week 2 AfyaPlus agent, or a direct
OpenRouter model — see `SYSTEM_UNDER_TEST_MODE` in `.env`) against a fixed
clinical Q&A dataset using lexical metrics (BLEU-4, ROUGE-1/2/L, token F1)
and an LLM-as-a-Judge rubric (correctness, groundedness, relevance,
helpfulness), then applies pass/fail quality gates.

Planned modules (not yet implemented — see the spec's task breakdown):

- `dataset.py` — the fixed clinical eval set (extends `wk3/monday/evaluation_data.py`)
- `metrics.py` — BLEU-4/ROUGE/token-F1 (extends `wk3/monday/evaluator.py`)
- `judge.py` — LLM-as-a-Judge (extends `wk3/monday/llm_judge.py`)
- `system_under_test.py` — dispatches to the wk2 agent or a direct LLM call
- `quality_gates.py` — pass/fail thresholds from `.env`, new for this capstone
- `run_evaluation.py` — entry point; writes `full_evaluation_results.csv` to the repo root

Run (once implemented): `python -m evaluation.run_evaluation`
