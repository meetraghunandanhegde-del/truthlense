from __future__ import annotations

from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import init_db
from app.api import router as api_router
from app.utils.logging import configure_logging

configure_logging(logging.DEBUG if settings.debug else logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI):
    # Startup — create all DB tables, optionally seed demo data
    init_db()
    if settings.is_demo:
        from app.services.demo_service import seed_demo_data
        from app.database import SessionLocal

        db = SessionLocal()
        try:
            seed_demo_data(db)
        finally:
            db.close()
    yield
    # Shutdown (nothing to clean up for SQLite)


app = FastAPI(
    title="TruthLens API",
    description="AI-assisted news claim verification and source credibility platform.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow all configured origins
cors_origins = list(settings.CORS_ORIGINS)
if settings.frontend_url not in cors_origins:
    cors_origins.append(settings.frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")


@app.exception_handler(Exception)
async def safe_unhandled_exception_handler(request: Request, exc: Exception):
    """Log technical errors server-side while returning a safe, non-sensitive message."""
    logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "detail": "We encountered an unexpected server issue while processing your request. Please try again or use Demo Mode.",
        },
    )


# Serve compiled frontend (SPA) if dist directory exists
frontend_dist = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
assets_dir = frontend_dist / "assets"

if assets_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")


@app.get("/", include_in_schema=False)
async def root():
    """Serve the compiled TruthLens web app if built, otherwise return API status JSON."""
    index_file = frontend_dist / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {
        "app": "TruthLens API",
        "version": "1.0.0",
        "docs": "/docs",
        "status": "running",
    }


@app.get("/{full_path:path}", include_in_schema=False)
async def serve_spa(full_path: str):
    if full_path == "api" or full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="API endpoint not found.")
    if full_path:
        file_path = frontend_dist / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(file_path)
    index_file = frontend_dist / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {
        "message": "TruthLens API",
        "version": "1.0.0",
        "docs": "/docs",
        "status": "running",
    }

