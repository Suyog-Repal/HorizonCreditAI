"""Import the supplied Tally export without altering Tally's signed amounts."""
import hashlib
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from defusedxml import ElementTree as ET
from sqlalchemy.orm import Session
from .models import Business, Ledger, Customer, Supplier, Voucher, VoucherEntry, InvoiceAllocation, InventoryItem, InventoryEntry


def paise(value: str | None) -> int:
    return int((Decimal((value or "0").strip()) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def import_xml(db: Session, path: str | Path, business_id: int) -> dict:
    path = Path(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    business = db.get(Business, business_id)
    if not business:
        raise ValueError("Business does not exist")
    root = ET.parse(path).getroot()
    masters = root.findall(".//LEDGER")
    vouchers = root.findall(".//VOUCHER")
    if not masters or not vouchers:
        raise ValueError("Tally export lacks ledgers or vouchers")
    existing = {
        "vouchers": db.query(Voucher).filter_by(business_id=business_id).count(),
        "ledgers": db.query(Ledger).filter_by(business_id=business_id).count(),
        "stock_items": db.query(InventoryItem).filter_by(business_id=business_id).count(),
        "customers": db.query(Customer).filter_by(business_id=business_id).count(),
        "suppliers": db.query(Supplier).filter_by(business_id=business_id).count(),
    }
    if any(existing.values()):
        if business.import_hash == digest and existing["vouchers"] == len(vouchers) and existing["ledgers"] == len(masters) and existing["stock_items"] == len(root.findall(".//STOCKITEM")):
            return {"status": "unchanged", **existing}
        raise ValueError("Existing accounting records differ from this XML; import refused without deleting records")
    ledger_map = {}
    for node in masters:
        obj = Ledger(business_id=business_id, name=node.get("NAME"), parent=node.findtext("PARENT") or "", opening_paise=paise(node.findtext("OPENINGBALANCE")))
        db.add(obj)
        db.flush()
        ledger_map[obj.name] = obj.id
        if obj.parent == "Sundry Debtors":
            db.add(Customer(business_id=business_id, ledger_id=obj.id, name=obj.name))
        elif obj.parent == "Sundry Creditors":
            db.add(Supplier(business_id=business_id, ledger_id=obj.id, name=obj.name))
    item_map = {}
    for node in root.findall(".//STOCKITEM"):
        obj = InventoryItem(business_id=business_id, name=node.get("NAME"), unit=node.findtext("BASEUNITS"), opening_value_paise=paise(node.findtext("OPENINGVALUE")), closing_value_paise=paise(node.findtext("CLOSINGVALUE")))
        db.add(obj)
        db.flush()
        item_map[obj.name] = obj.id
    dates = []
    for node in vouchers:
        kind = node.get("VCHTYPE") or node.findtext("VOUCHERTYPENAME")
        number = node.findtext("VOUCHERNUMBER")
        day = datetime.strptime(node.findtext("DATE"), "%Y%m%d").date()
        dates.append(day)
        obj = Voucher(business_id=business_id, number=number, kind=kind, date=day, party=node.findtext("PARTYLEDGERNAME"))
        db.add(obj)
        db.flush()
        for child in node:
            if child.tag not in ("LEDGERENTRIES.LIST", "ALLLEDGERENTRIES.LIST"):
                continue
            name = child.findtext("LEDGERNAME")
            if name not in ledger_map:
                raise ValueError(f"Unknown ledger: {name}")
            entry = VoucherEntry(voucher_id=obj.id, ledger_id=ledger_map[name], amount_paise=paise(child.findtext("AMOUNT")))
            db.add(entry)
            db.flush()
            for bill in child.findall("BILLALLOCATIONS.LIST"):
                db.add(InvoiceAllocation(entry_id=entry.id, reference=bill.findtext("NAME") or "", kind=bill.findtext("BILLTYPE") or "", amount_paise=paise(bill.findtext("AMOUNT"))))
        for child in node.findall("ALLINVENTORYENTRIES.LIST"):
            name = child.findtext("STOCKITEMNAME")
            if name not in item_map:
                raise ValueError(f"Unknown stock item: {name}")
            db.add(InventoryEntry(voucher_id=obj.id, item_id=item_map[name], amount_paise=paise(child.findtext("AMOUNT")), quantity=child.findtext("ACTUALQTY")))
    business.data_as_of = max(dates)
    business.import_hash = digest
    db.commit()
    return {"status": "imported", "vouchers": len(vouchers), "ledgers": len(masters), "stock_items": len(item_map), "as_of": str(business.data_as_of)}
