import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cost.savings_analysis import (
    ModelCandidate,
    TaskRequirements,
    evaluate_candidates,
    recommend_substitution,
)

REQ = TaskRequirements(
    task_name="test",
    min_quality_score=3.5,
    max_groundedness_gap=2.0,
    max_latency_ms=5000.0,
    max_cost_per_1k_req=1.0,
    daily_volume=500,
)


def test_eligible_candidate_flagged_true():
    candidates = [
        ModelCandidate("sys_a", "model_a", quality_score=4.5, groundedness=4.5, cost_per_1k_req=0.5, avg_latency_ms=1000, gate_pass_rate=0.9)
    ]
    df = evaluate_candidates(candidates, REQ, projection_days=30)
    assert df.iloc[0]["eligible"] == True  # noqa: E712


def test_ineligible_candidate_lists_reasons():
    candidates = [
        ModelCandidate("sys_b", "model_b", quality_score=2.0, groundedness=2.0, cost_per_1k_req=0.5, avg_latency_ms=1000, gate_pass_rate=0.1)
    ]
    df = evaluate_candidates(candidates, REQ, projection_days=30)
    assert df.iloc[0]["eligible"] == False  # noqa: E712
    assert "quality" in df.iloc[0]["ineligible_reasons"]


def test_recommend_substitution_finds_cheaper_eligible_alternative():
    candidates = [
        ModelCandidate("current", "expensive_model", quality_score=4.5, groundedness=4.5, cost_per_1k_req=2.0, avg_latency_ms=1000, gate_pass_rate=0.9),
        ModelCandidate("alt", "cheap_model", quality_score=4.0, groundedness=4.0, cost_per_1k_req=0.5, avg_latency_ms=1000, gate_pass_rate=0.8),
    ]
    df = evaluate_candidates(candidates, REQ, projection_days=30)
    result = recommend_substitution(df, "current", projection_days=30)
    assert result["recommended_alternative"] == "alt/cheap_model"
    assert result["savings_usd"] > 0


def test_recommend_substitution_never_recommends_a_gate_failing_alternative():
    candidates = [
        ModelCandidate("current", "good_model", quality_score=4.5, groundedness=4.5, cost_per_1k_req=0.5, avg_latency_ms=1000, gate_pass_rate=0.9),
        ModelCandidate("alt", "cheap_but_bad", quality_score=1.0, groundedness=1.0, cost_per_1k_req=0.1, avg_latency_ms=1000, gate_pass_rate=0.1),
    ]
    df = evaluate_candidates(candidates, REQ, projection_days=30)
    result = recommend_substitution(df, "current", projection_days=30)
    assert "recommended_alternative" not in result
    assert result["current_system_eligible"] is True
    assert "No quality-gate-eligible alternative" in result["recommendation"]


def test_recommend_substitution_flags_when_current_system_itself_ineligible():
    candidates = [
        ModelCandidate("current", "slow_model", quality_score=4.5, groundedness=4.5, cost_per_1k_req=0.5, avg_latency_ms=9000, gate_pass_rate=0.9),
    ]
    df = evaluate_candidates(candidates, REQ, projection_days=30)
    result = recommend_substitution(df, "current", projection_days=30)
    assert result["current_system_eligible"] is False
    assert "not a model-substitution problem" in result["recommendation"]
