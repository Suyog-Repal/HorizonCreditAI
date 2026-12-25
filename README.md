# Horizon Credit AI

**Financial insights for business owners. Evidence-backed reviews for lenders.**

Horizon Credit AI is a two-sided lending prototype built around the fictional business **Shree Ganesh Polymers**. It turns a Tally accounting export into financial dashboards, loan scenarios and AI-assisted explanations, while giving the business owner control over the information shared with a lender.

**Code calculates. AI explains. The owner controls sharing. The lender decides.**

[Repository](https://github.com/Suyog-Repal/HorizonCreditAI) · [Getting started](#getting-started) · [Architecture](#architecture) · [Documentation](#documentation) · [Collaborators](#collaborators)

## Overview

The prototype supports a **₹45 lakh moulding-machine loan** assessment through two role-specific portals:

| Portal | Purpose |
| --- | --- |
| **Business owner — Mr. Kulkarni** | Understand revenue, collections, cash movement and existing debt; explore loan scenarios; control lender access. |
| **Credit officer — Ms. Iyer** | Review shared financial evidence, assess concentration and repayment capacity, and request missing information. |

Financial values come from deterministic Python calculations over the supplied accounting data. Groq explains permitted tool results; the application does not automate lending decisions.

## Features

- **Financial dashboards:** revenue trends, customer concentration, receivables ageing, cash movement and existing debt.
- **Loan planning:** EMI calculations and cash sensitivities with explicit rate, tenure and funding assumptions.
- **Owner-controlled sharing:** eight categories covering revenue, customers, receivables, cash flow, bank transactions, existing debt, suppliers and expenses.
- **Lender information requests:** request access to missing categories and track the owner's response.
- **AI-assisted analysis:** validated financial tools, role-specific access and visible supporting results alongside explanations.
- **Traceable accounting:** structured XML ingestion, integer-paise storage and reconciliation tests against the source export.

## Architecture

The diagram shows the implemented components and intended hosting arrangement. Deployment configuration is included; the diagram does not establish that a live deployment has been verified.

![Horizon Credit AI system architecture showing Tally ingestion, PostgreSQL, the financial engine, permission-controlled API, Groq, and owner and lender portals.](docs/assets/system-architecture.png)

[View full-size diagram](docs/assets/system-architecture.png) · [Download diagram PDF](docs/assets/system-architecture.pdf) · [Read architecture notes](docs/ARCHITECTURE.md)

### Technology stack

| Layer | Technologies | Responsibility |
| --- | --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS, Recharts | Owner and lender portals, charts and loan planning |
| API | FastAPI, Pydantic | Validated requests, sessions, application membership and sharing checks |
| Financial engine | Python, Decimal | Reproducible calculations and loan scenarios |
| Storage | PostgreSQL, SQLAlchemy, psycopg 3 | Accounting records, permissions, conversations and audit logs |
| Migrations | Alembic | Versioned database schema |
| Ingestion | DefusedXML | Import and normalize the supplied Tally export |
| AI | Groq SDK with structured tools | Explain authorized financial results |
| Deployment targets | Vercel, Render, Neon | Frontend hosting, API hosting and managed PostgreSQL |
| Testing | pytest, Vitest | Financial reconciliation, API behavior and frontend checks |

### How an AI answer is produced

![AI answer flow from a question through membership and consent checks, validated tools, deterministic calculations, and an explanation with supporting evidence.](docs/assets/ai-answer-flow.png)

1. The API validates the user's session and application membership, then reads current sharing permissions.
2. The assistant receives the role-specific prompt and available tool definitions.
3. Tool arguments are validated and access requirements are enforced before financial results are returned.
4. The financial engine computes results from imported records; Groq explains those results.
5. The interface displays supporting tool output alongside the response.

The model has no SQL or Python execution tool. New chat requests do not replay earlier conversations to Groq, helping prevent previously shared data from re-entering model context after access is revoked. Revocation applies to subsequent requests; it cannot retract information already viewed.

## Getting started

### Prerequisites

- Python **3.11+**
- Node.js **20+** and npm
- A fresh PostgreSQL database, either local or a Neon development branch
- A Groq API key to enable AI chat

The following commands use **PowerShell**.

### 1. Clone the repository

```powershell
git clone https://github.com/Suyog-Repal/HorizonCreditAI.git
cd HorizonCreditAI
```

### 2. Configure the environment

For a fresh checkout, copy the example files:

```powershell
Copy-Item .env.example .env
Copy-Item frontend/.env.example frontend/.env
```

If you already have environment files, edit them instead of overwriting them. Set the database connection and optional Groq credentials using the configuration reference below.

> **Environment precedence:** process environment variables take priority, followed by `backend/.env`, then the root `.env`. If `backend/.env` already exists, check it before changing the root configuration.

### 3. Start the backend

From the repository root, with a fresh PostgreSQL database configured:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
$env:PYTHONPATH = "backend"
python -m alembic -c backend/alembic.ini upgrade head
python -m app.seed
python -m uvicorn app.main:app --reload
```

The seed command imports the supplied XML and creates the demo personas and loan application. Set `DEMO_MODE=true` for local persona login.

> **Existing SQLite demo:** do not run the initial Alembic migration against a populated legacy `horizon.db`. Configure a fresh PostgreSQL database before following the migration-and-seed sequence above. The existing SQLite file can remain available for the earlier local demo.

### 4. Start the frontend

Open a second terminal in the repository root:

```powershell
cd frontend
npm ci
npm run dev
```

Leave `VITE_API_BASE_URL` empty for local development; Vite proxies `/api` requests to the backend on port `8000`.

| Local service | Link |
| --- | --- |
| Application | [localhost:5173](http://localhost:5173) |
| Interactive API documentation | [localhost:8000/docs](http://localhost:8000/docs) |
| Liveness check | [localhost:8000/api/health/live](http://localhost:8000/api/health/live) |
| Database and migration readiness | [localhost:8000/api/health/ready](http://localhost:8000/api/health/ready) |

### 5. Explore the demo

1. Choose the **owner** persona and review the financial dashboards and loan planner.
2. Open **Data sharing** and grant selected categories to the lender.
3. Choose the **lender** persona to review shared evidence and request additional information.
4. Try the assistant with Groq configured, then revoke a category as the owner to observe access changes on subsequent requests.

## Configuration

Backend values belong in a backend environment file or the backend hosting service. The frontend needs only its public API origin.

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | PostgreSQL application connection; use the pooled connection for Neon. |
| `MIGRATION_DATABASE_URL` | Optional direct PostgreSQL connection for Alembic; falls back to `DATABASE_URL`. |
| `GROQ_API_KEY` | Backend-only secret for AI chat. |
| `GROQ_MODEL` | Tool-capable model identifier; the example configuration uses `llama-3.3-70b-versatile`. |
| `FRONTEND_ORIGINS` | Comma-separated allowed frontend origins; local default is `http://localhost:5173`. |
| `APP_ENV` | `development` locally; `production` for deployment. |
| `DEMO_MODE` | Enables open demo persona login; the Render template sets this to `false`. |
| `SEED_DEMO_DATA` | Enables XML seeding through the deployment startup script; defaults to `false` in the template. |
| `VITE_API_BASE_URL` | Frontend-only public API origin; empty locally, or the HTTPS backend origin without `/api` on Vercel. |

See the [backend environment example](.env.example) and [frontend environment example](frontend/.env.example). Never put database credentials or the Groq key in a `VITE_` variable: those values are exposed to browser code.

## Project structure

```text
HorizonCreditAI/
├── backend/
│   ├── app/                    # API, financial engine, AI tools and XML ingestion
│   ├── migrations/             # Alembic schema migrations
│   ├── tests/                  # Financial, API and deployment tests
│   ├── requirements.txt        # Python dependencies
│   └── start.sh                # Deployment migration and API startup
├── frontend/
│   ├── src/                    # React portals, API client and chat components
│   ├── package.json            # Frontend dependencies and commands
│   └── vercel.json             # Frontend deployment configuration
├── docs/
│   ├── assets/                 # Architecture and AI flow diagrams
│   ├── ARCHITECTURE.md
│   ├── DEPLOYMENT.md
│   ├── FINANCIAL_METHODOLOGY.md
│   ├── Horizon_Credit_AI_Thinking.pdf
│   └── shree_ganesh_polymers_tally.xml
├── scripts/build_thinking_pdf.py
├── .env.example
├── render.yaml                 # Backend deployment template
├── THINKING.md                 # Credit note and design rationale
└── README.md
```

## Testing

Run backend checks from the repository root with the virtual environment active:

```powershell
$env:PYTHONPATH = "backend"
python -m pytest backend/tests -q
```

Run frontend checks in a separate terminal from the repository root:

```powershell
cd frontend
npm test
npm run build
```

Backend coverage includes XML reconciliation, permission filtering, AI tool behavior and migrations against disposable SQLite databases. The optional PostgreSQL integration test requires `TEST_DATABASE_URL` pointing to a direct PostgreSQL connection; it creates and retains an isolated test schema. See [the integration test](backend/tests/test_postgres_integration.py) for details.

## Deployment

The repository includes configuration for this hosting arrangement:

| Component | Target | Configuration |
| --- | --- | --- |
| Frontend | Vercel | [frontend/vercel.json](frontend/vercel.json); set the project root to `frontend`. |
| Backend | Render | [render.yaml](render.yaml) and [backend/start.sh](backend/start.sh). |
| Database | Neon PostgreSQL | Pooled application connection and optional direct migration connection. |

Follow the [deployment guide](docs/DEPLOYMENT.md) for environment variables, migrations, CORS and health checks. Live connectivity and browser behavior must be verified in the target environment.

## Accounting and access boundaries

- **Source data:** the [canonical Tally XML](docs/shree_ganesh_polymers_tally.xml) contains 34 ledgers, 11 stock items and 761 vouchers dated **1 December 2025–29 November 2026**. November is not a complete calendar month.
- **Precision:** monetary values are stored as integer paise; EMI and percentage calculations use `Decimal`.
- **Import safety:** identical imports are idempotent by SHA-256. Imports that conflict with existing accounting rows are refused rather than replacing those records.
- **Consent:** lender responses are filtered by the owner's current sharing choices. Customer names and invoices require customer sharing; bank records require bank-transaction sharing.
- **Interpretation:** invoice age is not contractual overdue status. Cash sensitivities are historical comparisons, not forecasts or formal DSCR. See the [financial methodology](docs/FINANCIAL_METHODOLOGY.md).
- **Prototype scope:** demo persona login is open and is not production authentication. Private-data deployments require real authentication, operational controls and stronger answer validation. Current routes target the single demo application.

The root `main.py` is an earlier exploratory script. Its floating-point and hardcoded calculations are not used by the application.

## Documentation

| Resource | Contents |
| --- | --- |
| [Credit note and design rationale](THINKING.md) | Lending assessment, AI architecture and product decisions. |
| [Submission PDF](docs/Horizon_Credit_AI_Thinking.pdf) | Matching three-page credit note with diagrams. |
| [Architecture](docs/ARCHITECTURE.md) | Components, data flow, financial tools and access controls. |
| [Financial methodology](docs/FINANCIAL_METHODOLOGY.md) | Calculation rules, assumptions and interpretation limits. |
| [Deployment guide](docs/DEPLOYMENT.md) | Vercel, Render and Neon setup. |
| [System architecture PDF](docs/assets/system-architecture.pdf) | Downloadable system diagram. |
| [AI answer flow PDF](docs/assets/ai-answer-flow.pdf) | Downloadable question-to-answer diagram. |

To rebuild the submission PDF, install ReportLab and PyMuPDF, then run:

```powershell
python -m pip install reportlab pymupdf
python scripts/build_thinking_pdf.py
```

The script uses Arial from the Windows fonts directory by default. Set `THINKING_FONT_DIR` to a directory containing the required fonts on another system.

## Collaborators

- **Suyog Repal**
- **Rahul Mane**
