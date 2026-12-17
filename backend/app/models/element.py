from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class ExtractedElement(Base):
    """Domain 02: Elements & Dimensions (Slide 6 schema + evidence & traceability)"""
    __tablename__ = "extracted_elements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    drawing_id: Mapped[int] = mapped_column(ForeignKey("drawings.id", ondelete="CASCADE"), index=True)
    element_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)  # e.g., ROOM_001
    element_type: Mapped[str] = mapped_column(String(64), nullable=False)  # room, flooring, slab, beam, column, wall, painting, reinforcement, door, fixture, pipe
    work_category: Mapped[str] = mapped_column(String(64), default="flooring")
    label: Mapped[str] = mapped_column(String(255), default="")

    # Standardized dimensions (mm) and counts
    length_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    width_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    height_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    thickness_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    diameter_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    count: Mapped[int] = mapped_column(Integer, default=1)
    opening_area_m2: Mapped[float] = mapped_column(Float, default=0.0)
    polygon_coords_mm: Mapped[list] = mapped_column(JSON, default=list)  # [[x, y], ...]

    material_code: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    raw_unit: Mapped[str] = mapped_column(String(32), default="mm")

    # Evidence & traceability (Slide 6)
    source_page: Mapped[int] = mapped_column(Integer, default=1)
    source_region: Mapped[dict] = mapped_column(JSON, default=dict)  # {x, y, w, h, page_width, page_height}
    cad_entity_ref: Mapped[str] = mapped_column(String(128), default="")
    extraction_method: Mapped[str] = mapped_column(String(64), default="vector_pdf_parser")  # vector_pdf_parser, ocr_opencv, pytorch_vision, ezdxf, multimodal_llm
    confidence: Mapped[float] = mapped_column(Float, default=0.85)
    status: Mapped[str] = mapped_column(String(32), default="pending_review")  # pending_review, approved, flagged, rejected
    validation_flags: Mapped[list] = mapped_column(JSON, default=list)
    engineer_correction_history: Mapped[list] = mapped_column(JSON, default=list)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=timezone.utc), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=timezone.utc), default=utcnow, onupdate=utcnow)

    drawing = relationship("Drawing", back_populates="elements")
    qto_calculations = relationship("QTOCalculation", back_populates="element", cascade="all, delete-orphan")
