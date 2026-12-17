import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Download, HandCoins, Plus, Scale, UserRound } from "lucide-react";
import { api, type BorrowerDetail, type BorrowerSummary } from "../lib/api";
import { Badge, Button, Card, Dialog, EmptyState, ErrorBanner, Field, Input, PageHeader, Select, Textarea } from "../components/ui";
import { formatCents, monthLabel, normaliseRandInput, shortDate } from "../lib/money";

const KIND_LABEL: Record<BorrowerDetail["entries"][number]["kind"], string> = {
  advance: "Money lent",
  repayment: "Repayment",
  interest: "Interest",
  fee: "Bank fee",
};

export function DebtPage() {
  const queryClient = useQueryClient();
  const [selected, setSelected] = useState<number | null>(null);
  const [creating, setCreating] = useState(false);
  const borrowers = useQuery({ queryKey: ["borrowers"], queryFn: () => api.get<BorrowerSummary[]>("/api/borrowers") });
  const list = borrowers.data ?? [];

  if (selected !== null) {
    return <BorrowerView id={selected} onBack={() => setSelected(null)} />;
  }

  const totalOwed = list.reduce((s, b) => s + b.outstanding_cents, 0);

  return (
    <>
      <PageHeader
        title="Debt & Lending"
        subtitle="A separate ledger for money you have lent to other people. Bank balances are not used here."
        actions={
          <Button onClick={() => setCreating(true)}>
            <Plus size={16} /> New borrower
          </Button>
        }
      />

      {borrowers.error && <ErrorBanner message={(borrowers.error as Error).message} />}

      {list.length > 0 && (
        <div className="mb-6 grid gap-4 sm:grid-cols-3">
          <Card>
            <div className="text-xs text-[var(--muted)]">Owed to you</div>
            <div className="tabular mt-1 text-2xl font-semibold">{formatCents(totalOwed)}</div>
          </Card>
          <Card>
            <div className="text-xs text-[var(--muted)]">Borrowers</div>
            <div className="tabular mt-1 text-2xl font-semibold">{list.length}</div>
          </Card>
          <Card>
            <div className="text-xs text-[var(--muted)]">Total advanced</div>
            <div className="tabular mt-1 text-2xl font-semibold">{formatCents(list.reduce((s, b) => s + b.advanced_cents, 0))}</div>
          </Card>
        </div>
      )}

      {list.length === 0 && !borrowers.isLoading ? (
        <Card>
          <EmptyState
            icon={<Scale size={26} />}
            title="No lending records yet"
            body="Create a borrower, then record each amount you lend, each repayment, and any interest or fees that belong to the loan."
            action={<Button onClick={() => setCreating(true)}>Create a borrower</Button>}
          />
        </Card>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {list.map((b) => (
            <button key={b.id} onClick={() => setSelected(b.id)} className="text-left">
              <Card className="h-full transition hover:-translate-y-0.5 hover:shadow-float">
                <div className="mb-4 flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-br from-[#22C7F0] to-[#7C5CFF] text-white">
                    <UserRound size={18} />
                  </div>
                  <div className="font-semibold">{b.name}</div>
                </div>
                <div className="text-xs text-[var(--muted)]">Outstanding</div>
                <div className="tabular text-2xl font-semibold">{formatCents(b.outstanding_cents)}</div>
                <div className="mt-3 flex gap-2">
                  <Badge tone="blue">Lent {formatCents(b.advanced_cents)}</Badge>
                  <Badge tone="green">Repaid {formatCents(b.repaid_cents)}</Badge>
                </div>
              </Card>
            </button>
          ))}
        </div>
      )}

      <NewBorrowerDialog open={creating} onClose={() => setCreating(false)} onCreated={(id) => { queryClient.invalidateQueries({ queryKey: ["borrowers"] }); setCreating(false); setSelected(id); }} />
    </>
  );
}

function NewBorrowerDialog({ open, onClose, onCreated }: { open: boolean; onClose: () => void; onCreated: (id: number) => void }) {
  const [name, setName] = useState("");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const create = useMutation({
    mutationFn: () => api.post<{ id: number }>("/api/borrowers", { name, notes: notes || null }),
    onSuccess: (b) => {
      setName("");
      setNotes("");
      onCreated(b.id);
    },
    onError: (err) => setError((err as Error).message),
  });
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return setError("Enter the borrower's name.");
    setError(null);
    create.mutate();
  };
  return (
    <Dialog open={open} onClose={onClose} title="New borrower">
      <form onSubmit={submit} className="space-y-4">
        {error && <ErrorBanner message={error} />}
        <Field label="Name">
          <Input value={name} onChange={(e) => setName(e.target.value)} autoFocus />
        </Field>
        <Field label="Notes" hint="Optional">
          <Textarea value={notes} onChange={(e) => setNotes(e.target.value)} />
        </Field>
        <div className="flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={create.isPending}>
            Create
          </Button>
        </div>
      </form>
    </Dialog>
  );
}

function BorrowerView({ id, onBack }: { id: number; onBack: () => void }) {
  const queryClient = useQueryClient();
  const detail = useQuery({ queryKey: ["borrower", id], queryFn: () => api.get<BorrowerDetail>(`/api/borrowers/${id}`) });
  const [entryOpen, setEntryOpen] = useState(false);

  if (detail.isLoading) return <div className="text-sm text-[var(--muted)]">Loading ledger…</div>;
  if (detail.error) return <ErrorBanner message={(detail.error as Error).message} />;
  const b = detail.data!;

  return (
    <>
      <button onClick={onBack} className="mb-4 text-sm font-medium text-[#1F5BFF] dark:text-[#7FB0FF]">
        ← All borrowers
      </button>
      <PageHeader
        title={b.name}
        subtitle="Every entry is kept. Corrections are added as new entries rather than edits, so the history stays auditable."
        actions={
          <>
            <a
              href={`/api/borrowers/${id}/statement.csv`}
              className="inline-flex items-center gap-2 rounded-full bg-white/70 px-4 py-2 text-sm font-medium text-[var(--text)] shadow-sm hover:bg-white dark:bg-white/10"
            >
              <Download size={16} /> Export statement
            </a>
            <Button onClick={() => setEntryOpen(true)}>
              <HandCoins size={16} /> Record entry
            </Button>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Card>
          <div className="text-xs text-[var(--muted)]">Outstanding</div>
          <div className="tabular mt-1 text-2xl font-semibold">{formatCents(b.totals.outstanding_cents)}</div>
        </Card>
        <Card>
          <div className="text-xs text-[var(--muted)]">Lent</div>
          <div className="tabular mt-1 text-xl font-semibold">{formatCents(b.totals.advanced_cents)}</div>
        </Card>
        <Card>
          <div className="text-xs text-[var(--muted)]">Repaid</div>
          <div className="tabular mt-1 text-xl font-semibold">{formatCents(b.totals.repaid_cents)}</div>
        </Card>
        <Card>
          <div className="text-xs text-[var(--muted)]">Interest and fees</div>
          <div className="tabular mt-1 text-xl font-semibold">{formatCents(b.totals.interest_cents + b.totals.fees_cents)}</div>
        </Card>
      </div>

      {b.monthly_outstanding.length > 1 && (
        <Card className="mt-4">
          <h2 className="mb-1 text-base font-semibold">Month-end balance</h2>
          <p className="mb-4 text-xs text-[var(--muted)]">What was owed at the end of each month</p>
          <div className="h-[200px]">
            <ResponsiveContainer>
              <AreaChart data={b.monthly_outstanding.map((m) => ({ label: monthLabel(m.month), owed: m.outstanding_cents / 100 }))}>
                <defs>
                  <linearGradient id="owedFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0" stopColor="#22C7F0" stopOpacity={0.5} />
                    <stop offset="1" stopColor="#2563FF" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid vertical={false} stroke="rgba(37,99,255,0.08)" />
                <XAxis dataKey="label" tickLine={false} axisLine={false} tick={{ fill: "var(--muted)", fontSize: 12 }} />
                <YAxis tickLine={false} axisLine={false} tick={{ fill: "var(--muted)", fontSize: 12 }} width={70} tickFormatter={(v) => `R ${Math.round(v).toLocaleString("en-ZA")}`} />
                <Tooltip contentStyle={{ borderRadius: 14, border: "none", background: "rgba(255,255,255,0.92)", color: "#0b1b3a" }} formatter={(v: number) => formatCents(Math.round(v * 100))} />
                <Area type="monotone" dataKey="owed" stroke="#2563FF" strokeWidth={2.5} fill="url(#owedFill)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>
      )}

      <Card className="mt-4 p-0">
        <div className="border-b border-[var(--line)] px-5 py-4 font-semibold">Ledger</div>
        {b.entries.length === 0 ? (
          <EmptyState icon={<HandCoins size={24} />} title="No entries yet" body="Record the amount you lent, then each repayment and any interest or fee." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[560px] text-sm">
              <thead>
                <tr className="text-left text-xs uppercase tracking-wide text-[var(--muted)]">
                  <th className="px-5 py-3 font-medium">Date</th>
                  <th className="px-3 py-3 font-medium">Type</th>
                  <th className="px-3 py-3 font-medium">Note</th>
                  <th className="px-3 py-3 text-right font-medium">Amount</th>
                  <th className="px-5 py-3 text-right font-medium">Balance</th>
                </tr>
              </thead>
              <tbody>
                {b.entries.map((e) => (
                  <tr key={e.id} className="border-t border-[var(--line)]">
                    <td className="whitespace-nowrap px-5 py-3 text-[var(--muted)]">{shortDate(e.entry_date)}</td>
                    <td className="px-3 py-3">
                      <Badge tone={e.kind === "repayment" ? "green" : e.kind === "advance" ? "blue" : "coral"}>{KIND_LABEL[e.kind]}</Badge>
                    </td>
                    <td className="px-3 py-3 text-[var(--muted)]">{e.note ?? "—"}</td>
                    <td className="tabular px-3 py-3 text-right">{formatCents(e.amount_cents)}</td>
                    <td className="tabular px-5 py-3 text-right font-semibold">{formatCents(e.balance_after_cents)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <EntryDialog
        open={entryOpen}
        borrowerId={id}
        onClose={() => setEntryOpen(false)}
        onSaved={() => {
          queryClient.invalidateQueries({ queryKey: ["borrower", id] });
          queryClient.invalidateQueries({ queryKey: ["borrowers"] });
          queryClient.invalidateQueries({ queryKey: ["dashboard"] });
        }}
      />
    </>
  );
}

function EntryDialog({ open, borrowerId, onClose, onSaved }: { open: boolean; borrowerId: number; onClose: () => void; onSaved: () => void }) {
  const today = new Date().toISOString().slice(0, 10);
  const [form, setForm] = useState({ entry_date: today, kind: "advance", amount: "", note: "" });
  const [error, setError] = useState<string | null>(null);
  const save = useMutation({
    mutationFn: () =>
      api.post(`/api/borrowers/${borrowerId}/entries`, {
        entry_date: form.entry_date,
        kind: form.kind,
        amount: normaliseRandInput(form.amount),
        note: form.note || null,
      }),
    onSuccess: () => {
      setForm({ entry_date: today, kind: "advance", amount: "", note: "" });
      onSaved();
      onClose();
    },
    onError: (err) => setError((err as Error).message),
  });
  const submit = (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!form.amount.trim()) return setError("Enter an amount.");
    save.mutate();
  };
  return (
    <Dialog open={open} onClose={onClose} title="Record entry">
      <form onSubmit={submit} className="space-y-4">
        {error && <ErrorBanner message={error} />}
        <div className="grid grid-cols-2 gap-3">
          <Field label="Date">
            <Input type="date" value={form.entry_date} onChange={(e) => setForm({ ...form, entry_date: e.target.value })} />
          </Field>
          <Field label="Type">
            <Select value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>
              <option value="advance">Money lent</option>
              <option value="repayment">Repayment received</option>
              <option value="interest">Interest attributed</option>
              <option value="fee">Bank fee attributed</option>
            </Select>
          </Field>
        </div>
        <Field label="Amount (R)" hint="Enter a positive amount. The type sets the direction.">
          <Input inputMode="decimal" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} placeholder="0.00" />
        </Field>
        <Field label="Note" hint="Optional. For example, the bank reference.">
          <Input value={form.note} onChange={(e) => setForm({ ...form, note: e.target.value })} />
        </Field>
        <div className="flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={save.isPending}>
            Save entry
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
