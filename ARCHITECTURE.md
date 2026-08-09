# Architecture

Eligibility and ranking are **deterministic**. The LLM only extracts facts / writes explanations — it never decides pass/fail.

```text
Challenge pack → Fact store (structured + docs, conflicts, missing)
                      ↓
              Eligibility (cited checks → true / false / null)
                      ↓
              Ranking (eligible == true only) → Sensitivity
                      ↓
              Explanation (Gemini → Groq → rules)
```

| Endpoint | Role |
|---|---|
| `POST /eligibility` | Mandatory screen |
| `POST /rank` | Rank eligible suppliers |
| `POST /sensitivity` | Weight scenarios |
| `GET /facts` | Facts, conflicts, missing |
| `POST /explain/{id}` | Grounded rationale |
| `GET /evaluate` | Metrics vs reference |
