"""FastAPI application entry point."""
from __future__ import annotations

import logging
import traceback

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.auth import seed_demo_users
from app.config import settings
from app.database import SessionLocal, init_db
from app.routers import analytics, auth, datasets, forecast, hotspots, prediction, reports
from app.utils.store import store

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("crime-intel")

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Enterprise AI platform for crime analytics, hotspot detection, "
                "forecasting and law-enforcement decision support.",
)

# Auth uses a Bearer token (no cookies), so we allow any origin and disable
# credentialed CORS. This lets the deployed frontend call the API directly,
# avoiding the request-size limit of proxying large uploads through Vercel.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth.router)
app.include_router(datasets.router)
app.include_router(analytics.router)
app.include_router(hotspots.router)
app.include_router(prediction.router)
app.include_router(forecast.router)
app.include_router(reports.router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled error on %s: %s", request.url.path, exc)
    logger.debug(traceback.format_exc())
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An unexpected error occurred while processing your request. "
                      "Please verify your dataset and try again.",
            "error_type": exc.__class__.__name__,
        },
    )


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    db = SessionLocal()
    try:
        seed_demo_users(db)
    finally:
        db.close()
    # No sample dataset is loaded — all analysis is driven by user uploads.


@app.get("/")
def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "operational",
        "docs": "/docs",
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "datasets_loaded": len(store.list_ids()),
        "version": settings.APP_VERSION,
    }
