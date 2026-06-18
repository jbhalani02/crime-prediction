"""Hotspot detection & geospatial endpoints (DBSCAN / K-Means)."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.auth import get_current_user
from app.ml.analytics import apply_filters
from app.ml.hotspots import compare_algorithms, detect_hotspots
from app.models import User
from app.schemas import HotspotRequest
from app.utils.deps import authorize_dataset, resolve_dataset
from app.utils.store import store

router = APIRouter(prefix="/api/hotspots", tags=["hotspots"])


@router.post("/detect")
def detect(req: HotspotRequest, user: User = Depends(get_current_user)):
    authorize_dataset(req.dataset_id, user)
    df = resolve_dataset(req.dataset_id)
    return detect_hotspots(
        df,
        algorithm=req.algorithm,
        eps=req.eps,
        min_samples=req.min_samples,
        n_clusters=req.n_clusters,
    )


@router.get("/{dataset_id}/compare")
def compare(dataset_id: str, user: User = Depends(get_current_user)):
    dataset_id = authorize_dataset(dataset_id, user)
    return store.cached(
        f"hotspots-compare::{dataset_id}",
        lambda: compare_algorithms(resolve_dataset(dataset_id)),
    )


@router.get("/{dataset_id}/points")
def points(
    dataset_id: str,
    crime_type: Optional[str] = Query(None),
    area: Optional[str] = Query(None),
    risk_level: Optional[str] = Query(None),
    limit: int = Query(5000, le=20000),
    user: User = Depends(get_current_user),
):
    """Return raw incident coordinates for the map (capped)."""
    dataset_id = authorize_dataset(dataset_id, user)
    df = resolve_dataset(dataset_id)
    df = apply_filters(df, crime_type, area)
    if "latitude" not in df.columns:
        return {"available": False, "points": [], "count": 0}
    geo = df.dropna(subset=["latitude", "longitude"])
    geo = geo[geo["latitude"].between(-90, 90) & geo["longitude"].between(-180, 180)]
    geo = geo.head(limit)
    pts = [
        {
            "lat": round(float(r.latitude), 6),
            "lng": round(float(r.longitude), 6),
            "type": str(r.crime_type),
            "area": str(r.area),
            "hour": int(r.hour) if not isinstance(r.hour, float) or r.hour == r.hour else 12,
        }
        for r in geo.itertuples()
    ]
    return {"available": True, "points": pts, "count": len(pts)}
