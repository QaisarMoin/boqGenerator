from pathlib import Path
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Response, UploadFile
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.audit import AuditLog, ProcessingJob
from app.models.element import ExtractedElement
from app.models.project import Drawing, Project
from app.services.storage import storage_service
from app.workers.tasks import _process_drawing_sync, process_drawing_task

router = APIRouter(prefix="/api/drawings", tags=["Drawings"])


def _enqueue_or_run(drawing_id: int, job_id: int, background_tasks: BackgroundTasks) -> str:
    """
    Dispatch to Celery + Redis worker in production/Docker;
    if Redis broker is unreachable in local dev, fall back to FastAPI background task seamlessly.
    """
    settings = get_settings()
    if settings.celery_task_always_eager:
        res = process_drawing_task.delay(drawing_id, job_id)
        return str(res.id)
    try:
        async_res = process_drawing_task.apply_async(args=[drawing_id, job_id], retry=False)
        return str(async_res.id)
    except Exception:
        background_tasks.add_task(_process_drawing_sync, drawing_id, job_id)
        return f"local-bg-{job_id}"


@router.post("/upload", status_code=201)
async def upload_drawing(
    background_tasks: BackgroundTasks,
    project_id: int = Form(...),
    drawing_number: str = Form("AT-INT-101"),
    title: str = Form("Typical Floor Interior Plan"),
    floor: str = Form("Level 01"),
    discipline: str = Form("Interior"),
    drawing_revision: str = Form("R0"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    ext = Path(file.filename or "drawing.pdf").suffix.lower().lstrip(".")
    if ext not in ("pdf", "dxf", "dwg", "png", "jpg", "jpeg"):
        raise HTTPException(status_code=400, detail=f"Unsupported file type .{ext}. Allowed: PDF, DXF, DWG, PNG/JPG")

    raw_bytes = await file.read()
    # Mark older revisions of the same drawing_number as superseded
    db.query(Drawing).filter(
        Drawing.project_id == project_id,
        Drawing.drawing_number == drawing_number,
    ).update({"is_latest_approved": False})

    s3_key = f"projects/{project_id}/drawings/{drawing_number}_{drawing_revision}_{file.filename}"
    storage_service.put_bytes(s3_key, raw_bytes, content_type=file.content_type or "application/octet-stream")

    drawing = Drawing(
        project_id=project_id,
        drawing_number=drawing_number,
        title=title,
        floor=floor,
        discipline=discipline,
        drawing_revision=drawing_revision,
        is_latest_approved=True,
        file_name=file.filename or f"{drawing_number}.{ext}",
        file_format=ext,
        s3_key=s3_key,
        processing_status="queued",
    )
    db.add(drawing)
    db.flush()

    job = ProcessingJob(
        drawing_id=drawing.id,
        status="queued",
        stage="queued_in_celery",
        progress_pct=5,
    )
    db.add(job)
    db.flush()

    task_id = _enqueue_or_run(drawing.id, job.id, background_tasks)
    job.celery_task_id = task_id

    db.add(
        AuditLog(
            project_id=project_id,
            entity_type="drawing",
            entity_id=str(drawing.id),
            action="drawing_uploaded",
            actor="engineer",
            after_state={"file_name": drawing.file_name, "revision": drawing_revision, "s3_key": s3_key},
        )
    )
    db.commit()
    db.refresh(drawing)
    db.refresh(job)

    return {
        "drawing_id": drawing.id,
        "job_id": job.id,
        "celery_task_id": job.celery_task_id,
        "status": job.status,
        "s3_key": drawing.s3_key,
    }


@router.get("/{drawing_id}")
def get_drawing(drawing_id: int, db: Session = Depends(get_db)):
    drawing = db.query(Drawing).filter(Drawing.id == drawing_id).first()
    if not drawing:
        raise HTTPException(status_code=404, detail="Drawing not found")

    elements = (
        db.query(ExtractedElement)
        .filter(ExtractedElement.drawing_id == drawing_id)
        .order_by(ExtractedElement.id)
        .all()
    )
    latest_job = (
        db.query(ProcessingJob)
        .filter(ProcessingJob.drawing_id == drawing_id)
        .order_by(ProcessingJob.id.desc())
        .first()
    )
    return {
        "id": drawing.id,
        "project_id": drawing.project_id,
        "drawing_number": drawing.drawing_number,
        "title": drawing.title,
        "floor": drawing.floor,
        "discipline": drawing.discipline,
        "drawing_revision": drawing.drawing_revision,
        "is_latest_approved": drawing.is_latest_approved,
        "file_name": drawing.file_name,
        "file_format": drawing.file_format,
        "s3_key": drawing.s3_key,
        "page_count": drawing.page_count,
        "scale_text": drawing.scale_text,
        "is_nts": drawing.is_nts,
        "processing_status": drawing.processing_status,
        "metadata_json": drawing.metadata_json,
        "latest_job": {
            "id": latest_job.id,
            "status": latest_job.status,
            "stage": latest_job.stage,
            "progress_pct": latest_job.progress_pct,
            "error_message": latest_job.error_message,
            "metrics_json": latest_job.metrics_json,
        }
        if latest_job
        else None,
        "elements": [
            {
                "id": el.id,
                "element_id": el.element_id,
                "element_type": el.element_type,
                "work_category": el.work_category,
                "label": el.label,
                "length_mm": el.length_mm,
                "width_mm": el.width_mm,
                "height_mm": el.height_mm,
                "thickness_mm": el.thickness_mm,
                "diameter_mm": el.diameter_mm,
                "count": el.count,
                "opening_area_m2": el.opening_area_m2,
                "material_code": el.material_code,
                "raw_unit": el.raw_unit,
                "source_page": el.source_page,
                "source_region": el.source_region,
                "cad_entity_ref": el.cad_entity_ref,
                "extraction_method": el.extraction_method,
                "confidence": el.confidence,
                "status": el.status,
                "validation_flags": el.validation_flags,
                "engineer_correction_history": el.engineer_correction_history,
                "notes": el.notes,
            }
            for el in elements
        ],
    }


@router.get("/{drawing_id}/page/{page}")
def get_drawing_page_image(drawing_id: int, page: int, db: Session = Depends(get_db)):
    drawing = db.query(Drawing).filter(Drawing.id == drawing_id).first()
    if not drawing:
        raise HTTPException(status_code=404, detail="Drawing not found")

    pages = (drawing.metadata_json or {}).get("rendered_pages", [])
    match = next((p for p in pages if p.get("page") == page), None)
    if not match:
        raise HTTPException(status_code=404, detail=f"Rendered image for page {page} not available")

    img_bytes = storage_service.get_bytes(match["s3_key"])
    return Response(content=img_bytes, media_type="image/png")


@router.post("/{drawing_id}/reprocess")
def reprocess_drawing(drawing_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    drawing = db.query(Drawing).filter(Drawing.id == drawing_id).first()
    if not drawing:
        raise HTTPException(status_code=404, detail="Drawing not found")

    job = ProcessingJob(drawing_id=drawing.id, status="queued", stage="requeued", progress_pct=5)
    db.add(job)
    db.flush()
    job.celery_task_id = _enqueue_or_run(drawing.id, job.id, background_tasks)
    drawing.processing_status = "queued"
    db.commit()
    return {"drawing_id": drawing.id, "job_id": job.id, "status": job.status}
