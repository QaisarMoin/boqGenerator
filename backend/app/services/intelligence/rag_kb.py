from typing import Any
from sqlalchemy.orm import Session

from app.models.qto import CalculationRule
from app.models.rate import ItemMaster


SYMBOL_LEGEND_KB = [
    {"symbol": "TL-01", "meaning": "Vitrified Tile Flooring 600x600mm", "work_item": "flooring", "unit": "m2"},
    {"symbol": "TL-02", "meaning": "Italian Marble Flooring / Lobby Paving", "work_item": "flooring", "unit": "m2"},
    {"symbol": "FC-01", "meaning": "Gypsum False Ceiling", "work_item": "flooring", "unit": "m2"},
    {"symbol": "SL-01", "meaning": "RCC Slab M30 Concrete", "work_item": "concrete_slab", "unit": "m3"},
    {"symbol": "BM-01", "meaning": "RCC Beam / Column M30", "work_item": "beam_column", "unit": "m3"},
    {"symbol": "BW-01", "meaning": "Brickwork / AAC Block Masonry 230mm", "work_item": "brickwork", "unit": "m3"},
    {"symbol": "PT-01", "meaning": "Acrylic Emulsion Interior Painting", "work_item": "painting", "unit": "m2"},
    {"symbol": "RB-01", "meaning": "TMT Fe500D Steel Reinforcement (BBS)", "work_item": "reinforcement", "unit": "kg"},
    {"symbol": "DR-01", "meaning": "Flush Timber Door 900x2100mm", "work_item": "mep_fixture", "unit": "Nos."},
    {"symbol": "FX-01", "meaning": "LED / Sanitary / MEP Fixture", "work_item": "mep_fixture", "unit": "Nos."},
]


def retrieve_engineering_context(db: Session, query_text: str, discipline: str = "Interior") -> dict[str, Any]:
    """RAG retrieval over approved material codes, symbol legends, and measurement rules (Slide 5 & 13)."""
    q_lower = (query_text or "").lower()

    items = db.query(ItemMaster).all()
    matched_items = []
    for item in items:
        score = 0
        if item.material_code.lower() in q_lower:
            score += 5
        if item.category.lower() == discipline.lower():
            score += 2
        for token in item.description.lower().split():
            if len(token) > 3 and token in q_lower:
                score += 1
        if score > 0 or len(matched_items) < 6:
            matched_items.append((score, item))

    matched_items.sort(key=lambda x: x[0], reverse=True)
    top_items = [
        {
            "material_code": it.material_code,
            "description": it.description,
            "work_item": it.work_item,
            "unit": it.unit,
            "grade": it.grade,
            "thickness_mm": it.thickness_mm,
        }
        for _, it in matched_items[:10]
    ]

    rules = db.query(CalculationRule).all()
    top_rules = [
        {
            "rule_code": r.rule_code,
            "work_item": r.work_item,
            "formula": r.formula_expression,
            "unit": r.unit,
            "default_wastage_pct": r.default_wastage_pct,
            "deduction_rule": r.deduction_rule,
        }
        for r in rules
    ]

    matched_legends = [
        leg
        for leg in SYMBOL_LEGEND_KB
        if leg["symbol"].lower() in q_lower or leg["work_item"] in q_lower
    ] or SYMBOL_LEGEND_KB[:5]

    return {
        "discipline": discipline,
        "retrieved_materials": top_items,
        "approved_rules": top_rules,
        "symbol_legends": matched_legends,
    }
