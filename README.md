# AfyaPlus Executive Observability Dashboard — Week 3 Capstone

A production-observability layer for the AfyaPlus clinical agent: a
clinical evaluation pipeline, statistical drift detection, token cost &
efficiency analysis, and a FastAPI executive dashboard, backed by
quantitative artifacts and summarized in a one-page stakeholder PDF.

> **Status: all 5 phases implemented and verified end-to-end** against the
> real Week 2 AfyaPlus agent and live OpenRouter/Ollama Cloud APIs — not
> mocked. See [Results snapshot](#results-snapshot) for real numbers from
> the committed artifacts, and [Traceability](#traceability) for how each
> phase maps to its spec (`.claude/specs/0N-*.md`, local-only) and GitHub
> issue.

## Results snapshot

From the artifacts actually committed in this repo (regenerate any of them
with the commands in [Run commands](#run-commands-per-phase)):

- **Quality (Phase 1):** 12 questions x 2 systems = 24 evaluated rows.
  `wk2_agent` (the real Week 2 RAG agent) averaged **4.50/5** on the LLM
  judge vs **3.14/5** for a generic `gpt-4o-mini` call with no retrieval —
  e.g. the generic model hallucinated "21 leave days" for AfyaPlus's leave
  policy, where `wk2_agent` correctly retrieved "30". Overall quality-gate
  pass rate: **45.8%** (11/24) — gates require ROUGE-L, token-F1, judge
  score, *and* groundedness to all clear their thresholds simultaneously,
  so a correct-but-differently-phrased answer can still fail on lexical
  overlap alone. One real retrieval gap was also surfaced: `wk2_agent`
  refused to answer the Data Protection Act consent question (its
  similarity-cutoff guard triggered a false negative) even though that PDF
  does cover consent — a concrete tuning recommendation for Week 2's
  `RETRIEVAL_TOP_K`/similarity threshold on legal-document content.
- **Drift (Phase 2):** across the 3 simulated monthly snapshots, dataset
  drift severity rose from 80% to 100% of monitored columns, and the
  ROUGE-L column's p-value shrank from `4.7e-05` to `3.2e-33` — drift
  compounding, not noise.
- **Cost (Phase 3):** `wk2_agent`'s marginal per-request cost is $0
  (Ollama Cloud is flat-rate), but its average latency (7.6s, driven by
  120b-cloud tool-calling) exceeds the 5s ceiling used here — so the
  savings analysis correctly reports this as a **latency problem, not a
  cost problem**, rather than recommending a model swap that would also
  regress quality.
- **Tests:** 29 tests across metrics, quality gates, drift alerting, cost
  savings logic, dashboard data-loading, and PDF generation — all
  synthetic/unit-level (no live API calls required to run `pytest`).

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
├── full_evaluation_results.csv     # Phase 1 output (repo root, per checklist)
├── executive_summary.pdf           # Phase 5 output (repo root, per checklist)
├── evaluation/                     # Phase 1 — see evaluation/README.md
│   ├── dataset.py  metrics.py  judge.py
│   ├── system_under_test.py  _wk2_agent_driver.py
│   ├── quality_gates.py  run_evaluation.py
├── drift/                          # Phase 2 — see drift/README.md
│   ├── reference_snapshot.py  production_simulator.py
│   ├── drift_pipeline.py  alerting.py  trend_table.py  run_drift_pipeline.py
│   ├── monthly_reports/               # 3x drift_report_<month>.html
│   ├── drift_trend_table.csv
│   └── drift_alerts.jsonl
├── cost/                           # Phase 3 — see cost/README.md
│   ├── pricing.py  cost_tracker.py  projection.py  savings_analysis.py
│   ├── run_cost_analysis.py
│   └── *.csv, savings_recommendation.json
├── dashboard/                      # Phase 4 — see dashboard/README.md
│   ├── app.py  data.py
│   ├── routers/  (health, quality, drift, cost)
│   └── templates/index.html
├── reports/                        # Phase 5 — generate_summary.py (writes to repo root)
├── shared/                         # cross-cutting config.py, schemas.py
├── data/
│   ├── reference/                     # Phase 2 baseline snapshot
│   └── production/                    # Phase 2 monthly snapshots
└── tests/                          # 29 tests, no live API calls required
```

`dashboard/monitoring/` (an optional docker-compose Prometheus/Grafana
stack, adapted from `wk3/tuesday/`) is intentionally **not** built —
`/metrics` already exposes everything such a stack would scrape, so it's a
drop-in addition when actually needed, not required to satisfy this
capstone's Dashboard & Monitoring rubric item.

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
| Phase 3 — cost | `USD_TO_KSH`, `DAILY_BUDGET_LIMIT_USD`, `COST_PROJECTION_DAYS`, `COST_LOG_FILE`, `ASSUMED_DAILY_REQUEST_VOLUME` (documented assumption — no live production traffic exists yet) |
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

| Folder / file | Contains | Status |
|---|---|---|
| `/evaluation` | Evaluation scripts + `full_evaluation_results.csv` (24 rows, repo root) | done |
| `/drift` | Drift pipeline scripts + 3 monthly HTML reports | done — `drift/monthly_reports/drift_report_{2026-05,2026-06,2026-07}.html` |
| `/cost` | Cost tracking scripts + CSV outputs | done — `cost_summary.csv`, `thirty_day_projection.csv`, `savings_analysis.csv`, `prompt_technique_savings.csv` |
| `/dashboard` | FastAPI app + instructions | done — verified live via `uvicorn` + `curl` against all routes |
| `executive_summary.pdf` | One-page PDF stakeholder summary | done — 1 page, verified via `pypdf` page count |
| `README.md` | This file — environment setup, variable configuration, run commands | done |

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
