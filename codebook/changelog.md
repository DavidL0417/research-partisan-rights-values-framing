# Codebook Changelog

Every version of the rights and affected-party codebooks + prompts, with the reason for each change.
Newest first. (Required by the methodology: codebook + prompts are versioned — master plan §5/§7.)

---

## rights_codebook.md — v0.1 · 2026-06-14

**First draft.** Stands up all four CIRIGHTS families as a *framing/invocation* coding instrument
(not the CIRIGHTS state-respect task), per Week 1 T7.

**Built from:**
- CIRIGHTS Data Project Scoring Manual v2.8 (Mark, Cingranelli & Filippov 2023) — the four families
  and their 28 sub-rights (5 physical integrity / 10 empowerment / 9 worker / 4 justice), used to
  define each family's scope.
- SURG proposal Appendix B (same taxonomy) + intro/methodology worked examples.
- Current methodology rules: paragraph = unit, multi-label, evidence-from-paragraph, explicit +
  implicit logic, confidence.

**Contents:** what-we-code framing; labels-at-a-glance table; per-paragraph decision procedure;
the four families each with definition + inclusion (sub-rights as cues) + exclusion (sibling-family
boundaries) + ≥1 implicit worked example + boundary notes; cross-cutting boundary section; confidence
rubric; open questions.

**Key decisions / findings recorded:**
- Framed explicitly as *rights invocation in text*, distinct from CIRIGHTS government-respect scoring.
- 🚩 **Reproductive rights and LGBTQ rights have no native CIRIGHTS sub-right.** Provisional v0.1
  routing rules written (empowerment women's-rights / empowerment civil-liberties, else `other`), but
  this is flagged for Nisbet — both issues will generate a substantively important `other` bucket.
- Political-imprisonment (physical integrity) vs. fair-trial (justice) split codified as "why vs. how."
- Worker "discrimination" scoped to the workplace only.

**Open for v0.2:** reproductive/LGBTQ routing (Nisbet); whether `other` gets a fixed sub-type set;
add real pilot paragraphs as per-family examples once T6 exists (seeds the gold standard + few-shot).

---

<!-- Template for future entries:
## <file> — v<X.Y> · <YYYY-MM-DD>
**What changed:** ...
**Why (triage cause: codebook design / prompt / ambiguity / context):** ...
**Evidence (metrics before/after, or the disagreement that prompted it):** ...
-->
