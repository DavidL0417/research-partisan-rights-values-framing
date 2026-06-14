# SURG Execution Plan — Week-by-Week (Weeks 1–8)
### Partisan Rights & Values Framing in U.S. News Coverage
*Companion to the Gantt chart. Where the Gantt says **what** and **when**, this document says **how** — which program produces which piece of knowledge, what that knowledge feeds, what runs in parallel, and exactly how the validation loop revises the pipeline when results are bad.*

**Grant period:** Jun 15 – Aug 9, 2026 · **Mentor:** Prof. Erik Nisbet (Diamond Jones co-mentor) · **Compute:** Google Cloud + ChatGPT API (self-funded from grant)

> 📌 **This is a living document.** Update it as the project evolves — when a §8 design decision gets locked, when the validation loop changes the pipeline, or when week boundaries shift. The repo is under git; commit changes so the project's evolution is tracked. Each active week is expanded in its own detailed plan (e.g. [Week_1_Execution_Plan.md](Week_1_Execution_Plan.md)).

---

## 0. How to read this document

Each week is written as a set of **build → produce → feed** triplets:

> **Build** a program `X` → it **produces** a piece of knowledge `Y` → which **feeds** step `Z`.

Plus, for each week: what runs **in parallel**, the **decision gate** (go/no-go or revise), the concrete **deliverable**, and the **mentor touchpoint**.

The colors from your Gantt map onto this plan as:
- 🟧 **Corpus collection & preprocessing** (setup + data)
- 🟦 **Measurement pipeline** (PVD + LLM classification)
- 🟥 **Experimental design** — *iterative, revision-heavy* (codebook + prompts + the validation loop)
- 🟩/🟦 **Validation & analysis**
- 🟪 **Writing & interpretability**

---

## 1. What we are actually building

A reproducible pipeline that turns a raw list of news-article URLs into an **article-level framing dataset**, where every article carries:

| Profile | Source | Unit | Primary measure |
|---|---|---|---|
| **Value** (10 Schwartz values) | PVD dictionary, full article text | article | RES (relative emphasis) |
| **Rights** (4 CIRIGHTS families) | LLM classification | paragraph → chunk | RES (relative emphasis) |
| **Affected party** (HURIDOCS groups) | LLM classification, 2nd stage | rights-positive chunks | distribution |

…plus metadata: outlet, **MBFC ideology bin**, date, **issue/controversy**, engagement, URL, title, full text.

> **Why values are scored whole-article but rights per-paragraph.** Values are a true *count*: the PVD dictionary tallies value-words over the full article, and because counts are additive, whole-article scoring is *identical* to summing paragraph scores — no granularity is lost, so we score the whole text directly (same result, cheaper). Rights have **no dictionary**, so we manufacture a comparable count-like signal by asking the LLM yes/no per family on each **paragraph** (full article supplied as context; positive evidence must come from the paragraph itself) and aggregating to a proportion — *rights-positive chunks ÷ total chunks*, a "semi-count." That paragraph granularity is also what yields the per-paragraph **evidence/justification**; collapsing rights to a single whole-article yes/no would forfeit both the intensity and the evidence. *Caveat for analysis:* a value *rate-of-words* and a rights *proportion-of-paragraphs* are different constructions — RES mean-centering puts both on a within-article **relative** footing for the value↔rights comparison, but they remain different units; state this in the methods.

**The research payoff** is the cross-tab: *ideology bin × issue × (values, rights, affected parties)*, with the headline question being whether ideological camps emphasize **different rights families on the same issue**, and whether those rights patterns travel with **value** patterns.

---

## 2. The pipeline at a glance — artifact → knowledge → what it feeds

This is the dependency backbone. Every weekly task below is one of these boxes.

| # | Program / artifact | Knowledge it produces | Feeds |
|---|---|---|---|
| A | `mbfc_label.py` | Each article tagged with an MBFC ideology bin (L / LC / LB / RC / R) | Engagement filter, all analysis |
| B | `issue_filter.py` | Each article tagged with controversy (immigration / reproductive / LGBTQ) or dropped | Engagement filter, sampling, analysis |
| C | `engagement_filter.py` | The **analysis corpus** = top articles making up 99% of daily engagement | Scraper input |
| D | `eda_summary.(ipynb)` | Counts by year/month/ideology/issue; balance & coverage check | Sampling design, sanity checks |
| E | `scrape.py` | Full article text + retained metadata | Cleaner |
| F | `clean_segment.py` | Cleaned, deduped, **paragraph-segmented** corpus with paragraph IDs | PVD scorer, rights classifier |
| G | `pvd_score.py` | Per-article **value profile** (APS + RES) | Aggregation, analysis |
| H | `rights_codebook.md` (+ changelog) | The rulebook + the gold standard for validation | Prompts, hand-coding, classifier |
| I | `rights_classify.py` | Per-paragraph rights labels (multi-label) + evidence + continuity flag + confidence | Chunk assembler |
| J | `chunk_assemble.py` | **Chunks** = the counting unit for rights | Affected-party classifier, aggregation |
| K | `affected_party_classify.py` | Affected-party label per rights-positive chunk (single-label) | Aggregation |
| L | `validate.py` | P / R / F1 per family, Cohen's κ, Krippendorff's α, error analysis | The revision loop (drives H, I, K) |
| M | `aggregate.py` | **Final article-level dataset** (value + rights + party profiles) | Analysis |
| N | `analysis/*` | Group comparisons, chi-square, regression, figures, (stretch) time-series | Paper |

---

## 3. The two-track strategy (why we don't sit and wait for NewsWhip)

The only hard dependency is the **NewsWhip corpus**. Everything else can be built and validated *before* it arrives, on a hand-built pilot. So we run two tracks in parallel from Week 1:

- **Track A — Build & validate the machine (no data dependency).** Codebook, scraper rebuild, PVD scorer, prompts, classifier, validation harness — all developed and unit-tested on a **hand-assembled pilot corpus of ~40 URLs** (≈ 8 per ideology bin, spread across the 3 issues) that you collect by hand in Week 1.
- **Track B — Ingest the real corpus (data-gated).** The moment NewsWhip lands, run the label → filter → EDA chain on it. Because Track A already proved every component on the pilot, Track B becomes "press play + scale," not "start building."

> **Design rule:** never let a missing dataset idle the project. If NewsWhip slips, Track A keeps the critical path (codebook + classifier validation — the long pole) moving. See §9 for the slip contingency.

---

## 4. Canonical data schema (what columns exist at each stage)

Lock this in `config.py` Week 1 so every program reads/writes the same contract.

**URL table (post-label, pre-scrape):** `article_id · url · domain · outlet · mbfc_bin · date · issue · engagement_total · engagement_breakdown(json)`

**Scraped table (+ E):** `… · title · author · raw_text · scrape_status · extractor_used`

**Clean/segmented (+ F):** `… · clean_text · word_count · paragraph_id · paragraph_text · paragraph_index`

**Value scores (+ G):** per article: `aps_<value1..10> · res_<value1..10>`

**Rights output (+ I/J):** per chunk: `chunk_id · article_id · paragraph_ids[] · family_labels[] · evidence_spans · continuity_flag · confidence`

**Affected-party (+ K):** per rights-positive chunk: `affected_party_label · party_level(individual/group)`

**Final article-level (+ M):** one row per article: metadata + value RES/APS + rights RES/APS (4 families) + affected-party distribution (overall and, data permitting, within-family).

---

## 5. Repository layout (the actual programs)

```
surg/
├── config.py                # schema, paths, engagement rule, thresholds, model/version pins
├── data/
│   ├── raw/                 # NewsWhip exports (Track B) + pilot URLs (Track A)
│   ├── interim/             # labeled + filtered URL tables
│   ├── scraped/  clean/  final/
├── codebook/
│   ├── rights_codebook.md
│   ├── affected_party_codebook.md
│   └── changelog.md         # every codebook version + why it changed
├── prompts/
│   ├── rights_zeroshot.txt  rights_fewshot.txt  affected_party.txt
│   └── schema_rights.json   schema_affected.json   # JSON-schema constraints
├── src/
│   ├── mbfc_label.py  issue_filter.py  engagement_filter.py  eda_summary.ipynb
│   ├── scrape.py  clean_segment.py  pvd_score.py
│   ├── rights_classify.py  chunk_assemble.py  affected_party_classify.py
│   ├── aggregate.py  validate.py
│   └── analysis/            # R or Python: comparisons, models, figures
├── validation/
│   ├── dev_sample.csv  holdout_sample.csv  gold_labels.csv  metrics/
└── paper/  outputs/{figures,tables}/
```

---

## 6. Week-by-week plan

### Week 1 — Jun 15–21 · Foundations & scaffolding 🟧🟥
**Objective:** lock scope, stand up the schema, build the data-independent label/filter programs, and de-risk the whole project with a hand-built pilot. Start the long pole (codebook).

**Build → produce → feed:**
- Finalize **scope doc**: the 2–3 controversies + precise **inclusion/exclusion criteria** + **keyword lists** per issue (headline/lead matching, e.g. immigration → `immigration, deportation, asylum, border, ICE…`). → defines what counts as in-corpus → feeds B and sampling.
- `config.py` + schema (§4) → the shared data contract → feeds every program.
- Build & unit-test `mbfc_label.py` **now** (the MBFC 6,000-domain file is already in hand): domain extraction → normalization (strip `www`, subdomains, paths) → join to MBFC → ideology bin. → produces the labeling logic → feeds A on real data later.
- Build `issue_filter.py` (keyword tagging; test on the pilot). **Engagement filter is data-gated** — only the cutoff math is written now; its column mapping / "daily" definition / article-vs-domain level wait for the NewsWhip schema (Track B, see §8).
- **Hand-assemble the pilot corpus (~40 URLs)** across 3 issues × 5 bins. → the test bed that lets Track A run without NewsWhip → feeds scraper/PVD/classifier dev in Weeks 2–4.
- Start **`rights_codebook.md` v0.1**: for each of the 4 families — definition anchored in CIRIGHTS, positive inclusion (sub-rights in family), negative exclusion (sub-rights in other families), 2–3 worked examples. → the long pole; everything classification-related depends on it.

**Parallel:** NewsWhip data request to Nisbet stays in flight (Track B trigger).
**Decision gate:** issue set + inclusion criteria + validation thresholds confirmed with Nisbet. Pilot covers all 15 issue×bin cells.
**Deliverable:** scope doc, `config.py`, working `mbfc_label.py`, codebook v0.1, pilot URL list.
**Mentor:** Check-in #1 — confirm controversies, inclusion criteria, and the target metrics/thresholds (§7).

---

### Week 2 — Jun 22–28 · Scraper, preprocessing, and the entire value pipeline 🟧🟦
**Objective:** finish the data-independent measurement machinery end-to-end on the pilot. By Friday, an article URL → a value profile, fully working.

**Build → produce → feed:**
- Rebuild `scrape.py` (the current `TextScraper.ipynb` is a single, ~2-yr-old `newspaper3k` pass): **multi-extractor fallback** (`newspaper3k` → `trafilatura` → `readability`), **retain full metadata** (don't drop date/outlet/engagement/ideology/issue like the old one does), GCloud-ready, checkpointed, polite rate-limiting. → produces full text + metadata → feeds cleaner.
- `clean_segment.py`: boilerplate/menu/footer removal, dedup, non-article drop (galleries/ads), **paragraph segmentation + paragraph IDs**. → produces analysis-ready text units → feeds PVD + rights.
- `pvd_score.py`: apply Personal Values Dictionary to **full article text**, count matches per Schwartz value, compute **APS** (count ÷ word_count) and **RES** (APS minus the article's mean APS across the 10). → produces the **value profile** → feeds aggregation/analysis. *This whole track is independent of the LLM — get it done and banked now.*
- Stand up **Google Cloud** scraping environment.
- Codebook **v0.2**: add boundary cases; draft `rights_zeroshot.txt` + `schema_rights.json` (allowed labels, multi-label rule, continuity logic, required JSON output).

**Parallel:** codebook/prompt drafting alongside scraper coding.
**Decision gate (PVD sanity check):** on the pilot, do left-leaning articles score higher on **universalism/benevolence** and right-leaning higher on **security/tradition** (the Ponizovskiy/your-proposal expectation)? If not → debug dictionary application *before* scaling. ✅ go / ❌ fix.
**Deliverable:** working `scrape.py` + `clean_segment.py` + `pvd_score.py` producing value profiles for all pilot articles; rights prompt v1 + JSON schema.
**Mentor:** async update; flag any scraping-blocker surprises.

---

### Week 3 — Jun 29–Jul 5 · Rights classifier v1 + validation harness — the iterative core starts 🟥
**Objective:** stand up the LLM rights pipeline and the measurement of its quality, and run the **first revision cycle**.

**Build → produce → feed:**
- `rights_classify.py`: ChatGPT API, **temp 0**, **JSON-schema-constrained**, input = paragraph **+ article context**, output = family multi-label + **evidence span (from the paragraph only)** + **continuity flag** + **confidence**. → per-paragraph rights labels → feeds chunk assembler.
- `chunk_assemble.py`: collapse consecutive paragraphs into **chunks** per the continuity flag (default: 1 paragraph = 1 chunk). → the counting unit → feeds affected-party + aggregation.
- `validate.py`: per-family **precision/recall/F1**, macro-F1, **Cohen's κ** (model vs. you), **Krippendorff's α**; plus a **stratified sampler** (by issue × bin × family). → the quality readout → drives the revision loop.
- **First dev cycle (see §7):** run zero-shot on a ~50-article dev sample → blind hand-label the *same* sample → compare → triage errors → revise **codebook first, then prompt** → codebook v0.3 / prompt v2.

**Parallel:** if NewsWhip arrives, kick off Track B (Week-4 task) early.
**Decision gate:** harness produces trustworthy metrics; first error triage categorizes every miss into one of the four causes (codebook / prompt / ambiguity / context).
**Deliverable:** working rights pipeline + `validate.py`; first metrics table + error analysis; codebook v0.3.
**Mentor:** share first metrics + the hardest boundary cases for a ruling.

---

### Week 4 — Jul 6–12 · Iterate rights to threshold + build affected-party + ingest real data 🟥🟦🟧
**Objective:** drive rights performance to the acceptance threshold on **fresh** samples; build the second-stage classifier; fold in NewsWhip when it lands.

**Build → produce → feed:**
- **Rights revision loop, to convergence:** each round on a **fresh** sample (never reuse a tuning sample to measure gains). Escalate only as needed: **zero-shot → few-shot (worked examples) → light fine-tuning** (few epochs; use the climate paper `2501.13802` as the template). Stop when a fresh sample clears threshold twice (§7).
- `affected_party_classify.py`: second stage, **single-label**, **only on rights-positive chunks**, HURIDOCS categories; + `affected_party_codebook.md` + `affected_party.txt`. Begin its own dev loop. → affected-party labels → feeds aggregation.
- **Track B ingest (when data arrives):** run `mbfc_label.py` → `issue_filter.py` → `engagement_filter.py` → `eda_summary.ipynb` on the real corpus. → produces the **real analysis corpus** + balance report → reconcile against pilot assumptions (issue coverage? engagement fields present? bin balance?).

**Decision gate:** **Rights freeze candidate** — pipeline clears threshold on a fresh sample → eligible for final validation. If still failing after the escalation ladder → invoke the stop rule (§7): accept best version + document known failure modes, or simplify scope (e.g., drop chunk-merging to paragraph-only; see §8).
**Deliverable:** converged rights pipeline; working affected-party classifier; real corpus labeled/filtered with an EDA report.
**Mentor:** Check-in #2 — review near-final rights performance + corpus balance; decide on fine-tuning if borderline.

---

### Week 5 — Jul 13–19 · Final held-out validation, freeze, launch full-corpus run 🟩🟦
**Objective:** prove the frozen pipeline on data it has never seen, then start the big run.

**Build → produce → feed:**
- **Held-out final validation:** a **fresh, stratified ~250-chunk** sample, never touched during iteration, scored **once** for both rights and affected-party. Report final P/R/F1 + κ + α. → the number that goes in the paper. *(Recommended: have a second coder — Diamond/a labmate — double-code a ~50-chunk subset to establish a human inter-coder ceiling, so low model-human agreement can be attributed correctly.)*
- If it passes → **freeze** codebook + prompts + **pin the exact model version**; tag everything in `changelog.md`.
- Launch **full-corpus classification** on GCloud: batched, checkpointed, resumable. This runs for days in the background.
- Build `aggregate.py` while the run churns.

**Decision gate:** held-out metrics ≥ threshold → freeze & run. If held-out **underperforms** the dev samples → you over-fit to refinement data; do one targeted cycle, then re-hold-out.
**Deliverable:** final validation report; frozen+versioned pipeline; full-corpus run underway; `aggregate.py` ready.
**Mentor:** report final validation numbers (the methods-section result).

---

### Week 6 — Jul 20–26 · Aggregate + build analysis dataset + first analyses 🟦🟩
**Objective:** turn raw classifier output into the final dataset and start answering the research question.

**Build → produce → feed:**
- `aggregate.py`: roll chunk-level rights + affected-party + article-level values into **one row per article** — value RES/APS, rights RES/APS (define the rights-RES denominator now; see §8), affected-party distribution (overall + within-family where data permit). → the **final merged analysis dataset** → feeds all analysis.
- Begin `analysis/`: group comparisons across **ideology bin × issue**; chi-square on rights-family prevalence; regression of rights RES on ideology (controlling for issue); value↔rights association tests.
- First-pass **figures/tables**.

**Decision gate:** dataset integrity checks (row counts reconcile with corpus; no leakage of dropped articles; RES sums/means behave). Are effects directionally sensible vs. the proposal's hypotheses?
**Deliverable:** `data/final/articles.parquet`; first analysis figures; a one-page "what we're seeing" memo.
**Mentor:** share the first real results.

---

### Week 7 — Jul 27–Aug 2 · Full analysis, interpretation, (stretch) temporal 🟩🟪
**Objective:** finalize the statistics and lock the findings.

**Build → produce → feed:**
- Complete comparisons across **ideology / issue / outlet**; finalize chi-square + regression; interpret which rights families and values separate the bins on each issue.
- **Stretch:** interrupted time-series around the 2024 election (2023 pre / 2024 / 2025 post). Pursue only if the core analysis is locked — loop in Nisbet's time-series colleague if so.
- Produce **publication-quality** figures/tables; write the results captions.

**Decision gate:** results are stable to reasonable robustness checks (alternative engagement cutoff, paragraph-vs-chunk counting, bin collapsing to 3-way). Lock the result set.
**Deliverable:** final figures/tables + interpreted findings.
**Mentor:** results review before drafting.

---

### Week 8 — Aug 3–9 · Writing & deliverables 🟪
**Objective:** convert the locked pipeline + metrics + results into a paper and presentation.

**Build → produce → feed:**
- Outline → **draft methods + data + results** (most mechanical: lift straight from the frozen codebook, validation report, and figures) → revise **intro/discussion/conclusion**.
- Prepare **presentation materials**.
- Package a **reproducibility appendix**: repo + codebook + `changelog.md` + validation report + pinned model version (for Psi Chi Journal / JYI submission).

**Deliverable:** full draft paper, slides, reproducibility bundle.
**Mentor:** Check-in #3 — review draft + plan submission targets.

---

## 7. The validation & revision loop (the iterative engine) 🟥

This is the heart of the project and the answer to *"revise the pipeline if it yields bad results."* It applies first to **rights**, then identically to **affected-party**.

**Two sample pools, kept strictly separate:**
- **Refinement pool** — what you iterate on. Burned each round (never re-measure improvement on a sample you tuned against).
- **Held-out pool** — touched **once**, at the end (Week 5), for the number you report.

**Set thresholds up front (confirm with Nisbet — these are conventional defaults):**
- Macro-F1 ≥ **0.80** = good; ≥ 0.70 = acceptable for a hard multi-label task.
- Krippendorff's α / Cohen's κ ≥ **0.80** good, ≥ **0.67** tentatively acceptable.

**The loop:**
1. **Run** current pipeline (codebook vN + prompt vM) on a **fresh** refinement batch (~50 articles → N chunks).
2. **Blind hand-label** the same batch to the codebook.
3. **Score** with `validate.py`: per-family P/R/F1, macro-F1, κ, α.
4. **Compare to threshold.** Pass twice in a row → eligible to freeze. Fail → triage.
5. **Error triage** — assign every disagreement to one of *your four causes*, each with a fix:
   - **(a) Poor codebook design** → tighten the definition / add an inclusion-exclusion rule / add a worked example / resolve a boundary case **by rule**.
   - **(b) Prompt wording or format** → clarify instructions, the multi-label rule, the output JSON, or the continuity logic.
   - **(c) Genuinely ambiguous language** → add a tie-break decision rule; permit a **low-confidence** flag rather than forcing a label.
   - **(d) Insufficient context** → widen the context window / adjust chunk continuation logic.
6. **Apply fixes — codebook first, prompt second** (your stated priority: fix the rulebook before fiddling with wording). Bump the version in `changelog.md`.
7. **Escalation ladder** (only when codebook+prompt edits plateau): **zero-shot → few-shot worked examples → light fine-tuning** (few epochs, cost-controlled; template = the climate paper).
8. **Re-test on a NEW fresh sample.** Go to 1.
9. **Stop rule** (so you don't iterate forever): stop when (i) two consecutive fresh samples clear threshold, **or** (ii) gains stall < ~2 F1 points across two cycles, or (iii) you hit the validation time box (end of Week 4 for rights). On a forced stop, accept the best version and **document the residual failure modes** in the methods section.
10. **Final gate (Week 5):** score the **held-out** pool once. Clears → freeze + run full corpus. Underperforms dev → you over-fit; one targeted cycle, re-hold-out.

**Chunk-boundary wrinkle:** label agreement and *segmentation* agreement are different measurements. Validate boundaries separately (boundary-match rate) and — per your own "default one paragraph unless modified" rule — **ship v1 as paragraph = chunk**, adding the merge logic only if validation shows it changes the counts materially. This keeps the riskiest design element optional.

---

## 8. Design decisions to lock early (with Nisbet) + where the pipeline can break

These are the underspecified spots in the current methodology. Locking them Week 1–2 prevents rework. Each is a real fork, not a detail.

1. **Engagement rule — exact definition.** Proposed operational form: *per calendar day, sort articles by `engagement_total` descending; keep the smallest set whose cumulative engagement ≥ 99% of that day's total.* Decide: **which engagement metric** (NewsWhip exposes several — total vs. a platform composite) and what "at the **domain** level too" means (drop domains with negligible cumulative engagement?). *Break risk: ill-defined → corpus size and composition swing wildly.*
2. **Rights RES — define the formula.** Values RES is specified; rights RES is not. Proposed analog: per article, `raw_f = (#chunks labeled family f) / (total chunks)` for each of the 4 families, then `RES_f = raw_f − mean(raw_1..4)`. Decide the **denominator** (all chunks vs. rights-positive chunks). *Break risk: multi-label sparsity makes a bad denominator distort everything downstream.*
3. **Realistic corpus size & API cost.** The $500 / 2–3M-paragraph figure is the *full* NewsWhip. After issue-filtering to 2–3 controversies **and** the 99% engagement cut, the corpus is far smaller. **Estimate the post-filter article/paragraph count in Week 4** (from the EDA) and re-budget — likely well under the headline number.
4. **v1 chunking = paragraph-only.** Add continuation-merging only if §7 shows it matters. Lowest-risk path to a working pipeline.
5. **Validation sizing & a human ceiling.** ~50/round for refinement; **~250 stratified** held-out for the final number. Strongly consider a **second coder** on a small overlap set — without it you can't separate "model is wrong" from "task is ambiguous," which is the first thing a reviewer asks.
6. **Model/version pinning + reproducibility.** Pin the exact ChatGPT model snapshot, temp 0, and the JSON schema; version the codebook and prompts in `changelog.md`. *Break risk: a silent model update mid-run makes early and late outputs non-comparable.*
7. **Implicit-rights scope.** Your framing counts **implicit** rights logic (detention-without-hearing ⇒ fair trial, no explicit "right"). This is the hardest part for the LLM and the biggest source of human-model disagreement — budget extra codebook examples here.

---

## 9. Contingency — if NewsWhip is late

The plan is built so a data slip costs you *throughput*, not *progress*:
- **Track A is the critical path anyway** (codebook + classifier validation is the long pole). It runs entirely on the hand-built pilot and needs zero NewsWhip.
- If data is late, **expand the pilot** (40 → ~150 hand-pulled URLs) so dev/validation samples stay well-powered, and keep the §7 loop running.
- Only Weeks 5–7 (held-out validation on real data, full-corpus run, analysis) truly require the corpus. As long as NewsWhip lands by **end of Week 4**, the timeline holds. If it slips past that, compress by (a) narrowing to 2 issues, (b) a single election-year slice (2024) for v1, deferring the 2023/2025 temporal arm to a stretch.
- Keep the dataset ask with Nisbet specific: pre-collected **export files** *and/or* **NewsWhip access**, covering full **2023–2025 dates**, your **issue topics**, and **engagement fields** present.

---

## 10. Definition of done

- ✅ Frozen, version-pinned pipeline (scrape → clean → PVD → rights → chunk → affected-party → aggregate).
- ✅ Held-out validation report (P/R/F1, κ, α) meeting threshold, with documented failure modes.
- ✅ Final article-level framing dataset.
- ✅ Analysis: ideology × issue comparisons (chi-square + regression), value↔rights association, affected-party distributions; (stretch) temporal.
- ✅ Draft paper (methods/data/results solid) + slides + reproducibility bundle.

*This document is the "specifics" layer under the Gantt. As decisions in §8 get locked and the §7 loop runs, update the codebook `changelog.md` and revise week boundaries here rather than in the Gantt.*
