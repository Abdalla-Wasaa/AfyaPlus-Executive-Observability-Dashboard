import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dashboard.data import get_cost_status, get_drift_status, get_health_status, get_quality_matrix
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


def test_quality_matrix_degrades_gracefully_when_not_run(tmp_path):
    settings = _settings(tmp_path)
    result = get_quality_matrix(settings)
    assert result["available"] is False
    assert "run_evaluation" in result["message"]


def test_drift_status_degrades_gracefully_when_not_run(tmp_path):
    settings = _settings(tmp_path)
    result = get_drift_status(settings)
    assert result["available"] is False


def test_cost_status_degrades_gracefully_when_not_run(tmp_path):
    settings = _settings(tmp_path)
    result = get_cost_status(settings)
    assert result["available"] is False


def test_health_status_reports_all_phases_pending_on_fresh_repo(tmp_path):
    settings = _settings(tmp_path)
    result = get_health_status(settings)
    assert result["status"] == "ok"
    assert all(not phase["available"] for phase in result["phases"].values())


def test_quality_matrix_reads_real_csv(tmp_path):
    settings = _settings(tmp_path)
    settings.full_evaluation_results_csv.write_text(
        "question_id,category,system,model,question,hypothesis,bleu_4,rouge_1,rouge_2,rouge_l,"
        "token_f1,correctness,groundedness,relevance,helpfulness,judge_overall,reasoning,"
        "latency_ms,cost_usd,gate_pass,gate_reasons\n"
        "q1,ops,direct_llm,gpt-4o-mini,Q?,A.,0.1,0.5,0.3,0.5,0.5,4,4,4,4,4.0,ok,100,0.001,True,\n"
    )
    result = get_quality_matrix(settings)
    assert result["available"] is True
    assert result["total_rows"] == 1
    assert result["overall_gate_pass_rate"] == 1.0
