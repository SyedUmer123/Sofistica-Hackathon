import type { Metadata } from "next";
import type { ReactNode } from "react";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Manufacturing Copilot",
  description: "Hackathon prototype for supplier shortlisting",
};

const navItems = [
  { href: "/", label: "Eligibility" },
  { href: "/ranking", label: "Ranking" },
  { href: "/sensitivity", label: "Sensitivity" },
  { href: "/facts/SUP001", label: "Facts" },
  { href: "/evaluate", label: "Evaluation" },
];

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <div className="mx-auto min-h-screen max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
          <header className="mb-8 flex flex-wrap items-center justify-between gap-4 rounded-[1.5rem] border border-line bg-white/80 px-5 py-4 shadow-lift backdrop-blur">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.22em] text-accent">Manufacturing Decision Copilot</p>
              <p className="text-sm text-slate-500">Track 1 · Supplier shortlisting · Decision support only</p>
            </div>
            <nav className="flex flex-wrap gap-2">
              {navItems.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  className="rounded-full border border-line px-4 py-2 text-sm font-medium text-ink transition hover:border-accent hover:text-accent"
                >
                  {item.label}
                </Link>
              ))}
            </nav>
          </header>
          {children}
        </div>
      </body>
    </html>
  );
}
