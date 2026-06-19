#!/usr/bin/env python3
"""
Attended recovery of bot-walled domains -- the press-and-hold pool the unattended swarm
auto-skipped (mostly Nexstar/local-TV; the center/LB bin). Domain-by-domain, BIGGEST FIRST:

  1. open the station homepage; you press-and-hold ONCE to clear its HUMAN Security wall;
  2. it immediately async-drains that station's not-ok URLs with a few concurrent tabs
     (all sharing the fresh clearance cookie) -- draining right after the solve sidesteps
     cookie expiry;
  3. on to the next station.

Resumable (shares data/processed/scrape_status.csv; already-ok URLs are skipped). Reuses the
swarm's scrape_one/render/extract so behaviour can't drift from the main run.

  python3 src/recover_walled.py --bin LB --list           # just print the plan (no browser)
  python3 src/recover_walled.py --bin LB --top 50         # top 50 LB stations (~61% of LB)
  python3 src/recover_walled.py --bin LB                  # all LB walled domains
  python3 src/recover_walled.py --domains wgntv.com,ktla.com
  python3 src/recover_walled.py --bin LB --concurrency 5 --solve-wait 120
"""
import argparse
import asyncio
import os
import sys
import time
from collections import defaultdict

import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
import scrape_browser as t2
import scrape_browser_async as sw
import scrape_driver as sd
from patchright.async_api import async_playwright

SOLVE_POLL = 5      # seconds between checks while you solve


def plan(args):
    """Return (by_domain rows, ordered domain list, ledger). Targets = not-ok Tier-2."""
    ledger = sd.load_ledger()
    rows = [r for r in ledger.values()
            if r.get("tier") == "2" and r.get("status") not in (None, "ok")]
    if args.bin:
        rows = [r for r in rows if r.get("mbfc_bin") == args.bin]
    if args.domains:
        doms = {d.strip() for d in args.domains.split(",") if d.strip()}
        rows = [r for r in rows if r.get("domain") in doms]
    by = defaultdict(list)
    for r in rows:
        by[r["domain"]].append(r)
    order = sorted(by, key=lambda d: -len(by[d]))
    if args.top:
        order = order[:args.top]
    return by, order, ledger


async def solve_domain(ctx, dom, solve_wait, log):
    """Open the homepage, bring it forward, poll while you press-and-hold. True if cleared."""
    pg = await ctx.new_page()
    try:
        await pg.goto(f"https://www.{dom}/", wait_until="domcontentloaded",
                      timeout=sw.NAV_TIMEOUT)
        await pg.wait_for_timeout(sw.WARMUP_MS)
        try:
            await pg.bring_to_front()
        except Exception:
            pass
        if t2.looks_blocked(await pg.content()):
            log(f"     >>> PRESS-AND-HOLD for {dom} in the window (up to {solve_wait}s)...")
            for _ in range(max(1, solve_wait // SOLVE_POLL)):
                await pg.wait_for_timeout(SOLVE_POLL * 1000)
                if not t2.looks_blocked(await pg.content()):
                    break
        return not t2.looks_blocked(await pg.content())
    except Exception as e:
        log(f"     homepage {type(e).__name__}")
        return False
    finally:
        try:
            await pg.close()
        except Exception:
            pass


async def drain_domain(ctx, dom, work, conc, wall_kill, log):
    """Drain one cleared station with `conc` concurrent tabs. If the wall RE-APPEARS mid-drain
    (wall_kill non-ok results in a row with the same word count -- the clearance lapsed or the
    IP got flagged), abort the rest of the station instead of hammering every URL (wasted
    effort, and it escalates the flag). Returns (results, aborted)."""
    queue = asyncio.Queue()
    for w in work:
        queue.put_nowait(w)
    sem = asyncio.Semaphore(conc)
    results, state = [], {"abort": False, "n": 0, "last": None}

    async def worker():
        while True:
            try:
                w = queue.get_nowait()
            except asyncio.QueueEmpty:
                return
            if state["abort"]:
                rr = dict(uuid=w["uuid"], domain=dom, mbfc_bin=w["mbfc_bin"],
                          tier="2", status="skipped", n_words="0")
            else:
                rr = await sw.scrape_one(ctx, w, sem)
                if wall_kill:                          # same 3x-same-word-count rule as the swarm
                    if rr["status"] == "ok":
                        state["n"] = 0
                    elif state["last"] == rr["n_words"]:
                        state["n"] += 1
                    else:
                        state["n"], state["last"] = 1, rr["n_words"]
                    if state["n"] >= wall_kill and not state["abort"]:
                        state["abort"] = True
                        log(f"     WALL re-appeared on {dom} ({wall_kill}x @ "
                            f"{rr['n_words']}w) -- skipping its remaining URLs")
            results.append(rr)
            queue.task_done()

    await asyncio.gather(*[worker() for _ in range(conc)])
    return results, state["abort"]


async def run(args, log):
    by, order, ledger = plan(args)
    if not order:
        from collections import Counter
        avail = Counter(r.get("mbfc_bin") for r in ledger.values()
                        if r.get("tier") == "2" and r.get("status") not in (None, "ok"))
        log(f"nothing to recover for filter (--bin={args.bin or '-'} "
            f"--domains={args.domains or '-'}).")
        log(f"recoverable (non-ok tier-2) by bin: {dict(avail)}  "
            f"-- bins are case-sensitive (L/LC/LB/RC/R).")
        return
    total = sum(len(by[d]) for d in order)
    log(f"recovering up to {total:,} URLs across {len(order)} stations (biggest first)\n")

    uuids = {r["uuid"] for d in order for r in by[d]}
    links = pd.read_csv(sd.SCRAPE_LIST, dtype=str,
                        usecols=["uuid", "link"]).set_index("uuid")["link"].to_dict()
    os.makedirs(sd.FULLTEXT_DIR, exist_ok=True)

    rec_ok, t0, consec_fail = [0], time.time(), 0
    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(
            t2.PROFILE_DIR, channel="chrome", headless=False, no_viewport=True)
        await ctx.route("**/*", sw.block_assets)
        try:
            for di, dom in enumerate(order, 1):
                rows = by[dom]
                log(f"[{di}/{len(order)}] {dom}  ({len(rows)} URLs)")
                if not await solve_domain(ctx, dom, args.solve_wait, log):
                    log(f"     still blocked -- skipping {dom}")
                    consec_fail += 1
                    if consec_fail >= args.give_up:
                        log(f"\n  {consec_fail} stations in a row won't clear -- the IP is "
                            f"likely flagged. Stopping (resumable: rerun later).")
                        break
                    continue
                work = [{"uuid": r["uuid"], "link": links.get(r["uuid"]),
                         "source.domain": dom, "mbfc_bin": r.get("mbfc_bin")}
                        for r in rows if links.get(r["uuid"])]
                results, aborted = await drain_domain(ctx, dom, work, args.concurrency,
                                                      args.wall_kill, log)
                for rr in results:
                    ledger[rr["uuid"]] = rr
                    rec_ok[0] += rr["status"] == "ok"
                sd.write_ledger(ledger)
                nok = sum(1 for rr in results if rr["status"] == "ok")
                nsk = sum(1 for rr in results if rr["status"] == "skipped")
                log(f"     -> {nok}/{len(work)} ok"
                    f"{f' ({nsk} skipped)' if nsk else ''} | total recovered {rec_ok[0]:,} "
                    f"| {(time.time()-t0)/60:.0f} min")
                if nok == 0:                            # truly nothing -- the real flag signal
                    consec_fail += 1                    # (a partial+aborted station still
                    if consec_fail >= args.give_up:     #  recovered, so it doesn't count)
                        log(f"\n  {consec_fail} stations in a row yielded nothing -- the IP is "
                            f"likely flagged. Stopping (resumable: rerun later, ideally after a "
                            f"break / network change).")
                        break
                else:
                    consec_fail = 0
        finally:
            sd.write_ledger(ledger)
            await ctx.close()
    log(f"\ndone: recovered {rec_ok[0]:,} articles in {(time.time()-t0)/60:.1f} min")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bin", default="", help="restrict to one MBFC bin (e.g. LB)")
    ap.add_argument("--domains", default="", help="restrict to these source.domain values")
    ap.add_argument("--top", type=int, default=0, help="only the N biggest stations")
    ap.add_argument("--concurrency", type=int, default=5,
                    help="concurrent tabs per station while draining (cleared cookie shared)")
    ap.add_argument("--solve-wait", type=int, default=120,
                    help="seconds to wait for your press-and-hold per station")
    ap.add_argument("--wall-kill", type=int, default=3,
                    help="if the wall RE-APPEARS K-in-a-row (same word count) while draining a "
                         "station, abort the rest of that station. 0 disables.")
    ap.add_argument("--give-up", type=int, default=3,
                    help="stop entirely after this many consecutive stations that won't clear "
                         "or yield nothing (the IP is likely flagged; resumable).")
    ap.add_argument("--list", action="store_true", help="print the plan and exit (no browser)")
    args = ap.parse_args()
    if not args.bin and not args.domains:
        ap.error("give --bin (e.g. LB) or --domains so we don't drain everything at once")
    args.bin = args.bin.upper()                # bins are L/LC/LB/RC/R -- tolerate lowercase

    def log(m):
        print(m, flush=True)

    if args.list:
        by, order, _ = plan(args)
        cum = 0
        log(f"{'#':>3}  {'station':<26}{'URLs':>7}{'cumulative':>12}")
        for i, d in enumerate(order, 1):
            cum += len(by[d])
            log(f"{i:>3}  {d:<26}{len(by[d]):>7}{cum:>12,}")
        log(f"\n{len(order)} stations, {cum:,} URLs total (= {len(order)} press-and-holds)")
        return

    asyncio.run(run(args, log))


if __name__ == "__main__":
    main()
