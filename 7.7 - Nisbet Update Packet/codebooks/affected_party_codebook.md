# Affected-Party Codebook — v0.2 (DRAFT)

> **Status:** v0.2 DRAFT, 2026-07-05 (late). **Living + iterative** — developed against test coding and revised
> codebook-first, exactly like the rights codebook. Every change is logged in [changelog.md](changelog.md).
> The **6-label core** (Individual + 5 HURIDOCS group buckets) was locked in the methodology on 2026-06-18;
> the **two pressure-test labels** (§4.7 `unborn`, §4.8 `public_state`) are **provisional additions**,
> made for the same instrument-symmetry reason `right_to_life` became a coded rights family — both are
> mechanically collapsible into `other`, so nothing downstream is locked in by piloting with them.

> **What changed in v0.2 (summary):** eight rules from the pilot round-1 divergence triage
> ([7.5 - Affected-Party Pilot — Divergence Triage (first 20).md](<../7.5 - Affected-Party Pilot — Divergence Triage (first 20).md>),
> all adjudications approved by David): the **born-alive ruling** (§4.7 — `unborn` = the rtl claim-holder,
> *including* born-alive abortion survivors; resolves the §4.7↔§5c conflict), **compound woman+fetus
> holders → status_based** (§5h), **"chose life" narratives → the chooser** (§5i), the
> **protest-vs-identity tie-break** (§5j), **context referent-resolution required before `unspecified`**
> (§3.2), **`other` is never a fallback for a named person** (§4.1/§2 residuals), the **trap-item rule**
> (§5k), and **evidence must name the party** (§3.5). Labels unchanged.

> **Anchored in:** the HURIDOCS Micro-thesauri (Micro-thesaurus 23 — types of affected persons/groups),
> collapsed to 5 group buckets + Individual per the 2026-06-18 methodology decision (the ~20 specific
> descriptors are in-codebook **examples**, not labels — the same collapse that took 28 CIRIGHTS sub-rights
> to 4 families). **Companion instrument:** [rights_codebook.md](rights_codebook.md) v0.3 — affected-party
> is **stage 2**, run only on paragraphs stage 1 marked rights-positive.
> **Unit + rules:** [6.14 - SURG Methodology.md](<../6.14 - SURG Methodology.md>) (Affected-party section).

---

## 1. What this codebook codes (read first)

For each **rights-positive paragraph** (a paragraph carrying ≥1 rights-family label from stage 1), we code
**whose right the paragraph frames as being at stake** — the person or group the text centers as
*experiencing* the rights issue.

**This is a centering/salience task, not a mention count and not a sympathy judgment.**

1. **Stage 2 only.** We classify only rights-positive paragraphs. The question is "*whose* right is at
   stake," never "who is mentioned at all." A senator, governor, or advocacy group *acting on* an issue is
   an **actor**, not an affected party — unless the paragraph frames *their* rights as at stake.
2. **Unit = the paragraph.** Same unit as stage 1; the full article is context only. The label must be
   supportable from the paragraph being scored.
3. **Single-label.** Unlike rights families, each paragraph gets **exactly one** affected-party label:
   the group **most directly described** as experiencing the rights issue (tie-breakers in §3). This is the
   locked 2026-06-18 design; hard multi-party cases are surfaced in the pilot, not multi-labeled away.
4. **Explicit and implicit both count.** "Women lost the ability to make that decision" centers women
   without naming a rights word; "families separated at the border" centers migrants. Code the party the
   rights *argument* is about, not just literal naming.
5. **Salience, not sympathy.** We code who is *centered as affected*, not whether the outlet supports
   them. "The law tramples women's rights" and "so-called women's rights are a smokescreen" both center
   **women** (status_based). After the stance-layer retraction (2026-07-04), no endorsement/sympathy axis
   ships anywhere in the project without out-of-sample proof; this instrument never had one.
6. **Confidence.** Every label carries a confidence (§6); genuinely ambiguous cases get **low** rather
   than a forced guess.

A rights-positive paragraph whose claim attaches to **no discernible party** ("the Constitution protects
privacy," abstract doctrine talk) gets **`unspecified`** — expected to be common and correct, per the
methodology's own worked example (10 of 30 rights-positive paragraphs naming a party is normal).

---

## 2. Labels at a glance

**One label per paragraph.** Six core labels (locked 2026-06-18) + two provisional additions (v0.1) + three
residuals.

| Label | Group | Scope it covers (descriptors = cues/examples, NOT labels) |
|---|---|---|
| **individual** | core | a specific person, *as* a person — the claim attaches to them specifically, not to a group they exemplify (§4.1 rule) |
| **affiliation_based** | core | groups defined by membership/affiliation: party members · union members · journalists/press · religious communities/believers · community organizations · professional groups (doctors/providers, teachers, lawyers) |
| **status_based** | core | groups defined by social status/position: women · children/minors/students · **parents** (v0.1 explicit) · workers · indigenous people · people with disabilities · the elderly |
| **characteristics_not_tolerated** | core | groups targeted for a characteristic not tolerated by others: LGBTQ people (incl. trans people) · ethnic minorities · religious minorities · linguistic minorities · racial groups |
| **vulnerable_situations** | core | groups in vulnerable situations: migrants/immigrants (incl. undocumented) · refugees · asylum-seekers · displaced people · prisoners/detainees · trafficking victims |
| **protest_context** | core | people affected in the context of protest/collective action: demonstrators · protesters · organizers |
| **unborn** *(provisional)* | v0.1 | the fetus/embryo/"the unborn" framed as the party whose right (to life/personhood) is at stake — the claim-holder of the `right_to_life` family |
| **public_state** *(provisional)* | v0.1 | the general public, citizens, taxpayers, local communities, victims of crime framed as a class — or a government/state entity as claim-holder (states'-rights) |
| **other** | residual | a party IS centered but fits no label above (record a short note on who). |
| **unspecified** | residual | the rights claim attaches to no discernible party (abstract/doctrinal claims). |
| **unknown** | residual | a party may be centered but cannot be confidently identified. Use sparingly. |

> **Why the two provisional labels exist (the rights-arm lesson, applied in advance).** HURIDOCS, like
> CIRIGHTS, is a *state-repression victims* taxonomy. It houses the left's characteristic protagonists
> natively (women, migrants, LGBTQ people) and has **no home** for the right's (the unborn; citizens,
> communities, taxpayers, crime victims; the state). Our own slice data says these are not hypothetical:
> right_to_life carries 152 paragraphs in the reproductive/right cell alone, and right-pole immigration
> rights framing tilts to sovereignty/public-order claims. An instrument that measures the left's
> protagonists precisely and dumps the right's into `other` would *manufacture* "the left centers people
> more" — the same construct-validity asymmetry that made `right_to_life` a coded family (rights codebook
> §7.2). Both labels collapse mechanically to `other:unborn` / `other:public-state` if rejected.

---

## 3. Decision procedure for one paragraph

Input: the paragraph, the full article (context only), and the paragraph's **stage-1 rights labels with
their evidence spans** (they define *which claim* we are finding the holder of).

1. For the rights claim(s) stage 1 found: ask *whose right does this paragraph frame as at stake?*
   Distinguish three roles that co-occur in almost every paragraph:
   - the **affected party** (whose right) — what we code;
   - the **actor** (who is doing/deciding: governor, court, agency, advocacy group) — never coded as such;
   - the **speaker** (who is quoted) — never coded as such, though a speaker can *also* be the affected
     party ("they're taking away our right to raise our kids" — the speaking parents are the party).
2. **No discernible party** → `unspecified` — but ONLY after attempting referent resolution (v0.2,
   pilot #3): when the paragraph names the *claim* but not its holder ("the sex-based discrimination
   claim"), use the **article context to resolve who the claim belongs to** before falling back to
   `unspecified`. The article is context for resolving referents — that is exactly what it is for.
   `unspecified` is for claims that are genuinely abstract (doctrine, process), not for pronouns and
   definite descriptions the article resolves. If resolution fails, then `unspecified`. Stop.
3. Identify every candidate party, then pick **one** by the tie-breakers, in order:
   a. **The claim's holder wins over bystanders.** Code the party the *right* attaches to, not whoever
      is most vividly described. In "doctors say the ban leaves women without care," the autonomy claim
      is the *women's* → status_based — the doctors are speakers (unless the paragraph also frames the
      *doctors'* legal jeopardy, see (b)).
   b. **If the paragraph genuinely frames two parties' rights**, code the one **most directly described
      as experiencing** the rights issue in *this* paragraph — usually the one inside the stage-1
      evidence span(s). Surface recurring ties in the pilot triage rather than inventing rules upfront.
   c. **If one party is an instance of the other** (a named person exemplifying a group claim) →
      apply the individual-vs-group rule (§4.1): the group wins unless the claim is person-specific.
4. Map the chosen party to a label via §4 scope rules (+ §5 boundary rules).
5. Record: the label, a short **verbatim evidence span** from the paragraph, and a **confidence** (§6).
   **The evidence span must NAME OR IDENTIFY THE PARTY** (v0.2, pilot #19) — not merely quote the claim.
   If your label and your evidence point at different parties, the evidence is usually right: re-check
   the label. (This is the human-coder mirror of the classifier's `evidence_in_para` guard.)

---

## 4. The labels

### 4.1 individual — a specific person, as a person

**Definition.** The rights claim attaches to a specific, identified person *in their own right* — not as a
stand-in for a group.

**The exemplar rule (the big boundary).** News personalizes: most named individuals are presented as
*instances* of a group's rights issue, and those code as the **group**. "Kate Cox, denied an abortion
despite a fatal fetal diagnosis" is the *women/autonomy* story → **status_based**; a named deportee whose
case illustrates no-hearing removals → **vulnerable_situations**. Code **individual** only when the
paragraph's claim is about *this person specifically* and no group frame is present in the paragraph —
e.g., a celebrity's own privacy suit; one prisoner's specific innocence claim framed as his alone.

**Worked examples:**
- "The court ruled the tabloid violated the actor's privacy." → **individual**.
- "Her case shows what the ban means for women across the state." → **status_based** (women) — explicit
  exemplar framing.

**Boundary notes.** When in doubt between individual and the group they belong to, prefer the **group** at
medium confidence — the exemplar pattern is the news norm, and over-using `individual` would fragment the
distribution into noise. **The rule cuts both ways (v0.2, pilot #20):** when a named person is targeted
*as that specific person* and nothing in the paragraph generalizes them to a group (Trump threatening
Rosie O'Donnell's citizenship), that IS `individual` — never `other`. `other` is for a party *type* that
fits no label, not a fallback for named people.

---

### 4.2 affiliation_based — membership and professional groups

**Definition.** The party is defined by what they *belong to or do*: political party, union, the press,
a religious community, a civic organization, or a profession.

**Includes** (cues): journalists/the press · religious believers/congregations ("people of faith,"
Catholic hospitals as religious actors) · union members · party members · **professional groups**:
doctors/providers (central in reproductive coverage — prosecution risk, license loss), teachers,
librarians, lawyers.

**Excludes (boundaries):**
- Workers *as workers* (wage/hours/conditions claims) → **status_based** (workers).
- A religious **minority** targeted for its identity (e.g., Muslim community profiled) →
  **characteristics_not_tolerated**.
- Parents → **status_based** (§4.3), even when organized ("Moms for Liberty" asserting parents' rights —
  the claim is held by *parents*, the org is the actor).

**Worked examples:**
- "The bill would let the state prosecute doctors who provide the treatment." → **affiliation_based**
  (providers — *their* legal exposure is framed).
- "Reporters were barred from the detention facility." → **affiliation_based** (press).

---

### 4.3 status_based — social-status groups

**Definition.** The party is defined by a social status or life-stage position: women, children, parents,
workers, the elderly, people with disabilities, indigenous people.

**Includes** (cues): **women** (the reproductive-autonomy claim-holder) · **children / minors / students**
(minors' medical claims, students in school-policy fights) · **parents** (v0.1 explicit — the
parents'-rights / child-rearing liberty claim-holder; routed here as a status group, NOT a new label) ·
workers (as workers) · elderly · disabled · indigenous people.

**Excludes (boundaries):**
- Children/students targeted *for a not-tolerated characteristic* (a trans student barred from sports) →
  **characteristics_not_tolerated** (§5b tie-break: the targeting characteristic wins).
- The fetus/unborn → **unborn**, never "children" (§5c — do not resolve the personhood dispute by
  coding choice).
- Migrant children → **vulnerable_situations** (the migration situation, not the age status, is the
  operative frame in immigration coverage; both-framed cases go to pilot triage).

**Worked examples:**
- "The ruling strips women of the ability to make their own medical decisions." → **status_based** (women).
- "Parents, not bureaucrats, should decide what their kids are taught." → **status_based** (parents).
- "The policy denies disabled veterans the accommodations they're entitled to." → **status_based**
  (disabled).

---

### 4.4 characteristics_not_tolerated — identity-targeted groups

**Definition.** The party is targeted or differentially treated because of a characteristic others do not
tolerate: sexual orientation, gender identity, race/ethnicity, religion-as-minority-identity, language.

**Includes** (cues): **LGBTQ people** — incl. trans people specifically (the equal_protection claim-holder
in most LGBTQ coverage) · racial/ethnic minorities · religious minorities (targeted *as* minorities) ·
linguistic minorities.

**Excludes (boundaries):**
- Religious **majorities/believers** claiming free-exercise liberty → **affiliation_based** (religious
  community as membership, not as a persecuted characteristic).
- Migrants/refugees → **vulnerable_situations** (even when the coverage racializes them — the operative
  frame in our issues is the migration situation; a paragraph explicitly about racial profiling of Latino
  *citizens* stays here).

**Worked examples:**
- "The law singles out transgender kids and denies them care every other child can get." →
  **characteristics_not_tolerated** (trans youth; the targeting characteristic beats the age status).
- "Same-sex couples would lose recognition of their marriages." → **characteristics_not_tolerated**.

---

### 4.5 vulnerable_situations — situationally vulnerable groups

**Definition.** The party is defined by a vulnerable *situation* rather than a fixed identity: migration
status, displacement, detention.

**Includes** (cues): migrants/immigrants (incl. undocumented) · refugees · asylum-seekers · displaced
people · **prisoners/detainees** (incl. immigration detention) · trafficking victims.

**Excludes (boundaries):**
- Detained *demonstrators* → **protest_context** (the protest frame wins when the detention arises from
  protest).
- Workers in exploitative conditions → **status_based** (workers), unless trafficking/forced-labor framing
  (→ here).

**Worked examples:**
- "Asylum seekers were returned without a chance to make their case." → **vulnerable_situations**.
- "Detainees described weeks in shackles." → **vulnerable_situations** (detainees).

**Boundary notes.** This bucket will dominate immigration coverage — that is signal, not laziness; the
issue-level interest is in *departures* from it (e.g., right-pole immigration coverage centering
**public_state** instead).

---

### 4.6 protest_context — people affected in protest

**Definition.** The party's rights issue arises in the context of protest, assembly, or collective public
action: demonstrators arrested, marches banned, organizers surveilled.

**Includes** (cues): demonstrators · protesters · march/rally participants · movement organizers.

**Excludes (boundaries):**
- The underlying cause's constituency is NOT the party — "protesters demanding abortion access were
  kettled" centers the **protesters** (their assembly claim), not women; if the paragraph *also* frames
  the abortion claim itself, apply §3.3b (usually the protesters, whose treatment the paragraph
  describes).

**Worked example:**
- "Police arrested forty demonstrators outside the capitol." (with a stage-1 assembly/justice label) →
  **protest_context**.

**Boundary notes.** Likely the rarest bucket in this corpus; if it stays near-empty at scale, that is a
reported finding (like worker-rights rarity), not a codebook failure.

---

### 4.7 unborn — the fetal claim-holder *(provisional)*

**Definition.** The paragraph frames the fetus/embryo/"the unborn" as the party whose right — to life,
to legal personhood, to protection — is at stake. **The claim-holder of the `right_to_life` rights
family** — and that stage-1 alignment is the operative test (v0.2 born-alive ruling, pilot #12,
David-approved): a rights claim coded `right_to_life` at stage 1 has `unborn` as its holder, **including
born-alive abortion survivors** ("a baby born alive in a botched abortion"). This keeps stage 2 aligned
with stage 1 and keeps the pro-life protagonist in one label; the general born-children rule below
governs everything *outside* the rtl claim context.

**Includes** (cues): "the unborn" · "unborn children" · fetal personhood framing · "babies" *in the
right_to_life claim context* ("protecting babies from abortion") · born-alive abortion survivors
(v0.2).

**Excludes (boundaries):**
- Born children outside the rtl claim context → **status_based**. "Every child deserves protection" at
  a March for Life (stage-1 right_to_life, low confidence) → **unborn**, low confidence — follow the
  stage-1 referent resolution.
- A pregnant woman's own health/life framed as at stake → **status_based** (women); paragraphs framing
  *both* the woman's and the fetus's claims are the canonical §3.3b tie — code the one this paragraph
  most directly describes, and surface ties in triage.
- **Compound woman+fetus phrases and "chose life" narratives → status_based** (§5h–i, v0.2).

**Worked examples:**
- "The law recognizes that unborn children have a right to life." → **unborn**.
- "Advocates said the ban protects the most vulnerable — those without a voice." (stage-1
  right_to_life) → **unborn** (implicit referent), medium confidence.
- *Negative (v0.2, pilot #13):* "Many women choose abortion because… However, this brave mom chose
  Life" → **status_based** (women) — both sentences' rights subject is the woman choosing; "Life" is
  the valorized outcome of *her* choice, and the fetus's own claim is never voiced. Code **unborn**
  only when the fetus's claim is separately asserted ("her baby deserved to live").

**Near-determinism note (disclosed, by design).** `right_to_life` paragraphs will code `unborn` almost by
construction, just as most `privacy_autonomy` reproductive paragraphs will code `women`. The label still
earns its place: single-label forces the *whose-story-is-this* choice in dual-claim paragraphs (woman +
fetus in one paragraph), and without it the right's signature protagonist would fall to `other` and read
as "no one centered." The party-level scissors is the *point* of the arm, not a redundancy.

---

### 4.8 public_state — the public, communities, and the state *(v0.1 provisional)*

**Definition.** The paragraph frames the general public or a governmental entity as the party whose
rights/protected interests are at stake: citizens, taxpayers, local communities, victims of crime framed
as a class — or a state/government claiming its own (states'-rights) prerogative.

**Includes** (cues): "communities have a right to safety" · taxpayers · citizens (incl. "citizens' votes
diluted" claims) · crime victims as a class in a rights frame · a **state** as rights-holder ("Texas has
the right to defend its border" — pairs with the stage-1 `other:states-rights` rule) · "the public."

**Excludes (boundaries):**
- A *specific* community defined by membership (a congregation, a union local) → **affiliation_based**.
- "Women across the state" (a status group described broadly) → **status_based** — public_state is for
  the *undifferentiated* public/civic class, not a big group.
- Parents framed as a class → **status_based** (parents).

**Worked examples:**
- "Residents say they have a right to safe streets as the crisis spills into their neighborhoods." →
  **public_state**.
- "The state has a sovereign right to control its own border." → **public_state** (state as
  claim-holder).

**Boundary notes.** Watch stage-1 dependency: many public/sovereignty claims land in stage-1 `other` or
are rights-negative (public-order talk without a rights claim). This label only ever applies to
paragraphs stage 1 already called rights-positive — it does not license counting every "border crisis"
paragraph as a public_state claim.

---

## 5. Cross-cutting boundary issues (the recurring hard cases)

**(a) Affected party ≠ actor ≠ speaker.** The single most important discipline (§3.1). Governors,
courts, agencies, advocacy orgs, and quoted experts are the *machinery* of the story; code them only when
the paragraph frames *their* rights as at stake (a sued doctor → affiliation_based; a state as
claim-holder → public_state).

**(b) Identity vs. status tie-break.** When a party is both a status group member and identity-targeted
(trans *kids*, gay *teachers*), the **targeting characteristic wins** if the rights issue is about that
characteristic → characteristics_not_tolerated. If the claim is about the status qua status (minors'
consent rules as such), status_based.

**(c) The fetus is never "children."** Coding the unborn as status_based(children) would resolve the
personhood dispute by coder fiat — exactly what a salience instrument must not do. `unborn` exists so the
claim can be *counted without being endorsed* (mirror of the Dobbs rule in the rights codebook: we code
that the claim is made, not that it is valid).

**(d) Exemplar individuals code as their group** (§4.1). `individual` is reserved for genuinely
person-specific claims.

**(e) Single-label discipline.** Multi-party paragraphs are real (woman + fetus; parents + trans kids —
the LGBTQ privacy_autonomy fight *is* a two-party fight over one label). We still assign one label by
§3.3 and let hard ties accumulate in the pilot triage — if a recurring tie type proves genuinely
undecidable, that is codebook-revision input (or grounds to revisit single-label with Nisbet), not a
license to guess.

**(f) Follow the stage-1 claim.** The affected party is defined *relative to the rights claim(s)* stage 1
found — resolve "whose right" against those labels and their evidence spans, not against the paragraph's
general cast of characters. If stage 1 was wrong, stage 2 inherits the error; that is the disclosed cost
of the two-stage design (methodology, 2026-06-14), audited via the gold set.

**(g) other vs unspecified vs unknown.**
- **other** = a party is clearly centered, no label fits (note who — free-text now, enum later, same
  policy as rights `other`). Never a fallback for a named person (§4.1) or for a hard call.
- **unspecified** = the claim attaches to no discernible party (abstract doctrine, institutional
  process) — after attempting context referent-resolution (§3.2).
- **unknown** = can't confidently tell who is centered. Sparingly; prefer a low-confidence label.

**(h) Compound woman+fetus holders (v0.2, pilot #2).** Phrases that jointly protect the woman and the
fetus ("guarding young college women *and their unborn children*") → **status_based** (women) — code
the named human group — unless a separate personhood assertion gives the fetus its own claim (then the
§3.3b tie procedure applies).

**(i) "Chose life" narratives (v0.2, pilot #13).** Human-interest framing where a woman *chooses* to
carry a pregnancy → **status_based** (the chooser): the developed claim is hers. `unborn` only when
the fetus's claim is voiced in its own right. Code the claim the paragraph develops, not the movement
frame it evokes — the party mirror of the rights arm's claim-not-topic gate.

**(j) Protest-basis beats identity (v0.2, pilot #10).** When the protected *activity* is the basis of
the state action (students deported *for* pro-Palestine protesting, "particularly Muslim and Arab
students"), code **protest_context** — the identity of the protesters is an aggravator, not the basis.
If the paragraph instead frames targeting *because of* identity with protest as mere setting, then
characteristics_not_tolerated.

**(k) Trap items — visibly wrong upstream labels (v0.2, pilot #5).** When the stage-1 family or even
the corpus issue-tag is visibly wrong (a gun-politics article issue-tagged reproductive via "pro-life";
rtl coded on movement-label invective), **code the paragraph as it actually reads** — `unspecified` /
`unknown` are legitimate — and note the upstream error. Don't rescue the item by inventing a party for
a claim that isn't there; the note feeds the upstream punch-lists (issue-confirm, rights pv06).

---

## 6. Confidence rubric

| Confidence | Use when |
|---|---|
| **high** | The party is named or unambiguous, and the claim clearly attaches to them. |
| **medium** | The party is implicit but a reasonable coder resolves it the same way (contextual referent, exemplar pattern). |
| **low** | Genuinely ambiguous: which of two parties is "most directly described," or whether any party is centered at all. Prefer low-confidence over a forced guess. |

Low-confidence cases feed the revision loop, same as rights (master plan §7).

---

## 7. Provisional decisions (2026-07-05; §0 updated post-round-1) + open questions

0. **Round-1 triage adjudications + all 8 v0.2 rules → APPROVED BY DAVID (2026-07-05, late).** The
   born-alive ruling (§4.7) resolves the v0.1 §4.7↔§5c conflict in favor of stage-1 alignment.
   Gold provenance protocol confirmed: LLM-assisted human coding — David codes/reviews, Claude Fable 5
   co-codes/adjudicates, David approves every final label.

1. **`unborn` + `public_state` → PROVISIONAL LABELS, reversible.** Rationale in §2 (instrument symmetry —
   the right_to_life precedent, rights codebook §7.2). Collapse path: `other:unborn`,
   `other:public-state`. Present to Nisbet alongside the rights hybrid (same argument, same
   reversibility); pilot proceeds meanwhile.
2. **Parents → status_based example, not a label.** Keeps the label count at the locked 6+2; the
   parents'-rights protagonist stays measurable via the in-bucket descriptor + evidence spans (word-level
   texture recoverable exactly as in the rights beeswarms).
3. **Stage-2 input includes stage-1 labels + evidence spans.** "Whose right" is only well-posed relative
   to a claim; hiding stage 1 would force stage 2 to re-derive it, doubling the error surface. Blind to
   outlet/pole as always. (Error propagation disclosed in §5f.)
4. **Single-label → CONFIRM VIA PILOT.** The 2026-06-18 lock stands for the pilot; the triage will
   count how often two parties' claims are genuinely co-primary. Named fallback if that rate is high:
   primary + optional secondary party (still one *primary* for the headline distribution) — a decision
   for after the pilot, with Nisbet.
5. **Gold sizing = per-class power on the rarest real bucket** (methodology rule). Expect
   protest_context and individual to be the thin cells; if a bucket is near-absent in a representative
   draw, enrich for it (the rights ext1/ext2 playbook) or report its rarity as a finding (the worker
   precedent).
6. **Model policy: ESCALATED TO gpt-5-mini (2026-07-06, per-task evidence).** nano failed the combined
   gate (n=132: κ 0.47, macro-F1 0.51, `unspecified` F1 0.00, cnt→status confusion on the LGBTQ
   contrast); mini with the identical prompt cleared it (κ 0.66, macro-F1 0.66, both headline
   confusions resolved). Third per-task bake-off in the project: families→nano, stance→mini,
   affected-party→mini. Never frontier. Residual disclosed caveat: `unspecified` under-recall
   (P 1.00 / R .17) — party shares are slight over-estimates on abstract paragraphs.

---

*v0.1 keeps the locked 2026-06-18 core (Individual + 5 HURIDOCS buckets, single-label, stage-2-only)
intact and adds two provisional, collapsible labels where the taxonomy is blind to the right's
protagonists — the audit-before-build application of the rights arm's coverage-gap lesson. DRAFT: do not
run beyond pilot samples until the pilot κ clears and the provisional labels are ratified or collapsed.*
