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
  `alert_rules.yml` + Grafana provisioning/dashboard JSON for a real
  Prometheus/Grafana stack (extends `wk3/tuesday/docker-compose.yml`
  etc.), scraping this app's `/metrics`. Not required to run the dashboard
  itself, which works standalone via `uvicorn`. Run with
  `cd dashboard/monitoring && docker compose up --build`.
  **Validation status**: `docker compose config` confirms the compose file
  + env substitution resolve correctly, and every YAML/JSON file in this
  folder parses cleanly. A full `docker compose up --build` was attempted
  but not completed in the sandbox this was built in — its Docker build
  network was heavily throttled (single-digit-to-low-hundreds KB/s per
  package, confirmed via a minimal `docker run python:3.12-slim` test),
  making a full `requirements.txt` install impractically slow there. Try
  it on a normal connection; if it's slow for you too, that's a real
  signal worth investigating, not expected behavior.

Run: `uvicorn dashboard.app:app --reload --port 8050`
