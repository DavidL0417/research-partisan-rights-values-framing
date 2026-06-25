# Stance Codebook (PVD values audit) — v0.3

> **Status:** v0.3 (2026-06-24) — consolidates the pilot clarifications and adds two sharpenings from the
> gpt-5-nano dry-run (50% stance agreement → the endorse/neutral boundary was under-specified):
> **(1) an operational endorse/oppose-vs-neutral test (§4.0)** — evaluative signal required, else neutral; and
> **(2) a stricter exclude checklist (§4.4)** — proper names, actor-labels, homonyms, checked *first*.
> Prior milestones — **v0.2.3:** §7 plain-language value anchors + **ignore politics/pole/issue while coding**
> (§1 rule 6, §7). **v0.2.2:** "citation-to-attack" — value-talk in the opponent's mouth that
> the article rebuts → code the attributed paragraph on its own (voice=`attributed`); attacking the opponent's
> claim ≠ opposing the value; the rebuttal is a separate instance (§6h). **v0.2.1:** code the paragraph's *own*
> framing — a face-neutral passage is `neutral-reference`; never infer the article's thesis (rule of thumb:
> *"if you'd need to know who wrote it, it's neutral-reference"*; §1 rule 5, §3, §6g). **v0.2 redesign**
> (two axes + blind coding) was prompted by the pilot's very first instance: **stance (valence)** and **voice (attribution)** are now coded **separately**. v0.1 crammed them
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
5. **Code the paragraph's OWN framing; the article is context, not the verdict.** Anchor the call in the
   paragraph being coded. Use the full article only to (a) resolve what a reference/pronoun points to or
   (b) catch sarcasm that inverts the literal meaning — **not** to infer the article's overall thesis and
   override a face-neutral paragraph. A neutrally-worded passage is `neutral-reference` even if you suspect the
   wider article leans. **Rule of thumb: if you catch yourself thinking "I'd need to know who wrote this," the
   answer is `neutral-reference`.**
6. **Ignore politics while coding; flag ambiguity.** Don't think about whether the word leans left/right, the
   issue, or who published it — judge only whether the value is portrayed positively / negatively / neither
   (§7). Some sampled words are deliberately tricky (a value-word used *against* its value); genuinely
   ambiguous → **low-confidence** flag, never a forced guess.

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
   it sits inside a quote — see Axis 2.)* If the paragraph carries **no evaluative loading on its own**, it is
   `neutral-reference` — a real, common, informative answer (likely the plurality), not a failure to decide.
   When you genuinely can't tell even paragraph-intrinsically, use `neutral-reference` + **low confidence** + a note.
4. **Axis 2 — voice:** is the value-talk the article's own narration (`outlet's own framing`) or in reported
   speech — quotes, "X said," "critics argue," "according to" (`attributed to a quoted source`)?
5. Record **confidence** (§8) + a one-line **note** (especially for low-confidence / hard cases).

**Default when torn between neutral and endorse/oppose:** require clear evaluative loading for endorse/oppose;
otherwise `neutral-reference`.

---

## 4. Axis 1 — stance toward the value (in detail)

**§4.0 — The endorse/oppose-vs-neutral test (apply first).** Mark `endorse` or `oppose-critique` **only** when
the passage carries a clear *evaluative signal* toward the value — value-laden wording ("sacred," "draconian,"
"common-sense," "vital," "dangerous"), advocacy ("we must protect…"), or framing that plainly treats the value
as good/bad and that the text itself adopts. If the passage merely **reports, describes, or makes the value its
topic** — even with strong, vivid, or sympathetic-sounding words — without taking an evaluative position, it is
`neutral-reference`. *Reporting an action's mechanics ("the order **protects** providers") is `neutral`* — but a
**quoted source's clear position counts**: "critics argue the **restrictions** are unworkable" → `oppose-critique`
+ voice `attributed` (§6h). `neutral` is for genuinely position-less description.
**When torn between neutral and endorse/oppose → `neutral-reference`.**

| Passage | Code | Why |
|---|---|---|
| "we're in courts to **protect** everyone's rights" | endorse | advocacy the text stands behind |
| "the order would **protect** providers who offer care" | neutral | describes what the order does |
| "common-sense **restrictions protect** patients" | endorse | "common-sense" = evaluative |
| "the bill adds **restrictions** in three counties" | neutral | bare description |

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

### 4.4 exclude (false triggers — check this FIRST, before stance)
Before judging stance, ask: does the word even invoke the value here? `exclude` if it is:
- **Part of a proper name / official body:** "*Health* and Human *Services*," "Department of Homeland
  *Security*," "*Security* Council," "Equal *Protection* Clause," "Defense of *Marriage* Act."
- **A bare actor-label:** "a *conservative* group," "*conservative*-leaning firm," "*progressive* activists" —
  labels *who someone is*; does not invoke the value.
- **A homonym / idiom:** "*free* throw," "for *free*," "will *power*" vs "**power**."
- **Byline / caption / subscribe-boilerplate.**
→ `exclude` (voice = null); tallied separately as the dictionary's false-trigger rate.
**Occurrence-scoped:** exclude only when the *triggering occurrence* is itself a proper name / label / idiom —
**not** when such a name merely appears elsewhere in the article.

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

**(g) Paragraph-intrinsic — neutral is a real answer (the strawman trap).** Much news value-talk is neutral
description (a bill's text, a lawsuit's claims, a procedural recap). Coding it `neutral-reference` is correct
and expected — likely the plurality of labels. Do **not** try to divine whether a face-neutral paragraph is
secretly a strawman for the article's opposing thesis: that requires guessing the author, it's unreliable, and
it's not the construct. We measure whether *this passage* expresses a stance toward the value; "often it
doesn't" is itself a finding about PVD salience (salience ≠ stance, made concrete).

**(h) Value-talk in the opponent's mouth, then rebutted ("citation-to-attack").** When the value word sits in
an *attributed* claim the article goes on to dispute ("Democrats say X… but that's false"), code the attributed
paragraph **on its own**: voice = `attributed`; stance = the valence the value carries *within that claim*
(usually `endorse` or `neutral`). The rebuttal is a **separate paragraph = a separate instance** (voice =
outlet's own). Do **not** fold the rebuttal back to make the first paragraph `oppose-critique`: **attacking the
opponent's claim is not the same as opposing the value** — the outlet may share the value and dispute only the
facts (cf. §6a). The `attributed` flag is what records that this count is *not* the outlet's own endorsement,
so coding the passage `neutral`/`endorse` + `attributed` does not "hide" the outlet's hostility — voice carries it.

---

## 7. What each value looks like (use this for Axis 1)

The dictionary already told you **which value** (the tag on each item). Your only Axis-1 question:
**does this passage make that value look good (`endorse`), bad (`oppose-critique`), or neither
(`neutral-reference`)?** Don't second-guess the value, and **don't think about politics.**

| Value | In one line | `endorse` when the text… | `oppose-critique` when the text… |
|---|---|---|---|
| **universalism** | caring for / including / protecting **all** people & nature; equality, tolerance, rights-for-everyone | champions protecting/including everyone, equality, tolerance | mocks or argues against universal rights / equality / "globalism" |
| **benevolence** | caring for your own people — family, helping, kindness, loyalty | portrays family / caring / helping / loyalty as good | attacks caring / family / help (rare) |
| **security** | safety, order, stability, protection from threat or harm | treats safety / security / stability as good or urgently needed | dismisses safety or threat concerns as overblown / fearmongering |
| **tradition** | respect for established custom, religion, heritage | upholds religious / traditional custom as good or sacred | criticizes tradition / religion as backward or oppressive |
| **conformity** | following rules / norms / limits; restraint, order, restrictions | portrays rules / restrictions / order / compliance as needed or good | attacks rules / restrictions as overreach / authoritarian |

> ⚠️ **While coding, ignore politics, the issue, and the pole entirely.** Whether a word "leans left/right" is
> our *analysis afterward*, never a coding input (the at-risk/pole notes drive *sampling* only). If the word
> appears but the passage takes **no** for/against position on the value → `neutral-reference` (common, fine,
> probably your most frequent label). If it feels weird to even ask "is the value endorsed here?", that usually
> means the word is **incidental** — a passing referent, e.g. "…not to be confused with a same-sex *marriage*"
> → `neutral-reference`; or `exclude` if it isn't the value at all (a proper noun, a label like "*conservative*
> law firm").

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

**Emerging finding (from pilot coding):** a large share of value-talk is paragraph-intrinsically
*neutral/indeterminate* — PVD salience frequently carries **no clear stance**. Consider in v0.3 whether to
split `neutral-reference` into "confident-neutral" vs "indeterminate / can't-tell" (confidence already
partially captures this).

**Still open:**
1. **In the final salience-correction, how do `attributed` instances count** toward an outlet's value profile —
   full weight, discounted, or separated? (Analysis decision, deferred with all interpretation.)
2. **Mixed valence** (§6e) — keep dominant + flag, or add a 5th `mixed` option?
3. **neutral ↔ endorse/oppose threshold** (§3 step 3) — how much framing loading is enough? Calibrate on pilot.
4. **`exclude` granularity** — break the false-trigger rate out by type (proper-noun / homonym / boilerplate)?
5. **Replace illustrative examples with real pilot paragraphs** — they also seed the LLM few-shot prompt.

*v0.2 splits stance and voice, blinds coding to the outlet, and retires the own-side/other-side problem — the
direct product of the pilot's first instance. Revised again pilot-first before the gold set is coded.*
