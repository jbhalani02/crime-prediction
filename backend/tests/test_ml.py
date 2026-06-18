"""Unit tests for the ML layer: grain detection, forecasting, classification, LSTM."""
from __future__ import annotations

import io

import pandas as pd

from app.ml.classification import train_classifier
from app.ml.forecasting import forecast_crime
from app.ml.lstm import available as lstm_available
from app.ml.lstm import lstm_forecast
from app.ml.preprocessing import is_daily, preprocess, time_grain
from tests.conftest import make_daily_csv, make_yearly_csv


def _load(csv_bytes: bytes) -> pd.DataFrame:
    df, _ = preprocess(pd.read_csv(io.BytesIO(csv_bytes)))
    return df


def test_grain_detection():
    assert time_grain(_load(make_daily_csv())) == "day"
    assert is_daily(_load(make_daily_csv())) is True
    assert time_grain(_load(make_yearly_csv())) == "year"
    assert is_daily(_load(make_yearly_csv())) is False


def test_forecast_daily_is_day_grain_with_accuracy():
    res = forecast_crime(_load(make_daily_csv()), horizon=30)
    assert res["available"] and res["granularity"] == "day"
    assert len(res["forecast"]) == 30
    # Backtested accuracy is reported and within a sane range.
    assert 0 <= res["accuracy"]["accuracy"] <= 100


def test_forecast_yearly_switches_to_years():
    res = forecast_crime(_load(make_yearly_csv()), horizon=30)
    assert res["available"] and res["granularity"] == "year"
    # Yearly forecasts label dates as plain years.
    assert all(len(p["date"]) == 4 for p in res["forecast"])


def test_classifier_reports_granularity():
    daily = train_classifier(_load(make_daily_csv()), "random_forest")
    assert daily["available"] and daily["granularity"] == "day"
    assert "hyperparameters" in daily and 0 <= daily["metrics"]["accuracy"] <= 1
    yearly = train_classifier(_load(make_yearly_csv()), "random_forest")
    assert yearly["granularity"] == "year"


def test_lstm_engine_runs():
    assert lstm_available() is True  # PyTorch installed
    res = forecast_crime(_load(make_daily_csv()), horizon=20, engine="lstm")
    assert res["available"] and res["engine"] == "lstm"
    assert len(res["forecast"]) == 20


def test_lstm_too_little_data_is_graceful():
    s = pd.Series([1.0, 2.0, 3.0])  # far too short to train
    out = lstm_forecast(s, steps=5, date_kind="day")
    assert out["available"] is False and "message" in out
