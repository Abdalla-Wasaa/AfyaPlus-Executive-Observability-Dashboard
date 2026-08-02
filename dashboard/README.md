# Phase 4 — FastAPI Executive Observability Dashboard

Spec: `.claude/specs/04-fastapi-observability-dashboard.md` · Rubric: Dashboard & Monitoring (20 marks)

A local FastAPI app reading the artifacts produced by Phases 1-3
(`full_evaluation_results.csv`, `drift/monthly_reports/` +
`drift_trend_table.csv` + `drift_alerts.jsonl`, `cost/*.csv` +
`savings_recommendation.json`) and rendering them as one executive view:
system health, quality matrix, drift status, budget utilization. Also
exposes `/metrics` for Prometheus scraping.

## Modules

- `data.py` — single source of truth for reading Phase 1-3 artifacts,
  shared by both the JSON API and the server-rendered page. Every function
  degrades to `{"available": False, "message": ...}` instead of raising
  when an upstream phase hasn't run yet.
- `routers/health.py` — `GET /health` (liveness) + `GET /metrics`
  (Prometheus exposition: request counters/histograms + 3 gauges for
  quality-gate pass rate, latest drift alert count, budget utilization).
- `routers/quality.py` — `GET /api/quality`.
- `routers/drift.py` — `GET /api/drift` + `GET /drift/reports/{filename}`
  (serves the actual HTML reports, with path-traversal protection).
- `routers/cost.py` — `GET /api/cost`.
- `templates/index.html` — the executive page, all 4 panels, light/dark
  aware, each panel degrading gracefully if its phase hasn't run.
- `monitoring/` — optional `docker-compose.yml` (dashboard + Prometheus +
  Grafana) + `prometheus.yml` + `alert_rules.yml` + Grafana provisioning
  and a dashboard JSON, adapted from `wk3/tuesday/docker-compose.yml`.
  Scrapes this app's `/metrics`. Not required to run the dashboard itself.

## Run

```bash
uvicorn dashboard.app:app --reload --port 8050
```

Then open `http://localhost:8050`. No Docker/Prometheus/Grafana required —
those remain optional additions (`/metrics` already exposes everything
such a stack would scrape).

### Optional: Prometheus + Grafana via Docker

```bash
cd dashboard/monitoring && docker compose up --build
```

**Validation status**: `docker compose config` confirms the compose file
+ env substitution resolve correctly, and every YAML/JSON file in this
folder parses cleanly. A full `docker compose up --build` was attempted
but not completed in the sandbox this was built in — its Docker build
network was heavily throttled (confirmed via an isolated
`docker run python:3.12-slim` pip-install test), making a full
`requirements.txt` install impractically slow there. Try it on a normal
connection; if it's slow for you too, that's a real signal worth
investigating, not expected behavior.

## Verified

Ran live via `uvicorn`, checked every route with `curl`: `/`, `/health`,
`/api/quality`, `/api/drift`, `/api/cost`, `/metrics`, and
`/drift/reports/drift_report_2026-07.html` all return `200`, with a path
traversal attempt (`../../app.py`) correctly returning `404`.

## Tests

```bash
pytest tests/test_dashboard_data.py
```
