"""Auto-detect and map arbitrary columns onto our canonical fields."""
from __future__ import annotations

import re
from typing import Optional

import pandas as pd

# Canonical field -> known aliases (normalized).
ALIASES: dict[str, list[str]] = {
    "latitude": ["latitude", "lat", "y", "ycoord", "ycoordinate", "lattitude", "geolat"],
    "longitude": [
        "longitude", "lng", "lon", "long", "x", "xcoord", "xcoordinate", "geolon",
    ],
    "date": [
        "date", "datetime", "incidentdate", "incident_date", "occurreddate",
        "occurred", "reporteddate", "timestamp", "datetimeoccurrence", "datereported",
        "dateocc", "occurrencedate", "eventdate",
    ],
    "crime_type": [
        "crime", "crimetype", "category", "offense", "offence", "type", "primarytype",
        "ucrtype", "incidenttype", "description", "offensedescription", "crimecategory",
        "offensetype",
    ],
    "area": [
        "area", "district", "ward", "location", "neighborhood", "neighbourhood",
        "region", "zone", "beat", "precinct", "borough", "block", "locality", "sector",
        "city", "suburb",
    ],
    # "count" marks an aggregated dataset (one row = many crimes). When present
    # every total is computed by SUMMING this column instead of counting rows.
    "count": [
        "count", "cases", "incidents", "number", "frequency", "total",
        "totalcrimes", "totalipccrimes", "totalcognizableipccrimes",
        "crimecount", "numcrimes", "reportedcases", "value", "casesreported",
    ],
    # "year" lets year-only datasets (e.g. NCRB) work without a full date.
    "year": ["year", "yr", "yyyy", "calendaryear", "crimeyear"],
}


def _normalize(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def _content_is_latitude(series: pd.Series) -> bool:
    s = pd.to_numeric(series, errors="coerce").dropna()
    if len(s) < 5:
        return False
    return s.between(-90, 90).mean() > 0.95 and s.abs().mean() < 90


def _content_is_longitude(series: pd.Series) -> bool:
    s = pd.to_numeric(series, errors="coerce").dropna()
    if len(s) < 5:
        return False
    return s.between(-180, 180).mean() > 0.95


def _content_is_date(series: pd.Series) -> bool:
    sample = series.dropna().astype(str).head(50)
    if sample.empty:
        return False
    parsed = pd.to_datetime(sample, errors="coerce", format="mixed")
    return parsed.notna().mean() > 0.7


def _content_is_year(series: pd.Series) -> bool:
    s = pd.to_numeric(series, errors="coerce").dropna()
    if len(s) < 3:
        return False
    # Whole numbers within a plausible calendar-year range.
    return s.between(1900, 2100).mean() > 0.95 and (s == s.round()).mean() > 0.95


def _content_is_count(series: pd.Series) -> bool:
    s = pd.to_numeric(series, errors="coerce").dropna()
    if len(s) < 3:
        return False
    if (s < 0).mean() > 0.02:          # counts are non-negative
        return False
    if (s == s.round()).mean() < 0.95:  # counts are whole numbers
        return False
    if s.between(1900, 2100).mean() > 0.95:  # looks like a year, not a count
        return False
    return float(s.max()) >= 5


# Offense keywords — used to recognize a crime-type column by its values.
CRIME_VOCAB = {
    "theft", "larceny", "burglary", "robbery", "assault", "battery", "homicide",
    "murder", "manslaughter", "rape", "sexual", "kidnap", "abduction", "arson",
    "vandalism", "mischief", "fraud", "forgery", "embezzlement", "drug", "narcotic",
    "weapon", "firearm", "gun", "trafficking", "shooting", "stabbing", "domestic",
    "violence", "dui", "dwi", "prostitution", "vehicle", "auto", "motor", "stolen",
    "trespass", "trespassing", "disorderly", "harassment", "abuse", "extortion",
    "bribery", "smuggling", "offense", "offence", "crime", "felony", "misdemeanor",
    "vandal", "shoplifting", "carjacking", "looting", "riot", "loitering",
    "intimidation", "stalking", "cybercrime", "counterfeiting",
}


def _crime_match_ratio(series: pd.Series) -> float:
    """Fraction of sampled values that contain a known crime keyword."""
    s = series.dropna().astype(str).str.lower()
    if s.empty:
        return 0.0
    sample = s.head(800)
    return float(sample.apply(lambda v: any(k in v for k in CRIME_VOCAB)).mean())


def _is_textual(series: pd.Series) -> bool:
    """A categorical/text column (not numeric, not mostly-unique IDs)."""
    if pd.api.types.is_numeric_dtype(series):
        return False
    s = series.dropna().astype(str)
    if len(s) < 3:
        return False
    # Reject ID-like columns (almost every value unique).
    return (s.nunique() / len(s)) < 0.9


def _content_is_crime(series: pd.Series) -> float:
    """Score how likely a column is the crime-type field (0..1)."""
    if not _is_textual(series):
        return 0.0
    s = series.dropna().astype(str)
    ratio = _crime_match_ratio(series)
    nunique = s.nunique()
    card_bonus = 0.15 if 2 <= nunique <= 60 else 0.0
    return ratio + card_bonus


def _content_is_area(series: pd.Series) -> float:
    """Score how likely a column is the area/district field (0..1)."""
    if not _is_textual(series):
        return 0.0
    s = series.dropna().astype(str)
    n = len(s)
    nunique = s.nunique()
    ratio = nunique / n
    if nunique < 2 or nunique > 300:
        return 0.0
    if ratio > 0.5:
        return 0.0
    # Lower distinct-ratio => stronger area signal.
    return float(max(0.0, 1.0 - ratio))


def detect_fields(df: pd.DataFrame) -> dict[str, Optional[str]]:
    """Return a best-effort mapping {canonical_field: source_column|None}."""
    norm_cols = {col: _normalize(col) for col in df.columns}
    mapping: dict[str, Optional[str]] = {k: None for k in ALIASES}
    used: set[str] = set()

    # Pass 1 — exact normalized alias match.
    for field, aliases in ALIASES.items():
        for col, ncol in norm_cols.items():
            if col in used:
                continue
            if ncol in aliases:
                mapping[field] = col
                used.add(col)
                break

    # Pass 2 — fuzzy substring match.
    for field, aliases in ALIASES.items():
        if mapping[field]:
            continue
        for col, ncol in norm_cols.items():
            if col in used:
                continue
            if any(a in ncol or ncol in a for a in aliases if len(a) > 3):
                mapping[field] = col
                used.add(col)
                break

    # Pass 3 — content-based inference for the geo/date fields.
    if not mapping["latitude"]:
        for col in df.columns:
            if col not in used and _content_is_latitude(df[col]):
                mapping["latitude"] = col
                used.add(col)
                break
    if not mapping["longitude"]:
        for col in df.columns:
            if col not in used and _content_is_longitude(df[col]):
                mapping["longitude"] = col
                used.add(col)
                break
    if not mapping["date"]:
        for col in df.columns:
            if col not in used and _content_is_date(df[col]):
                mapping["date"] = col
                used.add(col)
                break

    # Year — claim a calendar-year column before count, so a "Year" column
    # is never mistaken for a crime count.
    if not mapping["year"]:
        for col in df.columns:
            if col not in used and _content_is_year(df[col]):
                mapping["year"] = col
                used.add(col)
                break

    # Count — a non-negative whole-number column that aggregates crimes.
    if not mapping["count"]:
        for col in df.columns:
            if col not in used and _content_is_count(df[col]):
                mapping["count"] = col
                used.add(col)
                break

    # Crime type — best unused text column by crime-vocabulary signal.
    if not mapping["crime_type"]:
        best_col, best_score = None, 0.30  # require a meaningful signal
        for col in df.columns:
            if col in used:
                continue
            score = _content_is_crime(df[col])
            if score > best_score:
                best_col, best_score = col, score
        if best_col:
            mapping["crime_type"] = best_col
            used.add(best_col)

    # Area / district — best remaining low-cardinality categorical column.
    if not mapping["area"]:
        best_col, best_score = None, 0.45
        for col in df.columns:
            if col in used:
                continue
            score = _content_is_area(df[col])
            if score > best_score:
                best_col, best_score = col, score
        if best_col:
            mapping["area"] = best_col
            used.add(best_col)

    return mapping


def build_suggestions(mapping: dict[str, Optional[str]], columns: list[str]) -> list[str]:
    """Human-readable guidance when fields are missing."""
    suggestions: list[str] = []
    labels = {
        "latitude": "latitude (e.g. 'lat', 'y')",
        "longitude": "longitude (e.g. 'lng', 'x')",
        "date": "date/time (e.g. 'incident_date', 'timestamp')",
        "crime_type": "crime type (e.g. 'category', 'offense')",
        "area": "area/district (e.g. 'ward', 'location')",
    }
    for field, label in labels.items():
        # When a dataset is aggregated by year, a full date column is optional.
        if field == "date" and mapping.get("year"):
            continue
        if not mapping.get(field):
            suggestions.append(
                f"No {label} column detected. Map a column manually or analytics "
                f"that rely on it will be limited."
            )
    if mapping.get("count"):
        suggestions.append(
            "Aggregated dataset detected — totals are summed from the "
            f"'{mapping['count']}' column (one row represents many crimes)."
        )
    if mapping.get("year") and not mapping.get("date"):
        suggestions.append(
            f"Year-based dataset detected ('{mapping['year']}') — analysis and "
            "forecasting run at yearly granularity."
        )
    if not suggestions:
        suggestions.append("All key fields detected automatically — dataset is ready.")
    return suggestions
