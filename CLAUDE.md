# SURG — Partisan Rights & Values Framing in U.S. News Coverage

Computational social-science project (Northwestern, Prof. Erik Nisbet's CCPP Lab) measuring how
ideologically different U.S. news outlets frame the same policy controversies through **values**
(Schwartz / Personal Values Dictionary), **rights** (CIRIGHTS families, LLM-classified), and
**affected parties** (HURIDOCS, LLM-classified). SURG-funded, summer 2026 (Jun 15 – Aug 9).

## Working agreements (read every session)

- **The methodology + execution plans are LIVING DOCUMENTS — keep them current.** As the project evolves,
  update [6.14 - SURG Methodology.md](<6.14 - SURG Methodology.md>) (the canonical current methodology),
  [6.14 - SURG Weekly Execution Plan.md](<6.14 - SURG Weekly Execution Plan.md>) (the master 8-week plan),
  and the active weekly plan (e.g. [6.14 - SURG Week 1 Execution Plan.md](<6.14 - SURG Week 1 Execution Plan.md>))
  to reflect what actually happened, what changed, and what's next. Check off completed tasks, record
  decisions once made, and revise week boundaries here rather than letting the plan drift from reality.
- **File naming: date-prefixed, no underscores.** Name authored docs `M.DD - Title With Spaces.ext`
  (e.g. `6.14 - SURG Weekly Execution Plan.md`), mirroring David's folder convention. Exception: `CLAUDE.md`
  keeps its name (the harness auto-loads that exact filename).
- **Canonical methodology hierarchy.** The May 18 Notion "Synthesized Methodology" page is the FROZEN
  baseline — do not edit it. `6.14 - SURG Methodology.md` is the local, living successor (single source of
  truth for the current method). Notion is only for sharing snapshots with mentors, not a parallel record.
- **Everything is in git — commit at every checkpoint, don't let changes pile up.** This repo exists to
  track how the project evolves. Make focused commits when a piece of work lands (a program written, a
  codebook version, a plan revised, a decision locked, an analysis re-run, a figure regenerated). See
  [AGENTS.md](AGENTS.md) for the commit discipline + the commit-vs-ignore rules (logs/diagnostics are churn,
  never tracked).
- **Codebook + prompts are versioned.** Record every change in `codebook/changelog.md` with the reason.
- **Two-track discipline.** The only hard dependency is the NewsWhip corpus. Keep data-independent
  work (codebook, scraper, PVD, prompts, validation harness) moving regardless of data status — see
  the master plan's two-track strategy.
- **Scraper design: always include the 3× block auto-skip.** Every scraper we build, anywhere,
  auto-skips a domain after **3 consecutive same-word-count non-ok results** (a bot wall / captcha /
  error page returns the identical page, so the word count repeats) — mark its remaining URLs
  `skipped`/`tier=2` (still recoverable later), reset on any `ok`; genuine short articles vary in
  length so they don't trip it. Attended/solve passes also get a **circuit-breaker** that stops after
  ~3 consecutive domains that won't clear (the IP is flagged — pause and resume, don't keep hammering).
  Make both tunable (`--wall-kill`, `--give-up`). Implemented in `scrape_browser_async.py` +
  `recover_walled.py`; replicate in any future scraper.

## Key files

- `6.14 - SURG Methodology.md` — canonical CURRENT methodology (local successor to the frozen May 18 Notion baseline)
- `6.14 - SURG Weekly Execution Plan.md` — master 8-week plan (the "how")
- `6.14 - SURG Week 1 Execution Plan.md` — current week's detailed execution plan
- `mbfc_05.30_edit_ecn.xlsx` — MBFC ideology reference (6,391 rows; one-hot bins + credibility flags)
- `TextScraper.ipynb` — original scraper (~2-yr-old single newspaper3k pass); **SUPERSEDED** by the
  rebuilt `src/` pipeline (`build_corpus.py` filter → `scrape_driver.py` + `scrape_browser.py` +
  `scrape_browser_async.py` two-tier scrape). Kept for reference only. See the README program index.
- `2501.13802v2_finetuning_example.pdf` — climate-misinformation LLM paper (fine-tuning template)
- `SURG Submission/` — funded proposal + Gantt chart

## Status

- **Blocker RESOLVED (Jun 16):** NewsWhip corpus delivered. Fatima Gaw shared a Google Drive folder —
  **2021–2025**, three subfolders each collected with a different engagement filter (Erik: ~9M articles
  across 5–6 years). Methodology window stays **2023–2025**, so the 2023–25 subset is the analysis target;
  Erik wants metadata-level filtering *before* scraping. No new text-scraper code arrived — Erik's
  "FW: python scraper" is the same ~2-yr-old `TextScraper.ipynb` already in the repo (Fatima only had
  Ayse's NewsWhip + image code, not text).
- **Corpus built:** 9.4M NewsWhip articles → MBFC-binned, issue- + engagement-filtered → **253,888
  scrape-ready URLs** (immigration / reproductive / LGBTQ, 2023–2025, 5 bins). See `src/build_corpus.py`.
- **Scraper built, validated, parallelized:** Tier-1 (`curl_cffi`+Trafilatura, ~81%) + Tier-2
  (logged-in headed `patchright`) + unified resumable driver; 92% pilot retention, pole gap 1.0 pt.
  **Tier-2 now async domain-sharded** (`src/scrape_browser_async.py`, smoke-test validated 2026-06-17).
- **Compute decided (2026-06-17): ALL-LOCAL — GCloud/Quest dropped for scraping.** Parallel Tier-2 makes
  the full run ~half a day on the M4 Pro; a residential IP also clears bot walls a datacenter IP trips.
  See `progress/6.17 - Decision — All-Local Scraping (drop GCloud).md`.
- **Tier-1 COMPLETE (2026-06-18):** full-corpus `curl_cffi`+Trafilatura sweep, **188,381/253,888 retrieved
  (74.2%)**. This is the PRE-Tier-2 picture — bin gaps (LB 50.3%, pole 3.9pt) close after the browser tier
  (pilot: +Tier-2 → 92%, 1.0pt). Tier-2 residual = 65,507 URLs. iCloud: 20GB NewsWhip + `data/processed`
  excluded via `.nosync`+symlink (project lives on the iCloud-synced Desktop).
- **Active / next:** Tier-2 swarm (`scrape_browser_async.py`, **tonight** — headed browser, ties up the
  machine) → NYT babysit (`scrape_driver.py --domains nytimes.com --solve-wait 120`). Then the unstarted
  measurement half (Stage-2 issue-confirm, PVD, rights, affected parties, validation, aggregation) —
  buildable now on the 188K retrieved texts.
- **PVD values track DONE + VALIDATED + RE-RUN ON FULL CORPUS (2026-06-23):** `src/pvd_score.py` built per
  **[6.18 - PVD Values Track Build Brief.md](<6.18 - PVD Values Track Build Brief.md>)** (all 5 locked
  decisions). Originally scored 188,391 Tier-1; **re-run on the full Tier-1+Tier-2 corpus → 222,805 articles**
  (~72s, deterministic, no LLM) → `data/processed/pvd_scores.csv` + `outputs/reports/pvd_scores.txt`.
  **Known-groups: directional gate 4/4, but cluster-robust inference (`src/pvd_inference.py`) = 3/4** —
  universalism/benevolence (left) + security (right) significant; **tradition directionally right but not
  significant** (CI crosses 0); effects small (|d|≈0.05–0.15). Morphological robustness confirmed
  (`pvd_lemma_check.py`: stemming +72% hits, all directions hold). **VALUES ARM COMPLETE + WRITTEN UP** in
  `paper/6.27 - Values Arm — Methodology & Findings.md` (paper rough draft) + figures `values_knowngroups.html` /
  `values_stance.html`. The other arms (rights, affected parties) are the unstarted next half (LLM tracks).
- **PVD word-level diagnostic (2026-06-18):** `src/pvd_word_skew.py` — per-WORD left/right lean (left={L,LC},
  right={R,RC}) for all 1,068 dictionary words: log2 rate-ratio + Monroe et al. "Fightin' Words" log-odds z.
  Single pass emits **4 scopes** (whole corpus + per-issue immigration / reproductive_rights / lgbtq) →
  `outputs/tables/pvd_word_skew[_<scope>].csv` + `outputs/figures/…json`. Confirms the gate is driven by
  specific words (e.g. UN: *rights*/*equality* strongly left; SE: *crisis*/*secure* right; TR: *catholic*/
  *christ* right) while aggregate per-value lean is modest. Per-issue divergence is sharp: *crisis* extreme-right
  in immigration, *catholic* in reproductive, *parents* ("parents' rights") in LGBTQ.
- **PVD beeswarm figures (2026-06-18):** `src/build_word_skew_html.py` (shared template + `build(scope)`)
  renders each scope as a self-contained, openable page → `results/pvd_word_partisan_lean[_<scope>].html`
  (faceted beeswarm + value overview; own light/dark theme, no server). One **named entry script per figure**
  for provenance — `build_fig_overall.py` / `build_fig_immigration.py` / `build_fig_reproductive.py` /
  `build_fig_lgbtq.py` — each a thin wrapper over the shared template (so figures can't drift). Regenerate
  after Tier-2: re-run `pvd_word_skew.py`, then the four `build_fig_*.py`.
- **PVD baseline-then-flip figure (2026-06-18):** `src/build_fig_baseline_flip.py` → `results/pvd_word_baseline_flip.html`
  — per word: a **baseline bar** (overall lean) above **per-issue dots**, so you see when the aggregate *hides*
  a flip (e.g. *crisis* reads right overall but that's only immigration). **Colour = left/right**, **shape = issue**
  (●▲■). 10 curated words (8 flippers ordered by how many issues cross the baseline, + 2 controls); numbers
  derived live from the overall + per-issue CSVs (≥40/side/issue gate). Earlier
  exploratory figures (`build_fig_rotation.py` dumbbell, `build_fig_heatmap.py` grid) were pruned — recover from
  git history if needed.
- **⚠️ Salience ≠ endorsement (decision 2026-06-18):** PVD counts measure which values a text *foregrounds*,
  NOT whether it endorses them (no stance / negation / quotation handling; e.g. left's top conformity word in
  the repro corpus is *restrictions* = critiquing "abortion restrictions"). **Frame all claims as salience for
  now**; build an **LLM stance audit** in the LLM phase. See **[6.18 - Findings & Next Steps.md](<6.18 - Findings & Next Steps.md>)**
  (living findings + next-steps doc) and memory `llm-stance-audit-planned`.
- **RIGHTS ARM — taxonomy pivot + codebook v0.2 DRAFT (2026-07-02):** CIRIGHTS (an international *state-repression*
  index) natively covers immigration but **orphans reproductive + LGBTQ** — no home for bodily autonomy/privacy,
  LGBTQ equality/recognition, or general anti-discrimination. A deep-research pass (18 sources, 23/25 claims
  adversarially confirmed) → **hybrid**: keep the CIRIGHTS 4 families, add a citable **constitutional residual**
  (`privacy_autonomy`, `equal_protection`, optional `right_to_life`; 14th-Amendment anchored) for the orphaned
  issues; borrow the **Policy Frames Codebook** as text-framing method precedent. Codebook bumped to **v0.2 DRAFT
  (pending Nisbet)** — `codebook/rights_codebook.md` (§7 has the preliminary decisions; v0.1 preserved in git).
  **Preliminary decisions + the ordered build plan live in the handoff doc
  [7.2 - Rights Arm — Decisions & Next Steps.md](<7.2 - Rights Arm — Decisions & Next Steps.md>).** Frame all
  claims as **salience of the rights frame**. (memory: `brandle-implicit-rights-citation`)
- **RIGHTS PILOT HARNESS BUILT (2026-07-03) — build steps 1–3 done:** ① `src/segment_paragraphs.py` →
  `data/processed/paragraphs.parquet` (**5,481,263 paragraphs / 222,805 articles**; splitter decision: one
  line = one Trafilatura block = one paragraph, byte-compatible with stance `para_idx`); ②
  `src/sample_rights_pilot.py` → `data/pilot/rights_pilot_instances.json` (**78 paragraphs**, issue × pole,
  repro+LGBTQ oversampled, 4 seeded hard-case themes × both poles); ③ `src/build_rights_pilot.py` →
  `results/rights_pilot_coder.html` (blind multi-label coder: 7 families + other/unknown, per-label
  evidence + confidence + 3-way stance; gitignored; smoke-tested headless; per-family ⓘ codebook panels).
  Nisbet's 2 sign-offs still pending but non-blocking (hybrid is reversible by design).
- **RIGHTS PILOT ROUND 1 + LLM DRY-RUN (2026-07-03):** David coded **#1–20** (pass 1, provisional);
  `src/rights_llm.py` built (gpt-5-nano zero-shot, codebook-v0.2 prompt, multi-label + per-label
  evidence/confidence/stance, blind) and run on all 78. Agreement on the 20: **3/20 exact set-match,
  Jaccard 0.27** — systematic, 4 patterns: P1 human codes *topic-not-claim* (~6 over-calls), P2 human
  family-routing slips (contraception→privacy_autonomy etc.), P3 **LLM misses the contest side**
  (equal_protection recall 0.14 — ban-justification paragraphs), P4 real codebook gaps (states'-rights →
  `other`?, implicit fetal personhood, fight-about-the-right ≠ `unknown`). Per-item adjudications in
  **[7.3 - Rights Pilot — Divergence Triage (first 20).md](<7.3 - Rights Pilot — Divergence Triage (first 20).md>)**
  — **adjudications approved by David → CODEBOOK v0.3 SHIPPED (2026-07-03)**: §3 claim-not-topic gate +
  §5j–m rules, synced across codebook / `rights_llm.py` prompt (`PROMPT_TAG=cbv03`, mechanical
  `evidence_in_para` paragraph-unit guard — round-1 violation rate 5/53 labels) / coder ⓘ panels.
  Re-run vs the 12 adjudicated targets: **5/12 → 8/12 on-target**, all 3 new-rule cases flipped (see
  triage-doc addendum).
- **RIGHTS PILOT GOLD COMPLETE + LOCKED + FULL-78 VALIDATION (2026-07-03, late):** David coded #21–34
  (9/14 vs adjudication, topic-over-calls gone); #35–78 coded by the co-coder under human review →
  `data/pilot/rights_pilot_gold.json` (all 78, per-item why-rationale; coder = browsable answer key,
  prefill v3). **David approved the full answer key → GOLD LOCKED. Provenance (final wording, David's
  call): "LLM-assisted human coding" — David Liu with Claude Fable 5 (Anthropic, `claude-fable-5`,
  max reasoning effort) as adjudicating co-coder; per-item breakdown in the triage doc; state in any
  validation claim/to Nisbet.** gpt-5-nano (cbv03) vs gold: **72% exact set-match, Jaccard 0.73, stance 79%** on shared
  labels; pa P/R .74/.85, ep .69/.82; NEG = 54% of gold. Decision #3 fallback NOT triggered; decision
  #4 stance field viable. **Prompt pv04 shipped same night (changelog): 72→78% exact, Jaccard 0.79;
  privacy_autonomy F1 .88, equal_protection F1 .86; prompt-tuning STOPPED (overfitting guard — don't
  keep iterating on the same 78).** Known gap: worker/physical_integrity/justice have ≤2 gold positives.
  **Next: extend the gold ~40–60 items, targeted oversample of the rare CIRIGHTS families (same
  LLM-assisted protocol, David pre-approved) → per-family F1 with power → Stage-1 plan (gated on Nisbet
  Q1–Q2).**
- **RIGHTS GOLD EXTENSIONS + PILOT PHASE CONCLUDED (2026-07-04):** ext1 (54 enriched items,
  worker/phys-int/justice) coded + **LOCKED** (David approved); found pi recall 0.36 = the model's weak
  spot; **worker framing genuinely rare in this corpus** (4 positives across 186 enriched items —
  finding, not a bug). → **Prompt pv05** (narrated state violence, disappearance→pi routing; changelog):
  pi F1 .50→.64, justice .83→.89 on known 132, no pilot regression. → **ext2 (54, pi-heavy, drawn
  post-pv05 = true out-of-sample; text-dedup in sampler): 65% exact, Jaccard 0.73** — pi precision .94
  held, recall 0.53 (disappearance-misroute persists; pv06 candidate, needs ext3). **GRAND TABLE
  (pv05, n=186): justice .85 (n=41), privacy_autonomy .75 (23), pi .68 (30), equal_protection .65 (14),
  empowerment .57 (10), macro-F1 .69**; NEG ≈ 50% of gold. **Escalation tested + REJECTED: gpt-5-mini
  worse everywhere on family sets (ext1 48% vs nano 70%) — nano stands, replicating stance-track.**
  ext2 gold reviewed + LOCKED by David 2026-07-10 (`results/rights_ext2_coder.html`, borderlines #21 #22 #36 #41 #44).
  **Numbers package for Nisbet READY (triage doc addendum 4). Stage-1 plan gated on Nisbet Q1–Q2 only.**
- **RIGHTS STANCE AXIS RETRACTED (2026-07-04, ext3):** the piggybacked 3-way stance field (assert/
  contest/neutral) **failed out-of-sample validation and is withdrawn from all findings.** Two-stage
  stance classifier (`src/rights_stance_llm.py`, mini sv02) scored 88% on the tuned 128-label gold but
  **44% / Cohen κ 0.20 / contest precision 0.18** on ext3 (54 fresh blind-coded slice labels,
  `rights_ext3_stance_gold.json`, reviewed + LOCKED by David 2026-07-10). Failure: model calls "contest" on any
  ban/restriction/violation in the *events*, ignoring the paragraph's *voice* → inflated contest ~5.5×.
  **Codebook decision #4 resolved negative: stance does NOT ship.** Everything stance-based retracted
  (the "asymmetric contestation" §3, "left ambient/deliberate", etc.); `rights_contest.svg` pulled from
  the figure page. **ALL FAMILY-BASED FINDINGS UNAFFECTED** (they never used stance). Frame everything
  as *salience of the rights frame* (always the primary framing). Lesson = out-of-sample validation
  caught an overfit measurement before the paper; report it as a methods win.
- **RIGHTS STAGE-1 PREVIEW SLICE + FIGURES (2026-07-04):** `sample_rights_slice.py` → **6,000 random
  paragraphs** (1,000/issue×pole, 1/article, gold excluded) classified by nano pv05 (~$1.5,
  `data/processed/rights_slice/`, gitignored). **Preliminary findings (n=6000, CIs tight):** NEG imm
  72% / repro 44% / lgbtq 48%; **coverage gap confirmed at scale — 88% of repro + 80% of LGBTQ rights
  claims need the constitutional layer** (imm 69% CIRIGHTS); **autonomy-vs-life mirror: pa 46.5% left
  vs 32.2% right, rtl 4.9% left vs 15.2% right**. Gold-based stance-by-pole asymmetry did NOT replicate
  (was enrichment composition). Robust to dropping unit-guard-flagged labels (≤5pp). **Three figures
  built** (`src/build_fig_rights.py`, values-arm SVG template): `outputs/figures/rights_{gap,mirror,
  validation}.svg` + `results/rights_prelim_figures.html` — gap+mirror = Nisbet email attachments
  (argue Q1/Q2), validation = one-pager appendix. **Plus the PVD-beeswarm sibling (2026-07-04):**
  `rights_word_skew.py` + `build_rights_word_html.py` → `results/rights_word_partisan_lean[_issue].html`
  (evidence-span words by Monroe log-odds lean, faceted by family, 4 scopes). Texture: *abortion* rides
  privacy_autonomy on the left (z=+2.9) but right_to_life on the right (z=−3.0); *children* is the
  right's privacy_autonomy word (parents-rights) vs the left's *care/access/doctors*; rtl family lean
  2.82× right. Regenerate both figure chains after Stage 1.
- **AFFECTED-PARTY ARM STARTED (2026-07-05):** codebook **v0.1 DRAFT** shipped —
  `codebook/affected_party_codebook.md` (locked 6-label core: Individual + 5 HURIDOCS buckets, single-label,
  stage-2 on rights-positive paragraphs only; + 2 provisional symmetry labels `unborn` / `public_state` where
  HURIDOCS orphans the right's protagonists — the right_to_life lesson applied in advance, both collapsible
  to `other`; parents = status_based example). **Wave-2 rights slice DONE + POOLED RE-ANALYSIS SHIPPED
  (same day):** wave 1 had only 2,722 rights-positive (imm 313/246 — party-share gaps <9–12pp undetectable),
  so +9,550 paragraphs rate-adjusted per cell (seed 46; `--exclude`/`--per-cell` added to the sampler; no
  article overlap), classified with the same pinned nano + pv05 (~$2.5) → **pooled slice = 15,549 paragraphs
  / 6,345 rights-positive (≥1,009 per issue×pole cell), 580 outlets**, loaded via `src/rights_slice_data.py`
  (all slice consumers now read both waves; allocation non-flat → issue numbers pole-balanced, pooled numbers
  population-weighted). **Every wave-1 finding held, z's tightened:** scissors pa 46.9/30.6 z=10.3, rtl
  14.9/5.0 z=10.1 (outlet-clustered z 7.1/4.2, Kish ~13 caveat stands); gap 88/81/70; imm any-claim z=4.4;
  lgbtq ep z=3.3, pa right-lean z=−2.4 (still guard-sensitive). Figures + word-skew pages regenerated;
  paper draft / prelim findings / plain-language docs updated to pooled numbers.
- **AFFECTED-PARTY PILOT HARNESS BUILT + LLM DRY-RUN (2026-07-05, codebook approved by David):**
  ① `sample_affected_pilot.py` → **78 instances** from pooled rights-positives (58 random issue×pole +
  20 label-seeded: dual_claim/rtl_only/parents_rights/public_state/protest ×2×pole, all filled, seed 47;
  stage-1 labels carried, stance stripped); ② `build_affected_pilot.py` → `results/affected_pilot_coder.html`
  (blind single-label coder, 11 labels + ⓘ panels, stage-1 claims shown; headless-browser smoke-tested:
  single-label toggle / evidence gating / autosave all pass; gitignored); ③ `affected_party_llm.py`
  (nano `apv01`) dry-run on all 78 — 0 errors, all 11 labels used, unborn 6 / public_state 2 (provisional
  labels get real hits), guard 18%.
- **AFFECTED-PARTY ROUND 1 + CODEBOOK v0.2 + FULL-78 DRAFT GOLD (2026-07-05, late):** David coded #1–20
  (11/20 vs apv01, κ 0.46); per-item triage in
  **[7.5 - Affected-Party Pilot — Divergence Triage (first 20).md](<7.5 - Affected-Party Pilot — Divergence Triage (first 20).md>)**
  — **adjudications + 8 rules APPROVED → codebook v0.2 shipped** (born-alive→unborn ruling; compound
  woman+fetus→status_based; chose-life→chooser; protest-basis>identity; context referent-resolution before
  unspecified; other≠named person; trap rule; evidence names the party), synced to prompt `apv02` + coder
  panels. **#21–78 co-coded by Claude Fable 5 under v0.2** (blind, context for referents only, evidence
  verbatim-verified, per-item why) → `data/pilot/affected_pilot_gold.json` (draft, prefill v1) + coder
  rebuilt as browsable answer key → **PENDING DAVID'S FULL REVIEW** (borderlines flagged in chat: #28 #31
  #34 #47 #52 #59 #62 #64 #70 #77). apv02 vs draft gold 45/78 (58%), κ 0.49 — model over-calls individual
  (codes speakers), under-recalls cnt; apv03 after gold locks. More upstream flags: boilerplate leak (#77),
  issue-tag FPs (#5 gun / #55), stage-1 movement-label + evidence-from-elsewhere over-calls (pv06 list).
  **Next: David reviews the answer key → GOLD LOCK → per-label F1 with power (extend/enrich rare labels:
  affiliation 1, other 1, public_state 0 gold) → stage-2 slice run on the pooled rights-positives.**
- **AFFECTED-PARTY GOLD LOCKED + apv03 + EXT1 OUT-OF-SAMPLE (2026-07-05, latest):** David approved the
  full 78 → **pilot gold LOCKED**. **apv03** built from the locked-78 error classes (speaker/actor≠party
  negatives, individual gate, referent resolution, develops-beats-quotes, 4 routing precedents) — flat on
  the tuning set (44 vs 45/78, guard: stop pilot iteration) but **wins out-of-sample: ext1 27/54 κ 0.43
  vs apv02 22/54 κ 0.34 → apv03 = running prompt.** **ext1** (54, `sample_affected_ext.py` seed 48,
  rare-label enriched, pilot articles excluded) co-coded blind under v0.2 →
  `data/pilot/affected_ext1_gold.json` **draft PENDING DAVID** (`results/affected_ext1_coder.html` answer
  key; borderlines #4 #9 #14 #20 #28 #32 #34 #35 #40 #41 #46 #49). Power: public_state 0→13, affiliation
  1→4, individual 3→6, protest 5→8; other still 2 (genuinely rare). apv04 punch-list (validate on a
  future ext2): individual over-call, unspecified never predicted, protest→vs misroute, unknown over-use.
  Upstream: boilerplate leak #2 (#54), issue-tag FPs (#16 Titan / #25 Rahimi / #42 Fauci).
- **AFFECTED-PARTY: ext1 LOCKED + nano→mini ESCALATION + STAGE-2 SLICE LAUNCHED (2026-07-06):** David
  approved ext1 → locked. **Gate table (apv03, n=132): nano κ 0.47 / macro-F1 0.51 = FAIL** (unspecified
  never predicted; cnt→status confusion on the LGBTQ contrast) → per the locked policy tested
  **gpt-5-mini, same prompt: κ 0.66 / macro-F1 0.66 = PASS** (status .81, cnt .81, vs .77, unborn .74,
  public_state .64; caveat: unspecified P 1.00/R .17 → slight party-share over-estimates, disclosed).
  **Mini adopted for this stage** (3rd per-task bake-off: families→nano, stance→mini, party→mini).
  **Stage-2 slice running:** mini+apv03 on all 6,345 pooled rights-positive paragraphs
  (`data/processed/affected_slice/`, gitignored, ~$8; 132 gold articles included, pilot-78
  prompt-exposure 1.2% disclosed). Survived an app-restart kill via new `--checkpoint`/resume
  (atomic partial writes) in `affected_party_llm.py`.
- **AFFECTED-PARTY STAGE-2 COMPLETE + PRELIM FINDINGS (2026-07-06):** run clean (6,345/6,345, 0 errors,
  guard 0.8%). **Findings:** ① repro scissors' human mirror — left centers WOMEN 66.7/48.5 (clustered
  z 4.1), right centers the UNBORN 24.5/6.3 (z 5.2; hard-right cliff 6/7/10/27% by bin; the right adds
  the fetus, keeps the woman); ② **LGBTQ protagonist swap = headline** — left centers LGBTQ people 71/44
  (z 9.5), right recasts onto parents/children/girls (status 36/13, z 9.9); ③ immigration = NULL (both
  poles center migrants ~50%; divide is whether-rights-framing, not whose-story — 3 issues, 3 mechanisms);
  ④ family×party: pa→women 61%, ep→LGBTQ 59%, rtl→unborn 79%, other→public_state 38% (both provisional
  labels vindicated). Docs/figures: **[7.6 - Affected-Party Arm — Findings (slice).md](<paper/7.6 - Affected-Party Arm — Findings (slice).md>)**,
  `affected_{who,matrix,validation}.svg` (`src/build_fig_affected.py`), `results/affected_prelim_figures.html`.
  **Next-to-harden list CLOSED 2026-07-10** by the slice-final decision (see the 7.10 bullet below);
  paper-draft integration (the three-arm synthesis) happened 7.6–7.7.
- **AFFECTED-PARTY ARM AUDITED + REPRODUCIBILITY SCAFFOLDING SHIPPED (2026-07-06):** independent
  re-derivation of every number + a 5-dimension verified sweep. **Verdict: all headline numbers reproduce
  exactly** (party-share gaps, outlet-clustered z's, 6/7/10/27 cliff, all 8 matrix cells, validation
  mini κ .655/macro-F1 .656 & nano κ .469/macro .507). A flagged "matrix raw-pooling inflates shares
  20–42pp / tops flip" was **refuted** — population-weighting moves every share ≤4pp, no top flips
  (families are issue-concentrated; the one near-tie is empowerment, already called "plural"). Gaps were
  infrastructural, now fixed: **`src/build_affected_slice.py`** (regenerates the Stage-2 input
  `affected_slice/instances.json` from the rights slice — verified 0 drift; there was no committed
  builder) + **`src/affected_slice_stats.py`** (the §5–6 headline inference — party-share gaps,
  two-proportion + outlet-clustered z's/CIs, bin-cliff, matrix raw-vs-pop-weighted; previously one-off).
  macro-F1 basis now stated (≥5-gold labels), §5.2 evidence counts relabeled as stems, matrix raw-pooling
  disclosed, stale "v0.1" labels → v0.2 (apv03 SYSTEM keeps its historical token by design). Changelog
  has the full entry.
- **CROSS-ARM SYNTHESIS DRAFTED THEN DEFERRED BY DESIGN (2026-07-06):** joined all three arms at
  article/paragraph level (slice ⋈ PVD), every new claim outlet-clustered (B=3,000). **① instruments
  cohere** (value emphasis tracks
  protagonist: security↔migrants z=11.5, tradition↔unborn/religious-orgs z=3.1/4.8, benevolence↔women
  z=8.4, universalism↔LGBTQ z=4.4); **② the values-arm tradition puzzle is RESOLVED** — tradition failed
  the pole-level test because it's protagonist-LOCAL (unborn + religious orgs), not pole-wide; **③ two
  framing architectures** — left focused/single-protagonist (entropy ΔH repro −0.106 z=−2.6, lgbtq −0.111
  z=−3.5; imm null), right distributed (adds counter-protagonists, doesn't substitute); **④ portable
  right protagonist** — women/girls/children ~19% in BOTH repro & lgbtq (import into lgbtq z=−8.7) vs
  left issue-locked; shared `affiliation` splits left=doctors/right=religious. New figure
  `affected_values.svg` (value×party heatmap) + pole-lean chip on `affected_matrix.svg`. Thesis sharpened
  from "different values/rights/protagonists" to "different framing ARCHITECTURES" (left focuses, right
  distributes). Descriptive/outlet-driven caveat stated.
- **CROSS-ARM SYNTHESIS WRITTEN + COMMITTED REPRODUCER (2026-07-06):** with the affected-party paper
  now drafted (the deferral precondition), the synthesis was written and its numbers put on a committed,
  seeded, outlet-clustered script — **`src/cross_arm_insights.py`** (→ `outputs/reports/cross_arm_insights.txt`
  + `outputs/tables/cross_arm_insights.json`) + **`src/build_fig_cross_arm.py`**
  (→ `outputs/figures/cross_arm_{flip,autonomy,drift}.svg` + `results/cross_arm_figures.html`) →
  **[7.6 - Cross-Arm Synthesis — Framing Architectures.md](<paper/7.6 - Cross-Arm Synthesis — Framing Architectures.md>)**.
  Recomputed coherence z's reproduce the earlier off-script numbers near-exactly (migrants↔security 11.8,
  women↔benevolence 8.5, LGBTQ↔universalism 4.4, unborn↔tradition 3.0, religious-orgs↔tradition 4.7);
  architecture entropy holds (repro ΔH z=−2.7, lgbtq z=−4.7, imm null). **THREE NEW join-only findings,
  all full-corpus PVD + outlet-clustered:** **① security is issue-contingent, not conservative** — L−R
  security flips sign by issue (imm right z=−3.7, **repro LEFT z=+3.4**, lgbtq null); the pooled
  "security=right" gate is an immigration-weighting artifact; **② poles converge on autonomy** —
  self_direction poles>center(LB) on the body/identity issues (repro z=+2.6, lgbtq z=+3.5, imm null):
  left+right reach for the same value while opposing on position; **③ immigration drifted care→control
  2023→2025** — within-issue power↑ (L z=9.5/R z=5.8) + benevolence↓ (L z=−7.1/R z=−4.2); the naive
  corpus-wide "security surge" is a composition artifact (imm share 35%→74%; within-imm security flat).
  memory `synthesis-doc-deferred` superseded → `cross-arm-synthesis-written`.
- **CROSS-ARM SYNTHESIS PAPER DRAFT (2026-07-07):** full publication-style draft in the register of the
  three arm "Paper Draft"s (David's request) —
  **[7.7 - Cross-Arm Synthesis — Paper Draft.md](<paper/7.7 - Cross-Arm Synthesis — Paper Draft.md>)**
  (the 7.6 framing-architectures doc is now its internal-findings companion). Thesis spine: three arms
  aren't three findings but ONE frame at three altitudes → §3 convergent validity (coherence table),
  §4 the two-architectures mechanism (left focuses / right distributes, entropy) subsuming the
  mirror+swap+null, §5 the four join-only results (tradition = protagonist-local puzzle-resolution,
  security issue-contingent, autonomy convergence, temporal drift). Figures reuse affected_values +
  affected_who + the 3 cross_arm SVGs. No new measurement — reuses committed arm outputs. Passed the
  humanizer (no prose em dashes; filename em dashes are real paths). **Plain-language companion added
  (2026-07-07, David found the paper draft too dense to follow):**
  [7.7 - Cross-Arm Synthesis — How It Works (plain-language).md](<paper/7.7 - Cross-Arm Synthesis — How It Works (plain-language).md>)
  — zero-jargon, ~1,090 words, layperson-readable (mirrors the rights arm's plain-language doc); the
  paper draft stays as the rigorous/technical version.
- **CROSS-ARM SYNTHESIS — READABLE FULL PAPER DRAFT (2026-07-07):** David found BOTH the dense paper draft
  AND the abstractness unreadable ("what do you mean 'assembled'... 'woman DRAW benevolence'?"). Wrote a
  complete ground-up paper,
  [7.7 - Cross-Arm Synthesis — Readable Paper Draft.md](<paper/7.7 - Cross-Arm Synthesis — Readable Paper Draft.md>)
  (~4,525 words), now the PRIMARY paper version. Rules that fixed it: **no opaque metaphors** — every value
  is grounded in ACTUAL dictionary words (migrants↔security = *afraid/shield/enemies/control*; unborn↔
  tradition = *congregation/ceremony/generations*; LGBTQ↔universalism = *rights/equality/discrimination*;
  freedom convergence = left *choice* / right *free*; security-flip = right *secure/border* / left
  *health/safe*); methodology spelled out plainly (what data, what left/right means, how each of the 3
  measures works + its limits); results narrated with a clear line of reasoning; no z-scores/CIs (those stay
  in the dense draft, now positioned as the stats/citations companion). No prose em dashes. **FIGURES
  EMBEDDED (2026-07-07, David's ask):** 8 figures now sit under the draft's data claims with plain-language
  captions — reused values_knowngroups / rights_mirror / affected_who / affected_values / cross_arm_{flip,
  autonomy,drift} + **one NEW figure `cross_arm_spread.svg`** (the §5.2/§5.7 focus-vs-crowd stacked
  protagonist-composition bars; public_state drawn faded+dashed = "not a person"; status_based segment
  named per-issue: women / parents & girls). Composition data added to `cross_arm_insights.py`
  block_counter_protagonist (pure counting — committed z's unchanged, verified deterministic); figure reads
  only the JSON. The rights honeycomb (`results/rights_word_partisan_lean_lgbtq.html`) linked UNCHANGED per
  David. **PDF COMPILATION HANDOFF written (2026-07-07):**
  [7.7 - Cross-Arm Synthesis — PDF Compilation Handoff.md](<paper/7.7 - Cross-Arm Synthesis — PDF Compilation Handoff.md>)
  — David plans to have GPT compile/organize the PDF; the handoff spells out the source-of-truth file
  (readable draft), the 8 inline + 6 appendix figures (⚠️ 3 honeycombs are interactive HTML with NO static
  twin → must be screenshotted for print), the 3 shelved figures, style constraints (keep filename em
  dashes; prose stays no-em-dash/plain), and how every number regenerates. **David wants to
  discuss the IMPLICATIONS next (§7 deliberately stops at "what this means" and opens that conversation).**
  **⚠️ salience/endorsement per-arm:
  values HAS a validated endorsement instrument (stance audit κ=0.76) — do NOT say "everything is
  salience"; only rights stance was retracted, affected never had one (see memory).**
- **SYNTHESIS HARDENED — outlet-robustness + immigration explanation + security decomposition (2026-07-07):**
  three follow-ups David asked to investigate. **(1) Outlet-concentration check DONE** — new committed
  `src/cross_arm_robustness.py` (leave-top-out + top-1/top-3 share + Kish n_eff) → every full-corpus finding
  (security flip, autonomy, drift) survives dropping each pole's biggest outlet, usually *strengthening*
  (top-1 share 6–19%, Kish 13–77); architecture entropy strengthens without its top outlet; **only the two
  `unborn` couplings are concentrated** (top-1 25%/top-3 44%/Kish ~11 = the lifenews niche the rights arm
  flagged), survive top-3 drop, disclosed. **(2) Immigration odd-one-out EXPLAINED** (`cross_arm_insights.py`
  §7): the distribute-architecture needs a HUMAN counter-protagonist; the right has one on repro (unborn 24%)
  and lgbtq (parents/girls 36%) but on immigration its only distinctive party is the ABSTRACT public/state
  (14%), so it declines the frame (any-claim 26.2 vs 30.7) instead of contesting it — immigration lacks the
  ingredient, not a different kind of issue. **(3) Security-decomp committed** (§2b, prior commit): pooled
  −0.60 → equal-weighted −0.05 (CI [−0.44,+0.35], n.s.) → drop-imm +0.41 left; fixed the bad "55–67% of
  every bin" stat (L bin is 41%; correct = 53%/59% by pole). Folded into 7.7 §4/§6/§8 + 7.6 doc.
  **#3 endorsement×protagonist join: SKIPPED by decision 2026-07-10** (see the 7.10 bullet below).
- **PROJECT DECLARED FINAL ON THE SLICE — four decisions locked (2026-07-10):** all recorded in
  **[7.10 - Decision — Findings Final on the Slice.md](<progress/7.10 - Decision — Findings Final on the Slice.md>)**.
  ① The last two pending golds (rights ext2 + ext3-stance) reviewed + **LOCKED** by David (`locked:
  2026-07-10` in both JSONs) — every gold batch in the project is now locked. ② **Slice findings are
  FINAL, no full-corpus run**: sampling error (≤~1.6pp/cell) ≪ disclosed measurement error; wave-2
  already replicated wave 1; "Preliminary" retired — both findings docs **renamed** to `7.4 - Rights
  Arm — Findings (slice).md` / `7.6 - Affected-Party Arm — Findings (slice).md` (backlinks fixed),
  headers now "FINAL on the slice"; apv04+ext2 moot, blind spot-check waived, outlet-concentration
  answered by `cross_arm_robustness.py`. ③ **Endorsement×protagonist join SKIPPED** — never attempted
  (no failure on record, David had misremembered the rights-stance retraction); skipped because the
  values arm already quantified that ~⅔ of dictionary hits carry no stance (**artifact-verified 7.10**:
  audit n=1,500 → 32% stance / 49% neutral / 18% false-trigger; human n=50 → 34% any-voice, 26%
  own-voice — the earlier "~24%/¾" from memory mixed the own-voice cut with pessimistic rounding)
  + the κ=0.76 validation is enriched-only + fresh out-of-sample gold would
  contradict the "hand-coding done" decision. Salience limitation stays, framed as *measured*.
  **Ext3 retraction also re-verified from the locked gold (7.10, David's second-eyes request): 44.4% /
  κ 0.196 / contest P 0.18 / 5.5× (=1/P) all reproduce; confusion matrix matches the documented
  failure mode; no harness bug — the retraction stands.**
  ④ **Nisbet posture: proceed and revise on feedback** — codebooks v0.3/v0.2 are the operative
  standards (both reversible by design); paper language changed from "pending sign-off" to "working
  standard, revised if review asks". **All three green-lit additions SHIPPED same day:** abstract +
  **§8 Implications** added to the readable draft (humanizer-passed; §8 covers fact-checking≠framing,
  bias-measurement traps, the counter-protagonist prediction, the bounded audience hypothesis, the
  center-bin question, and the strategy-caution) + **TYPESET PDF BUILT** —
  `paper/7.10 - Same Event, Different Story — Paper.pdf` (29 pp; title block, abstract, 8 inline figs,
  references, appendix A1–A6 incl. honeycomb PNG captures) via committed `src/build_paper_pdf.py`
  (`--capture` = playwright honeycomb screenshots → `outputs/figures/print/`; then md→HTML→Chromium
  print). Handoff doc §7 marked all-resolved. Rebuild: `python src/build_paper_pdf.py --capture &&
  python src/build_paper_pdf.py`.
- **FULL PAPER (7.11) — margin review addressed, lit engagement + conclusion added (2026-07-10, late):**
  David margin-annotated the readable draft (26 bracket comments + 2 unclosed); all addressed in a NEW
  publication source **[7.11 - Same Event, Different Story — Full Paper.md](<paper/7.11 - Same Event, Different Story — Full Paper.md>)**
  (readable draft 7.7 left untouched as the plain-language sibling with David's annotations in place; PDF
  builder repointed → 33-pp rebuild). What went in: ① §3 coding-protocol preamble (codebook→AI→answer-key,
  stated once); ② instruments named + cited (Schwartz 1992, Ponizovskiy 2020+OSF, CIRIGHTS scoring manual
  Mark et al. 2023, HURIDOCS Micro-thesauri Dueck et al. 2001, Brandle 2018, Graham/Haidt/Nosek 2009 +
  Frimer 2020); ③ sampling design + corpus-shape paragraph (stratified issue×pole, 1/article, codeable-pool
  53%, two waves, weighting); ④ **web-verified literature engagement** (background agent checked all 14
  citations against sources): §1 lineage passage (Entman/Iyengar + closest prior: Trifiro 2026 cable-repro
  protagonist split, Verhoeven & Verlooy 2025, Smith et al. 2025, Rose 2011 movement-side frame extension),
  §5.4 Petrocik issue-ownership engagement (with the extended-beyond-home-turf humility clause), §8.2
  Gentzkow-Shapiro single-scalar point, §8.4 Nelson 1997 + Chong & Druckman 2007; Puglisi/Holian NOT cited
  (agent couldn't verify this pass); ⑤ **NEW Figure 6 `cross_arm_dilution.svg`** (tradition averaged-away:
  new pure-counting block 8 in `cross_arm_insights.py`, right pole carriers 18% at −0.30 vs rest 82% at
  −4.00, overall −3.34; seeded z-stream verified unchanged) + **`cross_arm_flip.svg` REDESIGNED** (bars now
  point toward the heavier side, David found the old orientation confusing); ⑥ §5.7 pre-emption passage
  (right's imm status-share 8.8% vs left 9.0%; sovereignty claims small, public_state 14% vs 11% — David's
  two intuitions tested + answered); ⑦ §6 hardened (nothing vanished + kill-list + single/top-3 protocol +
  §3.4 cross-pointers) + whole-paper redundancy pass (§7 recap compressed, §8.1/8.2 re-derivations cut);
  ⑧ **NEW §9 Conclusion** (framework portability: guns/climate/election-integrity/inflation/AI-regulation;
  cross-partisan-dialogue research basis; center-bin + replication as near extensions). References
  formalized (18 entries). Stray pre-typeset PDF removed from outputs/reports.
- **Nisbet:** kickoff Zoom **not yet scheduled — date TBD** (corrected 7/3: earlier notes wrongly claimed a
  confirmed Friday/7.3 meeting). One-pager is ready whenever it lands:
  [7.3 - Nisbet Kickoff One-Pager — Rights Arm.md](<7.3 - Nisbet Kickoff One-Pager — Rights Arm.md>).
