# FLOWSTATE

A local-first personal financial management application. It runs on your own computer, stores your records in a local SQLite database, and presents them in a macOS-inspired interface in your browser.

**Status: early release (0.1.0).** Core workflows work. Many planned features are not built yet. See [PROGRESS.md](PROGRESS.md) and [ROADMAP.md](ROADMAP.md) for exactly what is and is not implemented.

## What works today

- **Accounts**: add and edit current, savings, credit card, personal loan, revolving and vehicle finance accounts. Opening balances, optional interest rate and credit limit.
- **Transactions**: search, filter by account, category and date, paginate, and edit description, merchant, category and notes. Original imported values are kept and shown alongside corrections.
- **Statement import (CSV)**: upload, review every row, skip any you do not want, then confirm. Nothing is saved before confirmation. Re-importing the same file is refused. Overlapping statements do not create duplicate transactions.
- **Internal transfer matching**: links equal and opposite movements between your own accounts. Ambiguous matches are left for review.
- **Dashboard**: available cash, monthly income and spending, total debt, money owed to you, interest paid, a six-month cash-flow chart, spending breakdown, liabilities and insights.
- **Debt and lending**: a separate borrower ledger for money you lend, repayments, interest and fees, with running balances, a month-end balance chart, and a CSV repayment statement.

## What is not included yet

- PDF statement parsing, the document upload centre, receipts, payslips, and document previews.
- FNB statement parsing. No FNB format has been verified against real statements, so none is claimed.
- Reconciliation of opening and closing statement balances.
- The financial investigation workspace.
- Recurring payment detection and bank fee analysis beyond category totals.
- The optional local AI (Ollama) integration.

## Requirements

- macOS (Apple Silicon recommended), Python 3.11 or newer, Node.js 20 or newer.

## Install and run

```bash
./setup.sh     # one-time: creates the Python environment, runs tests, builds the interface
./start.sh     # starts FLOWSTATE at http://127.0.0.1:8765
```

Open the address in your browser. Your data is stored in `~/FLOWSTATE-Data` by default. Set `FLOWSTATE_DATA_DIR` to change this. Keep the data directory outside the repository.

For interface development:

```bash
cd backend && .venv/bin/uvicorn app.main:create_app --factory --port 8765   # API
cd frontend && npm run dev                                                   # UI on http://127.0.0.1:5173
```

## Privacy and security

- The server binds to `127.0.0.1` only. It is not intended to be exposed to a network or the internet.
- No cloud APIs, analytics or telemetry are used.
- Only the last four digits of an account number are stored.
- Real financial data, statements, databases and credentials must never be committed. `.gitignore` excludes them, but review every commit anyway.
- Test fixtures in `backend/tests/fixtures` are synthetic and do not describe any real person or account.

## Money handling

All amounts are stored as integer cents (ZAR). Floating-point numbers are not used for any financial calculation. See [docs/FINANCIAL_METHODOLOGY.md](docs/FINANCIAL_METHODOLOGY.md) for the rules that govern income, spending, debt and lending.

## Tests

```bash
cd backend && .venv/bin/python -m pytest
cd frontend && npm run typecheck && npm run lint && npm run build
```

## Documentation

- [AGENTS.md](AGENTS.md) and [CLAUDE.md](CLAUDE.md): guidance for AI coding agents working in this repository.
- [docs/HANDOVER.md](docs/HANDOVER.md): start here when taking over development.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): structure and design decisions.
- [docs/FINANCIAL_METHODOLOGY.md](docs/FINANCIAL_METHODOLOGY.md): how every figure is calculated.
- [PROGRESS.md](PROGRESS.md), [ROADMAP.md](ROADMAP.md), [CHANGELOG.md](CHANGELOG.md).
