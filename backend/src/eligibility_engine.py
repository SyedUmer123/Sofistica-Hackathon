from __future__ import annotations

from typing import Any

from .data_utils import load_product_requirements, load_suppliers
from .fact_store import build_fact_store
from .models import EligibilityCheck, FactRecord, SupplierEligibilityResult


def _normalize_value(value: Any) -> Any:
    if isinstance(value, str):
        return value.strip()
    return value


def _is_missing(value: Any) -> bool:
    return value is None or value == "" or value == [] or value == {}


def _evaluate_operator(actual: Any, operator: str, expected: Any) -> tuple[str, str]:
    actual = _normalize_value(actual)
    if _is_missing(actual):
        return "missing_data", "Field not present in supplier record."

    if operator == "equals":
        passed = actual == expected
    elif operator == "<=":
        try:
            passed = float(actual) <= float(expected)
        except (TypeError, ValueError):
            return "missing_data", "Actual value is not comparable for numeric requirement."
    elif operator == ">=":
        try:
            passed = float(actual) >= float(expected)
        except (TypeError, ValueError):
            return "missing_data", "Actual value is not comparable for numeric requirement."
    elif operator == "includes":
        if isinstance(actual, list):
            passed = any(str(item).strip().lower() == str(expected).strip().lower() for item in actual)
        else:
            passed = str(expected).strip().lower() in str(actual).strip().lower()
    elif operator == "in":
        passed = actual in expected
    else:
        return "missing_data", f"Unsupported operator: {operator}."

    if passed:
        return "pass", "Requirement satisfied."
    return "fail", "Requirement not satisfied."


def _facts_for_field(facts: list[FactRecord], supplier_id: str, field: str) -> list[FactRecord]:
    return [fact for fact in facts if fact.entity_id == supplier_id and fact.field == field]


def _pick_citation(field_facts: list[FactRecord], preferred_value: Any = None) -> tuple[Any, str | None, str | None, float | None]:
    if not field_facts:
        return preferred_value, None, None, None

    if preferred_value is not None:
        for fact in sorted(field_facts, key=lambda item: item.confidence, reverse=True):
            if str(fact.value).strip().lower() == str(preferred_value).strip().lower():
                return fact.value, fact.source_doc, fact.source_ref, fact.confidence

    structured = [fact for fact in field_facts if fact.source_doc == "suppliers.json"]
    chosen = max(structured or field_facts, key=lambda item: item.confidence)
    return chosen.value, chosen.source_doc, chosen.source_ref, chosen.confidence


def _resolve_actual(supplier: dict[str, Any], field: str, field_facts: list[FactRecord]) -> Any:
    raw = supplier.get(field)
    if not _is_missing(raw):
        return raw
    if not field_facts:
        return None
    # Prefer structured values; otherwise highest-confidence extracted value.
    structured = [fact for fact in field_facts if fact.source_doc == "suppliers.json"]
    chosen = max(structured or field_facts, key=lambda item: item.confidence)
    return chosen.value


def run_eligibility() -> list[SupplierEligibilityResult]:
    requirements = load_product_requirements().get("mandatory_requirements", [])
    suppliers = load_suppliers()
    # Regex-backed facts are enough for deterministic eligibility; LLM enrich is optional on /facts.
    fact_bundle = build_fact_store(use_llm=False)
    facts: list[FactRecord] = fact_bundle["facts"]
    conflicts = {(item.entity_id, item.field): item for item in fact_bundle["conflicts"]}
    results: list[SupplierEligibilityResult] = []

    for supplier in suppliers:
        supplier_id = supplier.get("supplier_id", "")
        checks: list[EligibilityCheck] = []
        statuses: list[str] = []

        for requirement in requirements:
            field = requirement.get("field")
            operator = requirement.get("operator")
            expected = requirement.get("value")
            field_facts = _facts_for_field(facts, supplier_id, field)

            conflict = conflicts.get((supplier_id, field))
            if conflict:
                _, source_doc, source_ref, confidence = _pick_citation(field_facts)
                if not source_doc and conflict.sources:
                    source_doc = conflict.sources[0].split(":", 1)[0]
                    source_ref = conflict.sources[0]
                    confidence = 0.5
                checks.append(
                    EligibilityCheck(
                        field=field,
                        operator=operator,
                        required_value=expected,
                        actual_value=conflict.values,
                        status="conflicting_data",
                        reason=(
                            "Conflicting values found across sources; human review required. "
                            f"Values: {conflict.values}. Sources: {conflict.sources}."
                        ),
                        source_doc=source_doc,
                        source_ref=source_ref,
                        confidence=confidence,
                    )
                )
                statuses.append("conflicting_data")
                continue

            actual = _resolve_actual(supplier, field, field_facts)
            status, reason = _evaluate_operator(actual, operator, expected)
            _, source_doc, source_ref, confidence = _pick_citation(
                field_facts, preferred_value=actual if not isinstance(actual, list) else None
            )
            if isinstance(actual, list) and field_facts:
                source_doc = field_facts[0].source_doc
                source_ref = field
                confidence = max(fact.confidence for fact in field_facts)

            # Missing structured fields still cite the pack record that lacked the value.
            if status == "missing_data" and not source_doc:
                source_doc = "suppliers.json"
                source_ref = field
                confidence = 0.0

            checks.append(
                EligibilityCheck(
                    field=field,
                    operator=operator,
                    required_value=expected,
                    actual_value=actual,
                    status=status,
                    reason=reason,
                    source_doc=source_doc,
                    source_ref=source_ref,
                    confidence=confidence,
                )
            )
            statuses.append(status)

        if any(status == "fail" for status in statuses):
            eligible: bool | None = False
        elif any(status in {"missing_data", "conflicting_data"} for status in statuses):
            eligible = None
        else:
            eligible = True

        results.append(
            SupplierEligibilityResult(
                supplier_id=supplier_id,
                supplier_name=supplier.get("name"),
                eligible=eligible,
                checks=checks,
            )
        )

    return results
