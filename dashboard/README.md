# Phase 4 — FastAPI Executive Observability Dashboard

Spec: `.claude/specs/04-fastapi-observability-dashboard.md` · Rubric: Dashboard & Monitoring (20 marks)

A local FastAPI app that reads the artifacts produced by Phases 1-3
(`full_evaluation_results.csv`, `drift/monthly_reports/`,
`drift/drift_alerts.jsonl`, `cost/*.csv`) and renders them as one executive
view: system health, quality matrix, drift status, budget utilization. Also
exposes `/metrics` for Prometheus scraping, reusing the instrumentation
pattern from `wk3/tuesday/instrumented_llm_app.py`.

Planned modules (not yet implemented — see the spec's task breakdown):

- `app.py` — FastAPI app factory + startup artifact loading
- `routers/health.py` — `/health`, `/metrics` (Prometheus)
- `routers/quality.py` — reads `full_evaluation_results.csv`, quality gate status
- `routers/drift.py` — reads `drift/` outputs, drift trend + alert feed
- `routers/cost.py` — reads `cost/` outputs, budget utilization + 30-day projection
- `templates/` — Jinja2 dashboard pages
- `monitoring/` — optional `docker-compose.yml` + `prometheus.yml` +
  `alert_rules.yml` for the Prometheus/Grafana stack (extends
  `wk3/tuesday/docker-compose.yml` etc.) — not required to run the dashboard
  itself, which works standalone via `uvicorn`.

Run (once implemented): `uvicorn dashboard.app:app --reload --port 8050`
