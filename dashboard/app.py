"""Phase 4 — FastAPI Executive Observability Dashboard app factory.

Combines system health, quality matrix, drift status, and budget
utilization into one page, reading Phase 1-3 artifacts fresh per request
(see `dashboard/data.py`) — no mock data anywhere in this module.

Run: `uvicorn dashboard.app:app --reload --port 8050`
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates

from dashboard.data import get_cost_status, get_drift_status, get_health_status, get_quality_matrix
from dashboard.routers import cost, drift, health, quality
from dashboard.routers.health import LATENCY, REQUEST_COUNT
from shared.config import get_settings

app = FastAPI(title="AfyaPlus Executive Observability Dashboard")

templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

app.include_router(health.router)
app.include_router(quality.router)
app.include_router(drift.router)
app.include_router(cost.router)


@app.middleware("http")
async def track_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    elapsed = time.time() - start
    endpoint = request.url.path
    REQUEST_COUNT.labels(endpoint=endpoint).inc()
    LATENCY.labels(endpoint=endpoint).observe(elapsed)
    return response


@app.get("/")
async def executive_dashboard(request: Request):
    settings = get_settings()
    context = {
        "settings": settings,
        "health": get_health_status(settings),
        "quality": get_quality_matrix(settings),
        "drift": get_drift_status(settings),
        "cost": get_cost_status(settings),
    }
    return templates.TemplateResponse(request, "index.html", context)
