"use client";

import { Fragment, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { Table } from "@/components/ui/Table";
import { getRequirements, runEligibility } from "@/lib/api";

type EligibilityCheck = {
  field: string;
  operator: string;
  required_value: unknown;
  actual_value: unknown;
  status: string;
  reason: string;
  source_doc?: string | null;
  source_ref?: string | null;
  confidence?: number | null;
};

type EligibilityResult = {
  supplier_id: string;
  supplier_name?: string;
  eligible: boolean | null;
  checks: EligibilityCheck[];
};

const demoCases = [
  { id: "SUP001", label: "Success", href: "/facts/SUP001", note: "Clean eligible supplier" },
  { id: "SUP012", label: "Conflict", href: "/facts/SUP012", note: "Lead-time conflict → needs review" },
  { id: "SUP011", label: "Missing", href: "/facts/SUP011", note: "Missing cert fields" },
  { id: "SUP005", label: "Failure", href: "/facts/SUP005", note: "Hard RoHS fail" },
];

export default function DashboardPage() {
  const [requirements, setRequirements] = useState<any | null>(null);
  const [results, setResults] = useState<EligibilityResult[] | null>(null);
  const [expanded, setExpanded] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [approvalMessage, setApprovalMessage] = useState<string | null>(null);

  useEffect(() => {
    getRequirements().then(setRequirements).catch(() => setRequirements(null));
  }, []);

  async function handleRunEligibility() {
    setLoading(true);
    try {
      const response = await runEligibility();
      setResults(response.results);
    } finally {
      setLoading(false);
    }
  }

  const summary = useMemo(() => {
    if (!requirements) return [];
    return requirements.mandatory_requirements || [];
  }, [requirements]);

  return (
    <main className="space-y-8">
      <section className="rounded-[2rem] border border-line bg-gradient-to-br from-white to-slate-50 p-8 shadow-lift">
        <p className="text-sm font-semibold uppercase tracking-[0.24em] text-accent">AI Manufacturing Decision Copilot</p>
        <h1 className="mt-3 text-4xl font-semibold tracking-tight text-ink">Supplier shortlisting with evidence-grounded decisions</h1>
        <p className="mt-4 max-w-3xl text-slate-600">
          Deterministic eligibility and ranking, cited facts, conflict detection, and LLM explanations that refuse to invent missing data.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          {demoCases.map((item) => (
            <Link key={item.id} href={item.href} className="rounded-2xl border border-line bg-white px-4 py-3 text-sm shadow-sm transition hover:border-accent">
              <div className="font-semibold text-ink">{item.label}: {item.id}</div>
              <div className="text-slate-500">{item.note}</div>
            </Link>
          ))}
        </div>
      </section>

      <Card>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-semibold text-ink">Product requirements</h2>
            <p className="text-sm text-slate-500">Mandatory checks and ranking criteria loaded from the challenge pack.</p>
          </div>
          <div className="flex flex-wrap gap-3">
            <button onClick={handleRunEligibility} className="rounded-full bg-ink px-5 py-3 text-sm font-semibold text-white transition hover:opacity-90">
              {loading ? "Running..." : "Run Eligibility Check"}
            </button>
            <button
              type="button"
              disabled
              onClick={() => setApprovalMessage("This action requires human approval and is disabled in this prototype.")}
              title="This action requires human approval and is disabled in this prototype"
              className="cursor-not-allowed rounded-full border border-line bg-slate-100 px-5 py-3 text-sm font-semibold text-slate-400"
            >
              Approve supplier / Proceed to RFQ
            </button>
          </div>
        </div>
        {approvalMessage && <p className="mt-3 text-sm text-amber-800">{approvalMessage}</p>}
        <p className="mt-3 text-xs text-slate-500">Supplier approval, RFQ, and orders stay behind explicit human confirmation.</p>

        <div className="mt-5 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {summary.map((item: any) => (
            <div key={`${item.field}-${item.operator}-${String(item.value)}`} className="rounded-2xl border border-line bg-slate-50 p-4">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-ink">{item.field}</span>
                <Badge variant="neutral">{item.operator}</Badge>
              </div>
              <p className="mt-2 text-sm text-slate-600">{item.description}</p>
              <p className="mt-3 text-xs text-slate-500">Required: {Array.isArray(item.value) ? item.value.join(", ") : String(item.value)}</p>
            </div>
          ))}
        </div>
      </Card>

      {results && (
        <Card>
          <h2 className="text-xl font-semibold text-ink">Eligibility results</h2>
          <div className="mt-4 overflow-hidden rounded-2xl border border-line">
            <Table>
              <thead className="bg-slate-50 text-left text-xs uppercase tracking-[0.16em] text-slate-500">
                <tr>
                  <th className="px-4 py-3">Supplier</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Issues</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line text-sm">
                {results.map((result) => {
                  const issues = result.checks.filter((check) => check.status !== "pass");
                  return (
                    <Fragment key={result.supplier_id}>
                      <tr className="align-top">
                        <td className="px-4 py-4 font-medium text-ink">
                          <button className="text-left" onClick={() => setExpanded(expanded === result.supplier_id ? null : result.supplier_id)}>
                            <div>{result.supplier_id}</div>
                            <div className="text-xs text-slate-500">{result.supplier_name}</div>
                          </button>
                          <Link className="mt-2 inline-block text-xs font-semibold text-accent" href={`/facts/${result.supplier_id}`}>
                            Open facts
                          </Link>
                        </td>
                        <td className="px-4 py-4">
                          {result.eligible === true ? (
                            <Badge variant="success">ELIGIBLE</Badge>
                          ) : result.eligible === false ? (
                            <Badge variant="danger">INELIGIBLE</Badge>
                          ) : (
                            <Badge variant="warn">NEEDS REVIEW</Badge>
                          )}
                        </td>
                        <td className="px-4 py-4">
                          <div className="flex flex-wrap gap-2">
                            {issues.length === 0 ? (
                              <Badge variant="neutral">No issues</Badge>
                            ) : (
                              issues.map((check) => (
                                <Badge
                                  key={`${result.supplier_id}-${check.field}-${check.status}`}
                                  variant={check.status === "missing_data" || check.status === "conflicting_data" ? "warn" : "danger"}
                                >
                                  {check.field}
                                </Badge>
                              ))
                            )}
                          </div>
                        </td>
                      </tr>
                      {expanded === result.supplier_id && (
                        <tr>
                          <td colSpan={3} className="bg-slate-50 px-4 py-4">
                            <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
                              {result.checks.map((check) => (
                                <div key={`${result.supplier_id}-${check.field}-${check.operator}-${check.status}`} className="rounded-2xl border border-line bg-white p-4">
                                  <div className="flex items-center justify-between gap-2">
                                    <span className="font-semibold text-ink">{check.field}</span>
                                    <Badge
                                      variant={
                                        check.status === "pass"
                                          ? "success"
                                          : check.status === "missing_data" || check.status === "conflicting_data"
                                            ? "warn"
                                            : "danger"
                                      }
                                    >
                                      {check.status}
                                    </Badge>
                                  </div>
                                  <p className="mt-2 text-xs text-slate-500">Operator: {check.operator}</p>
                                  <p className="mt-1 text-sm text-slate-600">Required: {String(check.required_value)}</p>
                                  <p className="mt-1 text-sm text-slate-600">Actual: {String(check.actual_value)}</p>
                                  <p className="mt-2 text-sm text-slate-700">{check.reason}</p>
                                  <p className="mt-2 text-xs text-slate-500">
                                    Source: {check.source_doc || "n/a"}
                                    {check.source_ref ? ` / ${check.source_ref}` : ""}
                                    {typeof check.confidence === "number" ? ` · confidence ${check.confidence}` : ""}
                                  </p>
                                </div>
                              ))}
                            </div>
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  );
                })}
              </tbody>
            </Table>
          </div>
        </Card>
      )}
    </main>
  );
}
