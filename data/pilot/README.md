# Pilot corpus — provenance

`pilot_urls.csv` is the hand-assembled stand-in corpus (Week 1 T6) that lets Track A —
scraper, cleaner, PVD scorer, rights classifier, validation harness — be built and tested
**before** the NewsWhip corpus arrives. It is small, so it is tracked in git.

## Shape
- **30 URLs** = **2 per cell × 15 cells** (3 issues × 5 MBFC ideology bins).
- Issues: `immigration`, `reproductive_rights`, `lgbtq`.
- Bins → outlets (one open-access outlet per bin; R uses two):
  | Bin | Outlet(s) |
  |---|---|
  | L  | msnbc.com |
  | LC | npr.org |
  | LB | thehill.com |
  | RC | washingtontimes.com |
  | R  | foxnews.com, breitbart.com |

## Columns
`article_id, url, outlet, domain, mbfc_bin, issue, date, title`
- `mbfc_bin` is **verified**, not just hand-guessed: every URL was run through `src/mbfc_label.py`
  and its predicted bin **equals** the bin recorded here (T3↔T6 cross-check, 30/30 — see
  `outputs/reports/pilot_urls_match_report.txt`).
- `date` is filled where it appears in the URL path (npr, washingtontimes, breitbart); left blank
  for slug/ID URLs (msnbc, thehill, some fox) — the real publication date is derived at scrape time.

## How the URLs were sourced
Real, indexed articles found via domain-restricted web search (queried per outlet + issue, biased to
2025). No URLs were hand-invented. Articles were chosen to be clearly on-issue and recent.

## Caveats (read before expanding)
- **Outlet selection was constrained by the search crawler.** Anthropic's web-search user agent cannot
  access several paywalled flagships (nytimes.com, wsj.com, reuters.com, theguardian.com, nypost.com,
  vox.com), so this pilot uses open, crawlable outlets in each bin. That is *good* for early scraper/
  PVD/classifier dev (no paywalls), but the pilot is **less outlet-diverse** than the eventual corpus.
  Adding the paywalled flagships later is worthwhile precisely as **scraper stress-tests**.
- **Bins reflect our merged reference** (Idiap dual-axis primary + edit_ecn fallback). If the reference
  changes, re-run `python src/mbfc_label.py --input data/pilot/pilot_urls.csv` and reconcile.
- **Expandable:** to ~3/cell (~45) for better-powered dev samples, or to ~150 per the master plan's §9
  slip contingency if NewsWhip is late.

## Regenerate the cross-check
```bash
python src/mbfc_label.py --input data/pilot/pilot_urls.csv --url-col url \
    --output outputs/reports/pilot_urls_labeled.csv
```
