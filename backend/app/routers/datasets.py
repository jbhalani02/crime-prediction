"""Dataset upload, preprocessing & management endpoints."""
from __future__ import annotations

import io
import json
import uuid
from typing import Optional

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.config import settings
from app.database import get_db
from app.ml.preprocessing import preprocess
from app.models import DatasetRecord, User
from app.utils.deps import authorize_dataset
from app.utils.store import store

router = APIRouter(prefix="/api/datasets", tags=["datasets"])


def _read_upload(file: UploadFile, content: bytes) -> pd.DataFrame:
    name = (file.filename or "").lower()
    try:
        if name.endswith(".csv") or name.endswith(".txt"):
            return pd.read_csv(io.BytesIO(content))
        if name.endswith((".xlsx", ".xls")):
            return pd.read_excel(io.BytesIO(content))
        # Fallback: try CSV.
        return pd.read_csv(io.BytesIO(content))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=422,
            detail=f"Could not parse file. Ensure it is valid CSV/Excel. ({exc})",
        )


@router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    mapping: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    df_raw = _read_upload(file, content)
    if df_raw.empty:
        raise HTTPException(status_code=400, detail="Dataset contains no rows.")
    if len(df_raw) > settings.MAX_ROWS_PROCESS:
        df_raw = df_raw.head(settings.MAX_ROWS_PROCESS)

    override = json.loads(mapping) if mapping else None
    clean, report = preprocess(df_raw, override)

    if clean.empty:
        raise HTTPException(
            status_code=422,
            detail="No valid rows remained after preprocessing. Check the file.",
        )

    dataset_id = uuid.uuid4().hex[:12]
    store.put_frame(dataset_id, clean, {"report": report, "name": file.filename})

    record = DatasetRecord(
        id=dataset_id,
        name=file.filename or "dataset",
        original_filename=file.filename or "dataset",
        row_count=report["rows_after"],
        column_count=len(report["columns"]),
        quality_score=report["quality_score"],
        field_mapping=json.dumps(report["field_mapping"]),
        uploaded_by=user.username,
    )
    db.merge(record)
    db.commit()

    return {"dataset_id": dataset_id, "report": report}


@router.post("/{dataset_id}/append")
async def append_to_dataset(
    dataset_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Periodic update: add new rows to an existing dataset and re-run analytics.

    The new file is cleaned with the SAME field mapping as the original, merged
    in (exact duplicates dropped to guard against re-uploading the same file),
    and the dataset's cached forecasts/analytics are invalidated so they
    recompute on the next request.
    """
    authorize_dataset(dataset_id, user)
    existing = store.get_frame(dataset_id)
    if existing is None:
        raise HTTPException(status_code=404,
                            detail="Dataset not found. Upload it first.")
    meta = store.get_meta(dataset_id) or {}
    mapping = (meta.get("report") or {}).get("field_mapping") or None

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    df_raw = _read_upload(file, content)
    if df_raw.empty:
        raise HTTPException(status_code=400, detail="New file contains no rows.")
    if len(df_raw) > settings.MAX_ROWS_PROCESS:
        df_raw = df_raw.head(settings.MAX_ROWS_PROCESS)

    clean_new, _ = preprocess(df_raw, mapping)
    if clean_new.empty:
        raise HTTPException(
            status_code=422,
            detail="No valid rows remained after preprocessing the new file. "
                   "Make sure its columns match the original dataset.",
        )

    combined = pd.concat([existing, clean_new], ignore_index=True)
    before = len(combined)
    combined = combined.drop_duplicates().reset_index(drop=True)
    duplicates_removed = before - len(combined)

    new_meta = dict(meta)
    report = dict(new_meta.get("report") or {})
    report["rows_after"] = int(len(combined))
    new_meta["report"] = report
    store.put_frame(dataset_id, combined, new_meta)
    store.invalidate(dataset_id)  # forecasts/analytics recompute on next request

    record = db.query(DatasetRecord).filter(DatasetRecord.id == dataset_id).first()
    if record:
        record.row_count = int(len(combined))
        db.commit()

    return {
        "dataset_id": dataset_id,
        "rows_in_file": int(len(clean_new)),
        "duplicates_removed": int(duplicates_removed),
        "total_rows": int(len(combined)),
    }


@router.get("")
def list_datasets(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # Each user sees their own datasets; admins see everything.
    query = db.query(DatasetRecord)
    if user.role != "admin":
        query = query.filter(DatasetRecord.uploaded_by == user.username)
    records = query.order_by(DatasetRecord.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "row_count": r.row_count,
            "column_count": r.column_count,
            "quality_score": r.quality_score,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "field_mapping": json.loads(r.field_mapping or "{}"),
            "loaded": store.has(r.id),
        }
        for r in records
    ]


@router.get("/{dataset_id}/preview")
def preview(dataset_id: str, user: User = Depends(get_current_user)):
    authorize_dataset(dataset_id, user)
    df = store.get_frame(dataset_id)
    if df is None:
        raise HTTPException(status_code=404, detail="Dataset not loaded in memory.")
    meta = store.get_meta(dataset_id) or {}
    sample = df.head(20).copy()
    if "date" in sample.columns:
        sample["date"] = sample["date"].astype(str)
    return {
        "report": meta.get("report"),
        "rows": json.loads(sample.to_json(orient="records")),
        "total_rows": int(len(df)),
    }


@router.delete("/{dataset_id}")
def delete_dataset(
    dataset_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    authorize_dataset(dataset_id, user)
    store.delete(dataset_id)
    record = db.query(DatasetRecord).filter(DatasetRecord.id == dataset_id).first()
    if record:
        db.delete(record)
        db.commit()
    return {"status": "deleted", "dataset_id": dataset_id}
