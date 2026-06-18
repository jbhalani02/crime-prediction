"""Crime-volume forecasting with Prophet, falling back to seasonal-naive."""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from app.ml.lstm import lstm_forecast
from app.ml.preprocessing import has_dates, is_daily

try:
    from prophet import Prophet
    _HAS_PROPHET = True
except Exception:  # pragma: no cover - optional heavy dependency
    _HAS_PROPHET = False


def _weighted(df: pd.DataFrame) -> pd.DataFrame:
    df = df.dropna(subset=["date"]).copy()
    if "weight" not in df.columns:
        df["weight"] = 1.0
    return df


def _daily_series(df: pd.DataFrame) -> pd.Series:
    d = _weighted(df)
    s = (
        d.set_index("date")["weight"]
        .resample("D")
        .sum()
        .asfreq("D", fill_value=0)
    )
    return s


def _yearly_series(df: pd.DataFrame) -> pd.Series:
    d = _weighted(df)
    s = d.groupby(d["date"].dt.year)["weight"].sum().sort_index()
    s.index = s.index.astype(int)
    return s


def _yearly_forecast(series: pd.Series, years: int = 3) -> dict[str, Any]:
    """Linear-trend forecast for year-aggregated data (e.g. NCRB)."""
    y = series.to_numpy(dtype=float)
    n = len(y)
    x = np.arange(n)
    slope, intercept = (np.polyfit(x, y, 1) if n >= 2 else (0.0, float(y.mean()) if n else 0.0))
    resid_std = float(np.std(y - (slope * x + intercept))) if n >= 2 else float(y.std() or 0)
    last_year = int(series.index[-1])
    history = [{"date": str(int(yr)), "actual": int(round(v))} for yr, v in series.items()]
    forecast = []
    for i in range(1, years + 1):
        base = max(0.0, slope * (n + i - 1) + intercept)
        forecast.append({
            "date": str(last_year + i),
            "predicted": round(base, 1),
            "lower": round(max(0.0, base - 1.5 * resid_std), 1),
            "upper": round(base + 1.5 * resid_std, 1),
        })
    return {"engine": "linear-trend", "history": history, "forecast": forecast}


def _prophet_forecast(series: pd.Series, horizon: int) -> dict[str, Any]:
    dfp = series.reset_index()
    dfp.columns = ["ds", "y"]
    m = Prophet(
        daily_seasonality=False,
        weekly_seasonality=True,
        yearly_seasonality=len(series) > 365,
        interval_width=0.85,
    )
    m.fit(dfp)
    future = m.make_future_dataframe(periods=horizon)
    fc = m.predict(future)
    tail = fc.tail(horizon)
    history = [
        {"date": d.strftime("%Y-%m-%d"), "actual": int(v)}
        for d, v in series.items()
    ]
    forecast = [
        {
            "date": r["ds"].strftime("%Y-%m-%d"),
            "predicted": max(0, round(float(r["yhat"]), 1)),
            "lower": max(0, round(float(r["yhat_lower"]), 1)),
            "upper": max(0, round(float(r["yhat_upper"]), 1)),
        }
        for _, r in tail.iterrows()
    ]
    return {"engine": "prophet", "history": history, "forecast": forecast}


def _fallback_forecast(series: pd.Series, horizon: int) -> dict[str, Any]:
    """Seasonal-naive (weekly) + linear trend fallback."""
    y = series.to_numpy(dtype=float)
    n = len(y)
    x = np.arange(n)
    # Linear trend.
    if n >= 2:
        slope, intercept = np.polyfit(x, y, 1)
    else:
        slope, intercept = 0.0, float(y.mean()) if n else 0.0
    # Weekly seasonal component.
    weekly = np.zeros(7)
    if n >= 7:
        for d in range(7):
            weekly[d] = y[d::7].mean() - y.mean()

    last_date = series.index[-1]
    resid_std = float(np.std(y - (slope * x + intercept))) if n >= 2 else float(y.std())
    history = [
        {"date": d.strftime("%Y-%m-%d"), "actual": int(v)}
        for d, v in series.items()
    ]
    forecast = []
    for i in range(1, horizon + 1):
        idx = n + i - 1
        base = slope * idx + intercept + weekly[idx % 7]
        base = max(0.0, base)
        date = last_date + pd.Timedelta(days=i)
        forecast.append({
            "date": date.strftime("%Y-%m-%d"),
            "predicted": round(base, 1),
            "lower": round(max(0.0, base - 1.5 * resid_std), 1),
            "upper": round(base + 1.5 * resid_std, 1),
        })
    return {"engine": "seasonal-naive", "history": history, "forecast": forecast}


def _accuracy_metrics(actual: np.ndarray, pred: np.ndarray) -> dict[str, Any]:
    """Compare predictions against held-out actuals.

    Accuracy is derived from RMSE normalised by the average daily volume, which
    is stable for crime counts (plain MAPE blows up on the many zero/low days).
    """
    actual = np.asarray(actual, dtype=float)
    pred = np.asarray(pred, dtype=float)
    mae = float(np.mean(np.abs(actual - pred)))
    rmse = float(np.sqrt(np.mean((actual - pred) ** 2)))
    mean_actual = float(np.mean(actual)) or 1.0
    accuracy = max(0.0, min(100.0, (1 - rmse / mean_actual) * 100))
    # MAPE only over non-zero actuals, so it stays meaningful.
    nz = actual > 0
    mape = float(np.mean(np.abs((actual[nz] - pred[nz]) / actual[nz])) * 100) if nz.any() else None
    return {
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "mape": round(mape, 1) if mape is not None else None,
        "accuracy": round(accuracy, 1),
    }


def _eval_engine(engine_fn, train: pd.Series, test: pd.Series) -> dict[str, Any] | None:
    """Fit one engine on `train`, predict len(test) steps, score against `test`."""
    try:
        out = engine_fn(train, len(test))
        pred = np.array([f["predicted"] for f in out["forecast"]], dtype=float)
        if len(pred) != len(test):
            return None
        return _accuracy_metrics(test.to_numpy(dtype=float), pred)
    except Exception:
        return None


def _backtest_daily(series: pd.Series, horizon: int) -> tuple[str, dict[str, Any] | None]:
    """Hold out the most recent window and pick the more accurate engine.

    Returns (engine_name, metrics). Falls back to Prophet (if available) with no
    metrics when there isn't enough history to backtest reliably.
    """
    test_window = min(horizon, max(7, len(series) // 5))
    if len(series) < test_window + 14:
        return ("prophet" if _HAS_PROPHET and len(series) >= 30 else "seasonal-naive", None)

    train, test = series.iloc[:-test_window], series.iloc[-test_window:]
    candidates: dict[str, Any] = {"seasonal-naive": _fallback_forecast}
    if _HAS_PROPHET and len(train) >= 30:
        candidates["prophet"] = _prophet_forecast

    scored = {name: _eval_engine(fn, train, test) for name, fn in candidates.items()}
    scored = {n: m for n, m in scored.items() if m is not None}
    if not scored:
        return ("seasonal-naive", None)
    # Lower RMSE = more accurate.
    best = min(scored.items(), key=lambda kv: kv[1]["rmse"])
    return best[0], best[1]


def _lstm_accuracy(series: pd.Series, steps: int, date_kind: str) -> dict[str, Any] | None:
    """Backtest the LSTM: hold out the recent tail, train on the rest, score it."""
    test_window = min(steps, max(7 if date_kind == "day" else 1, len(series) // 5))
    if len(series) < test_window + 6:
        return None
    train, test = series.iloc[:-test_window], series.iloc[-test_window:]
    return _eval_engine(
        lambda s, h: lstm_forecast(s, h, date_kind=date_kind), train, test,
    )


def forecast_crime(
    df: pd.DataFrame, horizon: int = 30, engine: str = "auto"
) -> dict[str, Any]:
    if not has_dates(df):
        return {"available": False,
                "message": "No date information available for forecasting."}

    # Year-aggregated data (e.g. NCRB): forecast the next few YEARS instead of days.
    if not is_daily(df):
        yearly = _yearly_series(df)
        if len(yearly) < 3:
            return {"available": False,
                    "message": "Need at least 3 years of history to forecast."}
        years = max(1, min(5, round(horizon / 365) or 1)) if horizon < 365 else 3
        years = max(years, 3)
        if engine == "lstm":
            result = lstm_forecast(yearly, years, date_kind="year")
            if not result.get("available"):
                return {"available": False,
                        "message": result.get("message", "LSTM engine unavailable.")}
            accuracy = _lstm_accuracy(yearly, years, "year")
        else:
            result = _yearly_forecast(yearly, years=years)
            # Backtest: hold out the last year, fit on the rest, score the gap.
            accuracy = None
            if len(yearly) >= 4:
                bt = _yearly_forecast(yearly.iloc[:-1], years=1)
                pred = np.array([bt["forecast"][0]["predicted"]], dtype=float)
                accuracy = _accuracy_metrics(yearly.iloc[-1:].to_numpy(dtype=float), pred)
        if accuracy:
            result["accuracy"] = accuracy

        recent_avg = float(yearly.iloc[-3:].mean())
        fc_avg = float(np.mean([f["predicted"] for f in result["forecast"]]))
        change = ((fc_avg - recent_avg) / recent_avg * 100) if recent_avg else 0.0
        direction = ("increase" if change > 5 else "decrease" if change < -5
                     else "remain stable")
        result.update({
            "available": True, "granularity": "year", "horizon": years,
            "recent_daily_avg": round(recent_avg, 1),
            "forecast_daily_avg": round(fc_avg, 1),
            "expected_change_pct": round(change, 1), "trend_direction": direction,
            "explanation": (
                f"Over the next {years} years, total crime is expected to {direction} "
                f"(projected average {fc_avg:,.0f}/year vs recent {recent_avg:,.0f}/year, "
                f"a change of {change:+.1f}%). Shaded bands show the uncertainty range "
                f"from the {result['engine']} model fitted on yearly NCRB totals."
                + (f" Backtested accuracy on the last year is {accuracy['accuracy']:.0f}%."
                   if accuracy else "")
            ),
        })
        return result

    series = _daily_series(df)
    if len(series) < 14:
        return {"available": False,
                "message": "Need at least 14 days of history to forecast."}

    if engine == "lstm":
        result = lstm_forecast(series, horizon, date_kind="day")
        if not result.get("available"):
            return {"available": False,
                    "message": result.get("message", "LSTM engine unavailable.")}
        accuracy = _lstm_accuracy(series, horizon, "day")
    else:
        # Backtest both engines on held-out history and use the more accurate one.
        best_engine, accuracy = _backtest_daily(series, horizon)
        if best_engine == "prophet" and _HAS_PROPHET:
            try:
                result = _prophet_forecast(series, horizon)
            except Exception:
                result = _fallback_forecast(series, horizon)
        else:
            result = _fallback_forecast(series, horizon)

    # Trend: forecast mean vs recent actuals.
    recent_avg = float(series.tail(min(30, len(series))).mean())
    fc_avg = float(np.mean([f["predicted"] for f in result["forecast"]]))
    change = ((fc_avg - recent_avg) / recent_avg * 100) if recent_avg else 0.0
    direction = (
        "increase" if change > 5 else "decrease" if change < -5 else "remain stable"
    )
    acc_note = (
        f" Backtested accuracy on recent history is {accuracy['accuracy']:.0f}% "
        f"(average error ±{accuracy['mae']:.1f}/day)."
        if accuracy else ""
    )
    result.update({
        "available": True,
        "granularity": "day",
        "horizon": horizon,
        "recent_daily_avg": round(recent_avg, 1),
        "forecast_daily_avg": round(fc_avg, 1),
        "expected_change_pct": round(change, 1),
        "trend_direction": direction,
        "accuracy": accuracy,  # backtest metrics (None if too little history)
        "explanation": (
            f"Over the next {horizon} days, daily crime volume is expected to "
            f"{direction} (projected average {fc_avg:.1f}/day vs recent "
            f"{recent_avg:.1f}/day, a change of {change:+.1f}%). Shaded bands show "
            f"the 85% confidence interval generated by the "
            f"{result['engine']} model.{acc_note}"
        ),
    })
    return result
