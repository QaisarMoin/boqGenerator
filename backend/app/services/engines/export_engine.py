import io
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.models.audit import ValidationException
from app.models.boq import BOQItem, BOQReport
from app.models.element import ExtractedElement
from app.models.project import Project


def export_boq_to_excel(db: Session, report: BOQReport) -> bytes:
    """OpenPyXL multi-sheet BOQ Excel export with live Excel formulas & full traceability (Slide 12)."""
    project = db.query(Project).filter(Project.id == report.project_id).first()
    items = db.query(BOQItem).filter(BOQItem.report_id == report.id).order_by(BOQItem.id).all()
    exceptions = db.query(ValidationException).filter(ValidationException.project_id == report.project_id).all()
    element_ids = [it.element_id for it in items if it.element_id]
    elements = (
        db.query(ExtractedElement).filter(ExtractedElement.id.in_(element_ids)).all()
        if element_ids
        else []
    )

    wb = Workbook()

    # Sheet 1: Executive Summary
    ws_sum = wb.active
    ws_sum.title = "Executive Summary"
    header_fill = PatternFill("solid", fgColor="0F172A")
    header_font = Font(color="FFFFFF", bold=True, size=12)

    ws_sum["A1"] = f"{project.client_name if project else 'August Tower'} — AI-Powered Automated BOQ"
    ws_sum["A1"].font = Font(bold=True, size=15)
    summary_rows = [
        ("Project Name", project.name if project else ""),
        ("Project Code", project.code if project else ""),
        ("BOQ Version", report.report_version),
        ("Approval Status", report.status.upper()),
        ("Approved By", report.approved_by or "Pending Engineer Approval"),
        ("Currency", report.currency),
        ("Total Estimated Cost", report.total_amount),
        ("Calculated Scope Items", report.calculated_scope_count),
        ("Unresolved Scope Items", report.unresolved_scope_count),
        ("Scope Coverage (%)", report.coverage_pct),
    ]
    for idx, (k, v) in enumerate(summary_rows, start=3):
        ws_sum[f"A{idx}"] = k
        ws_sum[f"A{idx}"].font = Font(bold=True)
        ws_sum[f"B{idx}"] = v
    ws_sum.column_dimensions["A"].width = 28
    ws_sum.column_dimensions["B"].width = 40

    # Sheet 2: Detailed BOQ
    ws_boq = wb.create_sheet("Detailed BOQ")
    headers = [
        "Sr.",
        "Material Code",
        "Work Item",
        "Description",
        "Unit",
        "Net Qty",
        "Wastage %",
        "Wastage Qty",
        "Purchase Qty",
        "Rate",
        "Rate Version",
        "Rate Basis",
        "Amount",
        "Source Drawing",
        "Page",
        "Formula Applied",
        "Status",
    ]
    ws_boq.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws_boq.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    for sr, item in enumerate(items, start=1):
        row_num = sr + 1
        ws_boq.append(
            [
                sr,
                item.material_code,
                item.work_item,
                item.description,
                item.unit,
                round(item.net_qty, 3),
                round(item.wastage_pct, 2),
                f"=ROUND(F{row_num}*G{row_num}/100, 3)",
                f"=ROUND(F{row_num}+H{row_num}, 3)",
                round(item.rate_snapshot, 2),
                item.rate_version,
                item.rate_basis,
                f"=ROUND(I{row_num}*J{row_num}, 2)",
                item.source_drawing_number,
                item.source_page,
                item.formula_used,
                item.status,
            ]
        )

    if items:
        total_row = len(items) + 2
        ws_boq[f"L{total_row}"] = "TOTAL"
        ws_boq[f"L{total_row}"].font = Font(bold=True)
        ws_boq[f"M{total_row}"] = f"=SUM(M2:M{total_row - 1})"
        ws_boq[f"M{total_row}"].font = Font(bold=True)

    for col in ws_boq.columns:
        max_len = max(len(str(c.value or "")) for c in col)
        ws_boq.column_dimensions[col[0].column_letter].width = min(max(max_len + 4, 12), 42)

    # Sheet 3: Traceability & Elements
    ws_el = wb.create_sheet("Extracted Elements")
    el_headers = ["Element ID", "Type", "Material Code", "Length (mm)", "Width (mm)", "Count", "Method", "Confidence", "Status", "CAD/PDF Ref"]
    ws_el.append(el_headers)
    for col_idx in range(1, len(el_headers) + 1):
        c = ws_el.cell(row=1, column=col_idx)
        c.fill = header_fill
        c.font = header_font
    for el in elements:
        ws_el.append(
            [
                el.element_id,
                el.element_type,
                el.material_code or "",
                el.length_mm,
                el.width_mm,
                el.count,
                el.extraction_method,
                el.confidence,
                el.status,
                el.cad_entity_ref,
            ]
        )

    # Sheet 4: Exceptions Queue
    ws_exc = wb.create_sheet("Validation Exceptions")
    exc_headers = ["Type", "Severity", "Message", "Resolved", "Resolution Note"]
    ws_exc.append(exc_headers)
    for col_idx in range(1, len(exc_headers) + 1):
        c = ws_exc.cell(row=1, column=col_idx)
        c.fill = header_fill
        c.font = header_font
    for ex in exceptions:
        ws_exc.append([ex.exception_type, ex.severity, ex.message, "Yes" if ex.resolved else "No", ex.resolution_note])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_boq_to_pdf(db: Session, report: BOQReport) -> bytes:
    """ReportLab formatted engineering BOQ PDF report (Slide 12)."""
    project = db.query(Project).filter(Project.id == report.project_id).first()
    items = db.query(BOQItem).filter(BOQItem.report_id == report.id).order_by(BOQItem.id).all()

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=24, rightMargin=24, topMargin=24, bottomMargin=24)
    styles = getSampleStyleSheet()
    story = []

    title = f"{project.client_name if project else 'August Tower'} — Automated BOQ Report ({report.report_version})"
    story.append(Paragraph(title, styles["Title"]))
    story.append(
        Paragraph(
            f"Project: {project.name if project else ''} | Status: <b>{report.status.upper()}</b> | "
            f"Coverage: <b>{report.coverage_pct}%</b> | Total: <b>{report.currency} {report.total_amount:,.2f}</b>",
            styles["Normal"],
        )
    )
    story.append(Spacer(1, 14))

    table_data = [
        ["#", "Code", "Description", "Unit", "Net Qty", "Wastage%", "Purchase Qty", "Rate", "Amount", "Drawing", "Formula"]
    ]
    for idx, item in enumerate(items, start=1):
        table_data.append(
            [
                str(idx),
                item.material_code or "-",
                item.description[:36],
                item.unit,
                f"{item.net_qty:.2f}",
                f"{item.wastage_pct:.1f}%",
                f"{item.purchase_qty:.2f}",
                f"{item.rate_snapshot:,.2f}",
                f"{item.amount:,.2f}",
                f"{item.source_drawing_number} P{item.source_page}",
                item.formula_used[:30],
            ]
        )
    table_data.append(["", "", "TOTAL ESTIMATED COST", "", "", "", "", "", f"{report.currency} {report.total_amount:,.2f}", "", ""])

    t = Table(table_data, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#e2e8f0")),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("ALIGN", (4, 1), (8, -1), "RIGHT"),
            ]
        )
    )
    story.append(t)
    story.append(Spacer(1, 16))
    story.append(
        Paragraph(
            f"Approved By: {report.approved_by or 'Draft — Pending Engineer Sign-Off'} | "
            "Note: Calculations generated deterministically from verified engineering rules and rate snapshots.",
            styles["Italic"],
        )
    )

    doc.build(story)
    return buf.getvalue()
