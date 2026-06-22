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

FLAGSHIP STATUS (pilot-validated 2026-06-17, logged-in profile):
  - WSJ ........ works out of the box (NU Piano SSO entitlement).
  - WaPo ....... works with a personal/institutional WaPo login.
  - Bloomberg .. works once logged in.
  - NYT ........ behind DataDome (HTTP 403 + captcha-delivery.com CAPTCHA). NOT a
                 paywall -- the account is entitled. A human solves the CAPTCHA ONCE;
                 the `datadome` clearance cookie then covers the batch (re-solve when it
                 expires). Use --solve-wait to pause for the manual solve during warm-up.
  Subscriptions used: WaPo, Daily Wire, Epoch Times are personal subs (CANCEL when the
  project ends). The rest is institutional (NU) or open.

DEPLOYMENT (Quest / GCloud):
  - Tier-1 (curl_cffi, src/pilot_scrape.py) is pure HTTP -> runs anywhere with outbound
    internet, no display.
  - Tier-2 (this script) needs a REAL (non-headless) Chrome. On a headless Linux box run
    it under a virtual framebuffer:  xvfb-run -a python3 src/scrape_browser.py ...
  - Auth travels in the profile: log in + solve NYT LOCALLY (on a Mac with a screen),
    then COPY data/processed/browser_profile to the server; cookies persist, so the
    headless run reuses the authenticated session (no interactive login on the server).
  - NYT DataDome clearance expires -> either run the NYT subset locally, refresh the
    profile periodically, or add a CAPTCHA-solving API. GCloud can also expose a remote
    desktop (Chrome Remote Desktop / VNC) for occasional manual solves; HPC nodes
    (Quest) are headless AND often have NO outbound internet on compute nodes -> prefer a
    GCloud VM for scraping, reserve Quest for the LLM/analysis stage.

Profile login is a ONE-TIME manual step (cookies persist in --user-data-dir):
    python3 src/scrape_browser.py --login
    # a Chrome window opens; log into the flagships + subs (NYT/WSJ/WaPo/Bloomberg/
    # dailywire/theepochtimes) or the NU library proxy; press Enter to save + close.

Then scrape (reuses the saved session):
    python3 src/scrape_browser.py --domains nytimes.com,wsj.com,washingtonpost.com,bloomberg.com --per-domain 10 --solve-wait 90
    python3 src/scrape_browser.py --domains king5.com,12news.com,11alive.com --per-domain 5   # JS/Akamai cluster

Outputs:
  data/processed/browser_scrape/results.csv     -- per-URL outcome + word count
  data/processed/browser_scrape/text/<uuid>.txt -- extracted text (eyeball quality)
  outputs/reports/browser_scrape.txt            -- yield by domain
"""
import argparse
import os
import re
import time
from urllib.parse import urlparse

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
# sites to visit during --login so the user can authenticate them all in one pass
AUTH_SITES = FLAGSHIPS + ["dailywire.com", "theepochtimes.com"]
WARMUP_MS = 8_000                              # homepage settle to clear the bot sensor
RETRY_WAITS = (SETTLE_MS, 9_000, 14_000)       # escalating settle on a repeated challenge
# Challenge detection is TWO-TIER on purpose. Bot-vendor SCRIPT/endpoint names ship on NORMAL
# pages too -- e.g. Advance Local (oregonlive / al.com / masslive / nj.com / mlive / pennlive /
# cleveland.com ...) embeds the DataDome script on EVERY article -- so the bare string
# "datadome" is NOT evidence of a wall. Matching it blindly false-flagged thousands of
# fully-accessible articles as `blocked` (and 3 in a row then tripped the same-word-count rule,
# skipping whole domains). So we separate:
STRONG_MARKERS = (             # interstitial TEXT that only shows ON a challenge/deny page
    "access denied", "pardon our interruption", "just a moment",
    "verify you are human", "are you a human", "enable javascript and cookies",
    "/sorry/index", "request unsuccessful",
    "press & hold", "press and hold",                    # HUMAN/PerimeterX press-and-hold
)
SCRIPT_MARKERS = (             # vendor SCRIPT/endpoint names -- present on normal pages too
    "datadome", "humansecurity", "captcha-delivery", "geo.captcha", "px-captcha",
    "reference #",             # Akamai error ref (also weak: can appear in real copy)
)
BLOCK_MARKERS = STRONG_MARKERS + SCRIPT_MARKERS          # back-compat alias
MIN_VISIBLE_WORDS = 50         # a bare challenge/deny interstitial carries almost no body text;
                               # any real page (article + nav + footer) clears this easily

_SCRIPT_STYLE_RE = re.compile(r"<(script|style|noscript)\b[^>]*>.*?</\1>", re.I | re.S)
_TAG_RE = re.compile(r"<[^>]+>")


def _visible_words(html):
    """Rough count of human-visible words: drop <script>/<style> bodies and all tags, count
    what's left. Cheap content/no-content discriminator (not a full extraction)."""
    s = _SCRIPT_STYLE_RE.sub(" ", html)
    return len(_TAG_RE.sub(" ", s).split())


def open_context(p, user_data_dir, headless):
    """The proven config: patchright + real Chrome + (default) headed + persistent.
    Deliberately minimal -- custom UA / init scripts / extra args REDUCE patchright's
    stealth, so we don't set them."""
    os.makedirs(user_data_dir, exist_ok=True)
    return p.chromium.launch_persistent_context(
        user_data_dir, channel="chrome", headless=headless, no_viewport=True)


def fresh_page(ctx):
    """A live (non-closed) page -- resilient to the user closing a tab mid-login."""
    for pg in ctx.pages:
        if not pg.is_closed():
            return pg
    return ctx.new_page()


def referer_for(url):
    """Homepage referer for an article URL -- in-site navigation looks less bot-like."""
    host = urlparse(url).netloc
    return f"https://{host}/" if host else None


def login(user_data_dir, sites=AUTH_SITES):
    """Headed session for the one-time manual login; cookies persist in the profile.
    Visits each auth site in turn so the user can sign into them all in one pass."""
    with sync_playwright() as p:
        ctx = open_context(p, user_data_dir, headless=False)
        pg = fresh_page(ctx)
        pg.goto(f"https://www.{sites[0]}", wait_until="domcontentloaded")
        pg.bring_to_front()
        print("\n>>> A Chrome window is open. Sign into each outlet you have access to:")
        print("      " + ", ".join(sites))
        print(">>> (Use this tab; open the others as needed.) NYT: solve the DataDome "
              "CAPTCHA so the clearance cookie is saved.")
        input(">>> When done, press Enter here to save the session and close...\n")
        ctx.close()
    print(f"session saved to {user_data_dir}")


def looks_blocked(html):
    """True only if the page is a bot-challenge / access-denied INTERSTITIAL, not real content.

    - STRONG markers (interstitial text like 'press & hold', 'verify you are human') => wall.
    - SCRIPT markers (vendor script names like 'datadome') => wall ONLY when the page also has
      almost no visible body text. A real challenge page is nearly empty; an article that merely
      *embeds* the vendor's script (Advance Local et al.) is full of text and is NOT a wall.
    """
    if not html or len(html) < 2000:
        return True
    h = html[:6000].lower()
    if any(m in h for m in STRONG_MARKERS):
        return True
    if any(m in h for m in SCRIPT_MARKERS):
        return _visible_words(html) < MIN_VISIBLE_WORDS
    return False


def warm_up(pg, domains, log, solve_wait=0, solve_domains=None):
    """Visit each domain's homepage once to clear the bot sensor + refresh clearance
    cookies. Because we run HEADED, this also gives a human a window to solve a one-off
    challenge (e.g. NYT's DataDome CAPTCHA, or a local-TV press-and-hold) -- the resulting
    clearance cookie then covers that domain's article loads for the rest of the session.
    With --solve-wait > 0 it brings the window forward and polls while you solve a blocked
    homepage. solve_domains limits which domains prompt for a manual solve (default
    FLAGSHIPS; a --retry-blocked mop-up passes its full target set so local-TV walls
    prompt too)."""
    solve_set = FLAGSHIPS if solve_domains is None else solve_domains
    try:
        pg.bring_to_front()
    except Exception:
        pass
    for d in sorted(domains):
        try:
            pg.goto(f"https://www.{d}/", wait_until="domcontentloaded", timeout=NAV_TIMEOUT)
            pg.wait_for_timeout(WARMUP_MS)
            if solve_wait and d in solve_set and looks_blocked(pg.content()):
                pg.bring_to_front()
                log(f"  warm-up {d:<22} BLOCKED -- SOLVE IT IN THE WINDOW "
                    f"(polling up to {solve_wait}s)...")
                for _ in range(max(1, solve_wait // 5)):
                    pg.wait_for_timeout(5000)
                    if not looks_blocked(pg.content()):
                        break
            state = "BLOCKED" if looks_blocked(pg.content()) else "cleared"
            log(f"  warm-up {d:<22} {state:<8} «{pg.title()[:40]}»")
        except Exception as e:
            log(f"  warm-up {d:<22} {type(e).__name__}")


def render(pg, url, solve_wait=0):
    """Navigate, let JS + bot-sensor settle; retry with longer waits if challenged.

    If the article is still blocked after the retries AND solve_wait>0 (used for
    flagship/DataDome domains, i.e. NYT), bring the window forward and poll while a human
    solves the CAPTCHA on the *article* page -- the resulting clearance cookie then covers
    the rest of that domain's articles until it expires. This is what lets a long NYT run
    re-prompt for a fresh solve every time DataDome's clearance lapses."""
    html, last = None, None
    for wait in RETRY_WAITS:
        try:
            pg.goto(url, wait_until="domcontentloaded", referer=referer_for(url),
                    timeout=NAV_TIMEOUT)
        except Exception as e:
            last = type(e).__name__
            continue
        pg.wait_for_timeout(wait)
        try:
            html = pg.content()
        except Exception:                      # mid-navigation reload (challenge): settle, retry
            pg.wait_for_timeout(2500)
            try:
                html = pg.content()
            except Exception as e:
                last = type(e).__name__
                continue
        if not looks_blocked(html):
            return html, None
        last = "blocked"
    if last == "blocked" and solve_wait:       # interactive re-solve (NYT DataDome)
        try:
            pg.bring_to_front()
        except Exception:
            pass
        print(f">>> CAPTCHA on {url[:70]} -- SOLVE IT IN THE WINDOW "
              f"(polling up to {solve_wait}s)...", flush=True)
        for _ in range(max(1, solve_wait // 5)):
            pg.wait_for_timeout(5000)
            try:
                html = pg.content()
            except Exception:
                continue
            if not looks_blocked(html):
                return html, None
    return (None if last == "blocked" else html), last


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
    ap.add_argument("--solve-wait", type=int, default=0,
                    help="seconds to pause on a blocked homepage so a human can solve "
                         "the CAPTCHA (e.g. NYT DataDome); 0 = unattended/server run")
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
        pg = fresh_page(ctx)
        print("warming up domains (clearing bot sensors) ...", flush=True)
        warm_up(pg, set(samp["source.domain"]), lambda m: print(m, flush=True),
                solve_wait=args.solve_wait)
        print("scraping ...", flush=True)
        for i, row in samp.iterrows():
            t0 = time.time()
            pg = fresh_page(ctx)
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
                rec["status"] = "blocked" if err == "blocked" else "nav_error"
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
