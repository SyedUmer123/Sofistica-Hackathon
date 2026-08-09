from __future__ import annotations

import hashlib
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Any

from .data_utils import DOCS_DIR, load_product_requirements, load_suppliers
from .models import ConflictRecord, FactRecord, MissingRecord

LIST_FIELDS = {"capabilities", "certifications", "sustainability_cert"}
_LLM_CACHE: dict[str, list[dict[str, Any]]] = {}


def _is_empty(value: Any) -> bool:
    return value is None or value == "" or value == [] or value == {}


def _fact_id(entity_id: str, field: str, source_doc: str, source_ref: str) -> str:
    return f"{entity_id}:{field}:{source_doc}:{source_ref}".replace(" ", "_")


def _add_fact(
    facts: list[FactRecord],
    entity_id: str,
    field: str,
    value: Any,
    source_doc: str,
    source_ref: str,
    extraction_method: str,
    confidence: float,
) -> None:
    facts.append(
        FactRecord(
            fact_id=_fact_id(entity_id, field, source_doc, source_ref),
            entity_id=entity_id,
            field=field,
            value=value,
            source_doc=source_doc,
            source_ref=source_ref,
            extraction_method=extraction_method,
            confidence=confidence,
        )
    )


def _normalize_token(value: Any) -> str:
    return str(value).strip().lower()


def _cert_base(value: Any) -> str:
    text = _normalize_token(value)
    for marker in (" (lapsed)", " (exp.", " (expired", " (pending"):
        if marker in text:
            text = text.split(marker, 1)[0].strip()
            break
    if "rohs" in text:
        return "rohs"
    if "iso 9001" in text:
        return "iso 9001"
    if "iso 14001" in text:
        return "iso 14001"
    return text


def _is_negative_cert(value: Any) -> bool:
    text = _normalize_token(value)
    return any(token in text for token in ("lapsed", "expired", "pending renewal", "exp."))


def _extract_doc_facts_regex(supplier_id: str, doc_path: Path, text: str, facts: list[FactRecord]) -> None:
    source_doc = doc_path.name
    lowered = text.lower()

    if "rohs" in lowered:
        if "lapsed" in lowered or "expired" in lowered or "pending renewal" in lowered:
            _add_fact(facts, supplier_id, "certifications", "RoHS (lapsed)", source_doc, "RoHS status note", "regex_document_parse", 0.75)
        else:
            _add_fact(facts, supplier_id, "certifications", "RoHS", source_doc, "RoHS current", "regex_document_parse", 0.75)

    if "iso 9001" in lowered:
        _add_fact(facts, supplier_id, "certifications", "ISO 9001", source_doc, "ISO 9001 mention", "regex_document_parse", 0.75)

    if "iso 14001" in lowered:
        _add_fact(facts, supplier_id, "sustainability_cert", "ISO 14001", source_doc, "ISO 14001 mention", "regex_document_parse", 0.75)

    lead_time_matches = re.findall(r"(?:approximately|around|~)?\s*(\d+)\s*weeks", text, flags=re.IGNORECASE)
    for index, match in enumerate(lead_time_matches, start=1):
        source_ref = f"lead_time_statement_{index}"
        _add_fact(facts, supplier_id, "lead_time_weeks", int(match), source_doc, source_ref, "regex_document_parse", 0.7)

    if "third shift" in lowered and "capacity" in lowered:
        _add_fact(
            facts,
            supplier_id,
            "capacity_units_month",
            "above current typical range with third shift",
            source_doc,
            "capacity_note",
            "regex_document_parse",
            0.5,
        )


def _apply_llm_extracted_facts(supplier_id: str, doc_path: Path, extracted: list[dict[str, Any]], facts: list[FactRecord]) -> bool:
    if not extracted:
        return False

    source_doc = doc_path.name
    added = False
    for index, item in enumerate(extracted, start=1):
        field = item.get("field")
        if not field or not isinstance(field, str):
            continue
        status = item.get("status", "extracted")
        if status not in {"extracted", "ambiguous"}:
            continue
        value = item.get("value")
        if value is None or value == "":
            continue
        confidence_label = str(item.get("confidence", "medium")).lower()
        confidence = {"high": 0.9, "medium": 0.7, "low": 0.5}.get(confidence_label, 0.6)
        if status == "ambiguous":
            confidence = min(confidence, 0.55)
        raw_text = item.get("raw_text") or f"llm_extract_{index}"
        _add_fact(
            facts,
            supplier_id,
            field,
            value,
            source_doc,
            str(raw_text)[:120],
            "llm_document_parse",
            confidence,
        )
        added = True
    return added


def _values_conflict(field: str, records: list[FactRecord]) -> bool:
    if len(records) < 2:
        return False

    source_docs = {record.source_doc for record in records}
    if len(source_docs) < 2 and field in LIST_FIELDS:
        # Multiple items from one structured list are not conflicts.
        return False

    if field in LIST_FIELDS:
        by_source: dict[str, list[FactRecord]] = defaultdict(list)
        for record in records:
            by_source[record.source_doc].append(record)

        if len(by_source) < 2:
            return False

        # Compare certification polarity across sources for shared cert bases.
        bases_by_source: dict[str, dict[str, bool]] = {}
        for source, source_records in by_source.items():
            polarity: dict[str, bool] = {}
            for record in source_records:
                base = _cert_base(record.value)
                negative = _is_negative_cert(record.value)
                if base in polarity and polarity[base] != (not negative):
                    return True
                polarity[base] = not negative
            bases_by_source[source] = polarity

        sources = list(bases_by_source.keys())
        for i, left in enumerate(sources):
            for right in sources[i + 1 :]:
                shared = set(bases_by_source[left]) & set(bases_by_source[right])
                for base in shared:
                    if bases_by_source[left][base] != bases_by_source[right][base]:
                        return True
        return False

    # Scalar fields: only treat comparable values as conflicts.
    # Numeric vs qualitative notes (e.g. capacity 19500 vs "third shift") are not conflicts.
    numeric_values: set[float] = set()
    categorical_values: set[str] = set()
    for record in records:
        try:
            numeric_values.add(float(record.value))
        except (TypeError, ValueError):
            categorical_values.add(_normalize_token(record.value))

    if len(numeric_values) > 1:
        return True
    if len(numeric_values) == 1 and categorical_values:
        return False
    if len(categorical_values) > 1:
        # Distinct categorical claims only count as conflict across different source docs.
        sources = {record.source_doc for record in records}
        return len(sources) > 1
    return False


def detect_conflicts(facts: list[FactRecord]) -> list[ConflictRecord]:
    conflicts: list[ConflictRecord] = []
    grouped: dict[tuple[str, str], list[FactRecord]] = defaultdict(list)
    for fact in facts:
        grouped[(fact.entity_id, fact.field)].append(fact)

    for (entity_id, field), records in grouped.items():
        if not _values_conflict(field, records):
            continue
        conflicts.append(
            ConflictRecord(
                entity_id=entity_id,
                field=field,
                values=[record.value for record in records],
                sources=[f"{record.source_doc}:{record.source_ref}" for record in records],
                description="Multiple different values were extracted for the same supplier field from different sources.",
            )
        )
    return conflicts


def _cached_llm_extract(document_text: str) -> list[dict[str, Any]]:
    digest = hashlib.sha256(document_text.encode("utf-8")).hexdigest()
    if digest in _LLM_CACHE:
        return _LLM_CACHE[digest]
    try:
        from .llm_extract import extract_facts_from_document

        extracted = extract_facts_from_document(document_text)
    except Exception:
        extracted = []
    _LLM_CACHE[digest] = extracted
    return extracted


@lru_cache(maxsize=8)
def _build_fact_store_cached(supplier_id: str | None, use_llm: bool) -> dict[str, tuple]:
    bundle = _build_fact_store_uncached(supplier_id, use_llm=use_llm)
    return {
        "facts": tuple(bundle["facts"]),
        "conflicts": tuple(bundle["conflicts"]),
        "missing": tuple(bundle["missing"]),
    }


def build_fact_store(supplier_id: str | None = None, use_llm: bool = False) -> dict[str, list[Any]]:
    """Build fact store. use_llm defaults False for fast eligibility; Facts/Explain can enable it."""
    cached = _build_fact_store_cached(supplier_id, use_llm)
    return {
        "facts": list(cached["facts"]),
        "conflicts": list(cached["conflicts"]),
        "missing": list(cached["missing"]),
    }


def _build_fact_store_uncached(supplier_id: str | None = None, use_llm: bool = False) -> dict[str, list[Any]]:
    facts: list[FactRecord] = []
    suppliers = load_suppliers()
    selected_suppliers = [supplier for supplier in suppliers if supplier_id is None or supplier.get("supplier_id") == supplier_id]

    for supplier in selected_suppliers:
        entity_id = supplier.get("supplier_id", "")
        for field, value in supplier.items():
            if field in {"supplier_id", "name", "last_updated_date"} or _is_empty(value):
                continue
            if isinstance(value, list):
                for index, item in enumerate(value, start=1):
                    _add_fact(facts, entity_id, field, item, "suppliers.json", f"{field}[{index}]", "structured_field", 0.95)
            else:
                _add_fact(facts, entity_id, field, value, "suppliers.json", field, "structured_field", 0.95)

        doc_path = DOCS_DIR / f"quality_report_{entity_id}.txt"
        if doc_path.exists():
            try:
                text = doc_path.read_text(encoding="utf-8")
            except Exception:
                text = ""
            if text:
                # Regex baseline keeps conflict detection reliable offline.
                _extract_doc_facts_regex(entity_id, doc_path, text, facts)
                if use_llm:
                    extracted = _cached_llm_extract(text)
                    _apply_llm_extracted_facts(entity_id, doc_path, extracted, facts)

    conflicts = detect_conflicts(facts)

    required_fields = []
    for requirement in load_product_requirements().get("mandatory_requirements", []):
        field = requirement.get("field")
        if field not in required_fields:
            required_fields.append(field)

    missing: list[MissingRecord] = []
    for supplier in selected_suppliers:
        entity_id = supplier.get("supplier_id", "")
        missing_fields = [field for field in required_fields if not any(f.entity_id == entity_id and f.field == field for f in facts)]
        if missing_fields:
            missing.append(
                MissingRecord(
                    entity_id=entity_id,
                    fields=missing_fields,
                    description="Required fields are absent from the fact store for this supplier.",
                )
            )

    return {
        "facts": facts,
        "conflicts": conflicts,
        "missing": missing,
    }
