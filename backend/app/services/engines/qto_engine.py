from typing import Any
import numpy as np
from shapely.geometry import Polygon


def compute_polygon_area_m2(polygon_coords_mm: list[list[float]]) -> float:
    """Compute net polygon area in m^2 using Shapely from mm coordinates."""
    if not polygon_coords_mm or len(polygon_coords_mm) < 3:
        return 0.0
    poly = Polygon([(float(x), float(y)) for x, y in polygon_coords_mm])
    if not poly.is_valid:
        poly = poly.buffer(0)
    return float(poly.area) / 1_000_000.0


def calculate_element_qto(
    element: dict[str, Any],
    wastage_pct: float = 0.0,
    rate_basis: str = "material_only",
) -> dict[str, Any]:
    """
    Deterministic Quantity Takeoff Engine (Slides 5, 7, 9) using Shapely & NumPy.
    LLM NEVER performs arithmetic — all quantities come strictly from verified formulas.
    """
    work_cat = (element.get("work_category") or "flooring").lower()
    length_m = float(element.get("length_mm") or 0.0) / 1000.0
    width_m = float(element.get("width_mm") or 0.0) / 1000.0
    height_m = float(element.get("height_mm") or 0.0) / 1000.0
    thickness_m = float(element.get("thickness_mm") or 0.0) / 1000.0
    diameter_mm = float(element.get("diameter_mm") or 0.0)
    count = int(element.get("count") or 1)
    opening_area_m2 = float(element.get("opening_area_m2") or 0.0)
    poly_coords = element.get("polygon_coords_mm") or []

    gross_qty = 0.0
    deduction_qty = 0.0
    net_qty = 0.0
    unit = "m2"
    formula_desc = ""
    rule_code = "RULE_FLOORING_01"

    if work_cat in ("flooring", "ceiling"):
        rule_code = "RULE_FLOORING_01"
        unit = "m2"
        if poly_coords and len(poly_coords) >= 3:
            gross_qty = compute_polygon_area_m2(poly_coords) * count
            formula_desc = "Net Shapely polygon area (m2)"
        else:
            gross_qty = float(np.prod([length_m, width_m, count]))
            formula_desc = f"Length ({length_m:.3f}m) x Width ({width_m:.3f}m) x {count}"
        deduction_qty = min(gross_qty, opening_area_m2)
        net_qty = max(0.0, gross_qty - deduction_qty)

    elif work_cat == "concrete_slab":
        rule_code = "RULE_SLAB_01"
        unit = "m3"
        t_m = thickness_m if thickness_m > 0 else 0.15
        area_m2 = compute_polygon_area_m2(poly_coords) if len(poly_coords) >= 3 else (length_m * width_m)
        gross_qty = float(np.prod([area_m2, t_m, count]))
        deduction_qty = opening_area_m2 * t_m
        net_qty = max(0.0, gross_qty - deduction_qty)
        formula_desc = f"Net area ({area_m2:.3f}m2) x Thickness ({t_m:.3f}m)"

    elif work_cat == "beam_column":
        rule_code = "RULE_BEAM_COL_01"
        unit = "m3"
        # Cross-section (width_m x thickness_m or height_m) x length_m
        sec_d = thickness_m if thickness_m > 0 else (height_m if height_m > 0 else 0.45)
        w_m = width_m if width_m > 0 else 0.30
        gross_qty = float(np.prod([w_m, sec_d, length_m, count]))
        net_qty = gross_qty
        formula_desc = f"Cross-section ({w_m:.3f}m x {sec_d:.3f}m) x Length ({length_m:.3f}m) x {count}"

    elif work_cat == "brickwork":
        rule_code = "RULE_BRICKWORK_01"
        unit = "m3"
        h_m = height_m if height_m > 0 else 3.0
        t_m = thickness_m if thickness_m > 0 else 0.23
        gross_qty = float(np.prod([length_m, h_m, t_m, count]))
        deduction_qty = opening_area_m2 * t_m
        net_qty = max(0.0, gross_qty - deduction_qty)
        formula_desc = f"Wall volume ({length_m:.2f}x{h_m:.2f}x{t_m:.2f}) - openings ({deduction_qty:.3f})"

    elif work_cat == "painting":
        rule_code = "RULE_PAINTING_01"
        unit = "m2"
        h_m = height_m if height_m > 0 else 3.0
        gross_qty = float(np.prod([length_m, h_m, count])) if width_m == 0 else float(np.prod([length_m, width_m, count]))
        deduction_qty = min(gross_qty, opening_area_m2)
        net_qty = max(0.0, gross_qty - deduction_qty)
        formula_desc = f"Net wall surface area ({gross_qty:.3f}m2 - {deduction_qty:.3f}m2)"

    elif work_cat == "reinforcement":
        rule_code = "RULE_BBS_01"
        unit = "kg"
        d = diameter_mm if diameter_mm > 0 else 12.0
        unit_weight_kg_per_m = (d ** 2) / 162.0
        gross_qty = float(np.prod([length_m, unit_weight_kg_per_m, count]))
        net_qty = gross_qty
        formula_desc = f"Bar length ({length_m:.3f}m) x Unit wt (d={d:.0f}mm -> {unit_weight_kg_per_m:.3f}kg/m) x {count}"

    elif work_cat == "mep_pipe":
        rule_code = "RULE_MEP_PIPE_01"
        unit = "m"
        gross_qty = float(length_m * count)
        net_qty = gross_qty
        formula_desc = f"Pipe route length ({length_m:.3f}m) x {count}"

    else:
        # Door & MEP fixture count
        rule_code = "RULE_FIXTURE_01"
        unit = "Nos."
        gross_qty = float(count)
        net_qty = float(count)
        formula_desc = f"Fixture / door count ({count} Nos.)"

    # Slide 8: Rate basis (material_only vs composite) — avoid double counting wastage
    effective_wastage_pct = wastage_pct if rate_basis == "material_only" else 0.0
    wastage_qty = net_qty * (effective_wastage_pct / 100.0)
    purchase_qty = net_qty + wastage_qty

    return {
        "rule_code": rule_code,
        "formula_version": "v1.0",
        "formula_used": formula_desc,
        "unit": unit,
        "inputs_json": {
            "length_m": round(length_m, 4),
            "width_m": round(width_m, 4),
            "height_m": round(height_m, 4),
            "thickness_m": round(thickness_m, 4),
            "diameter_mm": diameter_mm,
            "count": count,
            "opening_area_m2": opening_area_m2,
        },
        "gross_qty": round(gross_qty, 4),
        "deduction_qty": round(deduction_qty, 4),
        "net_qty": round(net_qty, 4),
        "wastage_pct": round(effective_wastage_pct, 2),
        "wastage_qty": round(wastage_qty, 4),
        "purchase_qty": round(purchase_qty, 4),
    }
