<div align="center">

# 🛡️ AI Crime Intelligence & Hotspot Prediction System

**An enterprise-grade, AI-powered crime analytics platform for law-enforcement agencies and smart-city authorities.**

Analyze any crime dataset · Detect hotspots · Forecast incidents · Score risk · Recommend patrols · Generate intelligence reports.

`Next.js 14` · `FastAPI` · `Scikit-learn` · `XGBoost` · `Prophet` · `DBSCAN` · `K-Means` · `Leaflet`

</div>

---

## 1. Project Overview

The **AI Crime Intelligence & Hotspot Prediction System** is a full-stack decision-support platform that ingests historical crime data from *any* country, state, city or region and turns it into actionable intelligence. It is designed to look and behave like a real police command center — not a student project.

The system **automatically adapts to varying dataset structures** through intelligent field detection and preprocessing, then runs a suite of machine-learning pipelines to:

- 📊 **Analyze** crime patterns across time, type, location and season
- 🎯 **Detect hotspots** using density-based (DBSCAN) and partition-based (K-Means) clustering
- 🧠 **Predict** the most likely crime type for a given time & place (Random Forest / XGBoost)
- 📈 **Forecast** future crime volume 7 / 30 / 90 days ahead (Prophet)
- ⚠️ **Score risk** for every area with full explainability
- 👮 **Recommend** concrete patrol & resource-deployment strategies
- 📄 **Generate** presentation-grade PDF intelligence reports

Every output is **explainable** — designed so non-technical commanders (and university professors) can understand *why* the AI reached its conclusion.

---

## 2. Technology Stack

| Layer | Technologies |
|-------|--------------|
| **Frontend** | Next.js 14 (App Router), TypeScript, Tailwind CSS, shadcn-style UI, Recharts, React-Leaflet, Framer Motion, Zustand |
| **Backend** | Python, FastAPI, Pydantic, SQLAlchemy, Uvicorn |
| **Machine Learning** | Pandas, NumPy, Scikit-learn, XGBoost, Prophet, DBSCAN, K-Means |
| **Reporting** | ReportLab (PDF) |
| **Database** | SQLite (development) · PostgreSQL-ready architecture |
| **Auth** | JWT-based demo authentication (Admin / Analyst roles) |

---

## 3. Installation Guide

### Prerequisites
- **Python 3.10+**
- **Node.js 18+**

### Backend (FastAPI + ML)

```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt

# (Optional) regenerate the bundled sample dataset
python scripts/generate_sample_data.py

# Start the API (auto-loads the sample dataset & seeds demo users)
uvicorn app.main:app --reload --port 8000
```
API docs: **http://127.0.0.1:8000/docs**

> **Note on optional ML libraries:** `xgboost` and `prophet` ship in `requirements.txt`,
> but the system **degrades gracefully** if they are unavailable — XGBoost falls back to
> Random Forest, and Prophet falls back to a seasonal-naive forecaster. The app never crashes.

### Frontend (Next.js)

```bash
cd frontend
npm install
cp .env.local.example .env.local   # points at http://127.0.0.1:8000
npm run dev
```
App: **http://localhost:3000**

### Demo Credentials

| Role | Username | Password |
|------|----------|----------|
| Administrator | `admin` | `admin123` |
| Analyst | `analyst` | `analyst123` |

### One-command start (Windows)
```powershell
./start.ps1     # launches backend + frontend together
```

---

## 4. Folder Structure

```
ai_crime_prediction/
├── README.md                      # This file
├── start.ps1 / start.sh           # Convenience launchers
├── docs/
│   ├── ARCHITECTURE.md            # System architecture & diagram description
│   └── PRESENTATION.md            # Final-year presentation talking points
│
├── backend/                       # ── FastAPI + Machine Learning ──
│   ├── requirements.txt
│   ├── scripts/
│   │   └── generate_sample_data.py
│   └── app/
│       ├── main.py                # App entry, CORS, error handling, startup
│       ├── config.py              # Central settings (env-overridable)
│       ├── database.py            # SQLAlchemy engine/session (SQLite→Postgres ready)
│       ├── models.py              # ORM: users, datasets, model registry
│       ├── schemas.py             # Pydantic API contracts
│       ├── auth.py                # JWT demo auth + role guards
│       ├── data/                  # Bundled sample dataset
│       ├── routers/               # ── API layer ──
│       │   ├── auth.py            #   login / me
│       │   ├── datasets.py        #   upload / preview / manage
│       │   ├── analytics.py       #   dashboard / insights / risk / recommendations
│       │   ├── hotspots.py        #   DBSCAN / K-Means / map points
│       │   ├── prediction.py      #   train / compare / predict crime type
│       │   ├── forecast.py        #   Prophet forecasting
│       │   └── reports.py         #   PDF generation
│       ├── ml/                    # ── ML service layer ──
│       │   ├── field_mapping.py   #   intelligent column auto-detection
│       │   ├── preprocessing.py   #   cleaning + feature engineering + quality score
│       │   ├── analytics.py       #   chart-data aggregation
│       │   ├── insights.py        #   automated executive insights
│       │   ├── hotspots.py        #   clustering engine
│       │   ├── classification.py  #   RF / XGBoost classifiers
│       │   ├── forecasting.py     #   Prophet + fallback
│       │   ├── lstm_stub.py       #   optional LSTM scaffold
│       │   ├── risk_scoring.py    #   multi-factor risk engine
│       │   └── recommendations.py #   patrol recommendation engine
│       └── utils/
│           ├── store.py           # In-memory dataset/model cache
│           └── deps.py            # Shared router helpers
│
└── frontend/                      # ── Next.js App Router ──
    ├── app/
    │   ├── page.tsx               # Login (split-screen brand panel)
    │   ├── layout.tsx             # Root layout + dark theme + toasts
    │   ├── globals.css            # Theme tokens & component classes
    │   └── dashboard/             # Authenticated shell
    │       ├── layout.tsx         #   sidebar + topbar + auth guard
    │       ├── page.tsx           #   Command dashboard (6 stats + 6 charts)
    │       ├── upload/            #   Dataset upload + preprocessing report
    │       ├── map/               #   Interactive crime map
    │       ├── hotspots/          #   DBSCAN vs K-Means comparison
    │       ├── prediction/        #   Crime-type prediction + confusion matrix
    │       ├── forecast/          #   Forecasting with confidence bands
    │       ├── risk/              #   Risk scoring + patrol recommendations
    │       ├── insights/          #   Automated intelligence
    │       └── reports/           #   PDF report generation
    ├── components/                # ui/, layout/, charts/, map/, stat-card…
    ├── lib/                       # api client, global store, utils
    ├── hooks/                     # data-fetching hooks
    └── types/                     # shared TypeScript types
```

---

## 5. Dataset Requirements

The system accepts **CSV** or **Excel** files and **auto-detects** the following fields — even when columns are named differently:

| Canonical field | Recognized aliases (examples) |
|-----------------|-------------------------------|
| **Latitude** | `lat`, `latitude`, `LAT`, `y` |
| **Longitude** | `lng`, `lon`, `long`, `longitude`, `x` |
| **Date/Time** | `date`, `incident_date`, `timestamp`, `occurred` |
| **Crime Type** | `crime`, `category`, `offense`, `primary_type` |
| **Area** | `district`, `ward`, `location`, `beat`, `precinct` |

- Detection is layered: **alias matching → fuzzy matching → content inference** (e.g. a numeric column ranging −90…90 is recognized as latitude even if it is named `y`).
- If fields are missing, the UI shows **intelligent suggestions** and degrades affected modules gracefully (e.g. no coordinates → geospatial features disabled, everything else still works).
- A **data-quality score** (0–100), missing-value and duplicate report is produced for every upload.

> A realistic 4,200-row sample dataset (*Meridian City*) is bundled and **auto-loaded** so the app is demo-ready on first launch.

---

## 6. Feature Documentation

<details>
<summary><b>Dashboard Overview</b></summary>

6 live KPI cards (Total Crimes, High-Risk Areas, Predicted Hotspots, Most Common Crime, Risk Index, Crime Trend) + 6 interactive charts (Trends, By Type, By Day, By Hour, Monthly, Seasonal) with filtering, hover tooltips and **export-as-image**.
</details>

<details>
<summary><b>Dataset Upload & Preprocessing</b></summary>

Drag-and-drop CSV/Excel, automatic field mapping, animated quality-score ring, detected-mapping panel, smart suggestions and warnings.
</details>

<details>
<summary><b>Interactive Crime Map</b></summary>

Leaflet dark-themed map with 4 switchable layers — **Incidents**, **Heatmap**, **Hotspots**, **Risk Zones** — plus legend, fullscreen, crime-type filtering and clickable area popups with full profiles.
</details>

<details>
<summary><b>Hotspot Prediction Engine</b></summary>

Side-by-side **DBSCAN vs K-Means** comparison with cluster confidence, severity, radius and plain-language explanations, visualized on the map.
</details>

<details>
<summary><b>Crime-Type Prediction</b></summary>

Trains **Random Forest** and **XGBoost**, compares Accuracy/Precision/Recall/F1, shows **feature importance** and a **confusion matrix**, plus a live "what crime is likely at this time & day?" predictor with probability bars.
</details>

<details>
<summary><b>Forecasting</b></summary>

**Prophet** time-series forecasting for 7 / 30 / 90 days with confidence intervals, trend interpretation and an actual-vs-forecast chart.
</details>

<details>
<summary><b>Risk Scoring & Patrol Recommendations</b></summary>

Multi-factor area risk index (volume + severity + night concentration + recent trend) categorized Low→Critical, each with contributing-factor breakdowns, plus prioritized, **explained** patrol recommendations.
</details>

<details>
<summary><b>Reports & Explainable AI</b></summary>

One-click **PDF intelligence briefing** (executive summary, statistics, hotspots, risk, forecast, recommendations). Every model surfaces metrics and human-readable explanations.
</details>

---

## 7. Explainable AI

Professors and commanders both need to trust the AI. Every module provides:

- **Feature importance** — what drives crime-type predictions
- **Model comparison** — RF vs XGBoost, DBSCAN vs K-Means
- **Performance metrics** — Accuracy, Precision, Recall, F1
- **Confusion matrix** — visual class-by-class accuracy
- **Plain-language explanations** — every score, cluster and recommendation is justified in words a non-technical user understands

---

## 8. Error Handling & Reliability

The platform is built to never crash:
- Invalid/empty uploads, missing fields, unparseable files → friendly 4xx messages
- Model/forecast failures → graceful fallbacks and clear notifications
- Global FastAPI exception handler → no stack traces leak to users
- Frontend: skeleton loaders, empty states, toasts, error boundaries on every async view

---

## 9. Performance

- In-memory dataset cache (`utils/store.py`) for sub-second analytics
- Pure, cache-friendly aggregation transforms
- Map point capping & client-side rendering limits to avoid UI freezing
- Row caps and safe sampling for very large datasets (up to 200k rows)

---

## 10. Future Scope

- 🔌 PostgreSQL + PostGIS migration (architecture already abstracted)
- 🧠 Activate the included **LSTM** deep-learning forecasting module (`ml/lstm_stub.py`)
- 🗺️ Real-time data streaming & live incident ingestion
- 👥 Demographic & socioeconomic feature fusion
- 📱 Mobile patrol-officer companion app
- 🔐 Production SSO / OAuth2 identity provider integration
- 🌐 Multi-tenant support for multiple departments

---

## 11. Architecture Diagram (Description)

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full description. In brief:

```
┌──────────────┐    HTTPS/JSON    ┌────────────────────┐
│  Next.js UI  │ ───────────────► │   FastAPI Gateway  │
│ (App Router) │ ◄─────────────── │  (routers + auth)  │
└──────────────┘                  └─────────┬──────────┘
                                            │
                          ┌─────────────────┼──────────────────┐
                          ▼                 ▼                  ▼
                  ┌──────────────┐  ┌───────────────┐  ┌──────────────┐
                  │ ML Service   │  │ In-Memory     │  │  SQLite /    │
                  │ Layer        │  │ Data Store    │  │  PostgreSQL  │
                  │ (sklearn,    │  │ (DataFrames)  │  │  (metadata)  │
                  │  xgb,prophet)│  └───────────────┘  └──────────────┘
                  └──────────────┘
```

---

## 12. Presentation Talking Points

See [`docs/PRESENTATION.md`](docs/PRESENTATION.md) for a full script. Highlights:

1. **Problem** — agencies sit on crime data they can't operationalize.
2. **Solution** — one platform: analyze → predict → forecast → recommend.
3. **Adaptability** — works with *any* dataset via intelligent field mapping (demo it live with a renamed-columns CSV).
4. **Two ML paradigms for hotspots** — density (DBSCAN) vs partition (K-Means), and *why* you'd choose each.
5. **Explainability first** — show the confusion matrix & feature importance.
6. **From insight to action** — risk scores become concrete patrol orders.
7. **Production engineering** — graceful degradation, error handling, PostgreSQL-ready, role-based auth.

---

<div align="center">

*Built as a final-year project demonstrating end-to-end applied AI, full-stack engineering and product polish.*

**For authorized, educational and research use. AI predictions are decision-support tools and must complement professional judgement.**

</div>
