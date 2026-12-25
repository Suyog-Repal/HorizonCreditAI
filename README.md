# Horizon Credit AI

A two-sided lending prototype for Shree Ganesh Polymers. The owner controls category-level sharing; the lender sees only information currently shared with the application. Financial results come from the supplied Tally XML, and Groq explains permission-checked tool output.

## Architecture

- React, TypeScript and Vite frontend, prepared for Vercel
- FastAPI backend, prepared for Render
- Neon PostgreSQL through SQLAlchemy and psycopg 3
- Alembic migrations
- Groq API inference, with credentials held only on the backend

See [architecture](docs/ARCHITECTURE.md), [deployment preparation](docs/DEPLOYMENT.md), [financial methodology](docs/FINANCIAL_METHODOLOGY.md), and the [credit note](THINKING.md).

The submission document combines the credit note, AI architecture diagrams and design decisions: [read THINKING.md](THINKING.md) or [download the matching three-page PDF](docs/Horizon_Credit_AI_Thinking.pdf). Rebuild the PDF with `python scripts/build_thinking_pdf.py` using ReportLab, PyMuPDF and Arial fonts (Windows default; override the font directory with `THINKING_FONT_DIR`).

## Run locally

Use Python 3.11+ and Node.js 20+. Configure a PostgreSQL database (a Neon development branch or local PostgreSQL). Edit the root `.env` using `.env.example` as a guide. `DATABASE_URL` is the application connection; `MIGRATION_DATABASE_URL` can be a direct connection for Alembic. Set `GROQ_API_KEY` only on the backend if you want AI chat. The local frontend can leave `VITE_API_BASE_URL` empty to use Vite's `/api` proxy.

PowerShell, from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
$env:PYTHONPATH="backend"
python -m alembic -c backend\alembic.ini upgrade head
python -m app.seed
python -m uvicorn app.main:app --reload
```

Second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173`. For this fictional local demo, set `DEMO_MODE=true` in the backend environment. The backend loads `backend/.env` first and falls back to the root `.env`; process environment variables take precedence. Both `.env` files are ignored by Git. The frontend reads only its own `VITE_API_BASE_URL` environment variable; it never needs the Groq key or database URL.

The pre-existing local SQLite `horizon.db` is left untouched. Isolated automated tests still use disposable SQLite databases; the deployed application is configured for PostgreSQL. To move to Neon, set Neon URLs in the backend environment, run Alembic, then run the XML seed script against Neon. No cloud database has been provisioned or contacted by this repository change.

If your old root `.env` still points to `horizon.db`, keep using it for the existing local demo without running the initial Alembic migration against that populated file. The migration is for a fresh PostgreSQL database. Change `.env` to PostgreSQL before following the migration-and-seed sequence above.

## Tests

```powershell
python -m pytest backend\tests -q
cd frontend
npm test
npm run build
```

The migration test creates a fresh disposable database, upgrades it, checks schema drift, imports the XML and checks the readiness endpoint. A PostgreSQL offline migration compile is also checked during implementation. Live Neon connectivity requires credentials and has not been tested.

## Accounting and access notes

The canonical source is `docs/shree_ganesh_polymers_tally.xml`: 34 ledgers, 11 stock items and 761 vouchers dated 1 Dec 2025 to 29 Nov 2026. Import is idempotent by SHA-256. An import into a business with differing existing accounting rows is refused; records are never replaced automatically. `main.py` is an earlier exploratory script and is preserved unchanged; its floating-point and hardcoded calculations are not used by the application.

Every lender financial route and AI tool checks current owner consent. Customer names and invoices require customer sharing; bank transaction records require bank transaction sharing. Chats do not replay earlier model context after permission revocation. Demo persona login is intentionally open and is **not production authentication**. The Render template disables it by default; a publicly usable lending service needs real authentication before handling private data.
