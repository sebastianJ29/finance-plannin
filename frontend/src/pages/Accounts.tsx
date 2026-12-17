import { useState, type FormEvent } from "react";
import { useMutation, useQueryClient, useQuery } from "@tanstack/react-query";
import { CreditCard, Landmark, PiggyBank, Plus, Wallet, Car, Pencil, Repeat, Banknote, ArrowRight } from "lucide-react";
import { api, type Account, type AccountKind } from "../lib/api";
import { Badge, Button, Card, Dialog, EmptyState, ErrorBanner, Field, Input, PageHeader, Select } from "../components/ui";
import { formatCents, normaliseRandInput } from "../lib/money";
import { navigate } from "../App";

const KIND_LABEL: Record<AccountKind, string> = {
  current: "Current account",
  savings: "Savings account",
  credit_card: "Credit card",
  personal_loan: "Personal loan",
  revolving: "Revolving loan",
  vehicle_finance: "Vehicle finance",
};

const KIND_ICON: Record<AccountKind, typeof Wallet> = {
  current: Wallet,
  savings: PiggyBank,
  credit_card: CreditCard,
  personal_loan: Banknote,
  revolving: Repeat,
  vehicle_finance: Car,
};

interface FormState {
  name: string;
  kind: AccountKind;
  institution: string;
  account_last4: string;
  opening_balance: string;
  opening_balance_date: string;
  interest_rate_percent: string;
  credit_limit: string;
}

function emptyForm(): FormState {
  return { name: "", kind: "current", institution: "", account_last4: "", opening_balance: "", opening_balance_date: "", interest_rate_percent: "", credit_limit: "" };
}

function fromAccount(a: Account): FormState {
  return {
    name: a.name,
    kind: a.kind,
    institution: a.institution ?? "",
    account_last4: a.account_last4 ?? "",
    opening_balance: (a.opening_balance_cents / 100).toFixed(2),
    opening_balance_date: a.opening_balance_date ?? "",
    interest_rate_percent: a.interest_rate_percent ?? "",
    credit_limit: a.credit_limit_cents !== null ? (a.credit_limit_cents / 100).toFixed(2) : "",
  };
}

export function AccountsPage() {
  const queryClient = useQueryClient();
  const [editing, setEditing] = useState<Account | null>(null);
  const [creating, setCreating] = useState(false);
  const accounts = useQuery({ queryKey: ["accounts"], queryFn: () => api.get<Account[]>("/api/accounts") });

  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ["accounts"] });
    queryClient.invalidateQueries({ queryKey: ["dashboard"] });
  };

  const list = accounts.data ?? [];
  const assets = list.filter((a) => !a.is_liability);
  const liabilities = list.filter((a) => a.is_liability);

  return (
    <>
      <PageHeader
        title="Accounts"
        subtitle="Bank accounts, cards and loans. Balances are calculated from your records."
        actions={
          <Button onClick={() => setCreating(true)}>
            <Plus size={16} /> Add account
          </Button>
        }
      />

      {accounts.error && <ErrorBanner message={(accounts.error as Error).message} />}

      {list.length === 0 && !accounts.isLoading ? (
        <Card>
          <EmptyState
            icon={<Landmark size={26} />}
            title="No accounts yet"
            body="Add the accounts you want to track. Opening balances are stored as you enter them, and transactions are added when you import statements."
            action={<Button onClick={() => setCreating(true)}>Add your first account</Button>}
          />
        </Card>
      ) : (
        <>
          {assets.length > 0 && <Group title="Cash" accounts={assets} onEdit={setEditing} />}
          {liabilities.length > 0 && <Group title="Debt" accounts={liabilities} onEdit={setEditing} />}
        </>
      )}

      <AccountDialog
        key={editing ? `edit-${editing.id}` : creating ? "new" : "closed"}
        open={creating || editing !== null}
        account={editing}
        onClose={() => {
          setCreating(false);
          setEditing(null);
        }}
        onSaved={refresh}
      />
    </>
  );
}

function Group({ title, accounts, onEdit }: { title: string; accounts: Account[]; onEdit: (a: Account) => void }) {
  return (
    <section className="mb-6">
      <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-[var(--muted)]">{title}</h2>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {accounts.map((account) => {
          const Icon = KIND_ICON[account.kind];
          return (
            <Card key={account.id} className="group relative flex flex-col gap-4">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-[#22C7F0] via-[#2563FF] to-[#7C5CFF] text-white shadow-float">
                    <Icon size={20} />
                  </div>
                  <div>
                    <div className="font-semibold">{account.name}</div>
                    <div className="text-xs text-[var(--muted)]">
                      {KIND_LABEL[account.kind]}
                      {account.account_last4 ? ` · •••• ${account.account_last4}` : ""}
                    </div>
                  </div>
                </div>
                <button
                  onClick={() => onEdit(account)}
                  className="rounded-full p-2 text-[var(--muted)] hover:bg-black/5 dark:hover:bg-white/10"
                  aria-label={`Edit ${account.name}`}
                >
                  <Pencil size={15} />
                </button>
              </div>

              <div>
                <div className="text-xs text-[var(--muted)]">{account.is_liability ? "Owed" : "Balance"}</div>
                <div className="tabular text-2xl font-semibold tracking-tight">{formatCents(account.balance_cents)}</div>
              </div>

              <div className="flex flex-wrap gap-2">
                {account.interest_rate_percent !== null && <Badge tone="violet">{account.interest_rate_percent}% p.a.</Badge>}
                {account.credit_limit_cents !== null && <Badge tone="blue">Limit {formatCents(account.credit_limit_cents)}</Badge>}
                {account.institution && <Badge>{account.institution}</Badge>}
              </div>

              <button
                onClick={() => navigate("transactions", { account: String(account.id) })}
                className="mt-auto flex items-center gap-1 text-sm font-medium text-[#1F5BFF] dark:text-[#7FB0FF]"
              >
                View transactions <ArrowRight size={14} />
              </button>
            </Card>
          );
        })}
      </div>
    </section>
  );
}

function AccountDialog({
  open,
  account,
  onClose,
  onSaved,
}: {
  open: boolean;
  account: Account | null;
  onClose: () => void;
  onSaved: () => void;
}) {
  const [form, setForm] = useState<FormState>(() => (account ? fromAccount(account) : emptyForm()));
  const [error, setError] = useState<string | null>(null);

  const save = useMutation({
    mutationFn: async () => {
      const body = {
        name: form.name,
        institution: form.institution || null,
        account_last4: form.account_last4 || null,
        opening_balance: normaliseRandInput(form.opening_balance || "0"),
        opening_balance_date: form.opening_balance_date || null,
        interest_rate_percent: form.interest_rate_percent ? normaliseRandInput(form.interest_rate_percent) : null,
        credit_limit: form.credit_limit ? normaliseRandInput(form.credit_limit) : null,
      };
      if (account) {
        return api.patch(`/api/accounts/${account.id}`, body);
      }
      return api.post("/api/accounts", { ...body, kind: form.kind });
    },
    onSuccess: () => {
      onSaved();
      onClose();
    },
    onError: (err) => setError((err as Error).message),
  });

  const submit = (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!form.name.trim()) {
      setError("Give the account a name.");
      return;
    }
    save.mutate();
  };

  const set = <K extends keyof FormState>(key: K, value: FormState[K]) => setForm((f) => ({ ...f, [key]: value }));
  const isLiability = form.kind === "credit_card" || form.kind === "personal_loan" || form.kind === "revolving" || form.kind === "vehicle_finance";

  return (
    <Dialog open={open} onClose={onClose} title={account ? "Edit account" : "Add account"}>
      <form onSubmit={submit} className="space-y-4">
        {error && <ErrorBanner message={error} />}
        <Field label="Account name">
          <Input value={form.name} onChange={(e) => set("name", e.target.value)} placeholder="e.g. Everyday cheque" autoFocus />
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Type">
            <Select value={form.kind} disabled={!!account} onChange={(e) => set("kind", e.target.value as AccountKind)}>
              {(Object.keys(KIND_LABEL) as AccountKind[]).map((k) => (
                <option key={k} value={k}>
                  {KIND_LABEL[k]}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Last 4 digits" hint="Optional">
            <Input value={form.account_last4} inputMode="numeric" maxLength={4} onChange={(e) => set("account_last4", e.target.value.replace(/\D/g, ""))} placeholder="1234" />
          </Field>
        </div>
        <Field label="Institution" hint="Optional">
          <Input value={form.institution} onChange={(e) => set("institution", e.target.value)} placeholder="Bank or lender" />
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label={isLiability ? "Owed at start (R)" : "Opening balance (R)"}>
            <Input value={form.opening_balance} inputMode="decimal" onChange={(e) => set("opening_balance", e.target.value)} placeholder="0.00" />
          </Field>
          <Field label="Balance as at" hint="Transactions before this date are ignored">
            <Input type="date" value={form.opening_balance_date} onChange={(e) => set("opening_balance_date", e.target.value)} />
          </Field>
        </div>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Interest rate (% p.a.)" hint="Leave blank if unknown">
            <Input value={form.interest_rate_percent} inputMode="decimal" onChange={(e) => set("interest_rate_percent", e.target.value)} placeholder="Not recorded" />
          </Field>
          {(form.kind === "credit_card" || form.kind === "revolving") && (
            <Field label="Credit limit (R)" hint="Optional">
              <Input value={form.credit_limit} inputMode="decimal" onChange={(e) => set("credit_limit", e.target.value)} />
            </Field>
          )}
        </div>
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={save.isPending}>
            {save.isPending ? "Saving…" : account ? "Save changes" : "Add account"}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
