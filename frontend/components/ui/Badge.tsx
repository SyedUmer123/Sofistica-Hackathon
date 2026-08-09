import type { ReactNode } from "react";

type BadgeVariant = "success" | "danger" | "warn" | "neutral";

const variantClasses: Record<BadgeVariant, string> = {
  success: "bg-success/10 text-success border-success/20",
  danger: "bg-danger/10 text-danger border-danger/20",
  warn: "bg-yellow-100 text-amber-900 border-yellow-200",
  neutral: "bg-slate-100 text-slate-700 border-slate-200",
};

export function Badge({ children, variant = "neutral" }: { children: ReactNode; variant?: BadgeVariant }) {
  return <span className={`inline-flex items-center rounded-full border px-2.5 py-1 text-xs font-semibold ${variantClasses[variant]}`}>{children}</span>;
}
