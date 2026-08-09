from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class MandatoryRequirement(BaseModel):
    field: str
    operator: str
    value: Any
    description: str


class SoftCriterion(BaseModel):
    field: str
    weight: float
    direction: str


class ProductRequirements(BaseModel):
    product_id: str
    product_name: str
    version: Optional[str] = None
    effective_date: Optional[str] = None
    mandatory_requirements: list[MandatoryRequirement] = Field(default_factory=list)
    soft_criteria: list[SoftCriterion] = Field(default_factory=list)


class EligibilityCheck(BaseModel):
    field: str
    operator: str
    required_value: Any
    actual_value: Any = None
    status: str
    reason: str
    source_doc: Optional[str] = None
    source_ref: Optional[str] = None
    confidence: Optional[float] = None


class SupplierEligibilityResult(BaseModel):
    supplier_id: str
    supplier_name: Optional[str] = None
    eligible: Optional[bool] = None
    checks: list[EligibilityCheck] = Field(default_factory=list)


class EligibilityResponse(BaseModel):
    results: list[SupplierEligibilityResult]


class RankingContribution(BaseModel):
    field: str
    weight: float
    direction: str
    normalized_value: float
    contribution: float
    actual_value: Any = None


class RankedSupplier(BaseModel):
    supplier_id: str
    supplier_name: Optional[str] = None
    score: float
    contributions: list[RankingContribution] = Field(default_factory=list)


class RankingRequest(BaseModel):
    weights: dict[str, float] = Field(default_factory=dict)


class RankingResponse(BaseModel):
    weights_used: dict[str, float]
    rankings: list[RankedSupplier]


class SensitivityRequest(BaseModel):
    custom_weights: Optional[dict[str, float]] = None


class SensitivityScenario(BaseModel):
    name: str
    weights: dict[str, float]
    rankings: list[RankedSupplier]


class SensitivityResponse(BaseModel):
    scenarios: list[SensitivityScenario]


class FactRecord(BaseModel):
    fact_id: str
    entity_id: str
    field: str
    value: Any
    source_doc: str
    source_ref: str
    extraction_method: str
    confidence: float


class ConflictRecord(BaseModel):
    entity_id: str
    field: str
    values: list[Any]
    sources: list[str]
    description: str


class MissingRecord(BaseModel):
    entity_id: str
    fields: list[str]
    description: str


class FactsResponse(BaseModel):
    facts: list[FactRecord]
    conflicts: list[ConflictRecord]
    missing: list[MissingRecord]


class ExplanationSection(BaseModel):
    label: str
    items: list[str]


class ExplanationResponse(BaseModel):
    supplier_id: str
    supplier_name: Optional[str] = None
    text: str
    sections: list[ExplanationSection]
    generator: str = "rules_fallback"
    unsupported_claims: list[str] = Field(default_factory=list)
    unsupported_claim_count: int = 0
    fallback_reason: Optional[str] = None


class EvaluationResponse(BaseModel):
    report: dict[str, Any]
