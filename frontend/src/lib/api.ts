export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: init?.body instanceof FormData ? init.headers : { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* not JSON */
    }
    throw new ApiError(detail, response.status);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const api = {
  get: <T,>(path: string) => request<T>(path),
  post: <T,>(path: string, body?: unknown) =>
    request<T>(path, { method: "POST", body: body instanceof FormData ? body : JSON.stringify(body ?? {}) }),
  patch: <T,>(path: string, body: unknown) => request<T>(path, { method: "PATCH", body: JSON.stringify(body) }),
  del: (path: string) => request<void>(path, { method: "DELETE" }),
};

export type AccountKind = "current" | "savings" | "credit_card" | "personal_loan" | "revolving" | "vehicle_finance";

export interface Account {
  id: number;
  name: string;
  kind: AccountKind;
  is_liability: boolean;
  institution: string | null;
  account_last4: string | null;
  opening_balance_cents: number;
  opening_balance_date: string | null;
  interest_rate_percent: string | null;
  credit_limit_cents: number | null;
  balance_cents: number;
}

export interface Transaction {
  id: number;
  account_id: number;
  posted_on: string;
  amount_cents: number;
  description: string;
  merchant: string | null;
  category: string | null;
  notes: string | null;
  excluded: boolean;
  is_transfer: boolean;
  transfer_pair_id: number | null;
  original: { posted_on: string; description: string; amount_cents: number; source_row: number | null };
  import_batch_id: number | null;
}

export interface Paged<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface ImportBatch {
  id: number;
  account_id: number;
  filename: string;
  source_format: string;
  status: "pending" | "committed";
  row_count: number;
  imported_count: number;
  duplicate_count: number;
  created_at: string;
  rows?: PreviewRow[];
  reconciliation?: Reconciliation | null;
}

export interface PreviewRow {
  row_number: number;
  posted_on: string | null;
  description: string;
  amount_cents: number | null;
  duplicate: boolean;
  error: string | null;
  warning: string | null;
}

export interface Reconciliation {
  status: "passed" | "needs_review" | null;
  statement_start: string | null;
  statement_end: string | null;
  opening_balance_cents: number;
  closing_balance_cents: number;
  calculated_closing_balance_cents: number;
  difference_cents: number;
}

export interface Dashboard {
  as_of: string;
  empty: boolean;
  available_cash_cents: number;
  total_debt_cents: number;
  owed_to_me_cents: number;
  interest_paid_cents: number;
  bank_fees_cents: number;
  month: { year: number; month: number; income_cents: number; spending_cents: number };
  cash_flow: { month: string; income_cents: number; spending_cents: number }[];
  spending_breakdown: { category: string; amount_cents: number }[];
  liabilities: { id: number; name: string; kind: string; owed_cents: number; interest_rate_bps: number | null; credit_limit_cents: number | null }[];
  recent_transactions: { id: number; posted_on: string; description: string; amount_cents: number; category: string | null; is_transfer: boolean }[];
  insights: string[];
}

export interface BorrowerSummary {
  id: number;
  name: string;
  outstanding_cents: number;
  advanced_cents: number;
  repaid_cents: number;
}

export interface BorrowerDetail {
  id: number;
  name: string;
  notes: string | null;
  totals: { advanced_cents: number; repaid_cents: number; interest_cents: number; fees_cents: number; outstanding_cents: number };
  entries: {
    id: number;
    entry_date: string;
    kind: "advance" | "repayment" | "interest" | "fee";
    amount_cents: number;
    note: string | null;
    transaction_id: number | null;
    balance_after_cents: number;
  }[];
  monthly_outstanding: { month: string; outstanding_cents: number }[];
}
