import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from drift.alerting import extract_alerts


def _fake_report(column_results: dict[str, dict]) -> dict:
    metrics = [{"metric": "DatasetDriftMetric", "result": {"dataset_drift": True}}]
    for column, result in column_results.items():
        metrics.append({"metric": "ColumnDriftMetric", "result": {"column_name": column, **result}})
    return {"metrics": metrics}


def test_no_drift_produces_no_alerts():
    report = _fake_report(
        {"rouge_l": {"drift_detected": False, "drift_score": 0.8, "stattest_name": "K-S p_value"}}
    )
    result = extract_alerts(report, "2026-05", pvalue_threshold=0.05)
    assert result["needs_action"] is False
    assert result["alert_count"] == 0


def test_drift_detected_flag_produces_alert_even_without_low_pvalue():
    report = _fake_report(
        {"latency_ms": {"drift_detected": True, "drift_score": None, "stattest_name": "psi"}}
    )
    result = extract_alerts(report, "2026-06", pvalue_threshold=0.05)
    assert result["needs_action"] is True
    assert result["drift_alerts"][0]["column"] == "latency_ms"
    assert result["drift_alerts"][0]["p_value"] is None


def test_low_pvalue_below_threshold_flags_even_if_drift_detected_false():
    report = _fake_report(
        {"token_count": {"drift_detected": False, "drift_score": 0.001, "stattest_name": "K-S p_value"}}
    )
    result = extract_alerts(report, "2026-07", pvalue_threshold=0.05)
    assert result["needs_action"] is True


def test_dataset_level_metrics_are_not_mistaken_for_columns():
    report = _fake_report({})
    result = extract_alerts(report, "2026-05", pvalue_threshold=0.05)
    assert result["alert_count"] == 0
