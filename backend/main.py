from __future__ import annotations

from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from eval import run_evaluation, write_evaluation_report
from src.data_utils import load_product_requirements, load_suppliers
from src.eligibility_engine import run_eligibility
from src.fact_store import build_fact_store
from src.llm_explain import generate_explanation
from src.models import (
    EligibilityResponse,
    EvaluationResponse,
    ExplanationResponse,
    FactsResponse,
    RankingRequest,
    RankingResponse,
    SensitivityRequest,
    SensitivityResponse,
)
from src.ranking_engine import run_ranking


app = FastAPI(title="AI Manufacturing Decision Copilot")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "supplier_count": len(load_suppliers())}


@app.get("/suppliers")
def suppliers() -> list[dict[str, Any]]:
    return load_suppliers()


@app.get("/requirements")
def requirements() -> dict[str, Any]:
    return load_product_requirements()


@app.post("/eligibility", response_model=EligibilityResponse)
def eligibility() -> EligibilityResponse:
    return EligibilityResponse(results=run_eligibility())


@app.post("/rank", response_model=RankingResponse)
def rank(payload: Optional[RankingRequest] = None) -> RankingResponse:
    payload = payload or RankingRequest()
    weights_used, rankings = run_ranking(payload.weights)
    return RankingResponse(weights_used=weights_used, rankings=rankings)


@app.post("/sensitivity", response_model=SensitivityResponse)
def sensitivity(payload: Optional[SensitivityRequest] = None) -> SensitivityResponse:
    payload = payload or SensitivityRequest()
    product_requirements = load_product_requirements()
    default_weights = {item["field"]: float(item["weight"]) for item in product_requirements.get("soft_criteria", [])}

    scenario_weights = {
        "balanced": default_weights,
        "price_priority": {"unit_price_usd": 0.6, "quality_score": 0.15, "lead_time_weeks": 0.15, "on_time_delivery_rate": 0.10},
        "speed_priority": {"unit_price_usd": 0.20, "quality_score": 0.10, "lead_time_weeks": 0.60, "on_time_delivery_rate": 0.10},
        "quality_priority": {"unit_price_usd": 0.15, "quality_score": 0.55, "lead_time_weeks": 0.15, "on_time_delivery_rate": 0.15},
    }
    if payload.custom_weights:
        scenario_weights["custom"] = payload.custom_weights

    scenarios = []
    for name, weights in scenario_weights.items():
        normalized_weights, rankings = run_ranking(weights)
        scenarios.append({"name": name, "weights": normalized_weights, "rankings": rankings})

    return SensitivityResponse(scenarios=scenarios)


@app.get("/facts", response_model=FactsResponse)
def facts(
    supplier_id: Optional[str] = Query(default=None),
    use_llm: bool = Query(default=True),
) -> FactsResponse:
    fact_bundle = build_fact_store(supplier_id, use_llm=use_llm)
    return FactsResponse(**fact_bundle)


@app.post("/explain/{supplier_id}", response_model=ExplanationResponse)
def explain(
    supplier_id: str,
    use_llm_facts: bool = Query(default=False),
) -> ExplanationResponse:
    # Default False so explain stays fast/offline; LLM is used for prose, not re-extraction.
    fact_bundle = build_fact_store(supplier_id, use_llm=use_llm_facts)
    eligibility_results = {result.supplier_id: result for result in run_eligibility()}
    supplier_eligibility = eligibility_results.get(supplier_id)
    if not supplier_eligibility:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return generate_explanation(
        [fact.model_dump() for fact in fact_bundle["facts"]],
        supplier_eligibility.model_dump(),
    )


@app.get("/evaluate", response_model=EvaluationResponse)
def evaluate(include_explanations: bool = Query(default=False), persist: bool = Query(default=True)) -> EvaluationResponse:
    if persist:
        report = write_evaluation_report(include_explanations=include_explanations)
    else:
        report = run_evaluation(include_explanations=include_explanations)
    return EvaluationResponse(report=report)
