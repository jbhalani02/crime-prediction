"use client";

import { useEffect, useState, useCallback } from "react";
import dynamic from "next/dynamic";
import {
  Layers, Flame, MapPin, ShieldAlert, Filter,
} from "lucide-react";
import { toast } from "sonner";
import { hotspotApi, analyticsApi, apiError } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { PageHeader } from "@/components/page-header";
import { Card } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/ui/empty-state";
import { Spinner } from "@/components/ui/spinner";
import { RISK_COLORS } from "@/lib/utils";
import type { HotspotCluster, MapPoint, RiskArea } from "@/types";

const CrimeMap = dynamic(() => import("@/components/map/crime-map"), {
  ssr: false,
  loading: () => (
    <div className="flex h-full items-center justify-center">
      <Spinner className="h-8 w-8" />
    </div>
  ),
});

type Mode = "points" | "heat" | "hotspots" | "risk";

const MODES: { key: Mode; label: string; icon: any }[] = [
  { key: "points", label: "Incidents", icon: MapPin },
  { key: "heat", label: "Heatmap", icon: Flame },
  { key: "hotspots", label: "Hotspots", icon: Layers },
  { key: "risk", label: "Risk Zones", icon: ShieldAlert },
];

export default function MapPage() {
  const { activeDataset, hydrated } = useAppStore();
  const [mode, setMode] = useState<Mode>("heat");
  const [points, setPoints] = useState<MapPoint[]>([]);
  const [hotspots, setHotspots] = useState<HotspotCluster[]>([]);
  const [riskAreas, setRiskAreas] = useState<RiskArea[]>([]);
  const [crimeTypes, setCrimeTypes] = useState<string[]>([]);
  const [filterType, setFilterType] = useState("all");
  const [loading, setLoading] = useState(true);
  const [available, setAvailable] = useState(true);

  const load = useCallback(async () => {
    if (!activeDataset) return;
    setLoading(true);
    try {
      const params: Record<string, string | number> = { limit: 6000 };
      if (filterType !== "all") params.crime_type = filterType;
      const [pts, hs, risk] = await Promise.all([
        hotspotApi.points(activeDataset, params),
        hotspotApi.detect({ dataset_id: activeDataset, algorithm: "dbscan" }),
        analyticsApi.risk(activeDataset),
      ]);
      setAvailable(pts.available);
      setPoints(pts.points || []);
      setHotspots(hs.clusters || []);
      setRiskAreas(risk.areas || []);
      setCrimeTypes(Array.from(new Set((pts.points || []).map((p: MapPoint) => p.type))));
    } catch (e) {
      toast.error(apiError(e, "Failed to load map data"));
    } finally {
      setLoading(false);
    }
  }, [activeDataset, filterType]);

  useEffect(() => {
    if (hydrated && activeDataset) load();
    else if (hydrated) setLoading(false);
  }, [hydrated, activeDataset, load]);

  if (hydrated && !activeDataset) {
    return (
      <>
        <PageHeader title="Crime Map" />
        <EmptyState icon={MapPin} title="No dataset selected" description="Upload a dataset with coordinates to view the interactive crime map." />
      </>
    );
  }

  const sidebar = (
    <>
      {/* Legend */}
      <Card className="p-4">
        <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-muted">Legend</p>
        {mode === "hotspots" || mode === "risk" ? (
          <div className="space-y-2">
            {Object.entries(RISK_COLORS).map(([k, c]) => (
              <div key={k} className="flex items-center gap-2 text-xs">
                <span className="h-3 w-3 rounded-full" style={{ background: c }} />
                {k}
              </div>
            ))}
          </div>
        ) : mode === "heat" ? (
          <div>
            <div className="h-3 rounded-full" style={{ background: "linear-gradient(90deg,#1E40AF,#3B82F6,#F59E0B,#F97316,#EF4444)" }} />
            <div className="mt-1 flex justify-between text-[10px] text-muted">
              <span>Low</span><span>High density</span>
            </div>
          </div>
        ) : (
          <p className="text-xs text-muted">Each dot is one incident, colored by crime type.</p>
        )}
      </Card>

      {/* Stats */}
      <Card className="p-4">
        <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-muted">Overview</p>
        <div className="space-y-2.5 text-sm">
          <Row label="Plotted incidents" value={points.length.toLocaleString()} />
          <Row label="Detected hotspots" value={hotspots.length} />
          <Row label="Risk zones" value={riskAreas.length} />
        </div>
      </Card>

      {/* Top hotspots list */}
      <Card className="p-4">
        <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-muted">Top Hotspots</p>
        <div className="space-y-2">
          {hotspots.slice(0, 5).map((h) => (
            <div key={h.cluster_id} className="flex items-center justify-between text-xs">
              <span className="truncate">{h.dominant_area}</span>
              <Badge color={RISK_COLORS[h.severity]}>{h.size}</Badge>
            </div>
          ))}
          {hotspots.length === 0 && <p className="text-xs text-muted">None detected.</p>}
        </div>
      </Card>
    </>
  );

  const controls = (
    <>
      <div className="flex flex-wrap gap-1.5 rounded-lg border border-border bg-surface p-1">
        {MODES.map((m) => {
          const Icon = m.icon;
          const active = mode === m.key;
          return (
            <button
              key={m.key}
              onClick={() => setMode(m.key)}
              className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                active ? "bg-primary text-white" : "text-muted hover:text-foreground"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {m.label}
            </button>
          );
        })}
      </div>
      <div className="flex items-center gap-2">
        <Filter className="h-4 w-4 text-muted" />
        <Select
          value={filterType}
          onChange={(e) => setFilterType(e.target.value)}
          options={[
            { value: "all", label: "All crime types" },
            ...crimeTypes.map((c) => ({ value: c, label: c })),
          ]}
          className="w-48"
        />
      </div>
    </>
  );

  return (
    <>
      <PageHeader title="Interactive Crime Map" description="Geospatial intelligence · heatmaps, hotspots & risk overlays" />

      {/* Controls */}
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        {controls}
      </div>

      <div className="flex flex-col gap-4 md:flex-row">
        <Card className="relative h-[calc(100dvh-15rem)] min-h-[520px] flex-1 overflow-hidden p-0">
          {loading ? (
            <div className="flex h-full items-center justify-center">
              <Spinner className="h-8 w-8" />
            </div>
          ) : !available ? (
            <EmptyState icon={MapPin} title="No geospatial data" description="This dataset has no valid coordinates to plot." />
          ) : (
            <CrimeMap points={points} hotspots={hotspots} riskAreas={riskAreas} mode={mode} />
          )}
        </Card>

        {/* Side panel in the small space beside the map */}
        <div className="w-full shrink-0 space-y-4 md:w-64 md:max-h-[calc(100dvh-15rem)] md:overflow-y-auto">
          {sidebar}
        </div>
      </div>
    </>
  );
}

function Row({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-muted">{label}</span>
      <span className="font-semibold tabular-nums">{value}</span>
    </div>
  );
}
