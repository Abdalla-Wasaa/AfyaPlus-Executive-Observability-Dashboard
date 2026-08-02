# Phase 5 — Executive Summary PDF

Spec: `.claude/specs/05-executive-summary-pdf.md` · Rubric: Stakeholder Summary (15 marks)

Generates `../executive_summary.pdf` (repo root) — a one-page,
quantitatively-backed stakeholder summary read directly from Phases 1-3
artifacts at generation time. Nothing on the page is hand-typed.

## Module

- `generate_summary.py` — reads `full_evaluation_results.csv`,
  `drift/drift_trend_table.csv`, `cost/*.csv`, and
  `cost/savings_recommendation.json`; renders 4 sections (quality
  snapshot, drift status + embedded matplotlib chart, cost & budget,
  recommendation) via `reportlab`. Raises a clear `RuntimeError` naming
  the missing command if an upstream phase hasn't run yet, rather than
  generating a PDF with fabricated numbers.

## Run

```bash
python -m reports.generate_summary
```

Requires Phases 1-3 to have already been run.

## Verified

Confirmed exactly 1 page via `pypdf.PdfReader`, visually inspected via a
rendered PNG — real numbers, embedded chart, and the actual Phase 3
latency finding appear in the recommendation section.

## Tests

```bash
pytest tests/test_generate_summary.py
```
