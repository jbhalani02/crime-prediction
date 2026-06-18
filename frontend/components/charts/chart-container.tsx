"use client";

import { useRef, useState } from "react";
import { toPng } from "html-to-image";
import { Download, Loader2 } from "lucide-react";
import { Card } from "@/components/ui/card";

interface ChartContainerProps {
  title: string;
  description?: string;
  children: React.ReactNode;
  actions?: React.ReactNode;
  exportName?: string;
}

// Chart wrapper with a header and an export-as-PNG button.
export function ChartContainer({
  title, description, children, actions, exportName = "chart",
}: ChartContainerProps) {
  const ref = useRef<HTMLDivElement>(null);
  const [exporting, setExporting] = useState(false);

  async function handleExport() {
    if (!ref.current) return;
    setExporting(true);
    try {
      const dataUrl = await toPng(ref.current, {
        backgroundColor: "#1E293B",
        pixelRatio: 2,
      });
      const a = document.createElement("a");
      a.download = `${exportName}.png`;
      a.href = dataUrl;
      a.click();
    } finally {
      setExporting(false);
    }
  }

  return (
    <Card className="p-0">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border px-5 py-3.5">
        <div>
          <h3 className="text-sm font-semibold">{title}</h3>
          {description && <p className="text-xs text-muted">{description}</p>}
        </div>
        <div className="flex items-center gap-2">
          {actions}
          <button
            onClick={handleExport}
            disabled={exporting}
            className="flex items-center gap-1.5 rounded-md border border-border px-2.5 py-1.5 text-xs text-muted transition-colors hover:border-primary/50 hover:text-foreground"
            title="Export as image"
          >
            {exporting ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Download className="h-3.5 w-3.5" />
            )}
            Export
          </button>
        </div>
      </div>
      <div ref={ref} className="bg-surface p-5">
        {children}
      </div>
    </Card>
  );
}
