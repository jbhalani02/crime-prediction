"use client";

import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { User } from "@/types";

interface AppState {
  user: User | null;
  token: string | null;
  activeDataset: string | null;
  setAuth: (user: User, token: string) => void;
  logout: () => void;
  setActiveDataset: (id: string | null) => void;
  hydrated: boolean;
  setHydrated: () => void;
}

// Global state (user, token, active dataset) persisted to localStorage.
export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      user: null,
      token: null,
      activeDataset: null,
      hydrated: false,
      setAuth: (user, token) => {
        if (typeof window !== "undefined") localStorage.setItem("token", token);
        set({ user, token });
      },
      logout: () => {
        if (typeof window !== "undefined") localStorage.removeItem("token");
        set({ user: null, token: null });
      },
      setActiveDataset: (id) => set({ activeDataset: id }),
      setHydrated: () => set({ hydrated: true }),
    }),
    {
      name: "crime-intel-store",
      onRehydrateStorage: () => (state) => state?.setHydrated(),
    }
  )
);
