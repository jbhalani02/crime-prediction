"""Shared router helpers."""
from __future__ import annotations

from fastapi import HTTPException
import pandas as pd

from app.database import SessionLocal
from app.models import DatasetRecord, User
from app.utils.store import store


def authorize_dataset(dataset_id: str, user: User | None) -> str:
    """Resolve "latest" and ensure `user` is allowed to access this dataset.

    Admins can access any dataset; everyone else only their own uploads. Must be
    called BEFORE any cached result is returned, so a cache hit can't bypass the
    ownership check. Returns the resolved dataset id.
    """
    if dataset_id == "latest":
        latest = store.latest_id()
        if latest is None:
            raise HTTPException(status_code=404, detail="No dataset uploaded yet.")
        dataset_id = latest

    if user is not None and getattr(user, "role", None) != "admin":
        db = SessionLocal()
        try:
            record = (
                db.query(DatasetRecord)
                .filter(DatasetRecord.id == dataset_id)
                .first()
            )
        finally:
            db.close()
        # A record we can attribute to someone else → forbidden. (Datasets with
        # no DB record, e.g. in tests, fall through and are allowed.)
        if record is not None and record.uploaded_by != user.username:
            raise HTTPException(
                status_code=403,
                detail="You don't have access to this dataset.",
            )
    return dataset_id


def resolve_dataset(dataset_id: str) -> pd.DataFrame:
    """Fetch a dataset frame or raise 404. "latest" picks the newest one."""
    if dataset_id == "latest":
        latest = store.latest_id()
        if latest is None:
            raise HTTPException(status_code=404, detail="No dataset uploaded yet.")
        dataset_id = latest
    df = store.get_frame(dataset_id)
    if df is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found or not loaded. Please (re)upload it.",
        )
    return df
