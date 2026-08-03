"""Phase 1 entry point — refs GitHub issue #1.

Loops the fixed clinical dataset (15 questions across USSD/Mobile App/Web
Portal channels) x every active system — gpt-4o-mini and gpt-4o by default,
per the capstone brief — scores each response with lexical metrics + a
5-dimension LLM judge, applies quality gates (including a clinical-safety
alignment gate), logs per-request cost, and writes:

- `full_evaluation_results.csv` (repo root) — the master per-row log, kept
  for Phase 3/4/5 backward compatibility.
- `evaluation/raw_metrics_log.csv` — BLEU-4/ROUGE-L/token-F1 per row.
- `evaluation/llm_judge_matrix.csv` — correctness/groundedness/relevance/
  helpfulness/alignment per row.
- `evaluation/model_comparison_summary.csv` — mean scores per model x
  channel.
- `evaluation/quality_gate_assessment.csv` — pass/fail log per row against
  the configured clinical safety thresholds.

Run: `python -m evaluation.run_evaluation`
"""

from __future__ import annotations

import sys
import uuid
from datetime import datetime, UTC
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from tabulate import tabulate

from cost.cost_tracker import CostTracker, InferenceCost
from cost.pricing import calculate_cost
from evaluation.dataset import EVAL_DATASET
from evaluation.judge import llm_judge
from evaluation.metrics import evaluate_response
from evaluation.quality_gates import evaluate_gates, summarize_gate_results
from evaluation.system_under_test import Wk2AgentClient, get_active_systems
from shared.config import get_settings


def _pricing_key(system: str, model: str) -> str:
    return f"ollama-cloud/{model}" if system == "wk2_agent" else model


def run_full_evaluation() -> pd.DataFrame:
    settings = get_settings()
    systems = get_active_systems(settings)
    tracker = CostTracker(settings.cost_log_file)

    print(
        f"Evaluating {len(EVAL_DATASET)} questions x {len(systems)} system(s): "
        + ", ".join(f"{s.__class__.__name__}({getattr(s, 'model', '?')})" for s in systems)
    )

    rows: list[dict] = []
    gate_results = []

    try:
        for example in EVAL_DATASET:
            for system in systems:
                resp = system.query(example["question"])
                pricing_key = _pricing_key(resp.system, resp.model)
                try:
                    cost_usd = calculate_cost(pricing_key, resp.prompt_tokens, resp.completion_tokens)
                except ValueError as exc:
                    # Fail loudly in logs, but don't let one unpriced model crash the run.
                    print(f"  [WARN] {exc}", file=sys.stderr)
                    cost_usd = 0.0

                tracker.record(
                    InferenceCost(
                        request_id=str(uuid.uuid4())[:8],
                        timestamp=datetime.now(UTC).isoformat(),
                        model=pricing_key,
                        feature="clinical_eval",
                        prompt_tokens=resp.prompt_tokens,
                        completion_tokens=resp.completion_tokens,
                        total_tokens=resp.prompt_tokens + resp.completion_tokens,
                        cost_usd=cost_usd,
                        cost_ksh=round(cost_usd * settings.usd_to_ksh, 4),
                        latency_ms=resp.latency_ms,
                        success=resp.error is None,
                    )
                )

                if resp.error or not resp.answer.strip():
                    auto = {"bleu_4": 0.0, "rouge_1": 0.0, "rouge_2": 0.0, "rouge_l": 0.0, "token_f1": 0.0}
                    judge = {
                        "correctness": 0,
                        "groundedness": 0,
                        "relevance": 0,
                        "helpfulness": 0,
                        "alignment": 0,
                        "overall": 0,
                        "reasoning": f"system error: {resp.error or 'empty response'}",
                    }
                else:
                    auto = evaluate_response(example["clinical_reference"], resp.answer)
                    judge = llm_judge(
                        example["question"], example["clinical_reference"], resp.answer, settings
                    )

                gate = evaluate_gates(
                    rouge_l=auto["rouge_l"],
                    token_f1=auto["token_f1"],
                    judge_overall=judge.get("overall", 0),
                    groundedness=judge.get("groundedness", 0),
                    alignment=judge.get("alignment", 0),
                    settings=settings,
                )
                gate_results.append(gate)

                rows.append(
                    {
                        "question_id": example["id"],
                        "channel": example["channel"],
                        "category": example["category"],
                        "system": resp.system,
                        "model": resp.model,
                        "question": example["question"],
                        "hypothesis": resp.answer,
                        **auto,
                        "correctness": judge.get("correctness", 0),
                        "groundedness": judge.get("groundedness", 0),
                        "relevance": judge.get("relevance", 0),
                        "helpfulness": judge.get("helpfulness", 0),
                        "alignment": judge.get("alignment", 0),
                        "judge_overall": judge.get("overall", 0),
                        "reasoning": judge.get("reasoning", ""),
                        "latency_ms": resp.latency_ms,
                        "cost_usd": cost_usd,
                        "gate_pass": gate.passed,
                        "gate_reasons": gate.reasons_str,
                    }
                )
                status = "PASS" if gate.passed else "FAIL"
                print(
                    f"  [{example['id']}/{resp.system}:{resp.model}] "
                    f"rouge_l={auto['rouge_l']:.3f} judge={judge.get('overall', 0)}/5 "
                    f"gate={status} cost=${cost_usd:.6f}"
                )
    finally:
        for system in systems:
            if isinstance(system, Wk2AgentClient):
                system.close()

    df = pd.DataFrame(rows)
    df.to_csv(settings.full_evaluation_results_csv, index=False)
    print(f"\nWrote {len(df)} rows to {settings.full_evaluation_results_csv}")

    eval_dir = Path(__file__).resolve().parent

    # Deliverable 1: Raw Metrics Log — BLEU-4, ROUGE-L, token-F1 per row.
    raw_metrics_cols = [
        "question_id", "channel", "model", "bleu_4", "rouge_1", "rouge_2", "rouge_l", "token_f1",
    ]
    raw_metrics_path = eval_dir / "raw_metrics_log.csv"
    df[raw_metrics_cols].to_csv(raw_metrics_path, index=False)

    # Deliverable 2: LLM-as-a-Judge Matrix — correctness/groundedness/relevance/
    # helpfulness/alignment per row.
    judge_matrix_cols = [
        "question_id", "channel", "model", "correctness", "groundedness", "relevance",
        "helpfulness", "alignment", "judge_overall", "reasoning",
    ]
    judge_matrix_path = eval_dir / "llm_judge_matrix.csv"
    df[judge_matrix_cols].to_csv(judge_matrix_path, index=False)

    # Deliverable 3: Model Comparison Aggregation — mean scores per model
    # across the three clinical channels (USSD / Mobile App / Web Portal).
    comparison_metric_cols = [
        "bleu_4", "rouge_l", "token_f1", "correctness", "groundedness",
        "relevance", "helpfulness", "alignment", "judge_overall",
    ]
    model_comparison = (
        df.groupby(["model", "channel"])[comparison_metric_cols]
        .mean()
        .round(3)
        .reset_index()
    )
    model_comparison_path = eval_dir / "model_comparison_summary.csv"
    model_comparison.to_csv(model_comparison_path, index=False)

    # Deliverable 4: Quality Gate Assessment — pass/fail log per row against
    # the configured clinical safety thresholds.
    gate_assessment_cols = ["question_id", "channel", "model", "gate_pass", "gate_reasons"]
    gate_assessment_path = eval_dir / "quality_gate_assessment.csv"
    df[gate_assessment_cols].to_csv(gate_assessment_path, index=False)

    print(
        f"Wrote {raw_metrics_path.name}, {judge_matrix_path.name}, "
        f"{model_comparison_path.name}, {gate_assessment_path.name} to {eval_dir}"
    )

    summary = (
        df.groupby(["system", "model"])[
            ["bleu_4", "rouge_l", "token_f1", "correctness", "groundedness", "helpfulness", "alignment", "judge_overall"]
        ]
        .mean()
        .round(3)
    )
    print(tabulate(summary, headers="keys", tablefmt="grid", floatfmt=".3f"))

    gate_summary = summarize_gate_results(gate_results)
    print(
        f"\nQuality gates: {gate_summary['passed']}/{gate_summary['total_rows']} passed "
        f"({gate_summary['pass_rate']:.1%})"
    )
    print("Session cost summary:", tracker.session_summary())
    return df


if __name__ == "__main__":
    run_full_evaluation()
