# Horizon Credit AI

Credit note · AI architecture · Design decisions

Prepared 25 December 2026 | Shree Ganesh Polymers, Chakan, Pune

## 01 / Credit note

**Decision: yes, with conditions. No final offer until verification.** The requested ₹45 lakh moulding-machine loan merits further assessment, but collections and cash resilience must be verified. This provisional assessment uses the fictional challenge business's supplied accounting export.

### Business performance and collections

| Evidence | Finding and credit implication |
| --- | --- |
| Sales, excluding GST | ₹6,55,78,062.50 across Dec 2025–Nov 2026; average ₹54.65 lakh/month. Export ends 29 Nov 2026, so November is not a complete calendar month. |
| June and July movement | May ₹53.28 lakh → June ₹46.77 lakh (−12.22%) → July ₹47.51 lakh (+1.59%). July recovered slightly but remained below May. The export does not explain the cause. |
| Customer concentration | Top three customers contribute 47.92% of sales. Losing or collecting slowly from a major customer could materially weaken cash. |
| Receivables | ₹1,05,77,473.39 across 34 open invoices at 29 Nov 2026. Ashoka Auto Components accounts for ₹25,55,159.61 outstanding. |
| Invoice ageing | 0–30 days: ₹64,51,075.34; 31–60: ₹28,90,130.93; 61–90: ₹5,01,511.80; over 90: ₹7,34,755.32. Age is not contractual overdue status: payment terms are missing. |

### Debt capacity and workings

Existing loan: ₹28 lakh opening principal − ₹13.20 lakh repaid = **₹14.80 lakh remaining**; interest paid ₹2,52,426. Historical monthly debt service averages **₹1,31,035.50**.

At an **assumed 12% annual rate for 60 months**, a ₹45 lakh loan gives **₹1,00,100.01 EMI**. Formula: EMI = P × r × (1+r)^n / ((1+r)^n − 1), where P = ₹45,00,000, r = 0.01 and n = 60. Combined historical existing service plus proposed EMI is **₹2,31,135.51/month**; fees and insurance are excluded.

Historical average net cash movement of ₹3,53,391.20 less the new EMI leaves **₹2,53,291.19/month**. Existing debt payments are already in historical outflows, so they are not subtracted again. A sensitivity reducing receipts by 20%, holding outflows constant, leaves **−₹8,60,119.49/month after the new EMI**. These are historical cash comparisons, not profit, formal DSCR or forecasts.

Funding assumes a **₹60 lakh machine**, with ₹45 lakh debt (75%) and **₹15 lakh owner contribution (25%)**. Neither price nor available contribution is evidenced by the brief. The source ledger `Capital - Rajesh Mehta` refers to Mr. Kulkarni in this case; its opening capital balance is not proof of cash available today.

### Biggest risk and conditions before an offer

**Biggest risk: collections may not sustain debt service in a weaker month.** Obtain current bank and existing-lender statements; reconcile tax filings to sales; confirm major invoice balances and payment terms; inspect the machine quotation, incremental production economics and orders; verify owner contribution and collateral. Review large, aged balances first. The lender makes the final decision after these checks.

<!-- pagebreak -->

## 02 / AI architecture

**Principle: code calculates; AI explains; the owner controls sharing; the lender decides.** The diagram shows implemented components and intended hosting. It does not assert that cloud deployment or live Neon connectivity has been verified.

![System architecture: Tally import, financial engine, permission-controlled API, Groq and owner/lender portals.](docs/assets/system-architecture.png)

### Technologies and data model

**React + TypeScript + Vite** provide two role-specific portals, prepared for Vercel. **FastAPI + Pydantic** validate API and tool inputs on the backend, prepared for Render. **SQLAlchemy + psycopg 3** connect to **Neon PostgreSQL**; **Alembic** manages schema changes. **DefusedXML** imports Tally data.

Relational tables hold businesses, ledgers, stock items, vouchers, ledger entries, inventory entries and bill allocations, plus users, sessions, loan applications, permissions, information requests, conversations, messages and audit logs. Explicit relationships preserve bill references and voucher evidence. Money is integer paise; **Decimal** handles EMI and percentages. The import has 34 ledgers, 11 stock items and 761 vouchers; identical imports are idempotent and differing data is refused rather than replacing existing records.

### From question to supported answer

The backend checks bearer session and application membership, then reads current category permissions. **Groq** receives a role-specific prompt and permitted tool schemas. The configurable `GROQ_MODEL` defaults to `llama-3.3-70b-versatile`. Structured calls retrieve revenue, receivables, cash movement, debt and loan scenarios from deterministic Python functions. A provider SDK and bounded orchestrator suffice; no vector database or autonomous agent framework is needed.

Pydantic validates arguments; execution checks required categories against the request's allowed set. The model has no SQL or Python execution tool. It explains returned figures and the UI displays verified tool results. Controls include a 20-second client timeout, one retry, at most three model iterations and six successful tool results. Model text can still misstate evidence; tool results remain the numerical reference.

### Access control and correctness

Eight sharing categories cover revenue, receivables, customers, cash flow, existing debt, suppliers, expenses and bank transactions. Lender routes filter restricted fields before they reach the browser or model; customer names and invoices require customer sharing. Every new chat reads current access and sends no prior conversation to Groq. This prevents replay of revoked context, but cannot retract information already viewed; each tool does not requery consent during an in-flight request.

Independent XML reconciliation tests compare sales, open bills, principal, interest and cash movement to application calculations. API/AI tests cover access filtering and tool behaviour. Credentials stay on the backend; only the public API origin belongs in `VITE_API_BASE_URL`. Real authentication, operational controls and stronger answer validation remain production work.

<!-- pagebreak -->

## 03 / Design decisions

### Designed for two different decisions

**Mr. Kulkarni, the owner:** show sales, collections, cash and an interactive loan planner in plain language, using ₹ and lakh. Collection details help decide whom to call; the planner makes monthly payments visible. The assistant is prompted to answer in English, Hindi or Marathi. Sharing controls make lender access an explicit owner choice.

**Ms. Iyer, the credit officer:** lead with a compact credit summary, concentration, debt, liquidity and evidence gaps. Provide detail and a way to request unshared categories, supporting her roughly 20-minute review. Both portals use the same financial functions, with lender output limited by consent.

![AI answer flow: question, membership and consent checks, permitted tools, deterministic results, explanation and visible evidence.](docs/assets/ai-answer-flow.png)

### Choices and tradeoffs

| Choice | Reason and consequence |
| --- | --- |
| Structured tools over document-only retrieval | Exact sums, joins and invoice matching need reproducible functions. Unsupported questions require more data or a new validated tool. |
| Relational storage over a knowledge graph | Vouchers, ledgers and bill references have explicit relationships. SQL supports reconciliation without another storage system. |
| One shared financial engine | Owner, lender and AI use the same calculations. Authorization changes visibility, not the formula. |
| Category-level sharing | Eight categories make disclosure manageable. This is coarser than per-invoice access; production may need finer controls. |
| Fresh context for each AI question | Avoids leaking earlier shared data through chat replay after revocation, at the cost of conversational continuity. |
| Scenario planner, human credit decision | Makes assumed rate, tenure and funding split visible while leaving verification and judgment to the lender. |

### What we deliberately leave out

No overdue labels without payment terms; no formal DSCR without a defensible cash-available-for-debt-service measure; no invented reason for June's decline; no recurring-seasonality claim from one 12-month window; and no automatic approval. Demo persona login is not production authentication. Current routes target one application, matching the challenge scope.

### What we would test next

- **With the owner:** can he choose the first collection calls, explain the EMI's impact, and predict what the lender sees after granting or revoking access? Check Hindi and Marathi explanations with native speakers.
- **With the lender:** can she identify concentration, distinguish invoice age from overdue status, trace figures to evidence, and state missing documents within 20 minutes?
- **With the system:** test mid-request revocation, malicious instructions in questions or source data, cross-application access, model-versus-tool numerical consistency and provider failures.

### Source and document parity

Evidence: `docs/shree_ganesh_polymers_tally.xml`, the supplied Horizon Product Challenge brief, `backend/app/finance.py`, `backend/app/ai.py`, `backend/app/main.py` and `backend/tests/`. See `docs/FINANCIAL_METHODOLOGY.md` for calculations and `docs/DEPLOYMENT.md` for deployment notes.

