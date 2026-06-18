"use client";

import { useEffect, useState, useCallback } from "react";
import dynamic from "next/dynamic";
import { Crosshair, GitCompare, Info } from "lucide-react";
import { toast } from "sonner";
import { hotspotApi, apiError } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { PageHeader } from "@/components/page-header";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/ui/empty-state";
import { Spinner } from "@/components/ui/spinner";
import { SkeletonChart } from "@/components/ui/skeleton";
import { RISK_COLORS } from "@/lib/utils";
import type { HotspotResult } from "@/types";

const CrimeMap = dynamic(() => import("@/components/map/crime-map"), { ssr: false });

export default function HotspotsPage() {
  const { activeDataset, hydrated } = useAppStore();
  const [loading, setLoading] = useState(true);
  const [dbscan, setDbscan] = useState<HotspotResult | null>(null);
  const [kmeans, setKmeans] = useState<HotspotResult | null>(null);
  const [summary, setSummary] = useState("");
  const [selected, setSelected] = useState<"dbscan" | "kmeans">("dbscan");

  const load = useCallback(async () => {
    if (!activeDataset) return;
    setLoading(true);
    try {
      const res = await hotspotApi.compare(activeDataset);
      setDbscan(res.dbscan);
      setKmeans(res.kmeans);
      setSummary(res.summary);
    } catch (e) {
      toast.error(apiError(e, "Hotspot detection failed"));
    } finally {
      setLoading(false);
    }
  }, [activeDataset]);

  useEffect(() => {
    if (hydrated && activeDataset) load();
    else if (hydrated) setLoading(false);
  }, [hydrated, activeDataset, load]);

  if (hydrated && !activeDataset) {
    return (
      <>
        <PageHeader title="Hotspot Detection" />
        <EmptyState icon={Crosshair} title="No dataset selected" description="Upload a geocoded dataset to detect crime hotspots." />
      </>
    );
  }

  const active = selected === "dbscan" ? dbscan : kmeans;

  return (
    <>
      <PageHeader title="Hotspot Prediction Engine" description="Density-based (DBSCAN) vs partition-based (K-Means) clustering" />

      {loading ? (
        <div className="grid gap-4 lg:grid-cols-2">
          <SkeletonChart />
          <SkeletonChart />
        </div>
      ) : (
        <>
          {/* Comparison cards */}
          <div className="grid gap-4 lg:grid-cols-2">
            {([["dbscan", dbscan], ["kmeans", kmeans]] as const).map(([key, res]) => (
              <Card
                key={key}
                onClick={() => setSelected(key)}
                className={`cursor-pointer p-5 transition-all ${
                  selected === key ? "border-primary/60 shadow-glow" : "hover:border-border"
                }`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Crosshair className="h-5 w-5 text-primary" />
                    <h3 className="font-semibold uppercase">{key}</h3>
                  </div>
                  {selected === key && <Badge tone="primary">Selected</Badge>}
                </div>
                {res?.available ? (
                  <div className="mt-4 grid grid-cols-3 gap-3">
                    <Metric label="Hotspots" value={res.n_clusters ?? 0} />
                    <Metric label="Points" value={res.total_points ?? 0} />
                    <Metric
                      label={key === "dbscan" ? "Outliers" : "Inertia"}
                      value={key === "dbscan" ? res.noise_points ?? 0 : Math.round(res.params?.inertia ?? 0)}
                    />
                  </div>
                ) : (
                  <p className="mt-4 text-sm text-muted">{res?.message}</p>
                )}
              </Card>
            ))}
          </div>

          {/* AI comparison note */}
          <div className="mt-4 flex gap-3 rounded-xl border border-primary/20 bg-primary/5 p-4">
            <GitCompare className="h-5 w-5 shrink-0 text-primary" />
            <div>
              <p className="text-sm font-semibold text-primary">Algorithm Comparison</p>
              <p className="mt-1 text-sm text-foreground/85">{summary}</p>
            </div>
          </div>

          {/* Map + cluster list */}
          <div className="mt-4 grid gap-4 lg:grid-cols-3">
            <Card className="h-[520px] overflow-hidden p-0 lg:col-span-2">
              {active?.available ? (
                <CrimeMap points={[]} hotspots={active.clusters} riskAreas={[]} mode="hotspots" />
              ) : (
                <div className="flex h-full items-center justify-center text-sm text-muted">
                  No geospatial clusters to display.
                </div>
              )}
            </Card>

            <Card className="h-[520px] overflow-y-auto p-4">
              <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-muted">
                {selected} Clusters ({active?.clusters.length ?? 0})
              </p>
              <div className="space-y-3">
                {active?.clusters.map((c) => (
                  <div key={c.cluster_id} className="rounded-lg border border-border bg-surface-2 p-3">
                    <div className="flex items-center justify-between">
                      <p className="text-sm font-medium">{c.dominant_area}</p>
                      <Badge color={RISK_COLORS[c.severity]}>{c.severity}</Badge>
                    </div>
                    <div className="mt-2 grid grid-cols-3 gap-2 text-center text-xs">
                      <div><p className="font-semibold">{c.size}</p><p className="text-muted">incidents</p></div>
                      <div><p className="font-semibold">{c.radius_km}km</p><p className="text-muted">radius</p></div>
                      <div><p className="font-semibold">{(c.confidence * 100).toFixed(0)}%</p><p className="text-muted">confidence</p></div>
                    </div>
                    <p className="mt-2 flex gap-1.5 text-[11px] text-muted">
                      <Info className="h-3.5 w-3.5 shrink-0" /> {c.explanation}
                    </p>
                  </div>
                ))}
                {(!active || active.clusters.length === 0) && (
                  <p className="text-sm text-muted">No clusters detected.</p>
                )}
              </div>
            </Card>
          </div>
        </>
      )}
    </>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-lg bg-surface-2 p-3 text-center">
      <p className="text-xl font-bold tabular-nums">{value}</p>
      <p className="text-[11px] text-muted">{label}</p>
    </div>
  );
}
