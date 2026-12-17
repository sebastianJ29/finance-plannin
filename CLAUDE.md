# CLAUDE.md: guidance for Claude working in this repository

FLOWSTATE is a local-first personal finance application that handles real financial records. Read this before changing anything.

## Read first, in this order
1. `docs/KNOWN_ISSUES.md`: critical defects K1 (path traversal) and K2 (cross-site request forgery) must be fixed before anything else.
2. `docs/HANDOVER.md`: current state, decisions and first steps.
3. `docs/FINANCIAL_METHODOLOGY.md`: read before touching any calculation.
4. `ROADMAP.md`: milestone order.
5. `PROGRESS.md`: what has been verified, and how.

## Non-negotiable rules
- **Never commit real financial data.** No statements, payslips, receipts, databases (`*.db`), account numbers, credentials, API keys or identity documents. Use synthetic fixtures only. Anything under `~/FLOWSTATE-Data` stays out of the repository.
- **Money is integer cents.** Do not introduce `float` into any calculation that affects a balance, total or statement.
- **Original source data is immutable.** `original_*` columns and imported rows are never overwritten. Corrections go into editable fields.
- **Balances come from transactions and ledger entries, never from typed totals.**
- **Never invent data.** No made-up transactions, interest rates or balances. Missing values stay missing and are shown as missing.
- **Do not claim a bank format is supported** unless it has been tested against a real, verified sample. Record the sample's provenance in `PROGRESS.md` without including the file. FNB PDF support is currently NOT implemented.
- **Keep the server bound to `127.0.0.1`.**
- Do not add cloud services, analytics or telemetry.

## Working method
- Make small, verified changes. Add a test for every defect fixed.
- Run the backend tests and frontend checks after each change.
- Update `PROGRESS.md`, `CHANGELOG.md`, `docs/KNOWN_ISSUES.md` and `docs/HANDOVER.md` before finishing.
- Do not claim tests, builds, visual checks or platform support unless you actually ran them. macOS on Apple Silicon has not been tested.
- Preserve the macOS-inspired design: translucent surfaces, vibrant blue, cyan, violet, emerald and coral accents, and light-first styling that follows the system appearance. Do not add a manual theme toggle.
- Do not create decorative controls that do nothing.
- Keep commits focused. Commit messages should describe what changed and why.

## Commands
```bash
./setup.sh
./start.sh
cd backend && .venv/bin/python -m pytest
cd frontend && npm run typecheck && npm run lint && npm run build
```

Claude-specific note: this file mirrors AGENTS.md. When the two disagree, AGENTS.md wins.
