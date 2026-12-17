# FLOWSTATE

A local-first personal finance application. It runs on your own Mac, stores your records in a local SQLite database, and shows them in your web browser.

**Release 0.1.0. Not yet safe for real financial data.** Security hardening is still incomplete. Read [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md) before using FLOWSTATE with real records.

## Current import scope

- FNB PDF import supports the verified Fusion account and Private Clients/Premier credit-card layouts supplied for this project. Every PDF preview includes a reconciliation result; rows with balance errors are blocked and text-layer warnings are highlighted for review.
- Other bank PDFs are not supported. Some FNB PDFs may still require review when the PDF text layer omits a description, contains a memo row, or presents a summary without a transaction date.
- CSV statement import remains available with generic column detection. It has not been verified against any bank's real export.
- Document uploads, payslip analysis, generic CSV reconciliation, the investigation workspace, persistent AI memory and local AI integration are not implemented.

Full list: [PROGRESS.md](PROGRESS.md) and [ROADMAP.md](ROADMAP.md).

## What works

- Accounts: add and edit current, savings, credit card, personal loan, revolving and vehicle finance accounts.
- Transactions: search, filter, paginate and edit, with the original imported values kept.
- CSV statement import: preview every row, skip any you do not want, then confirm. Duplicates are detected.
- Transfers between your own accounts are linked where unambiguous.
- Dashboard with cash, income, spending, debt, interest, cash flow and insights.
- Lending ledger for money lent to other people, with repayments and a CSV statement export.

---

## Install and run on a Mac (Apple Silicon, M1)

These steps are written for macOS on Apple Silicon. See "Verification status" below for what has and has not been tested.

### 1. One-time: install the tools

Open **Terminal** (Applications → Utilities → Terminal).

If Homebrew is not installed, install it. This is the official command from https://brew.sh:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Follow its instructions, including the final "Next steps" lines it prints so that `brew` is on your PATH.

Then install Python 3.13, Node.js and Git:

```bash
brew install python@3.13 node git
```

Check the versions. Python must be 3.11 or newer and Node must be 20 or newer:

```bash
python3 --version
node --version
npm --version
```

On Apple Silicon, Homebrew installs to `/opt/homebrew`. If `python3 --version` still shows an older version (macOS ships an old Python), make sure `/opt/homebrew/bin` comes before `/usr/bin` in your PATH. Restart Terminal after changing it.

If macOS asks to install **Command Line Developer Tools**, accept and wait for it to finish.

### 2. Get the code

Choose where to keep the project. This example uses your home folder:

```bash
cd ~
git clone https://github.com/sebastianJ29/finance-plannin FLOWSTATE
cd FLOWSTATE
```

### 3. One-time: set up FLOWSTATE

```bash
./setup.sh
```

This creates a Python environment inside `backend/.venv`, installs the backend packages, runs the backend tests, installs the frontend packages and builds the interface. The first run can take several minutes. It ends with `Setup complete` when it succeeds.

If you see `permission denied`, run `chmod +x setup.sh start.sh` and try again.

### 4. Start FLOWSTATE

```bash
./start.sh
```

Leave this Terminal window open. Then open **http://127.0.0.1:8765** in Safari or Chrome.

To stop FLOWSTATE, return to the Terminal window and press **Control + C**.

If port 8765 is already in use, start on another port:

```bash
FLOWSTATE_PORT=8800 ./start.sh
```

Then open http://127.0.0.1:8800.

### 5. Where your data lives

Your records are stored outside the project folder, in **`~/FLOWSTATE-Data`**:

- `flowstate.db`: the SQLite database with accounts, transactions and ledger entries.
- `documents/`: copies of imported statement files.

To use a different location, set `FLOWSTATE_DATA_DIR` before starting:

```bash
FLOWSTATE_DATA_DIR=~/Documents/FLOWSTATE-Private ./start.sh
```

**Back up** by stopping FLOWSTATE and copying the data folder somewhere safe. Do not copy it into the project folder or into Git.

**Reset** (this deletes all your data): stop FLOWSTATE, then move `~/FLOWSTATE-Data` to the Trash.

### 6. Updating

```bash
cd ~/FLOWSTATE
git pull
./setup.sh
```

### Development mode (optional)

Use two Terminal windows. In the first, run the API:

```bash
cd ~/FLOWSTATE/backend
.venv/bin/uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8765
```

In the second, run the interface with live reload:

```bash
cd ~/FLOWSTATE/frontend
npm run dev
```

Open http://127.0.0.1:5173.

### Tests and checks

```bash
cd ~/FLOWSTATE/backend && .venv/bin/python -m pytest
cd ~/FLOWSTATE/frontend && npm run typecheck && npm run lint && npm run build
```

## Verification status

| Environment | Result |
| --- | --- |
| Linux sandbox, Python 3.13.18, Node 22.23.5, from a fresh clone of the repository | `setup.sh` completed; backend tests passed; typecheck, lint and build passed; `start.sh` served the API and interface |
| **macOS on Apple Silicon (M1)** | **Not yet tested.** The steps above are written for macOS but have not been run on a Mac. |

## Privacy and security

- The server binds to `127.0.0.1` and is not meant to be reachable from other computers.
- **Local-only security boundary:** the server has no authentication and must remain bound to `127.0.0.1`. Mutating requests carrying an unrelated `Origin` or `Referer` are rejected, and the static file fallback is confined to the built interface directory. See [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md) for remaining risks.
- No cloud services, analytics or telemetry are used.
- Only the last four digits of an account number are stored.
- Never commit real statements, databases, credentials or identity documents. The repository's `.gitignore` excludes them, but check every commit.
- Test fixtures in `backend/tests/fixtures` are synthetic.

## Documentation

- [docs/HANDOVER.md](docs/HANDOVER.md): start here if you are continuing development.
- [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md): every known bug and risk, with severity.
- [AGENTS.md](AGENTS.md) and [CLAUDE.md](CLAUDE.md): rules for AI coding agents.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): structure and design decisions.
- [docs/FINANCIAL_METHODOLOGY.md](docs/FINANCIAL_METHODOLOGY.md): how every figure is calculated.
- [PROGRESS.md](PROGRESS.md), [ROADMAP.md](ROADMAP.md), [CHANGELOG.md](CHANGELOG.md).
