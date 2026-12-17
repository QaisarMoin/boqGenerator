from pathlib import Path
from app.services.intelligence.cad_parser import parse_dxf_file
from app.services.intelligence.ocr_vision import preprocess_and_ocr
from app.services.intelligence.pdf_parser import inspect_pdf_type, parse_vector_pdf, render_pdf_pages
from app.services.intelligence.pytorch_detector import pytorch_detector
from scripts.generate_sample_drawings import generate_august_tower_demo_dxf, generate_august_tower_demo_pdf


def test_vector_pdf_and_pytorch_vision(tmp_path: Path):
    pdf_path = generate_august_tower_demo_pdf(tmp_path / "demo.pdf")
    meta = inspect_pdf_type(pdf_path)
    assert meta["file_format"] == "vector_pdf"

    parsed = parse_vector_pdf(pdf_path)
    assert parsed["is_nts"] is False
    codes = {el.get("material_code") for el in parsed["elements"]}
    assert "TL-01" in codes
    assert "DR-01" in codes

    pages = render_pdf_pages(pdf_path, tmp_path / "pages")
    assert len(pages) == 1
    ocr_res = preprocess_and_ocr(pages[0]["image_path"])
    assert "image_size" in ocr_res
    vision_score = pytorch_detector.score_region(pages[0]["image_path"], {"x": 20, "y": 20, "w": 120, "h": 120})
    assert 0.0 <= vision_score["vision_confidence"] <= 1.0


def test_dxf_parser_with_ezdxf(tmp_path: Path):
    dxf_path = generate_august_tower_demo_dxf(tmp_path / "demo.dxf")
    parsed = parse_dxf_file(dxf_path)
    assert parsed["insunits"] == 4
    poly_els = [e for e in parsed["elements"] if e["extraction_method"] == "ezdxf" and e.get("length_mm")]
    blk_els = [e for e in parsed["elements"] if e.get("element_type") == "door"]
    assert len(poly_els) >= 1
    assert poly_els[0]["length_mm"] == 5000.0
    assert poly_els[0]["width_mm"] == 4000.0
    assert blk_els[0]["count"] == 4
