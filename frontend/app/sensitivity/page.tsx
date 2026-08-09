"use client";

import { useEffect, useState } from "react";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { runSensitivity } from "@/lib/api";

export default function SensitivityPage() {
  const [scenarios, setScenarios] = useState<any[]>([]);

  useEffect(() => {
    runSensitivity().then((response) => setScenarios(response.scenarios)).catch(() => setScenarios([]));
  }, []);

  return (
    <main className="space-y-8">
      <section className="rounded-[2rem] border border-line bg-white p-8 shadow-lift">
        <p className="text-sm font-semibold uppercase tracking-[0.24em] text-accent">Sensitivity</p>
        <h1 className="mt-3 text-3xl font-semibold text-ink">Compare ranking shifts across preset weight scenarios</h1>
      </section>

      <div className="grid gap-4 xl:grid-cols-2">
        {scenarios.map((scenario) => (
          <Card key={scenario.name}>
            <div className="flex items-center justify-between gap-3">
              <h2 className="text-xl font-semibold text-ink">{scenario.name}</h2>
              <Badge variant="neutral">Scenario</Badge>
            </div>
            <div className="mt-3 overflow-hidden rounded-2xl border border-line">
              <table className="min-w-full divide-y divide-line text-sm">
                <thead className="bg-slate-50 text-left text-xs uppercase tracking-[0.16em] text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Rank</th>
                    <th className="px-4 py-3">Supplier</th>
                    <th className="px-4 py-3">Score</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {scenario.rankings.map((supplier: any, index: number) => (
                    <tr key={supplier.supplier_id}>
                      <td className="px-4 py-3 font-medium text-ink">{index + 1}</td>
                      <td className="px-4 py-3">{supplier.supplier_id}</td>
                      <td className="px-4 py-3 text-slate-600">{supplier.score.toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        ))}
      </div>
    </main>
  );
}
