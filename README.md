# August Tower — AI-Powered Automated BOQ System

Implementation of the proposed **AI-Powered Automated BOQ Software Architecture** (`Drawing → Quantity → Cost`) built strictly with the exact technology stack specified in the architecture blueprint.

## Technology Stack (Exact Match)

| Layer | Implemented Technology |
|---|---|
| **Frontend** | **React (Vite, 100% JavaScript)** + React Router + Tailwind CSS |
| **Backend & Jobs** | **Python FastAPI** • **Redis + Celery** |
| **Database & Storage** | **PostgreSQL** (SQLAlchemy + Alembic) • **S3-compatible storage** (MinIO / boto3) |
| **AI & Vision** | **Multimodal LLM API** (OpenAI / Gemini) • **OpenCV** • **PyTorch** (`ArchitecturalSymbolNet`) • **RAG Knowledge Base** |
| **PDF / CAD / OCR** | **PyMuPDF** (`fitz`) • **ezdxf** • **Licensed DWG SDK/Converter Adapter** (ODA / LibreDWG) • **Tesseract OCR** (`pytesseract`) |
| **Geometry & Exports** | **Shapely** • **NumPy** • **OpenPyXL** (`.xlsx`) • **ReportLab** (`.pdf`) |
| **Deployment** | **Docker** & **Docker Compose** |

## Architecture Highlights

1. **Drawing Processing Pipeline**:
   - **Vector PDF**: PyMuPDF text, vector paths, dimension extraction, and page rendering.
   - **Scanned PDF / Images**: OpenCV adaptive preprocessing, contour detection, Tesseract OCR, and PyTorch region scoring.
   - **DWG / DXF**: `ezdxf` entity, layer, closed polyline, `$INSUNITS`, and block count extraction (+ `DwgConverterAdapter` for binary `.dwg`).
   - **Scale Validation**: Written dimensions are preferred; `NTS` (Not To Scale) drawings are automatically flagged.
2. **Hybrid AI Responsibility**:
   - Multimodal LLM + RAG interprets notes, legends, and schedules into structured JSON (`element_id`, `type`, `length_mm`, `width_mm`, `material_code`, `source_page`, `status`).
   - **LLM never performs final arithmetic.**
3. **Deterministic QTO & Rate Mapping**:
   - Shapely + NumPy execute verified formulas for Flooring, Slabs, Beams/Columns, Brickwork, Painting, Reinforcement (BBS), and MEP Fixtures/Pipes.
   - Versioned Rate Master (`material_only` vs `composite` basis) prevents double counting of wastage/labour. Missing rates are flagged — never invented.
4. **Validation, Review & Export**:
   - Flags missing dimensions, revision conflicts, duplicate quantities, unit mismatches, and NTS scale warnings.
   - Interactive Drawing Viewer with source overlays, editable dimensions, correction history, Engineer Approval gate, and live Excel/PDF exports.

## Quick Start (Docker Compose)

```bash
cp .env.example .env
docker compose up --build
```

- **Frontend (Next.js JS)**: http://localhost:3000
- **Backend API Docs (FastAPI)**: http://localhost:8000/docs
- **MinIO Console (S3 Storage)**: http://localhost:9001

## Local Development (Without Docker)

### Backend
```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend (JavaScript)
```bash
cd frontend
npm install
npm run dev
```
