"use client";

import { useCallback, useState } from "react";
import { useRouter } from "next/navigation";
import {
  UploadCloud, FileSpreadsheet, CheckCircle2, AlertTriangle, Trash2,
  Loader2, Database, TableProperties, Sparkles,
} from "lucide-react";
import { toast } from "sonner";
import { datasetApi, apiError } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import useDatasets from "@/hooks/use-datasets";
import { PageHeader } from "@/components/page-header";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { formatNumber } from "@/lib/utils";
import type { PreprocessReport } from "@/types";

function QualityRing({ score }: { score: number }) {
  const color = score >= 80 ? "#10B981" : score >= 60 ? "#F59E0B" : "#EF4444";
  const r = 34;
  const c = 2 * Math.PI * r;
  return (
    <div className="relative h-24 w-24">
      <svg className="h-24 w-24 -rotate-90">
        <circle cx="48" cy="48" r={r} stroke="#334155" strokeWidth="7" fill="none" />
        <circle
          cx="48" cy="48" r={r} stroke={color} strokeWidth="7" fill="none"
          strokeLinecap="round" strokeDasharray={c}
          strokeDashoffset={c - (score / 100) * c}
          style={{ transition: "stroke-dashoffset 1s ease" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-xl font-bold" style={{ color }}>{score}</span>
        <span className="text-[9px] text-muted">QUALITY</span>
      </div>
    </div>
  );
}

export default function UploadPage() {
  const router = useRouter();
  const { setActiveDataset } = useAppStore();
  const { datasets, refresh } = useDatasets();
  const [dragOver, setDragOver] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [appendingId, setAppendingId] = useState<string | null>(null);
  const [report, setReport] = useState<PreprocessReport | null>(null);

  const handleFile = useCallback(
    async (file: File) => {
      const valid = /\.(csv|xlsx|xls|txt)$/i.test(file.name);
      if (!valid) {
        toast.error("Please upload a CSV or Excel file.");
        return;
      }
      setUploading(true);
      setReport(null);
      try {
        const res = await datasetApi.upload(file);
        setReport(res.report);
        setActiveDataset(res.dataset_id);
        await refresh();
        toast.success("Dataset processed successfully");
      } catch (e) {
        toast.error(apiError(e, "Upload failed"));
      } finally {
        setUploading(false);
      }
    },
    [refresh, setActiveDataset]
  );

  async function appendData(id: string, file: File) {
    if (!/\.(csv|xlsx|xls|txt)$/i.test(file.name)) {
      toast.error("Please upload a CSV or Excel file.");
      return;
    }
    setAppendingId(id);
    try {
      const res = await datasetApi.append(id, file);
      await refresh();
      const dupNote = res.duplicates_removed
        ? `, ${res.duplicates_removed} duplicate(s) skipped`
        : "";
      toast.success(
        `Added ${formatNumber(res.rows_in_file)} rows${dupNote}. Total: ${formatNumber(res.total_rows)} rows. Predictions will refresh.`
      );
    } catch (e) {
      toast.error(apiError(e, "Failed to add data"));
    } finally {
      setAppendingId(null);
    }
  }

  async function remove(id: string) {
    try {
      await datasetApi.remove(id);
      await refresh();
      toast.success("Dataset removed");
    } catch (e) {
      toast.error(apiError(e));
    }
  }

  const mappingLabels: Record<string, string> = {
    latitude: "Latitude", longitude: "Longitude", date: "Date / Time",
    year: "Year", crime_type: "Crime Type", area: "Area / District",
    count: "Crime Count",
  };

  return (
    <>
      <PageHeader
        title="Dataset Management"
        description="Upload crime data, or add new data to an existing dataset to refresh predictions."
      />

      {/* Dropzone */}
      <Card
        className={`relative flex flex-col items-center justify-center border-2 border-dashed p-10 text-center transition-colors ${
          dragOver ? "border-primary bg-primary/5" : "border-border"
        }`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
        }}
      >
        <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/15 ring-1 ring-primary/30">
          {uploading ? (
            <Loader2 className="h-7 w-7 animate-spin text-primary" />
          ) : (
            <UploadCloud className="h-7 w-7 text-primary" />
          )}
        </div>
        <h3 className="text-lg font-semibold">
          {uploading ? "Processing dataset…" : "Drop your crime dataset here"}
        </h3>
        <p className="mt-1 text-sm text-muted">
          CSV or Excel · automatic preprocessing & field mapping · up to 200k rows
        </p>
        <label className="mt-5">
          <input
            type="file"
            accept=".csv,.xlsx,.xls,.txt"
            className="hidden"
            disabled={uploading}
            onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
          />
          <span className="inline-flex cursor-pointer items-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-white transition-colors hover:bg-primary/90">
            <FileSpreadsheet className="h-4 w-4" />
            Browse files
          </span>
        </label>
      </Card>

      {/* Preprocessing report */}
      {report && (
        <div className="mt-6 grid gap-4 lg:grid-cols-3 animate-fade-in">
          <Card className="p-5">
            <div className="flex items-center gap-4">
              <QualityRing score={report.quality_score} />
              <div>
                <p className="text-sm font-semibold">Data Quality Score</p>
                <p className="mt-1 text-xs text-muted">
                  {formatNumber(report.rows_after)} clean rows ·{" "}
                  {report.columns.length} columns
                </p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  <Badge tone="danger">{report.duplicate_rows} duplicates</Badge>
                  <Badge tone="warning">
                    {Object.keys(report.missing_values).length} cols w/ gaps
                  </Badge>
                </div>
              </div>
            </div>
          </Card>

          <Card className="p-5">
            <p className="mb-3 flex items-center gap-2 text-sm font-semibold">
              <TableProperties className="h-4 w-4 text-primary" /> Detected Field Mapping
            </p>
            <div className="space-y-2">
              {Object.entries(mappingLabels).map(([key, label]) => {
                const mapped = (report.field_mapping as any)[key];
                // date/year/count are interchangeable/optional — a missing one
                // is normal (e.g. NCRB data has a year but no full date).
                const optional = ["date", "year", "count"].includes(key);
                if (!mapped && optional) {
                  return (
                    <div key={key} className="flex items-center justify-between text-xs">
                      <span className="text-muted">{label}</span>
                      <span className="text-muted">—</span>
                    </div>
                  );
                }
                return (
                  <div key={key} className="flex items-center justify-between text-xs">
                    <span className="text-muted">{label}</span>
                    {mapped ? (
                      <span className="flex items-center gap-1.5 font-medium text-success">
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        {mapped}
                      </span>
                    ) : (
                      <span className="flex items-center gap-1.5 text-danger">
                        <AlertTriangle className="h-3.5 w-3.5" /> not found
                      </span>
                    )}
                  </div>
                );
              })}
            </div>
          </Card>

          <Card className="p-5">
            <p className="mb-3 flex items-center gap-2 text-sm font-semibold">
              <Sparkles className="h-4 w-4 text-warning" /> Smart Suggestions
            </p>
            <ul className="space-y-2 text-xs text-muted">
              {report.suggestions.map((s, i) => (
                <li key={i} className="flex gap-2">
                  <span className="mt-0.5 text-primary">›</span>
                  {s}
                </li>
              ))}
              {report.warnings.map((w, i) => (
                <li key={`w${i}`} className="flex gap-2 text-warning">
                  <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  {w}
                </li>
              ))}
            </ul>
            <Button className="mt-4 w-full" size="sm" onClick={() => router.push("/dashboard")}>
              Open Dashboard
            </Button>
          </Card>
        </div>
      )}

      {/* Existing datasets */}
      <div className="mt-8">
        <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold">
          <Database className="h-4 w-4 text-muted" /> Loaded Datasets
        </h2>
        <Card className="divide-y divide-border p-0">
          {datasets.length === 0 ? (
            <p className="p-6 text-center text-sm text-muted">No datasets uploaded yet.</p>
          ) : (
            datasets.map((d) => (
              <div key={d.id} className="flex items-center justify-between p-4">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-surface-2">
                    <FileSpreadsheet className="h-5 w-5 text-primary" />
                  </div>
                  <div>
                    <p className="text-sm font-medium">{d.name}</p>
                    <p className="text-xs text-muted">
                      {formatNumber(d.row_count)} rows · {d.column_count} cols · quality{" "}
                      {d.quality_score}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <label
                    title="Add new data to this dataset and re-run predictions"
                    className={`inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-border px-3 py-1.5 text-xs font-medium text-muted transition-colors hover:border-primary/60 hover:text-foreground ${
                      appendingId === d.id ? "pointer-events-none opacity-60" : ""
                    }`}
                  >
                    <input
                      type="file"
                      accept=".csv,.xlsx,.xls,.txt"
                      className="hidden"
                      disabled={appendingId === d.id}
                      onChange={(e) => {
                        if (e.target.files?.[0]) appendData(d.id, e.target.files[0]);
                        e.target.value = "";
                      }}
                    />
                    {appendingId === d.id ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <UploadCloud className="h-3.5 w-3.5" />
                    )}
                    {appendingId === d.id ? "Adding…" : "Add data"}
                  </label>
                  <Button variant="secondary" size="sm" onClick={() => { setActiveDataset(d.id); router.push("/dashboard"); }}>
                    Use
                  </Button>
                  <button
                    onClick={() => remove(d.id)}
                    className="rounded-md p-2 text-muted hover:bg-danger/15 hover:text-danger"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))
          )}
        </Card>
      </div>
    </>
  );
}
