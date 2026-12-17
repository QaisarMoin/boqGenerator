from typing import Any
from sqlalchemy.orm import Session

from app.models.audit import GroundTruthAnnotation
from app.models.boq import BOQItem, BOQReport


def evaluate_against_ground_truth(db: Session, project_id: int) -> dict[str, Any]:
    """
    Slides 13 & 16 Evaluation Engine:
    Compares automated BOQ quantities against engineer-verified Ground Truth annotations.
    Computes item-wise absolute/relative error, tolerance pass rate, coverage, and Pilot Gate status.
    """
    ground_truths = (
        db.query(GroundTruthAnnotation)
        .filter(GroundTruthAnnotation.project_id == project_id)
        .all()
    )
    latest_report = (
        db.query(BOQReport)
        .filter(BOQReport.project_id == project_id)
        .order_by(BOQReport.id.desc())
        .first()
    )

    boq_items = (
        db.query(BOQItem).filter(BOQItem.report_id == latest_report.id).all()
        if latest_report
        else []
    )

    # Aggregate BOQ net quantities by material_code
    qty_by_material: dict[str, float] = {}
    for item in boq_items:
        qty_by_material[item.material_code] = qty_by_material.get(item.material_code, 0.0) + item.net_qty

    comparisons = []
    passed = 0
    abs_errors = []
    rel_errors = []

    for gt in ground_truths:
        actual = qty_by_material.get(gt.material_code, 0.0)
        abs_err = abs(actual - gt.expected_quantity)
        rel_err_pct = (abs_err / gt.expected_quantity * 100.0) if gt.expected_quantity > 0 else (0.0 if actual == 0 else 100.0)
        within_tol = rel_err_pct <= gt.tolerance_pct and actual > 0
        if within_tol:
            passed += 1
        abs_errors.append(abs_err)
        rel_errors.append(rel_err_pct)

        comparisons.append(
            {
                "element_code": gt.element_code,
                "material_code": gt.material_code,
                "expected_quantity": round(gt.expected_quantity, 3),
                "extracted_quantity": round(actual, 3),
                "unit": gt.unit,
                "abs_error": round(abs_err, 3),
                "rel_error_pct": round(rel_err_pct, 2),
                "tolerance_pct": gt.tolerance_pct,
                "within_tolerance": within_tol,
                "verified_by": gt.verified_by,
            }
        )

    total_gt = len(ground_truths)
    extraction_accuracy_pct = round((passed / total_gt) * 100.0, 2) if total_gt > 0 else 0.0
    mean_rel_error_pct = round(sum(rel_errors) / len(rel_errors), 2) if rel_errors else 0.0
    coverage_pct = latest_report.coverage_pct if latest_report else 0.0

    # Slide 16 Pilot Gate: pass if extraction accuracy >= 80% and coverage >= 80%
    pilot_gate_passed = total_gt > 0 and extraction_accuracy_pct >= 80.0 and coverage_pct >= 80.0

    return {
        "project_id": project_id,
        "report_id": latest_report.id if latest_report else None,
        "ground_truth_count": total_gt,
        "passed_count": passed,
        "extraction_accuracy_pct": extraction_accuracy_pct,
        "mean_relative_error_pct": mean_rel_error_pct,
        "coverage_pct": coverage_pct,
        "pilot_gate_passed": pilot_gate_passed,
        "comparisons": comparisons,
    }
