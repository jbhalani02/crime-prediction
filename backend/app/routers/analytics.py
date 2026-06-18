"""Dashboard analytics & intelligence-insight endpoints."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.auth import get_current_user
from app.ml.analytics import apply_filters, chart_data
from app.ml.insights import generate_insights
from app.ml.recommendations import generate_recommendations
from app.ml.risk_scoring import score_areas
from app.ml.weighting import total_weight
from app.models import User
from app.utils.deps import authorize_dataset, resolve_dataset
from app.utils.store import store

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/{dataset_id}/overview")
def overview(
    dataset_id: str,
    crime_type: Optional[str] = Query(None),
    area: Optional[str] = Query(None),
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    user: User = Depends(get_current_user),
):
    dataset_id = authorize_dataset(dataset_id, user)

    def compute():
        df = apply_filters(resolve_dataset(dataset_id), crime_type, area, start, end)
        insights = generate_insights(df)
        risk = score_areas(df, top_n=10)
        stats = {
            "total_crimes": total_weight(df),
            "high_risk_areas": sum(
                1 for a in risk.get("areas", []) if a["category"] in ("High", "Critical")
            ),
            "most_common_crime": insights["most_common_crime"],
            "current_risk_index": risk.get("overall_risk_index", 0),
            "risk_category": risk.get("overall_category", "Low"),
            "forecast_change_pct": insights["trend"]["change_pct"],
            "trend_direction": insights["trend"]["direction"],
        }
        return {"stats": stats, "charts": chart_data(df), "insights": insights}

    key = f"overview::{dataset_id}::{crime_type}::{area}::{start}::{end}"
    return store.cached(key, compute)


@router.get("/{dataset_id}/insights")
def insights_endpoint(dataset_id: str, user: User = Depends(get_current_user)):
    dataset_id = authorize_dataset(dataset_id, user)

    def compute():
        df = resolve_dataset(dataset_id)
        insights = generate_insights(df)
        risk = score_areas(df, top_n=15)
        return {
            "insights": insights,
            "recommendations": generate_recommendations(df, insights, risk),
        }

    return store.cached(f"insights::{dataset_id}", compute)


@router.get("/{dataset_id}/risk")
def risk_endpoint(dataset_id: str, user: User = Depends(get_current_user)):
    dataset_id = authorize_dataset(dataset_id, user)
    return store.cached(
        f"risk::{dataset_id}",
        lambda: score_areas(resolve_dataset(dataset_id), top_n=30),
    )


@router.get("/{dataset_id}/recommendations")
def recommendations_endpoint(dataset_id: str, user: User = Depends(get_current_user)):
    dataset_id = authorize_dataset(dataset_id, user)

    def compute():
        df = resolve_dataset(dataset_id)
        insights = generate_insights(df)
        risk = score_areas(df, top_n=15)
        return {"recommendations": generate_recommendations(df, insights, risk)}

    return store.cached(f"recommendations::{dataset_id}", compute)
