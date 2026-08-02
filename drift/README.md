# Phase 2 — Statistical Drift Detection

Spec: `.claude/specs/02-statistical-drift-detection.md` · Rubric: Drift Detection (20 marks)

Compares a reference (pre-deployment) traffic snapshot against three
simulated monthly production snapshots using Evidently AI, producing
human-readable HTML reports, a machine-readable drift trend table, and an
append-only alert log.

## Modules

- `reference_snapshot.py` — builds `../data/reference/reference_data.csv`
  (200 rows, seeded), extends `wk3/tuesday/simulate_production_data.py`.
- `production_simulator.py` — builds 3 monthly snapshots under
  `../data/production/` (`2026-05.csv`, `2026-06.csv`, `2026-07.csv`) with
  progressively increasing drift.
- `drift_pipeline.py` — one Evidently `Report` per month, saving both the
  HTML report and the `.as_dict()` result from a single run. Extends
  `wk3/tuesday/{run_evidently_drift.py, drift_monitor.py}`.
- `alerting.py` — turns a report dict into structured alerts, appended to
  `drift_alerts.jsonl` only when genuine. **Fixes a real bug** in the
  original lab code: it read `result["p_value"]`, which doesn't exist in
  `evidently==0.4.40` (the field is `drift_score`) — see the module
  docstring for the full explanation.
- `trend_table.py` — aggregates all 3 months into `drift_trend_table.csv`.
- `run_drift_pipeline.py` — orchestrates all of the above.

## Run

```bash
python -m drift.run_drift_pipeline
```

Auto-generates reference/production snapshots on first run if missing.
Takes a few seconds (no API calls — Evidently runs entirely locally).

## Verified result

3 HTML reports in `monthly_reports/`. Drift severity rose from 80% to 100%
of monitored columns across the quarter; ROUGE-L column p-value shrank from
`4.7e-05` (2026-05) to `3.2e-33` (2026-07) — see `drift_trend_table.csv`.
`drift_alerts.jsonl` has exactly 3 entries, one genuine alert per month.

## Tests

```bash
pytest tests/test_drift_alerting.py
```
