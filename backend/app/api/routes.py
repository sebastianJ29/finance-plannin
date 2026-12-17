"""HTTP routes. Money crosses the API as integer cents; user input arrives as decimal strings."""

from __future__ import annotations

import csv
import io
from datetime import date

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..config import Settings
from ..models import LIABILITY_KINDS, Account, Borrower, BorrowerEntry, ImportBatch, Transaction
from ..money import MoneyParseError, cents_to_decimal, parse_amount_to_cents
from ..services import analytics, ledger
from ..services.balances import account_balance_cents
from ..services.imports import ImportRejected, commit_batch, create_preview
from ..services.transfers import match_transfers
from .schemas import AccountIn, AccountPatch, BorrowerEntryIn, BorrowerIn, ImportCommit, TransactionPatch

def _money(value: str | None, field: str) -> int | None:
    if value is None:
        return None
    try:
        return parse_amount_to_cents(value)
    except MoneyParseError as exc:
        raise HTTPException(422, f"{field}: {exc}") from exc


def _rate_bps(value: str | None) -> int | None:
    if value is None or value.strip() == "":
        return None
    try:
        cents = parse_amount_to_cents(value)
    except MoneyParseError as exc:
        raise HTTPException(422, f"interest rate: {exc}") from exc
    # Two decimal places of a percent are exactly basis points: 12.50% == 1250 bps.
    if cents < 0 or cents > 10000:
        raise HTTPException(422, "interest rate must be between 0% and 100%")
    return cents


def _account_out(session: Session, account: Account) -> dict:
    balance = account_balance_cents(session, account)
    return {
        "id": account.id,
        "name": account.name,
        "kind": account.kind,
        "is_liability": account.kind in LIABILITY_KINDS,
        "institution": account.institution,
        "account_last4": account.account_last4,
        "opening_balance_cents": account.opening_balance_cents,
        "opening_balance_date": account.opening_balance_date.isoformat() if account.opening_balance_date else None,
        "interest_rate_percent": str(cents_to_decimal(account.interest_rate_bps)) if account.interest_rate_bps is not None else None,
        "credit_limit_cents": account.credit_limit_cents,
        "balance_cents": balance,
    }


def _txn_out(txn: Transaction) -> dict:
    return {
        "id": txn.id,
        "account_id": txn.account_id,
        "posted_on": txn.posted_on.isoformat(),
        "amount_cents": txn.amount_cents,
        "description": txn.description,
        "merchant": txn.merchant,
        "category": txn.category,
        "notes": txn.notes,
        "excluded": txn.excluded,
        "is_transfer": txn.is_transfer,
        "transfer_pair_id": txn.transfer_pair_id,
        "original": {
            "posted_on": txn.original_date.isoformat(),
            "description": txn.original_description,
            "amount_cents": txn.original_amount_cents,
            "source_row": txn.source_row,
        },
        "import_batch_id": txn.import_batch_id,
    }


def _entry_out(entry: BorrowerEntry) -> dict:
    return {
        "id": entry.id,
        "entry_date": entry.entry_date.isoformat(),
        "kind": entry.kind,
        "amount_cents": entry.amount_cents,
        "note": entry.note,
        "transaction_id": entry.transaction_id,
    }


def build_router(get_db) -> APIRouter:
    """Build the API router bound to a database session dependency."""
    router = APIRouter(prefix="/api")

    @router.get("/health")
    def health():
        return {"status": "ok"}

    @router.get("/accounts")
    def list_accounts(db: Session = Depends(get_db)):
        return [_account_out(db, a) for a in db.scalars(select(Account).order_by(Account.id))]

    @router.post("/accounts", status_code=201)
    def create_account(body: AccountIn, db: Session = Depends(get_db)):
        account = Account(
            name=body.name.strip(),
            kind=body.kind,
            institution=body.institution,
            account_last4=body.account_last4,
            opening_balance_cents=_money(body.opening_balance, "opening balance") or 0,
            opening_balance_date=body.opening_balance_date,
            interest_rate_bps=_rate_bps(body.interest_rate_percent),
            credit_limit_cents=_money(body.credit_limit, "credit limit"),
        )
        db.add(account)
        db.commit()
        db.refresh(account)
        return _account_out(db, account)

    @router.patch("/accounts/{account_id}")
    def update_account(account_id: int, body: AccountPatch, db: Session = Depends(get_db)):
        account = db.get(Account, account_id)
        if account is None:
            raise HTTPException(404, "account not found")
        data = body.model_dump(exclude_unset=True)
        if "name" in data and data["name"] is not None:
            account.name = data["name"].strip()
        if "institution" in data:
            account.institution = data["institution"]
        if "account_last4" in data:
            account.account_last4 = data["account_last4"]
        if "opening_balance" in data and data["opening_balance"] is not None:
            account.opening_balance_cents = _money(data["opening_balance"], "opening balance") or 0
        if "opening_balance_date" in data:
            account.opening_balance_date = data["opening_balance_date"]
        if "interest_rate_percent" in data:
            account.interest_rate_bps = _rate_bps(data["interest_rate_percent"])
        if "credit_limit" in data:
            account.credit_limit_cents = _money(data["credit_limit"], "credit limit")
        db.commit()
        return _account_out(db, account)

    @router.get("/transactions")
    def list_transactions(
        db: Session = Depends(get_db),
        q: str | None = None,
        account_id: int | None = None,
        category: str | None = None,
        start: date | None = None,
        end: date | None = None,
        page: int = Query(1, ge=1),
        page_size: int = Query(25, ge=1, le=200),
    ):
        stmt = select(Transaction)
        if q:
            like = f"%{q.strip()}%"
            stmt = stmt.where(
                or_(
                    Transaction.description.ilike(like),
                    Transaction.original_description.ilike(like),
                    Transaction.merchant.ilike(like),
                    Transaction.notes.ilike(like),
                )
            )
        if account_id is not None:
            stmt = stmt.where(Transaction.account_id == account_id)
        if category:
            stmt = stmt.where(Transaction.category == category)
        if start:
            stmt = stmt.where(Transaction.posted_on >= start)
        if end:
            stmt = stmt.where(Transaction.posted_on <= end)
        total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        rows = db.scalars(
            stmt.order_by(Transaction.posted_on.desc(), Transaction.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
        return {"items": [_txn_out(t) for t in rows], "total": total, "page": page, "page_size": page_size}

    @router.patch("/transactions/{txn_id}")
    def update_transaction(txn_id: int, body: TransactionPatch, db: Session = Depends(get_db)):
        txn = db.get(Transaction, txn_id)
        if txn is None:
            raise HTTPException(404, "transaction not found")
        data = body.model_dump(exclude_unset=True)
        for field in ("description", "merchant", "category", "notes", "excluded"):
            if field in data:
                setattr(txn, field, data[field])
        db.commit()
        return _txn_out(txn)

    @router.get("/categories")
    def categories(db: Session = Depends(get_db)):
        rows = db.scalars(select(Transaction.category).where(Transaction.category.is_not(None)).distinct()).all()
        return sorted(set(rows))

    @router.post("/imports", status_code=201)
    async def upload_statement(
        request: Request,
        account_id: int = Form(...),
        file: UploadFile = File(...),
        db: Session = Depends(get_db),
    ):
        settings: Settings = request.app.state.settings
        account = db.get(Account, account_id)
        if account is None:
            raise HTTPException(404, "account not found")
        content = await file.read()
        try:
            preview = create_preview(db, settings, account, file.filename or "statement.csv", content)
        except ImportRejected as exc:
            raise HTTPException(422, str(exc)) from exc
        return _preview_out(preview.batch, preview.rows, preview.reconciliation)

    @router.get("/imports")
    def list_imports(db: Session = Depends(get_db)):
        batches = db.scalars(select(ImportBatch).order_by(ImportBatch.id.desc())).all()
        return [_batch_out(b) for b in batches]

    @router.post("/imports/{batch_id}/commit")
    def commit_import(batch_id: int, body: ImportCommit, db: Session = Depends(get_db)):
        batch = db.get(ImportBatch, batch_id)
        if batch is None:
            raise HTTPException(404, "import not found")
        try:
            commit_batch(db, batch, set(body.skip_rows))
        except ImportRejected as exc:
            raise HTTPException(409, str(exc)) from exc
        return _batch_out(batch)

    @router.delete("/imports/{batch_id}", status_code=204)
    def discard_import(batch_id: int, db: Session = Depends(get_db)):
        batch = db.get(ImportBatch, batch_id)
        if batch is None:
            raise HTTPException(404, "import not found")
        if batch.status != "pending":
            raise HTTPException(409, "committed imports cannot be discarded")
        db.delete(batch)
        db.commit()
        return Response(status_code=204)

    @router.post("/transfers/match")
    def run_transfer_matching(db: Session = Depends(get_db)):
        pairs = match_transfers(db)
        db.commit()
        return {"pairs_linked": pairs}

    @router.get("/dashboard")
    def dashboard(db: Session = Depends(get_db)):
        return analytics.dashboard(db, date.today())

    @router.get("/analytics/spending")
    def spending(
        db: Session = Depends(get_db),
        year: int = Query(..., ge=2000, le=2100),
        month: int = Query(..., ge=1, le=12),
    ):
        return {
            "year": year,
            "month": month,
            "by_category": [
                {"category": c, "amount_cents": a} for c, a in analytics.spending_by_category(db, year, month)
            ],
        }

    @router.get("/borrowers")
    def list_borrowers(db: Session = Depends(get_db)):
        out = []
        for b in db.scalars(select(Borrower).order_by(Borrower.name)):
            t = ledger.totals(b.entries)
            out.append({"id": b.id, "name": b.name, "outstanding_cents": t.outstanding_cents, "advanced_cents": t.advanced_cents, "repaid_cents": t.repaid_cents})
        return out

    @router.post("/borrowers", status_code=201)
    def create_borrower(body: BorrowerIn, db: Session = Depends(get_db)):
        borrower = Borrower(name=body.name.strip(), notes=body.notes)
        db.add(borrower)
        db.commit()
        db.refresh(borrower)
        return {"id": borrower.id, "name": borrower.name, "notes": borrower.notes}

    @router.get("/borrowers/{borrower_id}")
    def get_borrower(borrower_id: int, db: Session = Depends(get_db)):
        borrower = db.get(Borrower, borrower_id)
        if borrower is None:
            raise HTTPException(404, "borrower not found")
        entries = list(borrower.entries)
        running = 0
        rows = []
        for e in entries:
            running += e.amount_cents if e.kind in ledger.INCREASING else -e.amount_cents
            rows.append({**_entry_out(e), "balance_after_cents": running})
        t = ledger.totals(entries)
        return {
            "id": borrower.id,
            "name": borrower.name,
            "notes": borrower.notes,
            "totals": {
                "advanced_cents": t.advanced_cents,
                "repaid_cents": t.repaid_cents,
                "interest_cents": t.interest_cents,
                "fees_cents": t.fees_cents,
                "outstanding_cents": t.outstanding_cents,
            },
            "entries": rows,
            "monthly_outstanding": [
                {"month": m, "outstanding_cents": c} for m, c in ledger.monthly_outstanding(entries, date.today())
            ],
        }

    @router.post("/borrowers/{borrower_id}/entries", status_code=201)
    def add_borrower_entry(borrower_id: int, body: BorrowerEntryIn, db: Session = Depends(get_db)):
        borrower = db.get(Borrower, borrower_id)
        if borrower is None:
            raise HTTPException(404, "borrower not found")
        amount = _money(body.amount, "amount")
        if amount is None or amount <= 0:
            raise HTTPException(422, "amount must be greater than zero")
        if body.transaction_id is not None and db.get(Transaction, body.transaction_id) is None:
            raise HTTPException(422, "linked transaction does not exist")
        entry = BorrowerEntry(
            borrower_id=borrower.id,
            entry_date=body.entry_date,
            kind=body.kind,
            amount_cents=amount,
            note=body.note,
            transaction_id=body.transaction_id,
        )
        db.add(entry)
        db.commit()
        db.refresh(entry)
        return _entry_out(entry)

    @router.get("/borrowers/{borrower_id}/statement.csv")
    def borrower_statement(borrower_id: int, db: Session = Depends(get_db)):
        borrower = db.get(Borrower, borrower_id)
        if borrower is None:
            raise HTTPException(404, "borrower not found")
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["date", "type", "amount_zar", "balance_after_zar", "note"])
        running = 0
        for e in borrower.entries:
            running += e.amount_cents if e.kind in ledger.INCREASING else -e.amount_cents
            signed = e.amount_cents if e.kind in ledger.INCREASING else -e.amount_cents
            writer.writerow([e.entry_date.isoformat(), e.kind, f"{signed / 100:.2f}", f"{running / 100:.2f}", e.note or ""])
        return Response(
            content=buf.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{borrower.name.replace(" ", "_")}_statement.csv"'},
        )

    return router


def _batch_out(batch: ImportBatch) -> dict:
    return {
        "id": batch.id,
        "account_id": batch.account_id,
        "filename": batch.filename,
        "source_format": batch.source_format,
        "status": batch.status,
        "row_count": batch.row_count,
        "imported_count": batch.imported_count,
        "duplicate_count": batch.duplicate_count,
        "created_at": batch.created_at.isoformat(),
    }


def _preview_out(batch: ImportBatch, rows, reconciliation: dict | None = None) -> dict:
    return {
        **_batch_out(batch),
        "rows": [
            {
                "row_number": r.row_number,
                "posted_on": r.posted_on,
                "description": r.description,
                "amount_cents": r.amount_cents,
                "duplicate": r.duplicate,
                "error": r.error,
                "warning": r.warning,
            }
            for r in rows
        ],
        "reconciliation": reconciliation,
    }

