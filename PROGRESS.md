# PROGRESS

Last updated: 2026-12-17

## Verification results (release 0.1.0)

| Check | Result |
| --- | --- |
| Backend tests (`pytest`) | 48 passed |
| TypeScript (`tsc --noEmit`) | passes |
| ESLint (`--max-warnings=0`) | passes |
| Production build (`vite build`) | passes; main bundle is 756 kB, above Vite's 500 kB warning limit |
| Backend startup on 127.0.0.1 | verified |
| API smoke test (accounts, import, commit, transfers, dashboard, ledger, CSV export) | verified against a temporary database |
| Desktop visual check (headless Chrome, 1440 px) | done for all five pages; stat cards render after animation completes |
| Mobile visual check (headless Chrome, 390 px) | done for all five pages; bottom navigation works |
| Chart bars in the cash-flow chart | **not confirmed.** The bars exist in the DOM but were not painted in the headless capture. Needs a check in a real browser |

## Built and working
- Accounts: add, edit, view with balances. Liabilities show as amounts owed.
- Transactions: search, account/category/date filters, pagination, editing. Original values kept.
- CSV statement import: preview, row review, duplicate detection, skipped rows, file-level duplicate refusal, history.
- Starter categories by keyword rule (interest, bank fees, salary, lending). Suggestions only; user can change them.
- Transfer matching: conservative pairing of equal and opposite amounts between own accounts within three days.
- Dashboard: available cash, monthly income and spending (latest month with activity), total debt, owed to me, interest paid, bank fees, six-month cash flow, spending breakdown, liabilities, recent transactions, insights.
- Borrower ledger: borrowers, entries, running balances, month-end balances, CSV statement export.

## Tests added
- `tests/test_money.py`: parsing, suffixes, parentheses, rejection of ambiguous input, no drift over 1,000 additions.
- `tests/test_csv_import.py`: single signed column, debit and credit columns, bad rows reported, date formats.
- `tests/test_fingerprint.py`: identical rows in a file, overlapping statements, account separation.
- `tests/test_ledger.py`: totals, repayments, overpayment visible as negative, monthly series.
- `tests/test_categorise.py`, `tests/test_dashboard.py`, `tests/test_insights.py`.
- `tests/test_api_import_flow.py`, `tests/test_api_finance_rules.py`: end-to-end import, liability sign, transfers, borrower statements.

## Defects found and fixed during this milestone
- Money parser removed the `R` in `CR`/`DR` suffixes, which would have flipped signs. Fixed by reading the suffix first. Covered by tests.
- Test assumed a manual transfer run would link pairs that commit had already linked. Corrected the test to assert the final state.
- Unknown `/api/...` paths returned 200 because the single-page fallback caught them. Now 404.
- Dashboard showed zero for statements whose month was not the current month. Monthly figures now use the latest month with activity, and the header says which month it is.
- Interest and fees were zero because nothing was categorised. Starter rules now suggest categories.
- Incoming payments from borrowers would have been counted as income. Not auto-fixed (cannot be identified safely). The dashboard now flags uncategorised incoming payments.

## Known gaps against the brief (not built)
See ROADMAP.md. In summary: PDF and document import, FNB parsing, statement reconciliation, investigation workspace, recurring detection, Ollama integration, Alembic migrations, delete operations for mistakes, and a real-browser check of charts.

## Deviations from the brief
- shadcn/ui: the component styling is hand-written in the same style. The shadcn CLI and its components are not installed.
- TanStack Table: not used. Tables are plain markup.
- Alembic: not used yet. Tables are created with `create_all`. This must be replaced with migrations before real data is stored.
- Routing: a small hash-based router instead of a routing library.
