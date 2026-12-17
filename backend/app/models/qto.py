from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class CalculationRule(Base):
    """Domain 04: Civil engineer-approved measurement rules (Slide 7)"""
    __tablename__ = "calculation_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    rule_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    work_item: Mapped[str] = mapped_column(String(64), index=True, nullable=False)  # flooring, concrete_slab, beam_column, brickwork, painting, reinforcement, mep_fixture, mep_pipe
    formula_description: Mapped[str] = mapped_column(String(255), nullable=False)
    formula_expression: Mapped[str] = mapped_column(Text, nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    default_wastage_pct: Mapped[float] = mapped_column(Float, default=0.0)
    deduction_rule: Mapped[str] = mapped_column(Text, default="")
    formula_version: Mapped[str] = mapped_column(String(32), default="v1.0")
    approved_by_engineer: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone.utc), default=utcnow)


class QTOCalculation(Base):
    """Domain 04: Deterministic Quantity Takeoff calculation record"""
    __tablename__ = "qto_calculations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    element_id: Mapped[int] = mapped_column(ForeignKey("extracted_elements.id", ondelete="CASCADE"), index=True)
    rule_id: Mapped[int | None] = mapped_column(ForeignKey("calculation_rules.id", ondelete="SET NULL"), nullable=True)
    rule_code: Mapped[str] = mapped_column(String(64), nullable=False)
    formula_version: Mapped[str] = mapped_column(String(32), default="v1.0")
    inputs_json: Mapped[dict] = mapped_column(JSON, default=dict)
    gross_qty: Mapped[float] = mapped_column(Float, default=0.0)
    deduction_qty: Mapped[float] = mapped_column(Float, default=0.0)
    net_qty: Mapped[float] = mapped_column(Float, default=0.0)
    wastage_pct: Mapped[float] = mapped_column(Float, default=0.0)
    wastage_qty: Mapped[float] = mapped_column(Float, default=0.0)
    purchase_qty: Mapped[float] = mapped_column(Float, default=0.0)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    calculation_notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone.utc), default=utcnow)

    element = relationship("ExtractedElement", back_populates="qto_calculations")
