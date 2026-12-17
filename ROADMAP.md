# ROADMAP

Milestones are in the order they should be built. Each milestone must end with passing tests, a passing frontend build, updated documentation and a commit.

## Milestone 1: Core ledger (complete, release 0.1.0)
- [x] Project structure, backend, frontend and scripts
- [x] Accounts: add, edit, list with balances
- [x] Transactions: search, filters, pagination, editing with original values kept
- [x] CSV statement import with preview, duplicate detection and skipped rows
- [x] Transfer matching for unambiguous movements
- [x] Dashboard with real data and empty states
- [x] Borrower ledger with monthly balances and CSV statement export
- [x] Test suite on synthetic fixtures

## Milestone 2: Verify and harden (next)
- [ ] Database migrations with Alembic before any real data is stored
- [ ] Opening and closing balance reconciliation for each import
- [ ] Review and fix dashboard chart rendering in a real browser
- [ ] Code-split the interface to bring the main bundle under 500 kB
- [ ] Ambiguous date handling: allow the user to choose day-first or month-first for slash dates
- [ ] Allow deleting mistaken accounts and imports that have no transactions
- [ ] Transfer matching review queue for ambiguous candidates

## Milestone 3: Documents and statements
- [ ] Document upload centre for receipts, payslips, invoices and screenshots, stored locally
- [ ] Document preview
- [ ] PDF text extraction with pdfplumber and pypdf
- [ ] FNB parser framework, then one verified FNB format at a time, each with synthetic fixtures derived from a real layout
- [ ] Review screen for extracted PDF values (no automatic trust)

## Milestone 4: Debt and lending depth
- [ ] Debt schedule: interest charges, fees and principal reduction per period
- [ ] Attribute interest and bank fees to a borrower from linked transactions
- [ ] Link transactions and documents to borrower entries

## Milestone 5: Investigation workspace
- [ ] Investigations with selected accounts, linked transactions and documents
- [ ] Timeline, notes, exclusions and evidence view
- [ ] Trace money across accounts; export findings

## Milestone 6: Insights
- [ ] Recurring payment detection
- [ ] Merchant analysis and monthly trend views
- [ ] Interest and bank fee analysis

## Milestone 7: Local AI foundation
- [ ] Optional Ollama client behind a clean interface
- [ ] Deterministic financial tools that a model can call
- [ ] The application must work fully without Ollama
