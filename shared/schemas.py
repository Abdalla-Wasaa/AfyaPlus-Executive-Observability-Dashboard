"""Pydantic models shared between phase pipelines and the dashboard routers.

Keeping these in one place means the dashboard doesn't parse CSV/JSONL rows
ad hoc per route — it validates through the same schema the pipelines wrote.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class EvaluationRow(BaseModel):
    question_id: str
    category: str
    system: str
    model: str
    question: str
    hypothesis: str
    bleu_4: float
    rouge_1: float
    rouge_2: float
    rouge_l: float
    token_f1: float
    correctness: float
    groundedness: float
    relevance: float
    helpfulness: float
    judge_overall: float
    reasoning: str
    latency_ms: float
    cost_usd: float
    gate_pass: bool
    gate_reasons: str


class DriftMonthSummary(BaseModel):
    month: str
    dataset_drift_detected: bool
    columns_drifted: int
    columns_checked: int
    alert_count: int
    report_path: str


class DriftAlert(BaseModel):
    timestamp: str
    month: Optional[str] = None
    column: str
    p_value: Optional[float] = None
    threshold: float


class CostRecord(BaseModel):
    request_id: str
    timestamp: str
    model: str
    feature: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost_usd: float
    cost_ksh: float
    latency_ms: float
    success: bool
