from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit import AuditLog
from app.models.element import ExtractedElement
from app.models.project import Drawing
from app.services.engines.validation_engine import run_project_validation

router = APIRouter(prefix="/api/elements", tags=["Extracted Elements"])


class ElementUpdate(BaseModel):
    label: str | None = None
    element_type: str | None = None
    work_category: str | None = None
    length_mm: float | None = None
    width_mm: float | None = None
    height_mm: float | None = None
    thickness_mm: float | None = None
    diameter_mm: float | None = None
    count: int | None = None
    opening_area_m2: float | None = None
    material_code: str | None = None
    status: str | None = None
    notes: str | None = None
    editor_name: str = "Senior Civil Engineer"


@router.patch("/{element_db_id}")
def update_element(element_db_id: int, payload: ElementUpdate, db: Session = Depends(get_db)):
    el = db.query(ExtractedElement).filter(ExtractedElement.id == element_db_id).first()
    if not el:
        raise HTTPException(status_code=404, detail="Element not found")

    before = {
        "length_mm": el.length_mm,
        "width_mm": el.width_mm,
        "height_mm": el.height_mm,
        "thickness_mm": el.thickness_mm,
        "count": el.count,
        "material_code": el.material_code,
        "status": el.status,
    }

    updates = payload.model_dump(exclude_unset=True, exclude={"editor_name"})
    for field, val in updates.items():
        setattr(el, field, val)

    history = list(el.engineer_correction_history or [])
    history.append(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "editor": payload.editor_name,
            "before": before,
            "after": updates,
        }
    )
    el.engineer_correction_history = history

    drawing = db.query(Drawing).filter(Drawing.id == el.drawing_id).first()
    if drawing:
        db.add(
            AuditLog(
                project_id=drawing.project_id,
                entity_type="extracted_element",
                entity_id=str(el.id),
                action="engineer_dimension_edit",
                actor=payload.editor_name,
                before_state=before,
                after_state=updates,
            )
        )
        db.commit()
        run_project_validation(db, drawing.project_id)
    else:
        db.commit()

    db.refresh(el)
    return el


@router.post("/drawing/{drawing_id}/approve-all")
def approve_all_drawing_elements(drawing_id: int, actor: str = "Senior Civil Engineer", db: Session = Depends(get_db)):
    drawing = db.query(Drawing).filter(Drawing.id == drawing_id).first()
    if not drawing:
        raise HTTPException(status_code=404, detail="Drawing not found")

    elements = db.query(ExtractedElement).filter(ExtractedElement.drawing_id == drawing_id).all()
    approved = 0
    for el in elements:
        if el.status != "rejected":
            el.status = "approved"
            approved += 1

    db.add(
        AuditLog(
            project_id=drawing.project_id,
            entity_type="drawing",
            entity_id=str(drawing_id),
            action="elements_bulk_approved",
            actor=actor,
            after_state={"approved_count": approved},
        )
    )
    db.commit()
    return {"drawing_id": drawing_id, "approved_count": approved}
