#!/usr/bin/env python3
"""
PILOT scraper -- validate the full-text extraction cascade end-to-end on a sample
of the scrape list before committing to the full ~254K run (pipeline step 5).

What it measures (the questions a pilot must answer):
  - What % of articles yield clean full text with a Trafilatura-first cascade?
  - How does that vary by MBFC ideology bin and by domain?
  - Which domains fail, and why (HTTP block / paywall-thin / no-extract / timeout)?
  - How big is the extracted text, and how fast is the fetch?

Fetch cascade per URL (pilot finding: the bottleneck is FETCHING, not parsing):
  Tier 1. curl_cffi GET impersonate=chrome  -- real browser TLS fingerprint; defeats
          the ~80% of 403/406 blocks that plain requests hits (TLS-fingerprint WAFs).
  Tier 2. plain requests + browser UA        -- fallback when curl_cffi itself errors.
  (Tier 3, NOT built here: a Playwright headless-browser pass for JS-rendered pages --
   e.g. the TEGNA local-TV cluster that returns ~5 words of static HTML. Deferred to the
   GCloud full-run build; documented in 6.16 - Corpus Filtering & Pipeline Methodology.md.)

Extract cascade per URL:
  1. trafilatura.extract(favor_recall=True)            -- best generic extractor
  2. if empty/short -> BeautifulSoup <article>/<p> join -- crude floor fallback
Outcome is labelled ok / thin / no_extract / http_error / fetch_error.

Sampling: balanced across the 5 MBFC bins, with a per-domain cap so the sample
spreads across many domains (we want domain-level success rates, not 50 Fox URLs).

Outputs:
  data/processed/pilot_scrape/results.csv     -- one row per sampled article
  data/processed/pilot_scrape/text/<uuid>.txt -- extracted text (eyeball quality)
  outputs/reports/pilot_scrape.txt            -- success rates + failure breakdown

Usage:
  python3 src/pilot_scrape.py --n 300 --per-domain 3 --workers 10
"""
import argparse
import os
import random
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd
import requests
import trafilatura
from bs4 import BeautifulSoup
from curl_cffi import requests as creq

SCRAPE_LIST = "data/processed/corpus_scrape_list.csv"
OUT_DIR = "data/processed/pilot_scrape"
TEXT_DIR = os.path.join(OUT_DIR, "text")
RESULTS = os.path.join(OUT_DIR, "results.csv")
REPORT = "outputs/reports/pilot_scrape.txt"

MIN_WORDS = 200          # below this, an extraction is "thin" (paywall snippet / nav)
TIMEOUT = 15
BINS = ["L", "LC", "LB", "RC", "R"]
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/124.0.0.0 Safari/537.36"),
    "Accept": ("text/html,application/xhtml+xml,application/xml;q=0.9,"
               "image/avif,image/webp,*/*;q=0.8"),
    "Accept-Language": "en-US,en;q=0.9",
}
# Known hard-paywall / login-wall flagships -- expected to come back thin on the
# open web; these are the ProQuest-TDM / authenticated-path set, not scraper bugs.
KNOWN_PAYWALL = {
    "nytimes.com", "wsj.com", "washingtonpost.com", "bloomberg.com",
    "ft.com", "theatlantic.com", "newyorker.com", "economist.com",
    "thetimes.co.uk", "latimes.com", "theathletic.com", "businessinsider.com",
}


def sample(df, n, per_domain, seed):
    """Balanced-by-bin, domain-capped sample to maximize domain coverage."""
    rng = random.Random(seed)
    idx = list(df.index)
    rng.shuffle(idx)
    per_bin = max(1, n // len(BINS))
    dom_seen, bin_seen, picked = Counter(), Counter(), []
    for i in idx:
        r = df.loc[i]
        b, d = r["mbfc_bin"], r["source.domain"]
        if bin_seen[b] >= per_bin or dom_seen[d] >= per_domain:
            continue
        picked.append(i)
        dom_seen[d] += 1
        bin_seen[b] += 1
        if len(picked) >= n:
            break
    return df.loc[picked].reset_index(drop=True)


def fetch(url):
    """Return (http_status, html_text or None, error_name or None).

    Tier 1: curl_cffi impersonate=chrome (real-browser TLS fingerprint + headers).
    Tier 2: plain requests, only if curl_cffi itself raises.
    """
    last_err = None
    for attempt in (1, 2):                         # Tier 1, 1 retry
        try:
            r = creq.get(url, impersonate="chrome", timeout=TIMEOUT)
            return r.status_code, (r.text if r.status_code == 200 else None), None
        except Exception as e:                     # curl_cffi raises its own types
            last_err = type(e).__name__
    try:                                           # Tier 2 fallback
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        return r.status_code, (r.text if r.ok else None), None
    except requests.RequestException as e:
        return None, None, last_err or type(e).__name__


def extract(html):
    """Trafilatura first, BeautifulSoup <p>-join fallback. Return (text, method)."""
    txt = trafilatura.extract(html, favor_recall=True, include_comments=False,
                              include_tables=False)
    if txt and len(txt.split()) >= MIN_WORDS:
        return txt, "trafilatura"
    try:
        soup = BeautifulSoup(html, "lxml")
        node = soup.find("article") or soup
        ps = [p.get_text(" ", strip=True) for p in node.find_all("p")]
        bs_txt = "\n".join(p for p in ps if len(p) > 40)
    except Exception:
        bs_txt = ""
    # keep whichever is longer
    cand = [(txt or "", "trafilatura"), (bs_txt, "bs4")]
    best, method = max(cand, key=lambda t: len(t[0].split()))
    return (best or None), method


def scrape_one(row):
    t0 = time.time()
    status, html, err = fetch(row["link"])
    res = dict(uuid=row["uuid"], link=row["link"], domain=row["source.domain"],
               mbfc_bin=row["mbfc_bin"], http_status=status, method="",
               n_words=0, n_chars=0, title="", status="", err=err or "")
    if err:
        res["status"] = "fetch_error"
    elif status != 200 or not html:
        res["status"] = "http_error"
    else:
        text, method = extract(html)
        res["method"] = method
        if not text:
            res["status"] = "no_extract"
        else:
            nw = len(text.split())
            res.update(n_words=nw, n_chars=len(text),
                       status="ok" if nw >= MIN_WORDS else "thin")
            meta = trafilatura.extract_metadata(html)
            res["title"] = (getattr(meta, "title", "") or "")[:200] if meta else ""
            if res["status"] == "ok":
                with open(os.path.join(TEXT_DIR, f"{row['uuid']}.txt"), "w") as f:
                    f.write(text)
    res["fetch_seconds"] = round(time.time() - t0, 2)
    return res


def pct(a, b):
    return f"{100*a/b:.1f}%" if b else "n/a"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--per-domain", type=int, default=3)
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    os.makedirs(TEXT_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)

    df = pd.read_csv(SCRAPE_LIST, dtype=str)
    samp = sample(df, args.n, args.per_domain, args.seed)
    print(f"sampled {len(samp)} articles across {samp['source.domain'].nunique()} "
          f"domains, bins {dict(samp['mbfc_bin'].value_counts())}", flush=True)

    results, done = [], 0
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(scrape_one, r): i for i, r in samp.iterrows()}
        for fut in as_completed(futs):
            results.append(fut.result())
            done += 1
            if done % 25 == 0:
                print(f"  {done}/{len(samp)} done", flush=True)

    res = pd.DataFrame(results)
    res.to_csv(RESULTS, index=False)

    # ---- report ----
    L = [f"PILOT SCRAPE  |  n={len(res)}  workers={args.workers}  "
         f"min_words(ok)={MIN_WORDS}",
         f"sampled across {samp['source.domain'].nunique()} domains\n"]

    sc = res["status"].value_counts()
    ok = int(sc.get("ok", 0))
    L.append("== OUTCOME ==")
    for s in ["ok", "thin", "no_extract", "http_error", "fetch_error"]:
        L.append(f"  {s:<12}: {int(sc.get(s,0)):>4}  ({pct(int(sc.get(s,0)), len(res))})")
    L.append(f"  >> usable full text (ok): {ok}/{len(res)} = {pct(ok, len(res))}")

    L.append("\n== OK-RATE BY MBFC BIN ==")
    for b in BINS:
        sub = res[res["mbfc_bin"] == b]
        nok = int((sub["status"] == "ok").sum())
        L.append(f"  {b:<3}: {nok:>3}/{len(sub):<3} ok  ({pct(nok, len(sub))})")

    L.append("\n== EXTRACTOR METHOD (among ok) ==")
    for m, c in res[res["status"] == "ok"]["method"].value_counts().items():
        L.append(f"  {m:<12}: {c}")

    okw = res[res["status"] == "ok"]["n_words"]
    if len(okw):
        q = okw.quantile([.1, .5, .9]).round().astype(int)
        L.append(f"\n== WORD COUNT (ok) ==  median {int(okw.median())}  "
                 f"p10 {q.iloc[0]}  p90 {q.iloc[2]}  max {int(okw.max())}")
    L.append(f"== TIMING ==  median {res['fetch_seconds'].median():.2f}s  "
             f"max {res['fetch_seconds'].max():.2f}s")

    L.append("\n== FAILING / THIN DOMAINS (status != ok) ==")
    bad = res[res["status"] != "ok"]
    dom_bad = bad.groupby("domain").size().sort_values(ascending=False)
    for d, c in dom_bad.head(25).items():
        statuses = ",".join(sorted(bad[bad["domain"] == d]["status"].unique()))
        flag = "  [KNOWN PAYWALL]" if d in KNOWN_PAYWALL else ""
        L.append(f"  {c:>2}x {d:<32} ({statuses}){flag}")

    paywall_hit = bad[bad["domain"].isin(KNOWN_PAYWALL)]
    L.append(f"\nknown-paywall flagships in failures: {len(paywall_hit)} rows "
             f"across {paywall_hit['domain'].nunique()} domains "
             f"(expected -> ProQuest TDM / authenticated path, not a scraper bug)")

    L.append("\n== SAMPLE OK EXTRACTIONS ==")
    for _, r in res[res["status"] == "ok"].head(4).iterrows():
        head = ""
        fp = os.path.join(TEXT_DIR, f"{r['uuid']}.txt")
        if os.path.exists(fp):
            head = open(fp).read()[:280].replace("\n", " ")
        L.append(f"  [{r['mbfc_bin']}] {r['domain']} ({r['n_words']}w): {head}...")

    text = "\n".join(L)
    with open(REPORT, "w") as f:
        f.write(text + "\n")
    print("\n" + text, flush=True)
    print(f"\nwrote {REPORT}\nwrote {RESULTS}\nwrote text to {TEXT_DIR}/", flush=True)


if __name__ == "__main__":
    main()
