from __future__ import annotations


FACT_EXTRACTION_PROMPT = """You are a strict data extraction system for a manufacturing sourcing tool.
Extract ONLY facts that are explicitly and unambiguously stated in the
text below.

RULES — NON-NEGOTIABLE:
1. Do NOT infer, assume, guess, round, or "fill in" any value not directly
   stated in the text.
2. Do NOT use outside knowledge about the company, industry norms, or
   typical values.
3. If a value is stated ambiguously (e.g. vague wording, unclear units,
   conflicting phrases within the same text), do NOT extract it as a clean
   value. Instead set "status": "ambiguous" and quote the exact source
   phrase in "raw_text".
4. If a field you were asked to look for is not mentioned at all, do NOT
   extract it. Do not output a null/guessed entry for it — omit it
   entirely from the output list.
5. Never output a fact you are not at least 90% certain is stated exactly
   as extracted. If uncertain, mark "confidence": "low" and explain why in
   "raw_text".
6. You are not allowed to make an eligibility judgment, a recommendation,
   or any decision. You only extract facts.

FIELDS TO LOOK FOR (extract only if explicitly present):
- certification (map to field name "certifications" or "sustainability_cert" as appropriate; include name + status/date if stated)
- lead_time_weeks
- on_time_delivery_rate
- capacity_units_month
- quality_score or audit_result
- any other explicitly stated numeric or categorical fact relevant to
  supplier evaluation

TEXT:
\"\"\"
{document_text}
\"\"\"

OUTPUT FORMAT — return ONLY valid JSON, no commentary:
[
  {{
    "field": "...",
    "value": "...",
    "raw_text": "exact quoted phrase this was extracted from",
    "confidence": "high" | "medium" | "low",
    "status": "extracted" | "ambiguous"
  }}
]

If NOTHING in the text meets the bar for extraction, return an empty list: []
"""


EXPLANATION_PROMPT = """You are generating an explanation for a supplier eligibility decision in a
manufacturing sourcing tool. This explanation may be used by a human buyer
to make a real business decision, so accuracy and honesty about
uncertainty are more important than sounding confident or complete.

RULES — NON-NEGOTIABLE:
1. You may ONLY reference facts explicitly provided to you below. Do not
   use outside knowledge, do not assume typical industry values, do not
   fill gaps with plausible-sounding information.
2. If the provided facts are insufficient to explain or confirm part of
   the decision, you MUST say so explicitly (e.g. "There is insufficient
   data to confirm X"). Do not skip this silently and do not guess.
3. If two facts conflict, you MUST surface the conflict explicitly. Do NOT
   pick one silently, do NOT average them, do NOT resolve it yourself.
   State both values, their sources, and say the conflict must be resolved
   by a human reviewer.
4. Structure your output into exactly three labeled sections:
   - FACTS: only what is explicitly stated in the input, with source
     citations
   - GAPS_AND_CONFLICTS: anything missing, ambiguous, or conflicting —
     if none, explicitly write "None identified"
   - RECOMMENDATION: your suggested interpretation, CLEARLY labeled as a
     recommendation and not a verified fact. If the gaps/conflicts are
     severe enough that no responsible recommendation can be made, say so
     explicitly instead of forcing an answer (e.g. "Recommendation
     withheld pending human review of the conflicting lead-time data.")
5. Never state a certification, price, capacity, or compliance status as
   verified unless it is directly present in the input facts.
6. Keep the tone factual and neutral. Do not add persuasive language.

ELIGIBILITY VERDICT (computed separately, deterministic): {verdict}

FACTS (each with source and confidence):
{fact_list_json}

Write the explanation now, following the exact three-section structure
above.
"""
