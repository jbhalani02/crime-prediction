"use client";

import { useEffect } from "react";
import { Database } from "lucide-react";
import useSWRLikeDatasets from "@/hooks/use-datasets";
import { useAppStore } from "@/lib/store";
import { Select } from "@/components/ui/select";

// Switches the active dataset.
export function DatasetSelector() {
  const { datasets, loading } = useSWRLikeDatasets();
  const { activeDataset, setActiveDataset } = useAppStore();

  useEffect(() => {
    if (!activeDataset && datasets.length > 0) {
      setActiveDataset(datasets[0].id);
    }
  }, [datasets, activeDataset, setActiveDataset]);

  if (loading) {
    return <div className="skeleton h-9 w-44" />;
  }

  if (datasets.length === 0) {
    return (
      <div className="flex items-center gap-2 rounded-lg border border-border bg-surface-2 px-3 py-2 text-xs text-muted">
        <Database className="h-4 w-4" />
        No dataset loaded
      </div>
    );
  }

  return (
    <div className="flex items-center gap-2">
      <Database className="h-4 w-4 text-muted" />
      <Select
        value={activeDataset ?? ""}
        onChange={(e) => setActiveDataset(e.target.value)}
        options={datasets.map((d) => ({
          value: d.id,
          label: `${d.name} (${d.row_count.toLocaleString()})`,
        }))}
        className="w-56"
      />
    </div>
  );
}
