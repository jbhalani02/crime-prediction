"""Crime-type classification (train / predict / compare) endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.auth import get_current_user
from app.ml.classification import predict_crime, train_classifier
from app.models import User
from app.schemas import PredictRequest, TrainRequest
from app.utils.deps import authorize_dataset, resolve_dataset
from app.utils.store import store

router = APIRouter(prefix="/api/prediction", tags=["prediction"])


def _strip_wrapper(result: dict) -> dict:
    """Drop the non-serializable model wrapper before returning JSON."""
    return {k: v for k, v in result.items() if k != "_wrapper"}


@router.post("/train")
def train(req: TrainRequest, user: User = Depends(get_current_user)):
    authorize_dataset(req.dataset_id, user)
    df = resolve_dataset(req.dataset_id)
    result = train_classifier(df, algorithm=req.algorithm)
    if result.get("available") and "_wrapper" in result:
        store.put_model(f"clf::{req.dataset_id}::{result['algorithm']}", result["_wrapper"])
    return _strip_wrapper(result)


@router.get("/{dataset_id}/compare")
def compare(
    dataset_id: str,
    refresh: bool = False,
    user: User = Depends(get_current_user),
):
    dataset_id = authorize_dataset(dataset_id, user)
    cache_key = f"compare::{dataset_id}"
    if not refresh:
        cached = store.get_cache(cache_key)
        if cached is not None:
            return cached

    df = resolve_dataset(dataset_id)
    rf = train_classifier(df, "random_forest")
    xgb = train_classifier(df, "xgboost")
    if rf.get("available"):
        store.put_model(f"clf::{dataset_id}::random_forest", rf.get("_wrapper"))
    if xgb.get("available"):
        store.put_model(f"clf::{dataset_id}::xgboost", xgb.get("_wrapper"))

    result = {
        "random_forest": _strip_wrapper(rf),
        "xgboost": _strip_wrapper(xgb),
        "winner": (
            "xgboost"
            if xgb.get("available")
            and xgb.get("metrics", {}).get("f1", 0) > rf.get("metrics", {}).get("f1", 0)
            else "random_forest"
        ),
    }
    store.put_cache(cache_key, result)
    return result


@router.post("/predict")
def predict(req: PredictRequest, user: User = Depends(get_current_user)):
    authorize_dataset(req.dataset_id, user)
    # Pick the model: the one the caller asked for, else whichever won the
    # comparison, else Random Forest.
    algo = req.algorithm
    if algo not in ("random_forest", "xgboost"):
        cached = store.get_cache(f"compare::{req.dataset_id}")
        algo = cached.get("winner") if cached else "random_forest"

    # Use a trained model if present, otherwise train one on the fly. If the
    # requested model can't be trained (e.g. XGBoost not installed), fall back
    # to Random Forest so prediction still works.
    wrapper = store.get_model(f"clf::{req.dataset_id}::{algo}")
    if wrapper is None:
        df = resolve_dataset(req.dataset_id)
        result = train_classifier(df, algo)
        if not result.get("available") and algo != "random_forest":
            algo = "random_forest"
            result = train_classifier(df, algo)
        if not result.get("available"):
            raise HTTPException(status_code=422, detail=result.get("message"))
        wrapper = result["_wrapper"]
        store.put_model(f"clf::{req.dataset_id}::{algo}", wrapper)

    out = predict_crime(
        wrapper,
        hour=req.hour,
        dow=req.day_of_week,
        latitude=req.latitude,
        longitude=req.longitude,
    )
    out["model_used"] = algo
    return out
