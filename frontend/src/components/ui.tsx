import { clsx } from "clsx";
import { AnimatePresence, motion } from "motion/react";
import { X } from "lucide-react";
import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";

export function Card({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={clsx("glass rounded-[22px] p-5 sm:p-6", className)}>{children}</div>;
}

type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";

export function Button({
  variant = "primary",
  className,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: ButtonVariant }) {
  const styles: Record<ButtonVariant, string> = {
    primary:
      "bg-gradient-to-b from-[#3B7BFF] to-[#1F5BFF] text-white shadow-[0_6px_18px_-6px_rgba(37,99,255,0.7)] hover:brightness-110",
    secondary: "bg-white/70 text-[var(--text)] shadow-sm hover:bg-white dark:bg-white/10 dark:hover:bg-white/15",
    ghost: "text-[#1F5BFF] hover:bg-[#1F5BFF]/10 dark:text-[#7FB0FF]",
    danger: "bg-[#FF6B5B]/15 text-[#D8432F] hover:bg-[#FF6B5B]/25 dark:text-[#FF9B8E]",
  };
  return (
    <button
      className={clsx(
        "inline-flex items-center justify-center gap-2 rounded-full px-4 py-2 text-sm font-medium transition active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50",
        styles[variant],
        className,
      )}
      {...props}
    />
  );
}

const fieldClass =
  "w-full rounded-xl border border-[var(--line)] bg-white/70 px-3 py-2 text-sm outline-none transition placeholder:text-[var(--muted)] focus:border-[#2563FF] focus:ring-4 focus:ring-[#2563FF]/15 dark:bg-white/5";

export function Input(props: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={clsx(fieldClass, props.className)} {...props} />;
}

export function Select(props: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className={clsx(fieldClass, props.className)} {...props} />;
}

export function Textarea(props: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className={clsx(fieldClass, "min-h-[84px]", props.className)} {...props} />;
}

export function Field({ label, children, hint }: { label: string; children: ReactNode; hint?: string }) {
  return (
    <label className="block space-y-1.5">
      <span className="text-xs font-medium uppercase tracking-wide text-[var(--muted)]">{label}</span>
      {children}
      {hint && <span className="block text-xs text-[var(--muted)]">{hint}</span>}
    </label>
  );
}

export function Badge({ tone = "neutral", children }: { tone?: "neutral" | "blue" | "green" | "coral" | "violet"; children: ReactNode }) {
  const tones = {
    neutral: "bg-black/5 text-[var(--muted)] dark:bg-white/10",
    blue: "bg-[#2563FF]/12 text-[#2563FF] dark:text-[#8DB4FF]",
    green: "bg-[#16C784]/15 text-[#0E9E68] dark:text-[#5FE3AE]",
    coral: "bg-[#FF6B5B]/15 text-[#D8432F] dark:text-[#FF9B8E]",
    violet: "bg-[#7C5CFF]/15 text-[#6443EE] dark:text-[#B4A2FF]",
  };
  return <span className={clsx("inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium", tones[tone])}>{children}</span>;
}

export function EmptyState({ icon, title, body, action }: { icon: ReactNode; title: string; body: string; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 px-6 py-12 text-center">
      <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-[#22C7F0] to-[#2563FF] text-white shadow-float">
        {icon}
      </div>
      <h3 className="text-base font-semibold">{title}</h3>
      <p className="max-w-sm text-sm text-[var(--muted)]">{body}</p>
      {action}
    </div>
  );
}

export function Dialog({ open, onClose, title, children }: { open: boolean; onClose: () => void; title: string; children: ReactNode }) {
  return (
    <AnimatePresence>
      {open && (
        <motion.div
          className="fixed inset-0 z-50 flex items-end justify-center bg-[#0b1b3a]/25 p-0 backdrop-blur-sm sm:items-center sm:p-6"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onClick={onClose}
        >
          <motion.div
            role="dialog"
            aria-modal="true"
            aria-label={title}
            className="glass-strong max-h-[92vh] w-full overflow-y-auto rounded-t-[28px] bg-[var(--glass-strong)] p-6 shadow-float sm:max-w-lg sm:rounded-[28px]"
            initial={{ y: 40, opacity: 0, scale: 0.98 }}
            animate={{ y: 0, opacity: 1, scale: 1 }}
            exit={{ y: 40, opacity: 0 }}
            transition={{ type: "spring", stiffness: 380, damping: 34 }}
            onClick={(e) => e.stopPropagation()}
          >
            <div className="mb-5 flex items-center justify-between">
              <h2 className="text-lg font-semibold">{title}</h2>
              <button onClick={onClose} className="rounded-full p-1.5 text-[var(--muted)] hover:bg-black/5 dark:hover:bg-white/10" aria-label="Close">
                <X size={18} />
              </button>
            </div>
            {children}
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="font-display text-[28px] font-semibold tracking-tight sm:text-[32px]">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-[var(--muted)]">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  return (
    <div role="alert" className="mb-4 rounded-2xl bg-[#FF6B5B]/12 px-4 py-3 text-sm text-[#B63A2A] dark:text-[#FFB3A8]">
      {message}
    </div>
  );
}
