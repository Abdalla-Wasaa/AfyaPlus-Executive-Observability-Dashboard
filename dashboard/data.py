"""Reads Phase 1-3 artifacts fresh per call — no caching, no data baked in
at import time, since the underlying CSVs/JSON change whenever a phase
script is re-run. Every function returns `{"available": False, "message": ...}`
instead of raising when its upstream artifact doesn't exist yet, so a
dashboard route never 500s just because an earlier phase hasn't run.
"""

from __future__ import annotations

import json
from datetime import datetime, UTC
from pathlib import Path

import pandas as pd

from shared.config import Settings


def _not_available(message: str) -> dict:
    return {"available": False, "message": message}


def _mtime_iso(path: Path) -> str:
    return datetime.fromtimestamp(path.stat().st_mtime, tz=UTC).isoformat()


def get_health_status(settings: Settings) -> dict:
    artifacts = {
        "evaluation": settings.full_evaluation_results_csv,
        "drift": settings.drift_monthly_report_dir.parent / "drift_trend_table.csv",
        "cost": settings.cost_log_file.parent / "cost_summary.csv",
    }
    phases = {}
    for name, path in artifacts.items():
        phases[name] = (
            {"available": True, "last_updated": _mtime_iso(path)}
            if path.exists()
            else {"available": False, "message": f"{path} not found — phase not yet run."}
        )
    return {
        "status": "ok",
        "system_under_test_mode": settings.system_under_test_mode,
        "phases": phases,
    }


def get_quality_matrix(settings: Settings) -> dict:
    path = settings.full_evaluation_results_csv
    if not path.exists():
        return _not_available(
            "Phase 1 has not been run yet. Run `python -m evaluation.run_evaluation`."
        )
    df = pd.read_csv(path)
    metric_cols = [
        "bleu_4", "rouge_l", "token_f1", "correctness", "groundedness",
        "relevance", "helpfulness", "judge_overall",
    ]
    by_system = (
        df.groupby(["system", "model"])
        .agg({**{c: "mean" for c in metric_cols}, "gate_pass": "mean", "question_id": "count"})
        .rename(columns={"gate_pass": "gate_pass_rate", "question_id": "questions_evaluated"})
        .round(4)
        .reset_index()
    )
    return {
        "available": True,
        "last_updated": _mtime_iso(path),
        "total_rows": len(df),
        "overall_gate_pass_rate": round(df["gate_pass"].mean(), 4),
        "by_system_model": by_system.to_dict(orient="records"),
    }


def get_drift_status(settings: Settings) -> dict:
    trend_path = settings.drift_monthly_report_dir.parent / "drift_trend_table.csv"
    if not trend_path.exists():
        return _not_available(
            "Phase 2 has not been run yet. Run `python -m drift.run_drift_pipeline`."
        )
    trend_df = pd.read_csv(trend_path)

    alerts = []
    if settings.drift_alert_log.exists():
        lines = settings.drift_alert_log.read_text().splitlines()
        for line in lines[-10:]:
            if line.strip():
                alerts.append(json.loads(line))

    reports = sorted(settings.drift_monthly_report_dir.glob("drift_report_*.html"))

    return {
        "available": True,
        "last_updated": _mtime_iso(trend_path),
        "trend": trend_df.to_dict(orient="records"),
        "recent_alerts": list(reversed(alerts)),
        "monthly_reports": [r.name for r in reports],
    }


def get_cost_status(settings: Settings) -> dict:
    cost_dir = settings.cost_log_file.parent
    summary_path = cost_dir / "cost_summary.csv"
    if not summary_path.exists():
        return _not_available(
            "Phase 3 has not been run yet. Run `python -m cost.run_cost_analysis`."
        )

    summary_df = pd.read_csv(summary_path)
    projection_path = cost_dir / "thirty_day_projection.csv"
    projection_df = pd.read_csv(projection_path) if projection_path.exists() else pd.DataFrame()

    recommendation_path = cost_dir / "savings_recommendation.json"
    recommendation = (
        json.loads(recommendation_path.read_text()) if recommendation_path.exists() else None
    )

    total_projected = (
        round(projection_df["projected_cost_usd"].sum(), 4) if not projection_df.empty else 0.0
    )
    total_budget = settings.daily_budget_limit_usd * settings.cost_projection_days
    budget_utilization_pct = round(total_projected / total_budget * 100, 2) if total_budget else 0.0

    return {
        "available": True,
        "last_updated": _mtime_iso(summary_path),
        "per_model_summary": summary_df.to_dict(orient="records"),
        "thirty_day_projection": projection_df.to_dict(orient="records"),
        "total_projected_cost_usd": total_projected,
        "daily_budget_limit_usd": settings.daily_budget_limit_usd,
        "projection_days": settings.cost_projection_days,
        "budget_utilization_pct": budget_utilization_pct,
        "savings_recommendation": recommendation,
    }
