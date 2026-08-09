import type { ReactNode } from "react";

export function Table({ children }: { children: ReactNode }) {
  return <div className="overflow-hidden rounded-2xl border border-line bg-panel shadow-lift"><table className="min-w-full divide-y divide-line">{children}</table></div>;
}
