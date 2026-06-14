# SURG — Partisan Rights & Values Framing in U.S. News Coverage

Computational social-science project (Northwestern, Prof. Erik Nisbet's CCPP Lab) measuring how
ideologically different U.S. news outlets frame the same policy controversies through **values**
(Schwartz / Personal Values Dictionary), **rights** (CIRIGHTS families, LLM-classified), and
**affected parties** (HURIDOCS, LLM-classified). SURG-funded, summer 2026 (Jun 15 – Aug 9).

## Working agreements (read every session)

- **The execution plans are LIVING DOCUMENTS — keep them current.** As the project evolves,
  update [SURG_Execution_Plan_Week_by_Week.md](SURG_Execution_Plan_Week_by_Week.md) (the master
  8-week plan) and the active weekly plan (e.g. [Week_1_Execution_Plan.md](Week_1_Execution_Plan.md))
  to reflect what actually happened, what changed, and what's next. Check off completed tasks, record
  decisions once made, and revise week boundaries here rather than letting the plan drift from reality.
- **Everything is in git — commit as you go.** This repo exists to track how the project evolves.
  Make focused commits when a piece of work lands (a program written, a codebook version, a plan
  revised, a decision locked).
- **Codebook + prompts are versioned.** Record every change in `codebook/changelog.md` with the reason.
- **Two-track discipline.** The only hard dependency is the NewsWhip corpus. Keep data-independent
  work (codebook, scraper, PVD, prompts, validation harness) moving regardless of data status — see
  the master plan's two-track strategy.

## Key files

- `SURG_Execution_Plan_Week_by_Week.md` — master 8-week plan (the "how")
- `Week_1_Execution_Plan.md` — current week's detailed execution plan
- `mbfc_05.30_edit_ecn.xlsx` — MBFC ideology reference (6,391 rows; one-hot bins + credibility flags)
- `TextScraper.ipynb` — original scraper, to be rebuilt (~2 yrs old, single newspaper3k pass)
- `2501.13802v2_finetuning_example.pdf` — climate-misinformation LLM paper (fine-tuning template)
- `SURG Submission/` — funded proposal + Gantt chart

## Status

- **Open blocker:** NewsWhip 2023–2025 corpus — requesting from Prof. Nisbet (export files and/or
  NewsWhip access). Nothing in Week 1 depends on it.
- **Active:** Week 1 — data-independent foundation work (Track A). See the Week 1 plan.
