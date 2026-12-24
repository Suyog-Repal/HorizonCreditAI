import hashlib
import os
import sys
from pathlib import Path
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DATABASE_URL", "sqlite://")
from app.db import Base
from app.models import User, Business, LoanApplication, Permission
from app.seed import CATEGORIES
from app.ingestion import import_xml

XML = Path(__file__).resolve().parents[2] / "docs" / "shree_ganesh_polymers_tally.xml"


@pytest.fixture
def db(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path/'test.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    with Session() as session:
        owner = User(name="Owner", role="owner", token_hash=hashlib.sha256(b"owner-token").hexdigest())
        lender = User(name="Lender", role="lender", token_hash=hashlib.sha256(b"lender-token").hexdigest())
        session.add_all([owner,lender]); session.flush()
        business = Business(name="Shree Ganesh Polymers", owner_id=owner.id)
        session.add(business); session.flush()
        app = LoanApplication(business_id=business.id, lender_id=lender.id, principal_paise=450000000, purpose="Machine")
        session.add(app); session.flush()
        session.add_all([Permission(application_id=app.id, category=c, granted=False) for c in CATEGORIES])
        session.commit()
        import_xml(session, XML, business.id)
        yield session
    engine.dispose()
