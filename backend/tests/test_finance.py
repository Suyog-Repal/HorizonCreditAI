from collections import defaultdict
from decimal import Decimal
import pytest
from defusedxml import ElementTree as ET
from sqlalchemy import func, select
from app.models import Voucher, VoucherEntry, Ledger
from app.ingestion import import_xml, paise
from app.finance import revenue, receivables, cash_flow, debt, emi, affordability
from conftest import XML


def test_import_and_signs(db):
    assert db.scalar(select(func.count(Voucher.id))) == 761
    assert import_xml(db, XML, 1)["status"] == "unchanged"
    assert db.scalar(select(func.count(Voucher.id))) == 761
    loan = db.scalar(select(Ledger).where(Ledger.parent == "Secured Loans"))
    bank = db.scalar(select(Ledger).where(Ledger.parent == "Bank Accounts"))
    assert loan.opening_paise == 280000000
    assert bank.opening_paise == -245000000
    sale = db.scalar(select(Voucher).where(Voucher.kind == "Sales"))
    assert sale.entries[0].amount_paise < 0
    assert sale.entries[0].allocations[0].amount_paise < 0


def test_changed_import_does_not_replace_existing_records(db, tmp_path):
    changed = tmp_path / "changed.xml"
    changed.write_bytes(XML.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="import refused"):
        import_xml(db, changed, 1)
    assert db.scalar(select(func.count(Voucher.id))) == 761


def test_reconcile_revenue_and_receivables_independently(db):
    root = ET.parse(XML).getroot()
    monthly = defaultdict(int)
    bills = defaultdict(int)
    for v in root.findall(".//VOUCHER"):
        kind = v.get("VCHTYPE")
        if kind == "Sales":
            monthly[v.findtext("DATE")[:6]] += sum(paise(x.findtext("AMOUNT")) for x in v.findall("ALLINVENTORYENTRIES.LIST"))
        if kind in ("Sales", "Receipt"):
            for entry in list(v.findall("LEDGERENTRIES.LIST")) + list(v.findall("ALLLEDGERENTRIES.LIST")):
                for bill in entry.findall("BILLALLOCATIONS.LIST"):
                    bills[(entry.findtext("LEDGERNAME"), bill.findtext("NAME"))] += paise(bill.findtext("AMOUNT"))
    r = revenue(db,1)
    assert {m["month"].replace("-", ""): paise(m["amount"]) for m in r["monthly"]} == monthly
    assert paise(r["total"]) == sum(monthly.values())
    a = receivables(db,1)
    assert paise(a["total"]) == -sum(v for v in bills.values() if v < 0)
    assert a["outstanding_count"] == len([v for v in bills.values() if v < 0])
    assert paise(a["total"]) == sum(paise(x) for x in a["ageing"].values())
    # Receipts close exact references; open invoices in this export have no matched receipt.
    assert any(v == 0 for v in bills.values())


def test_reconcile_debt_and_cash(db):
    root = ET.parse(XML).getroot()
    principal = interest = inflow = outflow = 0
    for v in root.findall(".//VOUCHER"):
        kind = v.get("VCHTYPE")
        for e in v.findall("ALLLEDGERENTRIES.LIST"):
            name, amount = e.findtext("LEDGERNAME"), paise(e.findtext("AMOUNT"))
            if kind == "Payment" and name == "Term Loan - Sahyadri Co-op Bank": principal -= amount
            if kind == "Payment" and name == "Interest on Term Loan": interest -= amount
            if name == "Union Commerce Bank - CA 4417":
                if kind == "Receipt": inflow -= amount
                if kind == "Payment": outflow += amount
    d,c = debt(db,1),cash_flow(db,1)
    assert paise(d["principal_repaid"]) == principal
    assert paise(d["interest_paid"]) == interest
    assert paise(d["remaining_principal"]) == 280000000-principal
    assert paise(c["closing"]) == 249800000+inflow-outflow


def test_emi_and_affordability(db):
    assert emi(Decimal("4500000"),Decimal("12"),60)["emi"] == "100100.01"
    assert emi(Decimal("120000"),Decimal(0),12)["emi"] == "10000.00"
    a = affordability(db,1,Decimal("4500000"),Decimal("12"),60)
    assert a["funding"]["machine_price"] == "6000000.00"
    assert a["funding"]["owner_contribution"] == "1500000.00"
    assert Decimal(a["combined_monthly_service"]) == Decimal(a["existing_average_monthly_service"]) + Decimal(a["loan"]["emi"])
