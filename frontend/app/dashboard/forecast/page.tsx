"use client";

import { useEffect, useState, useCallback, useMemo } from "react";
import {
  ComposedChart, Area, Line, XAxis, YAxis, CartesianGrid, ResponsiveContainer,
  Tooltip, Legend,
} from "recharts";
import { TrendingUp, TrendingDown, Minus, CalendarRange } from "lucide-react";
import { toast } from "sonner";
import { forecastApi, apiError } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { PageHeader } from "@/components/page-header";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/ui/empty-state";
import { SkeletonChart } from "@/components/ui/skeleton";
import { ChartContainer } from "@/components/charts/chart-container";
import { DarkTooltip } from "@/components/charts/tooltip";
import type { ForecastResult } from "@/types";

const HORIZONS = [
  { value: 7, label: "Next 7 days" },
  { value: 30, label: "Next 30 days" },
  { value: 90, label: "Next 90 days" },
];

export default function ForecastPage() {
  const { activeDataset, hydrated } = useAppStore();
  const [horizon, setHorizon] = useState(30);
  const [engine, setEngine] = useState<"auto" | "lstm">("auto");
  const [loading, setLoading] = useState(true);
  const [result, setResult] = useState<ForecastResult | null>(null);

  const load = useCallback(async () => {
    if (!activeDataset) return;
    setLoading(true);
    try {
      const res = await forecastApi.run(activeDataset, horizon, engine);
      setResult(res);
    } catch (e) {
      toast.error(apiError(e, "Forecast failed"));
    } finally {
      setLoading(false);
    }
  }, [activeDataset, horizon, engine]);

  useEffect(() => {
    if (hydrated && activeDataset) load();
    else if (hydrated) setLoading(false);
  }, [hydrated, activeDataset, load]);

  // Merge history (tail) + forecast into a single series for the chart.
  const chartData = useMemo(() => {
    if (!result?.available) return [];
    const hist = (result.history || []).slice(-60).map((h) => ({
      date: h.date, actual: h.actual,
    }));
    const fc = (result.forecast || []).map((f) => ({
      date: f.date, predicted: f.predicted, range: [f.lower, f.upper],
    }));
    return [...hist, ...fc];
  }, [result]);

  if (hydrated && !activeDataset) {
    return (
      <>
        <PageHeader title="Crime Forecasting" />
        <EmptyState icon={CalendarRange} title="No dataset selected" description="Upload a dataset with dates to forecast future crime volume." />
      </>
    );
  }

  const dir = result?.trend_direction;
  const TrendIcon = dir === "increase" ? TrendingUp : dir === "decrease" ? TrendingDown : Minus;
  const trendTone = dir === "increase" ? "danger" : dir === "decrease" ? "success" : "muted";

  // The backend forecasts years for year-aggregated data (e.g. NCRB) and days
  // for incident-level data. Adapt all labels so they match what's predicted.
  const isYearly = result?.granularity === "year";
  const period = isYearly ? "year" : "day";

  return (
    <>
      <PageHeader title="Future Crime Forecasting" description="Time-series projection with confidence intervals">
        <div className="flex flex-wrap items-center gap-2">
          {/* Forecasting engine: Auto picks the best statistical model; LSTM is
              the deep-learning model. */}
          <div className="flex gap-1.5 rounded-lg border border-border bg-surface p-1">
            {(["auto", "lstm"] as const).map((e) => (
              <button
                key={e}
                onClick={() => setEngine(e)}
                title={e === "lstm" ? "Deep-learning neural network (PyTorch)" : "Auto-selects the most accurate statistical model"}
                className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                  engine === e ? "bg-primary text-white" : "text-muted hover:text-foreground"
                }`}
              >
                {e === "auto" ? "Auto" : "LSTM"}
              </button>
            ))}
          </div>
          {isYearly ? (
            <Badge tone="muted" className="px-3 py-1.5">
              Yearly data · next {result?.horizon} years
            </Badge>
          ) : (
            <div className="flex gap-1.5 rounded-lg border border-border bg-surface p-1">
              {HORIZONS.map((h) => (
                <button
                  key={h.value}
                  onClick={() => setHorizon(h.value)}
                  className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                    horizon === h.value ? "bg-primary text-white" : "text-muted hover:text-foreground"
                  }`}
                >
                  {h.label}
                </button>
              ))}
            </div>
          )}
        </div>
      </PageHeader>

      {loading ? (
        <SkeletonChart className="h-[440px]" />
      ) : !result?.available ? (
        <EmptyState icon={CalendarRange} title="Forecast unavailable" description={result?.message || "Insufficient historical data."} />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <Stat label={`Recent ${period}ly avg`} value={result.recent_daily_avg!} unit={`incidents / ${period}`} />
            <Stat label={`Forecast ${period}ly avg`} value={result.forecast_daily_avg!} unit={`incidents / ${period}`} />
            <Card className="p-5">
              <p className="text-xs text-muted">Expected change</p>
              <p className="mt-1 flex items-center gap-1.5 text-2xl font-bold">
                <TrendIcon className="h-5 w-5" />
                {result.expected_change_pct! > 0 ? "+" : ""}{result.expected_change_pct}%
              </p>
              <Badge tone={trendTone as any} className="mt-2 capitalize">{result.trend_direction}</Badge>
            </Card>
            <Card className="p-5">
              <p className="text-xs text-muted">Model accuracy</p>
              <p className="mt-1 text-2xl font-bold tabular-nums">
                {result.accuracy ? `${result.accuracy.accuracy}%` : "—"}
              </p>
              <p className="mt-2 text-[11px] text-muted">
                {result.engine === "lstm" ? "LSTM (deep learning)" : <span className="capitalize">{result.engine}</span>}
                {result.accuracy
                  ? ` · ±${result.accuracy.mae.toLocaleString()} avg error`
                  : ` · ${isYearly ? `${result.horizon}-year` : `${horizon}-day`} · 85% CI`}
              </p>
            </Card>
          </div>

          <div className="mt-4">
            <ChartContainer title="Crime Volume Forecast" description="Historical actuals + projected incidents with confidence band" exportName="crime_forecast">
              <ResponsiveContainer width="100%" height={360}>
                <ComposedChart data={chartData}>
                  <defs>
                    <linearGradient id="band" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#3B82F6" stopOpacity={0.25} />
                      <stop offset="100%" stopColor="#3B82F6" stopOpacity={0.05} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" vertical={false} />
                  <XAxis dataKey="date" stroke="#475569" fontSize={10} tickLine={false} minTickGap={40} />
                  <YAxis stroke="#475569" fontSize={11} tickLine={false} axisLine={false} />
                  <Tooltip content={<DarkTooltip />} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Area type="monotone" dataKey="range" name="Confidence band" stroke="none" fill="url(#band)" />
                  <Line type="monotone" dataKey="actual" name="Actual" stroke="#94A3B8" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="predicted" name="Forecast" stroke="#3B82F6" strokeWidth={2.5} strokeDasharray="5 4" dot={false} />
                </ComposedChart>
              </ResponsiveContainer>
            </ChartContainer>
          </div>

          <div className="mt-4 flex gap-3 rounded-xl border border-primary/20 bg-primary/5 p-4">
            <TrendingUp className="h-5 w-5 shrink-0 text-primary" />
            <div>
              <p className="text-sm font-semibold text-primary">Forecast Interpretation</p>
              <p className="mt-1 text-sm text-foreground/85">{result.explanation}</p>
            </div>
          </div>
        </>
      )}
    </>
  );
}

function Stat({ label, value, unit }: { label: string; value: number; unit: string }) {
  return (
    <Card className="p-5">
      <p className="text-xs text-muted">{label}</p>
      <p className="mt-1 text-2xl font-bold tabular-nums">{value.toLocaleString()}</p>
      <p className="mt-2 text-[11px] text-muted">{unit}</p>
    </Card>
  );
}
