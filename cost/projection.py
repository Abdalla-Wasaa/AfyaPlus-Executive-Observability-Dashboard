"""Phase 3 — 30-day cost projection from logged inference costs.

New for this capstone (no equivalent in the wk3 labs). Reads the
`InferenceCost` records `evaluation/run_evaluation.py` already logs via
`CostTracker`, computes a real average cost-per-request per model from
that data, and scales it by `ASSUMED_DAILY_REQUEST_VOLUME` (a documented
assumption — AfyaPlus has no live production deployment yet, so there's no
real traffic volume to read) to project spend over `COST_PROJECTION_DAYS`.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from shared.config import Settings


def load_cost_log(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if not path.exists() or path.stat().st_size == 0:
        return pd.DataFrame(
            columns=[
                "request_id", "timestamp", "model", "feature", "prompt_tokens",
                "completion_tokens", "total_tokens", "cost_usd", "cost_ksh",
                "latency_ms", "success",
            ]
        )
    records = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return pd.DataFrame(records)


def per_model_averages(cost_log: pd.DataFrame) -> pd.DataFrame:
    """Real, logged average cost/tokens/latency per model — the basis for
    every projected number below (never a guessed per-model rate)."""
    if cost_log.empty:
        return pd.DataFrame(
            columns=["model", "requests_logged", "avg_cost_usd", "avg_prompt_tokens", "avg_completion_tokens", "avg_latency_ms"]
        )
    grouped = cost_log.groupby("model").agg(
        requests_logged=("request_id", "count"),
        avg_cost_usd=("cost_usd", "mean"),
        avg_prompt_tokens=("prompt_tokens", "mean"),
        avg_completion_tokens=("completion_tokens", "mean"),
        avg_latency_ms=("latency_ms", "mean"),
    )
    return grouped.reset_index()


def project_thirty_day_spend(cost_log: pd.DataFrame, settings: Settings) -> pd.DataFrame:
    """Per-model projected spend over `settings.cost_projection_days`,
    assuming traffic splits evenly across the models actually observed in
    the log (a documented simplification — with only one production
    system, this collapses to "the observed model gets 100% of volume")."""
    averages = per_model_averages(cost_log)
    if averages.empty:
        return averages.assign(
            projected_requests=[], projected_cost_usd=[], projected_cost_ksh=[],
            budget_utilization_pct=[],
        )

    models_observed = len(averages)
    volume_share = settings.assumed_daily_request_volume / models_observed
    days = settings.cost_projection_days
    total_budget = settings.daily_budget_limit_usd * days

    averages["projected_requests"] = round(volume_share * days)
    averages["projected_cost_usd"] = (averages["avg_cost_usd"] * volume_share * days).round(4)
    averages["projected_cost_ksh"] = (averages["projected_cost_usd"] * settings.usd_to_ksh).round(2)
    averages["budget_utilization_pct"] = (
        averages["projected_cost_usd"] / total_budget * 100 if total_budget else 0.0
    ).round(2)
    return averages


def save_projection(df: pd.DataFrame, output_path: str | Path) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    return output_path
