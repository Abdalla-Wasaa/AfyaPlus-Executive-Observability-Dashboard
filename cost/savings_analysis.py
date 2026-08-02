"""Phase 3 — model substitution + prompt-technique savings analysis.

Two independent savings levers, both extended from wk3/thursday:

1. Model substitution (`quality_cost_optimizer.py`'s `ModelCandidate` /
   `TaskRequirements` / `evaluate_candidates` pattern) — but candidates are
   built from **real Phase 1 evaluation data**
   (`full_evaluation_results.csv`), not hand-typed numbers, and every
   "cheaper" recommendation is cross-checked against the same quality
   gates Phase 1 enforces (spec 03's explicit requirement) before being
   surfaced as a recommendation.
2. Prompt technique (`prompt_cost_analysis.py`'s CoT-vs-direct token
   counting) — applied to this repo's actual system prompts.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import tiktoken

from shared.config import Settings


@dataclass
class ModelCandidate:
    system: str
    model: str
    quality_score: float  # avg LLM-judge overall, 0-5 scale
    groundedness: float  # avg LLM-judge groundedness, 0-5 scale
    cost_per_1k_req: float
    avg_latency_ms: float
    gate_pass_rate: float


@dataclass
class TaskRequirements:
    task_name: str
    min_quality_score: float
    max_groundedness_gap: float  # max acceptable (5 - avg_groundedness)
    max_latency_ms: float
    max_cost_per_1k_req: float
    daily_volume: int


def build_candidates_from_evaluation(results: pd.DataFrame) -> list[ModelCandidate]:
    """Real candidates from full_evaluation_results.csv — never hand-typed."""
    candidates = []
    grouped = results.groupby(["system", "model"])
    for (system, model), group in grouped:
        candidates.append(
            ModelCandidate(
                system=system,
                model=model,
                quality_score=round(group["judge_overall"].mean(), 3),
                groundedness=round(group["groundedness"].mean(), 3),
                cost_per_1k_req=round(group["cost_usd"].mean() * 1000, 6),
                avg_latency_ms=round(group["latency_ms"].mean(), 1),
                gate_pass_rate=round(group["gate_pass"].mean(), 3),
            )
        )
    return candidates


def default_task_requirements(settings: Settings) -> TaskRequirements:
    """Cost ceiling is derived from the actual budget/volume config, not a
    separate guessed number: (daily budget / assumed daily volume) x 1000
    is what "affordable per 1k requests" means given the real budget."""
    cost_ceiling_per_1k = (
        settings.daily_budget_limit_usd / settings.assumed_daily_request_volume
    ) * 1000
    return TaskRequirements(
        task_name="clinical_operational_qa",
        min_quality_score=settings.quality_gate_min_judge_overall,
        max_groundedness_gap=5 - settings.quality_gate_min_groundedness,
        max_latency_ms=5000.0,  # documented assumption: 5s is the UX ceiling for a clinical chat reply
        max_cost_per_1k_req=round(cost_ceiling_per_1k, 4),
        daily_volume=settings.assumed_daily_request_volume,
    )


def evaluate_candidates(candidates: list[ModelCandidate], req: TaskRequirements, projection_days: int) -> pd.DataFrame:
    rows = []
    for c in candidates:
        meets_quality = c.quality_score >= req.min_quality_score
        meets_groundedness = (5 - c.groundedness) <= req.max_groundedness_gap
        meets_latency = c.avg_latency_ms <= req.max_latency_ms
        meets_cost = c.cost_per_1k_req <= req.max_cost_per_1k_req
        eligible = all([meets_quality, meets_groundedness, meets_latency, meets_cost])
        projected_cost = (c.cost_per_1k_req / 1000) * req.daily_volume * projection_days
        reasons = []
        if not meets_quality:
            reasons.append(f"quality {c.quality_score} < min {req.min_quality_score}")
        if not meets_groundedness:
            reasons.append(f"groundedness gap {5 - c.groundedness:.2f} > max {req.max_groundedness_gap}")
        if not meets_latency:
            reasons.append(f"latency {c.avg_latency_ms}ms > max {req.max_latency_ms}ms")
        if not meets_cost:
            reasons.append(f"cost/1k ${c.cost_per_1k_req} > max ${req.max_cost_per_1k_req}")
        rows.append(
            {
                "system": c.system,
                "model": c.model,
                "quality_score": c.quality_score,
                "groundedness": c.groundedness,
                "gate_pass_rate": c.gate_pass_rate,
                "cost_per_1k_req": c.cost_per_1k_req,
                "avg_latency_ms": c.avg_latency_ms,
                "eligible": eligible,
                "ineligible_reasons": "; ".join(reasons),
                f"projected_{projection_days}day_cost_usd": round(projected_cost, 2),
            }
        )
    return pd.DataFrame(rows).sort_values("quality_score", ascending=False)


def recommend_substitution(evaluated: pd.DataFrame, current_system: str, projection_days: int) -> dict:
    """Cheapest ELIGIBLE candidate other than the current default system —
    quality-gate-checked, per spec 03's explicit requirement."""
    cost_col = f"projected_{projection_days}day_cost_usd"
    current_rows = evaluated[evaluated["system"] == current_system]
    if current_rows.empty:
        return {"recommendation": f"current_system {current_system!r} not found in evaluated candidates."}
    current_cost = current_rows.iloc[0][cost_col]

    eligible_alternatives = evaluated[
        (evaluated["eligible"]) & (evaluated["system"] != current_system)
    ].sort_values(cost_col)

    current_eligible = bool(current_rows.iloc[0]["eligible"])
    current_reasons = current_rows.iloc[0].get("ineligible_reasons", "")

    if eligible_alternatives.empty:
        if current_eligible:
            message = (
                f"No quality-gate-eligible alternative found among evaluated "
                f"candidates. Recommend staying on {current_system}."
            )
        else:
            # Don't paper over the fact that the *current* system also misses
            # its own targets — "no eligible alternative" should never read
            # as "everything's fine."
            message = (
                f"{current_system} does not meet its own requirements either "
                f"({current_reasons or 'see ineligible_reasons'}), and no "
                f"eligible alternative exists among evaluated candidates. This "
                f"is not a model-substitution problem — recommend addressing "
                f"the specific failing dimension(s) directly (e.g. latency "
                f"optimization) rather than switching models."
            )
        return {
            "current_system": current_system,
            "current_projected_cost_usd": current_cost,
            "current_system_eligible": current_eligible,
            "current_system_reasons": current_reasons,
            "recommendation": message,
            "savings_usd": 0.0,
            "savings_pct": 0.0,
        }

    best = eligible_alternatives.iloc[0]
    savings_usd = round(current_cost - best[cost_col], 2)
    savings_pct = round((savings_usd / current_cost * 100), 2) if current_cost else 0.0
    return {
        "current_system": current_system,
        "current_projected_cost_usd": current_cost,
        "recommended_alternative": f"{best['system']}/{best['model']}",
        "recommended_projected_cost_usd": best[cost_col],
        "savings_usd": savings_usd,
        "savings_pct": savings_pct,
        "recommendation": (
            f"Switch to {best['system']}/{best['model']} for ${savings_usd}/"
            f"{projection_days}d ({savings_pct}%) savings, with no quality-gate regression."
            if savings_usd > 0
            else f"{current_system} is already the cheapest quality-gate-eligible option."
        ),
    }


# --- Prompt-technique savings (extends wk3/thursday/prompt_cost_analysis.py) ---

_encoding = tiktoken.encoding_for_model("gpt-4o-mini")

COT_SYSTEM_PROMPT = """You are a clinical operations assistant for the AfyaPlus healthcare ecosystem.
Think through the question step-by-step before answering:
1. Identify what policy area or clinical calculation the question is about.
2. Recall the specific figures (times, day counts, amounts, thresholds) relevant to it.
3. Compose a clear, specific answer citing those figures.
Respond concisely, citing specific figures when the question asks for them."""

DIRECT_SYSTEM_PROMPT = (
    "You are a clinical operations assistant for the AfyaPlus healthcare "
    "ecosystem. Answer questions clearly and concisely, citing specific "
    "figures (times, day counts, amounts) when the question asks for them. "
    "Keep your answer to 2-4 sentences."
)


def prompt_technique_savings(daily_volume: int, input_cost_per_token: float) -> pd.DataFrame:
    rows = []
    for name, prompt in [("chain_of_thought", COT_SYSTEM_PROMPT), ("direct", DIRECT_SYSTEM_PROMPT)]:
        tokens = len(_encoding.encode(prompt))
        monthly_cost = tokens * input_cost_per_token * daily_volume * 30
        rows.append({"technique": name, "system_prompt_tokens": tokens, "monthly_cost_usd": round(monthly_cost, 4)})
    df = pd.DataFrame(rows)
    direct_cost = df.loc[df["technique"] == "direct", "monthly_cost_usd"].iloc[0]
    cot_cost = df.loc[df["technique"] == "chain_of_thought", "monthly_cost_usd"].iloc[0]
    df["savings_vs_cot_usd"] = (cot_cost - df["monthly_cost_usd"]).round(4)
    return df


def save_csv(df: pd.DataFrame, output_path: str | Path) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    return output_path
