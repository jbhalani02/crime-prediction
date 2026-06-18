"""Normalize uploaded datasets and engineer temporal features (dow 0=Mon)."""
from __future__ import annotations

from typing import Any

import pandas as pd

from app.ml.field_mapping import build_suggestions, detect_fields

SEASONS = {
    12: "Winter", 1: "Winter", 2: "Winter",
    3: "Spring", 4: "Spring", 5: "Spring",
    6: "Summer", 7: "Summer", 8: "Summer",
    9: "Autumn", 10: "Autumn", 11: "Autumn",
}


def _coerce_datetime(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, errors="coerce", format="mixed")


def preprocess(
    df_raw: pd.DataFrame, override_mapping: dict[str, str] | None = None
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean + engineer features. Returns (clean_df, report)."""
    rows_before = len(df_raw)
    columns = list(df_raw.columns)

    # 1. Field detection (with optional manual override).
    mapping = detect_fields(df_raw)
    if override_mapping:
        for k, v in override_mapping.items():
            if v and v in df_raw.columns:
                mapping[k] = v

    # 2. Quality diagnostics on the raw frame.
    missing_values = {
        col: int(df_raw[col].isna().sum())
        for col in df_raw.columns
        if df_raw[col].isna().sum() > 0
    }
    duplicate_rows = int(df_raw.duplicated().sum())

    # 3. Build canonical frame.
    df = pd.DataFrame(index=df_raw.index)
    if mapping.get("latitude"):
        df["latitude"] = pd.to_numeric(df_raw[mapping["latitude"]], errors="coerce")
    if mapping.get("longitude"):
        df["longitude"] = pd.to_numeric(df_raw[mapping["longitude"]], errors="coerce")
    if mapping.get("crime_type"):
        df["crime_type"] = (
            df_raw[mapping["crime_type"]].astype(str).str.strip().str.title()
        )
    else:
        df["crime_type"] = "Unknown"
    if mapping.get("area"):
        df["area"] = df_raw[mapping["area"]].astype(str).str.strip().str.title()
    else:
        df["area"] = "Unknown"

    # Weight = how many crimes each row represents. Aggregated datasets carry a
    # count column; incident datasets default to 1 per row.
    if mapping.get("count"):
        w = pd.to_numeric(df_raw[mapping["count"]], errors="coerce")
        df["weight"] = w.fillna(1).clip(lower=0).astype(float)
    else:
        df["weight"] = 1.0

    # Date — use a real date column when present; otherwise synthesize one from
    # a year column (Jan 1) so year-only datasets still get temporal features.
    if mapping.get("date"):
        df["date"] = _coerce_datetime(df_raw[mapping["date"]])
    elif mapping.get("year"):
        yr = pd.to_numeric(df_raw[mapping["year"]], errors="coerce")
        valid = yr.between(1900, 2100)
        df["date"] = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
        df.loc[valid, "date"] = pd.to_datetime(
            yr[valid].astype(int).astype(str) + "-01-01"
        )
    else:
        df["date"] = pd.NaT

    # 4. Drop empty crime rows. (Aggregated rows are already unique, so we only
    #    de-duplicate incident-level data to avoid collapsing real counts.)
    if not mapping.get("count"):
        df = df.drop_duplicates()
    if mapping.get("count"):
        df = df[df["weight"] > 0]
    if "crime_type" in df:
        df = df[df["crime_type"].notna()]

    # 5. Temporal feature engineering.
    if df["date"].notna().any():
        dts = df["date"]
        df["year"] = dts.dt.year
        df["month"] = dts.dt.month
        df["day"] = dts.dt.day
        df["dow"] = dts.dt.dayofweek           # 0 = Monday
        df["hour"] = dts.dt.hour.fillna(12).astype(int)
        df["is_weekend"] = df["dow"].isin([5, 6]).astype(int)
        df["is_night"] = (
            (df["hour"] >= 20) | (df["hour"] <= 5)
        ).astype(int)
        df["season"] = df["month"].map(SEASONS).fillna("Unknown")
    else:
        for col, default in [
            ("year", 0), ("month", 0), ("day", 0), ("dow", 0),
            ("hour", 12), ("is_weekend", 0), ("is_night", 0),
        ]:
            df[col] = default
        df["season"] = "Unknown"

    rows_after = len(df)

    # 6. Quality score — weighted completeness across critical fields.
    weights = {"latitude": 0.2, "longitude": 0.2, "date": 0.25,
               "crime_type": 0.2, "area": 0.15}
    completeness = 0.0
    for field, w in weights.items():
        if field in df.columns:
            completeness += w * (1 - df[field].isna().mean())
    dup_penalty = min(0.15, duplicate_rows / max(rows_before, 1) * 0.5)
    quality_score = round(max(0.0, (completeness - dup_penalty)) * 100, 1)

    suggestions = build_suggestions(mapping, columns)
    warnings: list[str] = []
    if rows_after < rows_before * 0.5:
        warnings.append(
            f"{rows_before - rows_after} rows were removed during cleaning "
            f"(duplicates / invalid records)."
        )
    if "latitude" not in df.columns or df.get("latitude") is None:
        warnings.append("Geospatial analytics disabled — no coordinates available.")

    report = {
        "rows_before": rows_before,
        "rows_after": rows_after,
        "columns": columns,
        "missing_values": missing_values,
        "duplicate_rows": duplicate_rows,
        "quality_score": quality_score,
        "field_mapping": {k: mapping.get(k) for k in
                          ["latitude", "longitude", "date", "crime_type", "area",
                           "count", "year"]},
        "aggregated": bool(mapping.get("count")),
        "time_grain": _grain_from_mapping(df, mapping),
        "total_crimes": int(round(float(df["weight"].sum()))) if "weight" in df else rows_after,
        "suggestions": suggestions,
        "warnings": warnings,
    }
    return df.reset_index(drop=True), report


def has_geo(df: pd.DataFrame) -> bool:
    return (
        "latitude" in df.columns
        and "longitude" in df.columns
        and df["latitude"].notna().any()
        and df["longitude"].notna().any()
    )


def has_dates(df: pd.DataFrame) -> bool:
    return "date" in df.columns and df["date"].notna().any()


def time_grain(df: pd.DataFrame) -> str:
    """Finest time resolution available: 'day', 'year' or 'none'.

    Year-only datasets (every date is Jan 1) report 'year' so charts and
    forecasting switch from daily to yearly behaviour.
    """
    if not has_dates(df):
        return "none"
    d = df["date"].dropna()
    if d.dt.month.nunique() > 1 or d.dt.day.nunique() > 1:
        return "day"
    return "year"


def _grain_from_mapping(df: pd.DataFrame, mapping: dict) -> str:
    if mapping.get("date"):
        return time_grain(df)
    if mapping.get("year"):
        return "year"
    return "none"


def is_daily(df: pd.DataFrame) -> bool:
    """True when sub-yearly (hour/day/month) features are meaningful."""
    return time_grain(df) == "day"
