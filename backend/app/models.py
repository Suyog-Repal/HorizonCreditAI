from datetime import datetime, date, timezone
from sqlalchemy import String, Integer, BigInteger, Date, DateTime, ForeignKey, UniqueConstraint, Index, Boolean, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base


def now_utc():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(20))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)


class UserSession(Base):
    __tablename__ = "user_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Business(Base):
    __tablename__ = "businesses"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    data_as_of: Mapped[date | None] = mapped_column(Date)
    import_hash: Mapped[str | None] = mapped_column(String(64))


class LoanApplication(Base):
    __tablename__ = "loan_applications"
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"))
    lender_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    principal_paise: Mapped[int] = mapped_column(BigInteger)
    purpose: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(30), default="under_review")


class Ledger(Base):
    __tablename__ = "ledgers"
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"))
    name: Mapped[str] = mapped_column(String(200))
    parent: Mapped[str] = mapped_column(String(100))
    opening_paise: Mapped[int] = mapped_column(BigInteger, default=0)
    __table_args__ = (UniqueConstraint("business_id", "name"),)


class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"))
    ledger_id: Mapped[int] = mapped_column(ForeignKey("ledgers.id"), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    __table_args__ = (UniqueConstraint("business_id", "name"),)


class Supplier(Base):
    __tablename__ = "suppliers"
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"))
    ledger_id: Mapped[int] = mapped_column(ForeignKey("ledgers.id"), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    __table_args__ = (UniqueConstraint("business_id", "name"),)


class Voucher(Base):
    __tablename__ = "vouchers"
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"))
    number: Mapped[str] = mapped_column(String(100))
    kind: Mapped[str] = mapped_column(String(40))
    date: Mapped[date] = mapped_column(Date, index=True)
    party: Mapped[str | None] = mapped_column(String(200))
    entries: Mapped[list["VoucherEntry"]] = relationship(cascade="all, delete-orphan")
    items: Mapped[list["InventoryEntry"]] = relationship(cascade="all, delete-orphan")
    __table_args__ = (UniqueConstraint("business_id", "kind", "number"),)


class VoucherEntry(Base):
    __tablename__ = "voucher_entries"
    id: Mapped[int] = mapped_column(primary_key=True)
    voucher_id: Mapped[int] = mapped_column(ForeignKey("vouchers.id"), index=True)
    ledger_id: Mapped[int] = mapped_column(ForeignKey("ledgers.id"))
    amount_paise: Mapped[int] = mapped_column(BigInteger)
    allocations: Mapped[list["InvoiceAllocation"]] = relationship(cascade="all, delete-orphan")
    ledger: Mapped[Ledger] = relationship()


class InvoiceAllocation(Base):
    __tablename__ = "invoice_allocations"
    id: Mapped[int] = mapped_column(primary_key=True)
    entry_id: Mapped[int] = mapped_column(ForeignKey("voucher_entries.id"), index=True)
    reference: Mapped[str] = mapped_column(String(100), index=True)
    kind: Mapped[str] = mapped_column(String(30))
    amount_paise: Mapped[int] = mapped_column(BigInteger)


class InventoryItem(Base):
    __tablename__ = "inventory_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"))
    name: Mapped[str] = mapped_column(String(200))
    unit: Mapped[str | None] = mapped_column(String(30))
    opening_value_paise: Mapped[int] = mapped_column(BigInteger, default=0)
    closing_value_paise: Mapped[int] = mapped_column(BigInteger, default=0)
    __table_args__ = (UniqueConstraint("business_id", "name"),)


class InventoryEntry(Base):
    __tablename__ = "inventory_entries"
    id: Mapped[int] = mapped_column(primary_key=True)
    voucher_id: Mapped[int] = mapped_column(ForeignKey("vouchers.id"), index=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("inventory_items.id"))
    amount_paise: Mapped[int] = mapped_column(BigInteger)
    quantity: Mapped[str | None] = mapped_column(String(80))


class Permission(Base):
    __tablename__ = "permissions"
    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id"))
    category: Mapped[str] = mapped_column(String(40))
    granted: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc, onupdate=now_utc)
    __table_args__ = (UniqueConstraint("application_id", "category"),)


class InformationRequest(Base):
    __tablename__ = "information_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id"))
    category: Mapped[str] = mapped_column(String(40))
    message: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(30), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)


class Conversation(Base):
    __tablename__ = "conversations"
    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"))
    role: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    application_id: Mapped[int | None] = mapped_column(ForeignKey("loan_applications.id"))
    action: Mapped[str] = mapped_column(String(100))
    detail: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
