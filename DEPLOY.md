# Deployment Guide

Free stack, no credit card required:

| Part | Service | Cost |
|------|---------|------|
| Database | **Neon** (PostgreSQL) | Free |
| Backend (FastAPI + ML) | **Hugging Face Spaces** (Docker) | Free (~16 GB RAM) |
| Frontend (Next.js) | **Vercel** | Free |

Do the steps **in this order** — the backend needs the database, and the frontend needs the backend.

---

## 1. Database — Neon (PostgreSQL)

1. Go to **https://neon.tech** → sign up (GitHub login is easiest).
2. Click **Create Project** (any name, e.g. `crime-intel`). Pick the nearest region.
3. On the project dashboard, open the **Connect** dialog. Click **Show password**, then **Copy snippet**. You get a string like:
   ```
   postgresql://user:password@ep-xxxx.aws.neon.tech/dbname?sslmode=require&channel_binding=require
   ```
4. Paste it into Notepad and add **`+psycopg`** right after `postgresql` at the very start. Change ONLY that — leave the rest untouched:
   ```
   postgresql+psycopg://user:password@ep-xxxx.aws.neon.tech/dbname?sslmode=require&channel_binding=require
   ```
   (`postgresql` → `postgresql+psycopg`. This tells SQLAlchemy to use the psycopg driver we installed.)
5. **Save** this edited string — it is your `DATABASE_URL`. (Tables are created automatically on first backend start.)
   - If the backend later errors mentioning `channel_binding`, remove the trailing `&channel_binding=require`.

---

## 2. Backend — Hugging Face Spaces (Docker)

1. Go to **https://huggingface.co** → sign up.
2. Click your avatar → **New Space**.
   - Owner: you · Space name: `crime-intel-backend`
   - SDK: **Docker** → **Blank**
   - Visibility: Public (free) → **Create Space**.
3. Upload the backend code. Easiest way (web UI):
   - In the Space, click **Files** → **Add file** → **Upload files**.
   - Upload **everything inside the `backend/` folder** (the `Dockerfile`, `requirements.txt`, `README.md`, and the `app/` folder). The `Dockerfile` and `README.md` must be at the **root** of the Space.
   - *(Or, with git: `git clone` the Space repo, copy the `backend/` contents in, `git push`.)*
4. Set environment variables: Space → **Settings** → **Variables and secrets** → add:
   - `DATABASE_URL` = the Neon string from step 1 (add as a **secret**).
   - `JWT_SECRET` = any long random string (add as a **secret**).
5. The Space builds automatically (first build takes ~5–10 min — it compiles the ML libraries). When it shows **Running**, your API is live at:
   ```
   https://janvidulari/crime-intel-backend.hf.space
   ```
6. Verify it works: open `https://<...>.hf.space/docs` in a browser — you should see the FastAPI docs page.

**Save that base URL** — the frontend needs it next.

---

## 3. Frontend — Vercel (Next.js)

1. Push this project to a **GitHub** repo (the whole project, or just the `frontend/` folder).
2. Go to **https://vercel.com** → sign up with GitHub → **Add New… → Project** → import your repo.
3. If you pushed the whole project, set **Root Directory** to `frontend`.
4. Under **Environment Variables**, add:
   - `NEXT_PUBLIC_API_URL` = your Hugging Face URL from step 2
     (e.g. `https://<your-username>-crime-intel-backend.hf.space`)
5. Click **Deploy**. After ~1–2 min you get a live URL like `https://your-app.vercel.app`.

The frontend proxies `/api/*` to the backend automatically (set in `next.config.mjs`), so there are no CORS issues.

---

## 4. First login

- Open your Vercel URL.
- Use a demo account (**admin / admin123**) or click **Sign up** to create a new account.
- Upload a dataset (you can use `dataset/indian_crime_data.csv`) and explore.

---

## Notes & limits (free tier)

- **Uploaded datasets are now persisted in the Neon database**, so they survive Space restarts/sleeps and can be re-opened from history at any time. The backend's local disk is still used as a fast cache (and is wiped on restart), but the raw data is transparently reloaded from Neon on first access, so nothing is lost. This requires `DATABASE_URL` to point at Neon (not the fallback SQLite, which is itself ephemeral on HF).
- The Hugging Face Space **sleeps after inactivity** and takes ~30 s to wake on the next request — normal for free hosting.
- Always set a real `JWT_SECRET` in production.

## What YOU need to do (checklist)

- [ ] Create Neon project, copy `DATABASE_URL` (with `postgresql+psycopg://`).
- [ ] Create HF Space (Docker), upload `backend/` contents, set `DATABASE_URL` + `JWT_SECRET` secrets.
- [ ] Confirm `https://<space>.hf.space/docs` loads.
- [ ] Push repo to GitHub, import to Vercel, set root = `frontend`, set `NEXT_PUBLIC_API_URL`.
- [ ] Open the Vercel URL and sign up / log in.
