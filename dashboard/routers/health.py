"""`/health` (liveness) and `/metrics` (Prometheus exposition).

Reuses the Counter/Histogram pattern from
`wk3/tuesday/instrumented_llm_app.py`, plus three Gauges derived from the
Phase 1-3 artifacts so drift/quality/budget status show up in the same
scrape a real Prometheus + Grafana stack would consume — the
`dashboard/monitoring/` compose stack (optional, not required to run this
dashboard) points at exactly this endpoint.
"""

from __future__ import annotations

from fastapi import APIRouter, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

from dashboard.data import get_cost_status, get_drift_status, get_health_status, get_quality_matrix
from shared.config import get_settings

router = APIRouter()

REQUEST_COUNT = Counter("dashboard_requests_total", "Total dashboard HTTP requests", ["endpoint"])
LATENCY = Histogram("dashboard_response_latency_seconds", "Dashboard response latency", ["endpoint"])

QUALITY_GATE_PASS_RATE = Gauge(
    "afyaplus_quality_gate_pass_rate", "Phase 1 overall quality-gate pass rate (0-1)"
)
DRIFT_ALERT_COUNT = Gauge(
    "afyaplus_drift_alert_count_latest_month", "Phase 2 drift alert count for the most recent month"
)
BUDGET_UTILIZATION_PCT = Gauge(
    "afyaplus_budget_utilization_pct", "Phase 3 projected budget utilization, percent"
)


@router.get("/health")
async def health():
    settings = get_settings()
    return get_health_status(settings)


@router.get("/metrics")
async def metrics():
    settings = get_settings()

    quality = get_quality_matrix(settings)
    if quality.get("available"):
        QUALITY_GATE_PASS_RATE.set(quality["overall_gate_pass_rate"])

    drift = get_drift_status(settings)
    if drift.get("available") and drift["trend"]:
        DRIFT_ALERT_COUNT.set(drift["trend"][-1].get("alert_count", 0))

    cost = get_cost_status(settings)
    if cost.get("available"):
        BUDGET_UTILIZATION_PCT.set(cost["budget_utilization_pct"])

    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
