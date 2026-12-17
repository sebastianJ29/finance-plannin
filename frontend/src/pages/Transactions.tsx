import { useEffect, useMemo, useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, Search, ArrowLeftRight, Eye } from "lucide-react";
import { api, type Account, type Paged, type Transaction } from "../lib/api";
import { Badge, Button, Card, Dialog, EmptyState, ErrorBanner, Field, Input, PageHeader, Select, Textarea } from "../components/ui";
import { formatCents, formatSignedCents, shortDate } from "../lib/money";
import { useDebounced } from "../lib/hooks";

const PAGE_SIZE = 25;

export function TransactionsPage({ initialAccountId }: { initialAccountId?: number }) {
  const [q, setQ] = useState("");
  const [accountId, setAccountId] = useState<string>(initialAccountId ? String(initialAccountId) : "");
  const [category, setCategory] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<Transaction | null>(null);

  useEffect(() => {
    setAccountId(initialAccountId ? String(initialAccountId) : "");
    setPage(1);
  }, [initialAccountId]);

  const debouncedQ = useDebounced(q, 250);
  useEffect(() => setPage(1), [debouncedQ, accountId, category, start, end]);

  const accounts = useQuery({ queryKey: ["accounts"], queryFn: () => api.get<Account[]>("/api/accounts") });
  const categories = useQuery({ queryKey: ["categories"], queryFn: () => api.get<string[]>("/api/categories") });

  const params = new URLSearchParams({ page: String(page), page_size: String(PAGE_SIZE) });
  if (debouncedQ) params.set("q", debouncedQ);
  if (accountId) params.set("account_id", accountId);
  if (category) params.set("category", category);
  if (start) params.set("start", start);
  if (end) params.set("end", end);

  const transactions = useQuery({
    queryKey: ["transactions", params.toString()],
    queryFn: () => api.get<Paged<Transaction>>(`/api/transactions?${params.toString()}`),
    placeholderData: (prev) => prev,
  });

  const totalPages = Math.max(1, Math.ceil((transactions.data?.total ?? 0) / PAGE_SIZE));
  const accountName = useMemo(() => {
    const map = new Map((accounts.data ?? []).map((a) => [a.id, a.name]));
    return (id: number) => map.get(id) ?? `Account ${id}`;
  }, [accounts.data]);

  const hasAccounts = (accounts.data ?? []).length > 0;

  return (
    <>
      <PageHeader title="Transactions" subtitle="Search, filter and correct your records. Original imported values are always kept." />

      <Card className="mb-4 p-4">
        <div className="grid gap-3 md:grid-cols-[1.4fr_1fr_1fr_1fr_1fr]">
          <div className="relative">
            <Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--muted)]" />
            <Input className="pl-9" placeholder="Search description, merchant or notes" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search transactions" />
          </div>
          <Select value={accountId} onChange={(e) => setAccountId(e.target.value)} aria-label="Account">
            <option value="">All accounts</option>
            {(accounts.data ?? []).map((a) => (
              <option key={a.id} value={a.id}>
                {a.name}
              </option>
            ))}
          </Select>
          <Select value={category} onChange={(e) => setCategory(e.target.value)} aria-label="Category">
            <option value="">All categories</option>
            {(categories.data ?? []).map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </Select>
          <Input type="date" value={start} onChange={(e) => setStart(e.target.value)} aria-label="From date" />
          <Input type="date" value={end} onChange={(e) => setEnd(e.target.value)} aria-label="To date" />
        </div>
      </Card>

      {transactions.error && <ErrorBanner message={(transactions.error as Error).message} />}

      <Card className="p-0">
        {!hasAccounts && !accounts.isLoading ? (
          <EmptyState icon={<ArrowLeftRight size={24} />} title="No accounts yet" body="Add an account, then import a statement to see transactions." />
        ) : transactions.data && transactions.data.items.length === 0 ? (
          <EmptyState
            icon={<ArrowLeftRight size={24} />}
            title={transactions.data.total === 0 && !debouncedQ && !accountId && !category && !start && !end ? "No transactions yet" : "No matches"}
            body="Try a different search or date range, or import a statement for this account."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] text-sm">
              <thead>
                <tr className="text-left text-xs uppercase tracking-wide text-[var(--muted)]">
                  <th className="px-5 py-3 font-medium">Date</th>
                  <th className="px-3 py-3 font-medium">Description</th>
                  <th className="px-3 py-3 font-medium">Account</th>
                  <th className="px-3 py-3 font-medium">Category</th>
                  <th className="px-5 py-3 text-right font-medium">Amount</th>
                </tr>
              </thead>
              <tbody>
                {(transactions.data?.items ?? []).map((t) => (
                  <tr
                    key={t.id}
                    onClick={() => setSelected(t)}
                    className="cursor-pointer border-t border-[var(--line)] transition hover:bg-[#2563FF]/[0.04]"
                  >
                    <td className="whitespace-nowrap px-5 py-3 text-[var(--muted)]">{shortDate(t.posted_on)}</td>
                    <td className="px-3 py-3">
                      <div className="font-medium">{t.description}</div>
                      <div className="mt-0.5 flex gap-1.5">
                        {t.is_transfer && <Badge tone="violet">Transfer</Badge>}
                        {t.excluded && <Badge>Excluded</Badge>}
                        {t.notes && <span className="truncate text-xs text-[var(--muted)]">{t.notes}</span>}
                      </div>
                    </td>
                    <td className="px-3 py-3 text-[var(--muted)]">{accountName(t.account_id)}</td>
                    <td className="px-3 py-3">{t.category ? <Badge tone="blue">{t.category}</Badge> : <span className="text-[var(--muted)]">—</span>}</td>
                    <td className={`tabular whitespace-nowrap px-5 py-3 text-right font-semibold ${t.amount_cents > 0 ? "text-[#0E9E68] dark:text-[#5FE3AE]" : ""}`}>
                      {formatSignedCents(t.amount_cents)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {transactions.data && transactions.data.total > 0 && (
          <div className="flex items-center justify-between border-t border-[var(--line)] px-5 py-3 text-sm">
            <span className="text-[var(--muted)]">
              {transactions.data.total} transactions · page {page} of {totalPages}
            </span>
            <div className="flex gap-2">
              <Button variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)} aria-label="Previous page">
                <ChevronLeft size={16} />
              </Button>
              <Button variant="secondary" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)} aria-label="Next page">
                <ChevronRight size={16} />
              </Button>
            </div>
          </div>
        )}
      </Card>

      <TransactionDialog transaction={selected} accountName={selected ? accountName(selected.account_id) : ""} onClose={() => setSelected(null)} />
    </>
  );
}

function TransactionDialog({ transaction, accountName, onClose }: { transaction: Transaction | null; accountName: string; onClose: () => void }) {
  const queryClient = useQueryClient();
  const [form, setForm] = useState({ description: "", merchant: "", category: "", notes: "", excluded: false });
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (transaction) {
      setForm({
        description: transaction.description,
        merchant: transaction.merchant ?? "",
        category: transaction.category ?? "",
        notes: transaction.notes ?? "",
        excluded: transaction.excluded,
      });
      setError(null);
    }
  }, [transaction]);

  const save = useMutation({
    mutationFn: () =>
      api.patch<Transaction>(`/api/transactions/${transaction!.id}`, {
        description: form.description,
        merchant: form.merchant || null,
        category: form.category || null,
        notes: form.notes || null,
        excluded: form.excluded,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["transactions"] });
      queryClient.invalidateQueries({ queryKey: ["categories"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      onClose();
    },
    onError: (err) => setError((err as Error).message),
  });

  const submit = (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    save.mutate();
  };

  return (
    <Dialog open={transaction !== null} onClose={onClose} title="Transaction">
      {transaction && (
        <form onSubmit={submit} className="space-y-4">
          {error && <ErrorBanner message={error} />}
          <div className="rounded-2xl bg-white/50 p-4 dark:bg-white/5">
            <div className="mb-2 flex items-center gap-1.5 text-xs font-medium uppercase tracking-wide text-[var(--muted)]">
              <Eye size={13} /> As imported
            </div>
            <div className="text-sm">{transaction.original.description}</div>
            <div className="mt-1 flex justify-between text-xs text-[var(--muted)]">
              <span>{accountName}</span>
              <span className="tabular">
                {transaction.original.posted_on} · {formatCents(transaction.original.amount_cents)}
                {transaction.original.source_row ? ` · row ${transaction.original.source_row}` : ""}
              </span>
            </div>
          </div>

          <Field label="Display description">
            <Input value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Merchant">
              <Input value={form.merchant} onChange={(e) => setForm({ ...form, merchant: e.target.value })} />
            </Field>
            <Field label="Category">
              <Input list="category-options" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} />
            </Field>
          </div>
          <datalist id="category-options">
            {["Groceries", "Dining", "Transport", "Utilities", "Housing", "Interest", "Bank fees", "Salary", "Lending", "Loan disbursement", "Lending repayment", "Credit card payment", "Transfer"].map((c) => (
              <option key={c} value={c} />
            ))}
          </datalist>
          <Field label="Notes">
            <Textarea value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
          </Field>
          <label className="flex items-start gap-3 rounded-2xl bg-white/50 p-3 text-sm dark:bg-white/5">
            <input type="checkbox" className="mt-1 accent-[#2563FF]" checked={form.excluded} onChange={(e) => setForm({ ...form, excluded: e.target.checked })} />
            <span>
              <span className="font-medium">Exclude from income and spending</span>
              <span className="block text-xs text-[var(--muted)]">Use for movements that are not your income or spending. The bank balance is unchanged.</span>
            </span>
          </label>
          <div className="flex justify-end gap-2 pt-1">
            <Button type="button" variant="secondary" onClick={onClose}>
              Cancel
            </Button>
            <Button type="submit" disabled={save.isPending}>
              {save.isPending ? "Saving…" : "Save"}
            </Button>
          </div>
        </form>
      )}
    </Dialog>
  );
}
