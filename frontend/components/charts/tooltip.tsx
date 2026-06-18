"use client";

// Custom Recharts tooltip.
export function DarkTooltip({ active, payload, label }: any) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border border-border bg-[#0B1220] px-3 py-2 shadow-glow">
      {label !== undefined && (
        <p className="mb-1 text-xs font-medium text-foreground">{label}</p>
      )}
      {payload.map((p: any, i: number) => (
        <div key={i} className="flex items-center gap-2 text-xs">
          <span
            className="h-2 w-2 rounded-full"
            style={{ backgroundColor: p.color || p.fill }}
          />
          <span className="text-muted">{p.name}:</span>
          <span className="font-semibold text-foreground tabular-nums">
            {typeof p.value === "number" ? p.value.toLocaleString() : p.value}
          </span>
        </div>
      ))}
    </div>
  );
}
