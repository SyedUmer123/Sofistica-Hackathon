from __future__ import annotations

from typing import Any

from .data_utils import load_product_requirements, load_suppliers
from .eligibility_engine import run_eligibility
from .models import RankingContribution, RankedSupplier


def _normalize_weights(default_weights: dict[str, float], override_weights: dict[str, float] | None) -> dict[str, float]:
    weights = dict(default_weights)
    if override_weights:
        for key, value in override_weights.items():
            if key in weights:
                weights[key] = float(value)
    total = sum(weights.values()) or 1.0
    return {key: value / total for key, value in weights.items()}


def _score_value(actual: Any, values: list[Any], direction: str) -> float:
    numeric_values = [float(value) for value in values if isinstance(value, (int, float))]
    if not numeric_values or actual is None or not isinstance(actual, (int, float)):
        return 0.0

    min_value = min(numeric_values)
    max_value = max(numeric_values)
    if max_value == min_value:
        return 1.0

    actual_value = float(actual)
    if direction == "minimize":
        return max(0.0, min(1.0, (max_value - actual_value) / (max_value - min_value)))
    return max(0.0, min(1.0, (actual_value - min_value) / (max_value - min_value)))


def run_ranking(weights_override: dict[str, float] | None = None) -> tuple[dict[str, float], list[RankedSupplier]]:
    product_requirements = load_product_requirements()
    suppliers = {supplier["supplier_id"]: supplier for supplier in load_suppliers()}
    eligibility_results = run_eligibility()
    eligible_suppliers = [result for result in eligibility_results if result.eligible is True]

    soft_criteria = product_requirements.get("soft_criteria", [])
    default_weights = {criterion["field"]: float(criterion["weight"]) for criterion in soft_criteria}
    directions = {criterion["field"]: criterion["direction"] for criterion in soft_criteria}
    weights = _normalize_weights(default_weights, weights_override)

    criteria_values: dict[str, list[Any]] = {field: [] for field in default_weights}
    for supplier_result in eligible_suppliers:
        supplier = suppliers.get(supplier_result.supplier_id, {})
        for field in default_weights:
            criteria_values[field].append(supplier.get(field))

    rankings: list[RankedSupplier] = []
    for supplier_result in eligible_suppliers:
        supplier = suppliers.get(supplier_result.supplier_id, {})
        contributions: list[RankingContribution] = []
        score = 0.0
        for field, weight in weights.items():
            actual_value = supplier.get(field)
            normalized_value = _score_value(actual_value, criteria_values[field], directions[field])
            contribution = normalized_value * weight
            score += contribution
            contributions.append(
                RankingContribution(
                    field=field,
                    weight=weight,
                    direction=directions[field],
                    normalized_value=round(normalized_value, 4),
                    contribution=round(contribution, 4),
                    actual_value=actual_value,
                )
            )

        rankings.append(
            RankedSupplier(
                supplier_id=supplier_result.supplier_id,
                supplier_name=supplier.get("name"),
                score=round(score, 4),
                contributions=contributions,
            )
        )

    rankings.sort(key=lambda item: item.score, reverse=True)
    return weights, rankings
