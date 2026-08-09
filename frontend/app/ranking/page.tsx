"use client";

import { useEffect, useMemo, useState } from "react";
import { Card } from "@/components/ui/Card";
import { Slider } from "@/components/ui/Slider";
import { Badge } from "@/components/ui/Badge";
import { runRanking } from "@/lib/api";

const defaultWeights = {
  unit_price_usd: 0.35,
  quality_score: 0.25,
  lead_time_weeks: 0.2,
  on_time_delivery_rate: 0.2,
};

export default function RankingPage() {
  const [weights, setWeights] = useState(defaultWeights);
  const [rankings, setRankings] = useState<any[]>([]);

  const normalizedWeights = useMemo(() => {
    const total = Object.values(weights).reduce((sum, value) => sum + value, 0) || 1;
    return Object.fromEntries(Object.entries(weights).map(([key, value]) => [key, Number((value / total).toFixed(2))]));
  }, [weights]);

  useEffect(() => {
    runRanking(normalizedWeights).then((response) => setRankings(response.rankings)).catch(() => setRankings([]));
  }, [normalizedWeights]);

  return (
    <main className="space-y-8">
      <section className="rounded-[2rem] border border-line bg-white p-8 shadow-lift">
        <p className="text-sm font-semibold uppercase tracking-[0.24em] text-accent">Ranking</p>
        <h1 className="mt-3 text-3xl font-semibold text-ink">Tune weights and rerank eligible suppliers live</h1>
        <p className="mt-3 max-w-3xl text-slate-600">The backend normalizes your weights and returns contribution breakdowns for each criterion.</p>
      </section>

      <Card>
        <h2 className="text-xl font-semibold text-ink">Soft criteria weights</h2>
        <div className="mt-4 grid gap-4 lg:grid-cols-2">
          <Slider label="Unit price" value={weights.unit_price_usd} onChange={(value) => setWeights((current) => ({ ...current, unit_price_usd: value }))} />
          <Slider label="Quality score" value={weights.quality_score} onChange={(value) => setWeights((current) => ({ ...current, quality_score: value }))} />
          <Slider label="Lead time" value={weights.lead_time_weeks} onChange={(value) => setWeights((current) => ({ ...current, lead_time_weeks: value }))} />
          <Slider label="On-time delivery" value={weights.on_time_delivery_rate} onChange={(value) => setWeights((current) => ({ ...current, on_time_delivery_rate: value }))} />
        </div>
        <div className="mt-4 text-sm text-slate-500">Normalized weights: {JSON.stringify(normalizedWeights)}</div>
      </Card>

      <div className="grid gap-4 xl:grid-cols-2">
        {rankings.map((supplier, index) => (
          <Card key={supplier.supplier_id} className="border-l-4 border-l-accent">
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-3">
                  <Badge variant="neutral">Rank {index + 1}</Badge>
                  <h3 className="text-lg font-semibold text-ink">{supplier.supplier_id}</h3>
                </div>
                <p className="mt-1 text-sm text-slate-500">{supplier.supplier_name}</p>
              </div>
              <div className="text-right">
                <p className="text-xs uppercase tracking-[0.18em] text-slate-500">Score</p>
                <p className="text-3xl font-semibold text-ink">{supplier.score.toFixed(3)}</p>
              </div>
            </div>

            <div className="mt-5 space-y-3">
              {supplier.contributions.map((item: any) => (
                <div key={item.field}>
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium text-ink">{item.field}</span>
                    <span className="text-slate-500">{(item.contribution * 100).toFixed(1)}%</span>
                  </div>
                  <div className="mt-1 h-2 overflow-hidden rounded-full bg-slate-200">
                    <div className="h-full rounded-full bg-accent" style={{ width: `${Math.max(8, item.normalized_value * 100)}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </Card>
        ))}
      </div>
    </main>
  );
}
