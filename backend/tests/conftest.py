"""Shared pytest fixtures.

Auth is bypassed by overriding `get_current_user`, so endpoint tests don't need
to deal with JWTs. Each test gets a fresh in-memory data store.
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

# Make the `app` package importable when running pytest from anywhere.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.auth import get_current_user  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402
from app.utils.store import store  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


def _fake_user() -> User:
    return User(username="tester", full_name="Test User", role="admin",
                hashed_password="x")


@pytest.fixture()
def client():
    app.dependency_overrides[get_current_user] = _fake_user
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def _clean_store():
    """Reset the in-memory store between tests (no disk persistence in tests)."""
    store._frames.clear()
    store._meta.clear()
    store._models.clear()
    store._cache.clear()
    yield
    store._frames.clear()
    store._meta.clear()
    store._models.clear()
    store._cache.clear()


def make_daily_csv(n: int = 4000, seed: int = 0) -> bytes:
    """Incident-level data: one row per crime with a full timestamp."""
    rng = np.random.default_rng(seed)
    base = pd.Timestamp("2024-01-01")
    days = rng.integers(0, 400, n)
    hours = np.clip((rng.normal(20, 4, n) % 24).astype(int), 0, 23)
    dates = [base + pd.Timedelta(days=int(d), hours=int(h)) for d, h in zip(days, hours)]
    df = pd.DataFrame({
        "Date": dates,
        "Crime Type": np.where(hours >= 20,
                               rng.choice(["Burglary", "Assault"], n),
                               rng.choice(["Theft", "Fraud"], n)),
        "Area": rng.choice(["Downtown", "Uptown", "Harbor"], n),
        "Latitude": 19.0 + rng.normal(0, 0.05, n),
        "Longitude": 72.8 + rng.normal(0, 0.05, n),
    })
    return df.to_csv(index=False).encode()


def make_yearly_csv(seed: int = 0) -> bytes:
    """Year-aggregated data (NCRB-style): counts per district per year."""
    rng = np.random.default_rng(seed)
    rows = []
    for year in range(2008, 2023):
        for district in ["Alpha", "Beta", "Gamma", "Delta"]:
            for ctype in ["Theft", "Assault", "Fraud"]:
                rows.append({
                    "State": "TestState", "District": district, "Year": year,
                    "Crime Type": ctype, "Count": int(rng.integers(50, 500)),
                    "Latitude": 19.0 + rng.normal(0, 0.1),
                    "Longitude": 72.8 + rng.normal(0, 0.1),
                })
    return pd.DataFrame(rows).to_csv(index=False).encode()


def upload(client, csv_bytes: bytes, name: str = "data.csv") -> str:
    res = client.post(
        "/api/datasets/upload",
        files={"file": (name, io.BytesIO(csv_bytes), "text/csv")},
    )
    assert res.status_code == 200, res.text
    return res.json()["dataset_id"]
