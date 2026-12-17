from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class BOQReport(Base):
    """Domain 05: BOQ Reports (Draft -> Engineer Approval)"""
    __tablename__ = "boq_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    report_version: Mapped[str] = mapped_column(String(32), default="v1")
    title: Mapped[str] = mapped_column(String(255), default="Automated Draft BOQ")
    status: Mapped[str] = mapped_column(String(32), default="draft")  # draft, pending_approval, approved
    currency: Mapped[str] = mapped_column(String(16), default="INR")
    total_amount: Mapped[float] = mapped_column(Float, default=0.0)
    calculated_scope_count: Mapped[int] = mapped_column(Integer, default=0)
    unresolved_scope_count: Mapped[int] = mapped_column(Integer, default=0)
    coverage_pct: Mapped[float] = mapped_column(Float, default=0.0)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[str] = mapped_column(String(128), default="system")
    approved_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone.utc), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone.utc), default=utcnow)

    project = relationship("Project", back_populates="boq_reports")
    items = relationship("BOQItem", back_populates="report", cascade="all, delete-orphan")


class BOQItem(Base):
    """Domain 05: BOQ line item with rate snapshot & full drawing auditability"""
    __tablename__ = "boq_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("boq_reports.id", ondelete="CASCADE"), index=True)
    element_id: Mapped[int | None] = mapped_column(ForeignKey("extracted_elements.id", ondelete="SET NULL"), nullable=True)
    drawing_id: Mapped[int | None] = mapped_column(ForeignKey("drawings.id", ondelete="SET NULL"), nullable=True)
    material_code: Mapped[str] = mapped_column(String(64), index=True)
    work_item: Mapped[str] = mapped_column(String(64), default="flooring")
    description: Mapped[str] = mapped_column(String(512), nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)

    net_qty: Mapped[float] = mapped_column(Float, default=0.0)
    wastage_pct: Mapped[float] = mapped_column(Float, default=0.0)
    wastage_qty: Mapped[float] = mapped_column(Float, default=0.0)
    purchase_qty: Mapped[float] = mapped_column(Float, default=0.0)

    # Rate snapshot (Slide 8 & 10)
    rate_snapshot: Mapped[float] = mapped_column(Float, default=0.0)
    rate_version: Mapped[str] = mapped_column(String(32), default="unmapped")
    rate_basis: Mapped[str] = mapped_column(String(32), default="material_only")
    amount: Mapped[float] = mapped_column(Float, default=0.0)

    # Traceability
    source_drawing_number: Mapped[str] = mapped_column(String(128), default="")
    source_page: Mapped[int] = mapped_column(Integer, default=1)
    formula_used: Mapped[str] = mapped_column(String(255), default="")
    status: Mapped[str] = mapped_column(String(32), default="calculated")  # calculated, unresolved_rate, unresolved_dimension
    audit_metadata: Mapped[dict] = mapped_column(JSON, default=dict)

    report = relationship("BOQReport", back_populates="items")
