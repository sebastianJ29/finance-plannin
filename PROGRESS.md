# PROGRESS

Last updated 2026-12-17. Release 0.1.0.

## Security follow-up (2026-12-17)

| Check | Result |
| --- | --- |
| Static fallback path traversal (K1) | fixed; resolved paths are confined to `frontend/dist`; regression test added |
| Cross-site mutating requests (K2) | fixed for requests carrying an unrelated `Origin` or `Referer`; regression tests added |
| Backend tests after fixes | 51 passed |
| Frontend typecheck, lint and production build | passed |

The application still has no authentication and remains a local-only application. These fixes do not make it suitable for network exposure.

## Handover verification (2026-12-17)

| Check | Result |
| --- | --- |
| Clean clone of `https://github.com/sebastianJ29/finance-plannin` into a new folder | succeeded |
| `./setup.sh` from the clean clone | completed; backend tests ran; frontend built; `Setup complete` printed |
| Backend tests (`pytest`) | 48 passed |
| TypeScript (`npm run typecheck`) | passes |
| ESLint (`npm run lint`, zero warnings allowed) | passes |
| Production build (`npm run build`) | passes. Main bundle 756 kB; Vite warns above 500 kB (K17) |
| `./start.sh` from the clean clone | starts; `/api/health` returns ok; interface served with HTTP 200 |
| Path traversal probe (K1) | reproduced before the fix; now confined to the frontend directory and covered by a regression test |
| Cross-origin write probe (K2) | reproduced before the fix; now rejected for foreign `Origin`/`Referer` headers and covered by regression tests |
| macOS / Apple Silicon | **not tested** |
| Real bank statement data | **none used**. All fixtures are synthetic |

Environment used for the checks: Linux sandbox, Python 3.13.18, Node 22.23.5, npm 10.9.9.

## Built and working (release 0.1.0)
- Accounts: create, edit, list with balances. Liability balances shown as amounts owed.
- Transactions: search, account, category and date filters, pagination, editing. Original values kept.
- CSV import: preview, row review, duplicate detection, skipped rows, whole-file duplicate refusal, history.
- Starter keyword categories applied at import as editable suggestions.
- Transfer matching for unambiguous one-to-one pairs within three days.
- Dashboard: cash, income, spending (latest active month), debt, owed to me, interest paid, bank fees, cash flow, spending breakdown, liabilities, recent transactions, insights.
- Borrower ledger: entries, running and month-end balances, CSV statement export.
- Interface: macOS-inspired glass surfaces, blue/cyan/violet/emerald/coral accents, system light and dark appearance, phone bottom navigation.

## Tests
- `backend/tests/test_money.py`: amount parsing, suffixes, parentheses, rejection of ambiguous input, no drift.
- `backend/tests/test_csv_import.py`: column layouts, bad rows, date formats.
- `backend/tests/test_fingerprint.py`: identical rows, overlapping statements, account separation.
- `backend/tests/test_ledger.py`: totals, repayments, monthly series.
- `backend/tests/test_categorise.py`, `test_dashboard.py`, `test_insights.py`.
- `backend/tests/test_api_import_flow.py`, `test_api_finance_rules.py`: import workflow, liability sign, transfers, borrower statements.
- **No frontend automated tests** (K18). No tests cover K1 or K2 yet.

## Defects fixed during development (release 0.1.0)
- Money parser stripped the `R` from `CR`/`DR`, which would have flipped signs. Fixed; covered by tests.
- Unknown `/api/...` paths returned 200. Now 404.
- Dashboard showed zero for statements outside the current calendar month. Now uses the latest active month.
- Interest and fees showed zero because nothing was categorised. Starter rules added.
- Incoming borrower repayments would count as income silently. Not auto-fixed; the dashboard flags uncategorised incoming payments (K5).

## Open defects
See `docs/KNOWN_ISSUES.md` (K1 to K22). Critical: K1, K2.

## Not implemented from the brief
- FNB PDF statement import (K3). Not implemented; no verified sample exists in the project.
- PDF and document uploads, receipt and payslip handling, document preview, OCR.
- Reconciliation (K6), investigation workspace, recurring-payment detection, interest calculation from balances (K12).
- Persistent AI memory, Ollama integration, deterministic financial tool layer for a model.
- Demo mode. Alembic migrations (K4). Account and transaction deletion (K10).

## Deviations from the brief
- shadcn/ui: components are hand-written in a shadcn-like style; the shadcn CLI is not used.
- TanStack Table: not used; tables are plain markup.
- Alembic: not used yet; tables are created with `create_all` (K4).
- Routing: a small hash-based router.
- Recharts, Motion, TanStack Query, Lucide, Tailwind, Vite, React and TypeScript are used as specified.
