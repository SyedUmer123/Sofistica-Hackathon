# Manufacturing Copilot

Track 1 — Supplier shortlisting for the AI Manufacturing Decision Copilot hackathon.

Deterministic eligibility + ranking from the challenge pack. Optional LLM explanations (Gemini → Groq → rules fallback). Decision support only — no supplier contact, RFQ, or orders.

## Setup

### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and add keys if you want LLM explanations:

```
GEMINI_API_KEY=
GROQ_API_KEY=
LLM_PROVIDER=gemini
LLM_FALLBACK_PROVIDER=groq
```

Keys are optional. Eligibility, ranking, and evaluation work without them.

```bash
uvicorn main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) (backend must be on port 8000).

## Evaluate

```bash
cd backend
source .venv/bin/activate
python eval.py
```

Report: `backend/output/evaluation_report.json`  
Or: `GET http://localhost:8000/evaluate`

## Demo cases

| Case | Supplier |
|------|----------|
| Success | SUP001 |
| Conflict | SUP012 |
| Missing data | SUP011 |
| Hard fail | SUP005 |

## Docs

- [`ARCHITECTURE.md`](ARCHITECTURE.md) — pipeline
- [`DATA_MANIFEST.md`](DATA_MANIFEST.md) — challenge pack files
- [`LIMITATIONS.md`](LIMITATIONS.md) — user, assumptions, human approval
- [`EVALUATION.md`](EVALUATION.md) — metrics vs reference
