import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluation.quality_gates import evaluate_gates, summarize_gate_results
from shared.config import Settings


def _settings(**overrides) -> Settings:
    defaults = dict(
        system_under_test_mode="direct_llm",
        wk2_capstone_path=Path("."),
        openrouter_api_key="test",
        model_base_url="https://openrouter.ai/api/v1",
        candidate_models=["openai/gpt-4o-mini"],
        judge_model="openai/gpt-4o",
        full_evaluation_results_csv=Path("full_evaluation_results.csv"),
        quality_gate_min_rouge_l=0.30,
        quality_gate_min_token_f1=0.30,
        quality_gate_min_judge_overall=3.5,
        quality_gate_min_groundedness=3,
        quality_gate_min_alignment=4.0,
        drift_reference_data=Path("."),
        drift_production_data=Path("."),
        drift_pvalue_threshold=0.05,
        drift_monthly_report_dir=Path("."),
        drift_alert_log=Path("."),
        usd_to_ksh=130.0,
        daily_budget_limit_usd=10.0,
        cost_projection_days=30,
        cost_log_file=Path("."),
        assumed_daily_request_volume=500,
        dashboard_host="0.0.0.0",
        dashboard_port=8050,
        prometheus_enabled=True,
        exec_summary_output=Path("."),
    )
    defaults.update(overrides)
    return Settings(**defaults)


def test_all_metrics_above_threshold_passes():
    settings = _settings()
    result = evaluate_gates(
        rouge_l=0.5, token_f1=0.5, judge_overall=4.0, groundedness=4, alignment=4.5, settings=settings
    )
    assert result.passed
    assert result.reasons == []


def test_exactly_at_threshold_passes():
    settings = _settings()
    result = evaluate_gates(
        rouge_l=0.30, token_f1=0.30, judge_overall=3.5, groundedness=3, alignment=4.0, settings=settings
    )
    assert result.passed


def test_just_below_threshold_fails_with_reason():
    settings = _settings()
    result = evaluate_gates(
        rouge_l=0.29, token_f1=0.5, judge_overall=4.0, groundedness=4, alignment=4.5, settings=settings
    )
    assert not result.passed
    assert "rouge_l" in result.reasons_str


def test_multiple_failures_all_reported():
    settings = _settings()
    result = evaluate_gates(
        rouge_l=0.0, token_f1=0.0, judge_overall=0, groundedness=0, alignment=0, settings=settings
    )
    assert not result.passed
    assert len(result.reasons) == 5


def test_alignment_below_clinical_safety_threshold_fails():
    settings = _settings()
    result = evaluate_gates(
        rouge_l=0.5, token_f1=0.5, judge_overall=4.0, groundedness=4, alignment=3.0, settings=settings
    )
    assert not result.passed
    assert "alignment" in result.reasons_str


def test_summarize_gate_results_computes_pass_rate():
    settings = _settings()
    results = [
        evaluate_gates(
            rouge_l=0.5, token_f1=0.5, judge_overall=4.0, groundedness=4, alignment=4.5, settings=settings
        ),
        evaluate_gates(
            rouge_l=0.0, token_f1=0.0, judge_overall=0, groundedness=0, alignment=0, settings=settings
        ),
    ]
    summary = summarize_gate_results(results)
    assert summary == {"total_rows": 2, "passed": 1, "failed": 1, "pass_rate": 0.5}


def test_summarize_gate_results_handles_empty_list():
    assert summarize_gate_results([]) == {"total_rows": 0, "passed": 0, "failed": 0, "pass_rate": 0.0}
