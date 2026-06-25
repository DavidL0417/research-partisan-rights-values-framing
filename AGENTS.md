# AGENTS.md — operating guide for AI agents in this repo

Portable rules-of-engagement for any AI agent (Claude Code, etc.) working here.
**Project detail lives in [CLAUDE.md](CLAUDE.md)** — methodology, current status, key files, the two-track
plan, scraper rules, file naming. Read it first. This file covers the cross-cutting *working discipline*,
with emphasis on version control (the thing most easily neglected).

## Version control — commit at every checkpoint

This repo exists to record how the project evolves, so the history must stay dense and legible. Do **not**
let changes pile up (no "50 uncommitted files" — if that happens, something was skipped).

- **Commit when a unit of work lands.** A checkpoint is any of: a program written or changed, an analysis
  (re-)run, a codebook/prompt version, a figure/report/table regenerated, a plan or decision recorded, a
  living doc updated. Finish one → commit before moving on.
- **Focused commits, clear messages.** One logical change per commit; the subject says *what* and *why*.
  End every commit message with:
  `Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>`
- **Solo research repo → commit directly to `main`.** No PR flow; `main` is the working line and each commit
  is a checkpoint. Push only when the user asks.
- **Leave a clean tree at the end of a session** — everything either committed or deliberately ignored.

## What to commit vs. never commit

**Commit:** authored docs (`M.DD - Title With Spaces.md`), source (`src/*.py`), codebooks/prompts, the
deliverable artifacts in `outputs/{reports,tables,figures}/` and `results/*.html`, reference tables
(`data/reference/`), the hand-assembled pilot corpus (`data/pilot/`).

**Never commit (already in `.gitignore`):** the NewsWhip corpus and scraped full text (`data/processed/`,
`*_scraped.*`), the patchright `browser_profile`, secrets/keys/credentials, runtime **logs**
(`outputs/logs/`) and per-run **diagnostics** (`outputs/diag/`), `.DS_Store`, Python caches. If a run
produces churn, ignore it — don't track it.

## Everything else

File naming, living-document discipline, the canonical methodology hierarchy, the two-track strategy, and the
standing scraper rules (3× block auto-skip + circuit-breaker) all live in **[CLAUDE.md](CLAUDE.md)**. When a
working agreement changes, update CLAUDE.md; keep this file focused on agent operating discipline.
