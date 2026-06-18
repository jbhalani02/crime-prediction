# System Architecture

## Overview

The AI Crime Intelligence System follows a clean **3-tier enterprise architecture** with a clear separation between presentation, application/API and the machine-learning + data layers.

```
                          ┌───────────────────────────────────────────────┐
                          │                  CLIENT TIER                   │
                          │                                                │
                          │   Next.js 14 (App Router) · TypeScript         │
                          │   Tailwind · Recharts · React-Leaflet          │
                          │   Zustand (state) · Axios (API client)         │
                          │                                                │
                          │   Login → Dashboard → Map → Hotspots →         │
                          │   Prediction → Forecast → Risk → Reports       │
                          └───────────────────────┬───────────────────────┘
                                                  │  JWT-secured REST (JSON)
                                                  │  /api/* (proxied)
                          ┌───────────────────────▼───────────────────────┐
                          │               APPLICATION TIER                 │
                          │                                                │
                          │   FastAPI Gateway                              │
                          │   ├─ Auth router      (JWT, roles)             │
                          │   ├─ Datasets router  (upload, preprocess)     │
                          │   ├─ Analytics router (dashboard, insights)    │
                          │   ├─ Hotspots router  (DBSCAN, K-Means)        │
                          │   ├─ Prediction router(RF, XGBoost)            │
                          │   ├─ Forecast router  (Prophet)                │
                          │   └─ Reports router   (PDF)                    │
                          │                                                │
                          │   Global exception handler · CORS · startup    │
                          └───────────┬───────────────────────┬───────────┘
                                      │                       │
              ┌───────────────────────▼─────────┐   ┌─────────▼───────────────────────┐
              │          ML SERVICE LAYER        │   │            DATA LAYER            │
              │                                  │   │                                 │
              │  field_mapping  · preprocessing  │   │  In-memory DataFrame store      │
              │  insights       · analytics      │   │  (fast read-heavy analytics)    │
              │  hotspots       · classification │   │                                 │
              │  forecasting    · risk_scoring   │   │  SQLAlchemy ORM                 │
              │  recommendations· lstm_stub      │   │  ├─ SQLite (development)         │
              │                                  │   │  └─ PostgreSQL (production-ready)│
              │  Pandas/NumPy/Scikit-learn/      │   │     users · datasets · models   │
              │  XGBoost/Prophet                 │   │                                 │
              └──────────────────────────────────┘   └─────────────────────────────────┘
```

## Request Lifecycle (example: dashboard load)

1. User selects a dataset in the topbar → `activeDataset` stored in Zustand.
2. Dashboard calls `GET /api/analytics/{id}/overview` with the JWT.
3. FastAPI validates the token, resolves the dataset from the **in-memory store**.
4. The ML layer runs `generate_insights`, `score_areas`, `chart_data` — all pure functions over a cached DataFrame.
5. A single JSON payload (stats + charts + insights) returns; the UI renders KPI cards and 6 charts with skeleton→content transitions.

## Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| **In-memory DataFrame store** | Crime analytics is read-heavy; keeping normalized frames in RAM gives sub-second multi-chart responses without DB round-trips. Interface is small (`utils/store.py`) so it can be swapped for Redis/a feature store. |
| **Metadata in SQL, rows in memory** | Persist users / dataset metadata / model registry in SQL; keep the hot analytical data in memory. Best of both. |
| **Graceful ML degradation** | XGBoost→RandomForest and Prophet→seasonal-naive fallbacks mean the platform runs anywhere, even without heavy native deps. |
| **Field auto-mapping as a layer** | Decouples *any* messy real-world schema from the canonical model the ML pipelines expect. |
| **JWT demo auth** | Demonstrates real token security and role separation with zero external dependencies (fully offline). |
| **SQLite → PostgreSQL abstraction** | A single `DATABASE_URL` change migrates the whole app; no code edits. |

## Data Model (canonical)

After preprocessing, every dataset is normalized to:

```
latitude, longitude, crime_type, area, date,
year, month, day, dow, hour, is_weekend, is_night, season
```

This canonical schema is what powers all downstream ML — which is why the system works with arbitrary input datasets.

## Security Notes

- All `/api/*` routes except `/auth/login` require a valid JWT.
- Admin-only operations are guarded by `require_admin`.
- The global exception handler ensures no stack traces or internal details leak to clients.
- For production: rotate `JWT_SECRET`, enable HTTPS, move to an external IdP and add rate limiting.
