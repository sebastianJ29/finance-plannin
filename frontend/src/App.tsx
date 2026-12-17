import { useEffect, useState } from "react";
import { ArrowLeftRight, Landmark, LayoutDashboard, Scale, Upload, Wallet } from "lucide-react";
import { clsx } from "clsx";
import { Logo } from "./components/Logo";
import { DashboardPage } from "./pages/Dashboard";
import { AccountsPage } from "./pages/Accounts";
import { TransactionsPage } from "./pages/Transactions";
import { ImportsPage } from "./pages/Imports";
import { DebtPage } from "./pages/Debt";

export type PageKey = "dashboard" | "accounts" | "transactions" | "imports" | "debt";

const NAV: { key: PageKey; label: string; icon: typeof LayoutDashboard }[] = [
  { key: "dashboard", label: "Overview", icon: LayoutDashboard },
  { key: "accounts", label: "Accounts", icon: Wallet },
  { key: "transactions", label: "Transactions", icon: ArrowLeftRight },
  { key: "imports", label: "Statements", icon: Upload },
  { key: "debt", label: "Debt & Lending", icon: Scale },
];

function readHash(): { page: PageKey; accountId?: number } {
  const raw = window.location.hash.replace(/^#\/?/, "");
  const [page, query] = raw.split("?");
  const params = new URLSearchParams(query ?? "");
  const known = NAV.map((n) => n.key) as string[];
  const accountId = params.get("account") ? Number(params.get("account")) : undefined;
  return { page: (known.includes(page) ? page : "dashboard") as PageKey, accountId };
}

export interface Route {
  page: PageKey;
  accountId?: number;
}

export function navigate(page: PageKey, query?: Record<string, string>) {
  const q = query ? "?" + new URLSearchParams(query).toString() : "";
  window.location.hash = `/${page}${q}`;
}

export default function App() {
  const [route, setRoute] = useState<Route>(readHash);

  useEffect(() => {
    const onChange = () => setRoute(readHash());
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);

  return (
    <div className="flex min-h-full">
      <aside className="glass fixed inset-y-3 left-3 z-30 hidden w-[232px] flex-col rounded-[26px] p-4 md:flex">
        <div className="mb-6 flex items-center gap-2.5 px-2 pt-1">
          <Logo size={30} />
          <div>
            <div className="text-[15px] font-semibold tracking-tight">FLOWSTATE</div>
            <div className="text-[11px] text-[var(--muted)]">Local · 127.0.0.1</div>
          </div>
        </div>
        <nav className="flex flex-col gap-1">
          {NAV.map((item) => (
            <SidebarLink key={item.key} item={item} active={route.page === item.key} />
          ))}
        </nav>
        <div className="mt-auto rounded-2xl bg-gradient-to-br from-[#22C7F0]/20 to-[#7C5CFF]/20 p-3 text-xs text-[var(--muted)]">
          <div className="mb-1 flex items-center gap-1.5 font-medium text-[var(--text)]">
            <Landmark size={14} /> Data stays on this Mac
          </div>
          Statements and records are stored locally and never sent to a cloud service.
        </div>
      </aside>

      <main className="w-full px-4 pb-28 pt-6 sm:px-6 md:ml-[264px] md:px-8 md:pb-12 md:pt-8">
        {route.page === "dashboard" && <DashboardPage />}
        {route.page === "accounts" && <AccountsPage />}
        {route.page === "transactions" && <TransactionsPage initialAccountId={route.accountId} />}
        {route.page === "imports" && <ImportsPage />}
        {route.page === "debt" && <DebtPage />}
      </main>

      <nav className="glass fixed inset-x-3 bottom-3 z-30 flex justify-around rounded-[24px] p-2 md:hidden" aria-label="Main">
        {NAV.map((item) => (
          <MobileLink key={item.key} item={item} active={route.page === item.key} />
        ))}
      </nav>
    </div>
  );
}

function SidebarLink({ item, active }: { item: (typeof NAV)[number]; active: boolean }) {
  const Icon = item.icon;
  return (
    <a
      href={`#/${item.key}`}
      className={clsx(
        "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition",
        active
          ? "bg-gradient-to-r from-[#2563FF] to-[#1F5BFF] text-white shadow-[0_8px_20px_-10px_rgba(37,99,255,0.9)]"
          : "text-[var(--text)] hover:bg-white/60 dark:hover:bg-white/10",
      )}
      aria-current={active ? "page" : undefined}
    >
      <Icon size={17} strokeWidth={2} />
      {item.label}
    </a>
  );
}

function MobileLink({ item, active }: { item: (typeof NAV)[number]; active: boolean }) {
  const Icon = item.icon;
  return (
    <a
      href={`#/${item.key}`}
      className={clsx(
        "flex flex-1 flex-col items-center gap-1 rounded-xl py-1.5 text-[10px] font-medium",
        active ? "text-[#2563FF] dark:text-[#8DB4FF]" : "text-[var(--muted)]",
      )}
      aria-current={active ? "page" : undefined}
    >
      <Icon size={20} strokeWidth={active ? 2.2 : 1.8} />
      {item.label.split(" ")[0]}
    </a>
  );
}
