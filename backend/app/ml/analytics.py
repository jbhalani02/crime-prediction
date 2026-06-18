"""Chart-data aggregation and filtering for the dashboard."""
from __future__ import annotations

from typing import Any, Optional

import pandas as pd

from app.ml.preprocessing import has_dates, is_daily
from app.ml.weighting import has_weight, wcounts

DOW_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def apply_filters(
    df: pd.DataFrame,
    crime_type: Optional[str] = None,
    area: Optional[str] = None,
    start: Optional[str] = None,
    end: Optional[str] = None,
) -> pd.DataFrame:
    out = df
    if crime_type and crime_type != "all":
        out = out[out["crime_type"] == crime_type]
    if area and area != "all":
        out = out[out["area"] == area]
    if (start or end) and "date" in out.columns:
        if start:
            out = out[out["date"] >= pd.to_datetime(start)]
        if end:
            out = out[out["date"] <= pd.to_datetime(end)]
    return out


def _wsum(df: pd.DataFrame, by: pd.Series) -> pd.Series:
    """Group rows by `by` and sum weights (or count rows if unweighted)."""
    if has_weight(df):
        return df.groupby(by)["weight"].sum()
    return df.groupby(by).size()


def chart_data(df: pd.DataFrame) -> dict[str, Any]:
    data: dict[str, Any] = {}
    daily = is_daily(df)

    # Crime trend over time — monthly for incident data, yearly for year-only.
    if has_dates(df):
        d = df.dropna(subset=["date"])
        if daily:
            series = _wsum(d, d["date"].dt.to_period("M"))
            data["trend"] = [
                {"date": str(p), "count": int(round(v))}
                for p, v in series.sort_index().items()
            ]
        else:
            series = _wsum(d, d["date"].dt.year)
            data["trend"] = [
                {"date": str(int(yr)), "count": int(round(v))}
                for yr, v in series.sort_index().items()
            ]
    else:
        data["trend"] = []

    # Crimes by type (top 12) — weighted.
    data["by_type"] = [
        {"type": str(k), "count": int(v)} for k, v in wcounts(df, "crime_type", 12).items()
    ]

    # Sub-yearly breakdowns are only meaningful for incident-level data. For
    # year-only datasets these are left empty so the UI shows an empty state
    # instead of a misleading single bar.
    if daily:
        dow = _wsum(df, df["dow"]).reindex(range(7), fill_value=0).sort_index()
        data["by_day"] = [
            {"day": DOW_NAMES[i], "count": int(round(dow.get(i, 0)))} for i in range(7)
        ]
        hour = _wsum(df, df["hour"]).reindex(range(24), fill_value=0).sort_index()
        data["by_hour"] = [
            {"hour": f"{i:02d}", "count": int(round(hour.get(i, 0)))} for i in range(24)
        ]
        month = _wsum(df, df["month"]).reindex(range(1, 13), fill_value=0).sort_index()
        data["by_month"] = [
            {"month": MONTH_NAMES[i - 1], "count": int(round(month.get(i, 0)))}
            for i in range(1, 13)
        ]
        season = _wsum(df, df["season"])
        data["by_season"] = [
            {"season": s, "count": int(round(season.get(s, 0)))}
            for s in ["Winter", "Spring", "Summer", "Autumn"]
        ]
    else:
        # Year-only data: replace the time-of-day panels with a by-area view,
        # which is the meaningful breakdown for aggregated datasets.
        data["by_day"], data["by_hour"], data["by_season"] = [], [], []
        data["by_month"] = []
        data["by_area"] = [
            {"area": str(k), "count": int(v)} for k, v in wcounts(df, "area", 12).items()
        ]

    # Filter option lists.
    data["crime_types"] = sorted(df["crime_type"].dropna().unique().tolist())[:60]
    data["areas"] = sorted(df["area"].dropna().unique().tolist())[:120]
    data["time_grain"] = "day" if daily else ("year" if has_dates(df) else "none")
    return data
