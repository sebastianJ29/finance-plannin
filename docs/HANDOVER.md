# HANDOVER

Read this first if you are taking over FLOWSTATE. Last updated 2026-12-17, release 0.1.0.

## What exists
A working local application with accounts, transactions, CSV statement import with review, transfer matching, a dashboard, and a borrower ledger for money lent to other people. The interface uses a macOS-inspired design and follows the system's light or dark appearance.

Read `PROGRESS.md` for verification results and `ROADMAP.md` for the plan.

## How to run and check
```bash
./setup.sh                              # venv, tests, frontend install, production build
./start.sh                              # http://127.0.0.1:8765
cd backend && .venv/bin/python -m pytest          # 48 tests, all passing
cd frontend && npm run typecheck && npm run lint && npm run build
```

Data lives in `~/FLOWSTATE-Data` (override with `FLOWSTATE_DATA_DIR`). Delete nothing in there unless you intend to lose data.

## Top priorities for the next session
1. **Add Alembic migrations before any real data is stored.** Tables are currently created by `create_all`. Schema changes after real data exists will break it.
2. **Confirm the cash-flow chart in a real browser.** Headless capture did not paint the bars.
3. **Add statement reconciliation.** Opening balance plus imported movements should equal the statement closing balance. Show the result on the import preview.
4. **Add a way to remove mistakes.** Accounts and imports with no transactions can't be deleted yet. There is deliberately no delete for transactions or ledger entries; decide how corrections should work before adding one.
5. **Decide on date order for slash dates.** Day-first is assumed. Add a choice on import.

## Things a new engineer will trip over
- **Money is integer cents.** Do not reintroduce floats. The API accepts decimal strings and converts them.
- **Liability balances are "owed", and can be negative when overpaid.** That is intentional.
- **Excluded transactions still change balances.** Exclusion only affects income and spending.
- **Lending repayments and loan disbursements must be categorised by hand.** Only loans *to* a named person get an automatic category. An incoming payment from a borrower will count as income until it is categorised. The dashboard flags uncategorised incoming payments. Keep this check.
- **Transfer matching is conservative.** It links only one-to-one candidates. Expect unlinked transfers when amounts repeat.
- **Monthly figures describe the latest month with activity,** not the calendar month. The header shows which month.
- **Duplicate detection depends on row order within a file.** It is deterministic but imperfect for overlapping statements. Always review the preview.
- **The ledger never edits or deletes entries.** A correction is a new entry.

## Known defects and risks
- Chart bars not confirmed in a real browser (see above).
- Main JavaScript bundle is 756 kB. Code-split the pages.
- No migrations, no reconciliation, no delete operations for mistakes.
- Dates with slash separators are day-first only.
- The optional request body for borrower entries accepts a transaction id but the interface does not yet let you link one.
- The borrower statement's amount column shows the signed movement and the balance column shows the running total. Confirm this matches what a borrower expects before sending one.

## Explicitly not built
PDF statements, the document upload centre, FNB parsing, OCR, document preview, reconciliation, the investigation workspace, recurring detection, Ollama integration, demo mode. Do not claim any of these work until they are built and tested.

## Repository notes
- The repository is public. Never commit real data. Test fixtures are synthetic: `backend/tests/fixtures/*.csv`.
- Commits made from this session carry the `Co-Authored-By` and `Claude-Session` trailers.
