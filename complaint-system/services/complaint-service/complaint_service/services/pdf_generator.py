"""Official per-organization complaint PDF via ReportLab (FR-15). Synchronous;
call from a worker thread."""

from __future__ import annotations

from pathlib import Path


def build_pdf(path: Path, *, org_name: str, complaint, citizen) -> Path:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    path.parent.mkdir(parents=True, exist_ok=True)

    navy = colors.HexColor("#1F4E79")
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("cs_title", parent=styles["Title"], textColor=navy, fontSize=18, spaceAfter=2)
    subtitle = ParagraphStyle("cs_sub", parent=styles["Heading3"], textColor=colors.grey, fontSize=11)
    section = ParagraphStyle("cs_section", parent=styles["Heading2"], textColor=navy, fontSize=12, spaceBefore=8)
    body = styles["BodyText"]

    def kv_table(rows: list[list[str]]) -> Table:
        table = Table(rows, colWidths=[42 * mm, 120 * mm])
        table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EFF4FA")),
                ("TEXTCOLOR", (0, 0), (0, -1), navy),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D0D7E2")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ])
        )
        return table

    doc = SimpleDocTemplate(
        str(path), pagesize=A4,
        topMargin=18 * mm, bottomMargin=18 * mm, leftMargin=18 * mm, rightMargin=18 * mm,
        title=f"Complaint {complaint.complaint_id}",
    )
    story: list = [
        Paragraph(org_name, title_style),
        Paragraph("Official Complaint Form", subtitle),
        Spacer(1, 5 * mm),
    ]

    if complaint.emergency:
        warn = ParagraphStyle("cs_warn", parent=body, textColor=colors.red, fontSize=10, fontName="Helvetica-Bold")
        story.append(Paragraph(
            "EMERGENCY — Suspected gas leak. Evacuate immediately, do not switch anything "
            "on/off, and call the emergency helpline. Logged as CRITICAL.", warn))
        story.append(Spacer(1, 4 * mm))

    created = complaint.created_at.strftime("%Y-%m-%d %H:%M UTC") if complaint.created_at else "-"
    story.append(kv_table([
        ["Complaint ID", complaint.complaint_id],
        ["Date", created],
        ["Type", complaint.type_label or complaint.type],
        ["Priority", complaint.priority],
        ["Status", complaint.status],
    ]))

    story.append(Paragraph("Complainant", section))
    story.append(kv_table([
        ["Name", citizen.name],
        ["Phone", citizen.phone],
        ["Email", citizen.email or "-"],
    ]))

    story.append(Paragraph("Description", section))
    story.append(Paragraph(complaint.description, body))

    if complaint.location_address:
        story.append(Paragraph("Location", section))
        story.append(Paragraph(complaint.location_address, body))

    if complaint.fields:
        story.append(Paragraph("Details", section))
        rows = [[str(f.get("label") or f.get("name")), str(f.get("value", ""))] for f in complaint.fields]
        details = Table(rows, colWidths=[62 * mm, 100 * mm])
        details.setStyle(
            TableStyle([
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D0D7E2")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ])
        )
        story.append(details)

    story.append(Spacer(1, 10 * mm))
    footer = ParagraphStyle("cs_foot", parent=body, fontSize=8, textColor=colors.grey)
    story.append(Paragraph(
        "This is a system-generated complaint form. Track the status anytime using your Complaint ID.",
        footer))

    doc.build(story)
    return path
