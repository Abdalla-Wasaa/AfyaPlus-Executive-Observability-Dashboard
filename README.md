# AfyaPlus Executive Observability Dashboard — Week 3 Capstone

A production-observability layer for the AfyaPlus clinical agent: a
clinical evaluation pipeline, statistical drift detection, token cost &
efficiency analysis, and a FastAPI executive dashboard, backed by
quantitative artifacts and summarized in a one-page stakeholder PDF.

> **Status: specs + scaffolding.** This README documents the target
> architecture. Phase implementations land incrementally, each tracked by a
> `.claude/specs/0N-*.md` file and a GitHub issue — see
> [Traceability](#traceability) below.

## Continuity with Week 2

The **system under test** for this capstone is the actual AfyaPlus agent
built in `wk2_capstone_project` — the RAG-grounded, tool-using, PII-masking
clinical routing agent — not a bare chat completion. Phase 1's evaluation
pipeline calls `wk2_capstone_project`'s `build_agent()` /
`pipeline.handle_message()` directly (see `SYSTEM_UNDER_TEST_MODE=wk2_agent`
in `.env`), so every quality, drift, and cost number in this dashboard
describes the real system a stakeholder would actually run, exercising its
privacy masking, grounded retrieval, and clinical tools end-to-end. A
`direct_llm` fallback mode remains available for quick model-comparison
runs that don't need the wk2 dependency.

```
wk2_capstone_project/            (Week 2 — the system being observed)
  src/afyaplus_agent/
    pipeline.py  ← handle_message(agent, session, text)
    agent/orchestrator.py  ← build_agent()
        ▲
        │ imported directly (WK2_CAPSTONE_PATH)
        │
wk3_capstone_project/            (Week 3 — this repo, observes the above)
  evaluation/  drift/  cost/  dashboard/  reports/
```

## Architecture / data flow

```
                    ┌─────────────────────────┐
                    │   System under test      │
                    │  (wk2 agent | direct LLM)│
                    └────────────┬─────────────┘
                                 │
        ┌────────────────────────┼────────────────────────┐
        ▼                        ▼                         ▼
┌───────────────┐      ┌──────────────────┐      ┌──────────────────┐
│  Phase 1        │      │  Phase 2          │      │  Phase 3          │
│  Evaluation      │      │  Drift Detection   │      │  Cost Analysis     │
│  (BLEU/ROUGE-L/  │      │  (Evidently AI,    │      │  (per-request cost,│
│   F1, LLM judge,  │      │   3 monthly        │      │   30-day projection,│
│   quality gates)  │      │   reports, trend    │      │   savings analysis) │
│                   │      │   table, alert log) │      │                    │
└────────┬──────────┘      └─────────┬──────────┘      └─────────┬──────────┘
         │ full_evaluation_          │ drift/monthly_reports/*.html │ cost/*.csv
         │ results.csv               │ drift_trend_table.csv        │
         │                           │ drift_alerts.jsonl            │
         └──────────────┬────────────┴───────────────┬───────────────┘
                         ▼                            ▼
              ┌────────────────────────────────────────────┐
              │  Phase 4 — FastAPI Executive Dashboard        │
              │  system health · quality matrix ·             │
              │  drift status · budget utilization             │
              │  (+ optional Prometheus /metrics)               │
              └───────────────────────┬────────────────────────┘
                                       ▼
                       ┌───────────────────────────────┐
                       │  Phase 5 — Executive Summary    │
                       │  one-page PDF, quantitative,     │
                       │  regenerated from the artifacts   │
                       │  above (never hand-typed)          │
                       └───────────────────────────────┘
```

## Why this stack

| Concern | Choice | Rationale |
|---|---|---|
| Lexical evaluation | **NLTK BLEU-4 + `rouge-score` + token-F1** | Same metrics used in `wk3/monday`, cheap and deterministic — a fast first pass before spending on an LLM judge. |
| Judge model | **LLM-as-a-Judge via OpenRouter**, distinct from the system under test | Avoids a model grading its own output; structured JSON rubric (correctness/groundedness/relevance/helpfulness) gives auditable, comparable scores. |
| Drift detection | **Evidently AI** | Purpose-built statistical drift testing (`DatasetDriftMetric`, `DataDriftPreset`, `ColumnDriftMetric`) with both human-readable HTML and machine-readable dict output from the same report run. |
| Cost tracking | **Plain Python (`dataclass` + JSONL)** | No external billing API needed — token counts + a versioned pricing table are enough, and JSONL keeps an append-only, crash-safe log. |
| Dashboard | **FastAPI + Jinja2** | Matches the wk2 "pipeline is I/O-agnostic, add a web layer later" design goal — a real, minimal web framework, not a notebook, but still runs locally with `uvicorn`, no deployment required yet. |
| Monitoring (optional) | **Prometheus + Grafana** | `dashboard/routers/health.py` exposes `/metrics` in Prometheus exposition format so the existing `wk3/tuesday` Prometheus/Grafana/Docker stack can be pointed at this dashboard later with no code changes — future-proofing, not a hard requirement today. |
| Executive summary | **reportlab + matplotlib** | Pure-Python PDF generation with an embedded chart, scripted end-to-end from the same CSV/JSON artifacts the dashboard reads — no manual slide assembly. |

No MCP server — not in the deliverables for this capstone (see
`wk2_capstone_project`'s equivalent decision; same reasoning applies here).

## Project layout

```
.
├── README.md                      # this file
├── requirements.txt
├── .env.example                    # documented config, no secrets
├── executive_summary.pdf           # Phase 5 output (repo root, per checklist)
├── evaluation/                     # Phase 1 — see evaluation/README.md
│   └── full_evaluation_results.csv    (generated at repo root, not here — see spec 01)
├── drift/                          # Phase 2 — see drift/README.md
│   ├── monthly_reports/               # 3x drift_report_<month>.html
│   └── drift_alerts.jsonl
├── cost/                           # Phase 3 — see cost/README.md
│   └── *.csv
├── dashboard/                      # Phase 4 — see dashboard/README.md
│   ├── routers/  templates/  static/
│   └── monitoring/                    # optional Prometheus/Grafana compose stack
├── reports/                        # Phase 5 generator (writes to repo root)
├── shared/                         # cross-cutting config.py, schemas.py
├── data/
│   ├── reference/                     # Phase 2 baseline snapshot
│   └── production/                    # Phase 2 monthly snapshots
└── tests/
```

## Environment setup

```bash
cd /root/AIEngineeringClass/afyaplus-ai-week1/venv/wk3_capstone_project
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in OPENROUTER_API_KEY (judge + direct_llm mode)
```

`SYSTEM_UNDER_TEST_MODE=wk2_agent` (the default) also requires
`wk2_capstone_project/.env` to be filled in with a real `OLLAMA_API_KEY` —
that project's own `config.py` loads its own `.env`, nothing Ollama-related
needs to be duplicated here.

### Variable configuration

See `.env.example` for the full, commented list. Grouped by phase:

| Group | Key variables |
|---|---|
| System under test | `SYSTEM_UNDER_TEST_MODE`, `WK2_CAPSTONE_PATH`, `CANDIDATE_MODELS`, `JUDGE_MODEL` |
| Phase 1 — quality gates | `QUALITY_GATE_MIN_ROUGE_L`, `_MIN_TOKEN_F1`, `_MIN_JUDGE_OVERALL`, `_MIN_GROUNDEDNESS` |
| Phase 2 — drift | `DRIFT_REFERENCE_DATA`, `DRIFT_PRODUCTION_DATA`, `DRIFT_PVALUE_THRESHOLD`, `DRIFT_MONTHLY_REPORT_DIR`, `DRIFT_ALERT_LOG` |
| Phase 3 — cost | `USD_TO_KSH`, `DAILY_BUDGET_LIMIT_USD`, `COST_PROJECTION_DAYS`, `COST_LOG_FILE` |
| Phase 4 — dashboard | `DASHBOARD_HOST`, `DASHBOARD_PORT`, `PROMETHEUS_ENABLED` |
| Phase 5 — summary | `EXEC_SUMMARY_OUTPUT` |

## Run commands (per phase)

```bash
# Phase 1 — Clinical Evaluation Pipeline
python -m evaluation.run_evaluation
# -> ./full_evaluation_results.csv

# Phase 2 — Statistical Drift Detection
python -m drift.run_drift_pipeline
# -> drift/monthly_reports/*.html, drift/drift_trend_table.csv, drift/drift_alerts.jsonl

# Phase 3 — Token Cost & Efficiency Analysis
python -m cost.run_cost_analysis
# -> cost/cost_summary.csv, cost/thirty_day_projection.csv, cost/savings_analysis.csv

# Phase 4 — FastAPI Web Dashboard
uvicorn dashboard.app:app --reload --port 8050
# -> http://localhost:8050

# Phase 5 — Executive Summary
python -m reports.generate_summary
# -> ./executive_summary.pdf
```

Run tests with `pytest`.

## Deliverables checklist

| Folder / file | Contains |
|---|---|
| `/evaluation` | Evaluation scripts + `full_evaluation_results.csv` |
| `/drift` | Drift pipeline scripts + 3 monthly HTML reports |
| `/cost` | Cost tracking scripts + CSV outputs |
| `/dashboard` | FastAPI app + instructions |
| `executive_summary.pdf` | One-page PDF stakeholder summary |
| `README.md` | This file — environment setup, variable configuration, run commands |

## Traceability

Every phase below maps 1:1 to a spec file (`.claude/specs/`, local-only —
see `CLAUDE.md`) and a GitHub issue.

| Phase | Rubric criterion | Marks | Spec |
|---|---|---|---|
| 1. Clinical Evaluation Pipeline | Evaluation Pipeline | 25 | `.claude/specs/01-clinical-evaluation-pipeline.md` |
| 2. Statistical Drift Detection | Drift Detection | 20 | `.claude/specs/02-statistical-drift-detection.md` |
| 3. Token Cost & Efficiency Analysis | Cost Analysis | 20 | `.claude/specs/03-token-cost-efficiency-analysis.md` |
| 4. FastAPI Web Dashboard | Dashboard & Monitoring | 20 | `.claude/specs/04-fastapi-observability-dashboard.md` |
| 5. Executive Summary | Stakeholder Summary | 15 | `.claude/specs/05-executive-summary-pdf.md` |
| 6. Repo/docs packaging | (cuts across all above) | — | `.claude/specs/06-deliverables-repo-and-docs.md` |

**Total: 100 marks.**

## NCA-GENL certification alignment

| Domain | Where it's exercised |
|---|---|
| Domain 1 — Generative AI Fundamentals | Phase 1: evaluation methodology, prompting technique comparison (`wk3/thursday/prompt_cost_analysis.py` lineage) |
| Domain 2 — LLM Operational Capabilities | Phase 1 (systematic quality measurement), Phase 2 (drift/monitoring), Phase 3 (cost/efficiency optimization) |
| Domain 3 — Deployment and Production Systems | Phase 4 (dashboarding/observability), Phase 5 (production stakeholder reporting), Spec 06 (repo/deployment hygiene) |

## Scalability — extending this repo in future weeks

The layout is deliberately flat and phase-scoped so a future capstone can
add to it without restructuring what's already graded:

- **New phase** -> a new top-level folder (`phase-N-*/`) + a new
  `.claude/specs/0N-*.md` + a new GitHub issue, following the exact pattern
  of Phases 1-5.
- **New dashboard panel** -> a new module under `dashboard/routers/` +
  template, registered in `dashboard/app.py`; existing routers are
  untouched.
- **New system under test** -> add a case to
  `evaluation/system_under_test.py`'s backend dispatch (keyed by
  `SYSTEM_UNDER_TEST_MODE`) — Phases 2-5 already consume Phase 1's output
  format, so they need no changes.
- **Moving toward a real production API** -> `dashboard/app.py` is already
  a FastAPI app; promoting it (auth, a real database instead of CSV/JSONL
  files, a deployed Prometheus/Grafana stack) is additive, not a rewrite —
  same "seam" philosophy as `wk2_capstone_project/src/afyaplus_agent/pipeline.py`.
