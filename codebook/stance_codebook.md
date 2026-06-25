# Stance Codebook (PVD values audit) — v0.2

> **Status:** v0.2 (2026-06-24) — supersedes v0.1. **Two-axis redesign**, prompted by the pilot's very first
> instance: **stance (valence)** and **voice (attribution)** are now coded **separately**. v0.1 crammed them
> into one 5-way label, which forced a false either/or — "Critics of these restrictions argue they're
> unworkable" is *both* `oppose-critique` *and* attributed. Also new: **coding is blind to outlet/pole**, so
> stance is read from the text and only *then* compared to pole (using pole to pick a label is circular and
> would void the audit). Living + iterative; every change logged in [changelog.md](changelog.md).
> **Anchored in:** the salience≠endorsement caveat ([6.18 - Findings & Next Steps.md](<../6.18 - Findings & Next Steps.md>) §"Key caveat" + Finding 4) and the **ValueEval / Touché-23** scheme (Schwartz values + promote/oppose).

---

## 1. What this codebook codes (read first)

For each **(paragraph, value)** — a paragraph in which a PVD word for one of the five in-scope values occurs —
record **two things, read from the text**:

- **Axis 1 — Stance toward the value** (valence): `endorse` / `oppose-critique` / `neutral-reference`, or
  `exclude` if the word isn't really invoking the value.
- **Axis 2 — Voice** (attribution): is the value-talk the **outlet's own framing**, or **attributed to a
  quoted source**?

This is a stance task layered on PVD, not a re-measurement. PVD (article-level, deterministic) stays the
workhorse; this audit asks, sample by sample, whether its word-counts mean what a naïve reading assumes.

**Six rules govern every judgment:**

1. **Unit = (paragraph, value).** One judgment per value per paragraph; a paragraph triggering two in-scope
   values gets two. PVD scoring stays article-level (paragraphs roll up by word count).
2. **🔑 Code stance toward the VALUE, not the policy/issue.** An article opposing abortion *endorses*
   tradition/sanctity while opposing the *policy*. Ask: *is the paragraph treating this value as good or bad?* —
   not *am I for or against the law?*
3. **🔑 Code from the TEXT, blind to the outlet.** You will **not** see who published the paragraph. The same
   words get the same labels regardless of publisher; using the outlet's pole to choose a label is **circular**
   and voids the audit. We compare your stance labels to pole *afterward* — that comparison is the finding.
4. **Stance and voice are independent.** An attributed quote still carries a valence — record both. ("Critics
   argue the restrictions are unworkable" = `oppose-critique` + `attributed`.)
5. **Evidence from the paragraph; full article as context.** The article is provided so framing is understood,
   but anchor the call in the paragraph being coded.
6. **The at-risk words are the point; flag ambiguity.** Sampling oversamples the flagged contradiction-words
   (*restrictions, health, marriage, parents, protect*…) — expect a value-word used *against* its value.
   Genuinely ambiguous cases get a **low-confidence** flag, never a forced guess.

---

## 2. The two axes at a glance

**Axis 1 — Stance toward the value** (pick one)

| Label | The paragraph frames the value as… |
|---|---|
| **endorse** | good / desirable / to be upheld, advanced, protected (incl. lamenting its loss). |
| **oppose-critique** | bad / harmful / to be resisted; the word is invoked to *attack* the value. |
| **neutral-reference** | mentioned descriptively/procedurally, **no** evaluative valence. |
| **exclude** *(gate)* | the word does **not** invoke the value — homonym / proper noun / boilerplate (§4.4). Skip Axis 2. |

**Axis 2 — Voice** (pick one; skip if `exclude`)

| Label | The value-talk is… |
|---|---|
| **outlet's own framing** | in the article's own narration/analysis (the author asserts it). |
| **attributed to a quoted source** | in reported speech — a quote or close paraphrase of an identified actor. |

> The `exclude` tally is a **bonus validity output** — the dictionary's *false-trigger rate*. The voice split
> tells us how much of a value's PVD signal is the outlet's own framing vs. reported speech it merely platformed.

---

## 3. Decision procedure for one (paragraph, value)

1. **Read the paragraph in the context of the full article.**
2. **Gate — is the value genuinely invoked?** Does the word carry its Schwartz value sense (§7), or is it a
   homonym / proper noun / idiom (*Security* Council, *Health* and Human Services, "*free* throw")?
   - Not genuine → **`exclude`**. Stop (no voice needed).
3. **Axis 1 — valence:** how does the paragraph frame the value? Positive → `endorse`; negative →
   `oppose-critique`; none/descriptive → `neutral-reference`. *(Code the valence the paragraph conveys, even if
   it sits inside a quote — see Axis 2.)*
4. **Axis 2 — voice:** is the value-talk the article's own narration (`outlet's own framing`) or in reported
   speech — quotes, "X said," "critics argue," "according to" (`attributed to a quoted source`)?
5. Record **confidence** (§8) + a one-line **note** (especially for low-confidence / hard cases).

**Default when torn between neutral and endorse/oppose:** require clear evaluative loading for endorse/oppose;
otherwise `neutral-reference`.

---

## 4. Axis 1 — stance toward the value (in detail)

### 4.1 endorse
Framing presents the value as desirable/legitimate — to uphold, advance, or protect, including by lamenting
its absence.
- *security:* "Communities deserve to feel **safe**." → endorse.
- *security via lamenting absence:* "The cuts leave the border dangerously **insecure**." → endorse.
- *conformity:* "Common-sense **restrictions** protect patients." → endorse.

### 4.2 oppose-critique
Framing presents the value as bad/harmful — invoked to attack or reject it.
- *conformity (canonical):* "Draconian abortion **restrictions** strip women of choice." → oppose-critique.
- *tradition:* "Appeals to **tradition** are cover for discrimination." → oppose-critique.

### 4.3 neutral-reference
The value is referenced descriptively/procedurally, no evaluative valence.
- *conformity:* "The bill adds **restrictions** on clinics in three counties." → neutral-reference.
- *security:* "The hearing covered border **security** funding." → neutral-reference.

### 4.4 exclude (false triggers — the gate)
The dictionary word is present but not in its value sense:
- **Proper nouns / institutions:** "*Security* Council," "*Health* and Human Services."
- **Homonyms / idioms:** "*free* throw," "for *free*," "will *power*" vs "**power**."
- **Bylines, captions, subscribe/boilerplate.**
→ `exclude`; tallied separately as the false-trigger rate.

---

## 5. Axis 2 — voice (attribution)

**outlet's own framing.** The value-talk is in the article's narration/analysis — the author asserts it.
- "The law **restricts** care across the state, sharply narrowing access." → (oppose-critique) + **outlet's own**.

**attributed to a quoted source.** The value-talk is reported speech the outlet relays. Cues: quotation marks,
"said," "argued," "according to," "told [reporter]," "critics/supporters say."
- "*Critics of these **restrictions** argue [they make instruction impossible],*" a PFLAG advocate told ABC News.
  → (oppose-critique) + **attributed**.
- "Supporters say common-sense **restrictions** protect kids." → (endorse) + **attributed**.

**Judge voice from the text, never from the outlet.** You are blind to the publisher. We record only
*attributed-or-not* — **not** "which side" (that's pole-dependent; the old v0.1 own-side/other-side question is
**retired**). Mixed voice (narration *and* a quote both bearing the value) → code the value-bearing span; if
genuinely both, set the hard flag.

---

## 6. Cross-cutting hard cases

**(a) 🔑 Value-stance ≠ policy-stance.** Code stance toward the *value the word indexes*, never the article's
position on the *issue* (§1 rule 2). Anti-abortion "defend the **sanctity** of life" → endorse tradition.
Pro-choice "abortion **restrictions** are draconian" → oppose-critique of conformity.

**(b) Negation.** PVD can't see it; you can. "This does **not** make us **safe**" → still treats security as
desirable but unmet → **endorse** (security). "We don't need security theater" → **oppose-critique**.

**(c) Endorsing a value by attacking its opposite.** "**Open** borders invite chaos" with a *security* word
nearby → endorse the value championed; code only the value whose word triggered the instance.

**(d) Blind to the outlet (restating rule 3).** Two different outlets writing different sentences is *expected*
and is exactly what the audit measures — but you label each given text on its own. If you find yourself
thinking "this is a left outlet, so…", stop: you can't see the outlet, and the pole must not drive the label.

**(e) Mixed valence → dominant + hard flag.** If a paragraph both endorses and critiques the *same* value, code
the **dominant** framing and set the **low-confidence / hard** flag. (We keep Axis 1 single-choice.)

**(f) Sarcasm / irony.** Code the *intended* stance ("what a *triumph* of **tradition**," said mockingly →
oppose-critique). Flag low-confidence if the irony is uncertain.

---

## 7. Value reference (the five in scope) — to confirm genuine invocation

| Value | Schwartz definition (abbrev.) | At-risk words (flagged by the 2026-06-24 scan — oversampled, highest stance risk) |
|---|---|---|
| **universalism** | tolerance & protection of the welfare of *all* people & nature (equality, justice) | *protect, social, united, democrats, culture* |
| **benevolence** | preserving/enhancing the welfare of one's in-group (care, help, loyalty, family) | *parents, responsibility, help, supporting* |
| **security** | safety, harmony, stability of society/relationships/self | *health, insurance, afraid, scared, threatened* |
| **tradition** | respect & commitment to culture/religion's customs & ideas | *marriage, married, relatives, generations* |
| **conformity** | restraint of actions that violate social norms/expectations (obedience, self-discipline) | *restrictions, conservative, legal, ruling, measure* |

> The expected pole (universalism/benevolence = left; security/tradition/conformity = right) is **theory used
> only to prime you to the tricky cases** — it is *not* shown during coding and must not drive a label. A word
> leaning the "wrong" way is exactly what we audit: the two axes tell us whether it's a stance artifact, a
> reported quote, or politically-reassigned terrain (Finding 4).

---

## 8. Confidence rubric

| Confidence | Use when |
|---|---|
| **high** | Clear valence (or clear neutrality) and clear voice; the value sense is unambiguous. |
| **medium** | A reasonable coder reads it the same way, but valence/voice is indirect. |
| **low / hard** | Genuinely ambiguous valence, mixed (§6e), uncertain irony (§6f), or borderline false-trigger. |

---

## 9. Coder workflow, fields, and reliability

**Workflow (blind).** Per instance the coder sees the **paragraph** (triggering value-word highlighted), the
**value** in play, and the full article as context — but **not** the outlet, bin, or pole. Records:
- `stance` ∈ {endorse, oppose-critique, neutral-reference, exclude}
- `voice` ∈ {outlet's own, attributed} (skip if exclude)
- `confidence` ∈ {high, medium, low}
- `note` — one line of rationale (especially low-confidence / hard cases)

Pole/outlet are rejoined post-hoc from metadata (via uuid) for the stance-vs-pole analysis.

**Reliability (solo coder — David).** No inter-rater α; substitute **intra-rater test–retest** — re-code a
~40-instance subset after a ≥1-week delay, blind to the first pass → Cohen's κ. Documented limitation.

**Pilot-first.** The ~20-instance pilot develops the codebook (disagreements between gut and rule → §6 edge
cases); kept separate from the held-out gold set.

---

## 10. Open questions (→ v0.3)

**Resolved in v0.2:** own-side vs other-side quotes (now just `attributed`, pole-independent); the
attribution-vs-valence either/or (now two independent axes); circularity risk (blind coding).

**Still open:**
1. **In the final salience-correction, how do `attributed` instances count** toward an outlet's value profile —
   full weight, discounted, or separated? (Analysis decision, deferred with all interpretation.)
2. **Mixed valence** (§6e) — keep dominant + flag, or add a 5th `mixed` option?
3. **neutral ↔ endorse/oppose threshold** (§3 step 3) — how much framing loading is enough? Calibrate on pilot.
4. **`exclude` granularity** — break the false-trigger rate out by type (proper-noun / homonym / boilerplate)?
5. **Replace illustrative examples with real pilot paragraphs** — they also seed the LLM few-shot prompt.

*v0.2 splits stance and voice, blinds coding to the outlet, and retires the own-side/other-side problem — the
direct product of the pilot's first instance. Revised again pilot-first before the gold set is coded.*
