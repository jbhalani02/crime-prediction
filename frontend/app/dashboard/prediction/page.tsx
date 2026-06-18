"use client";

import { useEffect, useState, useCallback } from "react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, ResponsiveContainer, Tooltip, Cell,
} from "recharts";
import { Brain, Cpu, Play, Target, Sparkles, Trophy } from "lucide-react";
import { toast } from "sonner";
import { predictionApi, apiError } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { PageHeader } from "@/components/page-header";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Select } from "@/components/ui/select";
import { EmptyState } from "@/components/ui/empty-state";
import { LoadingOverlay } from "@/components/ui/spinner";
import { ChartContainer } from "@/components/charts/chart-container";
import { DarkTooltip } from "@/components/charts/tooltip";
import { CHART_COLORS } from "@/lib/utils";
import type { ClassifierResult } from "@/types";

const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

export default function PredictionPage() {
  const { activeDataset, hydrated } = useAppStore();
  const [training, setTraining] = useState(false);
  const [rf, setRf] = useState<ClassifierResult | null>(null);
  const [xgb, setXgb] = useState<ClassifierResult | null>(null);
  const [winner, setWinner] = useState<string>("");
  const [selected, setSelected] = useState<string>("");
  const [hour, setHour] = useState(22);
  const [dow, setDow] = useState(5);
  const [prediction, setPrediction] = useState<any>(null);
  const [predicting, setPredicting] = useState(false);

  const train = useCallback(async (force = false) => {
    if (!activeDataset) return;
    setTraining(true);
    setPrediction(null);
    try {
      const res = await predictionApi.compare(activeDataset, force);
      setRf(res.random_forest);
      setXgb(res.xgboost);
      setWinner(res.winner);
      setSelected(res.winner);  // start by showing the best model; user can switch
      if (force) toast.success("Models retrained & compared");
    } catch (e) {
      toast.error(apiError(e, "Training failed"));
    } finally {
      setTraining(false);
    }
  }, [activeDataset]);

  useEffect(() => {
    if (hydrated && activeDataset) train(false);
  }, [hydrated, activeDataset, train]);

  async function predict() {
    if (!activeDataset) return;
    setPredicting(true);
    try {
      const res = await predictionApi.predict({
        dataset_id: activeDataset, hour, day_of_week: dow, algorithm: selected,
      });
      setPrediction(res);
    } catch (e) {
      toast.error(apiError(e, "Prediction failed"));
    } finally {
      setPredicting(false);
    }
  }

  if (hydrated && !activeDataset) {
    return (
      <>
        <PageHeader title="Crime Type Prediction" />
        <EmptyState icon={Brain} title="No dataset selected" description="Upload a labelled dataset to train crime-type classifiers." />
      </>
    );
  }

  // Details (explanation, feature importance, confusion matrix) follow whichever
  // model card the user has selected — defaults to the winner after training.
  const best = selected === "xgboost" ? xgb : rf;

  return (
    <>
      <PageHeader title="Crime Type Prediction" description="Random Forest vs XGBoost · explainable classification">
        <Button onClick={() => train(true)} disabled={training} variant="secondary" size="sm">
          <Cpu className="h-4 w-4" /> {training ? "Training…" : "Retrain"}
        </Button>
      </PageHeader>

      {training ? (
        <Card><LoadingOverlay label="Training Random Forest & XGBoost models…" /></Card>
      ) : !rf?.available ? (
        <EmptyState icon={Brain} title="Insufficient data" description={rf?.message || "Need at least 10 labelled rows with 2 or more crime types."} />
      ) : (
        <>
          {/* Model comparison */}
          <div className="grid gap-4 lg:grid-cols-2">
            {([["Random Forest", rf, "random_forest"], ["XGBoost", xgb, "xgboost"]] as const).map(
              ([name, model, key]) => {
                const isSelected = selected === key;
                const clickable = !!model?.available;
                return (
                <Card
                  key={key}
                  onClick={() => clickable && setSelected(key)}
                  className={`p-5 transition ${
                    isSelected ? "border-primary shadow-glow ring-1 ring-primary/40" : "border-border"
                  } ${clickable ? "cursor-pointer hover:border-primary/60" : "opacity-60"}`}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Cpu className="h-5 w-5 text-primary" />
                      <h3 className="font-semibold">{name}</h3>
                    </div>
                    <div className="flex items-center gap-1.5">
                      {winner === key && (
                        <Badge tone="success"><Trophy className="h-3 w-3" /> Best F1</Badge>
                      )}
                      {isSelected && <Badge tone="primary">Viewing</Badge>}
                    </div>
                  </div>
                  {model?.available ? (
                    <div className="mt-4 grid grid-cols-4 gap-2">
                      <Metric label="Accuracy" value={model.metrics!.accuracy} />
                      <Metric label="Precision" value={model.metrics!.precision} />
                      <Metric label="Recall" value={model.metrics!.recall} />
                      <Metric label="F1" value={model.metrics!.f1} />
                    </div>
                  ) : (
                    <p className="mt-4 text-sm text-muted">
                      {model?.message || "XGBoost not installed — using Random Forest."}
                    </p>
                  )}
                </Card>
              );
              }
            )}
          </div>

          {/* Explanation */}
          {best?.explanation && (
            <div className="mt-4 flex gap-3 rounded-xl border border-primary/20 bg-primary/5 p-4">
              <Sparkles className="h-5 w-5 shrink-0 text-primary" />
              <p className="text-sm text-foreground/85">{best.explanation}</p>
            </div>
          )}

          <div className="mt-4 grid gap-4 lg:grid-cols-2">
            {/* Feature importance */}
            <ChartContainer title="Feature Importance" description={`What drives the ${best?.algorithm?.replace("_", " ") ?? ""} prediction`} exportName="feature_importance">
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={best?.feature_importance} layout="vertical" margin={{ left: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" horizontal={false} />
                  <XAxis type="number" stroke="#475569" fontSize={11} tickLine={false} axisLine={false} />
                  <YAxis type="category" dataKey="feature" stroke="#475569" fontSize={11} width={80} tickLine={false} axisLine={false} />
                  <Tooltip content={<DarkTooltip />} cursor={{ fill: "#33415533" }} />
                  <Bar dataKey="importance" radius={[0, 4, 4, 0]}>
                    {best?.feature_importance?.map((_, i) => (
                      <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </ChartContainer>

            {/* Live predictor */}
            <Card className="p-5">
              <p className="mb-1 flex items-center gap-2 text-sm font-semibold">
                <Target className="h-4 w-4 text-primary" /> Live Crime-Type Predictor
              </p>
              {best?.granularity === "year" ? (
                <div className="mt-3 rounded-lg border border-amber-500/30 bg-amber-500/5 p-4 text-sm text-foreground/85">
                  <p className="font-medium text-amber-500">Time-of-day prediction unavailable</p>
                  <p className="mt-1 text-xs text-muted">
                    This dataset is aggregated by year, so it has no time-of-day or
                    day-of-week detail to predict from. The model comparison and feature
                    importance above still apply. To predict by hour and day, upload an
                    incident-level dataset (one row per crime with a full timestamp).
                  </p>
                </div>
              ) : (
              <>
              <p className="mb-4 text-xs text-muted">
                Choose a time & day to predict the most likely offense.
              </p>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs text-muted">Hour of day</label>
                  <Select
                    value={String(hour)}
                    onChange={(e) => setHour(Number(e.target.value))}
                    options={Array.from({ length: 24 }).map((_, i) => ({
                      value: String(i), label: `${String(i).padStart(2, "0")}:00`,
                    }))}
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs text-muted">Day of week</label>
                  <Select
                    value={String(dow)}
                    onChange={(e) => setDow(Number(e.target.value))}
                    options={DAYS.map((d, i) => ({ value: String(i), label: d }))}
                  />
                </div>
              </div>
              <Button onClick={predict} disabled={predicting} className="mt-4 w-full">
                <Play className="h-4 w-4" /> {predicting ? "Predicting…" : "Predict"}
              </Button>

              {prediction && (
                <div className="mt-4 animate-fade-in rounded-lg border border-primary/30 bg-primary/5 p-4">
                  <div className="flex items-center justify-between">
                    <p className="text-xs text-muted">Most likely offense</p>
                    {prediction.model_used && (
                      <Badge tone="muted" className="capitalize">
                        {prediction.model_used.replace("_", " ")}
                      </Badge>
                    )}
                  </div>
                  <p className="mt-0.5 text-xl font-bold text-primary">{prediction.predicted_crime}</p>
                  <p className="text-xs text-muted">{(prediction.confidence * 100).toFixed(1)}% confidence</p>
                  <div className="mt-3 space-y-1.5">
                    {prediction.ranked.slice(0, 4).map((r: any) => (
                      <div key={r.crime_type}>
                        <div className="flex justify-between text-xs">
                          <span>{r.crime_type}</span>
                          <span className="text-muted">{(r.probability * 100).toFixed(1)}%</span>
                        </div>
                        <div className="mt-0.5 h-1.5 overflow-hidden rounded-full bg-surface-2">
                          <div className="h-full rounded-full bg-primary" style={{ width: `${r.probability * 100}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              </>
              )}
            </Card>
          </div>

          {/* Confusion matrix */}
          {best?.confusion_matrix && (
            <Card className="mt-4 p-5">
              <p className="mb-3 text-sm font-semibold">Confusion Matrix · {best.algorithm}</p>
              <ConfusionMatrix data={best.confusion_matrix} />
            </Card>
          )}
        </>
      )}
    </>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  const pct = (value * 100).toFixed(1);
  const color = value >= 0.7 ? "#10B981" : value >= 0.4 ? "#F59E0B" : "#EF4444";
  return (
    <div className="rounded-lg bg-surface-2 p-3 text-center">
      <p className="text-lg font-bold tabular-nums" style={{ color }}>{pct}%</p>
      <p className="text-[10px] text-muted">{label}</p>
    </div>
  );
}

function ConfusionMatrix({ data }: { data: { labels: string[]; matrix: number[][] } }) {
  const max = Math.max(1, ...data.matrix.flat());
  return (
    <div className="overflow-x-auto">
      <table className="text-[10px]">
        <thead>
          <tr>
            <th className="p-1 text-muted">actual ↓ / pred →</th>
            {data.labels.map((l) => (
              <th key={l} className="max-w-[60px] truncate p-1 text-muted" title={l}>{l}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.matrix.map((row, i) => (
            <tr key={i}>
              <td className="max-w-[100px] truncate p-1 text-muted" title={data.labels[i]}>{data.labels[i]}</td>
              {row.map((v, j) => {
                const intensity = v / max;
                return (
                  <td
                    key={j}
                    className="p-1 text-center font-medium"
                    style={{
                      backgroundColor: i === j ? `rgba(16,185,129,${0.15 + intensity * 0.6})` : `rgba(59,130,246,${intensity * 0.5})`,
                      color: intensity > 0.5 ? "#fff" : "#94A3B8",
                    }}
                  >
                    {v}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
