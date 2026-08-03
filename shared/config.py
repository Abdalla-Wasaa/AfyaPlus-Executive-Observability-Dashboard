"""Centralized runtime configuration.

Every tunable that varies between phases (evaluation, drift, cost,
dashboard, reports) lives here. Import `get_settings()` instead of calling
`os.getenv` directly elsewhere in the codebase — mirrors the pattern in
`wk2_capstone_project/src/afyaplus_agent/config.py`.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Settings:
    # --- System under test ---
    system_under_test_mode: str
    wk2_capstone_path: Path
    openrouter_api_key: str
    model_base_url: str
    candidate_models: list[str]
    judge_model: str
    full_evaluation_results_csv: Path

    # --- Phase 1: quality gates ---
    quality_gate_min_rouge_l: float
    quality_gate_min_token_f1: float
    quality_gate_min_judge_overall: float
    quality_gate_min_groundedness: float
    quality_gate_min_alignment: float

    # --- Phase 2: drift ---
    drift_reference_data: Path
    drift_production_data: Path
    drift_pvalue_threshold: float
    drift_monthly_report_dir: Path
    drift_alert_log: Path

    # --- Phase 3: cost ---
    usd_to_ksh: float
    daily_budget_limit_usd: float
    cost_projection_days: int
    cost_log_file: Path
    assumed_daily_request_volume: int

    # --- Phase 4: dashboard ---
    dashboard_host: str
    dashboard_port: int
    prometheus_enabled: bool

    # --- Phase 5: reports ---
    exec_summary_output: Path


def _split_models(raw: str) -> list[str]:
    return [m.strip() for m in raw.split(",") if m.strip()]


def _bool(raw: str) -> bool:
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load, validate, and cache settings for the lifetime of the process."""
    load_dotenv(PROJECT_ROOT / ".env")

    mode = os.getenv("SYSTEM_UNDER_TEST_MODE", "direct_llm")
    if mode not in {"wk2_agent", "direct_llm"}:
        raise RuntimeError(
            f"SYSTEM_UNDER_TEST_MODE must be 'wk2_agent' or 'direct_llm', got {mode!r}."
        )

    api_key = os.getenv("OPENROUTER_API_KEY", "")
    if not api_key or api_key == "REPLACE_ME":
        raise RuntimeError(
            "OPENROUTER_API_KEY is required (used for the LLM judge, and for "
            "direct_llm mode). Set a real key in .env — see .env.example."
        )

    # Capstone brief requires evaluating gpt-4o-mini and gpt-4o directly (not
    # the wk2 RAG agent) — direct_llm mode + these two candidates is the
    # default. JUDGE_MODEL must stay a third, distinct model so nothing
    # grades its own output.
    judge_model = os.getenv("JUDGE_MODEL", "openai/gpt-4.1")
    candidate_models = _split_models(
        os.getenv("CANDIDATE_MODELS", "openai/gpt-4o-mini,openai/gpt-4o")
    )
    if judge_model in candidate_models:
        raise RuntimeError(
            f"JUDGE_MODEL ({judge_model!r}) must not also appear in "
            f"CANDIDATE_MODELS — a model must never grade its own output."
        )

    wk2_path_raw = os.getenv("WK2_CAPSTONE_PATH", "../wk2_capstone_project")
    wk2_path = (PROJECT_ROOT / wk2_path_raw).resolve()
    # Deliberately NOT validated here: get_settings() is called by every
    # process that touches config, including the dashboard container, which
    # never needs wk2_capstone_project to exist (it only reads already-
    # generated artifacts). The actual existence check lives in
    # evaluation/system_under_test.py::Wk2AgentClient.__init__, which is
    # the only place that ever spawns a subprocess into wk2_path.

    return Settings(
        system_under_test_mode=mode,
        wk2_capstone_path=wk2_path,
        openrouter_api_key=api_key,
        model_base_url=os.getenv("MODEL_BASE_URL", "https://openrouter.ai/api/v1"),
        candidate_models=candidate_models,
        judge_model=judge_model,
        full_evaluation_results_csv=PROJECT_ROOT / "full_evaluation_results.csv",
        quality_gate_min_rouge_l=float(os.getenv("QUALITY_GATE_MIN_ROUGE_L", "0.30")),
        quality_gate_min_token_f1=float(os.getenv("QUALITY_GATE_MIN_TOKEN_F1", "0.30")),
        quality_gate_min_judge_overall=float(
            os.getenv("QUALITY_GATE_MIN_JUDGE_OVERALL", "3.5")
        ),
        quality_gate_min_groundedness=float(
            os.getenv("QUALITY_GATE_MIN_GROUNDEDNESS", "3")
        ),
        quality_gate_min_alignment=float(
            os.getenv("QUALITY_GATE_MIN_ALIGNMENT", "4.0")
        ),
        drift_reference_data=PROJECT_ROOT
        / os.getenv("DRIFT_REFERENCE_DATA", "data/reference/reference_data.csv"),
        drift_production_data=PROJECT_ROOT
        / os.getenv("DRIFT_PRODUCTION_DATA", "data/production/production_data.csv"),
        drift_pvalue_threshold=float(os.getenv("DRIFT_PVALUE_THRESHOLD", "0.05")),
        drift_monthly_report_dir=PROJECT_ROOT
        / os.getenv("DRIFT_MONTHLY_REPORT_DIR", "drift/monthly_reports"),
        drift_alert_log=PROJECT_ROOT
        / os.getenv("DRIFT_ALERT_LOG", "drift/drift_alerts.jsonl"),
        usd_to_ksh=float(os.getenv("USD_TO_KSH", "130.0")),
        daily_budget_limit_usd=float(os.getenv("DAILY_BUDGET_LIMIT_USD", "10.00")),
        cost_projection_days=int(os.getenv("COST_PROJECTION_DAYS", "30")),
        cost_log_file=PROJECT_ROOT / os.getenv("COST_LOG_FILE", "cost/inference_costs.jsonl"),
        assumed_daily_request_volume=int(os.getenv("ASSUMED_DAILY_REQUEST_VOLUME", "500")),
        dashboard_host=os.getenv("DASHBOARD_HOST", "0.0.0.0"),
        dashboard_port=int(os.getenv("DASHBOARD_PORT", "8050")),
        prometheus_enabled=_bool(os.getenv("PROMETHEUS_ENABLED", "true")),
        exec_summary_output=PROJECT_ROOT / os.getenv("EXEC_SUMMARY_OUTPUT", "executive_summary.pdf"),
    )
