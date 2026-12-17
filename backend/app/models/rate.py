from datetime import date, datetime, timezone
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class ItemMaster(Base):
    """Domain 03: Materials & Rates — Item Master (Slide 8)"""
    __tablename__ = "item_masters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    material_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    description: Mapped[str] = mapped_column(String(512), nullable=False)
    category: Mapped[str] = mapped_column(String(64), default="Interior")
    work_item: Mapped[str] = mapped_column(String(64), default="flooring")
    grade: Mapped[str] = mapped_column(String(128), default="")
    thickness_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)  # m2, m3, kg, m, Nos.
    specification: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=timezone.utc), default=utcnow)

    rates = relationship("RateMaster", back_populates="item", cascade="all, delete-orphan")


class RateMaster(Base):
    """Domain 03: Versioned Rate Master (Slide 8)"""
    __tablename__ = "rate_masters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("item_masters.id", ondelete="CASCADE"), index=True)
    unit_rate: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(16), default="INR")
    rate_basis: Mapped[str] = mapped_column(String(32), default="material_only")  # material_only or composite
    wastage_pct: Mapped[float] = mapped_column(Float, default=5.0)
    effective_date: Mapped[date] = mapped_column(Date, default=date.today)
    location: Mapped[str] = mapped_column(String(128), default="Mumbai")
    supplier: Mapped[str] = mapped_column(String(255), default="Approved Rate Master")
    rate_version: Mapped[str] = mapped_column(String(32), default="v1.0")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=timezone.utc), default=utcnow)

    item = relationship("ItemMaster", back_populates="rates")
