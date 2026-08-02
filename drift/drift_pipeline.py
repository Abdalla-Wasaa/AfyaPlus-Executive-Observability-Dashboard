"""Phase 2 — runs one Evidently drift Report per monthly snapshot.

Extends `wk3/tuesday/{run_evidently_drift.py, drift_monitor.py}`: same
`Report(metrics=[...])` construction, but parameterized per month and
returning both the saved HTML path and the `.as_dict()` machine-readable
result from a single report run (the lab scripts ran two separate reports
for this; one is enough when both consumers — a human opening the HTML and
`trend_table.py` reading the dict — can share the same run).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from evidently.metric_preset import DataDriftPreset
from evidently.metrics import ColumnDriftMetric, DatasetDriftMetric
from evidently.report import Report

DRIFT_COLUMNS = ["input_length", "rouge_l", "latency_ms", "token_count"]


def _drop_constant_columns(df: pd.DataFrame, columns: list[str]) -> list[str]:
    """Evidently's statistical tests can't run on a column with zero variance
    (divide-by-zero) — this is why `p_value` sometimes came back `None`
    ("test failed") in the wk3/tuesday lab script. Drop those up front."""
    return [c for c in columns if c in df.columns and df[c].nunique() > 1]


def run_monthly_drift_report(
    reference: pd.DataFrame, current: pd.DataFrame, month: str, output_dir: Path
) -> tuple[Path, dict]:
    usable_columns = _drop_constant_columns(reference, DRIFT_COLUMNS)
    dropped = set(DRIFT_COLUMNS) - set(usable_columns)
    if dropped:
        print(f"  [{month}] dropping constant-value columns before drift test: {sorted(dropped)}")

    metrics = [DatasetDriftMetric(), DataDriftPreset()] + [
        ColumnDriftMetric(c) for c in usable_columns
    ]
    report = Report(metrics=metrics)
    report.run(reference_data=reference, current_data=current)

    output_dir.mkdir(parents=True, exist_ok=True)
    html_path = output_dir / f"drift_report_{month}.html"
    report.save_html(str(html_path))

    return html_path, report.as_dict()


if __name__ == "__main__":
    import sys

    ref = pd.read_csv("data/reference/reference_data.csv")
    cur = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "data/production/2026-05.csv")
    month = sys.argv[2] if len(sys.argv) > 2 else "2026-05"
    path, raw = run_monthly_drift_report(ref, cur, month, Path("drift/monthly_reports"))
    print(f"Saved {path}")
