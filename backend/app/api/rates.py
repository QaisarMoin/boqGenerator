import io
from datetime import date
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from openpyxl import load_workbook
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.rate import ItemMaster, RateMaster

router = APIRouter(prefix="/api/rates", tags=["Rate Master"])


class ItemRateCreate(BaseModel):
    material_code: str
    description: str
    category: str = "Interior"
    work_item: str = "flooring"
    grade: str = ""
    thickness_mm: float | None = None
    unit: str = "m2"
    unit_rate: float
    currency: str = "INR"
    rate_basis: str = "material_only"  # material_only or composite
    wastage_pct: float = 5.0
    location: str = "Mumbai"
    supplier: str = "Approved Rate Master"
    rate_version: str = "v1.0"


@router.get("")
def list_rates(db: Session = Depends(get_db)):
    items = db.query(ItemMaster).order_by(ItemMaster.material_code).all()
    out = []
    for item in items:
        rates = (
            db.query(RateMaster)
            .filter(RateMaster.item_id == item.id)
            .order_by(RateMaster.is_active.desc(), RateMaster.id.desc())
            .all()
        )
        active = next((r for r in rates if r.is_active), None)
        out.append(
            {
                "id": item.id,
                "material_code": item.material_code,
                "description": item.description,
                "category": item.category,
                "work_item": item.work_item,
                "grade": item.grade,
                "thickness_mm": item.thickness_mm,
                "unit": item.unit,
                "active_rate": {
                    "id": active.id,
                    "unit_rate": active.unit_rate,
                    "currency": active.currency,
                    "rate_basis": active.rate_basis,
                    "wastage_pct": active.wastage_pct,
                    "effective_date": active.effective_date,
                    "location": active.location,
                    "supplier": active.supplier,
                    "rate_version": active.rate_version,
                }
                if active
                else None,
                "rate_history_count": len(rates),
            }
        )
    return out


@router.post("", status_code=201)
def create_or_version_rate(payload: ItemRateCreate, db: Session = Depends(get_db)):
    item = db.query(ItemMaster).filter(ItemMaster.material_code == payload.material_code).first()
    if not item:
        item = ItemMaster(
            material_code=payload.material_code,
            description=payload.description,
            category=payload.category,
            work_item=payload.work_item,
            grade=payload.grade,
            thickness_mm=payload.thickness_mm,
            unit=payload.unit,
            specification=payload.description,
        )
        db.add(item)
        db.flush()
    else:
        item.description = payload.description
        item.unit = payload.unit
        item.work_item = payload.work_item
        db.query(RateMaster).filter(RateMaster.item_id == item.id).update({"is_active": False})

    rate = RateMaster(
        item_id=item.id,
        unit_rate=payload.unit_rate,
        currency=payload.currency,
        rate_basis=payload.rate_basis,
        wastage_pct=payload.wastage_pct,
        effective_date=date.today(),
        location=payload.location,
        supplier=payload.supplier,
        rate_version=payload.rate_version,
        is_active=True,
    )
    db.add(rate)
    db.commit()
    return {"material_code": item.material_code, "rate_version": rate.rate_version, "unit_rate": rate.unit_rate}


@router.post("/import-excel")
async def import_rates_from_excel(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Slide 8: Import approved rates from existing BOQ Excel (.xlsx) using OpenPyXL."""
    if not (file.filename or "").lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Please upload an .xlsx Excel workbook")

    raw = await file.read()
    wb = load_workbook(io.BytesIO(raw), data_only=True)
    ws = wb.active

    rows = list(ws.iter_rows(values_only=True))
    if len(rows) < 2:
        raise HTTPException(status_code=400, detail="Excel sheet is empty")

    headers = [str(h or "").strip().lower() for h in rows[0]]
    col_map = {h: idx for idx, h in enumerate(headers)}

    def get_col(row, candidates, default=None):
        for cand in candidates:
            for h_name, idx in col_map.items():
                if cand in h_name and idx < len(row) and row[idx] is not None:
                    return row[idx]
        return default

    imported = 0
    for row in rows[1:]:
        code = get_col(row, ["material_code", "code", "item_code"])
        rate_val = get_col(row, ["unit_rate", "rate"])
        if not code or rate_val is None:
            continue
        code_str = str(code).strip().upper()
        desc = str(get_col(row, ["description", "item", "name"], code_str))
        unit = str(get_col(row, ["unit", "uom"], "m2"))
        basis = str(get_col(row, ["rate_basis", "basis"], "material_only"))
        wastage = float(get_col(row, ["wastage", "wastage_pct"], 5.0) or 0.0)
        version = str(get_col(row, ["version", "rate_version"], "v1.1-excel"))
        work_item = str(get_col(row, ["work_item", "category"], "flooring"))

        item = db.query(ItemMaster).filter(ItemMaster.material_code == code_str).first()
        if not item:
            item = ItemMaster(
                material_code=code_str,
                description=desc,
                category="Imported",
                work_item=work_item,
                unit=unit,
            )
            db.add(item)
            db.flush()
        else:
            db.query(RateMaster).filter(RateMaster.item_id == item.id).update({"is_active": False})

        db.add(
            RateMaster(
                item_id=item.id,
                unit_rate=float(rate_val),
                currency="INR",
                rate_basis=basis if basis in ("material_only", "composite") else "material_only",
                wastage_pct=wastage,
                effective_date=date.today(),
                location="Imported Excel",
                supplier=file.filename or "Excel Import",
                rate_version=version,
                is_active=True,
            )
        )
        imported += 1

    db.commit()
    return {"imported_count": imported, "source_file": file.filename}
