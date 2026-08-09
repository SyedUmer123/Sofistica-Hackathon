from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.data_utils import DATA_DIR, load_reference_answers, load_suppliers
from src.eligibility_engine import run_eligibility
from src.fact_store import build_fact_store
from src.llm_explain import generate_explanation
from src.ranking_engine import run_ranking

OUTPUT_DIR = Path(__file__).resolve().parent / "output"


def _baseline_price_only_ranking() -> list[str]:
    suppliers = load_suppliers()
    ranked = sorted(
        suppliers,
        key=lambda item: float(item.get("unit_price_usd") or 1e9),
    )
    return [item["supplier_id"] for item in ranked]


def run_evaluation(include_explanations: bool = False) -> dict[str, Any]:
    reference = load_reference_answers()
    eligibility_results = run_eligibility()
    by_id = {result.supplier_id: result for result in eligibility_results}

    eligibility_matches = []
    eligibility_hits = 0
    for item in reference.get("eligibility", []):
        supplier_id = item["supplier_id"]
        expected = item.get("eligible")
        actual = by_id.get(supplier_id).eligible if supplier_id in by_id else None
        match = actual == expected
        eligibility_hits += int(match)
        eligibility_matches.append(
            {
                "supplier_id": supplier_id,
                "expected": expected,
                "actual": actual,
                "match": match,
            }
        )

    eligibility_total = len(reference.get("eligibility", [])) or 1
    eligibility_match_rate = eligibility_hits / eligibility_total

    _, rankings = run_ranking()
    predicted_order = [item.supplier_id for item in rankings]
    reference_order = [item["supplier_id"] for item in reference.get("ranking", {}).get("order", [])]
    ranking_exact_match = predicted_order == reference_order
    ranking_agreement = 0.0
    if reference_order:
        shared = min(len(predicted_order), len(reference_order))
        ranking_agreement = (
            sum(1 for index in range(shared) if predicted_order[index] == reference_order[index]) / len(reference_order)
        )

    checks = [check for result in eligibility_results for check in result.checks]
    cited = [check for check in checks if check.source_doc]
    citation_coverage = (len(cited) / len(checks)) if checks else 0.0

    fact_bundle = build_fact_store(use_llm=False)
    conflict_ids = {conflict.entity_id for conflict in fact_bundle["conflicts"]}
    missing_ids = {missing.entity_id for missing in fact_bundle["missing"]}
    conflict_recall = {
        "SUP012_detected": "SUP012" in conflict_ids or any(
            result.supplier_id == "SUP012" and any(check.status == "conflicting_data" for check in result.checks)
            for result in eligibility_results
        ),
        "SUP011_missing_detected": "SUP011" in missing_ids or any(
            result.supplier_id == "SUP011" and result.eligible is None for result in eligibility_results
        ),
    }

    baseline_order = _baseline_price_only_ranking()
    baseline_agreement = 0.0
    if reference_order:
        shared = min(len(baseline_order), len(reference_order))
        baseline_agreement = (
            sum(1 for index in range(shared) if baseline_order[index] == reference_order[index]) / len(reference_order)
        )

    explanation_stats: dict[str, Any] = {
        "sampled_suppliers": [],
        "unsupported_claim_count_total": 0,
        "hallucination_rate": None,
        "note": "Set include_explanations=true to sample LLM/rules explanations.",
    }
    if include_explanations:
        sample_ids = ["SUP001", "SUP012", "SUP011", "SUP005"]
        unsupported_total = 0
        lines_total = 0
        samples = []
        for supplier_id in sample_ids:
            result = by_id.get(supplier_id)
            if not result:
                continue
            facts = [fact.model_dump() for fact in build_fact_store(supplier_id, use_llm=False)["facts"]]
            explanation = generate_explanation(facts, result.model_dump())
            facts_section = next((section for section in explanation.sections if section.label.upper() == "FACTS"), None)
            lines_total += len(facts_section.items) if facts_section else 0
            unsupported_total += explanation.unsupported_claim_count
            samples.append(
                {
                    "supplier_id": supplier_id,
                    "generator": explanation.generator,
                    "unsupported_claim_count": explanation.unsupported_claim_count,
                    "unsupported_claims": explanation.unsupported_claims,
                }
            )
        explanation_stats = {
            "sampled_suppliers": samples,
            "unsupported_claim_count_total": unsupported_total,
            "hallucination_rate": (unsupported_total / lines_total) if lines_total else 0.0,
            "note": "Hallucination rate = unsupported FACTS lines / FACTS lines on sampled suppliers.",
        }

    report = {
        "eligibility_match_rate": round(eligibility_match_rate, 4),
        "eligibility_matches": eligibility_matches,
        "ranking": {
            "predicted_order": predicted_order,
            "reference_order": reference_order,
            "exact_match": ranking_exact_match,
            "position_agreement": round(ranking_agreement, 4),
            "scores": [{"supplier_id": item.supplier_id, "score": item.score} for item in rankings],
        },
        "citation_coverage": round(citation_coverage, 4),
        "conflict_missing_recall": conflict_recall,
        "baseline_comparison": {
            "method": "Sort all suppliers by unit_price_usd ascending with no eligibility screen",
            "baseline_order": baseline_order,
            "baseline_position_agreement": round(baseline_agreement, 4),
            "system_position_agreement": round(ranking_agreement, 4),
            "system_beats_baseline": ranking_agreement > baseline_agreement,
        },
        "explanation_quality": explanation_stats,
        "data_dir": str(DATA_DIR),
    }
    return report


def write_evaluation_report(include_explanations: bool = False) -> dict[str, Any]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    report = run_evaluation(include_explanations=include_explanations)
    path = OUTPUT_DIR / "evaluation_report.json"
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    report["report_path"] = str(path)
    return report


if __name__ == "__main__":
    result = write_evaluation_report(include_explanations=False)
    print(json.dumps(result, indent=2))
