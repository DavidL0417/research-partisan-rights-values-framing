#!/usr/bin/env python3
"""
Unified Tier-1 -> Tier-2 full-text scrape driver (pipeline step 5).

Routes every URL in the scrape list through the cheap fast tier first, then falls the
residual through the heavy logged-in browser tier, and reports **retention by MBFC bin**
-- the sampling-frame balance check from `6.17 - Outlet Access & Bias Justification.md`.

  Tier 1 (reuses src/pilot_scrape.py): curl_cffi + Trafilatura, threaded ~0.3 s/url -> ~81%.
  Tier 2 (reuses src/scrape_browser.py): patchright headed + LOGGED-IN profile, ~6 s/url ->
          the bot-walled/JS sites + paywalled flagships Tier 1 can't get.

Resumable: per-article outcomes are cached in data/processed/scrape_status.csv keyed by
uuid. Re-running skips anything already retrieved (ok) or already exhausted (both tiers
tried). So a long run can be interrupted/resumed, and the NYT subset can be run separately
on a Mac (`--domains nytimes.com --solve-wait 90`).

Outputs:
  data/processed/fulltext/<uuid>.txt    -- retrieved article text (input to the analysis)
  data/processed/scrape_status.csv      -- per-article ledger (resumable; one row per uuid)
  outputs/reports/scrape_retention.txt  -- retention by bin / tier / domain

Usage:
  python3 src/scrape_driver.py --sample-per-bin 200 --solve-wait 90    # balanced retention pilot
  python3 src/scrape_driver.py --limit 5000 --no-tier2                 # fast Tier-1-only check
  # FRONTLOAD NYT (babysit the DataDome solves; re-prompts each time clearance expires):
  python3 src/scrape_driver.py --domains nytimes.com --solve-wait 120
  # ...then the rest, fully unattended (NYT already in the ledger; skip it here too):
  python3 src/scrape_driver.py --exclude-domains nytimes.com
  # MOP-UP after the unattended swarm: re-try the flagship walls it skipped, solving by hand:
  python3 src/scrape_driver.py --domains bloomberg.com,nytimes.com,wsj.com,washingtonpost.com \
                               --retry-blocked --solve-wait 120
"""
import argparse
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd
from patchright.sync_api import sync_playwright

import pilot_scrape as t1          # Tier 1: fetch() + extract()
import scrape_browser as t2        # Tier 2: open_context/warm_up/render/fresh_page

SCRAPE_LIST = "data/processed/corpus_scrape_list.csv"
FULLTEXT_DIR = "data/processed/fulltext"
STATUS_CSV = "data/processed/scrape_status.csv"
REPORT = "outputs/reports/scrape_retention.txt"
MIN_WORDS = 200
BINS = ["L", "LC", "LB", "RC", "R"]
STATUS_COLS = ["uuid", "domain", "mbfc_bin", "tier", "status", "n_words"]


def load_frame(args):
    df = pd.read_csv(SCRAPE_LIST, dtype=str)
    if args.domains:
        doms = {d.strip() for d in args.domains.split(",") if d.strip()}
        df = df[df["source.domain"].isin(doms)]
    if args.exclude_domains:
        ex = {d.strip() for d in args.exclude_domains.split(",") if d.strip()}
        df = df[~df["source.domain"].isin(ex)]
    if args.sample_per_bin:
        parts = [g.sample(min(args.sample_per_bin, len(g)), random_state=42)
                 for _, g in df.groupby("mbfc_bin")]
        df = pd.concat(parts)
    elif args.limit:
        df = df.head(args.limit)
    return df.reset_index(drop=True)


def load_ledger():
    """uuid -> record dict, from the resumable status CSV."""
    if not os.path.exists(STATUS_CSV):
        return {}
    s = pd.read_csv(STATUS_CSV, dtype=str)
    return {r["uuid"]: dict(r) for _, r in s.iterrows()}


def write_ledger(ledger):
    pd.DataFrame(list(ledger.values()), columns=STATUS_COLS).to_csv(STATUS_CSV, index=False)


def save_text(uuid, text):
    with open(os.path.join(FULLTEXT_DIR, f"{uuid}.txt"), "w") as f:
        f.write(text)


def classify(text):
    nw = len(text.split()) if text else 0
    return nw, ("ok" if nw >= MIN_WORDS else ("thin" if text else "no_extract"))


def tier1_one(row):
    rec = dict(uuid=row["uuid"], domain=row["source.domain"],
               mbfc_bin=row["mbfc_bin"], tier="1", status="", n_words="0")
    status, html, err = t1.fetch(row["link"])
    if err:
        rec["status"] = "fetch_error"
    elif status != 200 or not html:
        rec["status"] = "http_error"
    else:
        text, _ = t1.extract(html)
        nw, st = classify(text)
        rec["n_words"], rec["status"] = str(nw), st
        if st == "ok":
            save_text(row["uuid"], text)
    return rec


def run_tier1(frame, ledger, workers, log):
    todo = [r for _, r in frame.iterrows() if r["uuid"] not in ledger]
    log(f"Tier 1: {len(todo):,} new URLs ({len(frame) - len(todo):,} already in ledger)")
    done = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(tier1_one, r) for r in todo]
        for fut in as_completed(futs):
            rec = fut.result()
            ledger[rec["uuid"]] = rec
            done += 1
            if done % 2000 == 0:
                write_ledger(ledger)
                log(f"  ...tier1 {done:,}/{len(todo):,}")
    write_ledger(ledger)
    ok = sum(1 for r in ledger.values() if r["status"] == "ok")
    log(f"Tier 1 done: {ok:,} ok so far")


def run_tier2(frame, ledger, solve_wait, limit, log, retry_blocked=False):
    """Browser fallback for Tier-1 non-ok URLs not yet tried at Tier 2.

    retry_blocked=True is the MOP-UP mode: re-attempt URLs that already failed AT Tier 2
    (status blocked/thin/nav_error, tier==2) -- e.g. the flagship press-and-hold walls the
    unattended swarm skipped. Normal mode requires tier==1 (don't re-hammer); mop-up drops
    that so a later attended `--solve-wait` pass can clear them. Pair it with --domains to
    target just the outlets worth re-trying (the flagships)."""
    if retry_blocked:
        cand = [r for _, r in frame.iterrows()
                if ledger.get(r["uuid"], {}).get("status") not in (None, "ok")]
    else:
        cand = [r for _, r in frame.iterrows()
                if ledger.get(r["uuid"], {}).get("status") != "ok"
                and ledger.get(r["uuid"], {}).get("tier") == "1"]
    if limit:
        cand = cand[:limit]
    if not cand:
        log("Tier 2: nothing to do")
        return
    log(f"Tier 2: {len(cand):,} residual URLs through the logged-in browser")
    doms = {r["source.domain"] for r in cand}
    # a --retry-blocked mop-up is an explicit manual solve pass -> let EVERY targeted domain
    # prompt for a press-and-hold (not just flagships); a normal pass solves flagships only.
    solve_set = doms if retry_blocked else set(t2.FLAGSHIPS)
    with sync_playwright() as p:
        ctx = t2.open_context(p, t2.PROFILE_DIR, headless=False)
        pg = t2.fresh_page(ctx)
        t2.warm_up(pg, doms, log, solve_wait=solve_wait, solve_domains=solve_set)
        for i, row in enumerate(cand, 1):
            pg = t2.fresh_page(ctx)
            sw = solve_wait if row["source.domain"] in solve_set else 0
            html, err = t2.render(pg, row["link"], solve_wait=sw)
            rec = dict(uuid=row["uuid"], domain=row["source.domain"],
                       mbfc_bin=row["mbfc_bin"], tier="2", status="", n_words="0")
            if html:
                text, _ = t1.extract(html)
                nw, st = classify(text)
                rec["n_words"], rec["status"] = str(nw), st
                if st == "ok":
                    save_text(row["uuid"], text)
            else:
                rec["status"] = "blocked" if err == "blocked" else "nav_error"
            ledger[rec["uuid"]] = rec
            if i % 25 == 0:
                write_ledger(ledger)
                log(f"  ...tier2 {i:,}/{len(cand):,}")
        ctx.close()
    write_ledger(ledger)


def report(frame, ledger, log):
    rows = [ledger[u] for u in frame["uuid"] if u in ledger]
    d = pd.DataFrame(rows)
    d["ok"] = (d["status"] == "ok")
    L = ["FULL-TEXT RETENTION  (the sampling-frame balance check)\n",
         "== RETENTION BY MBFC BIN ==",
         f"{'bin':<5}{'attempted':>11}{'retrieved':>11}{'retention':>11}"]
    for b in BINS:
        sub = d[d["mbfc_bin"] == b]
        nok = int(sub["ok"].sum())
        rate = f"{100*nok/len(sub):.1f}%" if len(sub) else "n/a"
        L.append(f"{b:<5}{len(sub):>11,}{nok:>11,}{rate:>11}")
    nok = int(d["ok"].sum())
    L.append(f"{'ALL':<5}{len(d):>11,}{nok:>11,}{100*nok/len(d):>10.1f}%")

    # pole balance -- the key defensibility number
    def rate_of(bins):
        sub = d[d["mbfc_bin"].isin(bins)]
        return 100 * sub["ok"].sum() / len(sub) if len(sub) else float("nan")
    L.append(f"\n  LEFT-lean (L+LC) retention : {rate_of(['L','LC']):.1f}%")
    L.append(f"  RIGHT-lean (R+RC) retention: {rate_of(['RC','R']):.1f}%")
    L.append(f"  pole gap                   : {abs(rate_of(['L','LC'])-rate_of(['RC','R'])):.1f} pts")

    L.append("\n== RETRIEVED BY TIER ==")
    okd = d[d["ok"]]
    for t in ["1", "2"]:
        L.append(f"  tier {t}: {int((okd['tier']==t).sum()):,}")
    L.append("\n== STATUS COUNTS ==")
    for s, c in d["status"].value_counts().items():
        L.append(f"  {s:<12}: {c:,}")

    L.append("\n== WORST DOMAINS (>=10 attempts, lowest retention) ==")
    g = d.groupby("domain").agg(n=("ok", "size"), ok=("ok", "sum"))
    g = g[g["n"] >= 10]
    g["rate"] = g["ok"] / g["n"]
    for dom, r in g.sort_values("rate").head(20).iterrows():
        L.append(f"  {dom:<26} {int(r['ok']):>4}/{int(r['n']):<4} = {100*r['rate']:.0f}%")

    text = "\n".join(L)
    with open(REPORT, "w") as f:
        f.write(text + "\n")
    log("\n" + text)
    log(f"\nwrote {REPORT}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample-per-bin", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--domains", default="")
    ap.add_argument("--exclude-domains", default="",
                    help="domains to skip entirely (e.g. nytimes.com for the unattended main "
                         "run; do NYT in its own --domains nytimes.com session)")
    ap.add_argument("--tier1-workers", type=int, default=12)
    ap.add_argument("--no-tier2", action="store_true", help="Tier-1 only (fast)")
    ap.add_argument("--tier2-limit", type=int, default=0, help="cap Tier-2 attempts")
    ap.add_argument("--solve-wait", type=int, default=0,
                    help="seconds to pause on a blocked homepage for a manual CAPTCHA solve")
    ap.add_argument("--retry-blocked", action="store_true",
                    help="MOP-UP: re-attempt URLs that already failed at Tier 2 (blocked/thin "
                         "flagship walls the swarm skipped). Skips Tier 1; pair with --domains "
                         "+ --solve-wait to clear flagship press-and-holds by hand.")
    ap.add_argument("--report-only", action="store_true",
                    help="Regenerate outputs/reports/scrape_retention.txt from the full ledger "
                         "WITHOUT scraping. Use after recovery/mop-up runs (which only touch a "
                         "subset) left the report reflecting that subset instead of the whole corpus.")
    args = ap.parse_args()
    os.makedirs(FULLTEXT_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)

    def log(m):
        print(m, flush=True)

    frame = load_frame(args)
    ledger = load_ledger()
    log(f"frame: {len(frame):,} URLs | ledger has {len(ledger):,} prior outcomes")

    if args.report_only:                       # rebuild the report over the full frame, no scraping
        report(frame, ledger, log)
        return

    if not args.retry_blocked:                 # mop-up candidates are already in the ledger
        run_tier1(frame, ledger, args.tier1_workers, log)
    if not args.no_tier2:
        run_tier2(frame, ledger, args.solve_wait, args.tier2_limit, log,
                  retry_blocked=args.retry_blocked)
    report(frame, ledger, log)


if __name__ == "__main__":
    main()
