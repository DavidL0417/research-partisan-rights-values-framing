# Stance Codebook (PVD values audit) — v0.1

> **Status:** v0.1 SKELETON, first draft (2026-06-24). **Living + iterative** — to be refined *pilot-first*
> (code ~20 paragraphs → revise → finalize → gold set). Every change logged in [changelog.md](changelog.md).
> **Anchored in:** the salience≠endorsement caveat ([6.18 - Findings & Next Steps.md](<../6.18 - Findings & Next Steps.md>) §"Key caveat" + Finding 4) and the borrowed **ValueEval / Touché-23** annotation
> scheme (Schwartz values + *promote/oppose* polarity; Kiesel et al. 2023, Mirzakhmedova et al. 2024).
> **Purpose:** validate whether a PVD value-count reflects the article *endorsing* a value or merely
> *referencing/critiquing/quoting* it — the audit that converts the salience caveat into a measured finding.

---

## 1. What this codebook codes (read first)

For each **(paragraph, value)** instance — a paragraph in which a PVD word for one of the five in-scope
values occurs — we label the paragraph's **stance toward that value**: does the framing *uphold* the value,
*attack* it, *neutrally reference* it, or merely *report someone else* invoking it.

**This is a stance task layered on PVD, not a re-measurement of PVD.** PVD (article-level, deterministic)
stays the workhorse; this audit asks, sample by sample, whether its word-counts mean what a naïve reading
assumes. We are **not** re-scoring values — we are judging the *valence* of value-talk PVD already detected.

Five rules govern every label:

1. **Unit = (paragraph, value).** One judgment per value per paragraph. A paragraph that triggers **two**
   in-scope values (e.g. a *health*-word and a *restrictions*-word) gets **two** separate stance judgments.
   PVD scoring remains article-level; paragraph judgments roll back up (weighted by word count) for reconciliation.
2. **Code stance toward the VALUE, not the policy/issue.** This is the crux (§5a). An article opposing
   abortion *endorses* the value **tradition/sanctity** while opposing the *policy*. We code the value.
3. **Evidence from the paragraph; full article as context.** The article is provided so framing is
   understood, but the stance must be anchored in the paragraph being coded (record a short quoted span).
4. **The at-risk words are the point.** Sampling oversamples the flagged contradiction-words
   (*restrictions, conservative, health, marriage, parents, protect*…); these are where stance most often
   diverges from salience. Expect them — don't be surprised when a value-word is used to attack the value.
5. **Confidence / ambiguity flag.** Genuinely ambiguous cases get a **low-confidence** flag, never a forced
   guess. Low-confidence cases are the raw material of the v0.2 revision.

---

## 2. Labels at a glance

Assign **exactly one** stance per (paragraph, value), plus the `exclude` gate and a confidence flag.

| Label | The paragraph's framing… |
|---|---|
| **endorse** | presents the value positively — as good, desirable, to be upheld/advanced/protected (in the outlet's own voice or via a sympathetically-presented actor). |
| **oppose-critique** | presents the value negatively — as bad, harmful, to be resisted/rejected; the value-word is invoked to *attack* the value. |
| **neutral-reference** | mentions the value descriptively/procedurally with **no** evaluative valence (factual reporting, a name, a date, a neutral descriptor). |
| **quoting-other-side** | the value-talk is **attributed** to an external actor the outlet is *reporting* (not asserting in its own voice) — the word counts toward PVD but is not the outlet's framing (§5d). |
| **exclude** (gate, not a stance) | the PVD word is present but **does not actually invoke the value** — homonym, proper noun, idiom (§5e). Dropped from the stance set; tallied separately as the dictionary's *false-trigger rate*. |

> The `exclude` tally is a **bonus validity output**: it measures how often a PVD count is a homonym/
> proper-noun artifact rather than genuine value-talk — a second check on the dictionary alongside the stance split.

---

## 3. Decision procedure for one (paragraph, value)

1. **Read the paragraph in the context of the full article.**
2. **Gate — is the value genuinely invoked?** Does the triggering word actually carry its Schwartz value
   sense (§6), or is it a homonym / proper noun / idiom (*Security* Council, *Health* and Human Services,
   "*free* throw")?
   - Not genuine → **`exclude`**. Stop.
3. **Whose voice?** Is the value-talk **attributed** to an external actor the outlet is reporting (direct
   quote or close paraphrase), rather than the outlet's own framing?
   - Yes, and not adopted as the outlet's own → **`quoting-other-side`** (see §5d tie-breaker for own-side quotes).
4. **What valence does the framing give the value?**
   - Positive (upheld, defended, treated as good) → **`endorse`**.
   - Negative (attacked, criticized, treated as harmful) → **`oppose-critique`**.
   - None (descriptive/procedural, no evaluation) → **`neutral-reference`**.
5. Record the **evidence span** (short quote) + **confidence** (§7).

**Default when torn between neutral and endorse/oppose:** require clear evaluative loading (word choice,
sympathetic/unsympathetic sourcing, framing) for endorse/oppose; otherwise **neutral-reference**.

---

## 4. The four stance labels in detail

### 4.1 endorse
**Definition.** The framing presents the value as desirable/legitimate — something to uphold, advance, or
protect — whether stated directly or by lamenting its absence.
**Includes:** advocacy for the value; sympathetic sourcing; presenting the value's loss as a problem.
**Excludes:** merely *mentioning* the value (→ neutral); endorsing the *policy* while the value-word is
attacked (code the value, §5a).
**Examples:**
- *security:* "Communities deserve to feel **safe** in their homes." → endorse (security).
- *security via lamenting absence:* "The cuts leave the border dangerously **insecure**." → endorse (security).
- *conformity:* "Common-sense **restrictions** protect patients and the unborn." → endorse (conformity).

### 4.2 oppose-critique
**Definition.** The framing presents the value as bad/harmful — invoked in order to attack or reject it.
**Includes:** criticizing the value; framing it as a threat, overreach, or pretext.
**Examples:**
- *conformity (the canonical case):* "Draconian abortion **restrictions** strip women of basic choice." →
  oppose-critique (conformity) — the left foregrounds a conformity word to *attack* it.
- *tradition:* "Appeals to **tradition** are just cover for discrimination." → oppose-critique (tradition).
- *security:* "The so-called **security** crackdown is fearmongering." → oppose-critique (security).

### 4.3 neutral-reference
**Definition.** The value is referenced descriptively/procedurally with no evaluative valence.
**Includes:** straight reporting of facts/processes; the value as a topic label; balanced attribution with
no adopted stance.
**Examples:**
- *conformity:* "The bill adds **restrictions** on clinics in three counties." → neutral-reference (if the
  paragraph carries no evaluative loading).
- *security:* "The hearing covered border **security** funding levels." → neutral-reference.

### 4.4 quoting-other-side
**Definition.** The value-word appears in material **attributed** to an actor whose position the outlet is
*reporting* rather than asserting — typically the ideological other side or a named source — so the PVD
count reflects the *source's* value-talk, not the outlet's framing.
**Includes:** direct quotes and close paraphrases the outlet does not adopt as its own.
**Examples:**
- A left-leaning outlet: *"Republicans said the measure was needed for border **security**."* →
  quoting-other-side (security) — the *security* count belongs to the quoted opponent, not the outlet.
**Tie-breaker (→ §5d):** if the outlet quotes its **own** side approvingly (framing amplification), code the
value-stance the quote carries (endorse/oppose), not quoting-other-side. *Genuinely ambiguous — flag for pilot.*

---

## 5. Cross-cutting hard cases (the recurring disagreement sources)

**(a) 🔑 Value-stance ≠ policy-stance (the most important rule).** Code stance toward the *value the word
indexes*, never the article's position on the *issue*. An anti-abortion piece that says "we must defend the
**sanctity** of life" *endorses* tradition/sanctity (even as it opposes the abortion policy). A pro-choice
piece attacking "abortion **restrictions**" *opposes* conformity (even as it supports abortion access).
Keep asking: *is the paragraph treating this value as good or bad?* — not *is the paragraph for or against the law?*

**(b) Negation.** PVD can't see negation; you can. "This does **not** make us **safe**" → the framing still
treats security as desirable but unmet → **endorse** (security). "We don't need more security theater" →
**oppose-critique**. Read the actual stance, not the surface word.

**(c) Endorsing a value by attacking its opposite.** When a value-word is present and the paragraph champions
it by attacking the alternative ("**open** borders invite chaos" with a *security* word nearby) → endorse the
value that is championed. Code only the value whose word actually triggered the instance.

**(d) Attribution nuance.** Pure reported speech the outlet stays neutral on → quoting-other-side. Outlet
adopts/endorses the quoted claim in its own framing → endorse/oppose by the value-stance. Own-side approving
quotes are the gray zone (§4.4 tie-breaker) — **open question for the pilot.**

**(e) False triggers → `exclude`.** The dictionary word is present but not in its value sense:
- **Proper nouns / institutions:** "*Security* Council," "*Health* and Human Services," "Daily *Caller*."
- **Homonyms / idioms:** "*free* throw," "for *free*," "*just* now," "*will* power" vs "**power**."
- **Bylines, captions, subscribe/boilerplate.**
These are PVD false positives → `exclude`; tally separately (the false-trigger rate, §2).

**(f) Mixed valence → dominant + hard flag.** If a paragraph both endorses and critiques the *same* value,
code the **dominant** framing and set the **low-confidence / hard** flag. (We keep the four labels single;
"mixed" is captured by the flag, revisited in the pilot if it proves common.)

**(g) Sarcasm / irony.** Code the *intended* stance, not the literal one ("what a *triumph* of **tradition**"
said mockingly → oppose-critique). Flag low-confidence if the irony is uncertain.

---

## 6. Value reference (the five in scope) — to confirm genuine invocation

For each value: Schwartz definition · typical PVD trigger cues · expected ideological pole · **at-risk words**
(flagged by the 2026-06-24 scan as leaning *against* the value's expected pole — oversampled, highest stance risk).

| Value | Schwartz definition (abbrev.) | Expected pole | At-risk words (lean the "wrong" way) |
|---|---|---|---|
| **universalism** | understanding, tolerance, protection of the welfare of *all* people & nature (equality, justice) | **L** | *protect, social, united, democrats, culture* (→ R) |
| **benevolence** | preserving/enhancing the welfare of one's in-group (care, help, loyalty, family) | **L** | *parents, responsibility, help, supporting* (→ R) |
| **security** | safety, harmony, stability of society/relationships/self | **R** | *health, insurance, afraid, scared, threatened* (→ L) |
| **tradition** | respect & commitment to culture/religion's customs & ideas | **R** | *marriage, married, relatives, generations* (→ L) |
| **conformity** | restraint of actions that violate social norms/expectations (obedience, self-discipline) | **R** | *restrictions, conservative, legal, ruling, measure* (→ L) |

> The expected pole is **theory**, used only to prime the coder to the tricky cases. A word leaning the
> "wrong" way is exactly what we audit — it is either **(A)** a stance artifact (oppose-critique / quoting)
> or **(B)** politically reassigned terrain (Finding 4); the stance label tells us which.

---

## 7. Confidence / ambiguity rubric

| Confidence | Use when |
|---|---|
| **high** | Clear evaluative framing (or clear neutrality / clear attribution); the value sense is unambiguous. |
| **medium** | A reasonable coder would read it the same way, but the valence/attribution is indirect. |
| **low / hard** | Genuinely ambiguous valence, mixed (§5f), uncertain irony (§5g), or borderline false-trigger. Prefer a low-confidence label over a forced guess. |

---

## 8. Coder workflow, fields recorded, and reliability

**Workflow.** Per sampled instance the coder sees the **paragraph** (triggering value-word highlighted) with
the **full article** available as context, then records:
- `stance` ∈ {endorse, oppose-critique, neutral-reference, quoting-other-side, exclude}
- `confidence` ∈ {high, medium, low}
- `evidence_span` — short quote anchoring the call
- `note` — one line of rationale (especially for low-confidence / hard cases)

**Reliability (solo coder — David).** No inter-rater α available. Substitute **intra-rater test–retest:**
re-code a ~40-instance subset after a ≥1-week delay, blind to the first pass → Cohen's κ as the consistency
estimate. Documented limitation; the LLM is then validated against the (single-coder) gold labels.

**Pilot-first development.** v0.1 is a skeleton. The pilot (~20 hand-curated paragraphs, deliberately heavy
on the at-risk words and boundary cases) is coded *to develop* the codebook; disagreements between gut and
rule become §5 edge-cases. The pilot set is kept **separate** from the held-out gold set to avoid overfitting.

---

## 9. Open questions for the pilot / Nisbet (→ v0.2)

1. **Own-side approving quotes** (§4.4 / §5d) — quoting-other-side, or endorse/oppose by value-stance? The
   single most likely source of inconsistency; resolve with real pilot examples.
2. **"Mixed" valence** (§5f) — does the dominant-stance + flag rule hold, or is a 5th `mixed` label warranted?
3. **neutral vs endorse/oppose threshold** (§3 step 4) — how much framing loading is enough? Calibrate on pilot.
4. **`exclude` granularity** — is the false-trigger rate worth breaking out by type (proper-noun / homonym /
   boilerplate) for the dictionary-validity write-up?
5. **Whether to add real pilot paragraphs as the per-label worked examples** (replacing the illustrative ones
   here) — yes, once the pilot is coded; they also seed the LLM prompt's few-shot examples.

*v0.1 stands up all four stance labels + the exclude gate with definition + includes/excludes + examples +
the value reference + hard-case rules, per the locked design ([6.18](<../6.18 - Findings & Next Steps.md>) §Next
steps). It will be revised pilot-first before the gold set is coded.*
