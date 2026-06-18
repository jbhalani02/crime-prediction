"""Multi-factor area risk scoring (0-100) with Low/Medium/High/Critical bands."""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from app.ml.preprocessing import has_dates, is_daily
from app.ml.weighting import has_weight, wcounts

# Severity weights per offense family (substring matched).
SEVERITY_KEYWORDS = {
    "homicide": 1.0, "murder": 1.0, "rape": 1.0, "kidnap": 0.95, "shooting": 0.95,
    "assault": 0.8, "robbery": 0.8, "weapon": 0.8, "arson": 0.75,
    "burglary": 0.6, "theft": 0.5, "larceny": 0.5, "motor": 0.55, "vehicle": 0.55,
    "fraud": 0.45, "drug": 0.5, "narcotic": 0.5, "vandalism": 0.35,
    "trespass": 0.3, "disorderly": 0.25, "harassment": 0.4,
}


def _severity_for(crime_type: str) -> float:
    c = str(crime_type).lower()
    for kw, w in SEVERITY_KEYWORDS.items():
        if kw in c:
            return w
    return 0.5  # neutral default


def _category(score: float) -> str:
    if score >= 75:
        return "Critical"
    if score >= 55:
        return "High"
    if score >= 35:
        return "Medium"
    return "Low"


def score_areas(df: pd.DataFrame, top_n: int = 30) -> dict[str, Any]:
    if "area" not in df.columns or df.empty:
        return {"available": False, "message": "No area information available."}

    df = df.copy()
    df["_severity"] = df["crime_type"].map(_severity_for)
    if "weight" not in df.columns:
        df["weight"] = 1.0
    daily = is_daily(df)

    grouped = df.groupby("area")
    max_count = grouped["weight"].sum().max() or 1

    # Recent-trend per area, if dates exist (weighted).
    trend_map: dict[str, float] = {}
    if has_dates(df):
        dfd = df.dropna(subset=["date"])
        if not dfd.empty:
            midpoint = dfd["date"].min() + (dfd["date"].max() - dfd["date"].min()) / 2
            early = wcounts(dfd[dfd["date"] <= midpoint], "area")
            late = wcounts(dfd[dfd["date"] > midpoint], "area")
            for area in df["area"].unique():
                e, l = int(early.get(area, 0)), int(late.get(area, 0))
                trend_map[area] = ((l - e) / e * 100) if e else (100.0 if l else 0.0)

    results: list[dict[str, Any]] = []
    for area, g in grouped:
        w = g["weight"]
        wsum = float(w.sum())
        count = int(round(wsum))
        # Weighted means for severity / night share.
        sev_mean = float((g["_severity"] * w).sum() / wsum) if wsum else 0.0
        night_mean = float((g["is_night"] * w).sum() / wsum) if (wsum and daily) else 0.0
        # Factor 1: volume (0-40 pts)
        volume_score = (wsum / max_count) * 40
        # Factor 2: severity (0-30 pts)
        severity_score = sev_mean * 30
        # Factor 3: night concentration (0-15 pts)
        night_score = night_mean * 15
        # Factor 4: recent trend (0-15 pts)
        trend = trend_map.get(area, 0.0)
        trend_score = float(np.clip(trend / 100, 0, 1)) * 15

        score = round(volume_score + severity_score + night_score + trend_score, 1)
        score = min(100.0, score)
        category = _category(score)

        factors = [
            {"factor": "Crime volume", "value": int(count),
             "contribution": round(volume_score, 1)},
            {"factor": "Average severity",
             "value": round(sev_mean, 2),
             "contribution": round(severity_score, 1)},
            {"factor": "Night-time share",
             "value": f"{night_mean * 100:.0f}%",
             "contribution": round(night_score, 1)},
            {"factor": "Recent trend",
             "value": f"{trend:+.0f}%", "contribution": round(trend_score, 1)},
        ]
        top_crime_s = wcounts(g, "crime_type", 1)
        top_crime = str(top_crime_s.index[0]) if len(top_crime_s) else "N/A"
        lat = float(g["latitude"].mean()) if "latitude" in g and g["latitude"].notna().any() else None
        lon = float(g["longitude"].mean()) if "longitude" in g and g["longitude"].notna().any() else None

        results.append({
            "area": str(area),
            "risk_score": score,
            "category": category,
            "incident_count": int(count),
            "top_crime": str(top_crime),
            "latitude": round(lat, 6) if lat is not None else None,
            "longitude": round(lon, 6) if lon is not None else None,
            "factors": factors,
            "explanation": (
                f"{area} scores {score}/100 ({category} risk). Primary drivers: "
                f"{count:,} crimes (vs highest area {int(max_count):,}), average "
                f"severity {sev_mean:.2f}"
                + (f", and {night_mean * 100:.0f}% of incidents at night" if daily else "")
                + f". Most common offense: {top_crime}."
            ),
        })

    results = sorted(results, key=lambda r: -r["risk_score"])[:top_n]
    distribution = {c: 0 for c in ["Low", "Medium", "High", "Critical"]}
    for r in results:
        distribution[r["category"]] += 1

    # Overall index = mean of top-area scores.
    overall = round(float(np.mean([r["risk_score"] for r in results])), 1) if results else 0
    return {
        "available": True,
        "areas": results,
        "distribution": distribution,
        "overall_risk_index": overall,
        "overall_category": _category(overall),
    }
