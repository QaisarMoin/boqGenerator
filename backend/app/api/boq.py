from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit import AuditLog
from app.models.boq import BOQItem, BOQReport
from app.models.element import ExtractedElement
from app.models.project import Drawing, Project
from app.models.qto import QTOCalculation
from app.services.engines.costing_engine import calculate_line_cost, resolve_approved_rate
from app.services.engines.export_engine import export_boq_to_excel, export_boq_to_pdf
from app.services.engines.qto_engine import calculate_element_qto
from app.services.engines.validation_engine import normalize_unit, run_project_validation

router = APIRouter(prefix="/api/boq", tags=["BOQ Reports"])


class ApproveBOQRequest(BaseModel):
    approved_by: str = "Senior Civil Engineer"
    notes: str = ""


@router.post("/generate/{project_id}", status_code=201)
def generate_boq_report(project_id: int, title: str = "Automated Draft BOQ", db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    run_project_validation(db, project_id)

    drawings = (
        db.query(Drawing)
        .filter(Drawing.project_id == project_id, Drawing.is_latest_approved == True)  # noqa: E712
        .all()
    )
    drawing_map = {d.id: d for d in drawings}
    drawing_ids = list(drawing_map.keys())
    elements = (
        db.query(ExtractedElement)
        .filter(ExtractedElement.drawing_id.in_(drawing_ids), ExtractedElement.status != "rejected")
        .order_by(ExtractedElement.id)
        .all()
        if drawing_ids
        else []
    )

    existing_count = db.query(BOQReport).filter(BOQReport.project_id == project_id).count()
    report = BOQReport(
        project_id=project_id,
        report_version=f"v{existing_count + 1}",
        title=title,
        status="draft",
        currency="INR",
        created_by="boq_engine",
    )
    db.add(report)
    db.flush()

    total_amount = 0.0
    calculated_scope = 0
    unresolved_scope = 0

    for el in elements:
        drawing = drawing_map.get(el.drawing_id)
        rate_info = resolve_approved_rate(db, el.material_code)
        if rate_info["rate_found"]:
            item_master = rate_info["item"]
            rate_master = rate_info["rate"]
            wastage_pct = rate_master.wastage_pct
            rate_basis = rate_master.rate_basis
            unit_rate = rate_master.unit_rate
            rate_version = rate_master.rate_version
            desc = item_master.description
        else:
            wastage_pct = 0.0
            rate_basis = "material_only"
            unit_rate = 0.0
            rate_version = "unmapped"
            desc = el.label or el.element_id

        qto_res = calculate_element_qto(
            {
                "work_category": el.work_category,
                "length_mm": el.length_mm,
                "width_mm": el.width_mm,
                "height_mm": el.height_mm,
                "thickness_mm": el.thickness_mm,
                "diameter_mm": el.diameter_mm,
                "count": el.count,
                "opening_area_m2": el.opening_area_m2,
                "polygon_coords_mm": el.polygon_coords_mm,
            },
            wastage_pct=wastage_pct,
            rate_basis=rate_basis,
        )

        # Save QTO audit record
        db.add(
            QTOCalculation(
                element_id=el.id,
                rule_code=qto_res["rule_code"],
                formula_version=qto_res["formula_version"],
                inputs_json=qto_res["inputs_json"],
                gross_qty=qto_res["gross_qty"],
                deduction_qty=qto_res["deduction_qty"],
                net_qty=qto_res["net_qty"],
                wastage_pct=qto_res["wastage_pct"],
                wastage_qty=qto_res["wastage_qty"],
                purchase_qty=qto_res["purchase_qty"],
                unit=qto_res["unit"],
                calculation_notes=qto_res["formula_used"],
            )
        )

        unit_mismatch = rate_info["rate_found"] and (
            normalize_unit(rate_info["item"].unit) != normalize_unit(qto_res["unit"])
        )

        if not rate_info["rate_found"]:
            item_status = "unresolved_rate"
            amount = 0.0
            unresolved_scope += 1
        elif qto_res["net_qty"] <= 0 or unit_mismatch:
            item_status = "unresolved_dimension"
            amount = 0.0
            unresolved_scope += 1
        else:
            item_status = "calculated"
            amount = calculate_line_cost(qto_res["purchase_qty"], unit_rate)
            total_amount += amount
            calculated_scope += 1

        db.add(
            BOQItem(
                report_id=report.id,
                element_id=el.id,
                drawing_id=el.drawing_id,
                material_code=el.material_code or "UNMAPPED",
                work_item=el.work_category,
                description=desc,
                unit=qto_res["unit"],
                net_qty=qto_res["net_qty"],
                wastage_pct=qto_res["wastage_pct"],
                wastage_qty=qto_res["wastage_qty"],
                purchase_qty=qto_res["purchase_qty"],
                rate_snapshot=unit_rate,
                rate_version=rate_version,
                rate_basis=rate_basis,
                amount=amount,
                source_drawing_number=drawing.drawing_number if drawing else "",
                source_page=el.source_page,
                formula_used=qto_res["formula_used"],
                status=item_status,
                audit_metadata={
                    "element_code": el.element_id,
                    "cad_entity_ref": el.cad_entity_ref,
                    "extraction_method": el.extraction_method,
                    "confidence": el.confidence,
                    "inputs": qto_res["inputs_json"],
                },
            )
        )

    total_scope = calculated_scope + unresolved_scope
    report.total_amount = round(total_amount, 2)
    report.calculated_scope_count = calculated_scope
    report.unresolved_scope_count = unresolved_scope
    report.coverage_pct = round((calculated_scope / total_scope) * 100.0, 2) if total_scope > 0 else 0.0

    db.add(
        AuditLog(
            project_id=project_id,
            entity_type="boq_report",
            entity_id=str(report.id),
            action="draft_boq_generated",
            actor="boq_engine",
            after_state={
                "version": report.report_version,
                "total_amount": report.total_amount,
                "coverage_pct": report.coverage_pct,
            },
        )
    )
    db.commit()
    db.refresh(report)
    return {
        "report_id": report.id,
        "version": report.report_version,
        "status": report.status,
        "total_amount": report.total_amount,
        "coverage_pct": report.coverage_pct,
    }


@router.get("/reports/{report_id}")
def get_boq_report(report_id: int, db: Session = Depends(get_db)):
    report = db.query(BOQReport).filter(BOQReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="BOQ Report not found")
    items = db.query(BOQItem).filter(BOQItem.report_id == report_id).order_by(BOQItem.id).all()
    return {
        "id": report.id,
        "project_id": report.project_id,
        "report_version": report.report_version,
        "title": report.title,
        "status": report.status,
        "currency": report.currency,
        "total_amount": report.total_amount,
        "calculated_scope_count": report.calculated_scope_count,
        "unresolved_scope_count": report.unresolved_scope_count,
        "coverage_pct": report.coverage_pct,
        "notes": report.notes,
        "created_by": report.created_by,
        "approved_by": report.approved_by,
        "approved_at": report.approved_at,
        "created_at": report.created_at,
        "items": [
            {
                "id": it.id,
                "element_id": it.element_id,
                "drawing_id": it.drawing_id,
                "material_code": it.material_code,
                "work_item": it.work_item,
                "description": it.description,
                "unit": it.unit,
                "net_qty": it.net_qty,
                "wastage_pct": it.wastage_pct,
                "wastage_qty": it.wastage_qty,
                "purchase_qty": it.purchase_qty,
                "rate_snapshot": it.rate_snapshot,
                "rate_version": it.rate_version,
                "rate_basis": it.rate_basis,
                "amount": it.amount,
                "source_drawing_number": it.source_drawing_number,
                "source_page": it.source_page,
                "formula_used": it.formula_used,
                "status": it.status,
                "audit_metadata": it.audit_metadata,
            }
            for it in items
        ],
    }


@router.post("/reports/{report_id}/approve")
def approve_boq_report(report_id: int, payload: ApproveBOQRequest, db: Session = Depends(get_db)):
    report = db.query(BOQReport).filter(BOQReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="BOQ Report not found")

    report.status = "approved"
    report.approved_by = payload.approved_by
    report.approved_at = datetime.now(timezone.utc)
    if payload.notes:
        report.notes = payload.notes

    db.add(
        AuditLog(
            project_id=report.project_id,
            entity_type="boq_report",
            entity_id=str(report.id),
            action="boq_approved_by_engineer",
            actor=payload.approved_by,
            after_state={"status": "approved", "total_amount": report.total_amount},
        )
    )
    db.commit()
    return {"report_id": report.id, "status": report.status, "approved_by": report.approved_by}


@router.get("/reports/{report_id}/export/excel")
def download_boq_excel(report_id: int, db: Session = Depends(get_db)):
    report = db.query(BOQReport).filter(BOQReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="BOQ Report not found")
    xlsx_bytes = export_boq_to_excel(db, report)
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="BOQ_{report.project_id}_{report.report_version}.xlsx"'},
    )


@router.get("/reports/{report_id}/export/pdf")
def download_boq_pdf(report_id: int, db: Session = Depends(get_db)):
    report = db.query(BOQReport).filter(BOQReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="BOQ Report not found")
    pdf_bytes = export_boq_to_pdf(db, report)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="BOQ_{report.project_id}_{report.report_version}.pdf"'},
    )
