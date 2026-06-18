"""Helpers for count-aware (weighted) aggregation.

Datasets come in two shapes:
  * Incident-level  — one row = one crime. Every row counts as 1.
  * Aggregated      — one row = many crimes (a "count"/"weight" column).

preprocessing attaches a ``weight`` column to every cleaned dataset
(``1`` for incident rows, the real count for aggregated rows). These helpers
let the rest of the app sum that weight instead of counting rows, so totals are
correct for BOTH dataset shapes with a single code path.
"""
from __future__ import annotations

from typing import Optional

import pandas as pd


def has_weight(df: pd.DataFrame) -> bool:
    return "weight" in df.columns


def total_weight(df: pd.DataFrame) -> int:
    """Total number of crimes represented (sum of weight, or row count)."""
    if df is None or df.empty:
        return 0
    if has_weight(df):
        return int(round(float(df["weight"].sum())))
    return int(len(df))


def wcounts(df: pd.DataFrame, col: str, n: Optional[int] = None) -> pd.Series:
    """Weighted equivalent of value_counts(): summed weight per category, desc."""
    if df is None or df.empty or col not in df.columns:
        return pd.Series(dtype="int64")
    if has_weight(df):
        s = df.groupby(col, dropna=True)["weight"].sum().sort_values(ascending=False)
    else:
        s = df[col].value_counts()
    s = s.round().astype("int64")
    return s.head(n) if n is not None else s


def wsum_where(df: pd.DataFrame, mask: pd.Series) -> int:
    """Summed weight for the rows selected by a boolean mask."""
    if df is None or df.empty:
        return 0
    if has_weight(df):
        return int(round(float(df.loc[mask, "weight"].sum())))
    return int(mask.sum())
