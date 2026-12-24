import hashlib
import secrets
from pathlib import Path
from sqlalchemy import select
from .db import SessionLocal
from .models import User, Business, LoanApplication, Permission
from .ingestion import import_xml

CATEGORIES = ("revenue", "customers", "receivables", "cash_flow", "bank_transactions", "existing_debt", "suppliers", "expenses")


def seed(path: str | Path, tokens: dict[str, str] | None = None):
    tokens = tokens or {"owner": secrets.token_urlsafe(32), "lender": secrets.token_urlsafe(32)}
    created_tokens = {}
    with SessionLocal() as db:
        users = {}
        for role, name in (("owner", "Mr. Kulkarni"), ("lender", "Ms. Iyer")):
            user = db.scalar(select(User).where(User.role == role))
            if not user:
                user = User(name=name, role=role, token_hash=hashlib.sha256(tokens[role].encode()).hexdigest())
                db.add(user)
                db.flush()
                created_tokens[role] = tokens[role]
            users[role] = user
        business = db.scalar(select(Business).where(Business.name == "Shree Ganesh Polymers"))
        if not business:
            business = Business(name="Shree Ganesh Polymers", owner_id=users["owner"].id)
            db.add(business)
            db.flush()
        app = db.scalar(select(LoanApplication).where(LoanApplication.business_id == business.id))
        if not app:
            app = LoanApplication(business_id=business.id, lender_id=users["lender"].id, principal_paise=450000000, purpose="New moulding machine")
            db.add(app)
            db.flush()
        for category in CATEGORIES:
            if not db.scalar(select(Permission).where(Permission.application_id == app.id, Permission.category == category)):
                db.add(Permission(application_id=app.id, category=category, granted=False))
        db.commit()
        result = import_xml(db, path, business.id)
    return created_tokens, result


if __name__ == "__main__":
    import os
    import sys
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "docs" / "shree_ganesh_polymers_tally.xml"
    tokens, result = seed(source)
    print(result)
    if os.getenv("APP_ENV", "development").lower() != "production":
        for role, token in tokens.items():
            print(f"Demo {role} token:", token)
