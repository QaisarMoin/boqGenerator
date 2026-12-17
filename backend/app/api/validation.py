from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit import AuditLog, ValidationException
from app.models.qto import CalculationRule
from app.services.engines.validation_engine import run_project_validation

router = APIRouter(prefix="/api/validation", tags=["Validation & Rules"])


class ResolveExceptionRequest(BaseModel):
    resolution_note: str = "Verified and resolved by engineer"
    resolved_by: str = "Senior Civil Engineer"


@router.post("/run/{project_id}")
def trigger_validation(project_id: int, db: Session = Depends(get_db)):
    return run_project_validation(db, project_id)


@router.get("/exceptions/{project_id}")
def list_exceptions(project_id: int, include_resolved: bool = True, db: Session = Depends(get_db)):
    q = db.query(ValidationException).filter(ValidationException.project_id == project_id)
    if not include_resolved:
        q = q.filter(ValidationException.resolved == False)  # noqa: E712
    items = q.order_by(ValidationException.resolved.asc(), ValidationException.id.desc()).all()
    return [
        {
            "id": ex.id,
            "project_id": ex.project_id,
            "drawing_id": ex.drawing_id,
            "element_id": ex.element_id,
            "exception_type": ex.exception_type,
            "severity": ex.severity,
            "message": ex.message,
            "details_json": ex.details_json,
            "resolved": ex.resolved,
            "resolution_note": ex.resolution_note,
            "resolved_by": ex.resolved_by,
            "created_at": ex.created_at,
        }
        for ex in items
    ]


@router.post("/exceptions/{exception_id}/resolve")
def resolve_exception(exception_id: int, payload: ResolveExceptionRequest, db: Session = Depends(get_db)):
    ex = db.query(ValidationException).filter(ValidationException.id == exception_id).first()
    if not ex:
        raise HTTPException(status_code=404, detail="Exception not found")
    ex.resolved = True
    ex.resolution_note = payload.resolution_note
    ex.resolved_by = payload.resolved_by
    db.commit()
    return {"id": ex.id, "resolved": True}


@router.get("/rules")
def list_calculation_rules(db: Session = Depends(get_db)):
    return db.query(CalculationRule).order_by(CalculationRule.id).all()


@router.get("/audit-logs/{project_id}")
def list_audit_logs(project_id: int, db: Session = Depends(get_db)):
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.project_id == project_id)
        .order_by(AuditLog.id.desc())
        .limit(100)
        .all()
    )
    return logs
