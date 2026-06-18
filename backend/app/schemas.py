"""Pydantic request/response schemas (API contract)."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel


# ---------- Auth ----------
class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    full_name: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    full_name: str
    username: str


class UserOut(BaseModel):
    username: str
    full_name: str
    role: str


# ---------- Datasets ----------
class FieldMapping(BaseModel):
    latitude: Optional[str] = None
    longitude: Optional[str] = None
    date: Optional[str] = None
    crime_type: Optional[str] = None
    area: Optional[str] = None


class PreprocessReport(BaseModel):
    rows_before: int
    rows_after: int
    columns: list[str]
    missing_values: dict[str, int]
    duplicate_rows: int
    quality_score: float
    field_mapping: FieldMapping
    suggestions: list[str]
    warnings: list[str]


class DatasetSummary(BaseModel):
    id: str
    name: str
    row_count: int
    column_count: int
    quality_score: float
    created_at: str
    field_mapping: dict[str, Any]


# ---------- ML generic ----------
class TrainRequest(BaseModel):
    dataset_id: str
    algorithm: str = "random_forest"  # random_forest | xgboost


class HotspotRequest(BaseModel):
    dataset_id: str
    algorithm: str = "dbscan"  # dbscan | kmeans
    eps: Optional[float] = None
    min_samples: Optional[int] = None
    n_clusters: Optional[int] = None


class ForecastRequest(BaseModel):
    dataset_id: str
    horizon: int = 30  # days
    engine: str = "auto"  # "auto" (Prophet/seasonal-naive) or "lstm"


class PredictRequest(BaseModel):
    dataset_id: str
    hour: int = 12
    day_of_week: int = 0  # 0 = Monday
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    algorithm: Optional[str] = None  # "random_forest" | "xgboost"; defaults to winner
