# Application and AI architecture

```mermaid
flowchart TD
  XML[Tally XML] --> Parser[DefusedXML importer]
  Parser --> DB[(Neon PostgreSQL: integer paise)]
  Migration[Alembic migrations] --> DB
  Owner[Owner React portal on Vercel] --> API[FastAPI on Render]
  Lender[Lender React portal on Vercel] --> API
  API --> Auth[Bearer session + application membership]
  Auth --> Consent[Current category permissions]
  Consent --> Finance[Deterministic financial engine]
  Finance --> DB
  Consent --> Orchestrator[Bounded Groq tool orchestrator]
  Orchestrator --> Tools[Validated financial tools]
  Tools --> Consent
  Tools --> Finance
  Orchestrator --> Groq[Groq API]
```

The importer normalizes ledger masters, vouchers, ledger entries, bill allocations and stock items into relational tables. Loan applications, users, permissions, information requests, chats and audit logs share PostgreSQL. Amounts are integer paise; `Decimal` is used for EMI and percentages. SQLAlchemy is the data access layer. Alembic owns schema changes, and the Render startup command upgrades the schema before accepting traffic.

The model has no SQL or Python execution capability. It receives a role-specific prompt, the question and only tools authorized under current consent. Pydantic validates tool arguments and execution checks permissions again. Groq requests have a timeout, bounded tool calls and graceful rate-limit handling. The model explains results; deterministic Python computes financial values.

The Vercel build receives only `VITE_API_BASE_URL`, the public Render origin. Render holds `DATABASE_URL`, an optional direct `MIGRATION_DATABASE_URL`, `GROQ_API_KEY`, `GROQ_MODEL` and `FRONTEND_ORIGINS`. Vite exposes `VITE_` values to browser code, so credentials must never use that prefix. Owner and lender responses use the same financial functions, but lender records are filtered before reaching the frontend or model. Stored prior chats are not replayed after revocation.

The UI displays verified tool results next to model explanations. The model can still phrase an answer poorly, so a real lending service needs stronger answer validation, real authentication, request throttling and operational monitoring. The prototype does not automate credit decisions.
