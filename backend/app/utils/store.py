"""Dataset & model cache with disk persistence.

Cleaned datasets are held in memory for fast analytics and also written to disk
(pickle + JSON metadata) so that datasets selected from history keep working
after a server restart — they are lazily reloaded from disk on first access.
"""
from __future__ import annotations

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

    def get_frame(self, dataset_id: str) -> Optional[pd.DataFrame]:
        with self._lock:
            df = self._frames.get(dataset_id)
        if df is None:
            df = self._load_from_disk(dataset_id)
        return df.copy() if df is not None else None

    def get_meta(self, dataset_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            if dataset_id in self._meta:
                return self._meta[dataset_id]
        if self._load_from_disk(dataset_id) is not None:
            with self._lock:
                return self._meta.get(dataset_id)
        return None

    def has(self, dataset_id: str) -> bool:
        with self._lock:
            if dataset_id in self._frames:
                return True
        return self._frame_path(dataset_id).exists()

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
