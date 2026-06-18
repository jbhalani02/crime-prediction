"""Future crime-volume forecasting endpoints (Prophet)."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.auth import get_current_user
from app.ml.forecasting import forecast_crime
from app.models import User
from app.schemas import ForecastRequest
from app.utils.deps import authorize_dataset, resolve_dataset
from app.utils.store import store

router = APIRouter(prefix="/api/forecast", tags=["forecast"])


def _forecast_cached(dataset_id: str, horizon: int, engine: str, user: User):
    dataset_id = authorize_dataset(dataset_id, user)
    horizon = max(7, min(horizon, 365))
    engine = engine if engine in ("auto", "lstm") else "auto"
    return store.cached(
        f"forecast::{dataset_id}::{horizon}::{engine}",
        lambda: forecast_crime(resolve_dataset(dataset_id), horizon=horizon, engine=engine),
    )


@router.post("")
def run_forecast(req: ForecastRequest, user: User = Depends(get_current_user)):
    return _forecast_cached(req.dataset_id, req.horizon, req.engine, user)


@router.get("/{dataset_id}")
def quick_forecast(
    dataset_id: str, horizon: int = 30, engine: str = "auto",
    user: User = Depends(get_current_user),
):
    return _forecast_cached(dataset_id, horizon, engine, user)
