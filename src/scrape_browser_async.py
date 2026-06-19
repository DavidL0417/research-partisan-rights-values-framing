#!/usr/bin/env python3
"""
ASYNC domain-sharded Tier-2 scraper -- the parallel successor to the serial
src/scrape_browser.py loop (pipeline step 5, Tier 2). This is the program that makes the
*all-local* full-text run feasible: it turns the ~3-5-day serial browser pass into a
~2-4-hour one, so we never need GCloud (decided 2026-06-17; see the methodology + the
6.17 progress note).

THE KEY IDEA (David's, 2026-06-17): the bottleneck was never the machine -- it's the
servers. Bot walls + rate limits are keyed PER-DOMAIN (and per-session), not globally. So
instead of N tabs hammering one outlet (instant block), we run N tabs spread ACROSS many
outlets, capped at a couple of concurrent tabs per domain. Each domain sees a human-paced
trickle; the swarm as a whole runs wide. The corpus has 1,814 distinct domains (1,383 of
them <100 URLs), so the long tail fills the pool many times over with no per-domain pressure.

ARCHITECTURE:
  - ONE persistent Chrome context (patchright + channel="chrome" + headed) with MANY tabs.
    One context = one cookie jar => every tab shares the logged-in auth for free, and we
    sidestep Chrome's single-process profile lock (can't open one profile in N browsers,
    but CAN open N tabs in one browser -- exactly a normal 100-tab session).
  - patchright ASYNC api + asyncio: a pool of `--concurrency` worker coroutines drives the
    tabs concurrently (the serial sync loop could only do one at a time).
  - PER-DOMAIN semaphore (`--max-per-domain`, default 2) caps concurrent tabs per outlet;
    flagships get a tighter cap (they share ONE subscription session). The work list is
    round-robin INTERLEAVED by domain so adjacent items differ -> per-domain contention is
    rare, the pool stays full.
  - RESOURCE BLOCKING: images/media/fonts/CSS aborted at the network layer. Text extraction
    never needs them; this slashes RAM + bandwidth and lets the tab count go high.

LANES:
  - Commodity / bot-walled (the bulk): high aggregate concurrency, cap 2/domain.
  - Flagships (wsj/washingtonpost/bloomberg): cap `--flagship-cap` (default 2) -- shared
    auth session, so concurrency is limited server-side, not by us. No interactive solving.
  - NYT: EXCLUDED by default (--exclude-domains nytimes.com). It needs babysat DataDome
    solves, which don't fit an unattended swarm -> run it in its own serial session:
        python3 src/scrape_driver.py --domains nytimes.com --solve-wait 120

RESUMABLE: shares the SAME ledger as scrape_driver.py (data/processed/scrape_status.csv,
keyed by uuid) and writes text to data/processed/fulltext/<uuid>.txt. Re-running skips
anything already ok. Default candidate set = the Tier-1 residual (uuids tried at tier 1 but
not ok), so the intended flow is:
    1) python3 src/scrape_driver.py --no-tier2           # Tier-1 sweep (threaded, ~1-2h)
    2) python3 src/scrape_browser_async.py               # this: Tier-2 swarm (~2-4h)
    3) python3 src/scrape_driver.py --domains nytimes.com --solve-wait 120   # babysit NYT

Usage:
  python3 src/scrape_browser_async.py                              # residual, all defaults
  python3 src/scrape_browser_async.py --concurrency 60             # push the pool wider
  python3 src/scrape_browser_async.py --sample-per-bin 4           # small LIVE smoke test
  python3 src/scrape_browser_async.py --sample-per-bin 4 --dry-run # plan only, no browser

Outputs (same as the serial driver, so the report/analysis don't care which produced them):
  data/processed/fulltext/<uuid>.txt    -- retrieved article text
  data/processed/scrape_status.csv      -- per-article ledger (resumable)
  outputs/reports/scrape_retention.txt  -- retention by bin / tier / domain
"""
import argparse
import asyncio
import os
import time
from collections import defaultdict, deque

import pandas as pd
from patchright.async_api import async_playwright

import pilot_scrape as t1          # Tier-1 extract() cascade (trafilatura -> bs4)
import scrape_browser as t2        # FLAGSHIPS, PROFILE_DIR, looks_blocked, referer_for
import scrape_driver as sd         # shared ledger / save_text / classify / report

SCRAPE_LIST = sd.SCRAPE_LIST
PROFILE_DIR = t2.PROFILE_DIR
FLAGSHIPS = t2.FLAGSHIPS

NAV_TIMEOUT = 30_000               # ms per navigation
WARMUP_MS = 8_000                  # flagship homepage settle (clear bot sensor)
SETTLE_WAITS = (5_000, 9_000)      # escalating JS/bot-sensor settle ladder per article
PER_URL_TIMEOUT = 90               # hard ceiling (s) so a stuck tab can't wedge a worker
CHECKPOINT_EVERY = 100             # flush the ledger every N completions
BLOCK_RESOURCE_TYPES = {"image", "media", "font", "stylesheet"}
DEFAULT_EXCLUDE = "nytimes.com"    # the babysit lane -- run it via the serial driver


# --------------------------------------------------------------------------- #
# Candidate selection (mirrors scrape_driver.run_tier2's residual logic)
# --------------------------------------------------------------------------- #
def build_frame(args, ledger):
    """Return (frame, mode). residual = Tier-1 failures; sample = test subset."""
    df = pd.read_csv(SCRAPE_LIST, dtype=str)
    if args.domains:
        doms = {d.strip() for d in args.domains.split(",") if d.strip()}
        df = df[df["source.domain"].isin(doms)]
    excl = {d.strip() for d in (args.exclude_domains or "").split(",") if d.strip()}
    if excl:
        df = df[~df["source.domain"].isin(excl)]

    if args.sample_per_bin:
        parts = [g.sample(min(args.sample_per_bin, len(g)), random_state=42)
                 for _, g in df.groupby("mbfc_bin")]
        df, mode = pd.concat(parts).reset_index(drop=True), "sample"
    elif args.limit:
        df, mode = df.head(args.limit).reset_index(drop=True), "sample"
    else:
        df, mode = df.reset_index(drop=True), "residual"

    if mode == "residual":
        keep = {u for u in df["uuid"]
                if ledger.get(u, {}).get("status") != "ok"
                and ledger.get(u, {}).get("tier") == "1"}
    else:                              # test mode: run everything not already retrieved
        keep = {u for u in df["uuid"] if ledger.get(u, {}).get("status") != "ok"}
    return df[df["uuid"].isin(keep)].reset_index(drop=True), mode


def interleave(frame):
    """Round-robin by domain so adjacent work items are different outlets -- keeps the
    pool spread across domains and per-domain contention rare."""
    by_dom = defaultdict(deque)
    for _, r in frame.iterrows():
        by_dom[r["source.domain"]].append(r)
    dqs, out = list(by_dom.values()), []
    while dqs:
        nxt = []
        for dq in dqs:
            out.append(dq.popleft())
            if dq:
                nxt.append(dq)
        dqs = nxt
    return out


# --------------------------------------------------------------------------- #
# Browser plumbing
# --------------------------------------------------------------------------- #
async def block_assets(route):
    """Abort heavy sub-resources (images/media/fonts/css) -- text extraction ignores them."""
    if route.request.resource_type in BLOCK_RESOURCE_TYPES:
        await route.abort()
    else:
        await route.continue_()


async def warmup_flagships(ctx, domains, log):
    """Clear the bot sensor / refresh clearance on flagships once before the swarm hits
    their article pages. Commodity sites are handled by the per-article settle ladder."""
    flags = [d for d in sorted(domains) if d in FLAGSHIPS]
    if not flags:
        return
    pg = await ctx.new_page()
    for d in flags:
        try:
            await pg.goto(f"https://www.{d}/", wait_until="domcontentloaded", timeout=NAV_TIMEOUT)
            await pg.wait_for_timeout(WARMUP_MS)
            state = "BLOCKED" if t2.looks_blocked(await pg.content()) else "cleared"
            log(f"  warm-up {d:<22} {state}")
        except Exception as e:
            log(f"  warm-up {d:<22} {type(e).__name__}")
    await pg.close()


async def render(page, url):
    """Navigate + settle; retry with longer waits on a challenge. Async port of
    scrape_browser.render (no interactive solve -- this lane is unattended)."""
    html, last = None, None
    for wait in SETTLE_WAITS:
        try:
            await page.goto(url, wait_until="domcontentloaded",
                            referer=t2.referer_for(url), timeout=NAV_TIMEOUT)
        except Exception as e:
            last = type(e).__name__
            continue
        await page.wait_for_timeout(wait)
        try:
            html = await page.content()
        except Exception:                          # mid-navigation reload (challenge)
            await page.wait_for_timeout(2_000)
            try:
                html = await page.content()
            except Exception as e:
                last = type(e).__name__
                continue
        if not t2.looks_blocked(html):
            return html, None
        last = "blocked"
    return (None if last == "blocked" else html), last


async def scrape_one(ctx, row, dom_sem):
    """One URL: acquire its domain slot, open a tab, render, extract, close. Returns the
    ledger record (never raises -- failures become a status)."""
    rec = dict(uuid=row["uuid"], domain=row["source.domain"],
               mbfc_bin=row["mbfc_bin"], tier="2", status="", n_words="0")
    async with dom_sem:
        page = await ctx.new_page()
        try:
            html, err = await asyncio.wait_for(render(page, row["link"]), PER_URL_TIMEOUT)
        except asyncio.TimeoutError:
            html, err = None, "timeout"
        except Exception as e:
            html, err = None, type(e).__name__
        finally:
            try:
                await page.close()
            except Exception:
                pass
    if html:
        text, _ = t1.extract(html)
        nw, st = sd.classify(text)
        rec["n_words"], rec["status"] = str(nw), st
        if st == "ok":
            sd.save_text(row["uuid"], text)
    else:
        rec["status"] = "blocked" if err == "blocked" else "nav_error"
    return rec


# --------------------------------------------------------------------------- #
# Driver
# --------------------------------------------------------------------------- #
async def run(args, log):
    ledger = sd.load_ledger()
    frame, mode = build_frame(args, ledger)
    log(f"mode={mode} | {len(frame):,} URLs across {frame['source.domain'].nunique()} "
        f"domains | ledger has {len(ledger):,} prior outcomes")
    if frame.empty:
        log("nothing to do."); return frame, ledger
    if "nytimes.com" in set(frame["source.domain"]):
        log("  NOTE: nytimes.com is in the set -- it needs babysat solves; consider "
            "--exclude-domains nytimes.com and running it via scrape_driver.")

    work = interleave(frame)
    queue = asyncio.Queue()
    for row in work:
        queue.put_nowait(row)

    # per-domain caps: flagships tighter (shared auth session)
    caps = {d: (min(args.max_per_domain, args.flagship_cap) if d in FLAGSHIPS
                else args.max_per_domain)
            for d in set(frame["source.domain"])}
    dom_sems = {d: asyncio.Semaphore(c) for d, c in caps.items()}

    has_cookies = os.path.exists(os.path.join(PROFILE_DIR, "Default", "Cookies"))
    log(f"launching headed Chrome | concurrency={args.concurrency} "
        f"max_per_domain={args.max_per_domain} flagship_cap={args.flagship_cap} "
        f"profile_has_cookies={has_cookies}")
    if not has_cookies:
        log("  WARNING: no auth cookies in the profile -- flagships will return thin. "
            "Run `python3 src/scrape_browser.py --login` first.")

    # wall auto-skip: K consecutive non-ok results from a domain with the SAME word count
    # (a press-and-hold/captcha/error page returns the identical page every time, so n_words
    # repeats) means the domain has walled or broken us -> stop spending tabs on it and skip
    # its remaining URLs. Genuine short articles vary in length, so they don't trip it.
    dead = set()                       # domains ruled a wall
    wall_streak = defaultdict(int)     # consecutive same-word-count non-ok per domain
    wall_last = {}                     # the word count of that streak
    skipped = [0]
    counter, t_start = [0], time.time()
    lock = asyncio.Lock()

    async def worker():
        while True:
            try:
                row = queue.get_nowait()
            except asyncio.QueueEmpty:
                return
            dom = row["source.domain"]
            if dom in dead:                        # already ruled a wall -> don't open a tab
                rec = dict(uuid=row["uuid"], domain=dom, mbfc_bin=row["mbfc_bin"],
                           tier="2", status="skipped", n_words="0")
                skipped[0] += 1
            else:
                rec = await scrape_one(ctx, row, dom_sems[dom])
                if args.wall_kill:                 # update the wall detector (sync -> atomic)
                    if rec["status"] == "ok":
                        wall_streak[dom] = 0
                    else:
                        if wall_last.get(dom) == rec["n_words"]:
                            wall_streak[dom] += 1
                        else:
                            wall_streak[dom], wall_last[dom] = 1, rec["n_words"]
                        if wall_streak[dom] >= args.wall_kill and dom not in dead:
                            dead.add(dom)
                            log(f"  WALL {dom}: {wall_streak[dom]}x non-ok @ "
                                f"{rec['n_words']}w -> skipping its remaining URLs")
            ledger[rec["uuid"]] = rec
            async with lock:
                counter[0] += 1
                n = counter[0]
                if n % CHECKPOINT_EVERY == 0 or n == len(work):
                    sd.write_ledger(ledger)
                    ok = sum(1 for r in ledger.values() if r["status"] == "ok")
                    rate = n / max(1e-6, time.time() - t_start)
                    log(f"  ...{n:,}/{len(work):,} done | {ok:,} ok | {skipped[0]:,} skipped "
                        f"| {len(dead)} walls | {rate:.1f} url/s | "
                        f"eta {(len(work)-n)/max(rate,1e-6)/60:.0f} min")
            queue.task_done()

    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(
            PROFILE_DIR, channel="chrome", headless=args.headless, no_viewport=True)
        await ctx.route("**/*", block_assets)
        try:
            await warmup_flagships(ctx, set(frame["source.domain"]), log)
            log("scraping ...")
            await asyncio.gather(*[asyncio.create_task(worker())
                                   for _ in range(args.concurrency)])
        finally:
            sd.write_ledger(ledger)
            await ctx.close()
    log(f"done in {(time.time()-t_start)/60:.1f} min | {len(dead)} domains walled-off, "
        f"{skipped[0]:,} URLs skipped (recover later with scrape_driver --retry-blocked)")
    return frame, ledger


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--concurrency", type=int, default=40,
                    help="global tab pool size (effective parallelism); 30-60 is the sweet "
                         "spot on one Chrome process")
    ap.add_argument("--max-per-domain", type=int, default=2,
                    help="max concurrent tabs per outlet (per-domain politeness cap)")
    ap.add_argument("--flagship-cap", type=int, default=2,
                    help="tighter per-domain cap for flagships (shared auth session)")
    ap.add_argument("--domains", default="", help="restrict to these source.domain values")
    ap.add_argument("--exclude-domains", default=DEFAULT_EXCLUDE,
                    help="domains to skip (default nytimes.com -- run it via scrape_driver)")
    ap.add_argument("--sample-per-bin", type=int, default=0,
                    help="TEST: sample N URLs/bin from the list (ignores residual logic)")
    ap.add_argument("--limit", type=int, default=0, help="TEST: cap total URLs")
    ap.add_argument("--wall-kill", type=int, default=3,
                    help="after K consecutive non-ok results with the SAME word count (a "
                         "press-and-hold/captcha/error page repeats verbatim), declare the "
                         "domain a wall and skip its remaining URLs. 0 disables.")
    ap.add_argument("--headless", action="store_true",
                    help="run headless (fails on Akamai/flagships; debug only)")
    ap.add_argument("--dry-run", action="store_true",
                    help="build + print the plan, then exit (no browser, no network)")
    args = ap.parse_args()
    os.makedirs(sd.FULLTEXT_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(sd.REPORT), exist_ok=True)

    def log(m):
        print(m, flush=True)

    if args.dry_run:
        ledger = sd.load_ledger()
        frame, mode = build_frame(args, ledger)
        work = interleave(frame)
        log(f"[dry-run] mode={mode} | {len(frame):,} URLs | "
            f"{frame['source.domain'].nunique() if len(frame) else 0} domains")
        if len(frame):
            top = frame["source.domain"].value_counts().head(8)
            log("[dry-run] top domains in set:")
            for d, c in top.items():
                cap = (min(args.max_per_domain, args.flagship_cap) if d in FLAGSHIPS
                       else args.max_per_domain)
                log(f"           {d:<26} {c:>6,}  cap={cap}")
            log(f"[dry-run] first 6 interleaved domains: "
                f"{[r['source.domain'] for r in work[:6]]}")
        return

    frame, ledger = asyncio.run(run(args, log))
    if len(frame):
        sd.report(frame, ledger, log)


if __name__ == "__main__":
    main()
