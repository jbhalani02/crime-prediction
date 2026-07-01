"""Dataset & model cache with disk + database persistence.

Cleaned datasets are held in memory for fast analytics and also written to disk
(pickle + JSON metadata) so that datasets selected from history keep working
after a server restart — they are lazily reloaded from disk on first access.

Because some hosts (e.g. Hugging Face Spaces) wipe the local filesystem on every
restart, each dataset is ALSO persisted into the application database (Neon
Postgres in production). When both the in-memory and on-disk copies are missing,
the dataframe is transparently reloaded from the database, so previously
uploaded datasets never "expire".
"""
from __future__ import annotations

import io
import json
import threading
from pathlib import Path
from typing import Any, Optional

import pandas as pd

from app.config import settings


class _DataStore:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._frames: dict[str, pd.DataFrame] = {}
        self._meta: dict[str, dict[str, Any]] = {}
        self._models: dict[str, Any] = {}
        self._cache: dict[str, Any] = {}
        self._dir = Path(settings.UPLOAD_DIR)

    # ---- Disk paths ----
    def _frame_path(self, dataset_id: str) -> Path:
        return self._dir / f"{dataset_id}.pkl"

    def _meta_path(self, dataset_id: str) -> Path:
        return self._dir / f"{dataset_id}.meta.json"

    # ---- Database persistence (survives host filesystem wipes) ----
    def _db_save(self, dataset_id: str, df: pd.DataFrame, meta: dict[str, Any]) -> None:
        """Persist the dataframe into the application DB (best-effort)."""
        try:
            from app.database import SessionLocal
            from app.models import DatasetBlob

            buf = io.BytesIO()
            df.to_pickle(buf)
            db = SessionLocal()
            try:
                db.merge(DatasetBlob(
                    id=dataset_id,
                    data=buf.getvalue(),
                    meta=json.dumps(meta, default=str),
                ))
                db.commit()
            finally:
                db.close()
        except Exception:
            pass  # DB persistence is best-effort; memory/disk copies still work

    def _db_load(self, dataset_id: str) -> Optional[pd.DataFrame]:
        """Reload a dataframe from the DB and repopulate memory + disk caches."""
        try:
            from app.database import SessionLocal
            from app.models import DatasetBlob

            db = SessionLocal()
            try:
                blob = db.get(DatasetBlob, dataset_id)
            finally:
                db.close()
            if blob is None:
                return None
            df = pd.read_pickle(io.BytesIO(blob.data))
            meta: dict[str, Any] = {}
            try:
                meta = json.loads(blob.meta or "{}")
            except Exception:
                meta = {}
        except Exception:
            return None
        with self._lock:
            self._frames[dataset_id] = df
            self._meta[dataset_id] = meta
        # Warm the on-disk cache so subsequent reads are fast.
        try:
            df.to_pickle(self._frame_path(dataset_id))
            self._meta_path(dataset_id).write_text(json.dumps(meta, default=str))
        except Exception:
            pass
        return df

    def _db_delete(self, dataset_id: str) -> None:
        try:
            from app.database import SessionLocal
            from app.models import DatasetBlob

            db = SessionLocal()
            try:
                blob = db.get(DatasetBlob, dataset_id)
                if blob is not None:
                    db.delete(blob)
                    db.commit()
            finally:
                db.close()
        except Exception:
            pass

    # ---- DataFrames ----
    def put_frame(
        self, dataset_id: str, df: pd.DataFrame, meta: dict[str, Any],
        persist: bool = True,
    ) -> None:
        with self._lock:
            self._frames[dataset_id] = df
            self._meta[dataset_id] = meta
        if persist:
            try:
                df.to_pickle(self._frame_path(dataset_id))
                self._meta_path(dataset_id).write_text(json.dumps(meta, default=str))
            except Exception:
                pass  # disk persistence is best-effort; memory copy still works
            self._db_save(dataset_id, df, meta)

    def _load_from_disk(self, dataset_id: str) -> Optional[pd.DataFrame]:
        path = self._frame_path(dataset_id)
        if not path.exists():
            return None
        try:
            df = pd.read_pickle(path)
        except Exception:
            return None
        meta: dict[str, Any] = {}
        mpath = self._meta_path(dataset_id)
        if mpath.exists():
            try:
                meta = json.loads(mpath.read_text())
            except Exception:
                meta = {}
        with self._lock:
            self._frames[dataset_id] = df
            self._meta[dataset_id] = meta
        return df

    def _reload(self, dataset_id: str) -> Optional[pd.DataFrame]:
        """Fetch from the fast on-disk cache, falling back to the database."""
        df = self._load_from_disk(dataset_id)
        if df is None:
            df = self._db_load(dataset_id)
        return df

    def get_frame(self, dataset_id: str) -> Optional[pd.DataFrame]:
        with self._lock:
            df = self._frames.get(dataset_id)
        if df is None:
            df = self._reload(dataset_id)
        return df.copy() if df is not None else None

    def get_meta(self, dataset_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            if dataset_id in self._meta:
                return self._meta[dataset_id]
        if self._reload(dataset_id) is not None:
            with self._lock:
                return self._meta.get(dataset_id)
        return None

    def has(self, dataset_id: str) -> bool:
        with self._lock:
            if dataset_id in self._frames:
                return True
        if self._frame_path(dataset_id).exists():
            return True
        # Fall back to the DB so history entries show as available after a
        # host restart even before the dataframe is reloaded into memory.
        return self._db_load(dataset_id) is not None

    def list_ids(self) -> list[str]:
        with self._lock:
            return list(self._frames.keys())

    def latest_id(self) -> Optional[str]:
        with self._lock:
            return next(reversed(self._frames), None) if self._frames else None

    def delete(self, dataset_id: str) -> None:
        with self._lock:
            self._frames.pop(dataset_id, None)
            self._meta.pop(dataset_id, None)
            # Drop any cached model results for this dataset.
            for k in [k for k in self._cache if dataset_id in k]:
                self._cache.pop(k, None)
            for k in [k for k in self._models if dataset_id in k]:
                self._models.pop(k, None)
        for p in (self._frame_path(dataset_id), self._meta_path(dataset_id)):
            try:
                p.unlink(missing_ok=True)
            except Exception:
                pass
        self._db_delete(dataset_id)

    def invalidate(self, dataset_id: str) -> None:
        """Drop cached results + trained models for a dataset without removing
        the data itself. Used after appending new rows so analytics re-run."""
        with self._lock:
            for k in [k for k in self._cache if dataset_id in k]:
                self._cache.pop(k, None)
            for k in [k for k in self._models if dataset_id in k]:
                self._models.pop(k, None)

    # ---- Trained models (in-memory only) ----
    def put_model(self, key: str, obj: Any) -> None:
        with self._lock:
            self._models[key] = obj

    def get_model(self, key: str) -> Optional[Any]:
        with self._lock:
            return self._models.get(key)

    # ---- Generic result cache (e.g. training metrics) ----
    def put_cache(self, key: str, value: Any) -> None:
        with self._lock:
            self._cache[key] = value

    def get_cache(self, key: str) -> Optional[Any]:
        with self._lock:
            return self._cache.get(key)

    def cached(self, key: str, compute, refresh: bool = False) -> Any:
        """Return a cached value, computing (and storing) it on a miss.

        Datasets are immutable once uploaded, so results keyed by dataset id are
        safe to cache; `delete()` clears every cache entry mentioning the id.
        """
        if not refresh:
            with self._lock:
                if key in self._cache:
                    return self._cache[key]
        value = compute()
        with self._lock:
            self._cache[key] = value
        return value


store = _DataStore()
