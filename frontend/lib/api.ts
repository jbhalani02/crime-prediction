"use client";

import axios, { AxiosError } from "axios";
import { useAppStore } from "@/lib/store";

// Call the backend directly (not through the Vercel proxy) so large dataset
// uploads aren't blocked by Vercel's request-size limit. Local dev can override
// via NEXT_PUBLIC_API_URL in .env.local.
const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ||
  "https://janvidulari-crime-intel-backend.hf.space";

// Axios client; token injected from localStorage on each request.
const api = axios.create({ baseURL: API_BASE });

api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Guard so parallel 401s trigger only one redirect.
let redirecting = false;

api.interceptors.response.use(
  (res) => res,
  (error: AxiosError<{ detail?: string }>) => {
    if (
      error.response?.status === 401 &&
      typeof window !== "undefined" &&
      window.location.pathname !== "/"
    ) {
      if (!redirecting) {
        redirecting = true;
        // Clear store + token so login page doesn't bounce back to dashboard.
        useAppStore.getState().logout();
        window.location.href = "/";
      }
    }
    return Promise.reject(error);
  }
);

export function apiError(e: unknown, fallback = "Something went wrong"): string {
  const err = e as AxiosError<{ detail?: string }>;
  return err?.response?.data?.detail || err?.message || fallback;
}

export const authApi = {
  login: (username: string, password: string) =>
    api.post("/api/auth/login", { username, password }).then((r) => r.data),
  register: (username: string, full_name: string, password: string) =>
    api.post("/api/auth/register", { username, full_name, password }).then((r) => r.data),
  me: () => api.get("/api/auth/me").then((r) => r.data),
};

export const datasetApi = {
  upload: (file: File, mapping?: Record<string, string>) => {
    const fd = new FormData();
    fd.append("file", file);
    if (mapping) fd.append("mapping", JSON.stringify(mapping));
    return api
      .post("/api/datasets/upload", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data);
  },
  append: (id: string, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return api
      .post(`/api/datasets/${id}/append`, fd, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data);
  },
  list: () => api.get("/api/datasets").then((r) => r.data),
  preview: (id: string) => api.get(`/api/datasets/${id}/preview`).then((r) => r.data),
  remove: (id: string) => api.delete(`/api/datasets/${id}`).then((r) => r.data),
};

export const analyticsApi = {
  overview: (id: string, params?: Record<string, string>) =>
    api.get(`/api/analytics/${id}/overview`, { params }).then((r) => r.data),
  insights: (id: string) =>
    api.get(`/api/analytics/${id}/insights`).then((r) => r.data),
  risk: (id: string) => api.get(`/api/analytics/${id}/risk`).then((r) => r.data),
  recommendations: (id: string) =>
    api.get(`/api/analytics/${id}/recommendations`).then((r) => r.data),
};

export const hotspotApi = {
  detect: (body: {
    dataset_id: string;
    algorithm: string;
    eps?: number;
    min_samples?: number;
    n_clusters?: number;
  }) => api.post("/api/hotspots/detect", body).then((r) => r.data),
  compare: (id: string) => api.get(`/api/hotspots/${id}/compare`).then((r) => r.data),
  points: (id: string, params?: Record<string, string | number>) =>
    api.get(`/api/hotspots/${id}/points`, { params }).then((r) => r.data),
};

export const predictionApi = {
  train: (dataset_id: string, algorithm: string) =>
    api.post("/api/prediction/train", { dataset_id, algorithm }).then((r) => r.data),
  compare: (id: string, refresh = false) =>
    api.get(`/api/prediction/${id}/compare`, { params: refresh ? { refresh: true } : {} })
      .then((r) => r.data),
  predict: (body: {
    dataset_id: string;
    hour: number;
    day_of_week: number;
    latitude?: number;
    longitude?: number;
    algorithm?: string;
  }) => api.post("/api/prediction/predict", body).then((r) => r.data),
};

export const forecastApi = {
  run: (dataset_id: string, horizon: number, engine: "auto" | "lstm" = "auto") =>
    api.post("/api/forecast", { dataset_id, horizon, engine }).then((r) => r.data),
};

export const reportApi = {
  pdfUrl: (id: string) => `/api/reports/${id}/pdf`,
  download: async (id: string) => {
    const res = await api.get(`/api/reports/${id}/pdf`, { responseType: "blob" });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement("a");
    a.href = url;
    a.download = `crime_intelligence_report_${id}.pdf`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  },
};

export default api;
