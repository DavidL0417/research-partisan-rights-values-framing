#!/usr/bin/env python3
"""Tier-1 re-sweep of the FALSE-blocked pool (no browser, no press-and-hold).

WHY: the old looks_blocked() flagged any page embedding a bot-vendor SCRIPT name
('datadome', 'humansecurity', ...) as blocked. But Advance Local (oregonlive / al.com /
masslive / nj.com / mlive / ...) ships DataDome on EVERY article and Nexstar local-TV ships
HUMAN on every page -- so thousands of ACCESSIBLE articles were marked blocked@0w, and 3 in a
row then tripped the same-word-count rule and skipped the whole domain. The ledger holds
~20,699 blocked+skipped rows, ALL at n_words=0; a 70-URL resample showed ~23% are really
accessible (concentrated in the Nexstar LB-center pool we'd been hand-holding).

With looks_blocked() fixed (scrape_browser, two-tier), a plain curl_cffi Tier-1 pass recovers
the accessible fraction for free. This re-fetches ledger rows with status in {blocked, skipped}
(optionally --bin / --domains), extracts with the Tier-1 cascade, and UPGRADES the ones that are
really articles to ok (tier=1). It is deliberately CONSERVATIVE: it only ever writes ok upgrades
+ their text -- it never downgrades or relabels a row, so genuine walls / 404s stay exactly as
they are and remain recoverable later at Tier-2. Resumable (re-running just re-tests the
still-non-ok rows). Per the standing rule it auto-skips a domain after K same-word-count non-ok.

  python3 src/resweep_blocked.py --list                 # show the pool by domain, no fetch
  python3 src/resweep_blocked.py --bin LB               # just the center pool
  python3 src/resweep_blocked.py                        # the whole blocked/skipped pool
"""
import argparse
import os
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
import pilot_scrape as t1          # Tier-1 fetch() + extract() cascade
import scrape_browser as t2        # the FIXED looks_blocked
import scrape_driver as sd         # shared ledger / classify / save_text


def select(ledger, args):
    rows = [r for r in ledger.values() if r.get("status") in ("blocked", "skipped")]
    if args.domains:
        doms = {d.strip() for d in args.domains.split(",") if d.strip()}
        rows = [r for r in rows if r.get("domain") in doms]
    elif args.bin:
        rows = [r for r in rows if r.get("mbfc_bin") == args.bin]
    return rows


def sweep_domain(dom, rows, links, wall_kill):
    """Sequential per-domain pass. Returns a list of (uuid, status, n_words, mbfc_bin,
    text_or_None) -- text only when it came back ok.

    Skip the domain's rest only after `wall_kill` consecutive HARD blocks (a real wall returns
    a challenge for everything). 404s and thin are scattered dead-links / short pages, NOT a
    wall signal -- counting them (as the first version did) prematurely killed domains like
    oregonlive that are mostly accessible. ok resets the streak; thin/http_error are neutral."""
    out, streak = [], 0
    for r in rows:
        u = r["uuid"]
        url = links.get(u)
        if not url:
            continue
        try:
            status, html, err = t1.fetch(url)
        except Exception:
            status, html, err = None, None, "fetch_exc"
        text, nw, st = None, "0", "fetch_error"
        if err:
            st = "fetch_error"
        elif status != 200 or not html:
            st = "http_error"
        elif t2.looks_blocked(html):
            st = "blocked"
        else:
            text, _ = t1.extract(html)
            nw, st = sd.classify(text)
            nw = str(nw)
            if st != "ok":
                text = None
        out.append((u, st, nw, r.get("mbfc_bin"), text))
        if st == "ok":
            streak = 0
        elif st == "blocked":                  # only a HARD wall counts toward the skip
            streak += 1
            if wall_kill and streak >= wall_kill:
                break                          # genuinely walled -> leave rest for Tier-2
        # thin / http_error / fetch_error: neither confirm nor deny a wall -> streak unchanged
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bin", default="", help="restrict to one MBFC bin (e.g. LB)")
    ap.add_argument("--domains", default="", help="restrict to these source.domain values")
    ap.add_argument("--workers", type=int, default=12, help="concurrent domains")
    ap.add_argument("--wall-kill", type=int, default=3,
                    help="skip a domain's rest after K same-word-count non-ok (0 disables)")
    ap.add_argument("--limit", type=int, default=0, help="cap total URLs (biggest domains first)")
    ap.add_argument("--list", action="store_true", help="print the pool by domain and exit")
    args = ap.parse_args()
    args.bin = args.bin.upper()

    def log(m):
        print(m, flush=True)

    ledger = sd.load_ledger()
    rows = select(ledger, args)
    by = defaultdict(list)
    for r in rows:
        by[r["domain"]].append(r)
    order = sorted(by, key=lambda d: -len(by[d]))
    if args.limit:
        kept, n = [], 0
        for d in order:
            if n >= args.limit:
                break
            kept.append(d)
            n += len(by[d])
        order = kept
    total = sum(len(by[d]) for d in order)
    log(f"re-sweeping {total:,} blocked/skipped URLs across {len(order)} domains "
        f"(Tier-1 curl, FIXED detector, conservative ok-only writes)")
    if args.list:
        for d in order[:50]:
            log(f"  {d:30}{len(by[d]):>6}")
        if len(order) > 50:
            log(f"  ... +{len(order)-50} more domains")
        return
    if not order:
        log("nothing to re-sweep for that filter.")
        return

    links = pd.read_csv(sd.SCRAPE_LIST, dtype=str,
                        usecols=["uuid", "link"]).set_index("uuid")["link"].to_dict()
    os.makedirs(sd.FULLTEXT_DIR, exist_ok=True)

    t0, done, rec_ok, tally, ckpt = time.time(), 0, 0, Counter(), 0
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        for results in ex.map(lambda d: sweep_domain(d, by[d], links, args.wall_kill), order):
            for u, st, nw, mbin, text in results:
                tally[st] += 1
                done += 1
                if st == "ok":                 # CONSERVATIVE: only persist ok upgrades
                    sd.save_text(u, text)
                    ledger[u] = dict(uuid=u, domain=ledger[u]["domain"], mbfc_bin=mbin,
                                     tier="1", status="ok", n_words=nw)
                    rec_ok += 1
            if done - ckpt >= 500:
                ckpt = done
                sd.write_ledger(ledger)
                log(f"  ...{done:,}/{total:,} | recovered {rec_ok:,} ok | "
                    f"{(time.time()-t0)/60:.0f} min")
    sd.write_ledger(ledger)
    log(f"\ndone: recovered {rec_ok:,} ok of {total:,} re-tested in {(time.time()-t0)/60:.1f} min")
    log("outcome mix this pass: " + ", ".join(f"{k}={v}" for k, v in tally.most_common()))


if __name__ == "__main__":
    main()
