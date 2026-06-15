# Pilot corpus — provenance

`pilot_urls.csv` is the hand-assembled stand-in corpus (Week 1 T6) that lets Track A —
scraper, cleaner, PVD scorer, rights classifier, validation harness — be built and tested
**before** the NewsWhip corpus arrives. It is small, so it is tracked in git.

## Shape
- **39 URLs** across **15 cells** (3 issues × 5 MBFC ideology bins).
  - **Open-access base:** 2 per cell × 15 = 30 (free-web outlets).
  - **Paid flagships:** +9 (one per cell in L / RC / R, across all 3 issues) — see "Paid platforms" below.
  - Per-cell counts: L=3, LC=2, LB=2, RC=3, R=3.
- Issues: `immigration`, `reproductive_rights`, `lgbtq`.
- Bins → outlets:
  | Bin | Open-access | Paid flagship (added) |
  |---|---|---|
  | L  | msnbc.com | thenation.com |
  | LC | npr.org | *(none yet — see below)* |
  | LB | thehill.com | *(none yet — see below)* |
  | RC | washingtontimes.com | thedispatch.com |
  | R  | foxnews.com, breitbart.com | nationalreview.com |

## Columns
`article_id, url, outlet, domain, mbfc_bin, issue, date, title, access`
- `mbfc_bin` is **verified**, not just hand-guessed: every URL was run through `src/mbfc_label.py`
  and its predicted bin **equals** the bin recorded here (T3↔T6 cross-check, **39/39** — see
  `outputs/reports/pilot_urls_match_report.txt`).
- `access` = retrieval path: **`open`** (free web, scraper should work) · **`nu`** (paywalled/metered;
  retrieve full text via Northwestern — NYT/WSJ direct pass, or the Factiva / Nexis Uni / ProQuest /
  Access World News databases for others).
- `date` is filled where derivable from the URL (npr, washingtontimes, breitbart, national review
  year-month); blank for slug/ID URLs — the real publication date is derived at scrape time.

## How the URLs were sourced
Real, indexed articles found via domain-restricted web search (queried per outlet + issue, biased to
2025). **No URLs were hand-invented.** Articles were chosen to be clearly on-issue and recent.

## Paid platforms & Northwestern access (verified 2026-06-15)
- **Reading access (manual — fine for this tiny pilot):** NYT direct pass, WSJ direct pass, and the
  Factiva / Nexis Uni / ProQuest / Access World News databases. David can open and copy a handful of
  articles legitimately.
- **Bulk / TDM access (the corpus-scale path):** **ProQuest TDM Studio is confirmed at NU** (NetID
  account; Python/R Workbench by request; exportable datasets — `libguides.northwestern.edu/tdm`). It
  covers WSJ / WaPo / LA Times / USA Today / Chicago Tribune (NYT partial). **No confirmed bulk/TDM
  path for Reuters/AP wires** — data-librarian consult or descope.
- **Never** use credential/user-agent spoofing to scrape paywalled sites — violates publisher ToS and
  NU library licenses (can revoke the institution's access).

Three paid flagships are already in the corpus (`access=nu`): **The Nation** (L), **The Dispatch** (RC),
**National Review** (R) — these are crawlable open-web reads; the print flagships below are the TDM ones.

### Still to add by hand (crawler can't reach these — David has direct NU access)
Anthropic's search crawler is blocked by several paywalled flagships, so their article URLs cannot be
harvested or verified by the tooling: **nytimes.com, wsj.com, washingtonpost.com, reuters.com,
nypost.com, theatlantic.com, latimes.com, ft.com, economist.com, theguardian.com, vox.com**.
To enrich **LC** (NYT, WaPo, Atlantic, LA Times → all LC) and **LB** (Reuters, FT, Economist → all LB),
and add **WSJ/NY Post** to RC, paste a few real article URLs on the three issues; they'll be appended
and bin-verified the same way. (Their bins in our reference are already confirmed: NYT/WaPo/Atlantic/
LAT = LC, WSJ/NYPost = RC, Reuters/FT/Economist = LB.)

> **Track-B note:** at scale, paywalled *print flagships* come from **ProQuest TDM Studio** (by query —
> publication+date+keyword — not by NewsWhip URL), not from scraping; this needs a NewsWhip↔ProQuest
> match step. Wire services (Reuters/AP) have **no confirmed licensed bulk path** at NU. Open-web outlets
> still scrape from the URL. (See master plan W2 `scrape.py` — the three retrieval buckets.)

## Caveats
- The pilot is intentionally **less outlet-diverse** than the eventual corpus; open outlets dominate
  because of the crawler limits above. Adding the paywalled flagships (above) closes that gap.
- **Bins reflect our merged reference** (Idiap dual-axis primary + edit_ecn fallback). If the reference
  changes, re-run the labeler and reconcile.
- **Expandable** to ~3/cell everywhere, or to ~150 per the master plan §9 slip contingency.

## Regenerate the cross-check
```bash
python src/mbfc_label.py --input data/pilot/pilot_urls.csv --url-col url \
    --output outputs/reports/pilot_urls_labeled.csv
```
