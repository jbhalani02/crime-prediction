"use client";

import { useEffect, useState, useCallback } from "react";
import {
  Lightbulb, Moon, Sun, CalendarDays, Flame, TrendingUp, MapPin, Clock,
} from "lucide-react";
import { toast } from "sonner";
import { analyticsApi, apiError } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { PageHeader } from "@/components/page-header";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/ui/empty-state";
import { SkeletonCard } from "@/components/ui/skeleton";
import type { Insights } from "@/types";

export default function InsightsPage() {
  const { activeDataset, hydrated } = useAppStore();
  const [loading, setLoading] = useState(true);
  const [ins, setIns] = useState<Insights | null>(null);

  const load = useCallback(async () => {
    if (!activeDataset) return;
    setLoading(true);
    try {
      const res = await analyticsApi.insights(activeDataset);
      setIns(res.insights);
    } catch (e) {
      toast.error(apiError(e, "Failed to load insights"));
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
        <PageHeader title="Crime Intelligence" />
        <EmptyState icon={Lightbulb} title="No dataset selected" description="Upload a dataset to generate automated intelligence insights." />
      </>
    );
  }

  if (loading || !ins) {
    return (
      <>
        <PageHeader title="Crime Intelligence" />
        <div className="grid gap-4 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => <SkeletonCard key={i} />)}
        </div>
      </>
    );
  }

  return (
    <>
      <PageHeader title="Crime Intelligence" description="Automated insights & emerging-pattern detection" />

      {/* Executive summary */}
      <div className="rounded-xl border border-primary/25 bg-gradient-to-br from-primary/10 to-transparent p-6">
        <p className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-primary">
          <Lightbulb className="h-4 w-4" /> Executive Summary
        </p>
        <p className="text-base leading-relaxed">{ins.executive_summary}</p>
      </div>

      {/* Key contrasts */}
      <div className="mt-4 grid gap-4 lg:grid-cols-3">
        <ContrastCard
          icon={Moon} title="Night vs Day"
          a={{ label: "Night", value: ins.night_vs_day.night, color: "#6366F1" }}
          b={{ label: "Day", value: ins.night_vs_day.day, color: "#F59E0B" }}
          highlight={`${ins.night_vs_day.night_share}% at night`}
        />
        <ContrastCard
          icon={CalendarDays} title="Weekend vs Weekday"
          a={{ label: "Weekend", value: ins.weekend_vs_weekday.weekend, color: "#EC4899" }}
          b={{ label: "Weekday", value: ins.weekend_vs_weekday.weekday, color: "#3B82F6" }}
          highlight={`${ins.weekend_vs_weekday.weekend_share}% on weekends`}
        />
        <Card className="p-5">
          <p className="flex items-center gap-2 text-sm font-semibold"><TrendingUp className="h-4 w-4 text-primary" /> Overall Trend</p>
          <p className="mt-3 text-3xl font-bold capitalize" style={{
            color: ins.trend.direction === "increasing" ? "#EF4444" : ins.trend.direction === "decreasing" ? "#10B981" : "#94A3B8",
          }}>
            {ins.trend.direction}
          </p>
          <p className="mt-1 text-sm text-muted">{ins.trend.change_pct > 0 ? "+" : ""}{ins.trend.change_pct}% recent change</p>
          <div className="mt-3 flex gap-3 text-xs text-muted">
            {ins.peak_hour !== undefined && <span className="flex items-center gap-1"><Clock className="h-3.5 w-3.5" /> Peak {String(ins.peak_hour).padStart(2, "0")}:00</span>}
            {ins.peak_day && <span className="flex items-center gap-1"><CalendarDays className="h-3.5 w-3.5" /> {ins.peak_day}</span>}
          </div>
        </Card>
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        {/* Top crimes */}
        <Card className="p-5">
          <p className="mb-4 flex items-center gap-2 text-sm font-semibold"><Flame className="h-4 w-4 text-warning" /> Most Frequent Crimes</p>
          <RankList items={ins.top_crime_types.map((c) => ({ label: c.label, value: c.count }))} color="#F59E0B" />
        </Card>

        {/* Dangerous areas */}
        <Card className="p-5">
          <p className="mb-4 flex items-center gap-2 text-sm font-semibold"><MapPin className="h-4 w-4 text-danger" /> Most Dangerous Areas</p>
          <RankList items={ins.top_areas.map((c) => ({ label: c.label, value: c.count }))} color="#EF4444" />
        </Card>
      </div>

      {/* Emerging patterns */}
      <Card className="mt-4 p-5">
        <p className="mb-4 flex items-center gap-2 text-sm font-semibold"><TrendingUp className="h-4 w-4 text-primary" /> Emerging Crime Patterns</p>
        {ins.emerging_patterns.length ? (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {ins.emerging_patterns.map((e) => (
              <div key={e.crime_type} className="rounded-lg border border-danger/30 bg-danger/5 p-3">
                <p className="text-sm font-medium">{e.crime_type}</p>
                <p className="mt-0.5 text-xs text-danger">▲ {e.growth_pct}% growth (recent period)</p>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-muted">No significant emerging patterns detected.</p>
        )}
      </Card>
    </>
  );
}

function ContrastCard({ icon: Icon, title, a, b, highlight }: any) {
  const total = a.value + b.value || 1;
  return (
    <Card className="p-5">
      <p className="flex items-center gap-2 text-sm font-semibold"><Icon className="h-4 w-4 text-primary" /> {title}</p>
      <p className="mt-3 text-2xl font-bold">{highlight}</p>
      <div className="mt-3 flex h-2.5 overflow-hidden rounded-full">
        <div style={{ width: `${(a.value / total) * 100}%`, background: a.color }} />
        <div style={{ width: `${(b.value / total) * 100}%`, background: b.color }} />
      </div>
      <div className="mt-2 flex justify-between text-xs text-muted">
        <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full" style={{ background: a.color }} /> {a.label} {a.value.toLocaleString()}</span>
        <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full" style={{ background: b.color }} /> {b.label} {b.value.toLocaleString()}</span>
      </div>
    </Card>
  );
}

function RankList({ items, color }: { items: { label: string; value: number }[]; color: string }) {
  const max = Math.max(1, ...items.map((i) => i.value));
  return (
    <div className="space-y-3">
      {items.map((it) => (
        <div key={it.label}>
          <div className="flex justify-between text-xs">
            <span>{it.label}</span>
            <span className="text-muted tabular-nums">{it.value.toLocaleString()}</span>
          </div>
          <div className="mt-1 h-2 overflow-hidden rounded-full bg-surface-2">
            <div className="h-full rounded-full" style={{ width: `${(it.value / max) * 100}%`, background: color }} />
          </div>
        </div>
      ))}
    </div>
  );
}
