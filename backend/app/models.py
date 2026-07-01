"""SQLAlchemy ORM models (users, dataset metadata, model registry)."""
from __future__ import annotations

import datetime as dt

from sqlalchemy import Column, DateTime, Float, Integer, LargeBinary, String, Text

from app.database import Base


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, index=True, nullable=False)
    full_name = Column(String(128), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(32), nullable=False, default="analyst")  # admin | analyst
    created_at = Column(DateTime, default=_utcnow)


class DatasetRecord(Base):
    __tablename__ = "datasets"

    id = Column(String(64), primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    row_count = Column(Integer, default=0)
    column_count = Column(Integer, default=0)
    quality_score = Column(Float, default=0.0)
    field_mapping = Column(Text, default="{}")  # JSON string
    uploaded_by = Column(String(64), default="system")
    created_at = Column(DateTime, default=_utcnow)


class DatasetBlob(Base):
    """Persistent copy of a cleaned dataset's dataframe.

    The dataframe is stored as pickle bytes here so datasets survive a server
    restart even when the local upload cache (ephemeral on hosts like Hugging
    Face Spaces) has been wiped. Kept in a separate table from DatasetRecord so
    listing datasets never has to load these large blobs.
    """

    __tablename__ = "dataset_blobs"

    id = Column(String(64), primary_key=True, index=True)  # == DatasetRecord.id
    data = Column(LargeBinary, nullable=False)             # pickled DataFrame
    meta = Column(Text, default="{}")                      # JSON metadata
    created_at = Column(DateTime, default=_utcnow)


class ModelRecord(Base):
    __tablename__ = "models"

    id = Column(String(64), primary_key=True, index=True)
    dataset_id = Column(String(64), index=True)
    model_type = Column(String(64))      # random_forest | xgboost | prophet ...
    task = Column(String(64))            # classification | forecast | clustering
    metrics = Column(Text, default="{}")  # JSON string
    status = Column(String(32), default="trained")
    created_at = Column(DateTime, default=_utcnow)
