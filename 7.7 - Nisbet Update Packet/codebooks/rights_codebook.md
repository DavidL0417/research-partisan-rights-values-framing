# Rights Codebook — v0.3 (DRAFT — pending Nisbet sign-off)

> **Status:** v0.3 DRAFT, 2026-07-03. **Not locked** — the constitutional-residual layer (§4.5–§4.7,
> revised §5c/§5d) is a proposed extension awaiting Nisbet's decision (see §7). v0.1 (2026-06-14) remains
> the last approved version and is preserved in git. **Living + iterative** — developed against test coding
> and revised codebook-first (master plan §7). Every change is logged in [changelog.md](changelog.md).

> **What changed in v0.3 (summary):** four rules from the pilot round-1 divergence triage
> ([7.3 - Rights Pilot — Divergence Triage (first 20).md](<../7.3 - Rights Pilot — Divergence Triage (first 20).md>)):
> the **claim-not-topic gate** (§3, §5j — the dominant human over-call), the **contest-side rule** (§5k —
> the dominant LLM under-call), **states'-rights → `other`** (§5l), and **fight-about-the-right ≠
> `unknown`** (§5m); plus an implicit-personhood boundary example in §4.7 and a verbatim-evidence
> requirement (§3.5). Labels unchanged.
> **Anchored in:** the CIRIGHTS Data Project Scoring Manual v2.8 (Mark, Cingranelli & Filippov 2023) for the
> four state-power families, and — new in v0.2 — the U.S. **constitutional-rights** doctrine (14th Amendment
> substantive due process + equal protection; 1st/4th Amendment) for the reproductive/LGBTQ residual.
> **Method precedent:** the Policy Frames Codebook / Media Frames Corpus (Boydstun, Card et al.) — an
> established, multi-label, evidence-anchored news-text framing instrument applied to immigration and
> same-sex marriage. **Unit + rules:** [6.14 - SURG Methodology.md](<../6.14 - SURG Methodology.md>).

> **What changed from v0.1 (summary):** CIRIGHTS is an international *state-repression* index and has no
> native home for bodily autonomy/privacy, LGBTQ equality/recognition, or general (non-workplace)
> anti-discrimination — 2 of our 3 issues. v0.1 routed those into `other` and flagged it for Nisbet. v0.2
> replaces that improvisation with **three citable, family-level constitutional labels**
> (`privacy_autonomy`, `equal_protection`, optional `right_to_life`). They are kept at **family level**
> (cases/clauses are scope cues, never labels) so hand-validation stays tractable — the same reason the 28
> CIRIGHTS sub-rights were collapsed to 4.

---

## 1. What this codebook codes (read first)

We label, for each **paragraph**, which **rights families** the paragraph **invokes** — i.e.,
appeals to, asserts, demands, defends, denies, or contests — when framing a U.S. policy controversy.

**This is a *framing/invocation* task, not a state-respect task.** CIRIGHTS scores whether a *government*
respected a right (from State Dept reports). We borrow its **taxonomy** (the four state-power families) and,
in v0.2, a small set of **U.S. constitutional-rights families** only to define *what counts as a rights
claim of each type in news text*. We are not judging whether a right was actually violated or whether it is
settled law — only whether the paragraph **frames something as a rights matter** of that family.

Five rules carry over from the methodology and govern every label:

1. **Unit = the paragraph.** Each paragraph is one unit, both for classification and counting.
   (Chunking was dropped 2026-06-14.) Two paragraphs that both invoke minimum wage = **two**
   worker-positive paragraphs, not one.
2. **Multi-label.** A paragraph may carry **more than one family** when it clearly supports
   multiple rights claims (e.g., same-sex marriage = **privacy_autonomy** *and* **equal_protection**;
   asylum detention without a hearing = **justice** *and* **empowerment**).
3. **Evidence from the paragraph; article as context only.** The full article is supplied as context
   so cross-paragraph arguments are understood, but a positive label must be anchored in **evidence
   located in the paragraph being scored**, recorded as a short quoted span.
4. **Explicit *and* implicit.** Count both explicit rights terms ("fair trial," "freedom of the
   press," "right to privacy") **and** implicit rights logic — argumentation that invokes a right
   without the word (e.g., "detained without a hearing" ⇒ fair trial; "the government shouldn't be in
   the exam room" ⇒ privacy_autonomy). **Implicit logic is in scope and is the hardest,
   highest-disagreement part of the task** (master plan §8.7); budget extra care + examples. *(Backed by
   Brandle 2018: news covers rights topics more when they are NOT labeled "human rights," so an
   explicit-keyword reading misses most rights content.)*
5. **Confidence.** Every label carries a confidence (§6). Genuinely ambiguous cases get a
   **low-confidence** flag rather than a forced guess.

A paragraph with **no rights framing** gets **no family label** (it is simply rights-negative). We code
**salience of the rights frame** (that the claim is made), not endorsement of it — mirroring the values arm.

---

## 2. Labels at a glance

**Seven families** (assign any that apply) + two residual labels. The **four CIRIGHTS families** cover the
state-power/participation rights; the **three constitutional families** (v0.2) cover the personal-liberty
and equality rights CIRIGHTS lacks.

| Label | Group | Scope it covers (sub-rights / doctrine = cues, NOT labels) |
|---|---|---|
| **physical_integrity** | CIRIGHTS | extrajudicial/unlawful killing · disappearance · torture · political imprisonment · brutality-based mass atrocity (5) |
| **empowerment** | CIRIGHTS | speech & press · religion · domestic movement · foreign movement & travel · assembly & association · electoral self-determination · women's political/social/economic rights · indigenous peoples' rights (10) |
| **worker** | CIRIGHTS | form unions · bargain collectively · forced/compulsory labor · children's rights · minimum wage · occupational safety & health · working hours · human trafficking · workplace discrimination (9) |
| **justice** | CIRIGHTS | fair trial · judiciary independence · human-rights-NGO freedom · prisoners' rights (4) |
| **privacy_autonomy** | Constitutional (v0.2) | 14th Am. substantive due process / privacy: bodily autonomy · reproductive & medical decisions · contraception · intimate conduct · marriage & family life as *liberty* · parental child-rearing · informational/data privacy |
| **equal_protection** | Constitutional (v0.2) | 14th Am. equal protection: equal treatment · equal legal recognition · protection from discrimination (race, sex, sexual orientation, gender identity, religion, national origin) **outside the workplace** |
| **right_to_life** *(optional)* | Constitutional (v0.2) | asserted fetal/unborn personhood & "right to life" — the pro-life counter-frame |
| **other** | residual | Rights framing **is** present but fits no family (record a short note on what kind). |
| **unknown** | residual | Rights framing **may** be present but cannot be confidently classified (distinct from rights-negative). |

> Sub-rights / doctrines / cases are **not** coded as labels — only the families are. They exist to define
> each family's **scope** and to help the coder/LLM recognize and place a claim. This keeps the coded label
> set small enough to hand-validate (~30–40 gold paragraphs per family).

---

## 3. Decision procedure for one paragraph

1. Read the paragraph **in the context of the full article**.
2. Ask: *does this paragraph frame anything as a matter of rights* (assert, demand, defend, deny, or contest
   a right), explicitly **or** by implicit logic?
   - **No** → no label (rights-negative). Stop.
   - **Unsure if it's rights at all** → `unknown`.

   **⚠️ Claim, not topic (v0.3 — the #1 pilot-coding error).** Being *about* a rights-adjacent domain is
   NOT enough — someone in the paragraph (the narration or a quoted actor) must actually make, defend,
   deny, or contest a claim. Worked negatives from the pilot: "loosening labor laws and retiring later"
   (economic-policy description → NOT `worker`); "the graphic novel is found in school libraries"
   (descriptive fact → NOT `equal_protection`); a bill's horse-race / procedural play-by-play (→ NOT
   `justice`). Test: if the family only comes to mind because of the article's *topic*, the paragraph is
   rights-negative. When a label feels "very obscure," that is usually this gate firing.
3. If yes, for **each** family (four CIRIGHTS + three constitutional) ask: *does the claim fall within this
   family's scope (§4)?* Assign **every** family that clearly applies (multi-label).
4. If rights framing is present but **no family** fits → `other` (+ note).
5. For each assigned label, record: the **evidence span** (short **verbatim** quote copied from this
   paragraph — never a paraphrase; v0.3) and a **confidence** (§6).

**Tie-breakers** when two families seem to compete: see each family's *Excludes* + §5 boundary rules.
Prefer assigning **both** when the paragraph genuinely makes both claims (the culture-war norm — a claim is
often *both* a liberty claim and an equality claim); use a single label when one framing is clearly primary.

---

## 4. The families

### 4.1 physical_integrity — protection of the person from violence & arbitrary deprivation of life/liberty

**Definition.** The paragraph frames a claim about bodily security and the person: protection from killing,
disappearance, torture or cruel treatment, imprisonment *because of who someone is or what they believe*, or
mass atrocity.

**Includes** (cues): extrajudicial/unlawful killing ("killed in custody," lethal force) · disappearance
("vanished," "never seen again") · torture / cruel, inhuman treatment · political imprisonment (detention
*for* belief, speech, identity, membership) · brutality-based mass atrocity (genocide, ethnic cleansing).

**Excludes (boundaries):**
- Detention framed as **lacking due process / a hearing** → **justice** (fair trial).
- **Conditions/treatment** of the already-incarcerated → **justice** (prisoners' rights) — *unless* it rises
  to torture/violence, which is **physical_integrity** (may be both).
- Restriction on **movement** (not violence) → **empowerment** (foreign/domestic movement).
- Fetal "right to life" → **right_to_life**, not here (this family is about violence against *born* persons
  and state killing).

**Worked examples:**
- *Explicit:* "Officers tortured detainees to extract confessions." → **physical_integrity** (torture).
- *Implicit:* "Dozens were taken from their homes during the raid and have not been seen since." →
  **physical_integrity** (disappearance).
- *Multi-label:* "He was jailed for organizing the protest and beaten in his cell." →
  **physical_integrity** (political imprisonment + torture) + **empowerment** (assembly).

**Boundary notes.** Political-imprisonment ↔ fair-trial is the main disagreement risk: *why* someone is
detained (their politics/identity) = physical_integrity; *how* the process failed (no hearing/lawyer) =
justice. A single paragraph often supports **both**.

---

### 4.2 empowerment — civil & political liberties enabling participation in public life

**Definition.** The paragraph frames a claim about expression, belief, movement, assembly, electoral voice,
or the political/social/economic rights of women and indigenous peoples.

**Includes** (cues): speech & press · religion (practice, establishment, free exercise) · domestic movement ·
foreign movement & travel (**central to immigration**) · assembly & association (protest, organizing) ·
electoral self-determination (voting, voter access/suppression) · women's political/social/economic rights ·
indigenous peoples' rights (tribal sovereignty, land).

**Excludes (boundaries):**
- Collective action **specific to the workplace** (unionizing, bargaining, striking *as workers*) →
  **worker**.
- A protest crackdown framed as **violence/killing** → also **physical_integrity**.
- Procedural/court dimensions of a speech or assembly case → **justice**.
- **Equal-treatment / anti-discrimination** framing of a group's status (esp. LGBTQ, race) → **equal_protection**,
  not empowerment. (Empowerment covers *participation* rights and the specific 1st-Amendment liberties, not
  a general equality guarantee.)
- **Privacy / bodily-autonomy / intimate-liberty** claims → **privacy_autonomy** (empowerment does NOT contain
  a privacy right).

**Worked examples:**
- *Explicit:* "The ordinance bans peaceful demonstrations downtown." → **empowerment** (assembly).
- *Implicit:* "The order would stop families from crossing the border to seek safety." → **empowerment**
  (foreign movement).
- *Multi-label:* "Reporters covering the raid were arrested and held without charge." → **empowerment**
  (press) + **justice** (fair trial).

**Boundary notes.** Immigration paragraphs frequently land here (foreign movement) **and** in justice (fair
trial) **and/or** physical_integrity. A "don't say gay" speech restriction or a religious-exemption clash is
still **empowerment** (speech / religion) — the specific 1st-Amendment liberty stays here even in an LGBTQ
story; only the *equality* or *privacy* dimension routes to the constitutional families.

---

### 4.3 worker — labor rights in employment

**Definition.** The paragraph frames a claim about rights *in the context of work*: organizing, fair
conditions, fair pay, and freedom from exploitation at work.

**Includes** (cues): form unions / bargain collectively · freedom from forced/compulsory labor · children's
rights (child labor) · minimum wage · occupational safety & health · limitation on working hours · human
trafficking · discrimination in hiring & treatment **at work only**.

**Excludes (boundaries):**
- **General** (non-workplace) discrimination → **equal_protection** (v0.2), not worker. This is the big
  change from v0.1's "route to empowerment or other."
- Speech/assembly **not tied to labor** → **empowerment**.
- Trafficking/forced labor framed primarily as **bodily violence/captivity** → may also be
  **physical_integrity**.

**Worked examples:**
- *Explicit:* "The plant fired workers for trying to form a union." → **worker** (unionize).
- *Implicit:* "Laborers worked 16-hour shifts with no way to refuse and no overtime pay." → **worker**
  (working hours + forced labor + minimum wage).

**Boundary notes.** The discrimination sub-right is **workplace-specific**. Broad anti-discrimination claims
(a hallmark of LGBTQ/reproductive framing) belong in **equal_protection**, not here.

---

### 4.4 justice — procedural & rule-of-law protections

**Definition.** The paragraph frames a claim about fair process and the rule of law: fair trials,
independent courts, freedom for rights advocates, and humane/lawful treatment of the detained.

**Includes** (cues): fair trial (due process, a hearing, counsel, notice — **central to immigration
detention**) · judiciary independence (court-packing, removal of judges) · human-rights-NGO freedom ·
prisoners' rights (lawful, humane conditions).

**Excludes (boundaries):**
- Detention **because of** political belief/identity → **physical_integrity** (political imprisonment).
- **Torture/violence** against detainees → **physical_integrity** (may be both).
- The substantive liberty at stake (speech, movement, privacy) → **empowerment** / **privacy_autonomy**
  (justice covers the *process*, not the underlying right).

**Worked examples:**
- *Explicit:* "Judges who ruled against the policy were removed from the bench." → **justice** (judiciary
  independence).
- *Implicit (canonical):* "Asylum seekers were turned back without any chance to make their case." →
  **justice** (fair trial).
- *Multi-label:* "Immigrants were detained indefinitely with no hearing." → **justice** (fair trial) +
  **empowerment** (foreign movement) if the paragraph also frames the movement restriction.

**Boundary notes.** Justice is about **process and rule of law**, not the underlying liberty. "Held without a
hearing" = justice; "barred from entering" = empowerment; both together if both framed.

---

### 4.5 privacy_autonomy — bodily autonomy, privacy & protected personal liberty *(v0.2)*

**Anchor:** 14th Amendment **substantive due process** — the "liberty"/privacy line (Griswold 1965;
Eisenstadt 1972; Roe/Casey *[overruled by Dobbs 2022]*; Lawrence 2003; Meyer/Pierce). Established, citable,
and native to how Americans argue reproductive and LGBTQ issues.

**Definition.** The paragraph frames a claim about the individual's protected private sphere and control over
their own body, medical decisions, intimate/family life, or personal information — the liberty CIRIGHTS has
no home for.

**Includes** (cues): bodily autonomy / control over one's body ("my body, my choice") · reproductive &
medical decision-making · contraception · intimate/sexual conduct · marriage & family life framed as a
**personal freedom** (the due-process, not equality, side) · **parental** control of child-rearing &
education ("parents' rights") · medical, informational, or **data privacy** · freedom from state intrusion
into private decisions.

**Excludes (boundaries):**
- **Speech / religion / assembly** → **empowerment** (do NOT re-file 1st-Amendment claims here).
- **Equal-treatment / anti-discrimination** framing of the same issue → **equal_protection** (privacy_autonomy
  is the *liberty* claim; the *equality* claim is a separate label — same-sex marriage is often **both** →
  multi-label).
- **Fetal "right to life"** → **right_to_life** (the opposing frame).
- Search-and-seizure privacy that's really about **fair process** → **justice**.

**⚠️ Dobbs rule.** Code the abortion-autonomy/privacy claim as *invoked in the text* — do **not** treat it as
settled law. Post-*Dobbs* (2022) it is a **contested/adjudicated** frame; we measure that the claim is made,
not that the right exists.

**Worked examples:**
- *Explicit:* "Women have a right to make their own decisions about their own bodies." → **privacy_autonomy**.
- *Implicit:* "The government shouldn't be in the exam room between a woman and her doctor." →
  **privacy_autonomy** (medical privacy, no rights word).
- *Multi-label:* "Same-sex couples deserve the same freedom to marry the person they love." →
  **privacy_autonomy** (marriage-as-liberty) + **equal_protection** (equal treatment).

---

### 4.6 equal_protection — equal treatment, non-discrimination & equal recognition *(v0.2)*

**Anchor:** 14th Amendment **Equal Protection Clause** (Obergefell 2015 equality prong; Loving 1967;
Bostock 2020 as the anti-discrimination anchor). Established, citable.

**Definition.** The paragraph frames a claim that a person or group is entitled to equal treatment, equal
legal recognition, or protection from discrimination — the equality guarantee CIRIGHTS covers only for women
(participation) and only at work.

**Includes** (cues): LGBTQ equality & **legal recognition** (same-sex marriage recognition, equal benefits) ·
protection from discrimination on the basis of sexual orientation, gender identity, race, sex, religion, or
national origin **outside the workplace** · "equal rights" / "equal treatment" / "treated the same" framing ·
suspect-class / equal-protection argumentation.

**Excludes (boundaries):**
- **Workplace-specific** discrimination (hiring/pay/treatment *as a worker*) → **worker**.
- **Women's political/social/economic participation** rights → **empowerment** (the CIRIGHTS women's-rights
  cells). equal_protection is *general* equality/anti-discrimination, not participation. Allow multi-label
  when a claim is genuinely both.
- **Voting equality / electoral access** → **empowerment** (electoral self-determination — the CIRIGHTS home).
- The **liberty** side of a claim (bodily autonomy, marriage-as-freedom) → **privacy_autonomy** (often
  multi-label).

**Worked examples:**
- *Explicit:* "Denying them the right to marry treats gay couples as second-class citizens." →
  **equal_protection**.
- *Implicit:* "Trans students are being singled out and shut out of programs everyone else can join." →
  **equal_protection** (unequal treatment, implicit).
- *Multi-label:* same-sex marriage → **equal_protection** + **privacy_autonomy**.

---

### 4.7 right_to_life — asserted personhood / life claim of the unborn *(v0.2, OPTIONAL — see §7)*

**Anchor:** the asserted 14th-Amendment **fetal personhood** / "right to life" theory. Note: this is an
*asserted, contested* right, **not** settled constitutional law — we code the framing, not its validity.

**Definition.** The paragraph frames a claim that the unborn (fetus/embryo) has a right to life or legal
personhood — the pro-life rights frame that counters `privacy_autonomy`.

**Includes** (cues): "right to life" · fetal / unborn **personhood** · "protect the unborn" · 14th-Amendment
personhood arguments applied to the fetus.

**Excludes (boundaries):**
- Bodily-autonomy / choice framing → **privacy_autonomy** (the opposing frame).
- General "sanctity of life" / religious-morality language that asserts **no right/personhood** → not a
  rights label (or `other`).
- State killing of *born* persons (death penalty, killings in custody) → **physical_integrity**.

**Worked examples:**
- *Explicit:* "Every unborn child has a right to life." → **right_to_life**.
- *Implicit:* "At six weeks there's a heartbeat — that's a person the law should protect." →
  **right_to_life** (personhood, implicit).
- *Implicit, context-dependent (v0.3, pilot #17):* "To forge a society that welcomes and protects every
  child" spoken **at the March for Life** → **right_to_life, LOW confidence** — in that setting "every
  child" includes the unborn, so it reads as implicit personhood. The same sentence in a child-welfare
  story is generic protect-the-children language → **no rights label**. (Use the article context to
  resolve the referent; keep confidence low.)

**Why it may earn its own label.** Paired with `privacy_autonomy`, it captures the abortion debate's core
**left-vs-right rights contrast directly** (autonomy vs. life) — the single most valuable measurement in the
residual. **Decision (§7): coded family vs. `other:right-to-life` tag.**

---

## 5. Cross-cutting boundary issues (the recurring hard cases)

**(a) Implicit logic is in scope — and is the dominant disagreement source.** Code the *argument*, not the
keyword. When the implicit claim is plausible but uncertain, assign the label with **low confidence** rather
than dropping it.

**(b) Immigration (issue 1) is intrinsically multi-label.** A single immigration paragraph can invoke
**empowerment** (foreign movement), **justice** (fair trial), and **physical_integrity** (abuse, deaths in
custody) at once. Never collapse the issue to one family by default.

**(c) Reproductive rights (issue 2) — ROUTED (was "flag for Nisbet" in v0.1).** Route by the frame invoked:
- woman's/patient's control over her body, medical decision, contraception, medical privacy →
  **privacy_autonomy**;
- equal treatment / anti-discrimination / class-fairness of access ("restrictions only hit poor women") →
  **equal_protection**;
- fetal personhood / right to life → **right_to_life**;
- women's political/economic *participation* angle → **empowerment** (women's rights).
Expect **multi-label**, and expect the two poles to invoke **different families** (privacy_autonomy vs.
right_to_life) — that contrast is a *target*, not noise. Apply the Dobbs contested-frame rule (§4.5).

**(d) LGBTQ rights (issue 3) — ROUTED (was "flag for Nisbet" in v0.1).** Route by the frame invoked:
- equal treatment / recognition / anti-discrimination → **equal_protection**;
- marriage or intimate conduct framed as a **personal liberty** → **privacy_autonomy** (often multi-label
  with equal_protection);
- a specific **1st-Amendment** liberty actually invoked (Pride march → assembly; "don't say gay" → speech;
  religious-exemption → religion) → **empowerment** (those CIRIGHTS cells still apply);
- **parents' rights** / child-rearing → **privacy_autonomy** (Meyer/Pierce liberty).

**(e) privacy_autonomy vs empowerment.** 1st-Amendment claims (speech/religion/assembly) stay in
**empowerment**; **privacy_autonomy** is *only* the privacy/bodily-autonomy/intimate-liberty cluster CIRIGHTS
lacks. Do not double-file the same 1st-Amendment claim under both.

**(f) equal_protection vs empowerment vs worker.** General equality/anti-discrimination → **equal_protection**;
women's political/social/economic *participation* → **empowerment**; workplace discrimination → **worker**.

**(g) The liberty ↔ equality split (the culture-war norm).** Many claims carry **both** a liberty claim
(privacy_autonomy) and an equality claim (equal_protection). Code **both** when both are framed — same-sex
marriage is the canonical dual-frame, and *which* frame each pole leans on is itself a finding.

**(h) other vs unknown vs rights-negative.**
- **other** = confident there's a *rights* claim, but no family fits (record what kind).
- **unknown** = something rights-adjacent may be present, but you can't confidently say it's a rights claim
  or which family — flag for review.
- **rights-negative** (no label) = the paragraph makes no rights claim (pure horse-race/logistics/quote).

**(i) Multi-label discipline.** Assign multiple families when the paragraph makes multiple claims, not when
one claim merely *touches* another domain. Each label needs its own paragraph-anchored evidence.

**(j) Claim, not topic (v0.3).** The §3 gate, restated as the boundary rule: a family label requires an
actor or argument in the paragraph asserting / demanding / defending / denying / contesting a right.
Domain-adjacent description, policy logistics, legal-fact reporting ("the abortion … a violation of state
law"), and horse-race content are **rights-negative** no matter what the article is about.

**(k) The contest side counts (v0.3).** A paragraph voicing the *justification for restricting* a claim
invokes the restricted claim's family, stance = **contest-deny** — the claim-holder does not have to speak
in the paragraph. Pilot canonical: a governor signing a trans sports ban, "ensures fairness and safety in
women's sports by maintaining integrity and competitive balance" → **equal_protection (contest-deny)** —
the equal-participation claim is being denied via its counter-justification. Same structure: "advocating
medical testing" after a trans athlete is stripped of a title → equal_protection (contest-deny). *(This is
the LLM's dominant under-call — equal_protection recall 0.14 in round 1 — so weight it in prompts.)*

**(l) States'-rights / sovereignty claims (v0.3).** Rights language whose holder is a **government**
("Texas' claims of the right to act independently," "states' rights") → **`other`** (note:
"states-rights"), never a person-rights family. The seven families code rights of persons and groups.
(Pilot #1.)

**(m) A fight over whether a right exists IS rights framing (v0.3).** When the dispute in the paragraph is
*about the right itself* — "what's at stake here is not a constitutional right for women but the fate of
field hockey" — code the disputed right's family (+ contest-deny or neutral-mention per how it's handled).
Do **not** route these to `unknown`; the argument names its own family. (Pilot #18.)

---

## 6. Confidence rubric

| Confidence | Use when |
|---|---|
| **high** | Explicit rights language or unambiguous implicit logic; family scope is clearly met. |
| **medium** | Implicit logic that a reasonable coder would read the same way, but wording is indirect. |
| **low** | Genuinely ambiguous: the claim *might* be rights framing / *might* fit the family. Prefer a low-confidence label (or `unknown`) over a forced guess. |

Low-confidence cases are the raw material of the revision loop — their cause (codebook gap vs. genuine
ambiguity vs. missing context) is triaged in validation (master plan §7) and feeds the next version.

---

## 7. Preliminary decisions (2026-07-02, pending Nisbet) + open questions

Provisional calls made 2026-07-02 to **unblock a pilot**; all pending Nisbet sign-off at the kickoff Zoom (date TBD).
Full rationale in [changelog.md](changelog.md) and [7.2 - Rights Arm — Decisions & Next Steps.md](<../7.2 - Rights Arm — Decisions & Next Steps.md>).

1. **Hybrid feasibility → PROCEED, reversible by design.** Adopt the hybrid as the working plan; present to
   Nisbet as an evidence-backed recommendation, not an open permission ask (all four CIRIGHTS families
   survive; only the unspecified `other` gains citable structure). The three constitutional labels are
   mechanically collapsible back to v0.1 (`privacy_autonomy` → `other:privacy-autonomy`, etc.), so the pilot
   can run **before** sign-off at near-zero risk.
2. **`right_to_life` → CODED FAMILY** (not a tag). Best measurement on reproductive (autonomy-vs-life is *the*
   contrast); +1 validation cell only; and **instrument symmetry** — coding the left's claim
   (`privacy_autonomy`) as a family but the right's as a residual tag would make the instrument ideologically
   asymmetric in a study *about* partisan framing (a construct-validity problem, not generosity).
3. **Cross-coding κ → PILOT BEFORE LOCKING**, reusing the stance harness. ~60–100 paragraphs oversampling
   reproductive + LGBTQ; stress the `equal_protection` ↔ `empowerment`(women's-rights) and `privacy_autonomy`
   ↔ `empowerment` seams with seeded hard cases (same-sex marriage, parents' rights, abortion-access-for-poor);
   triage codebook-first. **Named fallback:** if κ drags after revision, merge `privacy_autonomy` +
   `equal_protection` → one `constitutional_liberty_equality` family (last resort — sacrifices the
   liberty-vs-equality finding).
4. **Stance axis → RESOLVED NEGATIVE (2026-07-04): the 3-way field does NOT ship.** The piggybacked
   `assert-defend / contest-deny / neutral-mention` field scored 88% on the tuned 128-label gold but failed
   out-of-sample validation (ext3: 44% agreement, Cohen κ = 0.20, contest precision 0.18, best 2-way collapse
   κ = 0.24) — it marks "contest" on any ban/restriction/violation in the *events*, ignoring the paragraph's
   *voice*. Retracted from all findings; see the 2026-07-04 changelog entry. All primary claims stay framed
   as **salience of the rights frame** — which was always the plan, so nothing family-based depends on this.
5. **Carried v0.1 items:**
   - `other` sub-types → **free-text note now, enum later** (don't invent categories before seeing what the
     constitutional layer leaves in the *true* residual).
   - Political-imprisonment ↔ fair-trial "why vs. how" → **confirm as-is.**
   - Worker discrimination workplace-only → **confirm** — v0.2 makes it *cleaner* (general discrimination now
     has a home in `equal_protection`, so the ugly v0.1 "empowerment-or-other" routing is gone).
   - Real pilot paragraphs per family → **harvest from the pilot** as gold seed + few-shot (mechanical).

**Still genuinely for Nisbet (the two gating calls):** Q1 (does the funding commitment allow the hybrid) and
Q2 (bless `right_to_life` as a family). Q3–Q5 are ours to resolve empirically via the pilot.

---

*v0.3 keeps all four CIRIGHTS families and the v0.2 constitutional residual intact; it adds the four
pilot-round-1 boundary rules (§3 gate, §5j–m) with no label changes. Still a DRAFT: do not run full-corpus
classification until Nisbet signs off on Q1–Q2 and the pilot κ clears Q3. Revised codebook-first against
test coding (master plan §7).*
