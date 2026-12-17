from app.services.engines.costing_engine import calculate_line_cost
from app.services.engines.qto_engine import calculate_element_qto


def test_slide9_flooring_demo():
    """Verify Slide 9 Practical Demo: 5m x 4m = 20 m2, 5% wastage = 1 m2, 21 m2 @ 850 = 17,850."""
    qto = calculate_element_qto(
        {
            "work_category": "flooring",
            "length_mm": 5000,
            "width_mm": 4000,
            "count": 1,
        },
        wastage_pct=5.0,
        rate_basis="material_only",
    )
    assert qto["net_qty"] == 20.0
    assert qto["wastage_qty"] == 1.0
    assert qto["purchase_qty"] == 21.0
    assert qto["unit"] == "m2"
    assert calculate_line_cost(qto["purchase_qty"], 850.0) == 17850.0


def test_composite_rate_does_not_double_count_wastage():
    qto = calculate_element_qto(
        {"work_category": "flooring", "length_mm": 5000, "width_mm": 4000},
        wastage_pct=5.0,
        rate_basis="composite",
    )
    assert qto["wastage_qty"] == 0.0
    assert qto["purchase_qty"] == 20.0


def test_all_slide7_work_items():
    # Shapely polygon flooring
    poly_qto = calculate_element_qto(
        {
            "work_category": "flooring",
            "polygon_coords_mm": [[0, 0], [5000, 0], [5000, 4000], [0, 4000]],
            "opening_area_m2": 2.0,
        },
        wastage_pct=0.0,
    )
    assert poly_qto["gross_qty"] == 20.0
    assert poly_qto["net_qty"] == 18.0

    # Concrete slab
    slab = calculate_element_qto(
        {"work_category": "concrete_slab", "length_mm": 5000, "width_mm": 4000, "thickness_mm": 150}
    )
    assert slab["net_qty"] == 3.0
    assert slab["unit"] == "m3"

    # Brickwork with openings
    wall = calculate_element_qto(
        {
            "work_category": "brickwork",
            "length_mm": 10000,
            "height_mm": 3000,
            "thickness_mm": 230,
            "opening_area_m2": 2.0,
        }
    )
    assert round(wall["net_qty"], 3) == round((10 * 3 * 0.23) - (2 * 0.23), 3)

    # Reinforcement BBS (d=12mm, 10m bar, 5 nos -> 5 * 10 * 144/162 = 44.4444 kg)
    rebar = calculate_element_qto(
        {"work_category": "reinforcement", "length_mm": 10000, "diameter_mm": 12, "count": 5}
    )
    assert round(rebar["net_qty"], 2) == 44.44
    assert rebar["unit"] == "kg"
