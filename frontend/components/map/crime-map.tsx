"use client";

import { useEffect, useMemo, useState } from "react";
import {
  MapContainer, TileLayer, CircleMarker, Circle, Popup, Tooltip as LTooltip,
  GeoJSON, useMap,
} from "react-leaflet";
import { HeatLayer } from "./heat-layer";
import { CHART_COLORS, RISK_COLORS } from "@/lib/utils";
import type { HotspotCluster, MapPoint, RiskArea } from "@/types";

interface CrimeMapProps {
  points: MapPoint[];
  hotspots: HotspotCluster[];
  riskAreas: RiskArea[];
  mode: "points" | "heat" | "hotspots" | "risk";
  onAreaClick?: (area: string) => void;
}

// Label-free dark tiles: avoids the base map drawing misplaced country labels
// across the India–Pakistan–China region. India's official boundary (including
// the whole of Jammu & Kashmir and Ladakh) is drawn on top from a local file.
const DARK_TILES = "https://{s}.basemaps.cartocdn.com/dark_nolabels/{z}/{x}/{y}{r}.png";

// Approximate bounding box of India (incl. full J&K, Ladakh, A&N Islands).
function isInIndia(lat: number, lng: number): boolean {
  return lat >= 6 && lat <= 38 && lng >= 67 && lng <= 98;
}

/** Keeps Leaflet's canvas in sync when its container resizes. */
function ResizeHandler() {
  const map = useMap();
  useEffect(() => {
    const container = map.getContainer();
    const ro = new ResizeObserver(() => map.invalidateSize());
    ro.observe(container);
    return () => ro.disconnect();
  }, [map]);
  return null;
}

/** Zooms/pans the map to frame the incident data whenever it changes. */
function FitBounds({ points }: { points: MapPoint[] }) {
  const map = useMap();
  useEffect(() => {
    if (!points.length) return;
    const lats = points.map((p) => p.lat);
    const lngs = points.map((p) => p.lng);
    map.fitBounds(
      [
        [Math.min(...lats), Math.min(...lngs)],
        [Math.max(...lats), Math.max(...lngs)],
      ],
      { padding: [50, 50], maxZoom: 14 }
    );
  }, [map, points]);
  return null;
}

export default function CrimeMap({ points, hotspots, riskAreas, mode }: CrimeMapProps) {
  // Load India's official boundary once (served from /public).
  const [indiaGeo, setIndiaGeo] = useState<any>(null);
  useEffect(() => {
    let active = true;
    fetch("/india-states.geojson")
      .then((r) => (r.ok ? r.json() : null))
      .then((g) => active && setIndiaGeo(g))
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  // Only draw the India outline when the data actually falls inside India, so
  // datasets from other countries are unaffected.
  const showIndia = useMemo(
    () => points.length > 0 && points.every((p) => isInIndia(p.lat, p.lng)),
    [points]
  );

  const colorFor = useMemo(() => {
    const types = Array.from(new Set(points.map((p) => p.type)));
    const map: Record<string, string> = {};
    types.forEach((t, i) => (map[t] = CHART_COLORS[i % CHART_COLORS.length]));
    return map;
  }, [points]);

  const center: [number, number] = useMemo(() => {
    if (points.length) {
      const lat = points.reduce((s, p) => s + p.lat, 0) / points.length;
      const lng = points.reduce((s, p) => s + p.lng, 0) / points.length;
      return [lat, lng];
    }
    return [40.7128, -74.006];
  }, [points]);

  const heatPoints = useMemo<[number, number, number?][]>(
    () => points.map((p) => [p.lat, p.lng, 0.6]),
    [points]
  );

  return (
    <div style={{ position: "relative", height: "100%", width: "100%" }}>
    <MapContainer
      center={center}
      zoom={12}
      minZoom={2}
      scrollWheelZoom
      worldCopyJump={false}
      preferCanvas
      style={{ height: "100%", width: "100%", borderRadius: "0.75rem" }}
    >
      <ResizeHandler />
      <FitBounds points={points} />
      <TileLayer
        url={DARK_TILES}
        attribution='&copy; OpenStreetMap &copy; CARTO'
        subdomains="abcd"
        noWrap
      />

      {showIndia && indiaGeo && (
        <GeoJSON
          data={indiaGeo}
          interactive={false}
          style={{ color: "#2C3645", weight: 0.5, fill: false, opacity: 0.3 }}
        />
      )}

      {mode === "heat" && <HeatLayer points={heatPoints} />}

      {mode === "points" &&
        points.slice(0, 3000).map((p, i) => (
          <CircleMarker
            key={i}
            center={[p.lat, p.lng]}
            radius={4}
            pathOptions={{
              color: colorFor[p.type],
              fillColor: colorFor[p.type],
              fillOpacity: 0.7,
              weight: 1,
            }}
          >
            <Popup>
              <div className="text-xs">
                <p className="font-semibold">{p.type}</p>
                <p className="text-muted">{p.area} · {String(p.hour).padStart(2, "0")}:00</p>
              </div>
            </Popup>
          </CircleMarker>
        ))}

      {mode === "hotspots" &&
        hotspots.map((h) => {
          const color = RISK_COLORS[h.severity] ?? "#EF4444";
          return (
            <Circle
              key={h.cluster_id}
              center={[h.latitude, h.longitude]}
              radius={Math.max(250, h.radius_km * 1000)}
              pathOptions={{ color, fillColor: color, fillOpacity: 0.18, weight: 2 }}
            >
              <LTooltip>{h.dominant_area} · {h.size} incidents</LTooltip>
              <Popup>
                <div className="text-xs">
                  <p className="font-semibold">{h.dominant_area}</p>
                  <p>Severity: <b>{h.severity}</b></p>
                  <p>Incidents: {h.size} ({h.share_pct}%)</p>
                  <p>Confidence: {(h.confidence * 100).toFixed(0)}%</p>
                  <p className="mt-1 text-muted">{h.explanation}</p>
                </div>
              </Popup>
            </Circle>
          );
        })}

      {mode === "risk" &&
        riskAreas
          .filter((a) => a.latitude && a.longitude)
          .map((a, i) => {
            const color = RISK_COLORS[a.category] ?? "#94A3B8";
            return (
              <Circle
                key={i}
                center={[a.latitude!, a.longitude!]}
                radius={Math.max(300, a.risk_score * 12)}
                pathOptions={{ color, fillColor: color, fillOpacity: 0.22, weight: 1.5 }}
              >
                <LTooltip>{a.area} · {a.category}</LTooltip>
                <Popup>
                  <div className="text-xs">
                    <p className="font-semibold">{a.area}</p>
                    <p>Risk score: <b>{a.risk_score}/100</b> ({a.category})</p>
                    <p>Incidents: {a.incident_count}</p>
                    <p>Top crime: {a.top_crime}</p>
                  </div>
                </Popup>
              </Circle>
            );
          })}
    </MapContainer>
      {showIndia && (
        <div
          style={{
            position: "absolute", bottom: 6, left: 8, zIndex: 1000,
            background: "rgba(15,23,42,0.7)", color: "#94A3B8",
            fontSize: 9, padding: "2px 6px", borderRadius: 4,
            pointerEvents: "none", maxWidth: "70%",
          }}
        >
          Boundaries per Government of India. Base map for illustration only.
        </div>
      )}
    </div>
  );
}
