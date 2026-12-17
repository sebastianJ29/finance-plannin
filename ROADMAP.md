# ROADMAP

Ordered by what Codex should do next. Each milestone ends with passing tests, a passing frontend build, updated documentation and a commit. Known issues are in `docs/KNOWN_ISSUES.md`; the IDs below refer to them.

## Milestone 0: Release 0.1.0 (complete)
- [x] Project scaffold, scripts, documentation
- [x] Accounts with liability balances
- [x] Transactions with original values preserved
- [x] CSV import with review, duplicate detection and history
- [x] Transfer matching for unambiguous pairs
- [x] Dashboard, borrower ledger, CSV export
- [x] 48 backend tests on synthetic fixtures

## Milestone 1: Security and safety (do first)
- [x] Fix path traversal in the static file fallback (K1), with a test
- [x] Fix cross-site request forgery on all mutating routes (K2), with tests
- [ ] Add a frontend smoke test covering the interface's API calls
- [ ] Re-test the two probes from `PROGRESS.md` and record the results

## Milestone 2: Data integrity
- [ ] Alembic migrations with an initial migration for the current schema (K4)
- [x] Opening and closing balance reconciliation for supported FNB PDF imports (K6, with unresolved rows held for review)
- [ ] Choice of day-first or month-first for slash dates on import (K8)
- [ ] Clean up discarded import files (K11)
- [ ] Ways to remove mistaken accounts and imports with no transactions (K10)
- [ ] Review queue for ambiguous transfer candidates (K9)

## Milestone 3: Document ingestion
- [ ] Document upload centre for statements, receipts, invoices, payslips and screenshots, stored locally
- [ ] Document preview
- [ ] PDF text extraction (pdfplumber, pypdf); no parsing claims until a format is verified
- [ ] Review screen for every extracted value; no automatic trust

## Milestone 4: FNB statements (partially complete)
- [x] Parser framework for bank statements
- [x] FNB parser for the verified Fusion and Private Clients/Premier credit-card layouts; real samples remain outside the repository and synthetic positioned-text tests cover the parser
- [x] Statement period, opening and closing balance, dates, descriptions, amounts and debit/credit indicators are extracted where exposed by the PDF and checked by reconciliation
- [ ] Resolve remaining supplied-statement review cases caused by PDF text-layer and undated-summary limitations

## Milestone 5: Payslip analysis
- [ ] Extract gross pay, deductions, net pay and pay period from payslips for review
- [ ] Link payslip income to the income figures without double counting

## Milestone 6: Debt and lending depth
- [ ] Interest calculation from balances and stored rates, shown separately from bank-reported interest (K12)
- [ ] Attribute interest and fees to borrowers from linked transactions
- [ ] Interface to link transactions and documents to borrower entries (K13)
- [ ] Corrections to ledger entries as audited adjustments (K13)

## Milestone 7: Investigation workspace
- [ ] Investigations with selected accounts, linked transactions and documents
- [ ] Timeline, notes, exclusions and evidence view
- [ ] Trace money across accounts; export findings

## Milestone 8: Insights
- [ ] Recurring payment detection
- [ ] Merchant analysis and monthly trends
- [ ] Bank fee analysis

## Milestone 9: Persistent memory
- [ ] Store user-approved financial context locally, separate from raw records
- [ ] Clear controls to view, edit and delete memory

## Milestone 10: Local AI
- [ ] Optional Ollama client behind a clean interface
- [ ] Deterministic financial tools that a model calls; figures are never produced by the model
- [ ] The application works fully without Ollama
