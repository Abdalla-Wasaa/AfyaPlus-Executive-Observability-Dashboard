"""Phase 2 — builds three monthly production traffic snapshots.

Extends the "3 months later" half of `wk3/tuesday/simulate_production_data.py`,
but instead of one single post-drift snapshot, generates three, each
progressively further from `reference_snapshot.py`'s baseline — modeling
quality quietly degrading over a quarter as more complex clinical queries
show up and latency creeps up, exactly the scenario
`wk3/tuesday/docs/07-drift-monitoring.md` describes drift detection as
existing to catch.

Each month has its own seed (`42 + month_index`) so snapshots are
reproducible but distinct.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from drift.reference_snapshot import REFERENCE_QUESTIONS

HARDER_QUESTIONS = [
    "My infant has a sudden rash and high fever - what are my triage options?",
    "Has the new MoH policy changed our clinical referral rules?",
    "I need to restructure an emergency chronic care plan.",
]


@dataclass(frozen=True)
class MonthProfile:
    month: str
    harder_question_share: float
    rouge_l_mean: float
    rouge_l_std: float
    latency_mean: float
    latency_std: float
    token_range: tuple[int, int]


# Progressive drift across the quarter: quality drops, latency rises, token
# volume grows, and harder off-template questions become a larger share of
# traffic — each month strictly worse than the last.
MONTH_PROFILES: list[MonthProfile] = [
    MonthProfile("2026-05", 0.15, 0.40, 0.055, 850, 110, (160, 320)),
    MonthProfile("2026-06", 0.35, 0.37, 0.065, 950, 150, (180, 380)),
    MonthProfile("2026-07", 0.55, 0.33, 0.080, 1100, 200, (200, 450)),
]


def build_month_snapshot(profile: MonthProfile, n_rows: int = 200, seed: int | None = None) -> pd.DataFrame:
    seed = seed if seed is not None else (42 + MONTH_PROFILES.index(profile) + 1)
    random.seed(seed)
    np.random.seed(seed)
    questions = REFERENCE_QUESTIONS + HARDER_QUESTIONS
    weights = [
        (1 - profile.harder_question_share) / len(REFERENCE_QUESTIONS)
    ] * len(REFERENCE_QUESTIONS) + [profile.harder_question_share / len(HARDER_QUESTIONS)] * len(
        HARDER_QUESTIONS
    )

    rows = []
    for _ in range(n_rows):
        q = random.choices(questions, weights=weights, k=1)[0]
        rows.append(
            {
                "question": q,
                "input_length": len(q.split()),
                "rouge_l": round(np.random.normal(profile.rouge_l_mean, profile.rouge_l_std), 4),
                "latency_ms": round(np.random.normal(profile.latency_mean, profile.latency_std), 0),
                "token_count": random.randint(*profile.token_range),
            }
        )
    return pd.DataFrame(rows)


def main(output_dir: str | Path = "data/production") -> list[Path]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for profile in MONTH_PROFILES:
        df = build_month_snapshot(profile)
        path = output_dir / f"{profile.month}.csv"
        df.to_csv(path, index=False)
        print(f"Wrote {len(df)} rows for {profile.month} to {path}")
        written.append(path)
    return written


if __name__ == "__main__":
    main()
