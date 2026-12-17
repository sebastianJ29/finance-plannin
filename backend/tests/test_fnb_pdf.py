import pytest

from app.services import fnb_pdf


class FakePage:
    def __init__(self, text, rows):
        self._text = text
        self._rows = rows

    def extract_text(self, **_kwargs):
        return self._text

    def extract_words(self, **_kwargs):
        return [word for row in self._rows for word in row]


class FakePdf:
    def __init__(self, pages):
        self.pages = pages

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def word(text, x0, top):
    return {"text": text, "x0": x0, "top": top}


def test_fusion_pdf_uses_running_balance_for_reconciliation(monkeypatch):
    text = (
        "FNB FUSION PREMIER ACCOUNT\n"
        "Transactions in RAND\n"
        "Statement Period : 1 November 2026 to 1 December 2026\n"
        "Opening Balance 1,000.00Cr\nClosing Balance 1,050.00Cr\n"
    )
    rows = [
        [word("02", 10, 100), word("Nov", 22, 100), word("POS", 40, 100), word("10.00", 450, 100), word("990.00Cr", 510, 100)],
        [word("03", 10, 110), word("Nov", 22, 110), word("Salary", 40, 110), word("60.00Cr", 450, 110), word("1,050.00Cr", 510, 110)],
    ]
    monkeypatch.setattr(fnb_pdf.pdfplumber, "open", lambda _content: FakePdf([FakePage(text, rows)]))

    result = fnb_pdf.parse_fnb_pdf(b"%PDF synthetic")

    assert result.source_format == "fnb_fusion_pdf"
    assert [row.amount_cents for row in result.rows] == [-1000, 6000]
    assert result.reconciliation_status == "passed"
    assert result.reconciliation_difference_cents == 0


def test_credit_card_pdf_imports_unsigned_debits_and_credits(monkeypatch):
    text = (
        "PRIVATE CLIENTS CREDIT CARD\n"
        "Statement Date 29 Oct 2026\n"
        "Opening Balance 100.00\nClosing Balance 100.00\n"
    )
    rows = [
        [word("10", 22, 100), word("Oct", 35, 100), word("Purchase", 59, 100), word("10.00", 350, 100)],
        [word("11", 22, 110), word("Oct", 35, 110), word("Payment", 59, 110), word("30.00Cr", 350, 110)],
        [word("12", 22, 120), word("Oct", 35, 120), word("20.00", 350, 120)],
    ]
    monkeypatch.setattr(fnb_pdf.pdfplumber, "open", lambda _content: FakePdf([FakePage(text, rows)]))

    result = fnb_pdf.parse_fnb_pdf(b"%PDF synthetic")

    assert [row.amount_cents for row in result.rows] == [-1000, 3000, -2000]
    assert result.reconciliation_status == "passed"
    assert result.reconciliation_difference_cents == 0


def test_credit_card_pdf_dates_previous_december_transactions_in_january(monkeypatch):
    text = (
        "FNB PREMIER CREDIT\n"
        "Statement Date 29 Jan 2026\n"
        "Opening Balance 100.00\nClosing Balance 100.00\n"
    )
    rows = [[word("31", 22, 100), word("Dec", 35, 100), word("Purchase", 59, 100), word("0.00", 350, 100)]]
    monkeypatch.setattr(fnb_pdf.pdfplumber, "open", lambda _content: FakePdf([FakePage(text, rows)]))

    result = fnb_pdf.parse_fnb_pdf(b"%PDF synthetic")

    assert result.rows[0].posted_on.isoformat() == "2025-12-31"


def test_unsupported_pdf_is_rejected(monkeypatch):
    page = FakePage("Not a bank statement", [])
    monkeypatch.setattr(fnb_pdf.pdfplumber, "open", lambda _content: FakePdf([page]))

    with pytest.raises(fnb_pdf.CsvFormatError, match="not a supported FNB"):
        fnb_pdf.parse_fnb_pdf(b"%PDF synthetic")
