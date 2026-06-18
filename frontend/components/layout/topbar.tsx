"use client";

import { useRouter } from "next/navigation";
import { Menu, LogOut, ShieldCheck } from "lucide-react";
import { useAppStore } from "@/lib/store";
import { DatasetSelector } from "./dataset-selector";
import { Badge } from "@/components/ui/badge";

export function Topbar({ onMenu }: { onMenu: () => void }) {
  const router = useRouter();
  const { user, logout } = useAppStore();

  return (
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-border bg-background/80 px-4 backdrop-blur-md lg:px-6">
      <div className="flex items-center gap-3">
        <button
          onClick={onMenu}
          className="rounded-lg p-2 text-muted hover:bg-surface-2 lg:hidden"
        >
          <Menu className="h-5 w-5" />
        </button>
        <DatasetSelector />
      </div>

      <div className="flex items-center gap-3">
        <Badge tone="success" className="hidden sm:inline-flex">
          <ShieldCheck className="h-3 w-3" /> Secure Session
        </Badge>
        <div className="hidden text-right sm:block">
          <p className="text-sm font-medium leading-tight">{user?.full_name}</p>
          <p className="text-[11px] capitalize text-muted">{user?.role}</p>
        </div>
        <div className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/20 text-sm font-semibold text-primary ring-1 ring-primary/40">
          {user?.full_name?.[0]?.toUpperCase() ?? "U"}
        </div>
        <button
          onClick={() => {
            logout();
            router.replace("/");
          }}
          className="rounded-lg p-2 text-muted transition-colors hover:bg-danger/15 hover:text-danger"
          title="Sign out"
        >
          <LogOut className="h-[18px] w-[18px]" />
        </button>
      </div>
    </header>
  );
}
