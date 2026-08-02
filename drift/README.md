# Phase 2 — Statistical Drift Detection

Spec: `.claude/specs/02-statistical-drift-detection.md` · Rubric: Drift Detection (20 marks)

Compares reference (pre-deployment) traffic against simulated production
traffic across three monthly snapshots using Evidently AI, producing
human-readable HTML reports, a machine-readable drift trend table, and an
append-only alert log.

Planned modules (not yet implemented — see the spec's task breakdown):

- `reference_snapshot.py` — builds `data/reference/reference_data.csv`
- `production_simulator.py` — builds three monthly production snapshots
  (extends `wk3/tuesday/simulate_production_data.py`)
- `drift_pipeline.py` — Evidently `Report` runs, HTML + `.as_dict()` outputs
  (extends `wk3/tuesday/run_evidently_drift.py` + `drift_monitor.py`)
- `trend_table.py` — aggregates the 3 monthly runs into one drift trend table
- `run_drift_pipeline.py` — entry point; writes `monthly_reports/*.html` and
  appends to `drift_alerts.jsonl`

Run (once implemented): `python -m drift.run_drift_pipeline --month 2026-06`
