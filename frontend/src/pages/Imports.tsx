import { useMemo, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FileText, Upload, Link2, CheckCircle2, AlertTriangle, Copy, CircleAlert } from "lucide-react";
import { api, type Account, type ImportBatch } from "../lib/api";
import { Badge, Button, Card, EmptyState, ErrorBanner, Field, PageHeader, Select } from "../components/ui";
import { formatCents, formatSignedCents, shortDate } from "../lib/money";

export function ImportsPage() {
  const queryClient = useQueryClient();
  const accounts = useQuery({ queryKey: ["accounts"], queryFn: () => api.get<Account[]>("/api/accounts") });
  const history = useQuery({ queryKey: ["imports"], queryFn: () => api.get<ImportBatch[]>("/api/imports") });
  const [accountId, setAccountId] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<ImportBatch | null>(null);
  const [skipped, setSkipped] = useState<Set<number>>(new Set());
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const upload = useMutation({
    mutationFn: () => {
      const form = new FormData();
      form.append("account_id", accountId);
      form.append("file", file!);
      return api.post<ImportBatch>("/api/imports", form);
    },
    onSuccess: (batch) => {
      setPreview(batch);
      setError(null);
      setNotice(null);
      // Default: skip rows that are already in the database or that could not be read.
      setSkipped(new Set(batch.rows!.filter((r) => r.duplicate || r.error).map((r) => r.row_number)));
    },
    onError: (err) => setError((err as Error).message),
  });

  const commit = useMutation({
    mutationFn: () => api.post<ImportBatch>(`/api/imports/${preview!.id}/commit`, { skip_rows: [...skipped] }),
    onSuccess: (batch) => {
      setNotice(`Saved ${batch.imported_count} transactions from ${batch.filename}. ${batch.duplicate_count} duplicates were skipped.`);
      setPreview(null);
      setFile(null);
      if (inputRef.current) inputRef.current.value = "";
      queryClient.invalidateQueries();
    },
    onError: (err) => setError((err as Error).message),
  });

  const discard = useMutation({
    mutationFn: () => api.del(`/api/imports/${preview!.id}`),
    onSuccess: () => {
      setPreview(null);
      queryClient.invalidateQueries({ queryKey: ["imports"] });
    },
  });

  const match = useMutation({
    mutationFn: () => api.post<{ pairs_linked: number }>("/api/transfers/match"),
    onSuccess: (r) => {
      setNotice(r.pairs_linked ? `Linked ${r.pairs_linked} internal transfer${r.pairs_linked === 1 ? "" : "s"}.` : "No new transfers to link.");
      queryClient.invalidateQueries({ queryKey: ["transactions"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });

  const toggle = (row: number) => {
    setSkipped((prev) => {
      const next = new Set(prev);
      if (next.has(row)) next.delete(row);
      else next.add(row);
      return next;
    });
  };

  const stats = useMemo(() => {
    const rows = preview?.rows ?? [];
    const importable = rows.filter((r) => !r.duplicate && !r.error && !skipped.has(r.row_number));
    return {
      total: rows.length,
      importable: importable.length,
      duplicates: rows.filter((r) => r.duplicate).length,
      errors: rows.filter((r) => r.error).length,
      warnings: rows.filter((r) => r.warning).length,
      net: importable.reduce((s, r) => s + (r.amount_cents ?? 0), 0),
    };
  }, [preview, skipped]);

  const accountList = accounts.data ?? [];

  return (
    <>
      <PageHeader
        title="Statements"
        subtitle="Import a CSV or FNB PDF statement, review every row, then confirm. Nothing is saved until you do."
        actions={
          <Button variant="secondary" onClick={() => match.mutate()} disabled={match.isPending}>
            <Link2 size={16} /> Match transfers
          </Button>
        }
      />

      {error && <ErrorBanner message={error} />}
      {notice && (
        <div className="mb-4 flex items-center gap-2 rounded-2xl bg-[#16C784]/12 px-4 py-3 text-sm text-[#0B7A50] dark:text-[#7EF0BE]">
          <CheckCircle2 size={16} /> {notice}
        </div>
      )}

      {!preview && (
        <Card className="mb-6">
          <div className="grid gap-4 md:grid-cols-[1fr_1.4fr_auto] md:items-end">
            <Field label="Account">
              <Select value={accountId} onChange={(e) => setAccountId(e.target.value)} disabled={accountList.length === 0}>
                <option value="">{accountList.length ? "Choose an account" : "Add an account first"}</option>
                {accountList.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.name}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="Statement file" hint="CSV or FNB PDF. Up to 10 MB.">
              <input
                ref={inputRef}
                type="file"
                accept=".csv,text/csv,.pdf,application/pdf"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                className="w-full rounded-xl border border-dashed border-[#2563FF]/40 bg-white/60 px-3 py-2.5 text-sm file:mr-3 file:rounded-full file:border-0 file:bg-[#2563FF] file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-white dark:bg-white/5"
              />
            </Field>
            <Button onClick={() => upload.mutate()} disabled={!accountId || !file || upload.isPending}>
              <Upload size={16} /> {upload.isPending ? "Reading…" : "Preview"}
            </Button>
          </div>
          <p className="mt-4 text-xs text-[var(--muted)]">
            FNB Fusion and Private Clients credit-card PDFs are supported for review. Other bank PDFs are not parsed. Real statements stay in your local data directory and are never committed.
          </p>
        </Card>
      )}

      {preview && (
        <Card className="mb-6 p-0">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--line)] px-5 py-4">
            <div>
              <div className="flex items-center gap-2 font-semibold">
                <FileText size={17} /> {preview.filename}
              </div>
              <div className="mt-0.5 text-xs text-[var(--muted)]">Review before saving</div>
            </div>
            <div className="flex flex-wrap gap-2">
              <Badge tone="blue">{stats.total} rows</Badge>
              <Badge tone="green">{stats.importable} to import</Badge>
              {stats.duplicates > 0 && <Badge tone="violet">{stats.duplicates} already saved</Badge>}
              {stats.errors > 0 && <Badge tone="coral">{stats.errors} unreadable</Badge>}
              {stats.warnings > 0 && <Badge tone="neutral">{stats.warnings} need verification</Badge>}
            </div>
          </div>

          {preview.reconciliation && (
            <div className={`mx-5 mt-4 flex items-center gap-2 rounded-xl px-3 py-2 text-sm ${preview.reconciliation.status === "passed" ? "bg-[#16C784]/12 text-[#0B7A50] dark:text-[#7EF0BE]" : "bg-[#F59E0B]/12 text-[#9A5B00] dark:text-[#FFD58A]"}`}>
              {preview.reconciliation.status === "passed" ? <CheckCircle2 size={16} /> : <CircleAlert size={16} />}
              {preview.reconciliation.status === "passed"
                ? "Opening balance plus reviewed movements reconciles to the statement closing balance."
                : "Reconciliation needs review. Rows with balance problems are blocked; text-layer warnings are highlighted for verification."}
            </div>
          )}

          <div className="max-h-[480px] overflow-auto">
            <table className="w-full min-w-[620px] text-sm">
              <thead className="sticky top-0 bg-[var(--glass-strong)] text-left text-xs uppercase tracking-wide text-[var(--muted)] backdrop-blur">
                <tr>
                  <th className="w-12 px-5 py-2.5 font-medium">Use</th>
                  <th className="px-3 py-2.5 font-medium">Date</th>
                  <th className="px-3 py-2.5 font-medium">Description</th>
                  <th className="px-5 py-2.5 text-right font-medium">Amount</th>
                  <th className="px-3 py-2.5 font-medium">Status</th>
                </tr>
              </thead>
              <tbody>
                {preview.rows!.map((row) => {
                  const isSkipped = skipped.has(row.row_number);
                  const blocked = row.duplicate || !!row.error;
                  return (
                    <tr key={row.row_number} className={`border-t border-[var(--line)] ${isSkipped ? "opacity-55" : ""}`}>
                      <td className="px-5 py-2.5">
                        <input
                          type="checkbox"
                          className="accent-[#2563FF]"
                          checked={!isSkipped}
                          disabled={blocked}
                          onChange={() => toggle(row.row_number)}
                          aria-label={`Import row ${row.row_number}`}
                        />
                      </td>
                      <td className="whitespace-nowrap px-3 py-2.5 text-[var(--muted)]">{row.posted_on ? shortDate(row.posted_on) : "—"}</td>
                      <td className="px-3 py-2.5">{row.description || <span className="text-[var(--muted)]">—</span>}</td>
                      <td className="tabular px-5 py-2.5 text-right">{row.amount_cents !== null ? formatSignedCents(row.amount_cents) : "—"}</td>
                      <td className="px-3 py-2.5">
                        {row.error ? (
                          <span className="flex items-center gap-1 text-xs text-[#D8432F] dark:text-[#FFB3A8]">
                            <AlertTriangle size={13} /> {row.error}
                          </span>
                        ) : row.warning ? (
                          <span className="flex items-center gap-1 text-xs text-[#9A5B00] dark:text-[#FFD58A]" title={row.warning}>
                            <CircleAlert size={13} /> Verify description
                          </span>
                        ) : row.duplicate ? (
                          <span className="flex items-center gap-1 text-xs text-[#6443EE] dark:text-[#B4A2FF]">
                            <Copy size={13} /> Already saved
                          </span>
                        ) : (
                          <span className="text-xs text-[#0E9E68] dark:text-[#5FE3AE]">Ready</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[var(--line)] px-5 py-4">
            <div className="text-sm text-[var(--muted)]">
              Net of rows to import: <span className="tabular font-semibold text-[var(--text)]">{formatCents(stats.net)}</span>
            </div>
            <div className="flex gap-2">
              <Button variant="secondary" onClick={() => discard.mutate()} disabled={discard.isPending}>
                Discard
              </Button>
              <Button onClick={() => commit.mutate()} disabled={commit.isPending || stats.importable === 0}>
                {commit.isPending ? "Saving…" : `Save ${stats.importable} transactions`}
              </Button>
            </div>
          </div>
        </Card>
      )}

      <Card className="p-0">
        <div className="border-b border-[var(--line)] px-5 py-4 font-semibold">Import history</div>
        {history.data && history.data.length === 0 ? (
          <EmptyState icon={<Upload size={24} />} title="No statements imported yet" body="Once you confirm an import, it appears here with its totals." />
        ) : (
          <ul className="divide-y divide-[var(--line)]">
            {(history.data ?? []).map((b) => (
              <li key={b.id} className="flex flex-wrap items-center justify-between gap-2 px-5 py-3 text-sm">
                <div>
                  <div className="font-medium">{b.filename}</div>
                  <div className="text-xs text-[var(--muted)]">
                    {new Date(b.created_at).toLocaleDateString("en-ZA", { day: "numeric", month: "short", year: "numeric" })} · {b.row_count} rows
                  </div>
                </div>
                <div className="flex gap-2">
                  {b.status === "committed" ? (
                    <Badge tone="green">{b.imported_count} saved · {b.duplicate_count} duplicates</Badge>
                  ) : (
                    <Badge tone="neutral">Awaiting review</Badge>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </>
  );
}
