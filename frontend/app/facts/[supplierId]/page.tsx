"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { getExplanation, getFacts, getSuppliers } from "@/lib/api";

type SupplierOption = {
  supplier_id: string;
  name?: string;
};

export default function SupplierFactsPage({ params }: { params: { supplierId: string } }) {
  const supplierId = params.supplierId;
  const router = useRouter();
  const [suppliers, setSuppliers] = useState<SupplierOption[]>([]);
  const [bundle, setBundle] = useState<any | null>(null);
  const [explanation, setExplanation] = useState<any | null>(null);
  const [loading, setLoading] = useState(false);
  const [approvalNote, setApprovalNote] = useState<string | null>(null);

  useEffect(() => {
    getSuppliers()
      .then((data) => setSuppliers(Array.isArray(data) ? data : []))
      .catch(() => setSuppliers([]));
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setBundle(null);
    setExplanation(null);

    getFacts(supplierId, false)
      .then((factsBundle) => {
        if (!cancelled) setBundle(factsBundle);
      })
      .catch(() => {
        if (!cancelled) setBundle(null);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    getExplanation(supplierId)
      .then((explanationResponse) => {
        if (!cancelled) setExplanation(explanationResponse);
      })
      .catch(() => {
        if (!cancelled) setExplanation(null);
      });

    return () => {
      cancelled = true;
    };
  }, [supplierId]);

  const selected = suppliers.find((supplier) => supplier.supplier_id === supplierId);

  return (
    <main className="space-y-8">
      <section className="rounded-[2rem] border border-line bg-white p-8 shadow-lift">
        <p className="text-sm font-semibold uppercase tracking-[0.24em] text-accent">Fact review</p>
        <h1 className="mt-3 text-3xl font-semibold text-ink">Supplier facts for {supplierId}</h1>
        <p className="mt-3 max-w-3xl text-slate-600">Cited facts, conflicts, and a grounded explanation. Recommendations are not approvals.</p>

        <div className="mt-5 max-w-xl">
          <label htmlFor="supplier-selector" className="mb-2 block text-sm font-semibold text-ink">
            Choose supplier
          </label>
          <select
            id="supplier-selector"
            value={supplierId}
            onChange={(event) => router.push(`/facts/${event.target.value}`)}
            className="w-full rounded-2xl border border-line bg-slate-50 px-4 py-3 text-sm font-medium text-ink outline-none transition focus:border-accent"
          >
            {!suppliers.some((supplier) => supplier.supplier_id === supplierId) && (
              <option value={supplierId}>{supplierId}</option>
            )}
            {suppliers.map((supplier) => (
              <option key={supplier.supplier_id} value={supplier.supplier_id}>
                {supplier.supplier_id}
                {supplier.name ? ` — ${supplier.name}` : ""}
              </option>
            ))}
          </select>
          {selected?.name && <p className="mt-2 text-sm text-slate-500">{selected.name}</p>}
        </div>

        <button
          type="button"
          disabled
          title="This action requires human approval and is disabled in this prototype"
          onClick={() => setApprovalNote("Human approval required. RFQ/approval actions are disabled in this prototype.")}
          className="mt-5 cursor-not-allowed rounded-full border border-line bg-slate-100 px-5 py-3 text-sm font-semibold text-slate-400"
        >
          Approve supplier / Proceed to RFQ
        </button>
        {approvalNote && <p className="mt-3 text-sm text-amber-800">{approvalNote}</p>}
      </section>

      {loading && <Card>Loading facts for {supplierId}...</Card>}

      {!loading && (
        <div className="grid gap-4 xl:grid-cols-2">
          <Card>
            <h2 className="text-xl font-semibold text-ink">Facts</h2>
            <div className="mt-4 space-y-3">
              {bundle?.facts?.length ? (
                bundle.facts.map((fact: any) => (
                  <div key={fact.fact_id} className="rounded-2xl border border-line bg-slate-50 p-4">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant="neutral">{fact.field}</Badge>
                      <Badge variant="neutral">{fact.source_doc}</Badge>
                      <Badge variant="neutral">{fact.source_ref}</Badge>
                      <Badge variant="neutral">conf {fact.confidence}</Badge>
                    </div>
                    <p className="mt-3 text-sm text-ink">{String(fact.value)}</p>
                  </div>
                ))
              ) : (
                <p className="text-sm text-slate-500">No facts found for this supplier.</p>
              )}
            </div>
          </Card>

          <Card>
            <h2 className="text-xl font-semibold text-ink">Warnings</h2>
            <div className="mt-4 space-y-3">
              <div>
                <h3 className="text-sm font-semibold uppercase tracking-[0.16em] text-danger">Conflicts</h3>
                <div className="mt-2 space-y-2">
                  {bundle?.conflicts?.length ? (
                    bundle.conflicts.map((conflict: any) => (
                      <div key={`${conflict.entity_id}-${conflict.field}`} className="rounded-2xl border border-danger/20 bg-danger/5 p-4 text-sm text-danger">
                        <p className="font-semibold">{conflict.field}</p>
                        <p className="mt-1 text-slate-700">{conflict.description}</p>
                        <p className="mt-2 text-xs text-slate-600">Values: {JSON.stringify(conflict.values)}</p>
                        <p className="mt-1 text-xs text-slate-600">Sources: {conflict.sources?.join(", ")}</p>
                      </div>
                    ))
                  ) : (
                    <p className="text-sm text-slate-500">No conflicts found.</p>
                  )}
                </div>
              </div>
              <div>
                <h3 className="text-sm font-semibold uppercase tracking-[0.16em] text-warn">Missing</h3>
                <div className="mt-2 space-y-2">
                  {bundle?.missing?.length ? (
                    bundle.missing.map((item: any) => (
                      <div key={`${item.entity_id}-missing`} className="rounded-2xl border border-yellow-200 bg-yellow-50 p-4 text-sm text-amber-900">
                        <p className="font-semibold">Missing fields: {item.fields.join(", ")}</p>
                        <p className="mt-1">{item.description}</p>
                      </div>
                    ))
                  ) : (
                    <p className="text-sm text-slate-500">No missing data flagged.</p>
                  )}
                </div>
              </div>
            </div>
          </Card>
        </div>
      )}

      {!loading && explanation && (
        <Card>
          <div className="flex flex-wrap items-center gap-3">
            <h2 className="text-xl font-semibold text-ink">Explanation</h2>
            <Badge variant="neutral">{explanation.generator || "rules_fallback"}</Badge>
            <Badge variant={explanation.unsupported_claim_count ? "warn" : "success"}>
              unsupported claims: {explanation.unsupported_claim_count ?? 0}
            </Badge>
          </div>
          {explanation.fallback_reason && (
            <p className="mt-3 rounded-2xl border border-yellow-200 bg-yellow-50 px-4 py-3 text-sm text-amber-900">
              Provider note: {explanation.fallback_reason}
            </p>
          )}
          <div className="mt-4 grid gap-4 md:grid-cols-3">
            {explanation.sections?.map((section: any) => (
              <div key={section.label} className="rounded-2xl border border-line bg-slate-50 p-4">
                <h3 className="font-semibold text-ink">{section.label}</h3>
                <ul className="mt-3 space-y-2 text-sm text-slate-700">
                  {section.items?.map((item: string) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </Card>
      )}
    </main>
  );
}
