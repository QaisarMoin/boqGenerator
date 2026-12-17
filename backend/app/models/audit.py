from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class ProcessingJob(Base):
    """Domain 06: Celery/Redis job tracking"""
    __tablename__ = "processing_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    drawing_id: Mapped[int] = mapped_column(ForeignKey("drawings.id", ondelete="CASCADE"), index=True)
    celery_task_id: Mapped[str] = mapped_column(String(128), index=True, default="")
    status: Mapped[str] = mapped_column(String(32), default="queued")  # queued, running, completed, failed
    stage: Mapped[str] = mapped_column(String(64), default="initializing")
    progress_pct: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str] = mapped_column(Text, default="")
    metrics_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=timezone.utc), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone.utc), nullable=True)

    drawing = relationship("Drawing", back_populates="jobs")


class ValidationException(Base):
    """Domain 06: Validation exceptions (Slide 11)"""
    __tablename__ = "validation_exceptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    drawing_id: Mapped[int | None] = mapped_column(ForeignKey("drawings.id", ondelete="CASCADE"), nullable=True)
    element_id: Mapped[int | None] = mapped_column(ForeignKey("extracted_elements.id", ondelete="CASCADE"), nullable=True)
    exception_type: Mapped[str] = mapped_column(String(64), index=True)  # missing_dimensions, revision_conflict, duplicate_quantity, unit_mismatch, missing_rate, nts_scale_warning
    severity: Mapped[str] = mapped_column(String(32), default="warning")  # info, warning, critical
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details_json: Mapped[dict] = mapped_column(JSON, default=dict)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    resolution_note: Mapped[str] = mapped_column(Text, default="")
    resolved_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone.utc), default=utcnow)


class AuditLog(Base):
    """Domain 06: Immutable audit log for every calculation, edit, and approval"""
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True)
    entity_type: Mapped[str] = mapped_column(String(64), index=True)
    entity_id: Mapped[str] = mapped_column(String(64), index=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    actor: Mapped[str] = mapped_column(String(128), default="system")
    before_state: Mapped[dict] = mapped_column(JSON, default=dict)
    after_state: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone.utc), default=utcnow)


class GroundTruthAnnotation(Base):
    """Slides 13 & 16: Engineer-verified ground truth for extraction & quantity evaluation"""
    __tablename__ = "ground_truth_annotations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    drawing_id: Mapped[int | None] = mapped_column(ForeignKey("drawings.id", ondelete="CASCADE"), nullable=True)
    element_code: Mapped[str] = mapped_column(String(128), nullable=False)
    material_code: Mapped[str] = mapped_column(String(64), nullable=False)
    expected_length_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    expected_width_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    expected_quantity: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    tolerance_pct: Mapped[float] = mapped_column(Float, default=2.0)
    verified_by: Mapped[str] = mapped_column(String(128), default="Senior Civil Engineer")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone.utc), default=utcnow)
