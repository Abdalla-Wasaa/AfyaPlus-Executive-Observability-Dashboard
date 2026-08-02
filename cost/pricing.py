"""Per-model token pricing table + cost calculator.

Ported/extended from `wk3/tuesday/cost_model.py`. Extended to cover every
model that can appear as a system under test in Phase 1: the OpenRouter
candidate models, the OpenRouter judge model, and the Week 2 agent's Ollama
Cloud model.

Raises `ValueError` on an unpriced model — deliberately, so a model we
forgot to price fails loudly instead of silently reporting $0 cost. The one
exception is Ollama Cloud, which genuinely does bill flat-rate/subscription
rather than per-token; that's an explicit `$0` table entry with a
`billing_note`, not a missing entry.
"""

from __future__ import annotations

# Prices as of June 2026. Always verify at platform.openai.com/docs/pricing
# and openrouter.ai/models before trusting this table for real budgeting.
MODEL_PRICING: dict[str, dict] = {
    "openai/gpt-4o": {
        "input": 2.50 / 1_000_000,
        "output": 10.00 / 1_000_000,
    },
    "openai/gpt-4o-mini": {
        "input": 0.15 / 1_000_000,
        "output": 0.60 / 1_000_000,
    },
    # Ollama Cloud (Week 2 system under test): billed flat-rate/subscription,
    # not per-token. $0 here is an explicit, documented choice — not a
    # missing-model default — so downstream cost totals stay honest: this
    # system's *marginal* per-request cost is genuinely $0 to AfyaPlus,
    # even though token volume is still worth tracking for efficiency.
    "ollama-cloud/gpt-oss:120b-cloud": {
        "input": 0.0,
        "output": 0.0,
        "billing_note": "Ollama Cloud flat-rate/subscription — not billed per-token.",
    },
}


def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    if model not in MODEL_PRICING:
        raise ValueError(
            f"Model {model!r} is not in MODEL_PRICING — add it to "
            "cost/pricing.py before evaluating it, so cost is never "
            "silently reported as $0 for an untracked model."
        )
    pricing = MODEL_PRICING[model]
    input_cost = prompt_tokens * pricing["input"]
    output_cost = completion_tokens * pricing["output"]
    return round(input_cost + output_cost, 8)
