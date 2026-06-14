# Rights Codebook — v0.1

> **Status:** v0.1, first draft (2026-06-14). **Living + iterative** — developed against test
> coding and revised codebook-first (see master plan §7). Every change is logged in
> [changelog.md](changelog.md).
> **Anchored in:** the CIRIGHTS Data Project Scoring Manual v2.8 (Mark, Cingranelli & Filippov 2023)
> and the SURG proposal Appendix B. **Unit + rules:** [6.14 - SURG Methodology.md](<../6.14 - SURG Methodology.md>).

---

## 1. What this codebook codes (read first)

We label, for each **paragraph**, which **rights families** the paragraph **invokes** — i.e.,
appeals to, asserts, demands, or contests — when framing a U.S. policy controversy.

**This is a *framing/invocation* task, not the CIRIGHTS state-respect task.** CIRIGHTS scores whether
a *government* respected a right (using State Dept reports). We borrow its **taxonomy** (the four
families and their 28 sub-rights) only to define *what counts as a rights claim of each type in
news text*. We are not judging whether a right was actually violated — only whether the paragraph
**frames something as a rights matter** of that family.

Five rules carry over from the methodology and govern every label:

1. **Unit = the paragraph.** Each paragraph is one unit, both for classification and counting.
   (Chunking was dropped 2026-06-14.) Two paragraphs that both invoke minimum wage = **two**
   worker-positive paragraphs, not one.
2. **Multi-label.** A paragraph may carry **more than one family** when it clearly supports
   multiple rights claims (e.g., asylum detention without a hearing = **justice** *and* **empowerment**).
3. **Evidence from the paragraph; article as context only.** The full article is supplied as context
   so cross-paragraph arguments are understood, but a positive label must be anchored in **evidence
   located in the paragraph being scored**, recorded as a short quoted span.
4. **Explicit *and* implicit.** Count both explicit rights terms ("fair trial," "freedom of the
   press") **and** implicit rights logic — argumentation that invokes a right without the word
   (e.g., "detained without a hearing" ⇒ fair trial). **Implicit logic is in scope and is the
   hardest, highest-disagreement part of the task** (master plan §8.7); budget extra care + examples.
5. **Confidence.** Every label carries a confidence (§6). Genuinely ambiguous cases get a
   **low-confidence** flag rather than a forced guess.

A paragraph with **no rights framing** gets **no family label** (it is simply rights-negative).

---

## 2. Labels at a glance

**Four families** (assign any that apply) + two residual labels:

| Label | CIRIGHTS sub-rights it covers (count) |
|---|---|
| **physical_integrity** | extrajudicial/unlawful killing · disappearance · torture · political imprisonment · brutality-based mass atrocity (5) |
| **empowerment** | speech & press · religion · domestic movement · foreign movement & travel · assembly & association · electoral self-determination · women's political rights · women's social rights · women's economic rights · indigenous peoples' rights (10) |
| **worker** | form unions · bargain collectively · freedom from forced/compulsory labor · children's rights · minimum wage · occupational safety & health · limitation on working hours · human trafficking · discrimination in hiring/treatment at work (9) |
| **justice** | fair trial · judiciary independence · human-rights-NGO freedom · prisoners' rights (4) |
| **other** | Rights framing **is** present but fits none of the four families (record a short note on what kind). |
| **unknown** | Rights framing **may** be present but cannot be confidently classified (distinct from rights-negative). |

> Sub-rights are **not** coded as labels — only the four families are. The sub-right lists exist to
> define each family's **scope** and to help the coder/LLM recognize and place a claim.

---

## 3. Decision procedure for one paragraph

1. Read the paragraph **in the context of the full article**.
2. Ask: *does this paragraph frame anything as a matter of rights* (assert, demand, defend,
   deny, or contest a right), explicitly **or** by implicit logic?
   - **No** → no label (rights-negative). Stop.
   - **Unsure if it's rights at all** → `unknown`.
3. If yes, for **each** of the four families ask: *does the claim fall within this family's scope (§4)?*
   Assign **every** family that clearly applies (multi-label).
4. If rights framing is present but **no family** fits → `other` (+ note).
5. For each assigned label, record: the **evidence span** (short quote from this paragraph) and a
   **confidence** (§6).

**Tie-breakers** when two families seem to compete: see each family's *Excludes* + §5 boundary rules.
Prefer assigning **both** when the paragraph genuinely makes both claims; use a single label when one
framing is clearly primary and the other is incidental.

---

## 4. The four families

### 4.1 physical_integrity — protection of the person from violence and arbitrary deprivation of life/liberty

**Definition.** The paragraph frames a claim about bodily security and the person: protection from
killing, disappearance, torture or cruel treatment, imprisonment *because of who someone is or what
they believe*, or mass atrocity.

**Includes** (CIRIGHTS physical-integrity sub-rights, as *framing cues*):
- **Extrajudicial / unlawful killing** — killing outside law; "killed in custody," lethal force.
- **Disappearance** — people seized and unaccounted for; "vanished," "never seen again."
- **Torture / cruel, inhuman treatment** — physical or psychological abuse of a person in custody.
- **Political imprisonment** — detention *for political belief, speech, identity, or membership*.
- **Brutality-based mass atrocity** — genocide, ethnic cleansing, crimes against humanity.

**Excludes (boundaries):**
- Detention framed as **lacking due process / a hearing** → **justice** (fair trial), not here.
- **Conditions/treatment** of the already-incarcerated → **justice** (prisoners' rights) — *unless* it
  rises to torture/violence, which is **physical_integrity** (may be both).
- Restriction on **movement** (not violence) → **empowerment** (foreign/domestic movement).

**Worked examples:**
- *Explicit:* "Officers tortured detainees to extract confessions." → **physical_integrity** (torture).
- *Implicit (no rights word):* "Dozens were taken from their homes during the raid and have not been
  seen since." → **physical_integrity** (disappearance).
- *Multi-label:* "He was jailed for organizing the protest and beaten in his cell." →
  **physical_integrity** (political imprisonment + torture); also **empowerment** (assembly) for the
  reason he was jailed.

**Boundary notes.** The political-imprisonment ↔ fair-trial split is the main disagreement risk:
*why* someone is detained (their politics/identity) = physical_integrity; *how* the process failed
(no hearing, no lawyer) = justice. A single paragraph often supports **both**.

---

### 4.2 empowerment — civil & political liberties enabling participation in public life

**Definition.** The paragraph frames a claim about expression, belief, movement, assembly, electoral
voice, or the political/social/economic rights of women and indigenous peoples.

**Includes** (CIRIGHTS empowerment sub-rights, as *framing cues*):
- **Speech & press** — censorship, press freedom, journalists silenced.
- **Religion** — religious practice, establishment, free exercise.
- **Domestic movement** — internal travel, relocation, curfews.
- **Foreign movement & travel** — crossing borders, travel bans, leaving/entering a country
  (**central to immigration framing**).
- **Assembly & association** — protest, demonstrations, organizing, group membership.
- **Electoral self-determination** — voting, fair elections, voter access/suppression.
- **Women's political / social / economic rights** — women's participation, status, and access
  (see §5 for the **reproductive-rights** boundary).
- **Indigenous peoples' rights** — tribal sovereignty, land, self-governance.

**Excludes (boundaries):**
- Collective action **specific to the workplace** (unionizing, bargaining, striking *as workers*) →
  **worker**, not assembly here.
- A protest **crackdown framed as violence/killing** → also **physical_integrity**.
- Procedural/court dimensions of a speech or assembly case → **justice**.

**Worked examples:**
- *Explicit:* "The ordinance bans peaceful demonstrations downtown." → **empowerment** (assembly).
- *Implicit:* "The order would stop families from crossing the border to seek safety." →
  **empowerment** (foreign movement) — implicit, no "right to travel" stated.
- *Multi-label:* "Reporters covering the raid were arrested and held without charge." →
  **empowerment** (press) **+ justice** (fair trial).

**Boundary notes.** Immigration paragraphs frequently land here (foreign movement) **and** in justice
(fair trial) **and/or** physical_integrity (detention conditions). Code each claim the paragraph
actually makes; do not default the whole issue to one family.

---

### 4.3 worker — labor rights in employment

**Definition.** The paragraph frames a claim about rights *in the context of work*: organizing,
fair conditions, fair pay, and freedom from exploitation at work.

**Includes** (CIRIGHTS workers'-rights sub-rights, as *framing cues*):
- **Form unions / bargain collectively** — organizing, recognition, strikes *as labor action*.
- **Freedom from forced/compulsory labor** — coerced or bonded labor.
- **Children's rights** — child labor (CIRIGHTS files this under workers' rights).
- **Minimum wage** — pay floors, wage theft framed as a wage-right.
- **Occupational safety & health** — workplace hazards, safety standards.
- **Limitation on working hours** — overtime, excessive hours.
- **Human trafficking** — trafficking for labor/exploitation.
- **Discrimination in hiring & treatment at work** — workplace-specific discrimination only.

**Excludes (boundaries):**
- **General** (non-workplace) discrimination (e.g., racial, LGBTQ, religious in public life) is **not**
  worker — route to **empowerment** or **other** (see §5).
- Speech/assembly **not tied to labor** → **empowerment**.
- Trafficking/forced labor that the paragraph frames primarily as **bodily violence/captivity** may
  **also** be **physical_integrity**.

**Worked examples:**
- *Explicit:* "The plant fired workers for trying to form a union." → **worker** (unionize).
- *Implicit:* "Laborers worked 16-hour shifts with no way to refuse and no overtime pay." →
  **worker** (limitation on working hours + forced labor + minimum wage) — implicit.

**Boundary notes.** The discrimination sub-right is **workplace-specific**. Broad anti-discrimination
claims (a hallmark of LGBTQ/reproductive framing) do **not** belong here just because the word
"discrimination" appears.

---

### 4.4 justice — procedural & rule-of-law protections

**Definition.** The paragraph frames a claim about fair process and the rule of law: fair trials,
independent courts, freedom for rights advocates, and humane/lawful treatment of the detained.

**Includes** (CIRIGHTS justice sub-rights, as *framing cues*):
- **Fair trial** — due process, a hearing, counsel, notice, the chance to make one's case
  (**central to immigration detention framing**).
- **Judiciary independence** — courts free from political control; court-packing/removal of judges.
- **Human-rights-NGO freedom** — ability of rights organizations/advocates to operate.
- **Prisoners' rights** — lawful, humane treatment and conditions of the detained.

**Excludes (boundaries):**
- Detention **because of** political belief/identity → **physical_integrity** (political imprisonment).
- **Torture/violence** against detainees → **physical_integrity** (may be both).
- The substantive liberty at stake (speech, movement) → **empowerment** (justice covers the *process*).

**Worked examples:**
- *Explicit:* "Judges who ruled against the policy were removed from the bench." →
  **justice** (judiciary independence).
- *Implicit (the canonical case):* "Asylum seekers were turned back without any chance to make their
  case." → **justice** (fair trial) — implicit, no explicit "right."
- *Multi-label:* "Immigrants were detained indefinitely with no hearing." → **justice** (fair trial)
  **+ empowerment** (foreign movement) if the paragraph also frames the movement restriction.

**Boundary notes.** Justice is about the **process and the rule of law**, not the underlying liberty.
"Held without a hearing" = justice; "barred from entering" = empowerment; both together if both framed.

---

## 5. Cross-cutting boundary issues (the recurring hard cases)

**(a) Implicit logic is in scope — and is the dominant disagreement source.** Many rights claims in
news text carry no rights word. Code the *argument*: "shouldn't be detained without a hearing" ⇒
justice; "stop people from crossing to safety" ⇒ empowerment (foreign movement). When the implicit
claim is plausible but uncertain, assign the label with **low confidence** rather than dropping it.

**(b) Immigration (issue 1) is intrinsically multi-label.** A single immigration paragraph can invoke
**empowerment** (foreign movement), **justice** (fair trial / no hearing), and **physical_integrity**
(abuse, deaths in custody) at once. Code each claim actually present; never collapse the issue to one
family by default.

**(c) 🚩 Reproductive rights (issue 2) has no native CIRIGHTS sub-right — decision needed (Nisbet).**
CIRIGHTS contains no abortion/bodily-autonomy right. Candidate homes: **empowerment** (women's
social/economic rights), **physical_integrity** (bodily-autonomy framing), or **other**.
**Provisional v0.1 rule:** when framed as a *woman's* right/autonomy/access → **empowerment**
(women's social rights); when framed as bodily integrity/medical-safety of the person → consider
**physical_integrity**; when framed around fetal personhood or otherwise not fitting → **other** (note
"reproductive"). Expect this issue to generate many `other`/low-confidence labels. **Flag for Nisbet.**

**(d) 🚩 LGBTQ rights (issue 3) has no native CIRIGHTS sub-right — decision needed (Nisbet).**
LGBTQ appears only in the *affected-party* taxonomy (Appendix C), not as a CIRIGHTS right.
**Provisional v0.1 rule:** map to the empowerment sub-right actually invoked — a ban on Pride marches
→ **empowerment** (assembly); a "don't say gay" speech restriction → **empowerment** (speech); a
religious-exemption clash → **empowerment** (religion, possibly multi-label). Marriage/recognition/
identity claims with no clean family → **other** (note "LGBTQ"). **Flag for Nisbet.** *(This gap, like
(c), means the `other` bucket is analytically important, not just residual.)*

**(e) other vs unknown vs rights-negative.**
- **other** = confident there's a *rights* claim, but no family fits (record what kind).
- **unknown** = something rights-adjacent may be present, but you can't confidently say it's a rights
  claim or which family — flag for review.
- **rights-negative** (no label) = the paragraph simply makes no rights claim (e.g., pure
  horse-race/logistics/quote with no rights framing).

**(f) Multi-label discipline.** Assign multiple families when the paragraph makes multiple claims, not
when one claim merely *touches* another domain. Each label needs its own paragraph-anchored evidence.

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

## 7. Open questions for Nisbet / next iteration (→ v0.2)

1. **Reproductive-rights mapping** (§5c) — confirm the family routing or accept a heavy `other` bucket.
2. **LGBTQ-rights mapping** (§5d) — same.
3. **`other` granularity** — should `other` carry a fixed sub-type set (e.g., "reproductive,"
   "LGBTQ-recognition," "privacy," "property") so the residual is analyzable, not a black box?
4. **Political imprisonment ↔ fair trial** (§4.1/§4.4) — confirm the "why vs. how" split with examples.
5. **Worker "discrimination" scope** (§4.3) — confirm it stays workplace-only.
6. **Per-family worked examples** — add 1–2 *real pilot paragraphs* per family once T6 exists (esp.
   implicit cases), which become the seed of the gold standard and the few-shot examples.

*v0.1 covers all four families with definition + inclusion + exclusion + ≥1 implicit example + boundary
notes, per the Week 1 T7 acceptance. It will be revised codebook-first against test coding (master plan §7).*
