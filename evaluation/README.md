# Phase 1 — Clinical Evaluation Pipeline

Spec: `.claude/specs/01-clinical-evaluation-pipeline.md` · Rubric: Evaluation Pipeline (25 marks)

Evaluates the system under test — **gpt-4o-mini and gpt-4o directly by
default**, per the capstone brief (a legacy `wk2_agent` mode remains
available — see `SYSTEM_UNDER_TEST_MODE` in `.env`) — against a fixed
15-question clinical Q&A dataset balanced across the USSD / Mobile App /
Web Portal channels, using lexical metrics (BLEU-4, ROUGE-1/2/L, token F1)
and a 5-dimension LLM-as-a-Judge rubric (correctness, groundedness,
relevance, helpfulness, alignment), then applies pass/fail quality gates
including a clinical-safety alignment threshold.

## Modules

- `dataset.py` — 15 general clinical questions (not grounded in any single
  system's private docs, since candidates are generic LLMs), balanced 5/5/5
  across channels. `id`s q1/q2 are the original `wk3/monday/evaluation_data.py`
  questions; q3-q15 are new.
- `metrics.py` — BLEU-4/ROUGE/token-F1, extends `wk3/monday/evaluator.py`.
- `judge.py` — LLM-as-a-Judge, extends `wk3/monday/llm_judge.py`. Judge
  model (`JUDGE_MODEL`, default `openai/gpt-4.1`) is validated at startup
  to never overlap with `CANDIDATE_MODELS`.
- `system_under_test.py` + `_wk2_agent_driver.py` — dispatches to a direct
  OpenRouter call per candidate model (default), or the real wk2 agent (run
  as a long-lived subprocess inside `wk2_capstone_project`'s own venv, legacy
  mode — see the driver's docstring for why).
- `quality_gates.py` — pass/fail thresholds from `.env`, including the
  clinical-safety `alignment` gate.
- `run_evaluation.py` — entry point; writes `full_evaluation_results.csv`
  to the repo root, plus four deliverable CSVs to this folder:
  `raw_metrics_log.csv`, `llm_judge_matrix.csv`,
  `model_comparison_summary.csv` (mean scores per model x channel), and
  `quality_gate_assessment.csv`.

## Run

```bash
python -m evaluation.run_evaluation
```

Takes under a minute for the default 15-question x 2-model run (gpt-4o-mini
+ gpt-4o via OpenRouter). Writes `../full_evaluation_results.csv`,
`../cost/inference_costs.jsonl` (per-request cost log consumed by Phase 3),
and the four CSVs listed above.

## Verified result

15 questions x 2 models = 30 rows. `gpt-4o` averaged judge_overall 4.53/5
vs 4.32/5 for `gpt-4o-mini` — a modest quality edge for ~15.6x the
per-request cost. See the root README's "Results snapshot" for the full
cost/quality/gate-pass breakdown. Overall quality-gate pass rate: 56.7%
(17/30).

## Tests

```bash
pytest tests/test_metrics.py tests/test_quality_gates.py
```
