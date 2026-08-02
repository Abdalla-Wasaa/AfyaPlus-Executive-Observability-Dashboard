# Phase 3 — Token Cost & Efficiency Analysis

Spec: `.claude/specs/03-token-cost-efficiency-analysis.md` · Rubric: Cost Analysis (20 marks)

Tracks per-request token cost, projects 30-day spend at current traffic
patterns, and quantifies savings available from model/prompt-technique
substitution (e.g. `gpt-4o` -> `gpt-4o-mini`, chain-of-thought -> direct
prompting).

Planned modules (not yet implemented — see the spec's task breakdown):

- `pricing.py` — per-model token pricing table (extends `wk3/tuesday/cost_model.py`)
- `cost_tracker.py` — per-request `InferenceCost` logging (extends `wk3/tuesday/cost_tracker.py`)
- `projection.py` — 30-day spend projection from logged/sampled traffic, new for this capstone
- `savings_analysis.py` — model/prompt substitution savings table
  (extends `wk3/thursday/quality_cost_optimizer.py` + `prompt_cost_analysis.py`)
- `run_cost_analysis.py` — entry point; writes CSV outputs to this folder

Run (once implemented): `python -m cost.run_cost_analysis`
