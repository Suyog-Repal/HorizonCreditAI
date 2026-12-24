import hashlib
import os
import secrets
from decimal import Decimal
from pathlib import Path
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from .db import SessionLocal
from .config import cors_origins, demo_enabled
from .models import User, UserSession, Business, LoanApplication, Permission, InformationRequest, Conversation, ChatMessage, AuditLog
from .seed import CATEGORIES
from .finance import revenue, receivables, cash_flow, debt, affordability, operations
from .ai import chat

app = FastAPI(title="Horizon Credit AI", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=cors_origins(), allow_origin_regex=r"https://[A-Za-z0-9-]+\.vercel\.app", allow_credentials=False, allow_methods=["GET", "POST", "PUT"], allow_headers=["Authorization", "Content-Type"])

@app.middleware("http")
async def no_cache(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


def get_db():
    with SessionLocal() as db:
        yield db


def current_user(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Bearer token required")
    token_hash = hashlib.sha256(authorization[7:].encode()).hexdigest()
    user = db.scalar(select(User).join(UserSession, UserSession.user_id == User.id).where(UserSession.token_hash == token_hash, UserSession.expires_at > datetime.now(timezone.utc)))
    if not user:
        # Preserve existing seed-issued and pre-migration sessions.
        user = db.scalar(select(User).where(User.token_hash == token_hash))
    if not user:
        raise HTTPException(401, "Invalid session")
    return user


def context(app_id: int, user: User, db: Session):
    loan = db.get(LoanApplication, app_id)
    if not loan:
        raise HTTPException(404, "Application not found")
    business = db.get(Business, loan.business_id)
    if not ((user.role == "owner" and business.owner_id == user.id) or (user.role == "lender" and loan.lender_id == user.id)):
        raise HTTPException(403, "Application access denied")
    allowed = set(CATEGORIES) if user.role == "owner" else {p.category for p in db.scalars(select(Permission).where(Permission.application_id == app_id, Permission.granted == True)).all()}
    return loan, business, allowed


def require(allowed: set[str], *categories: str):
    if not set(categories).issubset(allowed):
        raise HTTPException(403, "Owner has not shared: " + ", ".join(sorted(set(categories)-allowed)))


@app.get("/api/health")
def health():
    return {"status": "ok", "ai_available": bool(os.getenv("GROQ_API_KEY")), "model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")}


@app.get("/api/health/live")
def health_live():
    return {"status": "ok"}


@app.get("/api/health/ready")
def health_ready(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        current = db.execute(text("SELECT version_num FROM alembic_version LIMIT 1")).scalar_one_or_none()
    except SQLAlchemyError:
        raise HTTPException(503, "Database or migrations unavailable")
    expected = ScriptDirectory.from_config(Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))).get_current_head()
    if current != expected:
        raise HTTPException(503, "Database migration is not current")
    return {"status": "ready"}


@app.post("/api/demo-login/{role}")
def demo_login(role: str, db: Session = Depends(get_db)):
    if not demo_enabled():
        raise HTTPException(404, "Demo login disabled")
    if role not in ("owner", "lender"):
        raise HTTPException(400, "Unknown demo persona")
    user = db.scalar(select(User).where(User.role == role))
    if not user:
        raise HTTPException(503, "Run the XML seed script first")
    token = secrets.token_urlsafe(32)
    db.add(UserSession(token_hash=hashlib.sha256(token.encode()).hexdigest(), user_id=user.id, expires_at=datetime.now(timezone.utc) + timedelta(hours=24)))
    db.commit()
    return {"token": token, "role": role, "name": user.name, "demo_only": True}


@app.get("/api/applications/1")
def application(db: Session = Depends(get_db), user: User = Depends(current_user)):
    loan, business, allowed = context(1, user, db)
    return {"id": loan.id, "business": business.name, "as_of": business.data_as_of, "principal": str(Decimal(loan.principal_paise)/100), "purpose": loan.purpose, "status": loan.status, "role": user.role, "shared_categories": sorted(allowed) if user.role == "lender" else None}


@app.get("/api/applications/1/revenue")
def revenue_api(db: Session = Depends(get_db), user: User = Depends(current_user)):
    loan, _, allowed = context(1, user, db)
    require(allowed, "revenue")
    data = revenue(db, loan.business_id)
    if user.role == "lender" and "customers" not in allowed:
        data.pop("top_customers", None)
        data.pop("customer_revenue", None)
        data.pop("top_three_pct", None)
        for decline in data["declines"]:
            decline.pop("largest_customer_reductions", None)
    return data


@app.get("/api/applications/1/receivables")
def receivables_api(db: Session = Depends(get_db), user: User = Depends(current_user)):
    loan, _, allowed = context(1, user, db)
    require(allowed, "receivables")
    data = receivables(db, loan.business_id)
    if user.role == "lender" and "customers" not in allowed:
        data.pop("customers", None)
        data.pop("invoices", None)
    return data


@app.get("/api/applications/1/cash-flow")
def cash_api(db: Session = Depends(get_db), user: User = Depends(current_user)):
    loan, _, allowed = context(1, user, db)
    require(allowed, "cash_flow")
    return cash_flow(db, loan.business_id, include_bank="bank_transactions" in allowed)


@app.get("/api/applications/1/debt")
def debt_api(db: Session = Depends(get_db), user: User = Depends(current_user)):
    loan, _, allowed = context(1, user, db)
    require(allowed, "existing_debt")
    return debt(db, loan.business_id)


@app.get("/api/applications/1/operations")
def operations_api(db: Session = Depends(get_db), user: User = Depends(current_user)):
    loan, _, allowed = context(1, user, db)
    return operations(db, loan.business_id, allowed)


class LoanInput(BaseModel):
    principal: Decimal = Field(default=Decimal("4500000"), gt=0, le=Decimal("100000000"))
    annual_rate_pct: Decimal = Field(default=Decimal("12"), ge=0, le=50)
    months: int = Field(default=60, ge=1, le=360)


@app.post("/api/applications/1/loan-plan")
def loan_plan(data: LoanInput, db: Session = Depends(get_db), user: User = Depends(current_user)):
    loan, _, allowed = context(1, user, db)
    if user.role == "lender":
        require(allowed, "cash_flow", "existing_debt")
    return affordability(db, loan.business_id, data.principal, data.annual_rate_pct, data.months)


@app.get("/api/applications/1/permissions")
def permissions(db: Session = Depends(get_db), user: User = Depends(current_user)):
    context(1, user, db)
    return [{"category": p.category, "granted": p.granted} for p in db.scalars(select(Permission).where(Permission.application_id == 1)).all()]


class PermissionInput(BaseModel):
    granted: bool


@app.put("/api/applications/1/permissions/{category}")
def set_permission(category: str, data: PermissionInput, db: Session = Depends(get_db), user: User = Depends(current_user)):
    context(1, user, db)
    if user.role != "owner":
        raise HTTPException(403, "Only owner can change sharing")
    perm = db.scalar(select(Permission).where(Permission.application_id == 1, Permission.category == category))
    if not perm:
        raise HTTPException(404, "Category not found")
    perm.granted = data.granted
    for request in db.scalars(select(InformationRequest).where(InformationRequest.application_id == 1, InformationRequest.category == category)).all():
        request.status = "shared" if data.granted else "pending"
    db.add(AuditLog(user_id=user.id, application_id=1, action="sharing_changed", detail=f"{category}: {data.granted}"))
    db.commit()
    return {"category": category, "granted": data.granted}


@app.get("/api/applications/1/requests")
def requests(db: Session = Depends(get_db), user: User = Depends(current_user)):
    context(1, user, db)
    return [{"id": r.id, "category": r.category, "message": r.message, "status": r.status} for r in db.scalars(select(InformationRequest).where(InformationRequest.application_id == 1).order_by(InformationRequest.created_at.desc())).all()]


class RequestInput(BaseModel):
    category: str
    message: str = Field(min_length=3, max_length=500)


@app.post("/api/applications/1/requests")
def create_request(data: RequestInput, db: Session = Depends(get_db), user: User = Depends(current_user)):
    context(1, user, db)
    if user.role != "lender" or data.category not in CATEGORIES:
        raise HTTPException(403, "Lender request required")
    request = InformationRequest(application_id=1, category=data.category, message=data.message)
    db.add(request)
    db.add(AuditLog(user_id=user.id, application_id=1, action="request_created", detail=data.category))
    db.commit()
    return {"id": request.id, "status": request.status}


class ChatInput(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


@app.post("/api/applications/1/chat")
def chat_api(data: ChatInput, db: Session = Depends(get_db), user: User = Depends(current_user)):
    loan, _, allowed = context(1, user, db)
    result = chat(db, loan.business_id, user.role, data.question, allowed)
    # No prior conversation is sent to Groq; revocation cannot leak through old context.
    convo = Conversation(application_id=1, user_id=user.id)
    db.add(convo)
    db.flush()
    db.add_all([ChatMessage(conversation_id=convo.id, role="user", content=data.question), ChatMessage(conversation_id=convo.id, role="assistant", content=result["answer"])])
    db.commit()
    return result
