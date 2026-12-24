"""Opt-in Neon integration test. Creates and retains an isolated schema; never drops records."""
import hashlib
import os
import secrets
from collections import defaultdict
from pathlib import Path
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.orm import Session
from defusedxml import ElementTree as ET
from app.config import ROOT, normalize_database_url
from app.models import User, Business, LoanApplication, Permission, Ledger, Voucher, VoucherEntry, InvoiceAllocation, InventoryItem, InventoryEntry, Customer, Supplier
from app.ingestion import import_xml, paise
from app.finance import revenue, receivables, cash_flow, debt
from app.main import app, get_db
from app.seed import CATEGORIES

XML = ROOT / "docs" / "shree_ganesh_polymers_tally.xml"


@pytest.fixture(scope="module")
def postgres_db():
    raw_url = os.getenv("TEST_DATABASE_URL")
    if not raw_url:
        pytest.skip("Set TEST_DATABASE_URL to a direct PostgreSQL URL for isolated schema testing")
    engine = create_engine(normalize_database_url(raw_url), pool_pre_ping=True)
    if engine.dialect.name != "postgresql":
        raise AssertionError("TEST_DATABASE_URL must use PostgreSQL")
    schema = "horizon_verify_" + secrets.token_hex(5)
    with engine.begin() as connection:
        connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
    print("isolated_test_schema=" + schema)
    with engine.connect() as connection:
        connection.exec_driver_sql(f'SET search_path TO "{schema}"')
        connection.commit()
        config = Config(str(ROOT / "backend" / "alembic.ini"))
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
        connection.commit()
        with Session(bind=connection) as db:
            owner = User(name="Owner", role="owner", token_hash=hashlib.sha256(b"postgres-owner-test").hexdigest())
            lender = User(name="Lender", role="lender", token_hash=hashlib.sha256(b"postgres-lender-test").hexdigest())
            db.add_all([owner, lender]); db.flush()
            business = Business(name="Shree Ganesh Polymers", owner_id=owner.id)
            db.add(business); db.flush()
            loan = LoanApplication(business_id=business.id, lender_id=lender.id, principal_paise=450000000, purpose="Machine")
            db.add(loan); db.flush()
            db.add_all([Permission(application_id=loan.id, category=category, granted=False) for category in CATEGORIES])
            db.commit()
            yield db, schema
    engine.dispose()


def test_postgres_import_reconciliation_and_consent(postgres_db):
    db, schema = postgres_db
    result = import_xml(db, XML, 1)
    assert result["vouchers"] == 761
    assert import_xml(db, XML, 1)["status"] == "unchanged"
    root = ET.parse(XML).getroot()
    expected = {
        "ledgers": len(root.findall(".//LEDGER")),
        "vouchers": len(root.findall(".//VOUCHER")),
        "voucher_entries": sum(len(v.findall("LEDGERENTRIES.LIST")) + len(v.findall("ALLLEDGERENTRIES.LIST")) for v in root.findall(".//VOUCHER")),
        "invoice_allocations": len(root.findall(".//BILLALLOCATIONS.LIST")),
        "inventory_items": len(root.findall(".//STOCKITEM")),
        "inventory_entries": len(root.findall(".//VOUCHER/ALLINVENTORYENTRIES.LIST")),
    }
    models = {"ledgers": Ledger, "vouchers": Voucher, "voucher_entries": VoucherEntry, "invoice_allocations": InvoiceAllocation, "inventory_items": InventoryItem, "inventory_entries": InventoryEntry}
    for name, model in models.items():
        assert db.scalar(select(func.count(model.id))) == expected[name]
    assert db.scalar(select(func.count(Customer.id))) == 12
    assert db.scalar(select(func.count(Supplier.id))) == 4
    monthly = defaultdict(int)
    bills = defaultdict(int)
    principal = interest = receipts = payments = 0
    for voucher in root.findall(".//VOUCHER"):
        kind = voucher.get("VCHTYPE")
        if kind == "Sales":
            monthly[voucher.findtext("DATE")[:6]] += sum(paise(item.findtext("AMOUNT")) for item in voucher.findall("ALLINVENTORYENTRIES.LIST"))
        for entry in list(voucher.findall("LEDGERENTRIES.LIST")) + list(voucher.findall("ALLLEDGERENTRIES.LIST")):
            name = entry.findtext("LEDGERNAME")
            amount = paise(entry.findtext("AMOUNT"))
            for bill in entry.findall("BILLALLOCATIONS.LIST"):
                bills[(name, bill.findtext("NAME"))] += paise(bill.findtext("AMOUNT"))
            if kind == "Payment" and name == "Term Loan - Sahyadri Co-op Bank": principal -= amount
            if kind == "Payment" and name == "Interest on Term Loan": interest -= amount
            if name == "Union Commerce Bank - CA 4417":
                if kind == "Receipt": receipts -= amount
                if kind == "Payment": payments += amount
    r, a, c, d = revenue(db, 1), receivables(db, 1), cash_flow(db, 1), debt(db, 1)
    assert paise(r["total"]) == sum(monthly.values())
    assert {m["month"].replace("-", ""): paise(m["amount"]) for m in r["monthly"]} == monthly
    assert paise(a["total"]) == -sum(amount for amount in bills.values() if amount < 0)
    assert paise(d["principal_repaid"]) == principal
    assert paise(d["interest_paid"]) == interest
    assert paise(c["closing"]) == 249800000 + receipts - payments
    app.dependency_overrides[get_db] = lambda: db
    try:
        with TestClient(app) as client:
            assert client.get("/api/health/ready").status_code == 200
            owner = {"Authorization": "Bearer postgres-owner-test"}
            lender = {"Authorization": "Bearer postgres-lender-test"}
            assert client.get("/api/applications/1/revenue", headers=lender).status_code == 403
            assert client.put("/api/applications/1/permissions/revenue", headers=owner, json={"granted": True}).status_code == 200
            assert client.get("/api/applications/1/revenue", headers=lender).status_code == 200
            assert client.put("/api/applications/1/permissions/revenue", headers=owner, json={"granted": False}).status_code == 200
            assert client.get("/api/applications/1/revenue", headers=lender).status_code == 403
    finally:
        app.dependency_overrides.clear()
