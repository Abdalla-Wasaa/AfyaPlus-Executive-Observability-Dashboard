## Summary

<!-- What does this PR do and why? Link the issue it closes. -->

Closes #

## Changes

-

## Testing

- [ ] `pytest` passes locally
- [ ] Manually ran the affected phase's entry point (`evaluation/run_evaluation.py`,
      `drift/run_drift_pipeline.py`, `cost/run_cost_analysis.py`, or
      `uvicorn dashboard.app:app`) and confirmed the expected artifact/output

## Compliance checklist

- [ ] No raw PII is logged, printed, or written into evaluation/drift/cost artifacts
- [ ] No secrets committed (`.env`, API keys)
- [ ] `.claude/`, `CLAUDE.md`, `AGENTS.md` are not part of this diff
- [ ] Generated deliverable artifact(s) for this phase are included and up to date
      (`full_evaluation_results.csv`, `drift/monthly_reports/*.html`, cost CSVs,
      or `executive_summary.pdf`, as applicable)
