import base64
import json
from pathlib import Path
from typing import Any
import httpx

from app.config import get_settings


SYSTEM_PROMPT = """You are an expert Quantity Surveying & Civil Engineering Drawing Interpreter.
Your job is to interpret drawing notes, legends, schedules, and visual context and output structured engineering elements in JSON.
CRITICAL RULES:
1. NEVER perform final BOQ arithmetic, wastage calculations, or invent prices/rates.
2. Only extract raw dimensions (converted to mm), element types, material codes, counts, and source references.
3. Prefer written dimensions over visual scaling. If 'NTS' appears, set is_nts=true.
4. Return valid JSON with key "elements" matching:
{
  "discipline_detected": "Interior|Architectural|RCC|Landscape|MEP",
  "is_nts": false,
  "elements": [
    {
      "element_id": "ROOM_001",
      "element_type": "room|flooring|slab|beam_column|wall|painting|reinforcement|door|fixture",
      "work_category": "flooring|concrete_slab|beam_column|brickwork|painting|reinforcement|mep_fixture",
      "label": "Living Room Flooring",
      "length_mm": 5000,
      "width_mm": 4000,
      "height_mm": null,
      "thickness_mm": null,
      "count": 1,
      "material_code": "TL-01",
      "source_page": 1,
      "confidence": 0.9,
      "notes": "Extracted from drawing schedule"
    }
  ]
}"""


def interpret_drawing_with_multimodal_llm(
    raw_text: str,
    rag_context: dict[str, Any],
    image_path: str | Path | None = None,
    parser_elements: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Calls Multimodal LLM API (OpenAI or Gemini) when API key is configured.
    Falls back cleanly to RAG-assisted deterministic structuring when offline.
    """
    settings = get_settings()
    parser_elements = parser_elements or []

    user_prompt = (
        "Interpret this construction drawing text, notes, legends, and image (if attached).\n"
        f"RAG Approved Materials & Legends:\n{json.dumps(rag_context, indent=2)}\n\n"
        f"Already parsed geometric candidates:\n{json.dumps(parser_elements[:12], indent=2)}\n\n"
        f"Drawing text:\n{(raw_text or '')[:3500]}"
    )

    if settings.llm_provider == "openai" and settings.openai_api_key:
        try:
            content: list[dict[str, Any]] = [{"type": "text", "text": user_prompt}]
            if image_path and Path(image_path).exists():
                b64 = base64.b64encode(Path(image_path).read_bytes()).decode("utf-8")
                content.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}})

            resp = httpx.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                json={
                    "model": settings.openai_model,
                    "response_format": {"type": "json_object"},
                    "temperature": 0.1,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": content},
                    ],
                },
                timeout=45.0,
            )
            resp.raise_for_status()
            payload = resp.json()["choices"][0]["message"]["content"]
            parsed = json.loads(payload)
            return {"mode": f"openai:{settings.openai_model}", "data": parsed}
        except Exception as exc:
            return {"mode": f"fallback_after_error:{exc}", "data": {"elements": []}}

    if settings.llm_provider == "gemini" and settings.gemini_api_key:
        try:
            parts: list[dict[str, Any]] = [{"text": SYSTEM_PROMPT + "\n\n" + user_prompt}]
            if image_path and Path(image_path).exists():
                b64 = base64.b64encode(Path(image_path).read_bytes()).decode("utf-8")
                parts.append({"inline_data": {"mime_type": "image/png", "data": b64}})

            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{settings.gemini_model}:generateContent?key={settings.gemini_api_key}"
            )
            resp = httpx.post(
                url,
                json={
                    "contents": [{"parts": parts}],
                    "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
                },
                timeout=45.0,
            )
            resp.raise_for_status()
            text_out = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
            return {"mode": f"gemini:{settings.gemini_model}", "data": json.loads(text_out)}
        except Exception as exc:
            return {"mode": f"fallback_after_error:{exc}", "data": {"elements": []}}

    # Offline / no API key mode: enrich parser elements with RAG material codes
    known_codes = {m["material_code"] for m in rag_context.get("retrieved_materials", [])}
    enriched = []
    for el in parser_elements:
        item = dict(el)
        if not item.get("material_code"):
            # Try matching from RAG material codes mentioned in notes
            notes_up = (item.get("notes") or "").upper()
            for code in known_codes:
                if code in notes_up:
                    item["material_code"] = code
                    break
        enriched.append(item)

    return {
        "mode": "rag_deterministic_fallback",
        "data": {"elements": enriched},
    }
