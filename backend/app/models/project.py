from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Project(Base):
    """Domain 01: Project & Drawings"""
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    client_name: Mapped[str] = mapped_column(String(255), default="August Tower")
    location: Mapped[str] = mapped_column(String(255), default="Mumbai, IN")
    description: Mapped[str] = mapped_column(Text, default="")
    pilot_phase: Mapped[str] = mapped_column(String(64), default="03_end_to_end_mvp")
    status: Mapped[str] = mapped_column(String(32), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=timezone.utc), default=utcnow)

    drawings = relationship("Drawing", back_populates="project", cascade="all, delete-orphan")
    boq_reports = relationship("BOQReport", back_populates="project", cascade="all, delete-orphan")


class Drawing(Base):
    """Domain 01: Drawing metadata, discipline, revision, and S3 object key"""
    __tablename__ = "drawings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    drawing_number: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    floor: Mapped[str] = mapped_column(String(64), default="Typical Floor")
    discipline: Mapped[str] = mapped_column(String(64), default="Interior")  # Architectural, RCC, Interior, Landscape, MEP
    drawing_revision: Mapped[str] = mapped_column(String(32), default="R0")
    is_latest_approved: Mapped[bool] = mapped_column(Boolean, default=True)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_format: Mapped[str] = mapped_column(String(32), nullable=False)  # vector_pdf, scanned_pdf, dxf, dwg
    s3_key: Mapped[str] = mapped_column(String(512), nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, default=1)
    scale_text: Mapped[str] = mapped_column(String(64), default="")
    is_nts: Mapped[bool] = mapped_column(Boolean, default=False)
    processing_status: Mapped[str] = mapped_column(String(32), default="uploaded")  # uploaded, queued, processing, processed, failed
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=timezone.utc), default=utcnow)

    project = relationship("Project", back_populates="drawings")
    elements = relationship("ExtractedElement", back_populates="drawing", cascade="all, delete-orphan")
    jobs = relationship("ProcessingJob", back_populates="drawing", cascade="all, delete-orphan")
