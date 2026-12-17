import os
from pathlib import Path
from fastapi.testclient import TestClient


def test_end_to_end_boq_workflow(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "test_boq.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("LOCAL_STORAGE_DIR", str(tmp_path / "storage"))
    monkeypatch.setenv("CELERY_TASK_ALWAYS_EAGER", "true")

    from app.config import get_settings
    get_settings.cache_clear()

    # Rebind database module for isolated test DB
    import importlib
    import app.database as db_mod
    importlib.reload(db_mod)
    import app.main as main_mod
    importlib.reload(main_mod)

    with TestClient(main_mod.app) as client:
        assert client.get("/health").status_code == 200

        # 1. Seeded August Tower pilot project exists
        projects = client.get("/api/projects").json()
        assert len(projects) >= 1
        pid = projects[0]["id"]

        # 2. Seed & process demo drawing (Slide 9 TL-01 + FC-01 + BW-01 + DR-01)
        demo_res = client.post(f"/api/projects/{pid}/seed-demo-drawing")
        assert demo_res.status_code == 201
        drawing_id = demo_res.json()["drawing_id"]

        # 3. Inspect drawing & rendered page
        drawing = client.get(f"/api/drawings/{drawing_id}").json()
        assert drawing["processing_status"] == "processed"
        assert len(drawing["elements"]) >= 4
        assert client.get(f"/api/drawings/{drawing_id}/page/1").status_code == 200

        # 4. Edit an element dimension & verify correction history
        first_el = drawing["elements"][0]
        patch_res = client.patch(
            f"/api/elements/{first_el['id']}",
            json={"length_mm": 5000, "width_mm": 4000, "status": "approved"},
        )
        assert patch_res.status_code == 200
        assert len(patch_res.json()["engineer_correction_history"]) >= 1

        # 5. Generate Draft BOQ
        boq_res = client.post(f"/api/boq/generate/{pid}")
        assert boq_res.status_code == 201
        report_id = boq_res.json()["report_id"]

        report = client.get(f"/api/boq/reports/{report_id}").json()
        assert report["status"] == "draft"
        assert report["total_amount"] > 0

        # Verify TL-01 item matches Slide 9 (20 m2 net, 21 m2 purchase, 17,850 INR)
        tl01 = next(it for it in report["items"] if it["material_code"] == "TL-01")
        assert tl01["net_qty"] == 20.0
        assert tl01["purchase_qty"] == 21.0
        assert tl01["amount"] == 17850.0

        # 6. Approve BOQ & export Excel + PDF
        app_res = client.post(
            f"/api/boq/reports/{report_id}/approve",
            json={"approved_by": "Lead QS Engineer"},
        )
        assert app_res.status_code == 200
        assert app_res.json()["status"] == "approved"

        xlsx = client.get(f"/api/boq/reports/{report_id}/export/excel")
        assert xlsx.status_code == 200
        assert len(xlsx.content) > 1000

        pdf = client.get(f"/api/boq/reports/{report_id}/export/pdf")
        assert pdf.status_code == 200
        assert pdf.content.startswith(b"%PDF")

        # 7. Ground truth evaluation (Slide 16)
        eval_res = client.get(f"/api/evaluation/{pid}").json()
        assert eval_res["ground_truth_count"] >= 2
        assert eval_res["extraction_accuracy_pct"] == 100.0
