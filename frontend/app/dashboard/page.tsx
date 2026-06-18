"use client";

import { useEffect, useState, useCallback } from "react";
import {
  AreaChart, Area, BarChart, Bar, LineChart, Line, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, ResponsiveContainer, Tooltip,
} from "recharts";
import {
  Activity, AlertTriangle, Crosshair, Flame, Gauge, TrendingUp,
} from "lucide-react";
import { toast } from "sonner";
import { analyticsApi, apiError } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { PageHeader } from "@/components/page-header";
import { StatCard } from "@/components/stat-card";
import { ChartContainer } from "@/components/charts/chart-container";
import { DarkTooltip } from "@/components/charts/tooltip";
import { Select } from "@/components/ui/select";
import { SkeletonCard, SkeletonChart } from "@/components/ui/skeleton";
import { EmptyState } from "@/components/ui/empty-state";
import { Database } from "lucide-react";
import { useRouter } from "next/navigation";
import { CHART_COLORS, formatNumber } from "@/lib/utils";
import type { ChartData, Insights, OverviewStats } from "@/types";

const AXIS = { stroke: "#475569", fontSize: 11 };
const GRID = "#1E293B";

export default function DashboardPage() {
  const router = useRouter();
  const { activeDataset, hydrated } = useAppStore();
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState<OverviewStats | null>(null);
  const [charts, setCharts] = useState<ChartData | null>(null);
  const [insights, setInsights] = useState<Insights | null>(null);
  const [crimeType, setCrimeType] = useState("all");
  const [area, setArea] = useState("all");

  const load = useCallback(async () => {
    if (!activeDataset) {
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const params: Record<string, string> = {};
      if (crimeType !== "all") params.crime_type = crimeType;
      if (area !== "all") params.area = area;
      const data = await analyticsApi.overview(activeDataset, params);
      setStats(data.stats);
      setCharts(data.charts);
      setInsights(data.insights);
    } catch (e) {
      toast.error(apiError(e, "Failed to load analytics"));
    } finally {
      setLoading(false);
    }
  }, [activeDataset, crimeType, area]);

  useEffect(() => {
    if (hydrated) load();
  }, [hydrated, load]);

  if (hydrated && !activeDataset && !loading) {
    return (
      <>
        <PageHeader title="Command Dashboard" />
        <EmptyState
          icon={Database}
          title="No dataset selected"
          description="Upload a crime dataset to unlock the full intelligence dashboard."
          actionLabel="Upload dataset"
          onAction={() => router.push("/dashboard/upload")}
        />
      </>
    );
  }

  return (
    <>
      <PageHeader
        title="Command Dashboard"
        description="Real-time crime analytics & intelligence overview"
      >
        {charts && (
          <>
            <Select
              value={crimeType}
              onChange={(e) => setCrimeType(e.target.value)}
              options={[
                { value: "all", label: "All crime types" },
                ...charts.crime_types.map((c) => ({ value: c, label: c })),
              ]}
              className="w-44"
            />
            <Select
              value={area}
              onChange={(e) => setArea(e.target.value)}
              options={[
                { value: "all", label: "All areas" },
                ...charts.areas.map((a) => ({ value: a, label: a })),
              ]}
              className="w-44"
            />
          </>
        )}
      </PageHeader>

      {/* Stat cards */}
      {loading || !stats ? (
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-3 xl:grid-cols-6">
          {Array.from({ length: 6 }).map((_, i) => (
            <SkeletonCard key={i} />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-3 xl:grid-cols-6">
          <StatCard index={0} label="Total Crimes" value={formatNumber(stats.total_crimes)} icon={Activity} accent="#3B82F6" />
          <StatCard index={1} label="High-Risk Areas" value={stats.high_risk_areas} icon={AlertTriangle} accent="#EF4444" />
          <StatCard index={2} label="Predicted Hotspots" value={insights?.top_areas?.length ?? "—"} icon={Crosshair} accent="#F59E0B" sub="Active clusters" />
          <StatCard index={3} label="Most Common" value={stats.most_common_crime} icon={Flame} accent="#8B5CF6" />
          <StatCard index={4} label="Risk Index" value={`${stats.current_risk_index}`} icon={Gauge} accent="#06B6D4" sub={stats.risk_category} />
          <StatCard index={5} label="Crime Trend" value={`${stats.forecast_change_pct > 0 ? "+" : ""}${stats.forecast_change_pct}%`} icon={TrendingUp} accent="#10B981" trend={stats.forecast_change_pct} sub={stats.trend_direction} />
        </div>
      )}

      {/* Executive summary */}
      {insights && !loading && (
        <div className="mt-6 rounded-xl border border-primary/20 bg-gradient-to-r from-primary/10 to-transparent p-5 animate-fade-in">
          <p className="mb-1 text-xs font-semibold uppercase tracking-wider text-primary">
            AI Executive Summary
          </p>
          <p className="text-sm leading-relaxed text-foreground/90">
            {insights.executive_summary}
          </p>
        </div>
      )}

      {/* Charts */}
      {loading || !charts ? (
        <div className="mt-6 grid gap-4 lg:grid-cols-2">
          {Array.from({ length: 4 }).map((_, i) => (
            <SkeletonChart key={i} />
          ))}
        </div>
      ) : (
        <div className="mt-6 grid gap-4 lg:grid-cols-2">
          <ChartContainer title="Crime Trends Over Time" description={charts.time_grain === "year" ? "Yearly crime volume" : "Monthly incident volume"} exportName="crime_trends">
            <ResponsiveContainer width="100%" height={260}>
              <AreaChart data={charts.trend}>
                <defs>
                  <linearGradient id="g1" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#3B82F6" stopOpacity={0.5} />
                    <stop offset="100%" stopColor="#3B82F6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke={GRID} vertical={false} />
                <XAxis dataKey="date" {...AXIS} tickLine={false} />
                <YAxis {...AXIS} tickLine={false} axisLine={false} />
                <Tooltip content={<DarkTooltip />} />
                <Area type="monotone" dataKey="count" name="Incidents" stroke="#3B82F6" strokeWidth={2} fill="url(#g1)" />
              </AreaChart>
            </ResponsiveContainer>
          </ChartContainer>

          <ChartContainer title="Crimes by Type" description="Top offense categories" exportName="crimes_by_type">
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={charts.by_type} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={GRID} horizontal={false} />
                <XAxis type="number" {...AXIS} tickLine={false} axisLine={false} />
                <YAxis type="category" dataKey="type" {...AXIS} width={110} tickLine={false} axisLine={false} />
                <Tooltip content={<DarkTooltip />} cursor={{ fill: "#33415533" }} />
                <Bar dataKey="count" name="Incidents" radius={[0, 4, 4, 0]}>
                  {charts.by_type.map((_, i) => (
                    <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </ChartContainer>

          {charts.time_grain === "year" ? (
            <>
              {/* Year-aggregated data (e.g. NCRB): show district & crime-share
                  breakdowns instead of the time-of-day charts, which don't apply. */}
              <ChartContainer title="Crimes by District" description="Top districts by volume" exportName="crimes_by_district">
                <ResponsiveContainer width="100%" height={260}>
                  <BarChart data={charts.by_area ?? []} layout="vertical" margin={{ left: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke={GRID} horizontal={false} />
                    <XAxis type="number" {...AXIS} tickLine={false} axisLine={false} />
                    <YAxis type="category" dataKey="area" {...AXIS} width={110} tickLine={false} axisLine={false} />
                    <Tooltip content={<DarkTooltip />} cursor={{ fill: "#33415533" }} />
                    <Bar dataKey="count" name="Crimes" radius={[0, 4, 4, 0]}>
                      {(charts.by_area ?? []).map((_, i) => (
                        <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </ChartContainer>

              <ChartContainer title="Crime Type Share" description="Composition of total crimes" exportName="crime_type_share">
                <ResponsiveContainer width="100%" height={260}>
                  <PieChart>
                    <Pie data={charts.by_type.slice(0, 8)} dataKey="count" nameKey="type" cx="50%" cy="50%" innerRadius={55} outerRadius={95} paddingAngle={3}>
                      {charts.by_type.slice(0, 8).map((_, i) => (
                        <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} stroke="#0F172A" strokeWidth={2} />
                      ))}
                    </Pie>
                    <Tooltip content={<DarkTooltip />} />
                  </PieChart>
                </ResponsiveContainer>
              </ChartContainer>
            </>
          ) : (
            <>
          <ChartContainer title="Crimes by Day of Week" exportName="crimes_by_day">
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={charts.by_day}>
                <CartesianGrid strokeDasharray="3 3" stroke={GRID} vertical={false} />
                <XAxis dataKey="day" {...AXIS} tickLine={false} axisLine={false} />
                <YAxis {...AXIS} tickLine={false} axisLine={false} />
                <Tooltip content={<DarkTooltip />} cursor={{ fill: "#33415533" }} />
                <Bar dataKey="count" name="Incidents" fill="#06B6D4" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </ChartContainer>

          <ChartContainer title="Crimes by Hour" description="24-hour distribution" exportName="crimes_by_hour">
            <ResponsiveContainer width="100%" height={260}>
              <AreaChart data={charts.by_hour}>
                <defs>
                  <linearGradient id="g2" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#F59E0B" stopOpacity={0.5} />
                    <stop offset="100%" stopColor="#F59E0B" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke={GRID} vertical={false} />
                <XAxis dataKey="hour" {...AXIS} tickLine={false} interval={2} />
                <YAxis {...AXIS} tickLine={false} axisLine={false} />
                <Tooltip content={<DarkTooltip />} />
                <Area type="monotone" dataKey="count" name="Incidents" stroke="#F59E0B" strokeWidth={2} fill="url(#g2)" />
              </AreaChart>
            </ResponsiveContainer>
          </ChartContainer>

          <ChartContainer title="Monthly Distribution" exportName="monthly_distribution">
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={charts.by_month}>
                <CartesianGrid strokeDasharray="3 3" stroke={GRID} vertical={false} />
                <XAxis dataKey="month" {...AXIS} tickLine={false} axisLine={false} />
                <YAxis {...AXIS} tickLine={false} axisLine={false} />
                <Tooltip content={<DarkTooltip />} />
                <Line type="monotone" dataKey="count" name="Incidents" stroke="#8B5CF6" strokeWidth={2.5} dot={{ r: 3, fill: "#8B5CF6" }} />
              </LineChart>
            </ResponsiveContainer>
          </ChartContainer>

          <ChartContainer title="Seasonal Distribution" exportName="seasonal_distribution">
            <ResponsiveContainer width="100%" height={260}>
              <PieChart>
                <Pie
                  data={charts.by_season}
                  dataKey="count"
                  nameKey="season"
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={95}
                  paddingAngle={3}
                >
                  {charts.by_season.map((_, i) => (
                    <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} stroke="#0F172A" strokeWidth={2} />
                  ))}
                </Pie>
                <Tooltip content={<DarkTooltip />} />
              </PieChart>
            </ResponsiveContainer>
            <div className="mt-2 flex flex-wrap justify-center gap-3">
              {charts.by_season.map((s, i) => (
                <span key={s.season} className="flex items-center gap-1.5 text-xs text-muted">
                  <span className="h-2.5 w-2.5 rounded-full" style={{ background: CHART_COLORS[i % CHART_COLORS.length] }} />
                  {s.season}
                </span>
              ))}
            </div>
          </ChartContainer>
            </>
          )}
        </div>
      )}
    </>
  );
}
