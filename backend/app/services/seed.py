from datetime import date
from sqlalchemy.orm import Session

from app.models.audit import GroundTruthAnnotation
from app.models.project import Project
from app.models.qto import CalculationRule
from app.models.rate import ItemMaster, RateMaster
from app.models.user import User
from app.services.auth import get_password_hash


def seed_initial_data(db: Session) -> None:
    """Seeds default engineer user, Slide-7 Calculation Rules, Slide-8/9 Item & Rate Master, and August Tower Pilot Project."""
    # 1. Default Engineer User
    if not db.query(User).filter(User.email == "engineer@augusttower.com").first():
        db.add(
            User(
                email="engineer@augusttower.com",
                full_name="Senior Civil Engineer",
                role="admin",
                hashed_password=get_password_hash("engineer123"),
            )
        )

    # 2. Slide 7: Civil engineer-approved measurement rules
    rules = [
        ("RULE_FLOORING_01", "flooring", "Length x width / net polygon area", "net_area_m2 = (length_m * width_m) - opening_area_m2", "m2", 5.0, "Deduct column/cutout openings > 0.5 m2"),
        ("RULE_SLAB_01", "concrete_slab", "Net area x thickness", "volume_m3 = net_area_m2 * thickness_m", "m3", 2.0, "Deduct stairwell and shaft cutouts"),
        ("RULE_BEAM_COL_01", "beam_column", "Cross-section x length / height", "volume_m3 = width_m * depth_m * length_m", "m3", 2.0, "Clear span / floor-to-floor height"),
        ("RULE_BRICKWORK_01", "brickwork", "Wall volume - applicable openings", "volume_m3 = (length_m * height_m * thickness_m) - (opening_area_m2 * thickness_m)", "m3", 3.0, "Deduct door/window openings as per IS 1200"),
        ("RULE_PAINTING_01", "painting", "Net wall surface area", "area_m2 = (length_m * height_m) - opening_area_m2", "m2", 0.0, "IS 1200 Part 13 opening deduction rules"),
        ("RULE_BBS_01", "reinforcement", "Bar length x unit weight; BBS rules", "weight_kg = bar_length_m * ((d_mm ** 2) / 162.0) * count", "kg", 3.0, "Include anchorage/lap lengths per BBS"),
        ("RULE_FIXTURE_01", "mep_fixture", "Fixture / door count", "count_nos = count", "Nos.", 0.0, "Direct count reconciliation"),
        ("RULE_MEP_PIPE_01", "mep_pipe", "Pipe route length", "length_m = route_length_m * count", "m", 2.0, "Measured along centreline"),
    ]
    for code, wi, desc, expr, unit, wast, ded in rules:
        if not db.query(CalculationRule).filter(CalculationRule.rule_code == code).first():
            db.add(
                CalculationRule(
                    rule_code=code,
                    work_item=wi,
                    formula_description=desc,
                    formula_expression=expr,
                    unit=unit,
                    default_wastage_pct=wast,
                    deduction_rule=ded,
                    formula_version="v1.0",
                    approved_by_engineer=True,
                )
            )

    # 3. Slide 8 & Slide 9: Item Master + Approved Rate Master
    catalog = [
        ("TL-01", "Vitrified Tile Flooring 600x600mm (Double Charge)", "Interior", "flooring", "Premium", 10.0, "m2", 850.0, "material_only", 5.0),
        ("TL-02", "Italian Marble Flooring / Lobby Paving", "Interior", "flooring", "Grade-A", 18.0, "m2", 3200.0, "material_only", 7.0),
        ("FC-01", "Gypsum Board False Ceiling (12.5mm GI Frame)", "Interior", "flooring", "MR-12.5", 12.5, "m2", 950.0, "composite", 0.0),
        ("SL-01", "RCC M30 Concrete for Slab", "RCC", "concrete_slab", "M30", 150.0, "m3", 6800.0, "material_only", 2.0),
        ("BM-01", "RCC M30 Concrete for Beams & Columns", "RCC", "beam_column", "M30", 450.0, "m3", 7100.0, "material_only", 2.0),
        ("BW-01", "AAC Block Masonry 230mm Thick", "Architectural", "brickwork", "600kg/m3", 230.0, "m3", 5400.0, "material_only", 3.0),
        ("PT-01", "Acrylic Emulsion Interior Wall Paint (2 Coats)", "Interior", "painting", "Matte", None, "m2", 240.0, "composite", 0.0),
        ("RB-01", "TMT Fe500D Steel Reinforcement (BBS)", "RCC", "reinforcement", "Fe500D", 12.0, "kg", 72.0, "material_only", 3.0),
        ("DR-01", "Flush Timber Door Shutter & Frame (900x2100mm)", "Interior", "mep_fixture", "BWR", 35.0, "Nos.", 14500.0, "composite", 0.0),
        ("FX-01", "LED Recessed Downlight / MEP Fixture 15W", "MEP", "mep_fixture", "IP44", None, "Nos.", 1250.0, "material_only", 0.0),
        ("PL-01", "CPVC Concealed Plumbing Pipe 25mm", "MEP", "mep_pipe", "SDR-11", 25.0, "m", 320.0, "material_only", 2.0),
    ]
    for code, desc, cat, wi, grade, thick, unit, rate, basis, wast in catalog:
        item = db.query(ItemMaster).filter(ItemMaster.material_code == code).first()
        if not item:
            item = ItemMaster(
                material_code=code,
                description=desc,
                category=cat,
                work_item=wi,
                grade=grade,
                thickness_mm=thick,
                unit=unit,
                specification=f"Approved August Tower Specification — {desc}",
            )
            db.add(item)
            db.flush()
            db.add(
                RateMaster(
                    item_id=item.id,
                    unit_rate=rate,
                    currency="INR",
                    rate_basis=basis,
                    wastage_pct=wast,
                    effective_date=date(2026, 1, 1),
                    location="Mumbai",
                    supplier="August Tower Approved Rate Master",
                    rate_version="v1.0",
                    is_active=True,
                )
            )

    # 4. August Tower Pilot Project (Slide 15)
    project = db.query(Project).filter(Project.code == "AUG-TWR-01").first()
    if not project:
        project = Project(
            code="AUG-TWR-01",
            name="August Tower — Interior & QTO Pilot",
            client_name="August Tower",
            location="Mumbai",
            description="Controlled MVP pilot covering Door & Fixture count, Flooring layout (TL-01), False ceiling, Brickwork, and RCC takeoff.",
            pilot_phase="03_end_to_end_mvp",
            status="active",
        )
        db.add(project)
        db.flush()

        # Ground Truth Annotations (Slide 9 & 16 demo values)
        db.add_all(
            [
                GroundTruthAnnotation(
                    project_id=project.id,
                    element_code="ROOM_001",
                    material_code="TL-01",
                    expected_length_mm=5000.0,
                    expected_width_mm=4000.0,
                    expected_quantity=20.0,
                    unit="m2",
                    tolerance_pct=2.0,
                    verified_by="August Tower Lead QS",
                ),
                GroundTruthAnnotation(
                    project_id=project.id,
                    element_code="DR-01",
                    material_code="DR-01",
                    expected_quantity=4.0,
                    unit="Nos.",
                    tolerance_pct=0.0,
                    verified_by="August Tower Lead QS",
                ),
            ]
        )

    db.commit()
