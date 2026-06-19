#!/usr/bin/env python3
"""
One-off A/B diagnostic: re-render a sample of Tier-2 `thin` URLs SINGLE-TAB with a long
settle and NO asset-blocking (the gentlest possible render), to tell two look-alike causes
of "thin" apart:

  UNDER-RENDER  -> the 40-way swarm starved each tab's JS in its 5s settle, so the article
                   body hadn't hydrated when we grabbed the HTML. Gentle single-tab render
                   recovers full text. FIX: lower swarm --concurrency + longer settle.
  REAL WALLS    -> soft paywall / consent teaser on a site we're not logged into. Gentle
                   render is still ~120 words. NOT fixable by tuning; ~20% is the ceiling.

Read-only: prints per-URL old(swarm) vs new(single-tab) word counts + a recovery rate. Does
NOT write the ledger, so the sampled URLs stay `thin` for the real run to handle.

    python3 src/diag_thin_render.py --n 30 --settle 10
"""
import argparse
import os
import random
import statistics
import sys

import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
import pilot_scrape as t1
import scrape_browser as t2
import scrape_driver as sd
from patchright.sync_api import sync_playwright


def sample_thin(n, seed):
    """n thin Tier-2 records, diversified one-per-domain first for a representative spread."""
    L = sd.load_ledger()
    thin = [(u, r) for u, r in L.items()
            if r.get("tier") == "2" and r.get("status") == "thin"]
    random.Random(seed).shuffle(thin)
    seen, picked = set(), []
    for u, r in thin:
        if r["domain"] not in seen:
            seen.add(r["domain"]); picked.append((u, r))
        if len(picked) >= n:
            break
    for u, r in thin:                       # backfill if fewer domains than n
        if len(picked) >= n:
            break
        if (u, r) not in picked:
            picked.append((u, r))
    return picked[:n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--settle", type=int, default=10, help="seconds to let JS hydrate")
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()

    picked = sample_thin(args.n, args.seed)
    old = {u: int(r.get("n_words") or 0) for u, r in picked}
    links = pd.read_csv(sd.SCRAPE_LIST, dtype=str, usecols=["uuid", "link"])
    links = links[links.uuid.isin(old)].set_index("uuid")["link"].to_dict()

    rows = []
    with sync_playwright() as p:
        ctx = t2.open_context(p, t2.PROFILE_DIR, headless=False)
        for i, (u, r) in enumerate(picked, 1):
            link, dom = links.get(u), r["domain"]
            if not link:
                continue
            new, st = 0, "nav_error"
            try:
                pg = t2.fresh_page(ctx)
                pg.goto(link, wait_until="domcontentloaded",
                        referer=t2.referer_for(link), timeout=30_000)
                pg.wait_for_timeout(args.settle * 1000)
                html = pg.content()
                if t2.looks_blocked(html):              # give a challenge more time once
                    pg.wait_for_timeout(6_000)
                    html = pg.content()
                if t2.looks_blocked(html):
                    st = "blocked"
                else:
                    text, _ = t1.extract(html)
                    new, st = sd.classify(text)
            except Exception as e:
                st = type(e).__name__
            rows.append((dom, old[u], new, st))
            print(f"  [{i:>2}/{len(picked)}] {dom:<26} {old[u]:>4}w -> {new:>4}w  {st}",
                  flush=True)
        ctx.close()

    recov = [r for r in rows if r[3] == "ok"]
    olds, news = [r[1] for r in rows], [r[2] for r in rows]
    rate = len(recov) / len(rows) if rows else 0
    print(f"\n== A/B RESULT (single-tab, {args.settle}s settle, no asset-block) ==")
    print(f"  sample : {len(rows)} thin URLs / {len(set(r[0] for r in rows))} domains")
    print(f"  NOW OK : {len(recov)}/{len(rows)} ({100*rate:.0f}%)   <- recovery rate")
    print(f"  median : {statistics.median(olds):.0f}w (swarm) -> "
          f"{statistics.median(news):.0f}w (single-tab)")
    print(f"  >=2x larger: {sum(1 for r in rows if r[2] >= max(1,r[1])*2)}/{len(rows)}")
    print("  VERDICT:", "UNDER-RENDER -> tune swarm (lower --concurrency, longer settle)"
          if rate >= 0.40 else
          "REAL WALLS -> thin is genuine; ~20% is the commodity ceiling, continue as-is")


if __name__ == "__main__":
    main()
