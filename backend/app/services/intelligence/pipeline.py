from pathlib import Path
from typing import Any
from sqlalchemy.orm import Session

from app.services.intelligence.cad_parser import dwg_converter, parse_dxf_file
from app.services.intelligence.multimodal_llm import interpret_drawing_with_multimodal_llm
from app.services.intelligence.ocr_vision import preprocess_and_ocr
from app.services.intelligence.pdf_parser import inspect_pdf_type, parse_vector_pdf, render_pdf_pages
from app.services.intelligence.pytorch_detector import pytorch_detector
from app.services.intelligence.rag_kb import retrieve_engineering_context


DISCIPLINE_KEYWORDS = {
    "RCC": ["slab", "beam", "column", "rebar", "bbs", "m25", "m30", "rcc", "structural"],
    "Interior": ["tile", "flooring", "ceiling", "gypsum", "paint", "door", "tl-01", "fc-01", "interior"],
    "Landscape": ["paving", "landscape", "kerb", "planter", "hardscape"],
    "MEP": ["electrical", "plumbing", "hvac", "fixture", "pipe", "conduit", "el-", "pl-"],
    "Architectural": ["plan", "elevation", "section", "room", "wall", "brickwork"],
}


def classify_discipline(raw_text: str, default_discipline: str = "Interior") -> str:
    text_l = (raw_text or "").lower()
    best_disc = default_discipline
    best_score = 0
    for disc, words in DISCIPLINE_KEYWORDS.items():
        score = sum(1 for w in words if w in text_l)
        if score > best_score:
            best_score = score
            best_disc = disc
    return best_disc


def run_drawing_intelligence_pipeline(
    db: Session,
    file_path: str | Path,
    file_ext: str,
    work_dir: str | Path,
    default_discipline: str = "Interior",
) -> dict[str, Any]:
    """
    Executes the Slide 4 & Slide 5 Drawing Processing Pipeline:
    1. Format routing (Vector PDF / Scanned PDF / DXF / DWG)
    2. Parsing + OCR + OpenCV + PyTorch Vision
    3. Discipline classification
    4. Unit/Coordinate normalization & Scale validation (prefer written dimensions; flag NTS)
    5. RAG Knowledge Base retrieval + Multimodal LLM structured interpretation
    """
    path = Path(file_path)
    out_dir = Path(work_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ext = file_ext.lower().lstrip(".")

    rendered_pages: list[dict[str, Any]] = []
    raw_text = ""
    elements: list[dict[str, Any]] = []
    detected_format = ext
    scale_text = ""
    is_nts = False
    page_count = 1
    vision_logs: list[dict[str, Any]] = []

    if ext == "pdf":
        pdf_meta = inspect_pdf_type(path)
        detected_format = pdf_meta["file_format"]
        page_count = pdf_meta["page_count"]
        rendered_pages = render_pdf_pages(path, out_dir / "pages")

        if detected_format == "vector_pdf":
            parsed = parse_vector_pdf(path)
            raw_text = parsed["raw_text"]
            elements = parsed["elements"]
            scale_text = parsed["scale_text"]
            is_nts = parsed["is_nts"]

            # Also run PyTorch region confidence scoring on rendered page 1
            if rendered_pages:
                p1_img = rendered_pages[0]["image_path"]
                for el in elements:
                    region = el.get("source_region") or {}
                    if region.get("w") and region.get("h"):
                        score_info = pytorch_detector.score_region(p1_img, region)
                        vision_logs.append({"element_id": el["element_id"], **score_info})
        else:
            # Scanned PDF -> OpenCV + Tesseract OCR + PyTorch Vision
            for page_info in rendered_pages:
                ocr_res = preprocess_and_ocr(page_info["image_path"])
                raw_text += "\n" + ocr_res["ocr_text"]
                if ocr_res["is_nts"]:
                    is_nts = True
                if ocr_res["scale_text"] and not scale_text:
                    scale_text = ocr_res["scale_text"]
                for el in ocr_res["elements"]:
                    el["source_page"] = page_info["page"]
                    score_info = pytorch_detector.score_region(page_info["image_path"], el["source_region"])
                    el["confidence"] = round((el["confidence"] + score_info["vision_confidence"]) / 2.0, 3)
                    vision_logs.append({"element_id": el["element_id"], **score_info})
                    elements.append(el)

    elif ext == "dxf":
        detected_format = "dxf"
        parsed = parse_dxf_file(path)
        raw_text = parsed["raw_text"]
        elements = parsed["elements"]
        is_nts = parsed["is_nts"]
        scale_text = f"DXF $INSUNITS={parsed['insunits']}"

    elif ext == "dwg":
        detected_format = "dwg"
        dxf_path = dwg_converter.convert_dwg_to_dxf(path, out_dir / "cad_converted")
        parsed = parse_dxf_file(dxf_path)
        raw_text = parsed["raw_text"]
        elements = parsed["elements"]
        is_nts = parsed["is_nts"]
        scale_text = f"DWG->DXF $INSUNITS={parsed['insunits']}"

    elif ext in ("png", "jpg", "jpeg"):
        detected_format = "scanned_image"
        ocr_res = preprocess_and_ocr(path)
        raw_text = ocr_res["ocr_text"]
        is_nts = ocr_res["is_nts"]
        scale_text = ocr_res["scale_text"]
        for el in ocr_res["elements"]:
            el["source_page"] = 1
            score_info = pytorch_detector.score_region(path, el["source_region"])
            el["confidence"] = round((el["confidence"] + score_info["vision_confidence"]) / 2.0, 3)
            elements.append(el)
    else:
        raise ValueError(f"Unsupported drawing format: .{ext}. Supported: PDF, DXF, DWG, PNG/JPG.")

    # Step 4: Classification
    discipline = classify_discipline(raw_text, default_discipline=default_discipline)

    # Step 5: RAG + Multimodal LLM structured enrichment
    rag_ctx = retrieve_engineering_context(db, raw_text, discipline=discipline)
    first_img = rendered_pages[0]["image_path"] if rendered_pages else None
    llm_res = interpret_drawing_with_multimodal_llm(
        raw_text=raw_text,
        rag_context=rag_ctx,
        image_path=first_img,
        parser_elements=elements,
    )

    llm_elements = llm_res.get("data", {}).get("elements") or []
    if llm_res.get("mode", "").startswith(("openai:", "gemini:")) and llm_elements:
        # Merge LLM semantic insights if parser found nothing or fewer elements
        if not elements:
            for idx, le in enumerate(llm_elements, start=1):
                le.setdefault("element_id", f"LLM_EL_{idx:03d}")
                le.setdefault("extraction_method", "multimodal_llm")
                le.setdefault("status", "pending_review")
                le.setdefault("source_page", 1)
                le.setdefault("source_region", {})
                elements.append(le)
        else:
            # Enrich missing material codes from LLM output
            by_id = {x.get("element_id"): x for x in llm_elements}
            for el in elements:
                match = by_id.get(el["element_id"])
                if match and not el.get("material_code") and match.get("material_code"):
                    el["material_code"] = match["material_code"]
    elif llm_elements and elements:
        elements = llm_elements

    return {
        "file_format": detected_format,
        "page_count": page_count,
        "discipline": discipline,
        "scale_text": scale_text or "Written dimensions",
        "is_nts": is_nts,
        "rendered_pages": rendered_pages,
        "raw_text_preview": raw_text[:1500],
        "llm_mode": llm_res["mode"],
        "vision_logs": vision_logs,
        "elements": elements,
    }
