"use client";

import { useEffect, useState, useCallback } from "react";
import {
  FileText, Download, Loader2, FileCheck2, Shield, BarChart3,
  Crosshair, TrendingUp, ListChecks,
} from "lucide-react";
import { toast } from "sonner";
import { analyticsApi, reportApi, apiError } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { PageHeader } from "@/components/page-header";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/ui/empty-state";
import { SkeletonCard } from "@/components/ui/skeleton";
import type { Insights } from "@/types";

const SECTIONS = [
  { icon: FileCheck2, title: "Executive Summary", desc: "Plain-language overview of key findings" },
  { icon: BarChart3, title: "Key Statistics", desc: "Headline metrics & temporal patterns" },
  { icon: Crosshair, title: "Hotspot Analysis", desc: "DBSCAN cluster breakdown with severity" },
  { icon: Shield, title: "Risk Assessment", desc: "Area-level risk scores & factors" },
  { icon: TrendingUp, title: "30-Day Forecast", desc: "Projected volume & trend interpretation" },
  { icon: ListChecks, title: "Patrol Recommendations", desc: "Prioritized, explained deployment guidance" },
];

export default function ReportsPage() {
  const { activeDataset, hydrated, user } = useAppStore();
  const [loading, setLoading] = useState(true);
  const [ins, setIns] = useState<Insights | null>(null);
  const [downloading, setDownloading] = useState(false);

  const load = useCallback(async () => {
    if (!activeDataset) return;
    setLoading(true);
    try {
      const res = await analyticsApi.insights(activeDataset);
      setIns(res.insights);
    } catch (e) {
      toast.error(apiError(e, "Failed to load report data"));
    } finally {
      setLoading(false);
    }
  }, [activeDataset]);

  useEffect(() => {
    if (hydrated && activeDataset) load();
    else if (hydrated) setLoading(false);
  }, [hydrated, activeDataset, load]);

  async function download() {
    if (!activeDataset) return;
    setDownloading(true);
    try {
      await reportApi.download(activeDataset);
      toast.success("Report downloaded");
    } catch (e) {
      toast.error(apiError(e, "Report generation failed"));
    } finally {
      setDownloading(false);
    }
  }

  if (hydrated && !activeDataset) {
    return (
      <>
        <PageHeader title="Analytics Reports" />
        <EmptyState icon={FileText} title="No dataset selected" description="Upload a dataset to generate a professional intelligence report." />
      </>
    );
  }

  return (
    <>
      <PageHeader title="Analytics Reports" description="Generate a presentation-grade PDF intelligence briefing">
        <Button onClick={download} disabled={downloading || !activeDataset}>
          {downloading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
          Download PDF
        </Button>
      </PageHeader>

      <div className="grid gap-4 lg:grid-cols-3">
        {/* Report cover preview */}
        <Card className="lg:col-span-1 p-0 overflow-hidden">
          <div className="grid-bg flex flex-col justify-between bg-[#0B1220] p-6" style={{ minHeight: 380 }}>
            <div className="flex items-center gap-2">
              <Shield className="h-7 w-7 text-primary" />
              <span className="text-sm font-semibold">CRIME INTELLIGENCE</span>
            </div>
            <div>
              <p className="text-xs uppercase tracking-widest text-muted">Confidential Briefing</p>
              <h2 className="mt-2 text-2xl font-bold leading-tight">Crime Intelligence Report</h2>
              <p className="mt-3 text-sm text-muted">
                {loading ? "Loading…" : `${ins?.total_crimes?.toLocaleString() ?? 0} incidents analyzed`}
              </p>
            </div>
            <div className="text-xs text-muted">
              <p>Prepared by: {user?.full_name}</p>
              <p>{new Date().toLocaleDateString("en-US", { day: "numeric", month: "long", year: "numeric" })}</p>
            </div>
          </div>
        </Card>

        {/* Sections */}
        <div className="lg:col-span-2">
          {loading ? (
            <div className="grid gap-3 sm:grid-cols-2">
              {Array.from({ length: 6 }).map((_, i) => <SkeletonCard key={i} />)}
            </div>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2">
              {SECTIONS.map((s, i) => {
                const Icon = s.icon;
                return (
                  <Card key={i} className="flex items-start gap-3 p-4">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary/15 text-primary">
                      <Icon className="h-4.5 w-4.5" />
                    </div>
                    <div>
                      <p className="text-sm font-medium">{s.title}</p>
                      <p className="text-xs text-muted">{s.desc}</p>
                    </div>
                  </Card>
                );
              })}
            </div>
          )}

          {ins && (
            <Card className="mt-3 p-5">
              <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-muted">Summary Preview</p>
              <p className="text-sm leading-relaxed text-foreground/85">{ins.executive_summary}</p>
              <div className="mt-4 flex flex-wrap gap-2">
                <Badge tone="primary">{ins.total_crimes.toLocaleString()} incidents</Badge>
                <Badge tone="warning">Top: {ins.most_common_crime}</Badge>
                <Badge tone="danger">Hotspot: {ins.most_dangerous_area}</Badge>
              </div>
            </Card>
          )}
        </div>
      </div>
    </>
  );
}
