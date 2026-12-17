from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, boq, drawings, elements, evaluation, jobs, projects, rates, validation
from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.services.seed import seed_initial_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-Powered Automated BOQ System (FastAPI + Celery/Redis + PostgreSQL + S3 + PyMuPDF + ezdxf + OpenCV + PyTorch + OCR + Shapely/NumPy + OpenPyXL + Multimodal LLM)",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(drawings.router)
app.include_router(jobs.router)
app.include_router(elements.router)
app.include_router(rates.router)
app.include_router(boq.router)
app.include_router(validation.router)
app.include_router(evaluation.router)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
    }
