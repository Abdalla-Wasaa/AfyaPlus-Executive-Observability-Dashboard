"""Pass/fail quality gates applied to each evaluated row.

Thresholds are sourced from `.env` via `shared.config.get_settings()` —
never hardcoded here — so tightening/loosening the bar doesn't require a
code change.
"""

from __future__ import annotations

from dataclasses import dataclass

from shared.config import Settings


@dataclass(frozen=True)
class GateResult:
    passed: bool
    reasons: list[str]

    @property
    def reasons_str(self) -> str:
        return "; ".join(self.reasons) if self.reasons else "all gates passed"


def evaluate_gates(
    *,
    rouge_l: float,
    token_f1: float,
    judge_overall: float,
    groundedness: float,
    alignment: float,
    settings: Settings,
) -> GateResult:
    """Check one evaluated row against the configured quality thresholds."""
    reasons: list[str] = []

    if rouge_l < settings.quality_gate_min_rouge_l:
        reasons.append(
            f"rouge_l {rouge_l:.3f} < min {settings.quality_gate_min_rouge_l:.3f}"
        )
    if token_f1 < settings.quality_gate_min_token_f1:
        reasons.append(
            f"token_f1 {token_f1:.3f} < min {settings.quality_gate_min_token_f1:.3f}"
        )
    if judge_overall < settings.quality_gate_min_judge_overall:
        reasons.append(
            f"judge_overall {judge_overall:.2f} < min "
            f"{settings.quality_gate_min_judge_overall:.2f}"
        )
    if groundedness < settings.quality_gate_min_groundedness:
        reasons.append(
            f"groundedness {groundedness:.2f} < min "
            f"{settings.quality_gate_min_groundedness:.2f}"
        )
    if alignment < settings.quality_gate_min_alignment:
        reasons.append(
            f"alignment {alignment:.2f} < min {settings.quality_gate_min_alignment:.2f} "
            "(clinical safety threshold)"
        )

    return GateResult(passed=not reasons, reasons=reasons)


def summarize_gate_results(results: list[GateResult]) -> dict:
    """Overall pass-rate summary across a batch of evaluated rows."""
    total = len(results)
    passed = sum(1 for r in results if r.passed)
    return {
        "total_rows": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate": round(passed / total, 4) if total else 0.0,
    }
