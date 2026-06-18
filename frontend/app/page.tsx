"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { Shield, Lock, User as UserIcon, IdCard, Loader2, ArrowRight, UserPlus } from "lucide-react";
import { toast } from "sonner";
import { authApi, apiError } from "@/lib/api";
import { useAppStore } from "@/lib/store";

const DEMO = [
  { role: "Administrator", username: "admin", password: "admin123" },
  { role: "Analyst", username: "analyst", password: "analyst123" },
];

export default function LoginPage() {
  const router = useRouter();
  const { setAuth, token, hydrated } = useAppStore();
  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("admin123");
  const [fullName, setFullName] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (hydrated && token) router.replace("/dashboard");
  }, [hydrated, token, router]);

  function switchMode(next: "signin" | "signup") {
    setMode(next);
    // Clear the demo defaults when moving to sign-up so the user starts fresh.
    if (next === "signup") {
      setUsername("");
      setPassword("");
      setFullName("");
    } else {
      setUsername("admin");
      setPassword("admin123");
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const data =
        mode === "signup"
          ? await authApi.register(username, fullName, password)
          : await authApi.login(username, password);
      setAuth(
        { username: data.username, full_name: data.full_name, role: data.role },
        data.access_token
      );
      toast.success(
        mode === "signup" ? `Account created — welcome, ${data.full_name}!` : `Welcome, ${data.full_name}`
      );
      router.replace("/dashboard");
    } catch (err) {
      toast.error(apiError(err, mode === "signup" ? "Sign up failed" : "Login failed"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="relative hidden overflow-hidden bg-[#0B1220] lg:flex lg:flex-col lg:justify-between grid-bg p-12">
        <div className="relative z-10 flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary/20 ring-1 ring-primary/40">
            <Shield className="h-6 w-6 text-primary" />
          </div>
          <div>
            <p className="text-sm font-semibold tracking-wide">CRIME INTELLIGENCE</p>
            <p className="text-xs text-muted">Hotspot Prediction System</p>
          </div>
        </div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="relative z-10 max-w-md"
        >
          <h1 className="text-4xl font-bold leading-tight">
            Predictive policing,
            <span className="text-primary"> powered by AI.</span>
          </h1>
          <p className="mt-4 text-muted">
            Analyze any crime dataset, detect emerging hotspots, forecast future
            incidents and generate actionable intelligence — in one command center.
          </p>
          <div className="mt-8 grid grid-cols-3 gap-4 text-center">
            {[
              ["DBSCAN", "Hotspots"],
              ["Prophet", "Forecasting"],
              ["XGBoost", "Classification"],
            ].map(([a, b]) => (
              <div key={a} className="rounded-lg border border-border bg-surface/40 p-3">
                <p className="text-sm font-semibold text-primary">{a}</p>
                <p className="text-xs text-muted">{b}</p>
              </div>
            ))}
          </div>
        </motion.div>

        <p className="relative z-10 text-xs text-muted">
          © 2026 Crime Intelligence Platform · For authorized use only
        </p>
        <div className="pointer-events-none absolute -right-32 top-1/3 h-96 w-96 rounded-full bg-primary/10 blur-3xl" />
      </div>

      <div className="flex items-center justify-center p-6 sm:p-12">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="w-full max-w-sm"
        >
          <div className="mb-8 lg:hidden">
            <div className="flex items-center gap-2">
              <Shield className="h-7 w-7 text-primary" />
              <span className="text-lg font-semibold">Crime Intelligence</span>
            </div>
          </div>

          <h2 className="text-2xl font-bold">
            {mode === "signup" ? "Create your account" : "Sign in"}
          </h2>
          <p className="mt-1 text-sm text-muted">
            {mode === "signup"
              ? "Sign up to upload datasets and run predictions."
              : "Access the intelligence command center."}
          </p>

          <form onSubmit={handleSubmit} className="mt-8 space-y-4">
            {mode === "signup" && (
              <div>
                <label className="mb-1.5 block text-xs font-medium text-muted">
                  Full name
                </label>
                <div className="relative">
                  <IdCard className="absolute left-3 top-3 h-4 w-4 text-muted" />
                  <input
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    className="h-11 w-full rounded-lg border border-border bg-surface-2 pl-10 pr-3 text-sm outline-none transition-colors focus:border-primary/60"
                    placeholder="Jane Doe"
                    autoComplete="name"
                  />
                </div>
              </div>
            )}
            <div>
              <label className="mb-1.5 block text-xs font-medium text-muted">
                Username
              </label>
              <div className="relative">
                <UserIcon className="absolute left-3 top-3 h-4 w-4 text-muted" />
                <input
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="h-11 w-full rounded-lg border border-border bg-surface-2 pl-10 pr-3 text-sm outline-none transition-colors focus:border-primary/60"
                  placeholder="admin"
                  autoComplete="username"
                />
              </div>
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-medium text-muted">
                Password
              </label>
              <div className="relative">
                <Lock className="absolute left-3 top-3 h-4 w-4 text-muted" />
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="h-11 w-full rounded-lg border border-border bg-surface-2 pl-10 pr-3 text-sm outline-none transition-colors focus:border-primary/60"
                  placeholder="••••••••"
                  autoComplete={mode === "signup" ? "new-password" : "current-password"}
                />
              </div>
              {mode === "signup" && (
                <p className="mt-1.5 text-[11px] text-muted">At least 6 characters.</p>
              )}
            </div>

            <button
              type="submit"
              disabled={loading}
              className="flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-primary text-sm font-medium text-white transition-all hover:bg-primary/90 disabled:opacity-60"
            >
              {loading ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : mode === "signup" ? (
                <>
                  Create account <UserPlus className="h-4 w-4" />
                </>
              ) : (
                <>
                  Sign in <ArrowRight className="h-4 w-4" />
                </>
              )}
            </button>
          </form>

          {/* Toggle between sign in and sign up */}
          <p className="mt-5 text-center text-sm text-muted">
            {mode === "signup" ? "Already have an account?" : "Don't have an account?"}{" "}
            <button
              type="button"
              onClick={() => switchMode(mode === "signup" ? "signin" : "signup")}
              className="font-medium text-primary hover:underline"
            >
              {mode === "signup" ? "Sign in" : "Sign up"}
            </button>
          </p>

          <div className={`mt-6 rounded-lg border border-border bg-surface/50 p-4 ${mode === "signup" ? "hidden" : ""}`}>
            <p className="mb-3 text-xs font-medium text-muted">DEMO CREDENTIALS</p>
            <div className="space-y-2">
              {DEMO.map((d) => (
                <button
                  key={d.username}
                  onClick={() => {
                    setUsername(d.username);
                    setPassword(d.password);
                  }}
                  className="flex w-full items-center justify-between rounded-md border border-border bg-surface-2 px-3 py-2 text-left text-xs transition-colors hover:border-primary/50"
                >
                  <span className="font-medium">{d.role}</span>
                  <span className="font-mono text-muted">
                    {d.username} / {d.password}
                  </span>
                </button>
              ))}
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
