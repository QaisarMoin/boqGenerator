from pathlib import Path
from typing import Any
import cv2
import numpy as np
import pytesseract

from app.config import get_settings
from app.services.intelligence.pdf_parser import (
    DIM_PAIR_REGEX,
    MATERIAL_CODE_REGEX,
    SCALE_REGEX,
    _infer_type_from_code_and_context,
    to_mm,
)


def preprocess_and_ocr(image_path: str | Path) -> dict[str, Any]:
    """OpenCV preprocessing + Tesseract OCR + contour/symbol detection for scanned drawings."""
    settings = get_settings()
    if settings.tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd

    img = cv2.imread(str(image_path))
    if img is None:
        return {"ocr_text": "", "contours": [], "elements": [], "is_nts": False, "scale_text": ""}

    height, width = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    denoised = cv2.GaussianBlur(gray, (3, 3), 0)
    thresh = cv2.adaptiveThreshold(
        denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 15, 4
    )

    # Detect closed rectangular contours (rooms / walls / fixtures)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    detected_boxes = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < (width * height * 0.002) or area > (width * height * 0.85):
            continue
        x, y, w, h = cv2.boundingRect(cnt)
        aspect = w / float(h) if h > 0 else 1.0
        if 0.15 <= aspect <= 8.0 and w > 30 and h > 30:
            detected_boxes.append({"x": int(x), "y": int(y), "w": int(w), "h": int(h), "area_px": float(area)})

    # Run OCR if tesseract binary is available
    ocr_text = ""
    try:
        ocr_text = pytesseract.image_to_string(gray)
    except Exception:
        ocr_text = ""

    is_nts = False
    scale_text = ""
    scale_match = SCALE_REGEX.search(ocr_text)
    if scale_match:
        scale_text = scale_match.group(1)
        if "NTS" in scale_text.upper() or "NOT" in scale_text.upper():
            is_nts = True
    elif "NTS" in ocr_text.upper() or "NOT TO SCALE" in ocr_text.upper():
        scale_text = "NTS"
        is_nts = True

    elements = []
    mats = MATERIAL_CODE_REGEX.findall(ocr_text)
    for idx, m in enumerate(DIM_PAIR_REGEX.finditer(ocr_text)):
        v1, u1, v2, u2 = m.group(1), m.group(2), m.group(3), m.group(4)
        unit_used = u2 or u1 or ("mm" if float(v1) > 100 else "m")
        ctx = ocr_text[max(0, m.start() - 100) : min(len(ocr_text), m.end() + 100)]
        mat_match = MATERIAL_CODE_REGEX.search(ctx)
        mat_code = mat_match.group(1) if mat_match else (mats[idx] if idx < len(mats) else None)
        el_type, work_cat = _infer_type_from_code_and_context(mat_code, ctx)
        box = detected_boxes[idx] if idx < len(detected_boxes) else {"x": 50, "y": 50, "w": 200, "h": 150}

        elements.append(
            {
                "element_id": f"OCR_ROOM_{idx + 1:03d}",
                "element_type": el_type,
                "work_category": work_cat,
                "label": f"OCR Detected ({v1}{unit_used} x {v2}{unit_used})",
                "length_mm": round(to_mm(float(v1), unit_used), 2),
                "width_mm": round(to_mm(float(v2), unit_used), 2),
                "count": 1,
                "material_code": mat_code,
                "raw_unit": unit_used,
                "source_region": {**box, "page_width": width, "page_height": height},
                "cad_entity_ref": f"OCR-CV-{idx + 1}",
                "extraction_method": "ocr_opencv",
                "confidence": 0.78,
                "status": "pending_review",
                "notes": ctx.replace("\n", " ").strip()[:200],
            }
        )

    return {
        "ocr_text": ocr_text,
        "image_size": {"width": width, "height": height},
        "contours": detected_boxes[:50],
        "elements": elements,
        "is_nts": is_nts,
        "scale_text": scale_text,
    }
