from __future__ import annotations

import json
import re
from typing import Any

from .llm_client import complete
from .prompts import FACT_EXTRACTION_PROMPT

ALLOWED_FIELDS = {
    "certifications",
    "sustainability_cert",
    "lead_time_weeks",
    "on_time_delivery_rate",
    "capacity_units_month",
    "quality_score",
    "audit_result",
    "moq",
    "unit_price_usd",
    "location_region",
    "capabilities",
}


def _strip_code_fence(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _coerce_value(field: str, value: Any) -> Any:
    if field in {"lead_time_weeks", "capacity_units_month", "moq"} and isinstance(value, str):
        match = re.search(r"-?\d+(?:\.\d+)?", value)
        if match:
            number = float(match.group())
            return int(number) if number.is_integer() else number
    if field in {"on_time_delivery_rate", "unit_price_usd", "quality_score"} and isinstance(value, str):
        match = re.search(r"-?\d+(?:\.\d+)?", value)
        if match:
            return float(match.group())
    return value


def _normalize_field_name(field: str) -> str:
    lowered = field.strip().lower().replace(" ", "_")
    aliases = {
        "certification": "certifications",
        "certs": "certifications",
        "iso_14001": "sustainability_cert",
        "lead_time": "lead_time_weeks",
        "capacity": "capacity_units_month",
        "audit": "audit_result",
    }
    return aliases.get(lowered, lowered)


def validate_extractions(raw_items: Any) -> list[dict[str, Any]]:
    if not isinstance(raw_items, list):
        return []

    validated: list[dict[str, Any]] = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        field = _normalize_field_name(str(item.get("field", "")))
        if field not in ALLOWED_FIELDS:
            continue
        status = item.get("status", "extracted")
        if status not in {"extracted", "ambiguous"}:
            continue
        value = item.get("value")
        if value is None or value == "":
            continue
        confidence = item.get("confidence", "medium")
        if confidence not in {"high", "medium", "low"}:
            confidence = "medium"
        raw_text = item.get("raw_text")
        if not raw_text:
            continue
        validated.append(
            {
                "field": field,
                "value": _coerce_value(field, value),
                "raw_text": str(raw_text),
                "confidence": confidence,
                "status": status,
            }
        )
    return validated


def extract_facts_from_document(document_text: str) -> list[dict[str, Any]]:
    prompt = FACT_EXTRACTION_PROMPT.format(document_text=document_text)
    try:
        text, _provider, _errors = complete(prompt)
    except Exception:
        return []

    try:
        parsed = json.loads(_strip_code_fence(text))
    except json.JSONDecodeError:
        return []

    return validate_extractions(parsed)
