from typing import Any
from sqlalchemy.orm import Session

from app.models.rate import ItemMaster, RateMaster


def resolve_approved_rate(db: Session, material_code: str | None) -> dict[str, Any]:
    """
    Rate Master Lookup (Slide 8):
    - Maps detected material_code to active versioned RateMaster.
    - Never invents prices: missing/unmapped codes return rate_found=False for exception flagging.
    """
    if not material_code:
        return {"rate_found": False, "reason": "Missing material code"}

    item = db.query(ItemMaster).filter(ItemMaster.material_code == material_code).first()
    if not item:
        return {"rate_found": False, "reason": f"Material code '{material_code}' not in Item Master"}

    active_rates = (
        db.query(RateMaster)
        .filter(RateMaster.item_id == item.id, RateMaster.is_active == True)  # noqa: E712
        .order_by(RateMaster.effective_date.desc(), RateMaster.id.desc())
        .all()
    )
    if not active_rates:
        return {
            "rate_found": False,
            "reason": f"No active approved rate for '{material_code}'",
            "item_description": item.description,
            "item_unit": item.unit,
        }

    if len(active_rates) > 1 and len({r.unit_rate for r in active_rates}) > 1:
        # Pick latest effective date, but flag ambiguity for engineer review
        chosen = active_rates[0]
        return {
            "rate_found": True,
            "ambiguous": True,
            "item": item,
            "rate": chosen,
            "reason": f"Multiple active rates exist for '{material_code}'; using {chosen.rate_version}",
        }

    chosen = active_rates[0]
    return {
        "rate_found": True,
        "ambiguous": False,
        "item": item,
        "rate": chosen,
    }


def calculate_line_cost(purchase_qty: float, unit_rate: float) -> float:
    return round(float(purchase_qty) * float(unit_rate), 2)
