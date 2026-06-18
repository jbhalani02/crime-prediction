"""Generate plain-language insights from a normalized DataFrame."""
from __future__ import annotations

from typing import Any

import pandas as pd

from app.ml.preprocessing import has_dates, is_daily
from app.ml.weighting import total_weight, wcounts, wsum_where


def _safe_top(df: pd.DataFrame, col: str, n: int = 5) -> list[dict[str, Any]]:
    return [{"label": str(k), "count": int(v)} for k, v in wcounts(df, col, n).items()]


def generate_insights(df: pd.DataFrame) -> dict[str, Any]:
    total = total_weight(df)
    daily = is_daily(df)
    insights: dict[str, Any] = {"total_crimes": total}

    # --- Dominant categories & areas (weighted) ---
    insights["top_crime_types"] = _safe_top(df, "crime_type")
    insights["top_areas"] = _safe_top(df, "area")

    top_crimes = wcounts(df, "crime_type", 1)
    top_areas = wcounts(df, "area", 1)
    insights["most_common_crime"] = str(top_crimes.index[0]) if len(top_crimes) else "N/A"
    insights["most_dangerous_area"] = str(top_areas.index[0]) if len(top_areas) else "N/A"

    # --- Temporal contrasts (only meaningful for incident-level data) ---
    if daily:
        weekend = wsum_where(df, df["is_weekend"] == 1)
        night = wsum_where(df, df["is_night"] == 1)
    else:
        weekend = night = 0
    insights["weekend_vs_weekday"] = {
        "weekend": weekend,
        "weekday": total - weekend,
        "weekend_share": round(weekend / total * 100, 1) if total and daily else 0,
    }
    insights["night_vs_day"] = {
        "night": night,
        "day": total - night,
        "night_share": round(night / total * 100, 1) if total and daily else 0,
    }

    # --- Trend / emerging pattern analysis (weighted, period-aware) ---
    trend = {"direction": "stable", "change_pct": 0.0, "narrative": ""}
    emerging: list[dict[str, Any]] = []
    if has_dates(df):
        dfd = df.dropna(subset=["date"])
        period = dfd["date"].dt.to_period("M") if daily else dfd["date"].dt.year
        series = dfd.groupby(period)["weight"].sum().sort_index()
        if len(series) >= 4:
            recent = series.iloc[-3:].mean()
            prior = series.iloc[:-3].mean()
            if prior > 0:
                change = (recent - prior) / prior * 100
                trend["change_pct"] = round(float(change), 1)
                trend["direction"] = (
                    "increasing" if change > 5
                    else "decreasing" if change < -5
                    else "stable"
                )

        # Emerging crime types: late period vs early period (weighted).
        if not dfd.empty:
            midpoint = dfd["date"].min() + (dfd["date"].max() - dfd["date"].min()) / 2
            early = wcounts(dfd[dfd["date"] <= midpoint], "crime_type")
            late = wcounts(dfd[dfd["date"] > midpoint], "crime_type")
            for ctype in late.index[:15]:
                e = int(early.get(ctype, 0))
                l = int(late.get(ctype, 0))
                if l > e and (l - e) >= max(3, e * 0.3):
                    growth = ((l - e) / e * 100) if e else 100.0
                    emerging.append(
                        {"crime_type": str(ctype), "growth_pct": round(growth, 1)}
                    )
            emerging = sorted(emerging, key=lambda d: -d["growth_pct"])[:5]
    insights["trend"] = trend
    insights["emerging_patterns"] = emerging

    # --- Peak timing (only for incident-level data) ---
    if daily and "hour" in df.columns:
        peak_hour = int(df["hour"].mode().iloc[0]) if not df["hour"].mode().empty else 12
        insights["peak_hour"] = peak_hour
    if daily and "dow" in df.columns:
        dow_names = ["Monday", "Tuesday", "Wednesday", "Thursday",
                     "Friday", "Saturday", "Sunday"]
        peak_dow = int(df["dow"].mode().iloc[0]) if not df["dow"].mode().empty else 0
        insights["peak_day"] = dow_names[peak_dow]

    # --- Executive narrative ---
    insights["executive_summary"] = build_summary(insights)
    return insights


def build_summary(ins: dict[str, Any]) -> str:
    total = ins["total_crimes"]
    parts = [
        f"Analysis of {total:,} recorded incidents shows that "
        f"\"{ins['most_common_crime']}\" is the most frequent offense, with "
        f"\"{ins['most_dangerous_area']}\" emerging as the highest-activity area."
    ]
    nv = ins["night_vs_day"]
    if nv["night_share"] > 55:
        parts.append(
            f"Criminal activity skews nocturnal — {nv['night_share']}% of incidents "
            f"occur during night-time hours, indicating a need for enhanced night "
            f"patrols."
        )
    elif nv["night_share"] < 40:
        parts.append(
            f"Most incidents ({100 - nv['night_share']:.0f}%) occur in daytime hours."
        )
    wv = ins["weekend_vs_weekday"]
    if wv["weekend_share"] > 35:
        parts.append(
            f"Weekends are disproportionately active ({wv['weekend_share']}% of "
            f"incidents across just 2 of 7 days)."
        )
    tr = ins["trend"]
    if tr["direction"] == "increasing":
        parts.append(
            f"Overall crime is trending upward (+{tr['change_pct']}% in recent "
            f"months) and warrants proactive intervention."
        )
    elif tr["direction"] == "decreasing":
        parts.append(
            f"Encouragingly, overall crime is declining ({tr['change_pct']}% in "
            f"recent months)."
        )
    if ins.get("emerging_patterns"):
        top = ins["emerging_patterns"][0]
        parts.append(
            f"An emerging concern is \"{top['crime_type']}\", up "
            f"{top['growth_pct']}% in the most recent period."
        )
    return " ".join(parts)
