from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit import ProcessingJob
from app.models.project import Drawing

router = APIRouter(prefix="/api/jobs", tags=["Jobs"])


@router.get("")
def list_jobs(project_id: int | None = None, db: Session = Depends(get_db)):
    q = db.query(ProcessingJob)
    if project_id is not None:
        drawing_ids = [d.id for d in db.query(Drawing).filter(Drawing.project_id == project_id).all()]
        if not drawing_ids:
            return []
        q = q.filter(ProcessingJob.drawing_id.in_(drawing_ids))
    jobs = q.order_by(ProcessingJob.id.desc()).limit(50).all()
    return [
        {
            "id": j.id,
            "drawing_id": j.drawing_id,
            "celery_task_id": j.celery_task_id,
            "status": j.status,
            "stage": j.stage,
            "progress_pct": j.progress_pct,
            "error_message": j.error_message,
            "metrics_json": j.metrics_json,
            "created_at": j.created_at,
            "completed_at": j.completed_at,
        }
        for j in jobs
    ]


@router.get("/{job_id}")
def get_job(job_id: int, db: Session = Depends(get_db)):
    j = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
    if not j:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "id": j.id,
        "drawing_id": j.drawing_id,
        "celery_task_id": j.celery_task_id,
        "status": j.status,
        "stage": j.stage,
        "progress_pct": j.progress_pct,
        "error_message": j.error_message,
        "metrics_json": j.metrics_json,
        "created_at": j.created_at,
        "completed_at": j.completed_at,
    }
