#!/usr/bin/env python3
"""
Tier-2 BROWSER scraper -- the universal fallback for everything curl_cffi can't get
(pipeline step 5, Tier 2). One tool, two jobs, NO ProQuest TDM:

  1. BOT-WALLED / JS-RENDERED sites (Akamai Bot Manager etc., e.g. TEGNA local-TV):
     a real Chromium executes JS and passes the bot sensor, yielding full text.
  2. PAYWALLED FLAGSHIPS: run on a PERSISTENT, LOGGED-IN profile -> the browser carries
     your auth cookies, so NYT/WSJ/WaPo/Bloomberg return the full article.

THE RECIPE THAT WORKS (established empirically 2026-06-17):
  patchright (undetected-Playwright fork) + channel="chrome" (real Chrome) +
  headless=False (headed) + persistent context.
  - Vanilla Playwright (headless OR headed, even with webdriver hidden) is blocked by
    Akamai -> "Access Denied". patchright-headed returns the real article (king5 612w,
    11alive 713w). Flagships then pass the bot wall too (paywall snippet w/o login,
    full text once logged in).
  - HEADED is required; on a headless server (GCloud/Quest) run under a virtual display:
        xvfb-run -a python3 src/scrape_browser.py ...

Profile login is a ONE-TIME manual step (cookies persist in --user-data-dir):
    python3 src/scrape_browser.py --login
    # a Chrome window opens; log into the flagships (or the NU library proxy);
    # press Enter in the terminal; cookies are saved to the profile.

Then scrape (reuses the saved session):
    python3 src/scrape_browser.py --domains nytimes.com,wsj.com,washingtonpost.com,bloomberg.com --per-domain 10
    python3 src/scrape_browser.py --domains king5.com,12news.com,11alive.com --per-domain 5   # JS/Akamai cluster

Outputs:
  data/processed/browser_scrape/results.csv     -- per-URL outcome + word count
  data/processed/browser_scrape/text/<uuid>.txt -- extracted text (eyeball quality)
  outputs/reports/browser_scrape.txt            -- yield by domain
"""
import argparse
import os
import time

import pandas as pd
import trafilatura
from patchright.sync_api import sync_playwright

SCRAPE_LIST = "data/processed/corpus_scrape_list.csv"
PROFILE_DIR = "data/processed/browser_profile"          # git-ignored (data/*); holds cookies
OUT_DIR = "data/processed/browser_scrape"
TEXT_DIR = os.path.join(OUT_DIR, "text")
RESULTS = os.path.join(OUT_DIR, "results.csv")
REPORT = "outputs/reports/browser_scrape.txt"

MIN_WORDS = 200
NAV_TIMEOUT = 30_000
SETTLE_MS = 5_000          # let JS run + bot sensor resolve before grabbing content
FLAGSHIPS = ["nytimes.com", "wsj.com", "washingtonpost.com", "bloomberg.com"]


def open_context(p, user_data_dir, headless):
    """The proven config: patchright + real Chrome + (default) headed + persistent.
    Deliberately minimal -- custom UA / init scripts / extra args REDUCE patchright's
    stealth, so we don't set them."""
    os.makedirs(user_data_dir, exist_ok=True)
    return p.chromium.launch_persistent_context(
        user_data_dir, channel="chrome", headless=headless, no_viewport=True)


def login(user_data_dir):
    """Headed session for the one-time manual login; cookies persist in the profile."""
    with sync_playwright() as p:
        ctx = open_context(p, user_data_dir, headless=False)
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        pg.goto("https://www.nytimes.com", wait_until="domcontentloaded")
        print("\n>>> A Chrome window is open. Log into the flagships you want "
              "(NYT/WSJ/WaPo/Bloomberg) or the NU library proxy.")
        input(">>> When done, press Enter here to save the session and close...\n")
        ctx.close()
    print(f"session saved to {user_data_dir}")


def render(pg, url):
    try:
        pg.goto(url, wait_until="domcontentloaded", timeout=NAV_TIMEOUT)
    except Exception as e:
        return None, type(e).__name__
    pg.wait_for_timeout(SETTLE_MS)
    try:
        return pg.content(), None
    except Exception as e:                     # mid-navigation (bot-challenge reload): retry once
        pg.wait_for_timeout(2500)
        try:
            return pg.content(), None
        except Exception as e2:
            return None, type(e2).__name__


def sample(domains, per_domain, seed):
    df = pd.read_csv(SCRAPE_LIST, dtype=str)
    df = df[df["source.domain"].isin(domains)]
    parts = [g.sample(min(per_domain, len(g)), random_state=seed)
             for _, g in df.groupby("source.domain")]
    return pd.concat(parts).reset_index(drop=True) if parts else df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--login", action="store_true", help="one-time manual login")
    ap.add_argument("--domains", default=",".join(FLAGSHIPS),
                    help="comma-separated source.domain values to sample")
    ap.add_argument("--per-domain", type=int, default=10)
    ap.add_argument("--user-data-dir", default=PROFILE_DIR)
    ap.add_argument("--headless", action="store_true",
                    help="run headless (fails on Akamai/flagships; debug only)")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    if args.login:
        login(args.user_data_dir)
        return

    os.makedirs(TEXT_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    domains = [d.strip() for d in args.domains.split(",") if d.strip()]
    samp = sample(domains, args.per_domain, args.seed)
    logged_in = os.path.exists(os.path.join(args.user_data_dir, "Default", "Cookies"))
    print(f"sampling {len(samp)} URLs across {samp['source.domain'].nunique()} "
          f"domains | headed={not args.headless} | profile_has_cookies={logged_in}",
          flush=True)

    results = []
    with sync_playwright() as p:
        ctx = open_context(p, args.user_data_dir, args.headless)
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        for i, row in samp.iterrows():
            t0 = time.time()
            html, err = render(pg, row["link"])
            rec = dict(uuid=row["uuid"], domain=row["source.domain"],
                       mbfc_bin=row["mbfc_bin"], n_words=0, status="", err=err or "")
            if html:
                txt = trafilatura.extract(html, favor_recall=True,
                                          include_comments=False, include_tables=False)
                nw = len(txt.split()) if txt else 0
                rec["n_words"] = nw
                rec["status"] = "ok" if nw >= MIN_WORDS else ("thin" if txt else "no_extract")
                if rec["status"] == "ok":
                    with open(os.path.join(TEXT_DIR, f"{row['uuid']}.txt"), "w") as f:
                        f.write(txt)
            else:
                rec["status"] = "nav_error"
            rec["seconds"] = round(time.time() - t0, 1)
            results.append(rec)
            print(f"  [{i+1}/{len(samp)}] {rec['status']:<10} {rec['n_words']:>5}w  "
                  f"{row['source.domain']}", flush=True)
        ctx.close()

    res = pd.DataFrame(results)
    res.to_csv(RESULTS, index=False)

    L = [f"BROWSER SCRAPE (Tier 2, patchright headed)  |  n={len(res)}  "
         f"profile_has_cookies={logged_in}", f"min_words(ok)={MIN_WORDS}\n",
         "== YIELD BY DOMAIN =="]
    for d in sorted(res["domain"].unique()):
        sub = res[res["domain"] == d]
        nok = int((sub["status"] == "ok").sum())
        med = int(sub[sub["status"] == "ok"]["n_words"].median()) if nok else 0
        flag = "  [FLAGSHIP]" if d in FLAGSHIPS else ""
        L.append(f"  {d:<24} {nok:>2}/{len(sub):<2} ok  median {med:>5}w{flag}")
    nok = int((res["status"] == "ok").sum())
    L.append(f"\n  OVERALL: {nok}/{len(res)} ok ({100*nok/len(res):.0f}%)  "
             f"median {res['seconds'].median():.1f}s/url")
    L.append("\n== STATUS COUNTS ==")
    for s, c in res["status"].value_counts().items():
        L.append(f"  {s:<12}: {c}")
    text = "\n".join(L)
    with open(REPORT, "w") as f:
        f.write(text + "\n")
    print("\n" + text, flush=True)
    print(f"\nwrote {REPORT}\nwrote {RESULTS}", flush=True)


if __name__ == "__main__":
    main()
