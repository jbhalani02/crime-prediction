import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatNumber(n: number | undefined | null): string {
  if (n === undefined || n === null || isNaN(n)) return "—";
  return new Intl.NumberFormat("en-US").format(Math.round(n));
}

export function formatPct(n: number | undefined | null, withSign = false): string {
  if (n === undefined || n === null || isNaN(n)) return "—";
  const sign = withSign && n > 0 ? "+" : "";
  return `${sign}${n.toFixed(1)}%`;
}

export const RISK_COLORS: Record<string, string> = {
  Low: "#10B981",
  Medium: "#F59E0B",
  High: "#F97316",
  Critical: "#EF4444",
};

export const PRIORITY_COLORS: Record<string, string> = {
  Low: "#94A3B8",
  Medium: "#F59E0B",
  High: "#F97316",
  Critical: "#EF4444",
};

// Chart palette for the dark theme.
export const CHART_COLORS = [
  "#3B82F6", "#06B6D4", "#8B5CF6", "#EC4899", "#F59E0B",
  "#10B981", "#EF4444", "#F97316", "#14B8A6", "#A855F7",
  "#84CC16", "#0EA5E9",
];
