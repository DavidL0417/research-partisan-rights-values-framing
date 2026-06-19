#!/usr/bin/env python3
"""
Attended recovery of bot-walled domains -- the press-and-hold pool the unattended swarm
auto-skipped (mostly Nexstar/local-TV; the center/LB bin).

INTERLEAVED batched flow (the default): bot walls are keyed PER-DOMAIN and rate limits bite
per-domain, so we spread load WIDE instead of hammering one station. Each round:

  1. SEED  -- you press-and-hold a BATCH of stations' homepages (one hold each), seeding
              their clearance cookies into the profile;
  2. DRAIN -- it drains ALL the cleared stations' URLs INTERLEAVED (round-robin by domain)
              at a low per-domain cap (--per-domain) with high aggregate concurrency
              (--concurrency) -- so each station sees a gentle trickle while the pool runs
              wide. Draining right after the solve limits clearance-cookie expiry;
  3. next batch.

PAUSE-ON-WALL: if a station's wall re-appears mid-drain (wall_kill same-word-count non-ok in
a row -- the clearance lapsed), the WHOLE drain PAUSES, brings the wall to the front, and
waits for you to press-and-hold to clear it, then resumes -- so a flagged clearance is a
"clear it and continue", not a dropped station or a VPN hop. FALLBACK: if a wall won't clear
even after your hold --give-up times in a row, the IP is genuinely flagged at the vendor and
it stops (resumable: a break or VPN hop resets it) rather than trapping you in a hold loop.

NOTE: spreading beats hammering, but it can't beat the shared-vendor IP ceiling -- the
press-and-hold sites share a bot vendor (HUMAN Security) that pools IP reputation across all
its customer sites, so one IP only buys a bounded chunk. A fresh VPN exit IP resets it.

  python3 src/recover_walled.py --bin LB --list            # preview the plan (no browser)
  python3 src/recover_walled.py --bin LB                   # interleaved, all defaults
  python3 src/recover_walled.py --bin LB --batch 12 --per-domain 2 --concurrency 24
  python3 src/recover_walled.py --domains wgntv.com,ktla.com
"""
import argparse
import asyncio
import os
import sys
import time
from collections import defaultdict, deque

import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
import pilot_scrape as t1
import scrape_browser as t2
import scrape_browser_async as sw
import scrape_driver as sd
from patchright.async_api import async_playwright

SOLVE_POLL = 5      # seconds between checks while you solve


async def scrape_reuse(page, row, dom_sem):
    """Scrape one URL on an EXISTING tab (navigate, don't open/close) -- so the drain doesn't
    spawn a fresh tab per URL and steal window focus hundreds of times. Mirrors
    scrape_browser_async.scrape_one otherwise. Returns the ledger record."""
    rec = dict(uuid=row["uuid"], domain=row["source.domain"],
               mbfc_bin=row["mbfc_bin"], tier="2", status="", n_words="0")
    async with dom_sem:
        try:
            html, err = await asyncio.wait_for(sw.render(page, row["link"]), sw.PER_URL_TIMEOUT)
        except asyncio.TimeoutError:
            html, err = None, "timeout"
        except Exception as e:
            html, err = None, type(e).__name__
    if html:
        text, _ = t1.extract(html)
        nw, st = sd.classify(text)
        rec["n_words"], rec["status"] = str(nw), st
        if st == "ok":
            sd.save_text(row["uuid"], text)
    else:
        rec["status"] = "blocked" if err == "blocked" else "nav_error"
    return rec


def plan(args):
    """Return (rows-by-domain, ordered domain list biggest-first, ledger). Targets = not-ok
    Tier-2 rows for the chosen --bin / --domains."""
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


async def solve_domain(pg, dom, solve_wait, log):
    """Navigate the (reused) solve tab to the homepage, bring it forward, poll while you
    press-and-hold. True if cleared. Reuses one tab so no tab is created per solve."""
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


def interleave(by_dom):
    """Round-robin the cleared stations' rows so adjacent work items are different domains --
    keeps the pool spread wide and per-domain contention rare."""
    dqs, out = [deque(rows) for rows in by_dom.values()], []
    while dqs:
        nxt = []
        for dq in dqs:
            out.append(dq.popleft())
            if dq:
                nxt.append(dq)
        dqs = nxt
    return out


async def drain_interleaved(pool, solve_pg, cleared, links, ledger, args, log):
    """Drain the cleared stations INTERLEAVED over a fixed pool of reused tabs (no tab is
    created mid-run -> no focus-stealing per URL), capped at --per-domain tabs per station.
    Writes results straight into `ledger` and CHECKPOINTS every 100 completions so a Ctrl-C /
    interruption never loses the round.

    PAUSE-ON-WALL: if a station's wall re-appears mid-drain (--wall-kill same-word-count
    non-ok in a row -- clearance lapsed), the WHOLE drain pauses, the wall is brought to the
    front, and you press-and-hold to clear it; then it resumes. If a wall won't clear even
    after your hold --give-up times in a row, the IP is flagged at the vendor and it stops
    (resumable). Returns (n_ok, stopped)."""
    work = interleave(cleared)
    queue = asyncio.Queue()
    for r in work:
        queue.put_nowait(r)
    dom_sems = {d: asyncio.Semaphore(args.per_domain) for d in cleared}
    dead, streak, last = set(), defaultdict(int), {}
    gate = asyncio.Event(); gate.set()          # set = running; cleared = paused
    rlock = asyncio.Lock()
    stop, failed, done, okc = [False], [0], [0], [0]

    async def worker(page):
        while True:
            if stop[0]:
                return
            await gate.wait()                    # hold here while the run is paused
            try:
                r = queue.get_nowait()
            except asyncio.QueueEmpty:
                return
            dom, u, link = r["domain"], r["uuid"], links.get(r["uuid"])
            if stop[0] or dom in dead or not link:
                rr = dict(uuid=u, domain=dom, mbfc_bin=r.get("mbfc_bin"),
                          tier="2", status="skipped", n_words="0")
            else:
                w = {"uuid": u, "link": link, "source.domain": dom,
                     "mbfc_bin": r.get("mbfc_bin")}
                rr = await scrape_reuse(page, w, dom_sems[dom])     # reuse this worker's tab
                if rr["status"] == "ok":
                    streak[dom] = 0
                else:
                    if last.get(dom) == rr["n_words"]:
                        streak[dom] += 1
                    else:
                        streak[dom], last[dom] = 1, rr["n_words"]
                    if streak[dom] >= args.wall_kill and dom not in dead:
                        async with rlock:        # one re-solve at a time; everyone else pauses
                            if dom not in dead and not stop[0]:
                                gate.clear()
                                log(f"\n  ⏸  WALL on {dom} -- PAUSED. Press-and-hold to clear "
                                    f"it in the window (up to {args.solve_wait}s)...")
                                if await solve_domain(solve_pg, dom, args.solve_wait, log):
                                    streak[dom], failed[0] = 0, 0
                                    log(f"  ▶  {dom} cleared -- resuming\n")
                                else:
                                    dead.add(dom); failed[0] += 1
                                    log(f"  ✗  {dom} wouldn't clear -- skipping it "
                                        f"({failed[0]} in a row)")
                                    if failed[0] >= args.give_up:
                                        stop[0] = True
                                        log(f"\n  {failed[0]} walls in a row wouldn't clear "
                                            f"even with a hold -- the IP is flagged at the bot "
                                            f"vendor. Stopping (resumable: take a break or hop "
                                            f"VPN, then rerun).")
                                gate.set()
            ledger[rr["uuid"]] = rr              # persist into the shared ledger immediately
            done[0] += 1; okc[0] += rr["status"] == "ok"
            if done[0] % 100 == 0:               # checkpoint so an interruption loses nothing
                sd.write_ledger(ledger)
                log(f"     ...{done[0]:,}/{len(work):,} | {okc[0]:,} ok | "
                    f"{len(dead)} walled-off")
            queue.task_done()

    n = min(len(pool), max(1, len(work)))                            # use the persistent pool
    await asyncio.gather(*[worker(pool[i]) for i in range(n)])
    sd.write_ledger(ledger)
    return okc[0], stop[0]


async def run(args, log):
    by, order, ledger = plan(args)
    if not order:
        avail = defaultdict(int)
        for r in ledger.values():
            if r.get("tier") == "2" and r.get("status") not in (None, "ok"):
                avail[r.get("mbfc_bin")] += 1
        log(f"nothing to recover for filter (--bin={args.bin or '-'} "
            f"--domains={args.domains or '-'}).")
        log(f"recoverable (non-ok tier-2) by bin: {dict(avail)} -- bins are case-sensitive.")
        return
    total = sum(len(by[d]) for d in order)
    log(f"recovering up to {total:,} URLs across {len(order)} stations, INTERLEAVED "
        f"(batch {args.batch}, cap {args.per_domain}/domain, {args.concurrency} total)\n")

    uuids = {r["uuid"] for d in order for r in by[d]}
    links = pd.read_csv(sd.SCRAPE_LIST, dtype=str,
                        usecols=["uuid", "link"]).set_index("uuid")["link"].to_dict()
    os.makedirs(sd.FULLTEXT_DIR, exist_ok=True)

    rec_ok, t0, dead_rounds = [0], time.time(), 0
    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(
            t2.PROFILE_DIR, channel="chrome", headless=False, no_viewport=True,
            args=["--mute-audio"])             # silence autoplay audio that slips the media block
        await ctx.route("**/*", sw.block_assets)
        # Open every tab we'll use ONCE, up front, then only ever navigate them -- so Chrome
        # never creates a tab mid-run (that's what kept stealing focus). solve_pg is the one
        # tab that gets brought forward for your press-and-holds.
        pool = [await ctx.new_page() for _ in range(args.concurrency)]
        solve_pg = await ctx.new_page()
        try:
            for start in range(0, len(order), args.batch):
                batch = order[start:start + args.batch]
                rnd = start // args.batch + 1
                log(f"=== round {rnd}: seed {len(batch)} stations (press-and-hold each) ===")
                cleared = {}
                for dom in batch:
                    log(f"  {dom}  ({len(by[dom])} URLs)")
                    if await solve_domain(solve_pg, dom, args.solve_wait, log):
                        cleared[dom] = by[dom]
                    else:
                        log(f"     still blocked -- skipping {dom}")
                if not cleared:
                    dead_rounds += 1
                    log(f"  round {rnd}: 0 stations cleared")
                    if dead_rounds >= args.give_up:
                        log(f"\n  {dead_rounds} rounds cleared nothing -- IP flagged at the bot "
                            f"vendor. Stopping (resumable: hop VPN region and rerun).")
                        break
                    continue
                ncle = sum(len(v) for v in cleared.values())
                log(f"  draining {ncle:,} URLs across {len(cleared)} cleared stations, "
                    f"interleaved (pause-on-wall) ...")
                nok, stopped = await drain_interleaved(pool, solve_pg, cleared, links,
                                                       ledger, args, log)
                rec_ok[0] += nok
                log(f"  round {rnd}: {nok:,}/{ncle:,} ok | total recovered "
                    f"{rec_ok[0]:,} | {(time.time()-t0)/60:.0f} min\n")
                if stopped:                            # drain hit the flagged-IP give-up
                    break
                dead_rounds = 0 if nok else dead_rounds + 1
                if dead_rounds >= args.give_up:
                    log(f"\n  {dead_rounds} rounds yielded nothing -- IP flagged. Stopping "
                        f"(resumable: take a break or hop VPN, then rerun).")
                    break
        finally:
            sd.write_ledger(ledger)
            await ctx.close()
    log(f"\ndone: recovered {rec_ok[0]:,} articles in {(time.time()-t0)/60:.1f} min")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bin", default="", help="restrict to one MBFC bin (e.g. LB)")
    ap.add_argument("--domains", default="", help="restrict to these source.domain values")
    ap.add_argument("--top", type=int, default=0, help="only the N biggest stations")
    ap.add_argument("--batch", type=int, default=10,
                    help="stations to press-and-hold per round before the interleaved drain")
    ap.add_argument("--per-domain", type=int, default=2,
                    help="max concurrent tabs per station during the drain (keep low: 2-3)")
    ap.add_argument("--concurrency", type=int, default=20,
                    help="aggregate concurrent tabs across all stations in the drain")
    ap.add_argument("--solve-wait", type=int, default=120,
                    help="seconds to wait for your press-and-hold per station")
    ap.add_argument("--wall-kill", type=int, default=3,
                    help="drop a station if its wall re-appears K-in-a-row (same word count)")
    ap.add_argument("--give-up", type=int, default=2,
                    help="stop after this many rounds that clear/yield nothing (IP flagged)")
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
        log(f"\n{len(order)} stations, {cum:,} URLs (= {len(order)} press-and-holds, "
            f"{-(-len(order)//args.batch)} rounds of {args.batch})")
        return

    asyncio.run(run(args, log))


if __name__ == "__main__":
    main()
