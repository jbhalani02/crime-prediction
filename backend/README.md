---
title: AI Crime Intelligence Backend
emoji: 🚓
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# AI Crime Intelligence — Backend (FastAPI)

This folder is deployable to **Hugging Face Spaces** (Docker SDK). The YAML block
above is the Space configuration — keep it at the top of the file.

## Run locally

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Environment variables (set these in the Space → Settings → Variables & secrets)

| Variable | Example | Notes |
|----------|---------|-------|
| `DATABASE_URL` | `postgresql+psycopg://user:pass@host/db` | Neon/Supabase Postgres DSN. Falls back to local SQLite if unset. |
| `JWT_SECRET` | a long random string | **Change this in production.** |
| `CORS_ORIGINS` | `["https://your-app.vercel.app"]` | JSON array; only needed if the frontend calls the API directly. |

## Tests

```bash
python -m pytest tests/ -q
```
