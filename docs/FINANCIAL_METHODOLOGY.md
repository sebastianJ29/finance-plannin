# Financial methodology

Every figure in FLOWSTATE is calculated by deterministic backend code. This document states the rules. Changing a rule is a financial change and must be recorded in `CHANGELOG.md`.

## Units and signs
- Amounts are integer cents of ZAR. `1 234,56` is stored as `123456`.
- On a transaction, **positive is money in** and **negative is money out**.
- Parsing: `DR` means debit (negative), `CR` means credit (positive), parentheses mean negative. Ambiguous input is rejected, not guessed.
- Dates: `YYYY-MM-DD` is read as-is. Slash dates such as `03/10/2026` are read as day-first, which is the South African convention. Month-first dates are not yet supported, and the choice is a known risk (see ROADMAP).

## Account balances
- **Asset accounts** (current, savings): `balance = opening balance + sum of transaction amounts` on or after the opening-balance date.
- **Liability accounts** (credit card, loans, vehicle finance): `owed = opening balance − sum of transaction amounts`. Purchases (negative) increase what is owed. Payments (positive) reduce it. A negative owed amount means the account is overpaid, and it is shown as such.
- Excluding a transaction from analysis does not change the balance. Balances describe the bank's record.

## Income and spending
Calculated per month from transactions where `is_transfer` is false and `excluded` is false.
- **Income**: positive amounts, except categories `Loan disbursement`, `Lending repayment` and `Transfer`.
- **Spending**: the absolute value of negative amounts, except categories `Lending`, `Loan disbursement`, `Transfer` and `Credit card payment`.
- The month shown is the latest month with transaction activity.

## Transfers
- A transfer is a movement between two of the user's own accounts with equal and opposite amounts, posted within three days.
- A pair is linked only when each side has exactly one candidate. Otherwise both stay unlinked for review.
- Linked transfers are excluded from income and spending but still change account balances.
- Credit card repayments are transfers, so they are never counted as spending.

## Interest and fees
- Interest and bank fees are totalled from transactions in the `Interest` and `Bank fees` categories. Categories may be suggested by keyword at import and must be confirmed by the user.
- Account interest rates are stored as basis points (`12.50%` is `1250`). Rates are never invented. A missing rate is shown as "not recorded".
- Interest is not yet calculated from balances and rates. The stored rate is informational.

## Money owed to you (borrower ledger)
- The ledger is separate from bank balances. Bank balances are never used to infer what someone owes.
- Entry kinds and direction:
  - `advance` (money lent), `interest`, `fee`: increase the amount owed.
  - `repayment`: decreases the amount owed.
- `Outstanding = advances + interest + fees − repayments`. An overpayment appears as a negative outstanding balance.
- Each entry amount must be greater than zero. The kind sets the direction.
- Entries are never edited or deleted, so the history stays auditable. A correction is a new entry.
- Monthly outstanding balances are cumulative from the first entry month to the current month.
- Transactions can be linked to ledger entries as evidence. Linking does not change either record's amount.

## Duplicate detection
- A transaction's fingerprint is `SHA-256(account | date | amount | normalised description | occurrence index)`.
- The occurrence index counts identical rows within one file, so two genuine identical purchases on the same day are both kept.
- Rows whose fingerprint already exists for the account are skipped.
- A file whose whole-file SHA-256 has been committed cannot be imported again.
- Known limitation: if two statements number identical rows differently, a repeated purchase may be treated as a duplicate. Review the preview before confirming.

## Statement reconciliation
- For supported FNB Fusion account PDFs, `calculated closing = opening balance + signed transaction movements`.
- For supported FNB credit-card PDFs, the statement balance is an amount owed, so `calculated closing owed = opening owed − signed transaction movements`.
- FNB debits are normalised to negative movements and FNB credits (`Cr`) to positive movements before calculation. Printed running balances on Fusion statements are checked row by row where available.
- A mismatch, missing running balance, missing date or otherwise untrusted row is surfaced in the preview and excluded from automatic commit. The parser reports `needs_review`; it does not repair the statement by guessing.
- Generic CSV imports do not receive this check unless the format exposes statement balances in a future format-specific parser.

## Never
- Never count a loan disbursement as salary or income.
- Never count a transfer or a credit card repayment as spending.
- Never count an opening balance as a transaction.
- Never let a bank balance stand in for money owed by another person.
- Never change an original imported value.
