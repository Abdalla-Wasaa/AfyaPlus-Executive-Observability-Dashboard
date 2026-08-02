"""Per-request cost logging.

Ported from `wk3/tuesday/cost_tracker.py`. Wired directly into
`evaluation/run_evaluation.py` (closing the gap noted in
`wk3/tuesday/docs/06-cost-tracking.md`: cost tracking previously wasn't
connected to any live request path) so every evaluated request also
produces a cost record for Phase 3 to analyze.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class InferenceCost:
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


class CostTracker:
    def __init__(self, log_file: str | Path = "inference_costs.jsonl"):
        self.log_file = Path(log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        self._session: list[InferenceCost] = []

    def record(self, record: InferenceCost) -> None:
        self._session.append(record)
        with open(self.log_file, "a") as f:
            f.write(json.dumps(asdict(record)) + "\n")

    def session_summary(self) -> dict:
        if not self._session:
            return {}
        return {
            "total_requests": len(self._session),
            "total_cost_usd": round(sum(r.cost_usd for r in self._session), 6),
            "avg_cost_per_req_usd": round(
                sum(r.cost_usd for r in self._session) / len(self._session), 8
            ),
        }
