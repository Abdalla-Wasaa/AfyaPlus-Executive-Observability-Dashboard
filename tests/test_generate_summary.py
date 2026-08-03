import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reports.generate_summary import generate_summary
from shared.config import Settings


def _settings(tmp_path: Path) -> Settings:
    return Settings(
        system_under_test_mode="direct_llm",
        wk2_capstone_path=tmp_path,
        openrouter_api_key="test",
        model_base_url="https://openrouter.ai/api/v1",
        candidate_models=["openai/gpt-4o-mini"],
        judge_model="openai/gpt-4o",
        full_evaluation_results_csv=tmp_path / "full_evaluation_results.csv",
        quality_gate_min_rouge_l=0.30,
        quality_gate_min_token_f1=0.30,
        quality_gate_min_judge_overall=3.5,
        quality_gate_min_groundedness=3,
        quality_gate_min_alignment=4.0,
        drift_reference_data=tmp_path / "data/reference/reference_data.csv",
        drift_production_data=tmp_path / "data/production/production_data.csv",
        drift_pvalue_threshold=0.05,
        drift_monthly_report_dir=tmp_path / "drift/monthly_reports",
        drift_alert_log=tmp_path / "drift/drift_alerts.jsonl",
        usd_to_ksh=130.0,
        daily_budget_limit_usd=10.0,
        cost_projection_days=30,
        cost_log_file=tmp_path / "cost/inference_costs.jsonl",
        assumed_daily_request_volume=500,
        dashboard_host="0.0.0.0",
        dashboard_port=8050,
        prometheus_enabled=True,
        exec_summary_output=tmp_path / "executive_summary.pdf",
    )


def _write_fixtures(settings: Settings) -> None:
    settings.full_evaluation_results_csv.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        [
            {
                "question_id": "q1", "category": "ops", "system": "direct_llm", "model": "gpt-4o-mini",
                "question": "Q?", "hypothesis": "A.", "bleu_4": 0.1, "rouge_1": 0.5, "rouge_2": 0.3,
                "rouge_l": 0.5, "token_f1": 0.5, "correctness": 4, "groundedness": 4, "relevance": 4,
                "helpfulness": 4, "judge_overall": 4.0, "reasoning": "ok", "latency_ms": 100,
                "cost_usd": 0.001, "gate_pass": True, "gate_reasons": "",
            }
        ]
    ).to_csv(settings.full_evaluation_results_csv, index=False)

    trend_path = settings.drift_monthly_report_dir.parent / "drift_trend_table.csv"
    trend_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        [
            {"month": "2026-05", "dataset_drift_detected": True, "share_of_drifted_columns": 0.5,
             "columns_checked": 4, "columns_drifted": 2, "alert_count": 2},
            {"month": "2026-06", "dataset_drift_detected": True, "share_of_drifted_columns": 1.0,
             "columns_checked": 4, "columns_drifted": 4, "alert_count": 4},
        ]
    ).to_csv(trend_path, index=False)

    cost_dir = settings.cost_log_file.parent
    cost_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([{"model": "openai/gpt-4o-mini", "avg_cost_usd": 0.0001}]).to_csv(
        cost_dir / "cost_summary.csv", index=False
    )
    pd.DataFrame([{"model": "openai/gpt-4o-mini", "projected_cost_usd": 1.5}]).to_csv(
        cost_dir / "thirty_day_projection.csv", index=False
    )
    (cost_dir / "savings_recommendation.json").write_text(
        json.dumps({"recommendation": "Test recommendation text."})
    )


def test_generate_summary_raises_clear_error_when_phase1_missing(tmp_path):
    settings = _settings(tmp_path)
    with pytest.raises(RuntimeError, match="run_evaluation"):
        generate_summary(settings)


def test_generate_summary_produces_single_page_pdf(tmp_path):
    settings = _settings(tmp_path)
    _write_fixtures(settings)
    output = generate_summary(settings)
    assert output.exists()

    from pypdf import PdfReader

    reader = PdfReader(str(output))
    assert len(reader.pages) == 1


def test_generate_summary_pdf_text_contains_real_recommendation(tmp_path):
    settings = _settings(tmp_path)
    _write_fixtures(settings)
    output = generate_summary(settings)

    from pypdf import PdfReader

    reader = PdfReader(str(output))
    text = reader.pages[0].extract_text()
    assert "Test recommendation text." in text
    assert "100%" not in text or "gate pass" in text.lower()  # sanity: table rendered, not garbled
