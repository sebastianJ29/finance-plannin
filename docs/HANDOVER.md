# HANDOVER to Codex

Last updated 2026-12-17. Release 0.1.0. The latest commit on `main` is the handover commit (`git log -1`).

## Summary
FLOWSTATE is a working local prototype. It has accounts, transactions, a CSV statement importer with a review step, transfer matching, a dashboard, and a lending ledger. It is **not safe to use with real financial records yet**, because of two open security defects (K1 and K2 in `docs/KNOWN_ISSUES.md`).

**FNB PDF statement support is not implemented.** No PDF parsing exists, and no FNB format has been verified.

## Repository state
- Branch `main`. All work is committed and pushed.
- Tracked content: source code, documentation, build configuration and three synthetic CSV fixtures in `backend/tests/fixtures/`. No databases, statements, credentials or personal data are tracked.
- Real data, if any, lives outside the repository in `~/FLOWSTATE-Data` by default.

## First steps for Codex (in this order)
1. **Fix K1 (path traversal).** Confine the static file fallback in `backend/app/main.py` to the build directory. Add a test that requests `../` paths and expects 404.
2. **Fix K2 (cross-site request forgery).** Reject mutating requests from other origins, and add tests for it. Keep the change small, and confirm the interface still works at `http://127.0.0.1:8765` and at the Vite dev address.
3. **Add migrations (K4).** Introduce Alembic with an initial migration matching the current schema before any further schema change.
4. **Add reconciliation (K6)** to the import preview: opening balance plus imported movements against the closing balance.
5. Then continue with the roadmap in `ROADMAP.md`: document ingestion, then PDF parsing (FNB only after verified samples), payslip analysis, persistent memory and local AI.

## How to run and check
```bash
./setup.sh          # environment, backend tests, frontend build
./start.sh          # http://127.0.0.1:8765
cd backend && .venv/bin/python -m pytest          # 48 tests, all passing at handover
cd frontend && npm run typecheck && npm run lint && npm run build
```
A fresh clone of the repository was set up and tested this way on Linux. **macOS on Apple Silicon has not been tested.** See `README.md` for the Mac steps.

## Architecture in brief
- Backend: FastAPI and SQLAlchemy on SQLite. Money is stored as integer cents everywhere. The API accepts decimal strings from users and converts them at the boundary.
- Imports are two-step: a file is parsed and stored, shown for review, then committed. Only confirmed rows are written.
- Original imported values are immutable and kept in separate columns from editable fields.
- Duplicate detection uses a per-row fingerprint over account, date, amount, normalised description and an occurrence index, plus a whole-file SHA-256.
- The borrower ledger is separate from bank balances and never edits entries.
- Frontend: React, TypeScript, Vite, Tailwind, TanStack Query, Recharts and Motion, with hand-written components in a shadcn-like style.

Details: `docs/ARCHITECTURE.md`. Calculation rules: `docs/FINANCIAL_METHODOLOGY.md`.

## Decisions you should not reverse without discussion
- Monetary amounts are integer cents. Do not reintroduce floating-point calculations.
- Liability balances are "owed" and may be negative when overpaid.
- Excluding a transaction from analysis does not change its account balance.
- Transfer matching links only unambiguous one-to-one pairs.
- Lending entries are never edited or deleted; corrections are new entries.
- The server binds to `127.0.0.1`. Do not add cloud services, analytics or telemetry.
- The design follows the macOS direction in `AGENTS.md`, with no manual theme toggle.

## Gaps and risks
Full list with severity and evidence: **`docs/KNOWN_ISSUES.md`**. The high-priority items are:
- K1 path traversal and K2 cross-site request forgery (critical).
- K3 FNB PDF statements not supported.
- K4 no migrations; schema changes break existing databases.
- K5 borrower repayments counted as income until categorised.
- K6 no reconciliation.

## Not built
PDF and document import, FNB parsing, OCR, document preview, reconciliation, the investigation workspace, recurring-payment detection, payslip analysis, persistent AI memory, Ollama integration, and any demo mode. Do not claim any of these work until they are built and tested.

## Notes for handling data
- Never commit anything from `~/FLOWSTATE-Data` or any real statement. Use synthetic fixtures.
- To test with real data, do it on a local copy outside the repository, and never paste real account numbers into commits, issues or documentation.
- Commits from this handover carry `Co-Authored-By` and `Claude-Session` trailers.
