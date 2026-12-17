# Architecture

## Shape
A modular monolith with two parts that run as one local application:

- `backend/`: FastAPI service with SQLAlchemy and SQLite. Serves the JSON API under `/api` and, when built, the React interface.
- `frontend/`: React, TypeScript, Vite, Tailwind CSS, TanStack Query, Recharts and Motion.

The browser talks only to `127.0.0.1`. There are no external services.

## Backend layout
```
backend/app/
  main.py          application factory; mounts API and built interface
  config.py        data directory (outside the repo), port
  db.py            SQLAlchemy base, engine with SQLite foreign keys and WAL
  models.py        Account, ImportBatch, Transaction, Borrower, BorrowerEntry
  money.py         bank-style amount parsing and formatting, integer cents
  api/
    routes.py      HTTP routes
    schemas.py     request models
  services/
    csv_import.py  generic CSV parser
    fingerprint.py duplicate fingerprints
    imports.py     preview-then-commit import workflow
    transfers.py   transfer matching
    balances.py    account balances and debt
    ledger.py      borrower ledger
    categorise.py  starter keyword categories
    analytics.py   dashboard and spending analytics
backend/tests/     pytest suite; fixtures are synthetic
```

## Key decisions
- **Integer cents everywhere in storage and the API.** Decimal strings are accepted from users and converted at the edge.
- **Two-step import.** A file is parsed and stored, then shown for review. Only the confirmed rows are written.
- **Original and corrected values are separate columns.** `original_*` is written once. Editable fields are separate.
- **Fingerprints.** A SHA-256 of account, date, amount, normalised description and occurrence index within the file. Used to skip rows already saved.
- **File identity.** A SHA-256 of the whole file. Committed files cannot be imported again.
- **Conservative transfer matching.** Pairs are linked only when there is exactly one candidate on each side.
- **Separate ledger for lending.** Borrower balances never touch bank balances.
- **Data outside the repository.** Default `~/FLOWSTATE-Data`, set by `FLOWSTATE_DATA_DIR`.

## Frontend layout
```
frontend/src/
  App.tsx          shell, sidebar, bottom navigation, hash routing
  pages/           Dashboard, Accounts, Transactions, Imports, Debt
  components/      UI primitives in shadcn-like style, logo
  lib/api.ts       typed API client and shared types
  lib/money.ts     display-only formatting of cents
  lib/hooks.ts     small hooks
```

## Design system
- Background: soft ice-blue gradients with cyan, violet and emerald glows.
- Surfaces: translucent glass with backdrop blur and a soft inner highlight.
- Accents: electric blue for primary actions, cyan, violet, emerald for income, coral for spending and warnings.
- Appearance follows `prefers-color-scheme`. There is no manual toggle.
- Layout: translucent sidebar on wide screens, floating bottom bar on phones.

## Extension points
- Add a statement format: add a parser in `services/` that returns the same row structure as `csv_import.parse_csv`. Everything after it is shared.
- Add a route: add it to `api/routes.py`, then a typed function in `frontend/src/lib/api.ts`.
- Local AI: not started. Deterministic financial tools should be exposed to any future model rather than letting it compute figures.
