"""Phase 3 entry point — refs GitHub issue #3.

Reads the cost log Phase 1 already produced and full_evaluation_results.csv,
writes:
  - cost/cost_summary.csv          (per-model logged averages)
  - cost/thirty_day_projection.csv (projected spend + budget utilization)
  - cost/savings_analysis.csv      (model substitution, quality-gate-checked)
  - cost/prompt_technique_savings.csv (CoT vs direct prompt token cost)

Run: `python -m cost.run_cost_analysis`
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from tabulate import tabulate

from cost.pricing import MODEL_PRICING
from cost.projection import load_cost_log, per_model_averages, project_thirty_day_spend, save_projection
from cost.savings_analysis import (
    build_candidates_from_evaluation,
    default_task_requirements,
    evaluate_candidates,
    prompt_technique_savings,
    recommend_substitution,
    save_csv,
)
from shared.config import get_settings


def run_cost_analysis() -> None:
    settings = get_settings()
    cost_dir = Path(__file__).resolve().parent

    cost_log = load_cost_log(settings.cost_log_file)
    if cost_log.empty:
        print(
            f"[WARN] {settings.cost_log_file} is empty — run "
            "`python -m evaluation.run_evaluation` first so there's real "
            "logged cost data to analyze.",
            file=sys.stderr,
        )
        return

    print(f"Loaded {len(cost_log)} logged inference-cost records from {settings.cost_log_file}")

    # --- cost_summary.csv ---
    summary = per_model_averages(cost_log)
    save_csv(summary, cost_dir / "cost_summary.csv")
    print("\n=== Cost summary (per model, from real logged requests) ===")
    print(tabulate(summary, headers="keys", tablefmt="grid", floatfmt=".6f", showindex=False))

    # --- thirty_day_projection.csv ---
    projection = project_thirty_day_spend(cost_log, settings)
    save_projection(projection, cost_dir / "thirty_day_projection.csv")
    print(
        f"\n=== {settings.cost_projection_days}-day projection "
        f"(assumed {settings.assumed_daily_request_volume} req/day, "
        f"documented assumption — see .env ASSUMED_DAILY_REQUEST_VOLUME) ==="
    )
    print(tabulate(projection, headers="keys", tablefmt="grid", floatfmt=".4f", showindex=False))

    # --- savings_analysis.csv (model substitution) ---
    if not settings.full_evaluation_results_csv.exists():
        print(
            f"[WARN] {settings.full_evaluation_results_csv} missing — skipping "
            "model-substitution savings analysis (needs Phase 1 quality scores).",
            file=sys.stderr,
        )
    else:
        eval_results = pd.read_csv(settings.full_evaluation_results_csv)
        candidates = build_candidates_from_evaluation(eval_results)
        requirements = default_task_requirements(settings)
        evaluated = evaluate_candidates(candidates, requirements, settings.cost_projection_days)
        save_csv(evaluated, cost_dir / "savings_analysis.csv")
        print("\n=== Model substitution analysis (quality-gate-checked) ===")
        print(tabulate(evaluated, headers="keys", tablefmt="grid", floatfmt=".4f", showindex=False))

        current_system = "wk2_agent" if settings.system_under_test_mode == "wk2_agent" else evaluated.iloc[0]["system"]
        recommendation = recommend_substitution(evaluated, current_system, settings.cost_projection_days)
        print("\nRecommendation:", recommendation["recommendation"])
        (cost_dir / "savings_recommendation.json").write_text(json.dumps(recommendation, indent=2))

    # --- prompt_technique_savings.csv ---
    input_cost_per_token = MODEL_PRICING["openai/gpt-4o-mini"]["input"]
    prompt_savings = prompt_technique_savings(settings.assumed_daily_request_volume, input_cost_per_token)
    save_csv(prompt_savings, cost_dir / "prompt_technique_savings.csv")
    print("\n=== Prompt technique savings (chain-of-thought vs direct system prompt) ===")
    print(tabulate(prompt_savings, headers="keys", tablefmt="grid", floatfmt=".4f", showindex=False))


if __name__ == "__main__":
    run_cost_analysis()
