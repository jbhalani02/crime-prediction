"""Endpoint tests: upload, forecast (auto/lstm), append, predict, caching."""
from __future__ import annotations

import io

from tests.conftest import make_daily_csv, make_yearly_csv, upload


def test_upload_and_forecast_auto(client):
    ds = upload(client, make_daily_csv())
    res = client.post("/api/forecast", json={"dataset_id": ds, "horizon": 30})
    assert res.status_code == 200
    body = res.json()
    assert body["available"] and body["granularity"] == "day"


def test_forecast_lstm_engine(client):
    ds = upload(client, make_daily_csv())
    res = client.post("/api/forecast",
                      json={"dataset_id": ds, "horizon": 20, "engine": "lstm"})
    assert res.status_code == 200
    assert res.json()["engine"] == "lstm"


def test_predict_uses_requested_model(client):
    ds = upload(client, make_daily_csv())
    res = client.post("/api/prediction/predict", json={
        "dataset_id": ds, "hour": 22, "day_of_week": 5,
        "algorithm": "random_forest",
    })
    assert res.status_code == 200
    body = res.json()
    assert body["model_used"] == "random_forest"
    assert "predicted_crime" in body and 0 <= body["confidence"] <= 1


def test_append_grows_dataset_and_refreshes(client):
    ds = upload(client, make_daily_csv(n=2000, seed=1))

    # Prime the forecast cache.
    first = client.post("/api/forecast", json={"dataset_id": ds, "horizon": 30}).json()

    # Append a second batch of new incidents.
    res = client.post(
        f"/api/datasets/{ds}/append",
        files={"file": ("more.csv", io.BytesIO(make_daily_csv(n=2000, seed=2)), "text/csv")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["rows_in_file"] > 0
    assert body["total_rows"] > 2000  # dataset grew

    # The dataset row count updated in the listing.
    listing = client.get("/api/datasets").json()
    rec = next(d for d in listing if d["id"] == ds)
    assert rec["row_count"] == body["total_rows"]

    # Forecast recomputes (cache was invalidated) and still works.
    second = client.post("/api/forecast", json={"dataset_id": ds, "horizon": 30}).json()
    assert second["available"]


def test_append_rejects_unknown_dataset(client):
    res = client.post(
        "/api/datasets/does-not-exist/append",
        files={"file": ("x.csv", io.BytesIO(make_daily_csv(n=100)), "text/csv")},
    )
    assert res.status_code == 404


def test_dataset_ownership_enforced(client):
    """A user cannot read another user's dataset; the owner still can."""
    from app.auth import get_current_user
    from app.database import SessionLocal
    from app.main import app
    from app.models import DatasetRecord, User

    alice = User(username="alice", full_name="Alice", role="analyst", hashed_password="x")
    bob = User(username="bob", full_name="Bob", role="analyst", hashed_password="x")

    app.dependency_overrides[get_current_user] = lambda: alice
    ds = upload(client, make_daily_csv(n=500))

    try:
        # Bob (different analyst) is blocked across endpoints.
        app.dependency_overrides[get_current_user] = lambda: bob
        assert client.post("/api/forecast", json={"dataset_id": ds, "horizon": 30}).status_code == 403
        assert client.get(f"/api/analytics/{ds}/overview").status_code == 403
        assert client.delete(f"/api/datasets/{ds}").status_code == 403
        # Bob's dataset listing does not include Alice's dataset.
        assert all(d["id"] != ds for d in client.get("/api/datasets").json())

        # Alice (the owner) still has full access.
        app.dependency_overrides[get_current_user] = lambda: alice
        assert client.post("/api/forecast", json={"dataset_id": ds, "horizon": 30}).status_code == 200
    finally:
        db = SessionLocal()
        try:
            db.query(DatasetRecord).filter(DatasetRecord.id == ds).delete()
            db.commit()
        finally:
            db.close()


def test_analytics_overview_yearly(client):
    ds = upload(client, make_yearly_csv())
    res = client.get(f"/api/analytics/{ds}/overview")
    assert res.status_code == 200
    body = res.json()
    assert body["charts"]["time_grain"] == "year"
    # Yearly data exposes a district breakdown instead of hour/day charts.
    assert body["charts"]["by_hour"] == []
    assert "by_area" in body["charts"]
