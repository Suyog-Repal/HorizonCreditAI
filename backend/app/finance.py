"""All money is integer paise. Tally debit entries are negative in this export."""
from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from statistics import pstdev
from sqlalchemy import select
from sqlalchemy.orm import Session
from .models import Business, Ledger, Voucher, VoucherEntry, InvoiceAllocation, InventoryEntry


def money(paise: int) -> str:
    return str((Decimal(paise) / 100).quantize(Decimal("0.01")))


def _rows(db: Session, business_id: int):
    return db.execute(select(Voucher, VoucherEntry, Ledger).join(VoucherEntry, VoucherEntry.voucher_id == Voucher.id).join(Ledger, Ledger.id == VoucherEntry.ledger_id).where(Voucher.business_id == business_id)).all()


def revenue(db: Session, business_id: int):
    monthly, customer, sources, customer_month = defaultdict(int), defaultdict(int), defaultdict(list), defaultdict(int)
    sales_rows = db.execute(select(Voucher, InventoryEntry).join(InventoryEntry, InventoryEntry.voucher_id == Voucher.id).where(Voucher.business_id == business_id, Voucher.kind == "Sales")).all()
    for v, item in sales_rows:
            amount = item.amount_paise
            month = v.date.strftime("%Y-%m")
            monthly[month] += amount
            customer[v.party or "Unknown"] += amount
            customer_month[(v.party or "Unknown", month)] += amount
            sources[month].append(v.number)
    ordered = sorted(monthly)
    trend = []
    for i, month in enumerate(ordered):
        previous = monthly[ordered[i-1]] if i else 0
        trend.append({"month": month, "amount": money(monthly[month]), "growth_pct": str((Decimal(monthly[month]-previous) / Decimal(previous) * 100).quantize(Decimal("0.01"))) if previous else None, "sources": sources[month]})
    total = sum(monthly.values())
    top = sorted(customer.items(), key=lambda x: x[1], reverse=True)[:3]
    declines = []
    for i in range(1, len(ordered)):
        previous, month = ordered[i-1], ordered[i]
        if monthly[month] < monthly[previous]:
            drops = sorted(((name, customer_month[(name, previous)] - customer_month[(name, month)]) for name in customer), key=lambda x: x[1], reverse=True)
            declines.append({"month": month, "previous_month": previous, "change": money(monthly[month]-monthly[previous]), "largest_customer_reductions": [{"name": name, "reduction": money(amount)} for name, amount in drops[:3] if amount > 0], "sources": sources[month] + sources[previous]})
    return {"monthly": trend, "total": money(total), "average_monthly": money(total // len(ordered)) if ordered else "0.00", "annual_by_calendar_year": {year: money(sum(value for month, value in monthly.items() if month.startswith(year))) for year in sorted({m[:4] for m in monthly})}, "quarterly": {f"{month[:4]}-Q{(int(month[5:7])-1)//3+1}": money(sum(value for m,value in monthly.items() if m[:4] == month[:4] and (int(m[5:7])-1)//3 == (int(month[5:7])-1)//3)) for month in ordered}, "seasonality_note": "Only one 12-month period is available; repeating seasonal patterns cannot be established.", "declines": declines, "top_customers": [{"name": n, "revenue": money(a)} for n, a in top], "top_three_pct": str((Decimal(sum(a for _, a in top)) / Decimal(total) * 100).quantize(Decimal("0.01"))) if total else None, "volatility_pct": str((Decimal(str(pstdev(monthly.values()))) / Decimal(total / len(ordered)) * 100).quantize(Decimal("0.01"))) if ordered and total else None, "customer_revenue": [{"name": n, "revenue": money(a)} for n, a in sorted(customer.items(), key=lambda x: x[1], reverse=True)], "method": "Sales inventory amounts, excluding GST; calendar months. Customer movement describes contribution, not a cause."}


def receivables(db: Session, business_id: int):
    rows = db.execute(select(Voucher, Ledger, InvoiceAllocation).join(VoucherEntry, VoucherEntry.voucher_id == Voucher.id).join(Ledger, Ledger.id == VoucherEntry.ledger_id).join(InvoiceAllocation, InvoiceAllocation.entry_id == VoucherEntry.id).where(Voucher.business_id == business_id, Ledger.parent == "Sundry Debtors")).all()
    refs, payments = {}, defaultdict(list)
    for v, l, a in rows:
        key = (l.name, a.reference)
        record = refs.setdefault(key, {"balance": 0, "invoice_date": None, "invoice_amount": 0, "sources": []})
        record["balance"] += a.amount_paise
        record["sources"].append(v.number)
        if v.kind == "Sales" and a.kind == "New Ref":
            record["invoice_date"] = v.date
            record["invoice_amount"] += -a.amount_paise
        elif v.kind == "Receipt" and a.kind == "Agst Ref":
            payments[key].append((v.date, a.amount_paise, v.number))
    as_of = db.get(Business, business_id).data_as_of or date.today()
    invoices, customers, ageing = [], defaultdict(int), {"0-30": 0, "31-60": 0, "61-90": 0, "90+": 0}
    durations = defaultdict(list)
    for (name, ref), rec in refs.items():
        invoice_date = rec["invoice_date"]
        if invoice_date:
            for paid_date, amount, _ in payments[(name, ref)]:
                durations[name].append((paid_date - invoice_date).days)
        if rec["balance"] >= 0:
            continue
        outstanding = -rec["balance"]
        days = max(0, (as_of - invoice_date).days) if invoice_date else None
        bucket = "0-30" if days is not None and days <= 30 else "31-60" if days is not None and days <= 60 else "61-90" if days is not None and days <= 90 else "90+"
        if days is not None:
            ageing[bucket] += outstanding
        customers[name] += outstanding
        invoices.append({"customer": name, "reference": ref, "invoice_date": str(invoice_date) if invoice_date else None, "age_days": days, "outstanding": money(outstanding), "sources": rec["sources"]})
    invoices.sort(key=lambda x: (x["age_days"] or 0, Decimal(x["outstanding"])), reverse=True)
    return {"as_of": str(as_of), "total": money(sum(customers.values())), "outstanding_count": len(invoices), "ageing": {k: money(v) for k, v in ageing.items()}, "customers": [{"name": n, "outstanding": money(a), "average_payment_days": round(sum(durations[n])/len(durations[n]), 1) if durations[n] else None} for n, a in sorted(customers.items(), key=lambda x: x[1], reverse=True)], "invoices": invoices, "method": "Signed New Ref and Agst Ref allocations matched by customer and exact bill reference. Age is not contractual overdue status."}


def cash_flow(db: Session, business_id: int, include_bank: bool = False):
    months = defaultdict(lambda: {"inflow": 0, "outflow": 0, "sources": []})
    account_movement = defaultdict(int)
    for v, e, l in _rows(db, business_id):
        if v.kind not in ("Receipt", "Payment") or l.parent not in ("Bank Accounts", "Cash-in-Hand"):
            continue
        m = months[v.date.strftime("%Y-%m")]
        if v.kind == "Receipt":
            m["inflow"] += -e.amount_paise
            account_movement[l.name] -= e.amount_paise
        else:
            m["outflow"] += e.amount_paise
            account_movement[l.name] -= e.amount_paise
        m["sources"].append(v.number)
    ledgers = db.scalars(select(Ledger).where(Ledger.business_id == business_id, Ledger.parent.in_(["Bank Accounts", "Cash-in-Hand"]))).all()
    opening = -sum(l.opening_paise for l in ledgers)
    running = opening
    results = []
    for month, values in sorted(months.items()):
        start = running
        running += values["inflow"] - values["outflow"]
        results.append({"month": month, "inflow": money(values["inflow"]), "outflow": money(values["outflow"]), "net": money(values["inflow"] - values["outflow"]), "opening": money(start), "closing": money(running), "sources": values["sources"] if include_bank else []})
    result = {"opening": money(opening), "closing": money(running), "monthly": results, "method": "Receipt and Payment cash/bank ledger entries, opening balance reversed from Tally debit sign. Closing is derived, not independently verified."}
    if include_bank:
        result["accounts"] = [{"name": l.name, "opening": money(-l.opening_paise), "closing": money(-l.opening_paise + account_movement[l.name])} for l in ledgers]
    return result


def debt(db: Session, business_id: int):
    loans = db.scalars(select(Ledger).where(Ledger.business_id == business_id, Ledger.parent == "Secured Loans")).all()
    loan_names = {l.name for l in loans}
    principal = interest = 0
    monthly = defaultdict(int)
    sources = []
    for v, e, l in _rows(db, business_id):
        if v.kind != "Payment":
            continue
        if l.name in loan_names:
            principal += -e.amount_paise
        elif l.name == "Interest on Term Loan":
            interest += -e.amount_paise
        else:
            continue
        monthly[v.date.strftime("%Y-%m")] += -e.amount_paise
        sources.append(v.number)
    opening = sum(l.opening_paise for l in loans)
    return {"opening": money(opening), "principal_repaid": money(principal), "interest_paid": money(interest), "remaining_principal": money(opening-principal), "monthly_servicing": [{"month": k, "amount": money(v)} for k, v in sorted(monthly.items())], "average_monthly_servicing": money(sum(monthly.values()) // len(monthly)) if monthly else "0.00", "sources": sources, "method": "Secured Loans opening credit less debit principal entries in Payment vouchers; interest tracked separately."}


def operations(db: Session, business_id: int, allowed: set[str]):
    """Return only requested ledger categories; no cross-category voucher disclosure."""
    grouped = defaultdict(lambda: {"amount": 0, "sources": []})
    bank = []
    for v, e, l in _rows(db, business_id):
        category = None
        if v.kind == "Payment" and l.parent == "Sundry Creditors":
            category = "suppliers"
        elif v.kind == "Purchase" and l.parent == "Purchase Accounts":
            category = "suppliers"
        elif v.kind == "Payment" and l.parent in ("Direct Expenses", "Indirect Expenses") and l.name != "Interest on Term Loan":
            category = "expenses"
        if category and category in allowed:
            record = grouped[(category, l.name)]
            record["amount"] += abs(e.amount_paise)
            record["sources"].append(v.number)
        if "bank_transactions" in allowed and v.kind in ("Receipt", "Payment") and l.parent in ("Bank Accounts", "Cash-in-Hand"):
            bank.append({"date": str(v.date), "voucher": v.number, "account": l.name, "type": v.kind, "amount": money(abs(e.amount_paise))})
    result = {category: [{"ledger": name, "amount": money(value["amount"]), "sources": value["sources"]} for (cat, name), value in grouped.items() if cat == category] for category in ("suppliers", "expenses") if category in allowed}
    if "bank_transactions" in allowed:
        result["bank_transactions"] = sorted(bank, key=lambda x: x["date"], reverse=True)
    return result


def emi(principal: Decimal, annual_rate: Decimal, months: int):
    if principal <= 0 or annual_rate < 0 or months < 1 or months > 360:
        raise ValueError("Principal, annual rate, or tenure out of range")
    rate = annual_rate / Decimal(1200)
    monthly = principal / months if not rate else principal * rate * (1 + rate) ** months / ((1 + rate) ** months - 1)
    monthly = monthly.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total = monthly * months
    return {"principal": str(principal), "annual_rate_pct": str(annual_rate), "months": months, "emi": str(monthly), "total_repayment": str(total), "total_interest": str(total-principal), "assumption": "Hypothetical reducing balance loan; excludes fees and insurance."}


def affordability(db: Session, business_id: int, principal: Decimal, rate: Decimal, months: int):
    loan = emi(principal, rate, months)
    machine_price = (principal / Decimal("0.75")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    owner_contribution = machine_price - principal
    cash = cash_flow(db, business_id)
    existing = debt(db, business_id)
    flows = [Decimal(m["net"]) for m in cash["monthly"]]
    avg = sum(flows) / len(flows) if flows else Decimal(0)
    proposed = Decimal(loan["emi"])
    stressed = (sum((Decimal(m["inflow"]) * Decimal("0.8") - Decimal(m["outflow"]) for m in cash["monthly"]), Decimal(0)) / len(flows) if flows else Decimal(0)) - proposed
    return {"loan": loan, "funding": {"machine_price": str(machine_price), "owner_contribution": str(owner_contribution), "owner_contribution_pct": "25", "assumption": "Assumed machine price with 75% loan funding and 25% owner contribution; verify with a supplier quotation and evidence of available owner funds."}, "existing_average_monthly_service": existing["average_monthly_servicing"], "combined_monthly_service": str((Decimal(existing["average_monthly_servicing"]) + proposed).quantize(Decimal("0.01"))), "historical_average_net_cash_flow": str(avg.quantize(Decimal("0.01"))), "estimated_after_new_emi": str((avg-proposed).quantize(Decimal("0.01"))), "stress_20pct_lower_inflows": str(stressed.quantize(Decimal("0.01"))), "method": "Historical cash movement less hypothetical EMI; illustrative liquidity proxy, not formal DSCR or forecast."}
