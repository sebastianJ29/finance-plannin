# CHANGELOG

All notable changes are recorded here. Dates are in ISO format.

## Unreleased · handover documentation

### Changed
- Fixed the static fallback path traversal defect (K1) by confining resolved files to the built frontend directory; added regression coverage.
- Rejected mutating requests with unrelated browser origins or referers (K2); added regression coverage.
- README rewritten with exact macOS (Apple Silicon) install and startup steps. Marked as not yet tested on a Mac.
- AGENTS.md, CLAUDE.md, PROGRESS.md, ROADMAP.md and docs/HANDOVER.md updated for handover to Codex.
- Added `docs/KNOWN_ISSUES.md` covering critical, high, medium and low defects.

### Status notes
- K1: path traversal in the static file fallback (critical).
- K2: no protection against cross-site requests (critical).
- K3 remains open: FNB PDF statement support is not implemented.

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
