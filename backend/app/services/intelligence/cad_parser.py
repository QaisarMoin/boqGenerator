import subprocess
from pathlib import Path
from typing import Any
import ezdxf
from shapely.geometry import Polygon

from app.config import get_settings
from app.services.intelligence.pdf_parser import (
    DIM_PAIR_REGEX,
    MATERIAL_CODE_REGEX,
    _infer_type_from_code_and_context,
    to_mm,
)


INSUNITS_TO_MM = {
    0: 1.0,      # Unitless -> assume mm in architectural CAD
    1: 25.4,     # Inches
    2: 304.8,    # Feet
    4: 1.0,      # Millimeters
    5: 10.0,     # Centimeters
    6: 1000.0,   # Meters
}


class DwgConverterAdapter:
    """Licensed DWG SDK / converter adapter (ODA File Converter or LibreDWG CLI) — Slide 4 & 12."""

    def __init__(self):
        self.settings = get_settings()

    def is_configured(self) -> bool:
        return bool(self.settings.dwg_converter_bin and Path(self.settings.dwg_converter_bin).exists())

    def convert_dwg_to_dxf(self, dwg_path: str | Path, output_dir: str | Path) -> Path:
        dwg = Path(dwg_path)
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        dxf_target = out_dir / f"{dwg.stem}.dxf"

        if not self.is_configured():
            raise RuntimeError(
                "Licensed DWG SDK/converter is not configured (set DWG_CONVERTER_BIN in .env). "
                "Upload DXF or configure ODAFileConverter/dwg2dxf to process binary DWG files."
            )

        bin_path = self.settings.dwg_converter_bin
        if self.settings.dwg_converter_type == "libredwg":
            subprocess.run([bin_path, str(dwg), "-o", str(dxf_target)], check=True, timeout=60)
        else:
            # ODAFileConverter InputFolder OutputFolder OutputVersion OutputFileType Recurse Audit
            subprocess.run(
                [bin_path, str(dwg.parent), str(out_dir), "ACAD2018", "DXF", "0", "1", dwg.name],
                check=True,
                timeout=60,
            )

        if not dxf_target.exists():
            raise FileNotFoundError(f"DWG converter ran but expected DXF output missing: {dxf_target}")
        return dxf_target


dwg_converter = DwgConverterAdapter()


def parse_dxf_file(dxf_path: str | Path) -> dict[str, Any]:
    """Extract CAD entities, layers, blocks, polygons, text & units using ezdxf."""
    doc = ezdxf.readfile(str(dxf_path))
    msp = doc.modelspace()
    insunits = int(doc.header.get("$INSUNITS", 4))
    scale_to_mm = INSUNITS_TO_MM.get(insunits, 1.0)

    layers = [layer.dxf.name for layer in doc.layers]
    texts = []
    elements = []
    elem_idx = 1

    # Gather TEXT and MTEXT annotations
    for entity in msp.query("TEXT MTEXT"):
        raw = entity.dxf.text if entity.dxftype() == "TEXT" else entity.text
        pos = entity.dxf.insert
        texts.append(
            {
                "text": raw.strip(),
                "layer": entity.dxf.layer,
                "x_mm": float(pos.x) * scale_to_mm,
                "y_mm": float(pos.y) * scale_to_mm,
                "handle": entity.dxf.handle,
            }
        )

    # Gather closed polylines (rooms / slabs / zones)
    for poly in msp.query("LWPOLYLINE"):
        if not poly.closed:
            continue
        pts = [(float(p[0]) * scale_to_mm, float(p[1]) * scale_to_mm) for p in poly.get_points("xy")]
        if len(pts) < 3:
            continue
        shapely_poly = Polygon(pts)
        if shapely_poly.area <= 0:
            continue
        minx, miny, maxx, maxy = shapely_poly.bounds
        length_mm = round(maxx - minx, 2)
        width_mm = round(maxy - miny, 2)

        # Find text inside or nearest to polygon
        matched_text = ""
        for t in texts:
            if minx - 200 <= t["x_mm"] <= maxx + 200 and miny - 200 <= t["y_mm"] <= maxy + 200:
                matched_text += " " + t["text"]

        mat_match = MATERIAL_CODE_REGEX.search(matched_text)
        mat_code = mat_match.group(1) if mat_match else None
        layer_ctx = f"{poly.dxf.layer} {matched_text}"
        el_type, work_cat = _infer_type_from_code_and_context(mat_code, layer_ctx)

        elements.append(
            {
                "element_id": f"CAD_POLY_{elem_idx:03d}",
                "element_type": el_type,
                "work_category": work_cat,
                "label": f"{poly.dxf.layer}: {matched_text.strip() or f'Zone {elem_idx}'}",
                "length_mm": length_mm,
                "width_mm": width_mm,
                "polygon_coords_mm": [[round(x, 2), round(y, 2)] for x, y in pts],
                "count": 1,
                "material_code": mat_code,
                "raw_unit": "mm",
                "source_page": 1,
                "source_region": {"x": round(minx, 2), "y": round(miny, 2), "w": length_mm, "h": width_mm},
                "cad_entity_ref": f"DXF:{poly.dxf.layer}:{poly.dxf.handle}",
                "extraction_method": "ezdxf",
                "confidence": 0.97,
                "status": "pending_review",
                "notes": matched_text.strip()[:200],
            }
        )
        elem_idx += 1

    # Gather block inserts (doors, fixtures)
    block_counts: dict[str, dict[str, Any]] = {}
    for ins in msp.query("INSERT"):
        bname = ins.dxf.name
        key = f"{ins.dxf.layer}::{bname}"
        if key not in block_counts:
            block_counts[key] = {
                "block_name": bname,
                "layer": ins.dxf.layer,
                "count": 0,
                "handles": [],
            }
        block_counts[key]["count"] += 1
        block_counts[key]["handles"].append(ins.dxf.handle)

    for key, info in block_counts.items():
        bname_upper = info["block_name"].upper()
        mat_match = MATERIAL_CODE_REGEX.search(bname_upper)
        mat_code = mat_match.group(1) if mat_match else ("DR-01" if "DOOR" in bname_upper else "FX-01")
        elements.append(
            {
                "element_id": f"CAD_BLK_{elem_idx:03d}",
                "element_type": "door" if "DOOR" in bname_upper else "fixture",
                "work_category": "mep_fixture",
                "label": f"Block {info['block_name']} ({info['layer']})",
                "length_mm": None,
                "width_mm": None,
                "count": info["count"],
                "material_code": mat_code,
                "raw_unit": "Nos.",
                "source_page": 1,
                "source_region": {},
                "cad_entity_ref": f"DXF-BLOCK:{info['block_name']}:{info['handles'][0]}",
                "extraction_method": "ezdxf",
                "confidence": 0.96,
                "status": "pending_review",
                "notes": f"Aggregated {info['count']} block inserts on layer {info['layer']}",
            }
        )
        elem_idx += 1

    # Fallback: parse dimension pairs from CAD text annotations if no closed polylines existed
    if not any(e.get("length_mm") for e in elements):
        joined = "\n".join(t["text"] for t in texts)
        for m in DIM_PAIR_REGEX.finditer(joined):
            v1, u1, v2, u2 = m.group(1), m.group(2), m.group(3), m.group(4)
            unit_used = u2 or u1 or "mm"
            mat_match = MATERIAL_CODE_REGEX.search(joined)
            elements.append(
                {
                    "element_id": f"CAD_TXT_{elem_idx:03d}",
                    "element_type": "room",
                    "work_category": "flooring",
                    "label": f"CAD Text Dimension ({v1}{unit_used} x {v2}{unit_used})",
                    "length_mm": round(to_mm(float(v1), unit_used), 2),
                    "width_mm": round(to_mm(float(v2), unit_used), 2),
                    "count": 1,
                    "material_code": mat_match.group(1) if mat_match else None,
                    "raw_unit": unit_used,
                    "source_page": 1,
                    "source_region": {},
                    "cad_entity_ref": f"DXF-TEXT-{elem_idx}",
                    "extraction_method": "ezdxf",
                    "confidence": 0.88,
                    "status": "pending_review",
                    "notes": m.group(0),
                }
            )
            elem_idx += 1

    raw_text = "\n".join(t["text"] for t in texts)
    is_nts = "NTS" in raw_text.upper() or "NOT TO SCALE" in raw_text.upper()
    return {
        "layers": layers,
        "insunits": insunits,
        "scale_to_mm": scale_to_mm,
        "raw_text": raw_text,
        "is_nts": is_nts,
        "elements": elements,
    }
