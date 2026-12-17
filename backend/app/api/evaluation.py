from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit import GroundTruthAnnotation
from app.services.engines.evaluation_engine import evaluate_against_ground_truth

router = APIRouter(prefix="/api/evaluation", tags=["Evaluation & Pilot Gate"])


class GroundTruthCreate(BaseModel):
    project_id: int
    drawing_id: int | None = None
    element_code: str
    material_code: str
    expected_length_mm: float | None = None
    expected_width_mm: float | None = None
    expected_quantity: float
    unit: str
    tolerance_pct: float = 2.0
    verified_by: str = "Senior Civil Engineer"


@router.get("/{project_id}")
def get_project_evaluation(project_id: int, db: Session = Depends(get_db)):
    return evaluate_against_ground_truth(db, project_id)


@router.post("/ground-truth", status_code=201)
def add_ground_truth(payload: GroundTruthCreate, db: Session = Depends(get_db)):
    gt = GroundTruthAnnotation(**payload.model_dump())
    db.add(gt)
    db.commit()
    db.refresh(gt)
    return gt
