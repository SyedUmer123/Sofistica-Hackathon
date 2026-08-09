# Evaluation

From `python eval.py` vs `reference_answers.json` (2026-08-09).

| Metric | Result |
|---|---|
| Eligibility match | 100% (12/12) |
| Ranking order | SUP001 → SUP004 → SUP003 → SUP002 (exact) |
| Citation coverage | 100% |
| SUP012 conflict / SUP011 missing | Detected |
| Baseline (price-only, no eligibility) | 0.0 agreement — system beats it |

Full report: `backend/output/evaluation_report.json`
