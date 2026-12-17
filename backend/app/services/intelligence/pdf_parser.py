import re
from pathlib import Path
from typing import Any
import fitz  # PyMuPDF


DIM_PAIR_REGEX = re.compile(
    r"(\d+(?:\.\d+)?)\s*(mm|cm|m|ft)?\s*[x×X]\s*(\d+(?:\.\d+)?)\s*(mm|cm|m|ft)?",
    re.IGNORECASE,
)
SINGLE_DIM_REGEX = re.compile(r"(\d+(?:\.\d+)?)\s*(mm|cm|m)\b", re.IGNORECASE)
MATERIAL_CODE_REGEX = re.compile(r"\b([A-Z]{2,4}-\d{2,3})\b")
ROOM_TAG_REGEX = re.compile(r"\b(ROOM[_\-\s]?\d+|LIVING|BEDROOM|LOBBY|CORRIDOR|KITCHEN|OFFICE|TOILET|HALL)\b", re.IGNORECASE)
SCALE_REGEX = re.compile(r"SCALE\s*[:\-]?\s*(1\s*:\s*\d+|NTS|NOT\s+TO\s+SCALE)", re.IGNORECASE)


def to_mm(value: float, unit: str | None) -> float:
    u = (unit or "m").lower().strip()
    if u == "mm":
        return float(value)
    if u == "cm":
        return float(value) * 10.0
    if u == "ft":
        return float(value) * 304.8
    return float(value) * 1000.0


def inspect_pdf_type(pdf_path: str | Path) -> dict[str, Any]:
    """Determine if PDF is vector-rich or scanned image-based using PyMuPDF."""
    doc = fitz.open(str(pdf_path))
    total_chars = 0
    total_drawings = 0
    total_images = 0
    for page in doc:
        total_chars += len(page.get_text("text").strip())
        total_drawings += len(page.get_drawings())
        total_images += len(page.get_images(full=True))
    page_count = len(doc)
    doc.close()
    is_vector = total_chars >= 20 or total_drawings >= 5
    return {
        "page_count": page_count,
        "total_chars": total_chars,
        "total_drawings": total_drawings,
        "total_images": total_images,
        "file_format": "vector_pdf" if is_vector else "scanned_pdf",
    }


def render_pdf_pages(pdf_path: str | Path, output_dir: str | Path, dpi: int = 180) -> list[dict[str, Any]]:
    """Render all PDF pages to PNG images for Drawing Viewer and OpenCV/OCR/LLM."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(str(pdf_path))
    rendered = []
    zoom = dpi / 72.0
    mat = fitz.Matrix(zoom, zoom)
    for idx, page in enumerate(doc, start=1):
        pix = page.get_pixmap(matrix=mat, alpha=False)
        img_path = out_dir / f"page_{idx}.png"
        pix.save(str(img_path))
        rendered.append(
            {
                "page": idx,
                "image_path": str(img_path),
                "width_px": pix.width,
                "height_px": pix.height,
                "page_width_pt": page.rect.width,
                "page_height_pt": page.rect.height,
            }
        )
    doc.close()
    return rendered


def parse_vector_pdf(pdf_path: str | Path) -> dict[str, Any]:
    """Extract embedded text, dimension labels, material codes, and vector geometry via PyMuPDF."""
    doc = fitz.open(str(pdf_path))
    pages_data = []
    full_text_chunks = []
    elements = []
    scale_text = ""
    is_nts = False

    elem_counter = 1
    for page_num, page in enumerate(doc, start=1):
        text = page.get_text("text")
        full_text_chunks.append(text)
        words = page.get_text("words")  # (x0, y0, x1, y1, word, block, line, word_no)
        drawings = page.get_drawings()

        # Detect scale & NTS
        scale_match = SCALE_REGEX.search(text)
        if scale_match:
            scale_text = scale_match.group(1).strip()
            if "NTS" in scale_text.upper() or "NOT" in scale_text.upper():
                is_nts = True
        elif "NTS" in text.upper() or "NOT TO SCALE" in text.upper():
            scale_text = "NTS"
            is_nts = True

        # Extract candidate bounding boxes from vector rectangles
        vector_rects = []
        for d in drawings:
            rect = d.get("rect")
            if rect and rect.width > 40 and rect.height > 40:
                vector_rects.append(
                    {
                        "x": round(rect.x0, 2),
                        "y": round(rect.y0, 2),
                        "w": round(rect.width, 2),
                        "h": round(rect.height, 2),
                        "page_width": round(page.rect.width, 2),
                        "page_height": round(page.rect.height, 2),
                    }
                )

        # Line-by-line context parsing for structured items
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        materials_in_page = MATERIAL_CODE_REGEX.findall(text)
        rooms_in_page = ROOM_TAG_REGEX.findall(text)

        # Match dimension pairs (e.g., 5m x 4m or 5000 x 4000 mm)
        pair_matches = list(DIM_PAIR_REGEX.finditer(text))
        for idx, m in enumerate(pair_matches):
            v1, u1, v2, u2 = m.group(1), m.group(2), m.group(3), m.group(4)
            unit_used = u2 or u1 or ("mm" if float(v1) > 100 else "m")
            length_mm = to_mm(float(v1), unit_used)
            width_mm = to_mm(float(v2), unit_used)

            # Nearby context window in text
            start = max(0, m.start() - 140)
            end = min(len(text), m.end() + 140)
            ctx = text[start:end]

            mat_match = MATERIAL_CODE_REGEX.search(ctx)
            mat_code = mat_match.group(1) if mat_match else (materials_in_page[idx] if idx < len(materials_in_page) else None)
            room_match = ROOM_TAG_REGEX.search(ctx)
            room_tag = room_match.group(1).upper().replace(" ", "_") if room_match else (
                rooms_in_page[idx].upper().replace(" ", "_") if idx < len(rooms_in_page) else f"ROOM_{elem_counter:03d}"
            )

            el_type, work_cat = _infer_type_from_code_and_context(mat_code, ctx)
            region = vector_rects[idx] if idx < len(vector_rects) else _find_word_region(words, m.group(0), page.rect)

            elements.append(
                {
                    "element_id": room_tag if room_tag.startswith("ROOM") else f"{room_tag}_{elem_counter:03d}",
                    "element_type": el_type,
                    "work_category": work_cat,
                    "label": f"{room_tag} ({v1}{unit_used} x {v2}{unit_used})",
                    "length_mm": round(length_mm, 2),
                    "width_mm": round(width_mm, 2),
                    "height_mm": 3000.0 if work_cat in ("wall", "brickwork", "painting", "beam_column") else None,
                    "thickness_mm": 150.0 if work_cat == "concrete_slab" else (230.0 if work_cat == "brickwork" else None),
                    "count": 1,
                    "material_code": mat_code,
                    "raw_unit": unit_used,
                    "source_page": page_num,
                    "source_region": region,
                    "cad_entity_ref": f"PDF-P{page_num}-VEC-{elem_counter}",
                    "extraction_method": "vector_pdf_parser",
                    "confidence": 0.94,
                    "status": "pending_review",
                    "notes": ctx.replace("\n", " ").strip()[:240],
                }
            )
            elem_counter += 1

        # Detect fixture / door counts mentioned explicitly (e.g. "DR-01 x 6" or "12 Nos")
        fixture_regex = re.compile(r"\b(DR-\d{2}|FX-\d{2}|EL-\d{2}|PL-\d{2})\b[^\n]{0,40}?(\d+)\s*(?:Nos|NOS|nos|pcs|units)?", re.IGNORECASE)
        for fm in fixture_regex.finditer(text):
            code = fm.group(1).upper()
            cnt = int(fm.group(2))
            if cnt > 0 and cnt < 5000:
                elements.append(
                    {
                        "element_id": f"{code}_{elem_counter:03d}",
                        "element_type": "door" if code.startswith("DR") else "fixture",
                        "work_category": "mep_fixture",
                        "label": f"{code} Count ({cnt} Nos.)",
                        "length_mm": None,
                        "width_mm": None,
                        "count": cnt,
                        "material_code": code,
                        "raw_unit": "Nos.",
                        "source_page": page_num,
                        "source_region": _find_word_region(words, code, page.rect),
                        "cad_entity_ref": f"PDF-P{page_num}-TXT-{elem_counter}",
                        "extraction_method": "vector_pdf_parser",
                        "confidence": 0.91,
                        "status": "pending_review",
                        "notes": fm.group(0).strip(),
                    }
                )
                elem_counter += 1

        pages_data.append(
            {
                "page": page_num,
                "line_count": len(lines),
                "vector_rect_count": len(vector_rects),
            }
        )

    doc.close()
    return {
        "raw_text": "\n".join(full_text_chunks),
        "scale_text": scale_text or "Written dimensions",
        "is_nts": is_nts,
        "pages": pages_data,
        "elements": elements,
    }


def _find_word_region(words: list, needle: str, page_rect) -> dict[str, Any]:
    token = needle.split()[0].lower()
    for w in words:
        if token in str(w[4]).lower():
            return {
                "x": round(max(0, w[0] - 20), 2),
                "y": round(max(0, w[1] - 20), 2),
                "w": round(max(80, (w[2] - w[0]) + 60), 2),
                "h": round(max(50, (w[3] - w[1]) + 40), 2),
                "page_width": round(page_rect.width, 2),
                "page_height": round(page_rect.height, 2),
            }
    return {
        "x": 40,
        "y": 40,
        "w": 180,
        "h": 120,
        "page_width": round(page_rect.width, 2),
        "page_height": round(page_rect.height, 2),
    }


def _infer_type_from_code_and_context(mat_code: str | None, ctx: str) -> tuple[str, str]:
    c = (ctx or "").lower()
    code = (mat_code or "").upper()
    if code.startswith("TL") or "floor" in c or "tile" in c or "marble" in c or "paving" in c:
        return "room", "flooring"
    if code.startswith("FC") or "ceiling" in c:
        return "ceiling", "flooring"
    if code.startswith("SL") or "slab" in c or "rcc" in c:
        return "slab", "concrete_slab"
    if code.startswith("BM") or code.startswith("CL") or "beam" in c or "column" in c:
        return "beam_column", "beam_column"
    if code.startswith("BW") or "brick" in c or "masonry" in c or "wall" in c:
        return "wall", "brickwork"
    if code.startswith("PT") or "paint" in c:
        return "painting", "painting"
    if code.startswith("RB") or "steel" in c or "rebar" in c or "bbs" in c:
        return "reinforcement", "reinforcement"
    if code.startswith("DR") or "door" in c:
        return "door", "mep_fixture"
    return "room", "flooring"
