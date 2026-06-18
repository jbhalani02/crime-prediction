"""LSTM deep-learning forecaster (PyTorch).

Trains a small sliding-window LSTM on a univariate crime-count series and
forecasts future values one step at a time (recursively). Used as an optional
forecasting engine alongside Prophet / seasonal-naive — the user picks it
explicitly from the dashboard.

TensorFlow has no Python 3.14 build yet, so this uses PyTorch, which does.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

try:
    import torch
    from torch import nn
    _HAS_TORCH = True
except Exception:  # pragma: no cover - optional heavy dependency
    _HAS_TORCH = False


if _HAS_TORCH:

    class _LSTMNet(nn.Module):
        """One LSTM layer + dropout + a linear head predicting the next value."""

        def __init__(self, hidden: int = 32, layers: int = 1, dropout: float = 0.1):
            super().__init__()
            self.lstm = nn.LSTM(
                input_size=1, hidden_size=hidden, num_layers=layers,
                batch_first=True, dropout=dropout if layers > 1 else 0.0,
            )
            self.drop = nn.Dropout(dropout)
            self.fc = nn.Linear(hidden, 1)

        def forward(self, x):  # x: (batch, window, 1)
            out, _ = self.lstm(x)
            return self.fc(self.drop(out[:, -1, :]))


def available() -> bool:
    return _HAS_TORCH


def lstm_forecast(
    series: pd.Series, steps: int, *, date_kind: str = "day",
    window: int | None = None, epochs: int = 250,
) -> dict[str, Any]:
    """Fit an LSTM on `series` and forecast `steps` future points.

    `date_kind` controls how forecast dates are labelled: daily DatetimeIndex
    (`"day"`) or integer years (`"year"`). Returns the same shape as the other
    forecasting engines (history + forecast), or `{"available": False, ...}`
    when PyTorch is missing or there isn't enough history to train.
    """
    if not _HAS_TORCH:
        return {"available": False,
                "message": "PyTorch is not installed, so the LSTM engine is unavailable."}

    y = series.to_numpy(dtype=float)
    n = len(y)
    if window is None:
        window = 14 if date_kind == "day" else 3
    window = max(2, min(window, n // 2))
    if n < window + 3:
        return {"available": False,
                "message": f"The LSTM needs at least {window + 3} time points to "
                           f"train (this dataset has {n})."}

    # Standardise — neural nets train far better on zero-mean/unit-variance data.
    mu, sd = float(y.mean()), float(y.std() or 1.0)
    z = (y - mu) / sd

    # Sliding windows: predict z[i+window] from z[i : i+window].
    X = np.stack([z[i:i + window] for i in range(n - window)])
    target = z[window:]

    torch.manual_seed(42)
    Xt = torch.tensor(X, dtype=torch.float32).unsqueeze(-1)   # (samples, window, 1)
    Tt = torch.tensor(target, dtype=torch.float32).unsqueeze(-1)

    model = _LSTMNet(hidden=32, layers=1)
    opt = torch.optim.Adam(model.parameters(), lr=0.01)
    loss_fn = nn.MSELoss()

    model.train()
    for _ in range(epochs):
        opt.zero_grad()
        loss = loss_fn(model(Xt), Tt)
        loss.backward()
        opt.step()

    model.eval()
    with torch.no_grad():
        fitted = model(Xt).squeeze(-1).numpy()
    # Residual spread (back in real units) → confidence band.
    resid_std = float(np.std(target - fitted)) * sd

    # Recursive multi-step forecast: feed predictions back in as inputs.
    win = list(z[-window:])
    preds_z: list[float] = []
    with torch.no_grad():
        for _ in range(steps):
            xin = torch.tensor(win[-window:], dtype=torch.float32).view(1, window, 1)
            nxt = float(model(xin).item())
            preds_z.append(nxt)
            win.append(nxt)

    preds = np.maximum(0.0, np.array(preds_z) * sd + mu)

    # Build history + forecast records matching the other engines' format.
    if date_kind == "year":
        history = [{"date": str(int(yr)), "actual": int(round(v))}
                   for yr, v in series.items()]
        last = int(series.index[-1])
        dates = [str(last + i) for i in range(1, steps + 1)]
    else:
        history = [{"date": d.strftime("%Y-%m-%d"), "actual": int(v)}
                   for d, v in series.items()]
        last = series.index[-1]
        dates = [(last + pd.Timedelta(days=i)).strftime("%Y-%m-%d")
                 for i in range(1, steps + 1)]

    forecast = [
        {
            "date": dt,
            "predicted": round(float(p), 1),
            "lower": round(max(0.0, float(p) - 1.5 * resid_std), 1),
            "upper": round(float(p) + 1.5 * resid_std, 1),
        }
        for dt, p in zip(dates, preds)
    ]
    return {"available": True, "engine": "lstm", "history": history, "forecast": forecast}
