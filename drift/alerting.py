"""Phase 2 — turns an Evidently report dict into structured alerts.

Ported from `wk3/tuesday/drift_monitor.py`'s `run_drift_check`/`send_alert`.
Threshold is now `DRIFT_PVALUE_THRESHOLD` from `.env` instead of relying on
Evidently's own default test, and alerts are tagged with the month they
came from. `drift/drift_alerts.jsonl` is append-only and only grows when
`needs_action` is true — routine no-drift checks are not logged, so the
alert log stays a signal, not noise.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path


def extract_alerts(raw_report: dict, month: str, pvalue_threshold: float) -> dict:
    """Walk an Evidently `.as_dict()` result and flag columns that drifted.

    Uses Evidently's own `drift_detected` verdict per column (already
    computed from its chosen statistical test), cross-checked against
    `pvalue_threshold` when a p-value is available — belt-and-braces, since
    the two can occasionally disagree at the margin.

    NOTE on the field name: `wk3/tuesday/drift_monitor.py` reads
    `result["p_value"]`, which does not exist in evidently==0.4.40's
    `ColumnDriftMetric` result — that key is `drift_score` (confirmed via
    `stattest_name`, e.g. "K-S p_value" / "chi-square p_value": `drift_score`
    *is* the p-value for those tests). That's why the lab's own
    `drift_alerts.jsonl` shows `"p_value": null` on every logged alert. Fixed
    here rather than carried forward.
    """
    alerts = []
    for m in raw_report["metrics"]:
        r = m.get("result", {})
        if "column_name" not in r:
            continue  # dataset-level / preset summary metrics, not per-column
        p_value = r.get("drift_score")
        drifted = bool(r.get("drift_detected")) or (p_value is not None and p_value < pvalue_threshold)
        if drifted:
            alerts.append(
                {
                    "column": r.get("column_name"),
                    "stattest": r.get("stattest_name"),
                    "p_value": p_value,
                    "threshold": pvalue_threshold,
                }
            )

    return {
        "timestamp": datetime.now(UTC).isoformat(),
        "month": month,
        "drift_alerts": alerts,
        "alert_count": len(alerts),
        "needs_action": len(alerts) > 0,
    }


def send_alert(alert_report: dict, alert_log: str | Path) -> None:
    if not alert_report["needs_action"]:
        print(f"  [{alert_report['month']}] All metrics nominal — no alert logged.")
        return

    print(
        f"  [{alert_report['month']}] DRIFT ALERT — {alert_report['alert_count']} "
        f"column(s) affected:"
    )
    for a in alert_report["drift_alerts"]:
        p_val = a.get("p_value")
        p_str = f"p={p_val:.5f}" if p_val is not None else "p=None (test failed)"
        print(f"      {a['column']:15s}  {p_str}")

    alert_log = Path(alert_log)
    alert_log.parent.mkdir(parents=True, exist_ok=True)
    with open(alert_log, "a") as f:
        f.write(json.dumps(alert_report) + "\n")
