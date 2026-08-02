# Phase 1 — Clinical Evaluation Pipeline

Spec: `.claude/specs/01-clinical-evaluation-pipeline.md` · Rubric: Evaluation Pipeline (25 marks)

Evaluates the system under test (the Week 2 AfyaPlus agent, or a direct
OpenRouter model — see `SYSTEM_UNDER_TEST_MODE` in `.env`) against a fixed
clinical/operational Q&A dataset using lexical metrics (BLEU-4,
ROUGE-1/2/L, token F1) and an LLM-as-a-Judge rubric (correctness,
groundedness, relevance, helpfulness), then applies pass/fail quality
gates.

## Modules

- `dataset.py` — 12 questions grounded in `wk2_capstone_project`'s actual
  knowledge base + clinical math tools (not generic trivia), extends
  `wk3/monday/evaluation_data.py`.
- `metrics.py` — BLEU-4/ROUGE/token-F1, extends `wk3/monday/evaluator.py`.
- `judge.py` — LLM-as-a-Judge, extends `wk3/monday/llm_judge.py`. Judge
  model (`JUDGE_MODEL`) is validated at startup to never overlap with
  `CANDIDATE_MODELS`.
- `system_under_test.py` + `_wk2_agent_driver.py` — dispatches to the real
  wk2 agent (run as a long-lived subprocess inside
  `wk2_capstone_project`'s own venv — see the driver's docstring for why)
  or a direct OpenRouter call.
- `quality_gates.py` — pass/fail thresholds from `.env`.
- `run_evaluation.py` — entry point; writes `full_evaluation_results.csv`
  to the repo root.

## Run

```bash
python -m evaluation.run_evaluation
```

Takes roughly 3-5 minutes for the default 12-question x 2-system run
(`wk2_agent` build is ~20-30s one-time, plus ~5-10s per query for its
120b-cloud tool-calling loop). Writes `../full_evaluation_results.csv` and
`../cost/inference_costs.jsonl` (per-request cost log consumed by Phase 3).

## Verified result

12 questions x 2 systems = 24 rows. `wk2_agent` averaged judge_overall
4.50/5 vs 3.14/5 for `direct_llm` (`openai/gpt-4o-mini`) — see the root
README's "Results snapshot" for specifics. Overall quality-gate pass rate:
45.8% (11/24).

## Tests

```bash
pytest tests/test_metrics.py tests/test_quality_gates.py
```
