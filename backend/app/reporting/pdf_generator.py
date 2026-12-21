import io
from typing import Any, Dict
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_pdf_report(report_data: Dict[str, Any]) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("RS_Title", parent=styles["Heading1"], textColor=colors.HexColor("#0F172A"), fontSize=18)
    h2_style = ParagraphStyle("RS_H2", parent=styles["Heading2"], textColor=colors.HexColor("#0284C7"), fontSize=12, spaceBefore=10)
    body = styles["BodyText"]

    story = [
        Paragraph("ROOTSENSE AI — Investigation Report (Level 1 Read-Only)", title_style),
        Spacer(1, 8),
        Paragraph(f"<b>Incident ID:</b> {report_data.get('incident_code')} | <b>Domain:</b> {report_data.get('domain_name')}", body),
        Paragraph(f"<b>Title:</b> {report_data.get('title')} | <b>Severity:</b> {report_data.get('severity', '').upper()} | <b>Status:</b> {report_data.get('status')}", body),
        Paragraph(f"<b>Probable Root Cause:</b> {report_data.get('probable_root_cause')}", body),
        Paragraph(f"<b>Diagnosis Confidence:</b> {round(report_data.get('confidence_score', 0) * 100, 1)}% | <b>Data Reliability:</b> {round(report_data.get('data_reliability_score', 1) * 100, 1)}%", body),
        Spacer(1, 10),
        Paragraph("Executive Summary", h2_style),
        Paragraph(report_data.get("executive_summary", "N/A"), body),
        Paragraph("Ranked Root Cause Hypotheses", h2_style),
    ]

    hyp_rows = [["Rank", "Root Cause", "Score", "Rationale"]]
    for h in report_data.get("hypotheses", [])[:5]:
        hyp_rows.append([str(h["rank"]), h["cause_name"][:45], str(h["score"]), h.get("ranking_rationale", "")[:55]])

    t = Table(hyp_rows, colWidths=[35, 190, 45, 240])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(t)

    story.append(Paragraph("Affected Components & Blast Radius", h2_style))
    br = report_data.get("blast_radius", {})
    story.append(Paragraph(f"Origin: {br.get('origin_component', 'N/A')} | Blast Radius: {br.get('blast_radius_pct', 0)}%", body))
    story.append(Paragraph(f"Directly Affected: {', '.join(br.get('directly_affected', [])) or 'None'}", body))
    story.append(Paragraph(f"Indirectly Affected: {', '.join(br.get('indirectly_affected', [])) or 'None'}", body))

    story.append(Paragraph("Recommended Human Review Steps (Read-Only)", h2_style))
    for step in report_data.get("next_steps", []):
        story.append(Paragraph(f"• {step}", body))

    story.append(Paragraph("Investigation Limitations", h2_style))
    for lim in report_data.get("limitations", []):
        story.append(Paragraph(f"• {lim}", body))

    doc.build(story)
    return buffer.getvalue()
