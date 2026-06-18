"use client";

import { useEffect } from "react";
import { useMap } from "react-leaflet";
import L from "leaflet";
import "leaflet.heat";

// Heatmap layer from incident coordinates.
export function HeatLayer({ points }: { points: [number, number, number?][] }) {
  const map = useMap();

  useEffect(() => {
    if (!points.length) return;
    // @ts-expect-error - leaflet.heat augments L at runtime
    const layer = L.heatLayer(points, {
      radius: 22,
      blur: 18,
      maxZoom: 17,
      gradient: { 0.2: "#1E40AF", 0.4: "#3B82F6", 0.6: "#F59E0B", 0.8: "#F97316", 1: "#EF4444" },
    });
    layer.addTo(map);
    return () => {
      map.removeLayer(layer);
    };
  }, [map, points]);

  return null;
}
