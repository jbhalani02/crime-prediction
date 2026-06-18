"use client";

import { useCallback, useEffect, useState } from "react";
import { datasetApi } from "@/lib/api";
import type { DatasetSummary } from "@/types";

export default function useDatasets() {
  const [datasets, setDatasets] = useState<DatasetSummary[]>([]);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    try {
      const data = await datasetApi.list();
      setDatasets(data);
    } catch {
      setDatasets([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return { datasets, loading, refresh };
}
