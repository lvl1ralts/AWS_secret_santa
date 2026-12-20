import { useEffect, useState, type ButtonHTMLAttributes, type ReactNode } from "react";

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  const bg = /\bbg-/.test(className) ? "" : "bg-white";
  return <section className={`rounded-3xl border-2 border-ink p-5 shadow-chunky sm:p-6 ${bg} ${className}`}>{children}</section>;
}

export function CardTitle({ children, hint, icon }: { children: ReactNode; hint?: ReactNode; icon?: ReactNode }) {
  return (
    <div className="mb-4 flex items-start gap-3">
      {icon && <div className="mt-0.5 shrink-0">{icon}</div>}
      <div>
        <h2 className="font-display text-xl font-bold leading-tight text-ink">{children}</h2>
        {hint && <p className="mt-1 text-sm text-muted">{hint}</p>}
      </div>
    </div>
  );
}

type Variant = "primary" | "green" | "secondary" | "danger" | "ghost";

const variants: Record<Variant, string> = {
  primary: "bg-santa text-white border-2 border-ink shadow-chunky-sm hover:bg-santa-dark",
  green: "bg-pine text-white border-2 border-ink shadow-chunky-sm hover:bg-pine-dark",
  secondary: "bg-white text-ink border-2 border-ink shadow-chunky-sm hover:bg-cream",
  danger: "bg-white text-santa border-2 border-santa hover:bg-red-50",
  ghost: "bg-transparent text-muted hover:text-ink",
};

export function Button({
  variant = "primary",
  busy = false,
  className = "",
  children,
  disabled,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; busy?: boolean }) {
  const press = variant === "ghost" || variant === "danger" ? "" : "active:translate-x-[2px] active:translate-y-[2px] active:shadow-none";
  return (
    <button
      {...rest}
      disabled={disabled || busy}
      className={`inline-flex items-center justify-center gap-2 rounded-2xl px-4 py-2.5 text-sm font-bold transition disabled:cursor-not-allowed disabled:opacity-40 ${variants[variant]} ${press} ${className}`}
    >
      {busy && <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-current border-t-transparent" />}
      {children}
    </button>
  );
}

export function Field({ label, children, hint }: { label: string; children: ReactNode; hint?: string }) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-sm font-bold text-ink">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-muted">{hint}</span>}
    </label>
  );
}

export const inputClass =
  "w-full rounded-2xl border-2 border-ink/80 bg-paper px-3.5 py-2.5 text-ink placeholder:text-muted/60 outline-none transition focus:border-ink focus:ring-4 focus:ring-mustard/60";

export function Badge({ tone = "plain", children }: { tone?: "plain" | "gold" | "green" | "red"; children: ReactNode }) {
  const tones = {
    plain: "bg-white text-ink",
    gold: "bg-mustard text-ink",
    green: "bg-pine text-white",
    red: "bg-santa text-white",
  };
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border-2 border-ink px-2.5 py-0.5 text-xs font-bold ${tones[tone]}`}>{children}</span>
  );
}

export function Alert({ tone, children }: { tone: "error" | "ok" | "info"; children: ReactNode }) {
  const tones = {
    error: "border-santa bg-red-50 text-red-900",
    ok: "border-pine bg-emerald-50 text-emerald-900",
    info: "border-ink bg-mustard/30 text-ink",
  };
  return <div className={`animate-rise rounded-2xl border-2 px-4 py-3 text-sm ${tones[tone]}`}>{children}</div>;
}

export function CopyField({ value, label }: { value: string; label: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <div>
      <span className="mb-1.5 block text-sm font-bold text-ink">{label}</span>
      <div className="flex gap-2">
        <input readOnly value={value} className={`${inputClass} font-mono text-xs`} onFocus={(e) => e.target.select()} />
        <Button
          variant="secondary"
          onClick={async () => {
            await navigator.clipboard.writeText(value);
            setCopied(true);
            setTimeout(() => setCopied(false), 1500);
          }}
        >
          {copied ? "Copied!" : "Copy"}
        </Button>
      </div>
    </div>
  );
}

export function Toast({ message, onDone }: { message: string | null; onDone: () => void }) {
  useEffect(() => {
    if (!message) return;
    const t = setTimeout(onDone, 5500);
    return () => clearTimeout(t);
  }, [message, onDone]);
  if (!message) return null;
  return (
    <div className="fixed inset-x-0 bottom-6 z-50 flex justify-center px-4">
      <div className="animate-rise max-w-md rounded-2xl border-2 border-ink bg-ink px-4 py-3 text-sm font-medium text-white shadow-chunky">{message}</div>
    </div>
  );
}

export function Spinner({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="flex items-center gap-3 py-10 font-medium text-muted">
      <span className="h-5 w-5 animate-spin rounded-full border-[3px] border-santa border-t-transparent" />
      {label}
    </div>
  );
}

const AVATAR_COLORS = ["bg-santa text-white", "bg-pine text-white", "bg-mustard text-ink", "bg-sky text-white", "bg-plum text-white"];

export function Avatar({ name }: { name: string }) {
  let h = 0;
  for (const ch of name) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return (
    <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full border-2 border-ink font-display text-sm font-bold ${AVATAR_COLORS[h % AVATAR_COLORS.length]}`}>
      {name.slice(0, 1).toUpperCase()}
    </span>
  );
}

export function formatInr(n: number): string {
  return `₹${n.toLocaleString("en-IN")}`;
}

export function formatDate(iso: string): string {
  if (!iso) return "";
  const d = new Date(`${iso}T00:00:00`);
  return d.toLocaleDateString("en-IN", { day: "numeric", month: "short" });
}
