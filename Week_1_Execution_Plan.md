# Week 1 Execution Plan — Jun 15–21, 2026
### SURG · Partisan Rights & Values Framing
*Detailed expansion of **Week 1** in [SURG_Execution_Plan_Week_by_Week.md](SURG_Execution_Plan_Week_by_Week.md). This is a **living document** — check off tasks as they complete, record decisions inline, and commit changes.*

---

## Objective for the week

Stand up the repo, schema, and the **data-independent** machinery (Track A) so that the day the NewsWhip corpus arrives, Track B is just "press play." Concretely: lock scope with Nisbet, build and unit-test the label/filter programs (the MBFC labeler can be **fully built now** — the file is in hand), hand-assemble a pilot corpus that stands in for NewsWhip, and start the long pole (the rights codebook). **Nothing this week is blocked by the missing dataset.**

---

## 1. What we have (assets in hand)

| Asset | What it is | How we use it in Week 1 |
|---|---|---|
| `mbfc_05.30_edit_ecn.xlsx` | MBFC ideology reference — 6,391 domains, one-hot bins + credibility flags | **Build & test `mbfc_label.py` now** (T3) |
| `TextScraper.ipynb` | Ayse's original scraper (single `newspaper3k` pass, ~2 yrs old) | Reference + smoke-test for the W2 rebuild (T8 stretch) |
| `2501.13802v2_finetuning_example.pdf` | Climate-misinfo LLM classification paper | Template for codebook/prompt + later fine-tuning (T7) |
| Master plan + Notion methodology | The full spec (RQ, pipeline, validation loop) | Source of truth for every task |
| Python + Google Cloud + ChatGPT API | Self-funded compute/API | Local dev now; GCloud stood up W2 |

## 2. What we're requesting (the only blocker) 📨

**The NewsWhip 2023–2025 corpus, from Prof. Nisbet.** Make the ask decisive by naming both forms and all three coverage requirements:

- **Form (a):** pre-collected **export files** (per-day/topic, with URLs + engagement metrics), and/or
- **Form (b):** **NewsWhip subscription/API access** to pull them ourselves.
- **Coverage:** ① full **2023–2025** dates · ② the specific **policy-controversy topics** in our issue set (T2) · ③ **engagement fields present** (needed for the 99% cutoff).

> ✅ **Data ask emailed to Nisbet — 2026-06-14 (David).** Awaiting reply on form (files vs. access) + coverage; carry any §3 decisions into the Check-in #1 follow-up. (Compute/API billing intentionally not raised — handled.)

## 3. Decisions to confirm with Nisbet this week (Check-in #1) ✅

These are the forks from master-plan §8. Locking them now prevents rework:

- [ ] **Issue set + inclusion criteria** — confirm the 2–3 controversies (tentative: immigration, reproductive rights, LGBTQ) and what counts as in-corpus (T2).
- [ ] **Validation thresholds** — target macro-F1 and Krippendorff's α for "good enough" (proposed: F1 ≥ 0.80, α ≥ 0.67/0.80).
- [ ] **Engagement metric + exact 99% rule** — which NewsWhip metric (total vs. platform composite); confirm the per-day cumulative-cutoff definition (T4).
- [ ] **Second coder** — can Diamond or a labmate double-code a small overlap set, to establish a human inter-coder ceiling? (Otherwise we can't separate "model wrong" from "task ambiguous.")
- [ ] **(Raise, can defer)** rights-RES denominator — all paragraphs vs. rights-positive paragraphs. *(Chunking was dropped 2026-06-14, so the paragraph is the counting unit; see master plan §8.4.)*

---

## 4. What we can do now — Track A tasks

Format per task: **Build → Produces → Feeds · Acceptance · Depends-on**. Check the box when done.

### ☐ T1 — Repo skeleton + `config.py` + schema
- **Build:** the directory layout from master-plan §5 (`src/`, `data/`, `codebook/`, `prompts/`, `validation/`, `outputs/`, `paper/`); `config.py` holding the §4 column schema, file paths, engagement params (`CUTOFF=0.99`, `METRIC=<TBD-Nisbet>`), validation thresholds, and model-version pins (TBD).
- **Produces:** the shared data contract every program reads/writes.
- **Feeds:** all subsequent programs.
- **Acceptance:** `import config` works; `data/*` (except `data/pilot/`) is gitignored and created at runtime; schema constants documented.
- **Depends-on:** none. *Do today.*

### ☐ T2 — Scope doc: issues + inclusion/exclusion + keyword lists
- **Build:** `codebook/scope.md` — for each controversy: a one-paragraph definition, **inclusion/exclusion** criteria, and an initial **keyword list** (~15–30 terms matched in headline/lead, e.g. immigration → `immigration, deportation, asylum, border, ICE, migrant…`).
- **Produces:** the issue definitions + keyword lists.
- **Feeds:** `issue_filter.py` (T5); the Nisbet scope confirmation (§3).
- **Acceptance:** all 2–3 issues have inclusion/exclusion + a keyword list; flagged for Nisbet sign-off.
- **Depends-on:** none to draft; Nisbet to ratify.

### ☐ T3 — `mbfc_label.py` (BUILD NOW — file is in hand) ⭐
- **Build:** URL → registrable domain (`tldextract`; handle `www.`/subdomains like `edition.cnn.com → cnn.com`, strip scheme/path/port, lowercase) → join to the MBFC `Website` column → **decode the one-hot ideology bin**.
- **MBFC reality (verified):** 6,391 rows. Every row is **either** one ideology bin (`left` 426 / `left.center` 1,301 / `least.biased` 1,413 / `right.center` 671 / `right` 319 = 4,130 rows) **or** one credibility flag (`conspiracy.pseudoscience` / `questionable` / `pro.science` / `satire` = 2,261 rows) — **never both**. Plus **50 duplicate `Website` rows** to resolve.
  - Decode: among the 5 ideology columns, the bin is the one with value `1`; rows with no ideology bin → `mbfc_bin = none` (flag-only domains; excluded from ideology analysis).
  - Treat credibility flags as **exclusion/sensitivity flags**: recommend dropping `satire`; carry `questionable`/`conspiracy` as a flag (default-exclude, sensitivity-test later); `pro.science` irrelevant.
  - Resolve the 50 duplicates (inspect for conflicting labels; dedup with a documented rule).
- **Produces:** a function/CLI that labels any URL table with `domain`, `mbfc_bin`, and credibility flags, **plus** a match-rate report and an unmatched-domain log.
- **Feeds:** engagement filter, all analysis (Track B); cross-checks the pilot (T6).
- **Acceptance:** on the pilot URLs, predicted `mbfc_bin` == hand-assigned bin for every outlet; 10 well-known domains spot-checked correct; unmatched domains logged.
- **Depends-on:** none for the code; T6 pilot for the cross-check.
- **Early finding to carry forward:** bins are **imbalanced** (right = 319 is smallest, least.biased/left.center dominate) → note for sampling/analysis design.

### ☐ T4 — `engagement_filter.py` — ⚠️ data-gated, deferred to Track B
- **Why it's different from T3/T5:** the cutoff *algorithm* is trivial, but its real inputs are defined by the NewsWhip schema we don't have yet — **which** engagement field is canonical (a single total vs. per-platform FB/X/Reddit vs. a NewsWhip velocity/predicted score), what "**daily** engagement" actually means in their export (a per-day value vs. one lifetime number bucketed by publish date), and the **article-vs-domain** level from the methodology. Unlike MBFC (we hold the exact file) and the issue filter (runs on text + keywords we control), this filter's contract can't be finalized until the data reveals it; building it against assumed columns risks rework.
- **Do now (small, optional):** write + unit-test the **pure math only** — `cumulative_cutoff(values, frac=0.99)` returning the index set accounting for ≥99% of a day's total — on synthetic data. Reusable, makes no schema assumptions.
- **Defer to Track B (when data lands):** map the real engagement column(s), lock the "daily" definition + article/domain level against the actual schema, then finalize the filter.
- **Surface to Nisbet now:** which engagement metric is canonical + confirm the per-day cumulative-99% rule (already in §3).
- **Feeds:** corpus construction → scraper input (Track B).

### ☐ T5 — `issue_filter.py`
- **Build:** keyword tagging on headline/lead → issue tag (or drop if none); supports multi-issue logging.
- **Produces:** per-article issue tags.
- **Feeds:** sampling + analysis; corpus construction (Track B).
- **Acceptance:** correctly tags the pilot articles by issue; keyword lists are config-driven (from T2); logs no-issue and multi-issue cases.
- **Depends-on:** T2 (keyword lists), T6 (pilot to test on).

### ☐ T6 — Pilot corpus (~40 URLs, hand-assembled)
- **Build:** `data/pilot/pilot_urls.csv` — ~2–3 URLs in each of the **15 cells** (3 issues × 5 ideology bins), recent (2024–2025). Columns: `url, outlet, domain, mbfc_bin(hand), issue(hand), date`. **Choose outlets present in the MBFC file** so T3 can be cross-checked against them.
- **Produces:** the stand-in test bed for the whole pipeline while NewsWhip is pending.
- **Feeds:** scraper + cleaner + PVD + classifier dev (W2–W4); T3/T5 tests.
- **Acceptance:** all 15 cells filled (≥2 each); every outlet resolvable in MBFC; saved + committed (small, so tracked in git).
- **Depends-on:** none. (Manual curation.)

### ☐ T7 — `codebook/rights_codebook.md` v0.1 (the long pole — start now) ⭐
- **Build:** for each of the 4 CIRIGHTS families (physical integrity / empowerment / worker / justice): a concise **CIRIGHTS-anchored definition**, **positive inclusion** rules (sub-rights in the family — see proposal Appendix B), **negative exclusion** rules (sub-rights of other families), **2–3 worked examples** including **≥1 implicit-logic example** (e.g. "detained without a hearing" ⇒ justice/fair-trial with no explicit "right" word), and initial boundary-case notes (resolved iteratively, not rigidly).
- **Produces:** the rulebook v0.1 and the seed of the gold standard.
- **Feeds:** the rights prompt (W2) and hand-coding (W3); drives the validation loop.
- **Acceptance:** all 4 families drafted with every component; ≥1 implicit example each; `codebook/changelog.md` started with a v0.1 entry; committed.
- **Depends-on:** none. *Start early in the week — it's the critical path.*

### ☐ T8 — (Stretch) Scraper reality-check
- **Build:** run the existing `TextScraper.ipynb` against 3–5 pilot URLs to see what breaks today (bot/AI blockers, missing fields).
- **Produces:** a short "what to fix" note for the W2 scraper rebuild.
- **Feeds:** `scrape.py` design (W2).
- **Acceptance:** notes captured in the master plan / a W2 stub.
- **Depends-on:** T6.

---

## 5. Suggested sequencing within the week

- **Day 1–2:** T1 (repo/config) · start T3 (`mbfc_label.py` — quick, high-value, file in hand) · **send Nisbet the consolidated data + decisions email** (§2 + §3).
- **Day 2–3:** T2 (scope doc) · T6 (pilot corpus) → enables the T3 cross-check and T5.
- **Day 3–5:** **T7 (codebook v0.1 — the long pole)** in parallel with T4/T5 (filters) · finish T3 cross-check.
- **End of week:** Nisbet **Check-in #1** (ratify §3) · reconcile any scope changes back into this doc and the master plan · T8 stretch if time.

## 6. Definition of done (Week 1)

- [ ] Repo + `config.py` + schema committed; `data/*` ignored except `data/pilot/`.
- [ ] `mbfc_label.py` working and cross-checked on the pilot.
- [ ] `engagement_filter.py` + `issue_filter.py` working on synthetic/pilot data.
- [ ] `scope.md` drafted; issue set + keyword lists sent to Nisbet.
- [ ] Pilot corpus (~40 URLs, 15 cells) committed.
- [ ] `rights_codebook.md` v0.1 (4 families) + `changelog.md` committed.
- [x] Nisbet **data ask** emailed (2026-06-14). ☐ Check-in #1 held + §3 decisions recorded here.

## 7. What this unblocks for Week 2

With the pilot + working labeler/filters + codebook v0.1 in hand, Week 2 builds the scraper, cleaner, and the **entire PVD value pipeline** on the pilot — and drafts the rights prompt — none of which needs NewsWhip. By end of W2 a pilot URL flows all the way to a value profile, and we're positioned to start the rights-classifier revision loop in W3.
