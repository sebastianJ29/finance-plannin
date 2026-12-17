// Amounts arrive from the API as integer cents. Formatting is display-only;
// all arithmetic happens on the server in exact integer cents.
const formatter = new Intl.NumberFormat("en-ZA", { style: "currency", currency: "ZAR", minimumFractionDigits: 2 });

export function formatCents(cents: number | null | undefined): string {
  if (cents === null || cents === undefined) return "—";
  return formatter.format(cents / 100);
}

export function formatSignedCents(cents: number): string {
  const text = formatCents(Math.abs(cents));
  if (cents > 0) return `+${text}`;
  if (cents < 0) return `−${text}`;
  return text;
}

export function compactCents(cents: number): string {
  const value = cents / 100;
  if (Math.abs(value) >= 1_000_000) return `R ${(value / 1_000_000).toFixed(1)}m`;
  if (Math.abs(value) >= 1_000) return `R ${(value / 1_000).toFixed(1)}k`;
  return `R ${value.toFixed(0)}`;
}

export function percentFromBps(bps: number | null | undefined): string {
  if (bps === null || bps === undefined) return "Not recorded";
  return `${(bps / 100).toFixed(2)}%`;
}

export function monthLabel(key: string): string {
  const [y, m] = key.split("-").map(Number);
  return new Date(y, m - 1, 1).toLocaleDateString("en-ZA", { month: "short", year: "2-digit" });
}

export function shortDate(iso: string): string {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d).toLocaleDateString("en-ZA", { day: "numeric", month: "short" });
}

// Parse a user-typed rand amount such as "1 234,50" or "1,234.50" into the string the API expects.
export function normaliseRandInput(text: string): string {
  return text.replace(/\s/g, "").replace(/R/gi, "").replace(/,(\d{2})$/, ".$1").replace(/,/g, "");
}
