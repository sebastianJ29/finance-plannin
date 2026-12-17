import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { motion } from "motion/react";
import { ArrowDownRight, ArrowUpRight, LayoutDashboard, Lightbulb, Wallet } from "lucide-react";
import { api, type Dashboard } from "../lib/api";
import { Badge, Button, Card, EmptyState, ErrorBanner, PageHeader } from "../components/ui";
import { compactCents, formatCents, formatSignedCents, monthLabel, shortDate } from "../lib/money";
import { navigate } from "../App";

const ACCENTS = {
  blue: "from-[#3B7BFF] to-[#1F5BFF]",
  cyan: "from-[#22C7F0] to-[#1FA6E0]",
  violet: "from-[#8E74FF] to-[#6443EE]",
  emerald: "from-[#2FE0A0] to-[#0E9E68]",
  coral: "from-[#FF8A7C] to-[#E4493A]",
};

const CATEGORY_COLOURS = ["#2563FF", "#22C7F0", "#7C5CFF", "#16C784", "#FF6B5B", "#F5B041"];

export function DashboardPage() {
  const query = useQuery({ queryKey: ["dashboard"], queryFn: () => api.get<Dashboard>("/api/dashboard") });

  if (query.isLoading) return <div className="text-sm text-[var(--muted)]">Loading your overview…</div>;
  if (query.error) return <ErrorBanner message={`Could not load the overview: ${(query.error as Error).message}`} />;
  const data = query.data!;

  if (data.empty) {
    return (
      <>
        <PageHeader title="Overview" subtitle="Your financial picture, built from your own records." />
        <Card>
          <EmptyState
            icon={<LayoutDashboard size={26} />}
            title="Add your first account"
            body="Start by adding a current account, savings account or credit card. Then import a statement to see your cash flow, spending and debt here."
            action={<Button onClick={() => navigate("accounts")}>Add an account</Button>}
          />
        </Card>
      </>
    );
  }

  const monthTitle = new Date(data.month.year, data.month.month - 1, 1).toLocaleDateString("en-ZA", { month: "long", year: "numeric" });

  return (
    <>
      <PageHeader
        title="Overview"
        subtitle={`${monthTitle} · updated ${shortDate(data.as_of)}`}
        actions={<Button variant="secondary" onClick={() => navigate("imports")}>Import statement</Button>}
      />

      <div className="grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-3">
        <StatCard label="Available cash" value={data.available_cash_cents} accent="blue" hint="Current and savings accounts" />
        <StatCard label="Monthly income" value={data.month.income_cents} accent="emerald" icon={<ArrowUpRight size={16} />} hint="Excludes transfers and loans" />
        <StatCard label="Monthly spending" value={data.month.spending_cents} accent="coral" icon={<ArrowDownRight size={16} />} hint="Excludes transfers and loan payments" />
        <StatCard label="Total debt" value={data.total_debt_cents} accent="violet" hint="Owed across credit and loan accounts" />
        <StatCard label="Owed to me" value={data.owed_to_me_cents} accent="cyan" hint="Outstanding on the borrower ledger" />
        <StatCard label="Interest paid" value={data.interest_paid_cents} accent="blue" hint={`Bank fees ${formatCents(data.bank_fees_cents)}`} />
      </div>

      <div className="mt-4 grid gap-4 xl:grid-cols-5">
        <Card className="xl:col-span-3">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold">Cash flow</h2>
              <p className="text-xs text-[var(--muted)]">Income against spending, last six months</p>
            </div>
          </div>
          {data.cash_flow.every((m) => m.income_cents === 0 && m.spending_cents === 0) ? (
            <EmptyState icon={<Wallet size={24} />} title="No activity yet" body="Import a statement to populate your cash flow." />
          ) : (
            <div className="h-[260px] w-full">
              <ResponsiveContainer>
                <BarChart data={data.cash_flow.map((m) => ({ ...m, label: monthLabel(m.month), income: m.income_cents / 100, spending: m.spending_cents / 100 }))} barGap={6}>
                  <CartesianGrid vertical={false} stroke="rgba(37,99,255,0.08)" />
                  <XAxis dataKey="label" tickLine={false} axisLine={false} tick={{ fill: "var(--muted)", fontSize: 12 }} />
                  <YAxis tickLine={false} axisLine={false} tick={{ fill: "var(--muted)", fontSize: 12 }} tickFormatter={(v) => compactCents(v * 100)} width={56} />
                  <Tooltip
                    cursor={{ fill: "rgba(37,99,255,0.06)" }}
                    contentStyle={{ borderRadius: 14, border: "1px solid rgba(255,255,255,0.6)", background: "rgba(255,255,255,0.92)", color: "#0b1b3a" }}
                    formatter={(value: number) => formatCents(Math.round(value * 100))}
                  />
                  <Bar dataKey="income" name="Income" fill="#16C784" radius={[8, 8, 0, 0]} />
                  <Bar dataKey="spending" name="Spending" fill="#2563FF" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card className="xl:col-span-2">
          <h2 className="text-base font-semibold">Spending breakdown</h2>
          <p className="mb-4 text-xs text-[var(--muted)]">This month, by category</p>
          {data.spending_breakdown.length === 0 ? (
            <p className="py-8 text-center text-sm text-[var(--muted)]">No categorised spending this month yet.</p>
          ) : (
            <ul className="space-y-3">
              {data.spending_breakdown.slice(0, 6).map((row, i) => {
                const total = data.spending_breakdown.reduce((s, r) => s + r.amount_cents, 0);
                const pct = total ? (row.amount_cents / total) * 100 : 0;
                return (
                  <li key={row.category}>
                    <div className="mb-1 flex justify-between text-sm">
                      <span>{row.category}</span>
                      <span className="tabular font-medium">{formatCents(row.amount_cents)}</span>
                    </div>
                    <div className="h-2 overflow-hidden rounded-full bg-black/5 dark:bg-white/10">
                      <motion.div
                        className="h-full rounded-full"
                        style={{ background: CATEGORY_COLOURS[i % CATEGORY_COLOURS.length] }}
                        initial={{ width: 0 }}
                        animate={{ width: `${pct}%` }}
                        transition={{ duration: 0.7, ease: "easeOut", delay: i * 0.05 }}
                      />
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <Card>
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-semibold">Recent transactions</h2>
            <Button variant="ghost" onClick={() => navigate("transactions")}>View all</Button>
          </div>
          {data.recent_transactions.length === 0 ? (
            <p className="py-6 text-center text-sm text-[var(--muted)]">Transactions will appear here after you import a statement.</p>
          ) : (
            <ul className="divide-y divide-[var(--line)]">
              {data.recent_transactions.map((t) => (
                <li key={t.id} className="flex items-center justify-between gap-3 py-3">
                  <div className="min-w-0">
                    <div className="truncate text-sm font-medium">{t.description}</div>
                    <div className="mt-0.5 flex items-center gap-2 text-xs text-[var(--muted)]">
                      {shortDate(t.posted_on)}
                      {t.category && <span>· {t.category}</span>}
                      {t.is_transfer && <Badge tone="violet">Transfer</Badge>}
                    </div>
                  </div>
                  <span className={`tabular shrink-0 text-sm font-semibold ${t.amount_cents >= 0 ? "text-[#0E9E68] dark:text-[#5FE3AE]" : ""}`}>
                    {formatSignedCents(t.amount_cents)}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <div className="flex flex-col gap-4">
          <Card>
            <h2 className="mb-3 text-base font-semibold">Liabilities</h2>
            {data.liabilities.length === 0 ? (
              <p className="text-sm text-[var(--muted)]">No credit or loan accounts yet.</p>
            ) : (
              <ul className="space-y-3">
                {data.liabilities.map((l) => (
                  <li key={l.id} className="flex items-center justify-between gap-3">
                    <div>
                      <div className="text-sm font-medium">{l.name}</div>
                      <div className="text-xs text-[var(--muted)]">
                        {l.interest_rate_bps !== null ? `${(l.interest_rate_bps / 100).toFixed(2)}% interest` : "Interest rate not recorded"}
                      </div>
                    </div>
                    <span className="tabular text-sm font-semibold">{formatCents(l.owed_cents)}</span>
                  </li>
                ))}
              </ul>
            )}
          </Card>

          <Card>
            <h2 className="mb-3 flex items-center gap-2 text-base font-semibold">
              <Lightbulb size={17} className="text-[#F5B041]" /> Insights
            </h2>
            {data.insights.length === 0 ? (
              <p className="text-sm text-[var(--muted)]">Insights appear once there is activity to analyse.</p>
            ) : (
              <ul className="space-y-2 text-sm">
                {data.insights.map((note) => (
                  <li key={note} className="rounded-xl bg-white/50 px-3 py-2 dark:bg-white/5">
                    {note}
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      </div>
    </>
  );
}

function StatCard({
  label,
  value,
  accent,
  hint,
  icon,
}: {
  label: string;
  value: number;
  accent: keyof typeof ACCENTS;
  hint: string;
  icon?: React.ReactNode;
}) {
  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.35 }}>
      <Card className="relative overflow-hidden p-4 sm:p-5">
        <div className={`absolute -right-6 -top-6 h-20 w-20 rounded-full bg-gradient-to-br opacity-20 blur-xl ${ACCENTS[accent]}`} />
        <div className={`mb-3 inline-flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br text-white shadow-sm ${ACCENTS[accent]}`}>
          {icon ?? <span className="text-xs font-bold">R</span>}
        </div>
        <div className="text-xs font-medium text-[var(--muted)]">{label}</div>
        <div className="tabular mt-0.5 text-lg font-semibold tracking-tight sm:text-2xl">{formatCents(value)}</div>
        <div className="mt-1 text-[11px] leading-snug text-[var(--muted)]">{hint}</div>
      </Card>
    </motion.div>
  );
}
