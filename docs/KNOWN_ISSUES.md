# Known issues

Status as of 2026-12-17, release 0.1.0. Ordered by severity. Resolved items retain their IDs so the handover history remains traceable.

## Resolved in the current working tree

### K1. Path traversal reads arbitrary local files — resolved
- **Where:** `backend/app/main.py`, the single-page fallback route. The fixed route resolves and confines candidate files to the build directory.
- **Observed before the fix:** on a running server, `GET /../../../../../../etc/hostname` (sent with `--path-as-is`) returned HTTP 200 and the file's contents.
- **Fix:** the static fallback resolves the candidate path and only serves files whose resolved path is inside `FRONTEND_DIST`; regression coverage is in `backend/tests/test_security.py`.

### K2. No protection against cross-site requests (CSRF) — resolved for browser-origin writes
- **Where:** the whole API. There is no authentication or session token. The fixed middleware rejects mutating requests with unrelated browser origins, while CORS controls what browsers may *read*.
- **Observed before the fix:** a multipart `POST /api/imports` sent with `Origin: https://evil.example` was processed by the application.
- **Fix:** mutating requests with an unrelated `Origin` or `Referer` are rejected with HTTP 403. Requests without either header remain available to local CLI/native clients. Regression coverage is in `backend/tests/test_security.py`.

The app still has no authentication and must remain local-only; this is origin protection, not an account/session security model.

## High

### K3. FNB PDF support is layout-specific and partially reviewable
- Fusion account and Private Clients/Premier credit-card PDFs are supported for the supplied layouts.
- Some statements remain `needs_review` when the PDF text layer omits a description, includes a memo line that does not change the balance, or presents a card-facility summary without a transaction date. The importer reports these rows instead of inventing values.
- Other banks' PDFs and unverified FNB layouts are not supported. Real statement files are intentionally kept outside the repository.

### K4. Schema changes will break existing databases
- Tables are created with `create_all`, which does not alter existing tables. Adding or renaming a column in `models.py` will leave an existing `flowstate.db` incompatible. Alembic is not set up.

### K5. Incoming borrower repayments count as income until categorised
- A deposit such as `PAYMENT FROM <name>` has no category, so it is included in monthly income. The dashboard shows a warning count, but the figure is still included. Nothing identifies a borrower's payment automatically, by design.

### K6. Reconciliation is format-dependent
- Supported FNB PDFs are checked against opening and closing balances. Rows that cannot be reconciled are marked with an error and excluded from automatic commit.
- Generic CSV imports do not expose opening/closing statement balances and therefore do not receive this check yet.

## Medium

### K7. Duplicate detection can misjudge overlapping statements
- Fingerprints use an occurrence index within a file. If two overlapping statements list identical rows in a different order, a genuine repeat purchase may be treated as a duplicate, or a real duplicate may be kept. The preview lets the user see and skip rows, but the default selection is automatic.

### K8. Slash dates are read day-first only
- `03/10/2026` is read as 3 October. A month-first bank export will be mis-dated silently, with no warning and no per-import choice.

### K9. Transfer matching is conservative but incomplete
- Pairs are linked only when each side has exactly one candidate. Repeated amounts within three days stay unlinked and still count as income or spending. There is no review queue.

### K10. Mistakes cannot be removed
- Accounts, imports with transactions, transactions and ledger entries cannot be deleted. A wrong account, import or entry must be left in place and corrected by other means. Deliberate for auditability, but no undo exists.

### K11. A discarded preview leaves its file on disk
- Discarding a pending import deletes its database row but not `documents/<sha256>.csv` in the data directory. The file is not in the repository. It is a privacy-relevant leftover in the data directory.

### K12. Interest is not calculated
- Account interest rates are stored as informational values only. Interest figures come from transactions categorised as `Interest`. Nothing is derived from balances and rates.

### K13. Borrower ledger has no edit, delete or link UI
- Entries cannot be corrected, only added. The API accepts a `transaction_id` for evidence links, but the interface does not offer it.
- Borrower statement CSV shows repayments as negative amounts in the `amount_zar` column and a running `balance_after_zar`. Confirm this matches what a borrower should see before the export is sent to anyone.

### K14. Account kind is fixed; opening balance changes history
- The account type cannot be changed after creation. Editing the opening balance or opening date changes every derived balance, with no history kept.

### K15. Monthly figures use the latest active month
- The "Monthly income" and "Monthly spending" cards describe the latest month with transactions, not the calendar month. The header states the month, but the label may be read as current.

## Low

### K16. Cash-flow chart bars not confirmed in a real browser
- In a headless Chrome capture the bars were present in the DOM but not painted. Confirm in Safari and Chrome on macOS.

### K17. Main JavaScript bundle is 756 kB
- Vite warns above 500 kB. Pages are not code-split.

### K18. No automated frontend tests
- The interface has type checking, linting and a production build, but no unit or end-to-end tests. Its behaviour was checked only by screenshots and manual API calls.

### K19. Routing and state
- Navigation uses hash routing, and the account filter on the Transactions page is passed in the URL. There is no test coverage for this.

### K20. Dashboard date uses the server clock
- The "as of" date comes from the server clock. Behaviour near midnight or across time zones is untested.

### K21. Pending imports are kept until confirmed or discarded
- A preview left unconfirmed appears in import history as "Awaiting review". Re-uploading the same file replaces that pending preview.

### K22. Upload size is checked after reading the file into memory
- Files over 10 MB are rejected, but only after the whole upload has been read. Acceptable for a local single user; a concern for any wider deployment.

## Not verified
- Behaviour on macOS and Apple Silicon. The project was set up and tested on Linux only (see `PROGRESS.md`).
- Generic bank-PDF behaviour. Only the supplied FNB layouts were inspected; the real files are not stored in Git.
