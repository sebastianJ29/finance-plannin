# CHANGELOG

All notable changes are recorded here. Dates are in ISO format.

## 0.1.0 · 2026-12-17

### Added
- Project scaffold: FastAPI backend, React + TypeScript + Vite frontend, setup and start scripts.
- Accounts with kinds for current, savings, credit card, personal loan, revolving and vehicle finance.
- Integer-cents money handling with a bank-style amount parser.
- Transactions with search, filters, pagination, and editing that keeps original imported values.
- CSV statement import with preview, row review, duplicate detection and file-level duplicate refusal.
- Transfer matching between own accounts.
- Starter keyword categories applied at import.
- Dashboard with real data, empty states and insights.
- Borrower ledger with entries, balances, month-end chart and CSV statement export.
- macOS-inspired interface with translucent surfaces, system light and dark appearance, and a bottom navigation bar on phones.
- Backend test suite of 48 tests on synthetic fixtures.

### Known limitations
- No PDF, receipt or document import. No FNB parser. No reconciliation. No investigation workspace. No Alembic migrations.
