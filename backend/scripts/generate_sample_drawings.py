from pathlib import Path
import ezdxf
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def generate_august_tower_demo_pdf(output_path: str | Path) -> Path:
    """Generates a realistic Vector PDF drawing matching Slide 9 & Slide 15 August Tower Pilot."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4

    # Title block
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, height - 45, "AUGUST TOWER — TYPICAL FLOOR INTERIOR FLOORING & DOOR PLAN")
    c.setFont("Helvetica", 10)
    c.drawString(40, height - 65, "Drawing No: AT-INT-101 | Rev: R0 | Discipline: Interior | Scale: 1:100")

    # Room 1: 5m x 4m (Slide 9 demo: 20 m2, TL-01, 5% wastage -> 21 m2 x 850 = INR 17,850)
    c.setLineWidth(1.5)
    c.rect(60, height - 300, 220, 175)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(95, height - 180, "ROOM_001 LIVING HALL")
    c.setFont("Helvetica", 10)
    c.drawString(95, height - 200, "Flooring: TL-01 (Vitrified Tile)")
    c.drawString(95, height - 220, "Dimensions: 5 m x 4 m")

    # Room 2: False ceiling & lobby paving
    c.rect(310, height - 300, 210, 175)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(335, height - 180, "ROOM_002 LOBBY CEILING")
    c.setFont("Helvetica", 10)
    c.drawString(335, height - 200, "Ceiling: FC-01 (Gypsum False Ceiling)")
    c.drawString(335, height - 220, "Dimensions: 6 m x 3.5 m")

    # Room 3: Brickwork wall sample
    c.rect(60, height - 520, 220, 150)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(85, height - 420, "ROOM_003 CORRIDOR WALL")
    c.setFont("Helvetica", 10)
    c.drawString(85, height - 440, "Brickwork: BW-01 (AAC 230mm)")
    c.drawString(85, height - 460, "Dimensions: 8000 mm x 230 mm")

    # Schedule / Legend notes
    c.setFont("Helvetica-Bold", 11)
    c.drawString(320, height - 380, "DOOR & FIXTURE SCHEDULE")
    c.setFont("Helvetica", 10)
    c.drawString(320, height - 405, "DR-01 Flush Timber Door: 4 Nos")
    c.drawString(320, height - 425, "FX-01 LED Recessed Downlight: 12 Nos")
    c.drawString(320, height - 455, "NOTES: Use written dimensions only.")

    c.showPage()
    c.save()
    return path


def generate_august_tower_demo_dxf(output_path: str | Path) -> Path:
    """Generates a real CAD DXF drawing with layers, closed polylines, text, and blocks."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4  # mm
    msp = doc.modelspace()

    doc.layers.add("A-FLOOR-TL01")
    doc.layers.add("A-DOOR")

    # 5000mm x 4000mm closed room polyline
    msp.add_lwpolyline([(0, 0), (5000, 0), (5000, 4000), (0, 4000)], close=True, dxfattribs={"layer": "A-FLOOR-TL01"})
    msp.add_text("ROOM_001 TL-01 5000 x 4000 mm", dxfattribs={"insert": (500, 2000), "height": 200, "layer": "A-FLOOR-TL01"})

    # Door block definition + 4 inserts
    blk = doc.blocks.new(name="DR-01_DOOR")
    blk.add_line((0, 0), (900, 0))
    for i in range(4):
        msp.add_blockref("DR-01_DOOR", (i * 1200, 0), dxfattribs={"layer": "A-DOOR"})

    doc.saveas(str(path))
    return path


if __name__ == "__main__":
    out_dir = Path(__file__).resolve().parent.parent / "sample_drawings"
    pdf_p = generate_august_tower_demo_pdf(out_dir / "August_Tower_Typical_Floor.pdf")
    dxf_p = generate_august_tower_demo_dxf(out_dir / "August_Tower_Typical_Floor.dxf")
    print(f"Generated: {pdf_p} and {dxf_p}")
