from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field, field_validator

from ..models import ACCOUNT_KINDS, BORROWER_ENTRY_KINDS


class AccountIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    kind: str
    institution: str | None = Field(default=None, max_length=120)
    account_last4: str | None = Field(default=None, max_length=4, pattern=r"^\d{4}$")
    opening_balance: str = "0"
    opening_balance_date: date | None = None
    interest_rate_percent: str | None = None
    credit_limit: str | None = None

    @field_validator("kind")
    @classmethod
    def _kind(cls, value: str) -> str:
        if value not in ACCOUNT_KINDS:
            raise ValueError(f"kind must be one of {sorted(ACCOUNT_KINDS)}")
        return value


class AccountPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    institution: str | None = None
    account_last4: str | None = Field(default=None, pattern=r"^\d{4}$")
    opening_balance: str | None = None
    opening_balance_date: date | None = None
    interest_rate_percent: str | None = None
    credit_limit: str | None = None


class TransactionPatch(BaseModel):
    description: str | None = Field(default=None, min_length=1, max_length=300)
    merchant: str | None = Field(default=None, max_length=160)
    category: str | None = Field(default=None, max_length=80)
    notes: str | None = None
    excluded: bool | None = None


class ImportCommit(BaseModel):
    skip_rows: list[int] = Field(default_factory=list)


class BorrowerIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    notes: str | None = None


class BorrowerEntryIn(BaseModel):
    entry_date: date
    kind: str
    amount: str
    note: str | None = None
    transaction_id: int | None = None

    @field_validator("kind")
    @classmethod
    def _kind(cls, value: str) -> str:
        if value not in BORROWER_ENTRY_KINDS:
            raise ValueError(f"kind must be one of {sorted(BORROWER_ENTRY_KINDS)}")
        return value
