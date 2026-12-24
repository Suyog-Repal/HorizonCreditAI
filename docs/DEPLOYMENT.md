# Deployment preparation: Vercel + Render + Neon

No cloud resources were provisioned or deployed during this implementation.

## 1. Neon PostgreSQL

Create a Neon database when ready. Give Render the pooled application URL as `DATABASE_URL` and the direct URL as `MIGRATION_DATABASE_URL`. The app accepts `postgresql://` URLs and normalizes them to the psycopg 3 SQLAlchemy dialect; `postgresql+psycopg://` also works. Keep credentials out of Git and Vercel. Alembic uses the direct URL if supplied; web requests use the pooled URL. The migration creates all tables with `BIGINT` paise columns.

## 2. Render FastAPI service

`render.yaml` is a template for a Python web service. It installs `backend/requirements.txt`, runs `bash backend/start.sh`, and checks `/api/health/ready`. The startup script upgrades Alembic before launching Uvicorn on Render's `PORT`. Keep one instance during this prototype's startup migration workflow.

Set these backend environment variables in Render:

| Name | Value |
| --- | --- |
| `APP_ENV` | `production` |
| `DATABASE_URL` | Neon pooled PostgreSQL URL (secret) |
| `MIGRATION_DATABASE_URL` | Neon direct PostgreSQL URL (secret) |
| `GROQ_API_KEY` | Groq key (secret) |
| `GROQ_MODEL` | A tool-capable model accessible to your key |
| `FRONTEND_ORIGINS` | Exact additional frontend origins, such as a custom domain; comma-separated if several |
| `DEMO_MODE` | `false` by default |
| `SEED_DEMO_DATA` | `false` by default |

For a **fictional public demo only**, setting both `DEMO_MODE=true` and `SEED_DEMO_DATA=true` enables persona login and imports the supplied XML on startup. Anyone who reaches that demo can choose either persona; do not use it with private business data. A secure public lending service needs real identity and session management before launch.

Health endpoints: `/api/health/live` confirms the process responds; `/api/health/ready` checks the database connection and current Alembic revision. `/api/health` supplies the frontend's AI configuration indicator without returning secrets.

## 3. Vercel frontend

Create a Vercel project with **Root Directory `frontend`**. The included `frontend/vercel.json` sets the Vite build, `dist` output and React Router fallback. Set `VITE_API_BASE_URL` to the public Render origin, for example `https://your-api.onrender.com` (no trailing `/api`). The Vercel build fails if that variable is absent. The frontend requests `${VITE_API_BASE_URL}/api/...`; the backend accepts HTTPS `*.vercel.app` origins, including Vercel previews. Add custom frontend domains to `FRONTEND_ORIGINS`.

Do not use `localhost` for `VITE_API_BASE_URL` on Vercel. A visitor's browser would try to contact its own computer. Redeploy Render after updating the backend code, and redeploy Vercel after changing its API URL. Confirm `https://your-api.onrender.com/api/health/live` responds before testing the frontend. The demo login screen requires `DEMO_MODE=true` and seeded demo data; keep those settings for a fictional public demo only. If Render uses `backend` as its Root Directory, the default XML file in `docs` is outside its build, so use the repository root deployment layout when enabling `SEED_DEMO_DATA=true`.

Only the public API origin belongs in Vercel. Do not add `DATABASE_URL`, `MIGRATION_DATABASE_URL` or `GROQ_API_KEY` there.

## 4. Local validation before deployment

Run backend tests, frontend tests and the frontend build as shown in the README. The migration test runs against a disposable local database and checks schema drift and XML ingestion. A PostgreSQL offline migration compile verifies the generated DDL syntax. Live Neon and cross-origin browser tests require cloud credentials and URLs and remain pending until deployment is authorized.

The existing local SQLite file is retained for development history. It is not used by Render when `APP_ENV=production` and a PostgreSQL URL is supplied.
