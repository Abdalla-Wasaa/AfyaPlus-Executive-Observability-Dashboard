# shared/

Cross-cutting code used by every phase — not a rubric deliverable folder
itself, but what keeps `evaluation/`, `drift/`, `cost/`, `dashboard/`, and
`reports/` from each re-implementing config loading.

## Modules

- `config.py` — `get_settings()` (mirrors
  `wk2_capstone_project/src/afyaplus_agent/config.py`'s pattern): loads
  `.env` once, validates required keys (including that `JUDGE_MODEL` never
  overlaps `CANDIDATE_MODELS`), returns a frozen `Settings` dataclass.
  Every phase imports this instead of calling `os.getenv` directly.
  Deliberately does **not** validate that `WK2_CAPSTONE_PATH` exists —
  `get_settings()` runs in every process including the dashboard (e.g. its
  Docker container, see `dashboard/monitoring/`), which never needs
  wk2_capstone_project on disk. That check lives in
  `evaluation/system_under_test.py::Wk2AgentClient.__init__`, the only
  place that actually spawns a subprocess into it.
- `schemas.py` — Pydantic models (`EvaluationRow`, `DriftAlert`,
  `CostRecord`, etc.) shared between the pipeline scripts and the
  dashboard routers.
