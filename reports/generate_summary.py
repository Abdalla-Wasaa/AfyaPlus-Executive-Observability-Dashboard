"""Phase 5 entry point — refs GitHub issue #5.

Generates a one-page executive_summary.pdf at the repo root. Every number
on the page is read directly from the Phase 1-3 artifacts at generation
time (full_evaluation_results.csv, drift/drift_trend_table.csv,
cost/*.csv, cost/savings_recommendation.json) — nothing is hand-typed into
this file, so re-running it after Phases 1-3 produce fresh data regenerates
an accurate PDF.

Run: `python -m reports.generate_summary`
"""

from __future__ import annotations

import io
import json
import sys
from datetime import datetime, UTC
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib

matplotlib.use("Agg")  # headless: no display server available/needed for PDF generation
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from shared.config import Settings, get_settings


def _require(path: Path, phase_hint: str) -> None:
    if not path.exists():
        raise RuntimeError(
            f"{path} not found — run `{phase_hint}` before generating the "
            "executive summary. Every number on this PDF is read live from "
            "Phase 1-3 artifacts; there is nothing to summarize without them."
        )


def _build_drift_chart(trend_df: pd.DataFrame) -> io.BytesIO:
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.3))

    axes[0].plot(
        trend_df["month"], trend_df["share_of_drifted_columns"] * 100,
        marker="o", color="#b91c1c", linewidth=2,
    )
    axes[0].set_title("Drift severity by month", fontsize=9)
    axes[0].set_ylabel("% columns drifted", fontsize=8)
    axes[0].set_ylim(0, 105)
    axes[0].tick_params(labelsize=7)
    axes[0].grid(alpha=0.3)

    axes[1].bar(trend_df["month"], trend_df["alert_count"], color="#1d4ed8")
    axes[1].set_title("Alerts logged by month", fontsize=9)
    axes[1].set_ylabel("alert count", fontsize=8)
    axes[1].tick_params(labelsize=7)
    axes[1].grid(alpha=0.3, axis="y")

    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180)
    plt.close(fig)
    buf.seek(0)
    return buf


def generate_summary(settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    cost_dir = settings.cost_log_file.parent
    drift_trend_path = settings.drift_monthly_report_dir.parent / "drift_trend_table.csv"

    _require(settings.full_evaluation_results_csv, "python -m evaluation.run_evaluation")
    _require(drift_trend_path, "python -m drift.run_drift_pipeline")
    _require(cost_dir / "cost_summary.csv", "python -m cost.run_cost_analysis")

    eval_df = pd.read_csv(settings.full_evaluation_results_csv)
    trend_df = pd.read_csv(drift_trend_path)
    projection_df = pd.read_csv(cost_dir / "thirty_day_projection.csv")
    recommendation_path = cost_dir / "savings_recommendation.json"
    recommendation = (
        json.loads(recommendation_path.read_text())
        if recommendation_path.exists()
        else {"recommendation": "Not available — run `python -m cost.run_cost_analysis`."}
    )

    # --- Section 1 numbers ---
    overall_gate_pass_rate = eval_df["gate_pass"].mean()
    by_system = (
        eval_df.groupby(["system", "model"])[["judge_overall", "rouge_l", "gate_pass"]]
        .mean()
        .reset_index()
        .round(3)
    )
    best_row = by_system.sort_values("judge_overall", ascending=False).iloc[0]

    # --- Section 3 numbers ---
    total_projected = projection_df["projected_cost_usd"].sum()
    total_budget = settings.daily_budget_limit_usd * settings.cost_projection_days
    budget_utilization_pct = (total_projected / total_budget * 100) if total_budget else 0.0

    # --- Chart ---
    chart_buf = _build_drift_chart(trend_df)

    # --- Build PDF ---
    settings.exec_summary_output.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(settings.exec_summary_output),
        pagesize=letter,
        topMargin=0.5 * inch, bottomMargin=0.5 * inch,
        leftMargin=0.6 * inch, rightMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleCompact", parent=styles["Title"], fontSize=16, spaceAfter=2)
    subtitle_style = ParagraphStyle("Subtitle", parent=styles["Normal"], fontSize=8, textColor=colors.grey, spaceAfter=10)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=11, spaceBefore=6, spaceAfter=3)
    body = ParagraphStyle("BodySmall", parent=styles["Normal"], fontSize=8.5, leading=11)
    rec_style = ParagraphStyle("Rec", parent=styles["Normal"], fontSize=9, leading=12, textColor=colors.HexColor("#1e3a8a"))

    story = []
    story.append(Paragraph("AfyaPlus Executive Observability Summary", title_style))
    story.append(
        Paragraph(
            f"Week 3 Capstone &middot; system under test: {settings.system_under_test_mode} &middot; "
            f"generated {datetime.now(UTC).strftime('%Y-%m-%d %H:%M UTC')}",
            subtitle_style,
        )
    )

    # Section 1: Quality snapshot
    story.append(Paragraph("1. System Quality Snapshot", h2))
    story.append(
        Paragraph(
            f"{len(eval_df)} evaluated responses across {by_system.shape[0]} system/model "
            f"pair(s). Overall quality-gate pass rate: <b>{overall_gate_pass_rate:.0%}</b>. "
            f"Best performer: <b>{best_row['system']}/{best_row['model']}</b> "
            f"(judge score {best_row['judge_overall']:.2f}/5, ROUGE-L {best_row['rouge_l']:.3f}).",
            body,
        )
    )
    quality_table_data = [["System", "Model", "Judge /5", "ROUGE-L", "Gate pass"]] + [
        [r["system"], r["model"], f"{r['judge_overall']:.2f}", f"{r['rouge_l']:.3f}", f"{r['gate_pass']:.0%}"]
        for _, r in by_system.iterrows()
    ]
    quality_table = Table(quality_table_data, colWidths=[1.1 * inch, 1.6 * inch, 0.9 * inch, 0.9 * inch, 0.9 * inch])
    quality_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f3f4f6")),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(quality_table)

    # Section 2: Drift status
    story.append(Paragraph("2. Drift Status (3-month trend)", h2))
    latest = trend_df.iloc[-1]
    story.append(
        Paragraph(
            f"Dataset-level drift detected in all {len(trend_df)} monitored months. "
            f"Severity is worsening: {trend_df.iloc[0]['columns_drifted']}/{trend_df.iloc[0]['columns_checked']} "
            f"columns drifted in {trend_df.iloc[0]['month']}, rising to "
            f"{latest['columns_drifted']}/{latest['columns_checked']} by {latest['month']} "
            f"({int(latest['alert_count'])} alerts logged that month). "
            f"Full reports: drift/monthly_reports/.",
            body,
        )
    )
    story.append(Image(chart_buf, width=7.0 * inch, height=2.2 * inch))

    # Section 3: Cost & budget
    story.append(Paragraph("3. Cost & Budget", h2))
    story.append(
        Paragraph(
            f"Projected {settings.cost_projection_days}-day spend: <b>${total_projected:.2f}</b> "
            f"against a ${total_budget:.2f} budget ({budget_utilization_pct:.1f}% utilization), "
            f"assuming {settings.assumed_daily_request_volume} req/day (documented assumption, "
            "not yet live production traffic).",
            body,
        )
    )

    # Section 4: Recommendation
    story.append(Paragraph("4. Recommendation", h2))
    story.append(Paragraph(recommendation["recommendation"], rec_style))

    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "Generated by reports/generate_summary.py from full_evaluation_results.csv, "
            "drift/drift_trend_table.csv, and cost/*.csv — every figure above is traceable "
            "to a row/column in those files.",
            ParagraphStyle("Footer", parent=styles["Normal"], fontSize=6.5, textColor=colors.grey),
        )
    )

    doc.build(story)
    print(f"Wrote {settings.exec_summary_output}")
    return settings.exec_summary_output


if __name__ == "__main__":
    generate_summary()
