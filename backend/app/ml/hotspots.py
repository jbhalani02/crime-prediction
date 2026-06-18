"""Hotspot detection via DBSCAN and K-Means clustering."""
from __future__ import annotations

from typing import Any, Optional

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN, KMeans
from sklearn.preprocessing import StandardScaler

from app.config import settings
from app.ml.preprocessing import has_geo


def _geo_frame(df: pd.DataFrame) -> pd.DataFrame:
    g = df.dropna(subset=["latitude", "longitude"]).copy()
    # Strip obviously invalid coordinates.
    g = g[g["latitude"].between(-90, 90) & g["longitude"].between(-180, 180)]
    return g


def _haversine_radius_km(lats: np.ndarray, lons: np.ndarray,
                         clat: float, clon: float) -> float:
    R = 6371.0
    dlat = np.radians(lats - clat)
    dlon = np.radians(lons - clon)
    a = (np.sin(dlat / 2) ** 2
         + np.cos(np.radians(clat)) * np.cos(np.radians(lats))
         * np.sin(dlon / 2) ** 2)
    d = 2 * R * np.arcsin(np.sqrt(a))
    return float(np.percentile(d, 90)) if len(d) else 0.0


def _describe_clusters(g: pd.DataFrame, labels: np.ndarray,
                       algorithm: str) -> list[dict[str, Any]]:
    g = g.copy()
    g["_cluster"] = labels
    if "weight" not in g.columns:
        g["weight"] = 1.0
    clusters: list[dict[str, Any]] = []
    total = float(g["weight"].sum()) or 1.0

    for cid in sorted(set(labels)):
        if cid == -1:  # DBSCAN noise
            continue
        members = g[g["_cluster"] == cid]
        size = int(round(float(members["weight"].sum())))
        clat = float(members["latitude"].mean())
        clon = float(members["longitude"].mean())
        radius = _haversine_radius_km(
            members["latitude"].to_numpy(), members["longitude"].to_numpy(),
            clat, clon,
        )
        top_crimes = (
            members.groupby("crime_type")["weight"].sum()
            .sort_values(ascending=False).head(3).round().astype(int).to_dict()
            if "crime_type" in members else {}
        )
        dominant_area = (
            members.groupby("area")["weight"].sum().idxmax()
            if "area" in members and not members["area"].empty else "N/A"
        )
        # Confidence: density (size share) tempered by compactness.
        density_score = size / total
        compactness = 1 / (1 + radius)  # tighter cluster -> higher confidence
        confidence = round(min(0.99, (0.6 * density_score * 5 + 0.4 * compactness)), 2)
        confidence = max(0.35, min(0.99, confidence))

        severity = (
            "Critical" if size > total * 0.15
            else "High" if size > total * 0.07
            else "Medium" if size > total * 0.03
            else "Low"
        )
        clusters.append({
            "cluster_id": int(cid),
            "latitude": round(clat, 6),
            "longitude": round(clon, 6),
            "size": int(size),
            "share_pct": round(size / total * 100, 1),
            "radius_km": round(radius, 2),
            "dominant_area": str(dominant_area),
            "top_crimes": {str(k): int(v) for k, v in top_crimes.items()},
            "confidence": confidence,
            "severity": severity,
            "explanation": (
                f"{size:,} crimes concentrated within ~{radius:.1f}km around "
                f"{dominant_area}. Dominant offense: "
                f"{next(iter(top_crimes), 'N/A')}. "
                f"Flagged as a {severity.lower()}-severity hotspot by {algorithm}."
            ),
        })
    return sorted(clusters, key=lambda c: -c["size"])


def detect_hotspots(
    df: pd.DataFrame,
    algorithm: str = "dbscan",
    eps: Optional[float] = None,
    min_samples: Optional[int] = None,
    n_clusters: Optional[int] = None,
) -> dict[str, Any]:
    if not has_geo(df):
        return {
            "algorithm": algorithm,
            "available": False,
            "message": "No geospatial coordinates available for hotspot detection.",
            "clusters": [],
            "noise_points": 0,
        }

    g = _geo_frame(df)
    if len(g) < 5:
        return {
            "algorithm": algorithm,
            "available": False,
            "message": "Insufficient geocoded incidents for clustering.",
            "clusters": [],
            "noise_points": 0,
        }

    if "weight" not in g.columns:
        g["weight"] = 1.0

    # Cluster on UNIQUE locations (with summed weight), not every row. Aggregated
    # datasets repeat the same district coordinate thousands of times; clustering
    # the de-duplicated points keeps DBSCAN fast and the result meaningful, then
    # we map the cluster labels back onto every row for the breakdowns.
    pts = g.groupby(["latitude", "longitude"], as_index=False)["weight"].sum()
    pcoords = pts[["latitude", "longitude"]].to_numpy()
    pweights = pts["weight"].to_numpy()

    if algorithm == "kmeans":
        k = int(n_clusters or settings.KMEANS_CLUSTERS)
        k = max(2, min(k, len(pts) - 1))
        scaled = StandardScaler().fit_transform(pcoords)
        model = KMeans(n_clusters=k, n_init=10, random_state=42)
        plabels = model.fit_predict(scaled, sample_weight=pweights)
        noise = 0
        params = {"n_clusters": k, "inertia": round(float(model.inertia_), 2)}
    else:  # dbscan
        # Adapt the neighbourhood radius to the geographic spread of the data,
        # so the same default works for a single city (degrees apart by ~0.05)
        # and for nationwide district data (degrees apart by several units).
        if eps:
            e = float(eps)
        else:
            spread = float(np.mean([pcoords[:, 0].std(), pcoords[:, 1].std()]))
            e = max(settings.DBSCAN_EPS, round(0.08 * spread, 4))
        ms = int(min_samples or settings.DBSCAN_MIN_SAMPLES)
        model = DBSCAN(eps=e, min_samples=ms)
        plabels = model.fit_predict(pcoords, sample_weight=pweights)
        noise = int((plabels == -1).sum())
        params = {"eps": e, "min_samples": ms}

    # Propagate each location's cluster label back to all of its rows.
    pts["_cluster"] = plabels
    g = g.merge(pts[["latitude", "longitude", "_cluster"]],
                on=["latitude", "longitude"], how="left")
    labels = g["_cluster"].to_numpy()

    clusters = _describe_clusters(g, labels, algorithm)
    return {
        "algorithm": algorithm,
        "available": True,
        "params": params,
        "n_clusters": len(clusters),
        "noise_points": noise,
        "total_points": int(len(g)),
        "clusters": clusters,
        "message": f"Detected {len(clusters)} hotspot(s) using {algorithm.upper()}.",
    }


def compare_algorithms(df: pd.DataFrame) -> dict[str, Any]:
    """Run both algorithms for a side-by-side comparison."""
    dbscan = detect_hotspots(df, "dbscan")
    kmeans = detect_hotspots(df, "kmeans")
    return {
        "dbscan": dbscan,
        "kmeans": kmeans,
        "summary": (
            f"DBSCAN found {dbscan.get('n_clusters', 0)} density-based hotspots "
            f"({dbscan.get('noise_points', 0)} outliers ignored); K-Means "
            f"partitioned the city into {kmeans.get('n_clusters', 0)} zones. "
            f"DBSCAN excels at irregular, organic hotspots while K-Means gives "
            f"clean, evenly-sized patrol sectors."
        ),
    }
