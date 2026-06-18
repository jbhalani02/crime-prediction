import * as React from "react";
import { cn } from "@/lib/utils";

interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  color?: string;
  tone?: "primary" | "success" | "warning" | "danger" | "muted";
}

const TONES: Record<string, string> = {
  primary: "bg-primary/15 text-primary border-primary/30",
  success: "bg-success/15 text-success border-success/30",
  warning: "bg-warning/15 text-warning border-warning/30",
  danger: "bg-danger/15 text-danger border-danger/30",
  muted: "bg-surface-2 text-muted border-border",
};

export function Badge({ className, tone = "muted", color, style, children, ...props }: BadgeProps) {
  const custom = color
    ? { backgroundColor: `${color}22`, color, borderColor: `${color}55`, ...style }
    : style;
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        !color && TONES[tone],
        className
      )}
      style={custom}
      {...props}
    >
      {children}
    </span>
  );
}
