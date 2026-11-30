"""AI-Based Vehicle Rental Inspection System — Backend (FastAPI)

รัน:  uvicorn app.main:app --reload
เอกสาร API: http://localhost:8000/docs
"""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .db import Base, engine
from .routers import admin, auth, inspections, public
from .services.pipeline import detector_mode

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="AI-Based Vehicle Rental Inspection System", version="1.0.0",
              description="ระบบตรวจสภาพรถเช่าด้วยปัญญาประดิษฐ์ (YOLOv8 + Image Alignment + IoU Matching)")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False,
                   allow_methods=["*"], allow_headers=["*"])

Base.metadata.create_all(engine)
if settings.STORAGE_BACKEND == "local":
    app.mount("/files", StaticFiles(directory=str(settings.STORAGE_DIR)), name="files")

for r in (auth.router, admin.router, inspections.router, public.router):
    app.include_router(r)


@app.get("/api/health")
def health():
    return {"status": "ok", "detector": detector_mode(), "model_path": str(settings.MODEL_PATH)}
