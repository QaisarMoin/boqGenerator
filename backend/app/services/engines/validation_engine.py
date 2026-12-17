from typing import Any
from sqlalchemy.orm import Session

from app.models.audit import ValidationException
from app.models.element import ExtractedElement
from app.models.project import Drawing
from app.services.engines.costing_engine import resolve_approved_rate
from app.services.engines.qto_engine import calculate_element_qto


def normalize_unit(unit: str) -> str:
    u = (unit or "").strip().lower().replace("²", "2").replace("³", "3")
    if u in ("m2", "sqm", "sq.m", "sq m"):
        return "m2"
    if u in ("m3", "cum", "cu.m", "cu m"):
        return "m3"
    if u in ("nos", "nos.", "no", "pcs", "units"):
        return "nos."
    return u


def run_project_validation(db: Session, project_id: int) -> dict[str, Any]:
    """
    Validation Engine (Slide 11):
    1. Missing dimensions -> exception queue
    2. Revision conflicts -> flag superseded drawings, keep latest approved active
    3. Duplicate quantities -> detect repeated element_id + material_code across active drawings
    4. Unit consistency -> validate QTO unit vs ItemMaster rate unit
    5. NTS Scale warning -> flag drawings marked Not To Scale
    6. Missing / ambiguous rates -> exception queue
    """
    # Clear unresolved auto-generated exceptions before fresh scan
    db.query(ValidationException).filter(
        ValidationException.project_id == project_id,
        ValidationException.resolved == False,  # noqa: E712
    ).delete()

    drawings = db.query(Drawing).filter(Drawing.project_id == project_id).all()
    exceptions_created = []

    # 1. Revision conflicts & NTS check
    by_drawing_num: dict[str, list[Drawing]] = {}
    for d in drawings:
        by_drawing_num.setdefault(d.drawing_number, []).append(d)
        if d.is_nts:
            exc = ValidationException(
                project_id=project_id,
                drawing_id=d.id,
                exception_type="nts_scale_warning",
                severity="warning",
                message=f"Drawing {d.drawing_number} ({d.drawing_revision}) is marked NTS (Not To Scale); rely strictly on written dimensions.",
                details_json={"scale_text": d.scale_text},
            )
            db.add(exc)
            exceptions_created.append(exc)

    for d_num, revs in by_drawing_num.items():
        if len(revs) > 1:
            latest_approved = [r for r in revs if r.is_latest_approved]
            if len(latest_approved) != 1:
                exc = ValidationException(
                    project_id=project_id,
                    drawing_id=revs[-1].id,
                    exception_type="revision_conflict",
                    severity="critical",
                    message=f"Drawing {d_num} has {len(revs)} revisions with ambiguous latest-approved flag.",
                    details_json={"revisions": [r.drawing_revision for r in revs]},
                )
                db.add(exc)
                exceptions_created.append(exc)

    # 2. Element-level validation across latest-approved drawings
    active_drawing_ids = [d.id for d in drawings if d.is_latest_approved]
    elements = (
        db.query(ExtractedElement)
        .filter(ExtractedElement.drawing_id.in_(active_drawing_ids))
        .all()
        if active_drawing_ids
        else []
    )

    seen_keys: dict[tuple[str, str], ExtractedElement] = {}
    resolved_count = 0
    unresolved_count = 0

    for el in elements:
        if el.status == "rejected":
            continue
        flags = []

        # Missing dimensions check
        is_count_item = el.work_category in ("mep_fixture",) or el.element_type in ("door", "fixture")
        if not is_count_item:
            has_poly = bool(el.polygon_coords_mm and len(el.polygon_coords_mm) >= 3)
            has_dims = bool((el.length_mm or 0) > 0 and ((el.width_mm or 0) > 0 or el.work_category == "mep_pipe" or el.work_category == "reinforcement"))
            if not has_poly and not has_dims:
                flags.append("missing_dimensions")
                exc = ValidationException(
                    project_id=project_id,
                    drawing_id=el.drawing_id,
                    element_id=el.id,
                    exception_type="missing_dimensions",
                    severity="critical",
                    message=f"Element {el.element_id} is missing length/width dimensions.",
                    details_json={"element_id": el.element_id, "work_category": el.work_category},
                )
                db.add(exc)
                exceptions_created.append(exc)

        # Duplicate quantity check
        dup_key = (el.element_id, el.material_code or "UNMAPPED")
        if dup_key in seen_keys and seen_keys[dup_key].drawing_id != el.drawing_id:
            flags.append("duplicate_quantity")
            exc = ValidationException(
                project_id=project_id,
                drawing_id=el.drawing_id,
                element_id=el.id,
                exception_type="duplicate_quantity",
                severity="warning",
                message=f"Duplicate element '{el.element_id}' ({el.material_code}) found across multiple drawings; reconcile before final BOQ.",
                details_json={"other_drawing_id": seen_keys[dup_key].drawing_id},
            )
            db.add(exc)
            exceptions_created.append(exc)
        else:
            seen_keys[dup_key] = el

        # Rate & unit consistency check
        rate_info = resolve_approved_rate(db, el.material_code)
        qto_preview = calculate_element_qto(
            {
                "work_category": el.work_category,
                "length_mm": el.length_mm,
                "width_mm": el.width_mm,
                "height_mm": el.height_mm,
                "thickness_mm": el.thickness_mm,
                "diameter_mm": el.diameter_mm,
                "count": el.count,
                "opening_area_m2": el.opening_area_m2,
                "polygon_coords_mm": el.polygon_coords_mm,
            }
        )
        if not rate_info["rate_found"]:
            flags.append("missing_rate")
            exc = ValidationException(
                project_id=project_id,
                drawing_id=el.drawing_id,
                element_id=el.id,
                exception_type="missing_rate",
                severity="warning",
                message=f"Element {el.element_id}: {rate_info['reason']}",
                details_json={"material_code": el.material_code},
            )
            db.add(exc)
            exceptions_created.append(exc)
        else:
            item = rate_info["item"]
            if normalize_unit(item.unit) != normalize_unit(qto_preview["unit"]):
                flags.append("unit_mismatch")
                exc = ValidationException(
                    project_id=project_id,
                    drawing_id=el.drawing_id,
                    element_id=el.id,
                    exception_type="unit_mismatch",
                    severity="critical",
                    message=f"Unit mismatch for {el.element_id} ({el.material_code}): QTO computed '{qto_preview['unit']}' vs Rate Master '{item.unit}'.",
                    details_json={"qto_unit": qto_preview["unit"], "rate_unit": item.unit},
                )
                db.add(exc)
                exceptions_created.append(exc)

        el.validation_flags = flags
        if any(f in ("missing_dimensions", "missing_rate", "unit_mismatch") for f in flags):
            unresolved_count += 1
            if el.status == "pending_review":
                el.status = "flagged"
        else:
            resolved_count += 1

    db.commit()
    total = resolved_count + unresolved_count
    coverage_pct = round((resolved_count / total) * 100.0, 2) if total > 0 else 0.0

    return {
        "exceptions_count": len(exceptions_created),
        "resolved_scope_count": resolved_count,
        "unresolved_scope_count": unresolved_count,
        "coverage_pct": coverage_pct,
    }
