from __future__ import annotations

import json
import re
from typing import Any

from .llm_client import complete
from .models import ExplanationResponse, ExplanationSection
from .prompts import EXPLANATION_PROMPT


def _verdict_label(eligibility_result: dict[str, Any]) -> str:
    eligible = eligibility_result.get("eligible")
    if eligible is True:
        return "ELIGIBLE"
    if eligible is False:
        return "INELIGIBLE"
    return "AMBIGUOUS / NEEDS HUMAN REVIEW"


def _rules_fallback(
    supplier_facts: list[dict[str, Any]],
    eligibility_result: dict[str, Any],
    fallback_reason: str | None = None,
) -> ExplanationResponse:
    supplier_id = eligibility_result.get("supplier_id", "")
    supplier_name = eligibility_result.get("supplier_name")

    fact_lines = []
    for fact in supplier_facts[:12]:
        fact_lines.append(
            f"{fact.get('field')} = {fact.get('value')} "
            f"(source: {fact.get('source_doc')} / {fact.get('source_ref')}, confidence: {fact.get('confidence')})"
        )

    checks = eligibility_result.get("checks", [])
    gaps: list[str] = []
    for check in checks:
        status = check.get("status")
        if status in {"missing_data", "conflicting_data", "fail"}:
            gaps.append(f"{check.get('field')} -> {status}: {check.get('reason')}")
    if not gaps:
        gaps = ["None identified"]

    if eligibility_result.get("eligible") is True:
        recommendation = [
            "Recommendation (not a verified fact): Supplier appears eligible for shortlisting based on the provided facts."
        ]
    elif eligibility_result.get("eligible") is False:
        recommendation = [
            "Recommendation (not a verified fact): Do not shortlist this supplier until failed mandatory requirements are resolved."
        ]
    else:
        recommendation = [
            "Recommendation withheld pending human review of missing or conflicting mandatory data."
        ]

    sections = [
        ExplanationSection(label="FACTS", items=fact_lines or ["No supplier facts were provided."]),
        ExplanationSection(label="GAPS_AND_CONFLICTS", items=gaps),
        ExplanationSection(label="RECOMMENDATION", items=recommendation),
    ]
    text = "\n".join([f"[{section.label}] " + " | ".join(section.items) for section in sections])
    return ExplanationResponse(
        supplier_id=supplier_id,
        supplier_name=supplier_name,
        text=text,
        sections=sections,
        generator="rules_fallback",
        unsupported_claims=[],
        unsupported_claim_count=0,
        fallback_reason=fallback_reason,
    )


def _parse_sections(text: str) -> list[ExplanationSection]:
    labels = ["FACTS", "GAPS_AND_CONFLICTS", "RECOMMENDATION"]
    sections: list[ExplanationSection] = []
    for index, label in enumerate(labels):
        pattern = rf"{label}\s*:?\s*(.*?)(?={'|'.join(labels[index + 1 :])}|$)" if index < len(labels) - 1 else rf"{label}\s*:?\s*(.*)$"
        match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
        body = match.group(1).strip() if match else ""
        items = [line.strip(" -\t") for line in body.splitlines() if line.strip(" -\t")]
        if not items and body:
            items = [body]
        if not items:
            items = ["None identified"] if label == "GAPS_AND_CONFLICTS" else ["Insufficient structured content returned by model."]
        sections.append(ExplanationSection(label=label, items=items))
    return sections


def _hallucination_check(facts_section_items: list[str], supplier_facts: list[dict[str, Any]]) -> list[str]:
    value_hits = [str(fact.get("value", "")).lower() for fact in supplier_facts if str(fact.get("value", "")).strip()]
    field_hits = [str(fact.get("field", "")).lower() for fact in supplier_facts if str(fact.get("field", "")).strip()]
    source_hits = [str(fact.get("source_doc", "")).lower() for fact in supplier_facts if fact.get("source_doc")]
    allowed_blob = " | ".join(value_hits + field_hits + source_hits)

    unsupported: list[str] = []
    for item in facts_section_items:
        lowered = item.lower().strip()
        if lowered in {"none", "none identified", "no supplier facts were provided."}:
            continue
        if lowered.startswith("the following facts") or lowered.startswith("##"):
            continue

        has_value = any(value and value in lowered for value in value_hits)
        has_field = any(field and field in lowered for field in field_hits)
        has_source = any(source and source in lowered for source in source_hits)

        # Require a concrete value hit, or field+source together.
        if has_value or (has_field and has_source):
            numbers = re.findall(r"\d+(?:\.\d+)?", lowered)
            if numbers and not all(num in allowed_blob for num in numbers):
                unsupported.append(item)
            continue

        unsupported.append(item)
    return unsupported


def generate_explanation(supplier_facts: list[dict[str, Any]], eligibility_result: dict[str, Any]) -> ExplanationResponse:
    supplier_id = eligibility_result.get("supplier_id", "")
    supplier_name = eligibility_result.get("supplier_name")
    verdict = _verdict_label(eligibility_result)
    fact_list_json = json.dumps(supplier_facts, indent=2, default=str)
    prompt = EXPLANATION_PROMPT.format(verdict=verdict, fact_list_json=fact_list_json)

    try:
        text, provider, prior_errors = complete(prompt)
        sections = _parse_sections(text)
        facts_section = next((section for section in sections if section.label.upper() == "FACTS"), None)
        unsupported = _hallucination_check(facts_section.items if facts_section else [], supplier_facts)
        fallback_reason = None
        if prior_errors:
            fallback_reason = "Primary provider(s) failed before success: " + " | ".join(prior_errors)
        return ExplanationResponse(
            supplier_id=supplier_id,
            supplier_name=supplier_name,
            text=text,
            sections=sections,
            generator=f"llm:{provider}",
            unsupported_claims=unsupported,
            unsupported_claim_count=len(unsupported),
            fallback_reason=fallback_reason,
        )
    except Exception as exc:  # noqa: BLE001 - intentional rules fallback for demo resilience
        return _rules_fallback(
            supplier_facts,
            eligibility_result,
            fallback_reason=f"LLM unavailable; used deterministic rules. Detail: {exc}",
        )
