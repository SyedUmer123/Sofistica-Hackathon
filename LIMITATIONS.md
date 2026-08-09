# Limitations

**User:** sourcing / procurement / manufacturing ops needing a shortlist from a fixed evidence pack.

**Assumptions**
- Pack is the only scored evidence base.
- Empty certs → missing (not fail); source conflicts → `eligible = null`.
- LLM never decides eligibility or ranking.

**Limits**
- No live capacity, price, or cert verification.
- Not legal/compliance advice.
- Track 1 only (no landed-cost or risk planning).

**Human approval required (UI disabled)**
- Approve supplier, contact supplier, RFQ, place order.
- Resolve conflicts (SUP012) or missing data (SUP011).
