"""PDF intelligence-report generation (ReportLab)."""
from __future__ import annotations

import io
import datetime as dt

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

from app.auth import get_current_user
from app.ml.forecasting import forecast_crime
from app.ml.hotspots import detect_hotspots
from app.ml.insights import generate_insights
from app.ml.recommendations import generate_recommendations
from app.ml.risk_scoring import score_areas
from app.models import User
from app.utils.deps import authorize_dataset, resolve_dataset

router = APIRouter(prefix="/api/reports", tags=["reports"])

# Brand palette.
NAVY = colors.HexColor("#0F172A")
BLUE = colors.HexColor("#3B82F6")
SLATE = colors.HexColor("#334155")
MUTED = colors.HexColor("#64748B")
DANGER = colors.HexColor("#EF4444")


def _styles():
    ss = getSampleStyleSheet()
    ss.add(ParagraphStyle("CoverTitle", parent=ss["Title"], fontSize=26,
                          textColor=NAVY, spaceAfter=6))
    ss.add(ParagraphStyle("CoverSub", parent=ss["Normal"], fontSize=12,
                          textColor=MUTED, spaceAfter=2))
    ss.add(ParagraphStyle("H2", parent=ss["Heading2"], textColor=BLUE,
                          fontSize=15, spaceBefore=14, spaceAfter=8))
    ss.add(ParagraphStyle("Body", parent=ss["Normal"], fontSize=10.5,
                          leading=15, textColor=colors.HexColor("#1E293B")))
    return ss


@router.get("/{dataset_id}/pdf")
def generate_pdf(dataset_id: str, user: User = Depends(get_current_user)):
    dataset_id = authorize_dataset(dataset_id, user)
    df = resolve_dataset(dataset_id)
    insights = generate_insights(df)
    risk = score_areas(df, top_n=10)
    recs = generate_recommendations(df, insights, risk)
    hotspots = detect_hotspots(df, "dbscan")
    forecast = forecast_crime(df, horizon=30)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm,
        leftMargin=2 * cm, rightMargin=2 * cm,
        title="Crime Intelligence Report",
    )
    ss = _styles()
    el = []

    # --- Cover ---
    el.append(Spacer(1, 1.5 * cm))
    el.append(Paragraph("Crime Intelligence Report", ss["CoverTitle"]))
    el.append(Paragraph("AI Crime Intelligence &amp; Hotspot Prediction System",
                        ss["CoverSub"]))
    el.append(Paragraph(
        f"Generated: {dt.datetime.now().strftime('%d %B %Y, %H:%M')}", ss["CoverSub"]))
    el.append(Paragraph(f"Prepared by: {user.full_name} ({user.role.title()})",
                        ss["CoverSub"]))
    el.append(Paragraph(f"Records analyzed: {insights['total_crimes']:,}",
                        ss["CoverSub"]))
    el.append(Spacer(1, 0.8 * cm))

    # --- Executive summary ---
    el.append(Paragraph("1. Executive Summary", ss["H2"]))
    el.append(Paragraph(insights["executive_summary"], ss["Body"]))
    el.append(Spacer(1, 0.3 * cm))

    # --- Key statistics ---
    el.append(Paragraph("2. Key Statistics", ss["H2"]))
    stat_rows = [
        ["Metric", "Value"],
        ["Total crimes", f"{insights['total_crimes']:,}"],
        ["Most common crime", insights["most_common_crime"]],
        ["Highest-activity area", insights["most_dangerous_area"]],
        ["Night-time share", f"{insights['night_vs_day']['night_share']}%"],
        ["Weekend share", f"{insights['weekend_vs_weekday']['weekend_share']}%"],
        ["Overall risk index", f"{risk.get('overall_risk_index', 0)}/100 "
                               f"({risk.get('overall_category', 'N/A')})"],
        ["Trend", f"{insights['trend']['direction'].title()} "
                  f"({insights['trend']['change_pct']:+}%)"],
    ]
    el.append(_table(stat_rows, ss))

    # --- Hotspot analysis ---
    el.append(Paragraph("3. Hotspot Analysis (DBSCAN)", ss["H2"]))
    if hotspots.get("available") and hotspots["clusters"]:
        rows = [["#", "Area", "Incidents", "Radius (km)", "Severity", "Confidence"]]
        for i, c in enumerate(hotspots["clusters"][:8], 1):
            rows.append([str(i), c["dominant_area"], str(c["size"]),
                         f"{c['radius_km']}", c["severity"], f"{c['confidence']:.0%}"])
        el.append(_table(rows, ss))
    else:
        el.append(Paragraph(hotspots.get("message", "No hotspots available."),
                            ss["Body"]))

    # --- Risk assessment ---
    el.append(Paragraph("4. Area Risk Assessment", ss["H2"]))
    if risk.get("available"):
        rows = [["Area", "Risk Score", "Category", "Incidents", "Top Crime"]]
        for a in risk["areas"][:8]:
            rows.append([a["area"], f"{a['risk_score']}", a["category"],
                         str(a["incident_count"]), a["top_crime"]])
        el.append(_table(rows, ss))

    # --- Forecast ---
    _fc_title = ("5. Multi-Year Forecast" if forecast.get("granularity") == "year"
                 else "5. 30-Day Forecast")
    el.append(Paragraph(_fc_title, ss["H2"]))
    if forecast.get("available"):
        el.append(Paragraph(forecast["explanation"], ss["Body"]))
    else:
        el.append(Paragraph(forecast.get("message", "Forecast unavailable."), ss["Body"]))

    # --- Recommendations ---
    el.append(Paragraph("6. Patrol Recommendations", ss["H2"]))
    for i, r in enumerate(recs[:8], 1):
        el.append(Paragraph(
            f"<b>{i}. [{r['priority']}] {r['title']}</b><br/>{r['action']}<br/>"
            f"<font color='#64748B'><i>Why: {r['reason']}</i></font>",
            ss["Body"]))
        el.append(Spacer(1, 0.2 * cm))

    el.append(Spacer(1, 0.6 * cm))
    el.append(Paragraph(
        "<font color='#94A3B8' size=8>This report was generated automatically by the "
        "AI Crime Intelligence System. Predictions are probabilistic decision-support "
        "tools and should complement, not replace, professional judgement.</font>",
        ss["Body"]))

    doc.build(el)
    buf.seek(0)
    filename = f"crime_intelligence_report_{dataset_id}.pdf"
    return StreamingResponse(
        buf, media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


def _table(rows, ss) -> Table:
    t = Table(rows, hAlign="LEFT", repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#F1F5F9")]),
        ("GRID", (0, 0), (-1, -1), 0.5, SLATE),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return t
