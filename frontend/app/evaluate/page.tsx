"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { runEvaluate } from "@/lib/api";

export default function EvaluatePage() {
  const [report, setReport] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    runEvaluate(false)
      .then((response) => setReport(response.report))
      .catch((err) => setError(err instanceof Error ? err.message : "Evaluation failed"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <main className="space-y-8">
      <section className="rounded-[2rem] border border-line bg-white p-8 shadow-lift">
        <p className="text-sm font-semibold uppercase tracking-[0.24em] text-accent">Evaluation</p>
        <h1 className="mt-3 text-3xl font-semibold text-ink">Quantitative results vs challenge pack reference</h1>
        <p className="mt-3 max-w-3xl text-slate-600">
          Compares eligibility, ranking, citation coverage, conflict/missing recall, and a price-only baseline.
        </p>
      </section>

      {loading && <Card>Running evaluation...</Card>}
      {error && <Card className="text-danger">{error}</Card>}

      {report && (
        <>
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            <Card>
              <p className="text-xs uppercase tracking-[0.16em] text-slate-500">Eligibility match</p>
              <p className="mt-2 text-3xl font-semibold text-ink">{(report.eligibility_match_rate * 100).toFixed(1)}%</p>
            </Card>
            <Card>
              <p className="text-xs uppercase tracking-[0.16em] text-slate-500">Ranking agreement</p>
              <p className="mt-2 text-3xl font-semibold text-ink">{(report.ranking.position_agreement * 100).toFixed(1)}%</p>
              <Badge variant={report.ranking.exact_match ? "success" : "warn"}>{report.ranking.exact_match ? "exact order" : "partial"}</Badge>
            </Card>
            <Card>
              <p className="text-xs uppercase tracking-[0.16em] text-slate-500">Citation coverage</p>
              <p className="mt-2 text-3xl font-semibold text-ink">{(report.citation_coverage * 100).toFixed(1)}%</p>
            </Card>
            <Card>
              <p className="text-xs uppercase tracking-[0.16em] text-slate-500">Beats baseline</p>
              <p className="mt-2 text-3xl font-semibold text-ink">{report.baseline_comparison.system_beats_baseline ? "Yes" : "No"}</p>
              <p className="mt-1 text-xs text-slate-500">
                System {report.baseline_comparison.system_position_agreement} vs baseline {report.baseline_comparison.baseline_position_agreement}
              </p>
            </Card>
          </div>

          <Card>
            <h2 className="text-xl font-semibold text-ink">Conflict / missing recall</h2>
            <div className="mt-4 flex flex-wrap gap-3">
              <Badge variant={report.conflict_missing_recall.SUP012_detected ? "success" : "danger"}>
                SUP012 conflict: {String(report.conflict_missing_recall.SUP012_detected)}
              </Badge>
              <Badge variant={report.conflict_missing_recall.SUP011_missing_detected ? "success" : "danger"}>
                SUP011 missing: {String(report.conflict_missing_recall.SUP011_missing_detected)}
              </Badge>
            </div>
          </Card>

          <Card>
            <h2 className="text-xl font-semibold text-ink">Ranking order</h2>
            <p className="mt-2 text-sm text-slate-600">Predicted: {report.ranking.predicted_order.join(" → ")}</p>
            <p className="mt-1 text-sm text-slate-600">Reference: {report.ranking.reference_order.join(" → ")}</p>
          </Card>
        </>
      )}
    </main>
  );
}
