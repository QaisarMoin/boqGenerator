from datetime import datetime, timezone
from pathlib import Path
import tempfile

from app.database import SessionLocal
from app.models.audit import AuditLog, ProcessingJob
from app.models.element import ExtractedElement
from app.models.project import Drawing
from app.services.engines.validation_engine import run_project_validation
from app.services.intelligence.pipeline import run_drawing_intelligence_pipeline
from app.services.storage import storage_service
from app.workers.celery_app import celery_app


def _process_drawing_sync(drawing_id: int, job_id: int) -> dict:
    db = SessionLocal()
    try:
        drawing = db.query(Drawing).filter(Drawing.id == drawing_id).first()
        job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
        if not drawing or not job:
            return {"status": "missing"}

        job.status = "running"
        job.stage = "downloading_from_s3"
        job.progress_pct = 15
        drawing.processing_status = "processing"
        db.commit()

        local_file = storage_service.get_local_path(drawing.s3_key)
        ext = Path(drawing.file_name).suffix.lstrip(".").lower()

        job.stage = "ai_and_geometry_extraction"
        job.progress_pct = 45
        db.commit()

        with tempfile.TemporaryDirectory() as tmp_dir:
            result = run_drawing_intelligence_pipeline(
                db=db,
                file_path=local_file,
                file_ext=ext,
                work_dir=tmp_dir,
                default_discipline=drawing.discipline,
            )

            # Persist rendered page images in S3/local storage for Drawing Viewer
            page_keys = []
            for p in result.get("rendered_pages", []):
                img_bytes = Path(p["image_path"]).read_bytes()
                img_key = f"projects/{drawing.project_id}/drawings/{drawing.id}/pages/page_{p['page']}.png"
                storage_service.put_bytes(img_key, img_bytes, content_type="image/png")
                page_keys.append(
                    {
                        "page": p["page"],
                        "s3_key": img_key,
                        "width_px": p["width_px"],
                        "height_px": p["height_px"],
                        "page_width_pt": p["page_width_pt"],
                        "page_height_pt": p["page_height_pt"],
                    }
                )

        # Update drawing metadata
        drawing.file_format = result["file_format"]
        drawing.page_count = result["page_count"]
        drawing.discipline = result["discipline"]
        drawing.scale_text = result["scale_text"]
        drawing.is_nts = result["is_nts"]
        drawing.metadata_json = {
            "rendered_pages": page_keys,
            "llm_mode": result["llm_mode"],
            "raw_text_preview": result["raw_text_preview"],
            "vision_logs": result["vision_logs"][:25],
        }

        # Replace previous auto-extracted elements for this drawing on re-run
        db.query(ExtractedElement).filter(ExtractedElement.drawing_id == drawing.id).delete()
        db.flush()

        for el_data in result.get("elements", []):
            el = ExtractedElement(
                drawing_id=drawing.id,
                element_id=el_data.get("element_id", "EL_001"),
                element_type=el_data.get("element_type", "room"),
                work_category=el_data.get("work_category", "flooring"),
                label=el_data.get("label", ""),
                length_mm=el_data.get("length_mm"),
                width_mm=el_data.get("width_mm"),
                height_mm=el_data.get("height_mm"),
                thickness_mm=el_data.get("thickness_mm"),
                diameter_mm=el_data.get("diameter_mm"),
                count=int(el_data.get("count") or 1),
                opening_area_m2=float(el_data.get("opening_area_m2") or 0.0),
                polygon_coords_mm=el_data.get("polygon_coords_mm") or [],
                material_code=el_data.get("material_code"),
                raw_unit=el_data.get("raw_unit", "mm"),
                source_page=int(el_data.get("source_page") or 1),
                source_region=el_data.get("source_region") or {},
                cad_entity_ref=el_data.get("cad_entity_ref", ""),
                extraction_method=el_data.get("extraction_method", "vector_pdf_parser"),
                confidence=float(el_data.get("confidence") or 0.85),
                status=el_data.get("status", "pending_review"),
                notes=el_data.get("notes", ""),
            )
            db.add(el)

        job.stage = "validation_and_coverage"
        job.progress_pct = 85
        db.commit()

        val_summary = run_project_validation(db, drawing.project_id)

        drawing.processing_status = "processed"
        job.status = "completed"
        job.stage = "done"
        job.progress_pct = 100
        job.completed_at = datetime.now(timezone.utc)
        job.metrics_json = {
            "elements_extracted": len(result.get("elements", [])),
            "file_format": result["file_format"],
            "llm_mode": result["llm_mode"],
            **val_summary,
        }

        db.add(
            AuditLog(
                project_id=drawing.project_id,
                entity_type="drawing",
                entity_id=str(drawing.id),
                action="drawing_processed",
                actor="celery_worker",
                after_state=job.metrics_json,
            )
        )
        db.commit()
        return job.metrics_json

    except Exception as exc:
        db.rollback()
        job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
        drawing = db.query(Drawing).filter(Drawing.id == drawing_id).first()
        if job:
            job.status = "failed"
            job.stage = "error"
            job.error_message = str(exc)
        if drawing:
            drawing.processing_status = "failed"
        db.commit()
        raise
    finally:
        db.close()


@celery_app.task(name="process_drawing_task", bind=True)
def process_drawing_task(self, drawing_id: int, job_id: int) -> dict:
    return _process_drawing_sync(drawing_id, job_id)
