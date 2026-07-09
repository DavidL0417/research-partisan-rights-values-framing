# Codebook Changelog

Every version of the rights and affected-party codebooks + prompts, with the reason for each change.
Newest first. (Required by the methodology: codebook + prompts are versioned — master plan §5/§7.)

---

## affected-party arm AUDIT — reproducibility scaffolding + doc fixes · 2026-07-06

Independent audit of the affected-party arm (numbers re-derived from scratch + a 5-dimension verified
sweep). **Verdict: every headline number reproduces exactly** — all party-share gaps (women 66.7/48.5,
unborn 6.3/24.5, LGBTQ 71.0/44.4 & 13.1/36.2, imm 51.6/48.7 & 10.8/14.2), the outlet-clustered z's, the
6/7/10/27 unborn bin-cliff, all 8 matrix cells, and validation (mini exact .70 / κ .655 / macro-F1 .656;
nano κ .469 / macro .507; per-label F1s; `unspecified` P1.00/R.17). A flagged "matrix raw-pooling inflates
shares 20–42pp / top-parties flip" was **refuted** — inverse-probability weighting moves every share ≤4pp
and flips no top party (families are issue-concentrated). Fixes shipped:
- **New reproducers** (closing the gap that no committed script built the Stage-2 input or computed the
  §5–6 inference): `src/build_affected_slice.py` (regenerates `affected_slice/instances.json` from the
  rights slice; verified 0 drift) and `src/affected_slice_stats.py` (party-share gaps, two-proportion +
  outlet-clustered z's/CIs matching `rights_slice_cluster_check.py`'s method, the bin-cliff, and the
  matrix raw-vs-population-weighted robustness). §9 reproducibility table updated to list both.
- **macro-F1 basis stated** (0.66/0.51 are macro over the 8 labels with ≥5 gold positives — the per-label
  panel's basis; naive all-label averaging gives 0.57–0.62). Fixed in findings/paper/figure caption.
- **§5.2 evidence counts relabeled** as stems (`child*`=72, `parent*`=56, `girl*`=46; `women`=77 plural).
- **`fig_matrix` raw-pooling disclosed** in caption + code comment (robust ≤4pp, per `affected_slice_stats.py`).
- **Stale "v0.1" labels → v0.2** in the classifier docstring + coder UI. The `apv03` SYSTEM prompt keeps
  its historical "v0.1" token by design (with a code note) so the locked apv03 tag→prompt correspondence
  is preserved — the rules it encodes are v0.2.
- **Synthesis DEFERRED, not lost:** the cross-arm synthesis doc was deleted on purpose (write it after the
  affected-party paper, so all three arms sit on equal footing). Findings §4b reframed as deferred internal
  findings; the §4b/synthesis clustered z's remain one-off (to be recomputed when the synthesis is written).

---

## CROSS-ARM SYNTHESIS + value↔party figure · 2026-07-06

Joined the three arms at article/paragraph level (`affected_slice` ⋈ `pvd_scores`); all new claims
outlet-clustered (B=3,000). **Findings:** ① the 3 instruments cohere — value emphasis tracks protagonist
(security↔migrants z=11.5, tradition↔unborn z=3.1 / religious-orgs z=4.8, benevolence↔women z=8.4,
universalism↔LGBTQ z=4.4); ② **tradition puzzle resolved** — it failed the values-arm pole test because
it's protagonist-LOCAL (unborn, religious orgs), not pole-wide; ③ **two architectures** — left more
single-protagonist-concentrated (entropy ΔH repro −0.106 z=−2.6 / lgbtq −0.111 z=−3.5; imm null), right
distributes (adds counter-protagonists); ④ **portable right protagonist** — women/girls/children ~19% in
BOTH repro & lgbtq (import z=−8.7), left's is issue-locked; even shared `affiliation` splits (left=doctors
30%, right=religious 8%); ⑤ immigration null is deep — identical rights-family mix among migrant-centered
paragraphs both poles. New figure `src/build_fig_affected.py::fig_values` → `affected_values.svg`; matrix
figure gained a pole-lean chip. Synthesis: `paper/7.6 - Cross-Arm Synthesis — Framing Architectures.md`.

---

## affected-party STAGE-2 SLICE COMPLETE + analysis + figures · 2026-07-06

**Run:** gpt-5-mini + apv03 on all 6,345 pooled rights-positive paragraphs — 6,345/6,345, 0 errors,
evidence-guard flags 0.8% (vs nano's ~17% on rights labels). Survived an app-restart kill at 3,440 via
the new `--checkpoint`/resume path (atomic partial writes; resume verified idempotent).

**Findings (prelim, salience-of-the-party):** ① repro scissors has a human mirror — left centers women
66.7/48.5 (clustered z +4.1), right centers the unborn 24.5/6.3 (clustered z −5.2; a hard-right cliff
6/7/10/27% by bin; the right ADDS the fetus rather than dropping the woman); ② LGBTQ protagonist swap =
the arm's largest effect — left centers LGBTQ people 71/44 (z +9.5), right recasts onto status groups
36/13 (z −9.9; right's evidence: women/children/parents/girls); ③ immigration protagonist hypothesis =
NULL (both poles center migrants ~50/49; the divide is whether rights framing is used, not whose story);
④ family × party cross-tab: pa→women 61%, ep→LGBTQ 59%, rtl→unborn 79% (near-definitional, disclosed),
justice/pi→migrants, other→public_state 38% (the sovereignty residual found its holder — both
provisional labels empirically vindicated). Full record:
`paper/7.6 - Affected-Party Arm — Preliminary Findings (slice).md`; figures
`outputs/figures/affected_{who,matrix,validation}.svg` (+ `results/affected_prelim_figures.html`) via
new `src/build_fig_affected.py`.

---

## affected-party ext1 LOCKED · per-label gate · MODEL ESCALATION nano→mini · Stage-2 slice launched · 2026-07-06

**ext1 LOCKED** (David approved). **Combined gate table (apv03, n=132): nano exact 54%, κ 0.47,
macro-F1 0.51** — below the rights-arm bar (.69), with two analysis-threatening failures: `unspecified`
never predicted (F1 0.00 → forced-party share inflation) and cnt→status_based confusion ×6 (sits
exactly on the LGBTQ trans-people-vs-parents contrast). **Per the locked per-task escalation policy,
tested gpt-5-mini with the same prompt on the same gold: exact 70%, κ 0.66, macro-F1 0.66** — pilot
79% (κ 0.75) / ext1 57% (κ 0.50); status .81, cnt .81 (the cnt→status confusion gone), vs .77,
protest .77, unborn .74, public_state .64; residual: `unspecified` under-recall (P 1.00 / R .17,
disclosed caveat) and muddy individual/affiliation (small n). **Mini ADOPTED for the affected-party
stage** — third per-task bake-off, second mini win (families→nano, stance→mini, party→mini).

**Stage-2 slice run LAUNCHED:** gpt-5-mini + apv03 on all 6,345 pooled rights-positive paragraphs
(`data/processed/affected_slice/`, gitignored; ~$8). Gold-article overlap 132/6,345 with
prompt-exposure only on the pilot 78 (1.2%, disclosed). Analysis next: ideology × issue × party +
rights-family × party.

---

## affected-party GOLD LOCKED + apv03 + ext1 (rare-label enrichment, out-of-sample) · 2026-07-05 (late)

**Pilot gold LOCKED:** David approved the full 78-item answer key (borderlines #28 #31 #34 #47 #52 #59
#62 #64 #70 #77 reviewed). Provenance stamped in the file.

**Prompt apv03** (tuned on the locked 78 — overfitting guard: no further pilot iteration): speaker/actor
≠ party hardened with worked negatives; individual gated on which-group-does-this-person-instantiate;
pronoun/generic-'they' referent resolution; DEVELOPS-beats-QUOTES for multi-claim paragraphs; 4 routing
precedents (birthright children→vs, membership orgs→affiliation, protest performers→protest_context,
boilerplate→unspecified). On the pilot-78: 44/78 (κ 0.47) ≈ apv02's 45/78 — flat on the tuning set
(fixed cnt recall .33→.53, broke unspecified) — decision deferred to out-of-sample.

**ext1 drawn + co-coded (54, `sample_affected_ext.py`, seed 48):** label-enriched for the starved labels
(affiliation/public_state/other/protest/individual pools via text+s1 seeds; NOT representative; pilot
articles excluded → doubles as the apv02-vs-apv03 out-of-sample test). Co-coded blind by Claude Fable 5
under v0.2 → `affected_ext1_gold.json` (draft, PENDING DAVID). Rare-label power gained: public_state
0→13, affiliation 1→4, individual 3→6, protest 5→8; `other` still 2 (genuinely rare — worker precedent).
**Out-of-sample verdict: apv03 27/54 (κ 0.43) BEATS apv02 22/54 (κ 0.34) → apv03 is the running
prompt** (the pilot flatness was tuning-set illusion). Persisting model gaps for a future apv04 (needs
ext2 to validate): individual over-call (12 pred vs 3 gold), unspecified never predicted, protest recall
0 (deportation-for-protest routed to vs), unknown over-use. More upstream flags: boilerplate leak #2,
issue-tag FPs (#16 Titan, #25 gun/Rahimi, #42 Fauci), repeated s1 evidence-from-elsewhere.

---

## affected_party_codebook.md v0.2 + prompt apv02 + FULL-78 DRAFT GOLD · 2026-07-05 (late)

**Round 1 scored:** David's blind pass 1 (#1–20) vs apv01 = **11/20 exact, κ 0.46**; per-item
adjudication in the triage doc — **all adjudications + 8 rule changes APPROVED by David**.

**Codebook v0.2 (labels unchanged):** born-alive ruling (§4.7 — `unborn` = the rtl claim-holder incl.
born-alive abortion survivors; resolves the v0.1 §4.7↔§5c conflict in favor of stage-1 alignment);
compound woman+fetus → status_based (§5h); "chose life" → the chooser (§5i); protest-basis beats
identity (§5j); context referent-resolution required before `unspecified` (§3.2); `other` never a
fallback for named persons (§4.1); trap-item rule (§5k); evidence must name the party (§3.5).
**Prompt apv02** synced (+ anti-status_based-default check order — apv01's dominant error: status_based
over-called at 0.25 precision on the 20); coder ⓘ panels synced.

**Full-78 draft gold** (`affected_pilot_gold.json`, prefill v1): #1–20 = pass 1 with approved
adjudications; **#21–78 co-coded by Claude Fable 5 under v0.2** (blind to pole/kind; article context
for referent resolution only; every evidence span machine-verified verbatim; per-item why-rationales)
— **PENDING DAVID'S REVIEW** via the rebuilt coder answer key. Distribution: status 23 / vs 15 / cnt 15
/ unborn 8 / unspecified 7 / protest 5 / individual 3 / other 1 (a corporation — Disney) / affiliation 1.
More upstream flags from the co-coder pass: cookie-consent boilerplate leaked into the corpus (#77,
segmenter filter), 2 more issue/frame mismatches (#55), repeated stage-1 evidence-from-elsewhere and
movement-label over-calls (#44 #45 #51 #75 #78 — pv06 list). **apv02 vs draft gold: 45/78 (58%),
κ 0.49** — model still over-calls `individual` (P .25; codes SPEAKERS as parties: #58 #78), under-recalls
cnt (.33), misuses unspecified both directions; apv03 material once the gold locks.

---

## affected-party PILOT HARNESS built + LLM dry-run (apv01) · 2026-07-05

**What:** the rights-pilot playbook applied to stage 2. ① `sample_affected_pilot.py` → 78 instances
from the pooled slice's rights-positive paragraphs (58 random stratified issue×pole + 20 label-seeded
hard cases: dual_claim woman/fetus, rtl_only, parents_rights, public_state, protest — 2 per theme per
pole, all filled; seed 47; instances carry stage-1 families+evidence with the retracted stance field
STRIPPED). ② `build_affected_pilot.py` → `results/affected_pilot_coder.html` (blind single-label coder:
11 labels with ⓘ codebook panels, stage-1 claims shown per card, evidence+confidence, autosave/export;
functionally smoke-tested in a headless browser — single-label toggle, evidence gating for
unspecified/unknown, info panels, localStorage round-trip all pass; David's coding is CLEAN — no
prefill). ③ `affected_party_llm.py` (nano pinned, prompt `apv01`, codebook-v0.1 rules: affected≠actor≠
speaker, exemplar rule, identity-beats-status, fetus-never-children, salience-not-sympathy; input =
paragraph + article + stage-1 labels; `evidence_in_para` guard) — **dry-run on all 78: 0 errors, all
11 labels used** (status_based 27, vulnerable_situations 13, cnt 9, unborn 6, individual 5 ⚠ watch the
exemplar rule in triage, unspecified 5, other 5, affiliation 3, public_state 2, protest 2, unknown 1);
guard-flag 14/78 (18%, rights-arm ballpark). LLM labels are PROVISIONAL — David's blind pass 1 is the
benchmark; divergence triage next (the cbv03 pattern).

---

## affected_party_codebook.md — v0.1 · 2026-07-05 · DRAFT (arm started)

**What changed:** first draft of the affected-party codebook (`affected_party_codebook.md`), the stage-2
instrument ("whose right is at stake") run only on rights-positive paragraphs. Core = the locked
2026-06-18 design: **single-label**, **Individual + 5 HURIDOCS Micro-thesaurus-23 group buckets**
(affiliation_based, status_based, characteristics_not_tolerated, vulnerable_situations, protest_context),
descriptors as in-codebook examples; + residuals `other` / `unspecified` / `unknown`.

**v0.1 additions (provisional, reversible):** two labels where HURIDOCS — a state-repression-victims
taxonomy, like CIRIGHTS — is blind to the right's protagonists: **`unborn`** (the right_to_life
claim-holder) and **`public_state`** (citizens/communities/taxpayers/crime-victims-as-class; the state as
claim-holder). Same instrument-symmetry rationale as right_to_life-as-family (rights codebook §7.2): a
study of partisan framing cannot measure the left's protagonists precisely while dumping the right's into
`other`. Both collapse mechanically to `other:*` if rejected. **Parents** routed as an explicit
status_based example (not a label). Key rules: affected party ≠ actor ≠ speaker; exemplar individuals
code as their group; identity-vs-status tie-break; fetus is never "children" (§5c — count the claim
without endorsing it); stage-2 sees stage-1 labels + evidence (error propagation disclosed).

**Also (same date, rights arm):** wave-2 slice supplement drawn + classified for affected-party
statistical power — 9,550 new paragraphs, rate-adjusted per cell (imm 2400L/3400R, repro 850/900, lgbtq
950/1050, seed 46, wave-1 + gold articles excluded) targeting ~1,000 rights-positive per issue×pole cell
(wave 1 left immigration at 313/246 — party-share gaps under ~9–12pp undetectable). Same pinned nano +
pv05 so the waves pool → **pooled slice = 15,549 paragraphs, 6,345 rights-positive (≥1,009/cell), 580
outlets** (`src/rights_slice_data.py` is now the single loader for all slice consumers). Pooled re-analysis
same day: every wave-1 finding held, z's tightened (scissors 10.3/10.1; clustered 7.1/4.2); figures,
word-skew pages, and all three rights docs updated to pooled numbers.

---

## rights STANCE stage — split into a second-stage classifier (sv01→sv02) + per-stage model escalation · 2026-07-04

**What changed:** stance is no longer asked of the family classifier. New `src/rights_stance_llm.py`:
one narrow call per (paragraph, family, evidence-span) label, judged **relative to the claim in the
evidence span**, with a 3-step decision procedure (contest checklist: restriction-justification,
citation-to-attack, scare quotes, unrebutted move-against; attributed-positions-count; narrowed
neutral). sv02 adds the **dominant-voice guard**: stance follows the paragraph's *handling*, not the
*events* — a violation recounted by victims/advocates is assert-defend, not contest.

**Why (triage cause: prompt/architecture):** 186-gold confusion matrix showed single-stage stance at
73% with contest-deny R=0.33 and neutral P=0.31 (the model neutralizes attributed advocates). A
single-prompt fix attempt (pv06, discarded) bought stance 73→78% but cost family accuracy (ext1 exact
70→61%) — stance rules crowd out the primary task. Architecture follows the values arm: counting and
stance auditing are separate instruments.

**Evidence (128 gold stance labels, conditional on gold family):** nano single-stage 73% → nano sv01
72% (contest over-fires on violation *events*: P 1.00→0.38) → nano sv02 77% → **gpt-5-mini sv02 88%**
(assert P .89/R .99; contest P .77/R .62; neutral P .87/R .59). **Per-stage escalation: mini REJECTED
for families (worse everywhere) but ADOPTED for stance** — model choice is per-task, validated
per-task. Caveats: ~5 gold quotes appear as in-prompt examples; out-of-sample validation (ext3) pending.

**⛔ 2026-07-04, ext3 — STANCE AXIS RETRACTED (the 88% was overfit).** Out-of-sample validation on 54
fresh slice labels (never seen by the prompt; stratified to oversample contest; co-coded blind by the
Fable co-coder, PENDING David review) gives **44% agreement, Cohen's κ = 0.20, contest precision 0.18**
(4/22 model-contest labels truly contest) — vs 88% on the tuned gold. Best 2-way collapse κ = 0.24.
Failure mode: the model marks "contest" whenever a ban/restriction/violation appears in the *events*,
ignoring the paragraph's *voice* (bare statute reports and victims-recounting-violations both mis-read
as contest) — inflating the slice's right-pole contest rate ~5.5×. **Codebook decision #4 ("piggyback a
stance field, let pilot κ decide if it ships") is resolved in the negative: the 3-way stance field does
NOT ship as a measurement.** All claims stay framed as *salience of the rights frame* (always the primary
framing). Family axis unaffected (never used stance). Lesson: the sv02 gains were fit to the gold; only
out-of-sample testing exposed it — the validation protocol worked. Files: `rights_ext3_stance_gold.json`,
`rights_ext3_stance_instances.json`. `rights_stance_llm.py` retained (may support a future coarser
construct) but its output is not used for findings.

---

## rights prompt — pv05 (prompt-only; codebook stays v0.3) + model escalation test · 2026-07-04

**What changed (in `src/rights_llm.py` SYSTEM, tag `pv05`):** physical_integrity recall fixes from the
ext1 validation — ① narrated-state-violence rule (the outlet's/a source's narration of state violence IS
an implicit claim: disappearances, torture allegations, deaths/abuse in custody); ② **disappearance
routes to physical_integrity, not justice** (the missing-process side is a separate justice label only if
separately voiced); ③ shackling/restraint described as mistreatment → pi at low-to-medium (bare
procedural restraint = rights-negative); ④ trafficking victims' abuse → worker AND physical_integrity.

**Why (triage cause: prompt):** ext1 exposed pi recall 0.36 — the model under-called narrated state
violence and misrouted disappearance claims to justice.

**Evidence:** regression on the known 132: pilot unchanged (78%/0.79); ext1 63→70% exact, stance 74→88%;
per-family pi F1 .50→.64, justice .83→.89 (misroute fps removed), modest pa/ep precision cost. **True
out-of-sample validation (ext2, 54 pi-heavy items drawn AFTER pv05 was written): 65% exact, Jaccard
0.73** — pi precision .94 held (crime-narrative / colloquial-'disappeared' traps correctly NEG'd), recall
0.53 (the misroute partially persists: pv06 candidate, requires an ext3 to validate — parked, diminishing
returns). Grand combined (n=186): justice .85, privacy_autonomy .75, pi .68, macro-F1 .69; full table in
the triage doc addendum 4.

**Model escalation tested and REJECTED (per the locked cheap-first policy):** gpt-5-mini, same prompt,
all 186 gold — worse on family sets on every set (pilot 76 vs 78; ext1 **48 vs 70**; ext2 61 vs 65;
better only on stance agreement). Replicates the stance-track finding (2026-06-25). **gpt-5-nano-2025-08-07
stands as the rights-arm classifier.**

---

## rights prompt — pv04 (prompt-only; codebook stays v0.3) · 2026-07-03

**What changed (in `src/rights_llm.py` SYSTEM, tag `pv04`):** the full-78 punch-list — ① a
commentary/labels/narratives block (culture-war invective, personal narratives, representation talk,
endorsements, and PROGRAM LABELS like "pro-life legislation" are not claims; named right as passing
referent → at most low confidence); ② parents'-rights rule made explicit (always privacy_autonomy, never
empowerment); ③ contest-side STANCE discipline (restriction-justification side = contest-deny, never
assert-defend); ④ statute/bill-content rule (what a law bans names the family even in neutral report).
Per-family **F1** added to the report.

**Why (triage cause: prompt):** full-78 validation vs the locked gold showed the model's residual errors
were commentary over-calls (empowerment P=0.29), the parents'-rights routing slip, stance flips on
contest-side items, and program-label false positives.

**Evidence (before → after, gpt-5-nano zero-shot vs locked gold, n=78):** exact set-match **72% → 78%**,
Jaccard **0.73 → 0.79**; privacy_autonomy F1 **0.88** (P .83/R .95), equal_protection F1 **0.86**
(P .90/R .82); paragraph-unit guard 5/50 labels. Stance on shared labels 79% → 69% (more shared labels,
36 vs 33; small-n noise). **Known tension logged for a future codebook example:** the statute-content
rule vs the ban-as-background NEG rule (#62 statute text = privacy_autonomy vs #69 heartbeat ban cited in
abortion statistics = NEG) — the discriminator is whether conveying the restriction IS the paragraph's
point. **Stopping prompt-tuning here** — further iteration on the same 78 items would overfit; remaining
weak spots (empowerment F1 .50; worker/physical_integrity/justice with ≤2 gold positives) are a GOLD
POWER problem, to be fixed by extending the gold via the same LLM-assisted protocol, not by prompt edits.

---

## rights_codebook.md — v0.3 · 2026-07-03 · DRAFT (pending Nisbet sign-off)

**What changed:** four boundary rules from the pilot round-1 divergence triage, **no label changes**:
- **§3 claim-not-topic gate** (+ §5j): a family label needs an actor/argument in the paragraph making or
  contesting a claim — being *about* a rights-adjacent domain is not enough. Worked negatives added (labor
  reform description, book-in-libraries, horse-race/logistics).
- **§5k contest-side rule:** a paragraph voicing the *justification for restricting* a claim invokes the
  restricted claim's family, stance = contest-deny (canonical: trans-sports-ban signing statement "ensures
  fairness and safety in women's sports" → equal_protection contest-deny).
- **§5l states'-rights routing:** government-as-rights-holder claims ("Texas' right to act independently")
  → `other` (note "states-rights"), never a person-rights family.
- **§5m fight-about-the-right:** a dispute over whether a right exists/applies IS rights framing — code the
  disputed family + contest-deny/neutral-mention, not `unknown`.
- Minor: §4.7 implicit-personhood example ("protects every child" **at the March for Life** → right_to_life,
  low conf; same words elsewhere → no label); §3.5 evidence spans must be **verbatim**.
- **Prompt synced:** `src/rights_llm.py` SYSTEM updated to match (tagged `cbv03`; output filenames carry the
  tag so runs against different codebook versions never collide).

**Why (triage cause: codebook design + prompt):** first human-vs-LLM round (David's pass-1 #1–20 vs
gpt-5-nano zero-shot) landed at 3/20 exact family-set match, Jaccard 0.27 — but the divergence was
four systematic patterns, not noise: human over-called topic-not-claim (~6 items) and slipped family
routing (~4), the LLM missed the contest side (equal_protection recall 0.14), and four genuine gaps had no
rule (states' rights, implicit personhood, fight-about-the-right, paraphrased evidence). Adjudications
approved by David 2026-07-03.

**Evidence:** per-item adjudication table in
[7.3 - Rights Pilot — Divergence Triage (first 20).md](<../7.3 - Rights Pilot — Divergence Triage (first 20).md>);
human pass 1 = `data/pilot/rights_pilot_labels_pass1.json`; LLM round 1 =
`data/pilot/rights_pilot_llm_gpt-5-nano-2025-08-07_zeroshot.json`. Before/after agreement lands with the
v0.3 recode (David redoes #1–20 + finishes the 78, LLM re-runs with the synced prompt).

---

## stance_codebook.md — v0.2 · 2026-06-24

**Two-axis redesign + blind coding** — the product of the pilot's *first* instance (ABC News, LC, "Critics of
these restrictions argue…"). The coder hit two problems v0.1 created, both now fixed.

**What changed:**
- **Stance and voice split into two independent axes.** v0.1's single 5-way label forced a false either/or:
  an attributed critique is *both* `oppose-critique` (valence) *and* `quoting-other-side` (voice). Now:
  - **Axis 1 — Stance toward the value:** `endorse / oppose-critique / neutral-reference / exclude`.
  - **Axis 2 — Voice:** `outlet's own framing / attributed to a quoted source`.
  `quoting-other-side` is **retired** as a stance; "attributed" is its replacement on Axis 2.
- **Coding is now blind to outlet / bin / pole.** The coder reasoned "the LC tag means I should pick
  oppose" — which is **circular** (the audit must read stance from the text, then compare to pole). The tool
  now hides the publisher; pole is rejoined post-hoc via uuid.
- **The own-side/other-side problem is retired.** PFLAG (the quoted critic) is the LC outlet's *own* side, so
  "other-side" was a misnomer. We now record only attributed-or-not, which is pole-independent and text-readable.

**Why (triage cause: codebook design):** v0.1 conflated two orthogonal dimensions and left the outlet visible,
inviting circular labeling. Both surfaced on instance #1 — exactly what the pilot is for.

**Evidence (the disagreement that prompted it):** "*Critics of these restrictions argue [they make instruction
impossible],*" PFLAG told ABC News — correctly `oppose-critique` (valence) **+** `attributed` (voice); v0.1
forced a choice between them.

**Still open (→ v0.3):** how attributed instances count in the final salience-correction; mixed valence (5th
label?); neutral↔endorse/oppose threshold; exclude-by-type; real pilot paragraphs as few-shot examples.

---

## stance_codebook.md — v0.3 · 2026-06-24

**Consolidation + two boundary sharpenings from the gpt-5-nano dry-run.** `src/stance_llm.py` applied the
codebook to the 20-instance human gold via gpt-5-nano-2025-08-07.

- **Initial: 50% stance / 80% voice.** Disagreements clustered on (a) the neutral↔endorse threshold and
  (b) the exclude/proper-noun gate. Added:
  - **§4.0** — operational endorse/oppose-vs-neutral test: needs an evaluative signal *or* a quoted source's
    clear position; otherwise `neutral-reference`.
  - **§4.4** — stricter, **occurrence-scoped** exclude checklist (proper names, actor-labels, homonyms — only
    when the *triggering occurrence* is one).
- **Two prompt-precision bugs found + fixed mid-iteration** (also corrected in the codebook so they stay in
  sync): (1) "reporting a position = neutral" wrongly neutralized *attributed criticism* (contradicted §6h) →
  "a quoted position counts"; (2) exclude fired when a proper name appeared *elsewhere* in the article →
  occurrence-scoped.
- **Result: 50% → 70% stance (14/20).** The remaining 6 disagreements are mostly **gold-shakiness** (model
  arguably right: #13 lifesitenews condemns "defiance"→endorse-tradition; #17 "protect Joe Biden" sarcasm→
  neutral) or **genuinely-hard reassigned terrain** (#19 same-sex marriage). I.e. gold-noise-limited, not
  prompt-limited → gold reconciliation is the next step, not more prompt tweaks (avoid overfitting to 20).
- Prompt is kept in sync with this codebook in `src/stance_llm.py`. Model snapshot to pin once reconciled.

---

## stance_codebook.md — v0.2.3 (clarification) · 2026-06-24

**De-politicize coding + plain-language value anchors** — 4th and biggest pilot-coding issue: the coder found
"stance toward the abstract value" genuinely unanswerable for topical tokens ("what does it mean to *endorse*
the word *marriage*?") and spiraled into political reasoning ("*protect* is a right-wing tendency, but the tag
is LGBTQ, so is it critiquing LGBTQ?"). Root cause: (a) the construct was framed as an abstraction without
operational anchors, and (b) the §7 at-risk/expected-pole priming invited exactly the political-lean reasoning
that must be kept OUT of coding.

**Clarification (no label change):**
- §7 rewritten from a Schwartz-definition + at-risk-pole table into **"what each value looks like"**: a one-line
  plain gloss per value + concrete *endorse-when* / *oppose-when* cues.
- **Rule: ignore politics, the issue, and the word's pole while coding** (§1 rule 6, §7 warning) — those drive
  *sampling* and our *later analysis*, never a coding decision. The only question is: does the passage make the
  tagged value look good / bad / neither?
- **Incidental tokens → `neutral-reference`** (the "weird to even ask" feeling = the word is a passing referent),
  e.g. "…not to be confused with a same-sex *marriage*."

**Why (triage cause: codebook design):** abstract construct + pole priming made a tractable task feel
impossible. Worked example resolutions: ACLU "protect everyone's rights" → `endorse` universalism (champions
protecting all); Pope "same-sex *marriage*" → `neutral-reference` (incidental referent, no stance on tradition).

**Evidence:** despite the confusion the coder's first pass was mostly sound (nailed both `exclude` cases,
canonical oppose+attributed, sensible `neutral-reference` use, hard marriage cases flagged low-confidence) —
the problem was the *framing's* legibility, not the labels. A clean re-code follows with the new anchors.

---

## stance_codebook.md — v0.2.2 (clarification) · 2026-06-24

**"Citation-to-attack" case** — 3rd issue from pilot coding: a value word in the *other side's* mouth that the
article then rebuts (conservative piece: "The Democrats say X… but that's fake news").

**Clarification (no label change, new §6h):** code the attributed paragraph on its own — voice = `attributed`,
stance = the valence the value carries *within that claim* (usually endorse/neutral). The rebuttal is a
**separate paragraph = separate instance** (voice = outlet's own). Do **not** fold the rebuttal back to mark the
first paragraph `oppose-critique`: **attacking the opponent's claim ≠ opposing the value** (the outlet may share
the value and dispute only the facts — cf. §6a). The `attributed` flag — not the stance label — is what records
that the count isn't the outlet's own endorsement, so `neutral`/`endorse` + `attributed` does not hide the
outlet's hostility.

**Why (triage cause: codebook design):** the coder worried that coding an opponent-attributed value word as
neutral "hides" the outlet's obvious hostility. Resolved by clarifying the division of labor — stance = valence
in the passage; voice = whose mouth — and the value≠opponent principle. Confirms the two-axis design (v0.2) was
the right call: voice carries exactly this.

---

## stance_codebook.md — v0.2.1 (clarification) · 2026-06-24

**Paragraph-intrinsic coding rule** — second issue surfaced by pilot coding: for many procedural/descriptive
paragraphs the coder "genuinely cannot tell" the stance without guessing the article's thesis (and thus the
author) — e.g. a neutral recap of a bill's text or a lawsuit's claims that might be a strawman for the
article's opposing argument.

**Clarification (no label change):** code the paragraph's **own framing**; a face-neutral passage is
`neutral-reference` even if the wider article leans. The full article is context for resolving references and
catching sarcasm **only** — never for importing the thesis onto a neutral paragraph. Rule of thumb: *"if you'd
need to know who wrote it, it's neutral-reference."* Genuinely ambiguous → `neutral-reference` + low confidence
+ note. (Edits: §1 rule 5, §3 step 3, new §6g, §10.)

**Why (triage cause: codebook design / ambiguity):** the unit is the paragraph, but coders were reaching for
article-level rhetorical function — unreliable and not the construct. Paragraph-intrinsic coding is tractable,
reproducible (matters for solo + for the LLM), and honest: "much PVD salience is neutral description" is the
finding, not a failure.

**Emerging finding:** likely plurality of value-talk is paragraph-intrinsically neutral/indeterminate →
salience ≠ stance, made concrete. v0.3 may split `neutral-reference` into confident-neutral vs indeterminate.

---

## stance_codebook.md — v0.1 · 2026-06-24

**First draft (skeleton).** Stands up the **PVD stance audit** coding instrument — validates whether a PVD
value-count reflects the article *endorsing* a value vs merely *referencing/critiquing/quoting* it (the
salience≠endorsement caveat, now Finding 4 in [6.18](<../6.18 - Findings & Next Steps.md>)).

**Built from:**
- The **ValueEval / Touché-23** annotation scheme (borrowed, not built from scratch): Schwartz values +
  *promote/oppose* polarity (Kiesel et al. 2023; Mirzakhmedova et al. 2024).
- The locked stance-audit design (6.18 §Next steps): paragraph unit, 5-value scope, solo + test–retest.

**Key decisions recorded:**
- **Labels:** `endorse / oppose-critique / neutral-reference / quoting-other-side`, plus an **`exclude`**
  gate for false triggers (homonyms/proper nouns/boilerplate) — whose tally doubles as the dictionary's
  *false-trigger rate* (a bonus validity check).
- **Unit = (paragraph, value);** PVD scoring stays article-level (paragraphs roll up by word count).
- **🔑 Code stance toward the VALUE, not the policy/issue** (the crux rule, §5a) — e.g. attacking "abortion
  restrictions" = oppose-critique of *conformity*, not a policy judgment.
- **Value reference** primes the coder with each value's expected pole + the at-risk words from the
  2026-06-24 scan (oversampled; highest stance risk).
- Hard cases written: negation, attribution edge (own-side quotes), endorse-by-attacking-opposite,
  mixed→dominant+flag, sarcasm, false-trigger excludes.

**Open for v0.2 (pilot-first):** own-side approving quotes (quote vs endorse); whether a 5th `mixed` label is
needed; neutral↔endorse/oppose threshold calibration; replace illustrative examples with real pilot paragraphs
(which also seed the LLM few-shot prompt).

---

## PVD values scorer built + known-groups gate PASSED — 2026-06-18

- **`src/pvd_score.py` written** — the values arm of the pipeline. Pure deterministic dictionary count
  (no LLM/API) over the 10 Schwartz values using `ponizovskiy_2020_pvd_refined.dic` (1,068 words,
  0 wildcards). Implements the 5 locked decisions from `6.18 - PVD Values Track Build Brief.md`:
  whole-article scoring, APS (secondary) + RES (primary, mean-centered/ipsatized), exact word-form
  matching (no stemming).
- **Tokenization PINNED:** lowercase → maximal `[a-z]+` runs (apostrophes/hyphens are token boundaries).
  *Reason:* every dictionary word is pure lowercase a-z (verified: 0 hyphens/apostrophes/digits), so this
  costs zero dictionary recall while being fully deterministic. This is the headline tokenizer; lemmatization
  remains a sensitivity check only (not yet run).
- **Scored full Tier-1 corpus:** 188,391 articles in ~55s → `data/processed/pvd_scores.csv`
  (uuid + mbfc_bin/issue/date/outlet + aps_*/res_* per `config.SCHEMA_VALUE_SCORES`). Idempotent full
  re-scan; re-run as-is after Tier-2. Only 26 articles (0.01%) had zero value-words; 0 had W==0.
- **🟢 KNOWN-GROUPS DECISION GATE: 4/4 PASS → values arm VALIDATED.** Mean RES by MBFC bin matches theory:
  left (L/LC) lead universalism & benevolence; right (R/RC) lead security & tradition. Report at
  `outputs/reports/pvd_scores.txt`. *Evidence:* L/LC universalism RES ≈0.0033–0.0037 vs R/RC ≈0.0028–0.0030;
  R/RC security ≈0.0013–0.0018 vs L/LC ≈0.0004–0.0009.

---

## affected-party taxonomy collapse · validation sizing · model lock — 2026-06-18

- **Affected-party label space collapsed to 6 single-label categories** (mirrors rights → 4 families):
  **Individual** + 5 HURIDOCS Micro-thesaurus 23 group buckets (affiliation-based, status-based,
  characteristics-not-tolerated, vulnerable-situations, protest-context). The ~20 specific descriptors (women,
  immigrants, LGBTQ, prisoners, demonstrators, …) become in-codebook **examples**, not labels. *Reason:* keeping
  all ~20 would inflate hand-validation like keeping 30+ CIRIGHTS subrights would. Detailed taxonomy (from the
  Mar-20 Notion methodology note) ported into `6.14 - SURG Methodology.md`.
- **Gold-set sizing = statistical validity, not a round number** — stratify for per-class power (p<0.05 on the
  rarest family/bucket); Mar-6's ~200-gold + ~150-working are a ballpark to confirm, not a target.
- **Classifier model locked:** `gpt-5-nano` default → `gpt-5-mini` only on validation failure → **never frontier**;
  pin the exact dated snapshot. (Fixed the stale "frontier LLM" wording in the methodology.)
- **PVD dictionary** sourced from the authoritative original (canonical Ponizovskiy 2020 refined,
  `data/reference/ponizovskiy_2020_pvd_refined.dic`); `virtus` verified byte-identical — see memory.

---

## issue keyword screen (Stage 1) — v1 · 2026-06-16 + corpus build (steps 1–4)

**Stage-1 recall keyword instrument locked (v1)** in `src/issue_probe.py` and the
**corpus-construction pipeline (steps 1–4) built + run** in `src/build_corpus.py`.

- **Keyword list v1** (immigration / reproductive / lgbtq): added oblique proxies (Title 42,
  Dobbs/Roe, gender-affirming, birthright citizenship, …) and trimmed high-noise bare tokens (visa,
  citizenship, "the border", fetal). **Recall-first by design** — precision is deferred to the
  Stage-2 full-text LLM confirm, so Stage 1 over-includes on purpose.
- **Pipeline** (fb ∪ tw × 2023–2025; nw dropped; MBFC-bin keep L/LC/LB/RC/R; 99%-of-daily engagement
  cut per variant on its own *real* metric; uuid dedup): **9,400,685 scanned → 253,888 unique
  scrape-ready articles** (`data/processed/corpus_scrape_list.csv`).
- Full design, locked decisions, and realized funnel in
  [6.16 - Corpus Filtering & Pipeline Methodology.md](<../methodology/6.16 - Corpus Filtering & Pipeline Methodology.md>).

---

## rights_codebook.md — v0.2 · 2026-07-01 · DRAFT (pending Nisbet sign-off)

**What changed:** Added a citable **constitutional-residual layer** — three new **family-level** labels
(`privacy_autonomy`, `equal_protection`, optional `right_to_life`) anchored in 14th-Amendment doctrine — to
end the improvised routing of reproductive- and LGBTQ-rights framing into `other`. Rewrote §1–§5: revised
§5c/§5d from "flag for Nisbet" to concrete routing; added boundary rules (don't double-file 1st-Amendment
claims already in empowerment; the liberty↔equality split; general anti-discrimination now → equal_protection,
not worker/empowerment; Dobbs contested-frame rule); expanded labels-at-a-glance to 7 families + other/unknown;
updated §7 open questions. **CIRIGHTS four families unchanged.**

**Why (triage cause: codebook design — taxonomy gap):** CIRIGHTS is an international *state-repression* index
with no native home for bodily autonomy/privacy, LGBTQ equality/recognition, or general (non-workplace)
anti-discrimination — 2 of the project's 3 issues, which v0.1 dumped into a large `other` bucket. A 2026-07-01
deep-research pass (18 sources, 23/25 claims adversarially confirmed) found no single instrument dominates on
all criteria and recommended a **hybrid**: keep the CIRIGHTS backbone, add a constitutional residual for the
orphaned issues, and borrow the Policy Frames Codebook / Media Frames Corpus (Boydstun, Card et al.) as
precedent for evidence-anchored, multi-label news-text framing. Kept at **family level** (cases/clauses are
scope cues, never labels) to preserve hand-validation tractability — a sub-right version would recreate the
30+-cell validation problem the original 28→4 CIRIGHTS collapse avoided.

**Evidence:** CIRIGHTS Scoring Manual v2.8 — case-insensitive grep of the 81-page PDF returns ZERO hits for
'abortion / reproductive / privacy / bodily / equal protection / same-sex'; sexual orientation appears only as
the workplace variable `discri_sexuality`. Constitutional anchors: Griswold/Eisenstadt/Lawrence/Obergefell
(the substantive-due-process privacy + equal-protection line); Dobbs (2022) removed abortion's due-process home
→ code as a *contested/adjudicated* frame, not settled law. Implicit-rights-logic rule backed by Brandle (2018,
*Human Rights Review*): news covers rights topics MORE when NOT framed as explicit "human rights."

**Validation cost:** +60–80 gold paragraphs for 2 new families, +90–120 for 3 (~30–40 gold/family).

**Preliminary decisions (2026-07-02, pending Nisbet):** recorded in §7 to unblock a pilot — proceed with the
hybrid (reversible by design); `right_to_life` = coded family (instrument symmetry); pilot the cross-coding
seams before locking (fallback: merge privacy_autonomy+equal_protection); piggyback a 3-way stance field and
let pilot κ decide if it ships; `other` sub-types free-text-now-enum-later. Two calls remain genuinely for
Nisbet: allow the hybrid, and bless `right_to_life` as a family. Next steps in
`7.2 - Rights Arm — Decisions & Next Steps.md`.

**Status:** DRAFT — not locked. Do NOT run full-corpus classification until Nisbet signs off (§7 Q1–Q2) and a
pilot clears the cross-coding ambiguity risk (§7 Q3). v0.1 remains the last approved version (git history).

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
