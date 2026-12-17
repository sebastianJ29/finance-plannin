from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

ASSET_KINDS = {"current", "savings"}
LIABILITY_KINDS = {"credit_card", "personal_loan", "revolving", "vehicle_finance"}
ACCOUNT_KINDS = ASSET_KINDS | LIABILITY_KINDS
BORROWER_ENTRY_KINDS = {"advance", "repayment", "interest", "fee"}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    kind: Mapped[str] = mapped_column(String(32))
    institution: Mapped[str | None] = mapped_column(String(120), nullable=True)
    # Only the last four digits are ever stored. Full account numbers are never kept.
    account_last4: Mapped[str | None] = mapped_column(String(4), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="ZAR")
    # Balance at the start of tracking, in integer cents. For liabilities this is the amount owed.
    opening_balance_cents: Mapped[int] = mapped_column(Integer, default=0)
    opening_balance_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    # Annual interest rate in basis points (1250 == 12.50%). Never invented: null when unknown.
    interest_rate_bps: Mapped[int | None] = mapped_column(Integer, nullable=True)
    credit_limit_cents: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    transactions: Mapped[list["Transaction"]] = relationship(back_populates="account")


class ImportBatch(Base):
    __tablename__ = "import_batches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    filename: Mapped[str] = mapped_column(String(255))
    # SHA-256 of the file. A file can only be committed once per database.
    file_sha256: Mapped[str] = mapped_column(String(64), unique=True)
    stored_path: Mapped[str] = mapped_column(String(512))
    source_format: Mapped[str] = mapped_column(String(32), default="generic_csv")
    status: Mapped[str] = mapped_column(String(16), default="pending")  # pending | committed
    row_count: Mapped[int] = mapped_column(Integer, default=0)
    imported_count: Mapped[int] = mapped_column(Integer, default=0)
    duplicate_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (UniqueConstraint("account_id", "fingerprint", name="uq_txn_fingerprint"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    import_batch_id: Mapped[int | None] = mapped_column(ForeignKey("import_batches.id"), nullable=True)

    # Original source values: written once on import and never edited.
    original_date: Mapped[date] = mapped_column(Date)
    original_description: Mapped[str] = mapped_column(Text)
    original_amount_cents: Mapped[int] = mapped_column(Integer)
    source_row: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Deterministic duplicate fingerprint over account, date, amount and normalised description.
    fingerprint: Mapped[str] = mapped_column(String(64))

    # User corrections, kept separately from the original values.
    posted_on: Mapped[date] = mapped_column(Date)
    amount_cents: Mapped[int] = mapped_column(Integer)
    description: Mapped[str] = mapped_column(Text)
    merchant: Mapped[str | None] = mapped_column(String(160), nullable=True)
    category: Mapped[str | None] = mapped_column(String(80), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Analysis flags.
    is_transfer: Mapped[bool] = mapped_column(Boolean, default=False)
    transfer_pair_id: Mapped[int | None] = mapped_column(ForeignKey("transactions.id"), nullable=True)
    excluded: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    account: Mapped[Account] = relationship(back_populates="transactions")


class Borrower(Base):
    """A person who has borrowed money. Tracked in a ledger separate from bank balances."""

    __tablename__ = "borrowers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    entries: Mapped[list["BorrowerEntry"]] = relationship(
        back_populates="borrower", cascade="all, delete-orphan", order_by="BorrowerEntry.entry_date, BorrowerEntry.id"
    )


class BorrowerEntry(Base):
    """One ledger line. Amounts are positive magnitudes; `kind` gives the direction."""

    __tablename__ = "borrower_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    borrower_id: Mapped[int] = mapped_column(ForeignKey("borrowers.id"))
    entry_date: Mapped[date] = mapped_column(Date)
    kind: Mapped[str] = mapped_column(String(16))  # advance | repayment | interest | fee
    amount_cents: Mapped[int] = mapped_column(Integer)  # always > 0
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Optional link to the bank transaction that evidences this entry.
    transaction_id: Mapped[int | None] = mapped_column(ForeignKey("transactions.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    borrower: Mapped[Borrower] = relationship(back_populates="entries")
