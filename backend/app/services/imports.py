"""Two-step statement import: preview first, then commit after review.

Nothing is written to transactions until the user confirms the preview.
The raw file is stored locally (outside the repository) and identified by
its SHA-256, so the same file can never be imported twice.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import Settings
from ..models import Account, ImportBatch, Transaction
from .categorise import suggest_category
from .csv_import import CsvFormatError, ParseResult, parse_csv
from .fnb_pdf import parse_fnb_pdf
from .fingerprint import RawRow, assign_fingerprints
from .transfers import match_transfers


class ImportRejected(ValueError):
    pass


@dataclass
class PreviewRow:
    row_number: int
    posted_on: str | None
    description: str
    amount_cents: int | None
    duplicate: bool
    error: str | None
    warning: str | None = None
    fingerprint: str | None = None


@dataclass
class Preview:
    batch: ImportBatch
    rows: list[PreviewRow] = field(default_factory=list)
    reconciliation: dict | None = None


def _parse_statement(filename: str, content: bytes) -> ParseResult:
    if content.lstrip().startswith(b"%PDF") or filename.lower().endswith(".pdf"):
        return parse_fnb_pdf(content)
    return parse_csv(content)


def _store_file(settings: Settings, content: bytes, sha: str, suffix: str) -> Path:
    path = settings.documents_dir / f"{sha}{suffix}"
    if not path.exists():
        path.write_bytes(content)
    return path


def create_preview(session: Session, settings: Settings, account: Account, filename: str, content: bytes) -> Preview:
    if not content:
        raise ImportRejected("the uploaded file is empty")
    if len(content) > 10 * 1024 * 1024:
        raise ImportRejected("files over 10 MB are not accepted by the CSV importer")

    sha = hashlib.sha256(content).hexdigest()
    prior = session.scalar(select(ImportBatch).where(ImportBatch.file_sha256 == sha))
    if prior is not None and prior.status == "committed":
        raise ImportRejected(f"this exact file was already imported as batch {prior.id} on {prior.created_at:%Y-%m-%d}")
    if prior is not None:
        # An unconfirmed preview of the same file is replaced by this new preview.
        session.delete(prior)
        session.flush()

    try:
        parsed = _parse_statement(filename, content)
    except CsvFormatError as exc:
        raise ImportRejected(str(exc)) from exc

    valid = [
        RawRow(row.row_number, row.posted_on, row.description, row.amount_cents)
        for row in parsed.rows
        if row.error is None and row.posted_on is not None and row.amount_cents is not None
    ]
    fingerprints = dict((r.row_number, fp) for r, fp in assign_fingerprints(account.id, valid))
    known = set(
        session.scalars(
            select(Transaction.fingerprint).where(
                Transaction.account_id == account.id, Transaction.fingerprint.in_(list(fingerprints.values()) or [""])
            )
        ).all()
    )

    suffix = ".pdf" if parsed.source_format.startswith("fnb_") else ".csv"
    stored = _store_file(settings, content, sha, suffix)
    batch = ImportBatch(
        account_id=account.id,
        filename=filename[:255],
        file_sha256=sha,
        stored_path=str(stored),
        source_format=parsed.source_format,
        status="pending",
        row_count=len(parsed.rows),
    )
    session.add(batch)
    session.flush()

    rows: list[PreviewRow] = []
    for row in parsed.rows:
        fp = fingerprints.get(row.row_number)
        rows.append(
            PreviewRow(
                row_number=row.row_number,
                posted_on=row.posted_on.isoformat() if row.posted_on else None,
                description=row.description,
                amount_cents=row.amount_cents,
                duplicate=fp is not None and fp in known,
                error=row.error,
                warning=row.warning,
                fingerprint=fp,
            )
        )
    batch.duplicate_count = sum(1 for r in rows if r.duplicate)
    session.commit()
    return Preview(batch=batch, rows=rows, reconciliation=_reconciliation_out(parsed))


def commit_batch(session: Session, batch: ImportBatch, skip_rows: set[int]) -> ImportBatch:
    if batch.status != "pending":
        raise ImportRejected("this import has already been committed")

    content = Path(batch.stored_path).read_bytes()
    parsed = _parse_statement(batch.filename, content)
    valid = [
        RawRow(row.row_number, row.posted_on, row.description, row.amount_cents)
        for row in parsed.rows
        if row.error is None and row.posted_on is not None and row.amount_cents is not None
    ]
    fingerprinted = assign_fingerprints(batch.account_id, valid)
    known = set(
        session.scalars(
            select(Transaction.fingerprint).where(
                Transaction.account_id == batch.account_id,
                Transaction.fingerprint.in_([fp for _, fp in fingerprinted] or [""]),
            )
        ).all()
    )

    imported = 0
    duplicates = 0
    for raw, fp in fingerprinted:
        if raw.row_number in skip_rows:
            continue
        if fp in known:
            duplicates += 1
            continue
        session.add(
            Transaction(
                account_id=batch.account_id,
                import_batch_id=batch.id,
                original_date=raw.posted_on,
                original_description=raw.description,
                original_amount_cents=raw.amount_cents,
                source_row=raw.row_number,
                fingerprint=fp,
                posted_on=raw.posted_on,
                amount_cents=raw.amount_cents,
                description=raw.description,
                category=suggest_category(raw.description),
            )
        )
        known.add(fp)
        imported += 1

    session.flush()
    match_transfers(session)
    batch.imported_count = imported
    batch.duplicate_count = duplicates
    batch.status = "committed"
    session.commit()
    return batch


def _reconciliation_out(parsed: ParseResult) -> dict | None:
    if parsed.opening_balance_cents is None or parsed.closing_balance_cents is None:
        return None
    return {
        "status": parsed.reconciliation_status,
        "statement_start": parsed.statement_start.isoformat() if parsed.statement_start else None,
        "statement_end": parsed.statement_end.isoformat() if parsed.statement_end else None,
        "opening_balance_cents": parsed.opening_balance_cents,
        "closing_balance_cents": parsed.closing_balance_cents,
        "calculated_closing_balance_cents": parsed.calculated_closing_balance_cents,
        "difference_cents": parsed.reconciliation_difference_cents,
    }
