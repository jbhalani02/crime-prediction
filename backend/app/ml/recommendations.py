"""Turn analytics into prioritized patrol/resource recommendations."""
from __future__ import annotations

from typing import Any

import pandas as pd

from app.ml.weighting import total_weight


def generate_recommendations(
    df: pd.DataFrame,
    insights: dict[str, Any],
    risk: dict[str, Any],
) -> list[dict[str, Any]]:
    recs: list[dict[str, Any]] = []
    total = total_weight(df)

    # 1. Night patrol intensification.
    night = insights.get("night_vs_day", {})
    if night.get("night_share", 0) >= 50:
        recs.append({
            "priority": "High",
            "title": "Deploy enhanced night patrols",
            "action": "Increase patrol density between 20:00–05:00 across high-risk zones.",
            "reason": (
                f"{night['night_share']}% of all incidents occur during night hours, "
                f"well above the daytime baseline."
            ),
            "category": "Temporal",
        })

    # 2. Weekend focus.
    weekend = insights.get("weekend_vs_weekday", {})
    if weekend.get("weekend_share", 0) >= 32:
        recs.append({
            "priority": "Medium",
            "title": "Reinforce weekend coverage",
            "action": "Schedule additional units for Friday–Sunday shifts.",
            "reason": (
                f"Weekends account for {weekend['weekend_share']}% of incidents "
                f"despite being only 2 of 7 days."
            ),
            "category": "Temporal",
        })

    # 3. Critical / high-risk area saturation patrols.
    critical_areas = [
        a for a in risk.get("areas", []) if a["category"] in ("Critical", "High")
    ][:5]
    for area in critical_areas:
        recs.append({
            "priority": "Critical" if area["category"] == "Critical" else "High",
            "title": f"Saturation patrol — {area['area']}",
            "action": (
                f"Establish a dedicated patrol presence in {area['area']} and "
                f"prioritize response to '{area['top_crime']}' offenses."
            ),
            "reason": (
                f"{area['area']} carries a {area['category'].lower()} risk score of "
                f"{area['risk_score']}/100 driven by {area['incident_count']} incidents."
            ),
            "category": "Geographic",
        })

    # 4. Crime-category task forces.
    top_crimes = insights.get("top_crime_types", [])
    if top_crimes:
        leader = top_crimes[0]
        share = leader["count"] / total * 100 if total else 0
        if share >= 20:
            recs.append({
                "priority": "High",
                "title": f"Establish a '{leader['label']}' task force",
                "action": (
                    f"Form a specialized unit targeting {leader['label']} with "
                    f"intelligence-led prevention strategies."
                ),
                "reason": (
                    f"{leader['label']} alone represents {share:.0f}% of all recorded "
                    f"incidents — the single largest offense category."
                ),
                "category": "Strategic",
            })

    # 5. Emerging pattern early intervention.
    for emerging in insights.get("emerging_patterns", [])[:2]:
        recs.append({
            "priority": "Medium",
            "title": f"Monitor rising trend: {emerging['crime_type']}",
            "action": (
                f"Launch targeted monitoring and community alerts for "
                f"{emerging['crime_type']}."
            ),
            "reason": (
                f"{emerging['crime_type']} grew {emerging['growth_pct']}% in the most "
                f"recent period — an early-warning signal."
            ),
            "category": "Predictive",
        })

    # 6. Peak-hour micro-deployment.
    peak_hour = insights.get("peak_hour")
    if peak_hour is not None:
        recs.append({
            "priority": "Medium",
            "title": f"Concentrate units around {peak_hour:02d}:00",
            "action": (
                f"Align shift changeovers so maximum strength is available near the "
                f"{peak_hour:02d}:00 daily peak."
            ),
            "reason": f"Incident frequency peaks at {peak_hour:02d}:00.",
            "category": "Temporal",
        })

    if not recs:
        recs.append({
            "priority": "Low",
            "title": "Maintain current posture",
            "action": "Continue standard patrol allocation and monitor for changes.",
            "reason": "No significant risk concentrations detected in this dataset.",
            "category": "Strategic",
        })

    order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    return sorted(recs, key=lambda r: order.get(r["priority"], 9))
