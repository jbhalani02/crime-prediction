"use client";

import { LucideIcon, ArrowUp, ArrowDown, Minus } from "lucide-react";
import { motion } from "framer-motion";
import { cn } from "@/lib/utils";

interface StatCardProps {
  label: string;
  value: string | number;
  icon: LucideIcon;
  accent?: string; // hex
  sub?: string;
  trend?: number; // percentage, optional
  index?: number;
}

export function StatCard({
  label, value, icon: Icon, accent = "#3B82F6", sub, trend, index = 0,
}: StatCardProps) {
  const TrendIcon = trend === undefined ? Minus : trend > 0 ? ArrowUp : trend < 0 ? ArrowDown : Minus;
  const trendColor =
    trend === undefined ? "#94A3B8" : trend > 0 ? "#EF4444" : trend < 0 ? "#10B981" : "#94A3B8";

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, delay: index * 0.05 }}
      className="stat-card"
    >
      <div className="flex items-start justify-between">
        <div
          className="flex h-10 w-10 items-center justify-center rounded-lg"
          style={{ backgroundColor: `${accent}1f`, color: accent }}
        >
          <Icon className="h-5 w-5" />
        </div>
        {trend !== undefined && (
          <span
            className="flex items-center gap-0.5 text-xs font-medium"
            style={{ color: trendColor }}
          >
            <TrendIcon className="h-3 w-3" />
            {Math.abs(trend).toFixed(1)}%
          </span>
        )}
      </div>
      <p className="mt-4 text-2xl font-bold tabular-nums">{value}</p>
      <p className="mt-0.5 text-xs font-medium text-muted">{label}</p>
      {sub && <p className={cn("mt-2 text-[11px] text-muted/80")}>{sub}</p>}
    </motion.div>
  );
}
