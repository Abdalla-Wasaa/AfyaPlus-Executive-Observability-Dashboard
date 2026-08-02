# shared/

Cross-cutting code used by more than one phase — not a rubric deliverable
folder itself, but what keeps `evaluation/`, `drift/`, `cost/`, and
`dashboard/` from each re-implementing config loading.

Planned modules (not yet implemented):

- `config.py` — `get_settings()` pattern (mirrors
  `wk2_capstone_project/src/afyaplus_agent/config.py`): loads `.env` once,
  validates required keys per `SYSTEM_UNDER_TEST_MODE`, returns a frozen
  `Settings` dataclass. Every phase imports this instead of calling
  `os.getenv` directly.
- `schemas.py` — Pydantic models shared between the pipeline scripts and the
  dashboard routers (e.g. `EvaluationRow`, `DriftAlert`, `CostRecord`), so
  the dashboard doesn't parse CSV/JSONL ad hoc per route.
