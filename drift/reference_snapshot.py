"""Phase 2 — builds the reference (pre-deployment) traffic snapshot.

Extends the reference-generation half of `wk3/tuesday/simulate_production_data.py`.
Represents the eval-time traffic distribution AfyaPlus is deployed against:
narrow question variety, stable quality/latency. `random.seed(42)` keeps the
snapshot reproducible run-to-run, matching the lab script's convention.
"""

from __future__ import annotations

import random
from pathlib import Path

import numpy as np
import pandas as pd

REFERENCE_QUESTIONS = [
    "What documents do I need for a standard clinical lab screening?",
    "How long does it take to process outpatient laboratory results?",
    "Can I book an inpatient clinical appointment online?",
]


def build_reference_snapshot(n_rows: int = 200, seed: int = 42) -> pd.DataFrame:
    random.seed(seed)
    np.random.seed(seed)
    rows = []
    for _ in range(n_rows):
        q = random.choice(REFERENCE_QUESTIONS)
        rows.append(
            {
                "question": q,
                "input_length": len(q.split()),
                "rouge_l": round(np.random.normal(0.42, 0.05), 4),
                "latency_ms": round(np.random.normal(800, 100), 0),
                "token_count": random.randint(150, 300),
            }
        )
    return pd.DataFrame(rows)


def main(output_path: str | Path = "data/reference/reference_data.csv") -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df = build_reference_snapshot()
    df.to_csv(output_path, index=False)
    print(f"Wrote {len(df)} reference rows to {output_path}")
    return output_path


if __name__ == "__main__":
    main()
