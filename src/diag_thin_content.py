#!/usr/bin/env python3
"""
Characterize WHAT the Tier-2 `thin`/`blocked` pages actually are -- by reading the text, not
just the word count. Re-renders a sample, extracts text, scans for paywall / consent / login
markers, and prints a snippet of each so a human can eyeball "real short article" vs
"paywall teaser" vs "cookie/consent wall" vs "junk extraction".

Saves each sample's full text to outputs/diag/<status>_<domain>_<uuid>.txt for closer reading.
Read-only on the ledger.

    python3 src/diag_thin_content.py --n-thin 18 --n-blocked 12
"""
import argparse
import os
import random
import sys

import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
import pilot_scrape as t1
import scrape_browser as t2
import scrape_driver as sd
from patchright.sync_api import sync_playwright

OUTDIR = "outputs/diag"
PAYWALL = ["subscribe", "subscription", "sign in", "log in", "logged in", "create a free",
           "create an account", "already a subscriber", "for subscribers", "subscribers only",
           "unlimited access", "to continue reading", "continue reading", "to read the full",
           "read the full story", "this article is for", "register to", "registration",
           "you have reached", "article limit", "metered", "premium", "support our journalism",
           "become a member", "subscriber-only", "paid subscribers"]
CONSENT = ["we use cookies", "we value your privacy", "accept all", "accept cookies",
           "cookie policy", "manage preferences", "privacy choices", "gdpr consent",
           "your privacy", "consent to"]
LOGIN = ["enable javascript", "enable cookies", "are you a robot", "verify you are",
         "access denied", "just a moment", "captcha"]


def hits(text, markers):
    t = text.lower()
    return [m for m in markers if m in t]


def sample(status, n, seed):
    L = sd.load_ledger()
    pool = [(u, r) for u, r in L.items()
            if r.get("tier") == "2" and r.get("status") == status]
    random.Random(seed).shuffle(pool)
    seen, picked = set(), []
    for u, r in pool:
        if r["domain"] not in seen:
            seen.add(r["domain"]); picked.append((u, r))
        if len(picked) >= n:
            break
    return picked[:n]


def categorize(text, html, n):
    blob = (text or "") + " " + html[:20000]
    if hits(blob, CONSENT) and n < 120:
        return "CONSENT-WALL"
    if hits(blob, PAYWALL):
        return "PAYWALL/REGWALL"
    if hits(blob, LOGIN):
        return "BOT/JS-WALL"
    if n >= 60:
        return "SHORT-ARTICLE?"
    return "JUNK/EMPTY"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-thin", type=int, default=18)
    ap.add_argument("--n-blocked", type=int, default=12)
    ap.add_argument("--settle", type=int, default=10)
    ap.add_argument("--seed", type=int, default=11)
    args = ap.parse_args()
    os.makedirs(OUTDIR, exist_ok=True)

    picks = ([("thin", u, r) for u, r in sample("thin", args.n_thin, args.seed)] +
             [("blocked", u, r) for u, r in sample("blocked", args.n_blocked, args.seed)])
    uuids = {u for _, u, _ in picks}
    links = pd.read_csv(sd.SCRAPE_LIST, dtype=str, usecols=["uuid", "link"])
    links = links[links.uuid.isin(uuids)].set_index("uuid")["link"].to_dict()

    cats = {"thin": {}, "blocked": {}}
    with sync_playwright() as p:
        ctx = t2.open_context(p, t2.PROFILE_DIR, headless=False)
        for i, (st0, u, r) in enumerate(picks, 1):
            link, dom = links.get(u), r["domain"]
            if not link:
                continue
            text, html, n = "", "", 0
            try:
                pg = t2.fresh_page(ctx)
                pg.goto(link, wait_until="domcontentloaded",
                        referer=t2.referer_for(link), timeout=30_000)
                pg.wait_for_timeout(args.settle * 1000)
                html = pg.content()
                text = t1.extract(html)[0] or ""
                n = len(text.split())
            except Exception as e:
                html = f"<error {type(e).__name__}>"
            cat = categorize(text, html, n)
            cats[st0][cat] = cats[st0].get(cat, 0) + 1
            snippet = " ".join(text.split()[:45]).replace("\n", " ")
            with open(os.path.join(OUTDIR, f"{st0}_{dom}_{u[:8]}.txt"), "w") as f:
                f.write(f"{link}\n\n{text}")
            print(f"\n[{i:>2}] {st0.upper():<7} {dom:<24} {n:>4}w  => {cat}", flush=True)
            print(f"     marks: pay={hits(text+html[:20000],PAYWALL)[:3]} "
                  f"consent={bool(hits(html[:20000],CONSENT))}", flush=True)
            print(f"     “{snippet}”", flush=True)
        ctx.close()

    print("\n" + "=" * 70)
    for st0 in ("thin", "blocked"):
        tot = sum(cats[st0].values())
        print(f"== {st0.upper()} (n={tot}) ==")
        for c, k in sorted(cats[st0].items(), key=lambda x: -x[1]):
            print(f"   {c:<18} {k:>3}  ({100*k/tot:.0f}%)" if tot else c)
    print(f"\nfull texts saved under {OUTDIR}/ for closer reading")


if __name__ == "__main__":
    main()
