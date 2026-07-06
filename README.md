# SURG — Partisan Rights & Values Framing in U.S. News Coverage

Computational social-science pipeline (Northwestern, Prof. Erik Nisbet's CCPP Lab) measuring how
ideologically different U.S. news outlets frame the same policy controversies through **values**
(Schwartz / Personal Values Dictionary), **rights** (CIRIGHTS families, LLM-classified), and
**affected parties** (HURIDOCS, LLM-classified). SURG-funded, summer 2026.

## Canonical docs (read these first — they are living documents)

- **[6.14 - SURG Methodology.md](<6.14 - SURG Methodology.md>)** — the current methodology (single source of truth for the *method*).
- **[6.14 - SURG Weekly Execution Plan.md](<6.14 - SURG Weekly Execution Plan.md>)** — the master 8-week plan (the *how/when*).
- **[6.14 - SURG Week 1 Execution Plan.md](<6.14 - SURG Week 1 Execution Plan.md>)** — the current week's detailed plan.
- **[CLAUDE.md](CLAUDE.md)** — working agreements (naming, living-document discipline, two-track strategy).

## Repository layout

```
config.py                 # shared data contract: schema, paths, params, thresholds, model pins
data/
  pilot/                  # hand-assembled pilot corpus (TRACKED in git)
  raw/ interim/ scraped/ clean/ final/   # corpus stages (gitignored, created at runtime)
codebook/                 # rights_codebook.md, affected_party_codebook.md, changelog.md
prompts/                  # LLM prompts + JSON schemas (W2+)
src/                      # the programs (mbfc_label.py, issue_filter.py, ... ; analysis/)
validation/               # dev/holdout samples, gold labels, metrics
outputs/                  # figures, tables, run reports
paper/                    # write-up
```

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -c "import config"        # sanity check; also creates runtime data dirs
```

## Programs (`src/`)

The pipeline in run order. Steps 1–5 (corpus + scrape) are built. Of the measurement half, the
**values arm is complete** (PVD scoring + inference + stance audit + figures — see
`paper/6.27 - Values Arm — Methodology & Findings.md` for that program chain) and the **rights arm pilot
harness is built** (below); affected parties is not started.

**Corpus construction & filtering (pipeline steps 1–4)**
- `mbfc_label.py` — URL → registrable domain → MBFC ideology bin (L/LC/LB/RC/R) + credibility flags.
  **Merged reference**: dual-axis Idiap table (`data/reference/mbfc_idiap_raw.csv`) primary + one-hot
  `edit_ecn` fallback (provenance: `data/reference/SOURCES.md`). Match-rate + unmatched-domain reports.
  Run `python src/mbfc_label.py --self-test`.
- `eda_newswhip.py` — EDA / inventory profiler for the NewsWhip 2023–2025 corpus (schema, coverage,
  outlet mix) — drives the data-gated filter decisions.
- `variant_overlap.py` — overlap between the three NewsWhip engagement variants (same daily field
  ranked 3 ways) to decide how to union them.
- `issue_probe.py` — first-pass issue **sizer** (transparent keyword sizing; NOT the final classifier —
  NewsWhip's own topic/entity fields were dropped at collection).
- `build_corpus.py` — the build itself: NewsWhip variants → MBFC-binned → issue- + engagement-filtered
  → **253,888 scrape-ready URLs** (`data/processed/corpus_scrape_list.csv`).

**Scrape — two-tier, all-local (pipeline step 5)**
- `pilot_scrape.py` — Tier-1 cascade validation pilot (`curl_cffi`+Trafilatura, bs4 floor); reports
  yield by bin/domain. Established "fetch, not parse" + the ~81% Tier-1 rate.
- `scrape_browser.py` — Tier-2 logged-in **headed `patchright`** browser for bot-walled/JS sites +
  paywalled flagships. Holds `--login` (one-time auth) and the NYT DataDome `--solve-wait` path.
- `scrape_driver.py` — unified **Tier-1 → Tier-2** driver: routes, resumable ledger
  (`data/processed/scrape_status.csv`), retention-by-MBFC-bin report. Serial Tier-2.
- `scrape_browser_async.py` — **async domain-sharded Tier-2** (the parallel swarm that makes the
  all-local full run ~half a day): one shared-auth Chrome context, per-domain semaphore cap,
  domain-interleaved work, resource-blocking. Same ledger/report as the driver. NYT excluded by default.

**Rights arm — pilot harness (codebook v0.2, adapts the validated stance harness)**
- `segment_paragraphs.py` — corpus-wide **paragraph table** (the rights/affected-party unit):
  fulltext → `data/processed/paragraphs.parquet` (5.48M paragraphs, one line = one Trafilatura
  block; `n_words`/`boilerplate` as columns so each consumer picks its own gate).
- `sample_rights_pilot.py` — stratified pilot sampler (issue × pole, oversampling reproductive +
  LGBTQ, seeded known-hard cases) → `data/pilot/rights_pilot_instances.json` (references only).
- `build_rights_pilot.py` — blind **multi-label** coding tool (7 families + other/unknown, evidence
  span + confidence + 3-way stance per label) → `results/rights_pilot_coder.html` (gitignored).
- `rights_slice_data.py` — single wave-aware loader for the Stage-1 preview slice (waves 1+2,
  15,549 paragraphs); every slice consumer reads through it.

**Affected-party arm — pilot harness (codebook v0.1, the rights playbook verbatim)**
- `sample_affected_pilot.py` — stage-2 pilot sampler over the pooled slice's **rights-positive**
  paragraphs (issue × pole core + label-seeded hard cases: dual-claim woman/fetus, rtl-only,
  parents'-rights, public/state, protest) → `data/pilot/affected_pilot_instances.json`
  (references + stage-1 labels/evidence, stance stripped).
- `build_affected_pilot.py` — blind **single-label** coding tool (6 core + 2 provisional party
  labels + other/unspecified/unknown; shows the stage-1 rights claims per card; evidence +
  confidence) → `results/affected_pilot_coder.html` (gitignored).
- `affected_party_llm.py` — the stage-2 classifier (nano, prompt `apv01`): single party label +
  verbatim evidence + confidence; sees paragraph + article + stage-1 labels, blind to outlet/pole;
  scores itself against a coder export when one exists.

(`src/tdm_studio/` is a leftover diagnostic from the **dropped** ProQuest TDM approach.)

Everything is under git; the methodology and execution plans are kept current as the project evolves.
