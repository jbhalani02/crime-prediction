"use client";

import { useEffect, useState, useCallback } from "react";
import { ShieldAlert, Gauge, Shield, ChevronRight } from "lucide-react";
import { toast } from "sonner";
import { analyticsApi, apiError } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { PageHeader } from "@/components/page-header";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/ui/empty-state";
import { SkeletonCard } from "@/components/ui/skeleton";
import { RISK_COLORS, PRIORITY_COLORS } from "@/lib/utils";
import type { RiskResult, Recommendation } from "@/types";

export default function RiskPage() {
  const { activeDataset, hydrated } = useAppStore();
  const [loading, setLoading] = useState(true);
  const [risk, setRisk] = useState<RiskResult | null>(null);
  const [recs, setRecs] = useState<Recommendation[]>([]);
  const [selected, setSelected] = useState<number>(0);

  const load = useCallback(async () => {
    if (!activeDataset) return;
    setLoading(true);
    try {
      const [r, rec] = await Promise.all([
        analyticsApi.risk(activeDataset),
        analyticsApi.recommendations(activeDataset),
      ]);
      setRisk(r);
      setRecs(rec.recommendations);
    } catch (e) {
      toast.error(apiError(e, "Failed to load risk data"));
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
        <PageHeader title="Risk & Patrol" />
        <EmptyState icon={ShieldAlert} title="No dataset selected" description="Upload a dataset to generate area risk scores and patrol recommendations." />
      </>
    );
  }

  const area = risk?.areas?.[selected];

  return (
    <>
      <PageHeader title="Risk Scoring & Patrol Recommendations" description="Multi-factor area risk index with actionable deployment guidance" />

      {loading ? (
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => <SkeletonCard key={i} />)}
        </div>
      ) : !risk?.available ? (
        <EmptyState icon={ShieldAlert} title="No risk data" description="This dataset lacks the fields needed for risk scoring." />
      ) : (
        <>
          {/* Overall + distribution */}
          <div className="grid gap-4 lg:grid-cols-4">
            <Card className="flex flex-col justify-center p-5">
              <p className="text-xs text-muted">City Risk Index</p>
              <p className="mt-1 text-4xl font-bold" style={{ color: RISK_COLORS[risk.overall_category] }}>
                {risk.overall_risk_index}
              </p>
              <Badge color={RISK_COLORS[risk.overall_category]} className="mt-2 w-fit">
                {risk.overall_category} Risk
              </Badge>
            </Card>
            {["Critical", "High", "Medium", "Low"].map((cat) => (
              <Card key={cat} className="p-5">
                <div className="flex items-center justify-between">
                  <p className="text-xs text-muted">{cat} Areas</p>
                  <span className="h-3 w-3 rounded-full" style={{ background: RISK_COLORS[cat] }} />
                </div>
                <p className="mt-1 text-3xl font-bold tabular-nums">{risk.distribution[cat] ?? 0}</p>
              </Card>
            )).slice(0, 3)}
          </div>

          <div className="mt-4 grid gap-4 lg:grid-cols-2">
            {/* Risk table */}
            <Card className="p-0">
              <div className="border-b border-border px-5 py-3.5">
                <p className="flex items-center gap-2 text-sm font-semibold">
                  <Gauge className="h-4 w-4 text-primary" /> Area Risk Ranking
                </p>
              </div>
              <div className="max-h-[460px] divide-y divide-border overflow-y-auto">
                {risk.areas.map((a, i) => (
                  <button
                    key={a.area}
                    onClick={() => setSelected(i)}
                    className={`flex w-full items-center justify-between px-5 py-3 text-left transition-colors hover:bg-surface-2 ${
                      selected === i ? "bg-surface-2" : ""
                    }`}
                  >
                    <div className="flex items-center gap-3">
                      <span className="w-5 text-xs text-muted">{i + 1}</span>
                      <div>
                        <p className="text-sm font-medium">{a.area}</p>
                        <p className="text-xs text-muted">{a.incident_count} incidents · {a.top_crime}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="text-right">
                        <p className="text-sm font-bold" style={{ color: RISK_COLORS[a.category] }}>{a.risk_score}</p>
                        <Badge color={RISK_COLORS[a.category]} className="text-[10px]">{a.category}</Badge>
                      </div>
                      <ChevronRight className="h-4 w-4 text-muted" />
                    </div>
                  </button>
                ))}
              </div>
            </Card>

            {/* Area detail / explainability */}
            <Card className="p-5">
              {area ? (
                <>
                  <div className="flex items-center justify-between">
                    <h3 className="text-lg font-semibold">{area.area}</h3>
                    <Badge color={RISK_COLORS[area.category]}>{area.category}</Badge>
                  </div>
                  <p className="mt-1 text-sm text-muted">{area.explanation}</p>

                  <p className="mb-2 mt-5 text-xs font-semibold uppercase tracking-wider text-muted">
                    Contributing Factors
                  </p>
                  <div className="space-y-3">
                    {area.factors.map((f) => (
                      <div key={f.factor}>
                        <div className="flex justify-between text-xs">
                          <span>{f.factor}</span>
                          <span className="text-muted">{f.value} · +{f.contribution}pts</span>
                        </div>
                        <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-surface-2">
                          <div className="h-full rounded-full bg-primary" style={{ width: `${Math.min(100, (f.contribution / 40) * 100)}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                </>
              ) : (
                <p className="text-sm text-muted">Select an area to view details.</p>
              )}
            </Card>
          </div>

          {/* Recommendations */}
          <h2 className="mb-3 mt-8 flex items-center gap-2 text-sm font-semibold">
            <Shield className="h-4 w-4 text-primary" /> Patrol Recommendations
          </h2>
          <div className="grid gap-3 md:grid-cols-2">
            {recs.map((r, i) => (
              <Card key={i} className="p-4">
                <div className="flex items-start justify-between gap-2">
                  <p className="text-sm font-semibold">{r.title}</p>
                  <Badge color={PRIORITY_COLORS[r.priority]}>{r.priority}</Badge>
                </div>
                <p className="mt-1.5 text-sm text-foreground/85">{r.action}</p>
                <p className="mt-2 border-l-2 border-border pl-2 text-xs italic text-muted">
                  Why: {r.reason}
                </p>
                <Badge tone="muted" className="mt-2">{r.category}</Badge>
              </Card>
            ))}
          </div>
        </>
      )}
    </>
  );
}
