"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard, Upload, Map, Crosshair, Brain, TrendingUp,
  ShieldAlert, FileText, Lightbulb, Shield, X,
} from "lucide-react";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/dashboard/upload", label: "Datasets", icon: Upload },
  { href: "/dashboard/map", label: "Crime Map", icon: Map },
  { href: "/dashboard/hotspots", label: "Hotspots", icon: Crosshair },
  { href: "/dashboard/prediction", label: "Crime Prediction", icon: Brain },
  { href: "/dashboard/forecast", label: "Forecasting", icon: TrendingUp },
  { href: "/dashboard/risk", label: "Risk & Patrol", icon: ShieldAlert },
  { href: "/dashboard/insights", label: "Intelligence", icon: Lightbulb },
  { href: "/dashboard/reports", label: "Reports", icon: FileText },
];

export function Sidebar({ open, onClose }: { open: boolean; onClose: () => void }) {
  const pathname = usePathname();

  return (
    <>
      {open && (
        <div
          className="fixed inset-0 z-30 bg-black/60 backdrop-blur-sm lg:hidden"
          onClick={onClose}
        />
      )}
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-border bg-[#0B1220] transition-transform duration-300 lg:translate-x-0",
          open ? "translate-x-0" : "-translate-x-full"
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-border px-5">
          <Link href="/dashboard" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary/20 ring-1 ring-primary/40">
              <Shield className="h-5 w-5 text-primary" />
            </div>
            <div className="leading-tight">
              <p className="text-sm font-semibold">Crime Intel</p>
              <p className="text-[10px] uppercase tracking-wider text-muted">
                Command Center
              </p>
            </div>
          </Link>
          <button onClick={onClose} className="text-muted lg:hidden">
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto p-3">
          {NAV.map((item) => {
            const active =
              pathname === item.href ||
              (item.href !== "/dashboard" && pathname.startsWith(item.href));
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={onClose}
                className={cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition-all duration-200",
                  active
                    ? "bg-primary/15 font-medium text-primary ring-1 ring-primary/25"
                    : "text-muted hover:bg-surface-2 hover:text-foreground"
                )}
              >
                <Icon className="h-[18px] w-[18px]" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-border p-4">
          <div className="rounded-lg bg-surface-2 p-3">
            <div className="flex items-center gap-2">
              <span className="relative flex h-2 w-2">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-success opacity-75" />
                <span className="relative inline-flex h-2 w-2 rounded-full bg-success" />
              </span>
              <p className="text-xs font-medium text-success">System Operational</p>
            </div>
            <p className="mt-1 text-[10px] text-muted">All ML services online</p>
          </div>
        </div>
      </aside>
    </>
  );
}
