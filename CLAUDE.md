# CLAUDE.md: guidance for Claude working in this repository

FLOWSTATE is a local-first personal finance application that handles real financial records. Read this before changing anything.

## Read first
1. `docs/HANDOVER.md` (current state, known gaps, next steps).
2. `docs/FINANCIAL_METHODOLOGY.md` before touching any calculation.
3. `ROADMAP.md` for the milestone order.

## Non-negotiable rules
- **Never commit real financial data.** No statements, payslips, receipts, databases, account numbers, credentials, API keys or identity documents. Use synthetic fixtures only.
- **Money is integer cents.** Do not introduce `float` into any calculation that affects a balance, total or statement.
- **Original source data is immutable.** `original_*` columns and imported rows are never overwritten. Corrections go into the editable fields.
- **Balances come from transactions and ledger entries, never from typed totals.**
- **Never invent data.** No made-up transactions, interest rates or balances. Missing values stay missing and are shown as missing.
- **Do not claim a bank format is supported** unless it has been tested against a real, verified sample. Note any such sample's provenance in `PROGRESS.md` without including the file.
- **Keep the server bound to `127.0.0.1`.**
- Do not add cloud services, analytics or telemetry.

## Working method
- Make small, verified changes. Run the backend tests and frontend checks after each change.
- Update `PROGRESS.md`, `CHANGELOG.md` and `docs/HANDOVER.md` before finishing.
- Do not claim tests, builds or visual checks were done unless you ran them.
- Preserve the macOS-inspired design: translucent surfaces, vibrant blue, cyan, violet, emerald and coral accents, and light-first styling that follows the system appearance. Do not add a manual theme toggle.
- Do not create decorative controls that do nothing.

## Commands
```bash
cd backend && .venv/bin/python -m pytest
cd frontend && npm run typecheck && npm run lint && npm run build
./start.sh
```

Claude-specific note: this file mirrors AGENTS.md. When the two disagree, AGENTS.md wins.
