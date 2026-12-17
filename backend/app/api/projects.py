from pathlib import Path
import tempfile
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit import AuditLog, ProcessingJob, ValidationException
from app.models.boq import BOQReport
from app.models.element import ExtractedElement
from app.models.project import Drawing, Project
from app.services.storage import storage_service
from app.workers.tasks import _process_drawing_sync

router = APIRouter(prefix="/api/projects", tags=["Projects"])


class ProjectCreate(BaseModel):
    code: str
    name: str
    client_name: str = "August Tower"
    location: str = "Mumbai"
    description: str = ""
    pilot_phase: str = "03_end_to_end_mvp"


@router.get("")
def list_projects(db: Session = Depends(get_db)):
    projects = db.query(Project).order_by(Project.id.desc()).all()
    out = []
    for p in projects:
        drawings_count = db.query(Drawing).filter(Drawing.project_id == p.id).count()
        latest_boq = (
            db.query(BOQReport)
            .filter(BOQReport.project_id == p.id)
            .order_by(BOQReport.id.desc())
            .first()
        )
        open_exceptions = (
            db.query(ValidationException)
            .filter(ValidationException.project_id == p.id, ValidationException.resolved == False)  # noqa: E712
            .count()
        )
        out.append(
            {
                "id": p.id,
                "code": p.code,
                "name": p.name,
                "client_name": p.client_name,
                "location": p.location,
                "description": p.description,
                "pilot_phase": p.pilot_phase,
                "status": p.status,
                "drawings_count": drawings_count,
                "open_exceptions_count": open_exceptions,
                "latest_boq": {
                    "id": latest_boq.id,
                    "version": latest_boq.report_version,
                    "status": latest_boq.status,
                    "total_amount": latest_boq.total_amount,
                    "coverage_pct": latest_boq.coverage_pct,
                }
                if latest_boq
                else None,
                "created_at": p.created_at,
            }
        )
    return out


@router.post("", status_code=201)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)):
    if db.query(Project).filter(Project.code == payload.code).first():
        raise HTTPException(status_code=400, detail=f"Project code '{payload.code}' already exists")
    project = Project(**payload.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/{project_id}")
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    drawings = (
        db.query(Drawing)
        .filter(Drawing.project_id == project_id)
        .order_by(Drawing.id.desc())
        .all()
    )
    drawing_ids = [d.id for d in drawings]
    elements_count = (
        db.query(ExtractedElement).filter(ExtractedElement.drawing_id.in_(drawing_ids)).count()
        if drawing_ids
        else 0
    )
    boq_reports = (
        db.query(BOQReport)
        .filter(BOQReport.project_id == project_id)
        .order_by(BOQReport.id.desc())
        .all()
    )
    open_exceptions = (
        db.query(ValidationException)
        .filter(ValidationException.project_id == project_id, ValidationException.resolved == False)  # noqa: E712
        .count()
    )
    return {
        "id": project.id,
        "code": project.code,
        "name": project.name,
        "client_name": project.client_name,
        "location": project.location,
        "description": project.description,
        "pilot_phase": project.pilot_phase,
        "status": project.status,
        "elements_count": elements_count,
        "open_exceptions_count": open_exceptions,
        "drawings": [
            {
                "id": d.id,
                "drawing_number": d.drawing_number,
                "title": d.title,
                "floor": d.floor,
                "discipline": d.discipline,
                "drawing_revision": d.drawing_revision,
                "is_latest_approved": d.is_latest_approved,
                "file_name": d.file_name,
                "file_format": d.file_format,
                "page_count": d.page_count,
                "scale_text": d.scale_text,
                "is_nts": d.is_nts,
                "processing_status": d.processing_status,
                "created_at": d.created_at,
            }
            for d in drawings
        ],
        "boq_reports": [
            {
                "id": r.id,
                "report_version": r.report_version,
                "title": r.title,
                "status": r.status,
                "currency": r.currency,
                "total_amount": r.total_amount,
                "coverage_pct": r.coverage_pct,
                "calculated_scope_count": r.calculated_scope_count,
                "unresolved_scope_count": r.unresolved_scope_count,
                "approved_by": r.approved_by,
                "created_at": r.created_at,
            }
            for r in boq_reports
        ],
    }


@router.post("/{project_id}/seed-demo-drawing", status_code=201)
def seed_demo_drawing(project_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Generates and processes the August Tower Slide 9 Demo Vector PDF (5m x 4m TL-01 + FC-01 + BW-01 + DR-01)."""
    from scripts.generate_sample_drawings import generate_august_tower_demo_pdf

    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    with tempfile.TemporaryDirectory() as tmp:
        pdf_path = generate_august_tower_demo_pdf(Path(tmp) / "August_Tower_Flooring_Demo.pdf")
        raw_bytes = pdf_path.read_bytes()

    s3_key = f"projects/{project_id}/drawings/AT-INT-101_R0_August_Tower_Flooring_Demo.pdf"
    storage_service.put_bytes(s3_key, raw_bytes, content_type="application/pdf")

    db.query(Drawing).filter(
        Drawing.project_id == project_id,
        Drawing.drawing_number == "AT-INT-101",
    ).update({"is_latest_approved": False})

    drawing = Drawing(
        project_id=project_id,
        drawing_number="AT-INT-101",
        title="August Tower Typical Floor Plan (Demo)",
        floor="Level 01",
        discipline="Interior",
        drawing_revision="R0",
        is_latest_approved=True,
        file_name="August_Tower_Flooring_Demo.pdf",
        file_format="vector_pdf",
        s3_key=s3_key,
        processing_status="queued",
    )
    db.add(drawing)
    db.flush()

    job = ProcessingJob(
        drawing_id=drawing.id,
        status="queued",
        stage="demo_processing",
        progress_pct=10,
        celery_task_id="demo-sync",
    )
    db.add(job)
    db.add(
        AuditLog(
            project_id=project_id,
            entity_type="drawing",
            entity_id=str(drawing.id),
            action="demo_drawing_loaded",
            actor="engineer",
            after_state={"s3_key": s3_key},
        )
    )
    db.commit()

    metrics = _process_drawing_sync(drawing.id, job.id)
    return {"drawing_id": drawing.id, "job_id": job.id, "metrics": metrics}
