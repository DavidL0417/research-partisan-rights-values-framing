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

## Programs (Track A, data-independent)

- `src/mbfc_label.py` — URL → registrable domain → MBFC ideology bin + credibility flags. Uses a
  **merged reference**: the dual-axis Idiap table (`data/reference/mbfc_idiap_raw.csv`) as primary +
  the one-hot `edit_ecn` file as a coverage fallback (provenance: `data/reference/SOURCES.md`). Emits
  a match-rate report and an unmatched-domain log. Run `python src/mbfc_label.py --self-test`.

Everything is under git; the methodology and execution plans are kept current as the project evolves.
