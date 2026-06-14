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
- **Everything is in git — commit as you go.** This repo exists to track how the project evolves.
  Make focused commits when a piece of work lands (a program written, a codebook version, a plan
  revised, a decision locked).
- **Codebook + prompts are versioned.** Record every change in `codebook/changelog.md` with the reason.
- **Two-track discipline.** The only hard dependency is the NewsWhip corpus. Keep data-independent
  work (codebook, scraper, PVD, prompts, validation harness) moving regardless of data status — see
  the master plan's two-track strategy.

## Key files

- `6.14 - SURG Methodology.md` — canonical CURRENT methodology (local successor to the frozen May 18 Notion baseline)
- `6.14 - SURG Weekly Execution Plan.md` — master 8-week plan (the "how")
- `6.14 - SURG Week 1 Execution Plan.md` — current week's detailed execution plan
- `mbfc_05.30_edit_ecn.xlsx` — MBFC ideology reference (6,391 rows; one-hot bins + credibility flags)
- `TextScraper.ipynb` — original scraper, to be rebuilt (~2 yrs old, single newspaper3k pass)
- `2501.13802v2_finetuning_example.pdf` — climate-misinformation LLM paper (fine-tuning template)
- `SURG Submission/` — funded proposal + Gantt chart

## Status

- **Open blocker:** NewsWhip 2023–2025 corpus — requesting from Prof. Nisbet (export files and/or
  NewsWhip access). Nothing in Week 1 depends on it.
- **Active:** Week 1 — data-independent foundation work (Track A). See the Week 1 plan.
