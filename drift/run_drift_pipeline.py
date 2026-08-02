"""Phase 2 entry point — refs GitHub issue #2.

Orchestrates the full drift pipeline for all 3 configured months:
ensures reference/production snapshots exist, runs an Evidently report per
month (HTML + machine-readable dict), extracts alerts, appends genuine
alerts to the append-only log, and writes one aggregated drift trend table.

Run: `python -m drift.run_drift_pipeline`
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from tabulate import tabulate

from drift.alerting import extract_alerts, send_alert
from drift.drift_pipeline import run_monthly_drift_report
from drift.production_simulator import MONTH_PROFILES
from drift.production_simulator import main as build_production_snapshots
from drift.reference_snapshot import main as build_reference_snapshot
from drift.trend_table import build_trend_row, build_trend_table, save_trend_table
from shared.config import get_settings


def run_drift_pipeline() -> pd.DataFrame:
    settings = get_settings()

    if not settings.drift_reference_data.exists():
        build_reference_snapshot(settings.drift_reference_data)
    reference_df = pd.read_csv(settings.drift_reference_data)

    production_dir = settings.drift_production_data.parent
    if not any(production_dir.glob("*.csv")):
        build_production_snapshots(production_dir)

    trend_rows = []
    for profile in MONTH_PROFILES:
        month = profile.month
        snapshot_path = production_dir / f"{month}.csv"
        if not snapshot_path.exists():
            print(f"  [WARN] {snapshot_path} missing, skipping {month}", file=sys.stderr)
            continue

        current_df = pd.read_csv(snapshot_path)
        print(f"Running drift report for {month} ({len(current_df)} production rows)...")
        html_path, raw_report = run_monthly_drift_report(
            reference_df, current_df, month, settings.drift_monthly_report_dir
        )
        print(f"  -> {html_path}")

        alert_report = extract_alerts(raw_report, month, settings.drift_pvalue_threshold)
        send_alert(alert_report, settings.drift_alert_log)

        trend_rows.append(build_trend_row(month, raw_report, alert_report))

    trend_df = build_trend_table(trend_rows)
    trend_path = save_trend_table(trend_df, settings.drift_monthly_report_dir.parent / "drift_trend_table.csv")
    print(f"\nWrote drift trend table to {trend_path}")
    print(
        tabulate(
            trend_df[["month", "dataset_drift_detected", "columns_drifted", "columns_checked", "alert_count"]],
            headers="keys",
            tablefmt="grid",
            showindex=False,
        )
    )
    return trend_df


if __name__ == "__main__":
    run_drift_pipeline()
