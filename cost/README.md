# Phase 3 — Token Cost & Efficiency Analysis

Spec: `.claude/specs/03-token-cost-efficiency-analysis.md` · Rubric: Cost Analysis (20 marks)

Tracks per-request token cost (fed by Phase 1's evaluation loop), projects
30-day spend, and quantifies savings available from model substitution —
cross-checked against Phase 1's quality gates before being recommended.

## Modules

- `pricing.py` — per-model pricing table, extends
  `wk3/tuesday/cost_model.py`. Raises `ValueError` on an unpriced model
  (never a silent $0). Ollama Cloud is an explicit `$0` flat-rate entry,
  not a missing one.
- `cost_tracker.py` — `CostTracker`/`InferenceCost`, extends
  `wk3/tuesday/cost_tracker.py`. Wired directly into
  `evaluation/run_evaluation.py`.
- `projection.py` (new) — 30-day spend projection from real logged
  averages, scaled by `ASSUMED_DAILY_REQUEST_VOLUME` (a documented
  assumption — see `.env.example`, no live production traffic exists yet).
- `savings_analysis.py` — extends `wk3/thursday/quality_cost_optimizer.py`
  + `prompt_cost_analysis.py`. Candidates are built from real Phase 1
  scores (`build_candidates_from_evaluation`), and
  `recommend_substitution()` never recommends a quality-gate-failing
  alternative — it explicitly flags when the *current* system itself
  fails its own requirements instead of a hollow "no alternative found."
- `run_cost_analysis.py` — entry point; writes all CSV outputs +
  `savings_recommendation.json`.

## Run

```bash
python -m cost.run_cost_analysis
```

Requires `../cost/inference_costs.jsonl` (produced by
`evaluation/run_evaluation.py`) and `../full_evaluation_results.csv` to
exist first. No API calls — pure analysis over already-logged data.

## Verified result

`wk2_agent` costs $0/request (Ollama Cloud flat-rate) but averages 7.6s
latency — above the 5s ceiling used here — so `savings_analysis.csv`
correctly reports "not a model-substitution problem, investigate latency"
rather than a hollow model-swap recommendation. See
`cost/savings_recommendation.json` for the exact text.

## Tests

```bash
pytest tests/test_cost_savings.py
```
