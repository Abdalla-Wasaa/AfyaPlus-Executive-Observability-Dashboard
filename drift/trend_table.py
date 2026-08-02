"""Phase 2 — aggregates 3 monthly Evidently runs into one drift trend table.

So a reviewer sees the drift trend across the quarter without opening all 3
HTML reports. One row per month: dataset-level verdict, per-column
drift_detected/p-value, and the alert count from `alerting.py`.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from drift.drift_pipeline import DRIFT_COLUMNS


def _first_dataset_drift_result(raw_report: dict) -> dict:
    for m in raw_report["metrics"]:
        if m.get("metric") == "DatasetDriftMetric":
            return m.get("result", {})
    return {}


def _column_results(raw_report: dict) -> dict[str, dict]:
    out = {}
    for m in raw_report["metrics"]:
        r = m.get("result", {})
        if m.get("metric") == "ColumnDriftMetric" and "column_name" in r:
            out[r["column_name"]] = r
    return out


def build_trend_row(month: str, raw_report: dict, alert_report: dict) -> dict:
    dataset = _first_dataset_drift_result(raw_report)
    columns = _column_results(raw_report)

    row = {
        "month": month,
        "dataset_drift_detected": dataset.get("dataset_drift"),
        "share_of_drifted_columns": dataset.get("share_of_drifted_columns"),
        "columns_checked": len(columns),
        "columns_drifted": sum(1 for c in columns.values() if c.get("drift_detected")),
        "alert_count": alert_report["alert_count"],
    }
    for col in DRIFT_COLUMNS:
        result = columns.get(col, {})
        row[f"{col}_drifted"] = result.get("drift_detected")
        row[f"{col}_p_value"] = result.get("drift_score")
    return row


def build_trend_table(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(rows).sort_values("month").reset_index(drop=True)


def save_trend_table(df: pd.DataFrame, output_path: str | Path = "drift/drift_trend_table.csv") -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    return output_path
