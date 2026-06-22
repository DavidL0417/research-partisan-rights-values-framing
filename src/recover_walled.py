#!/usr/bin/env python3
"""
Attended recovery of bot-walled domains -- the press-and-hold pool the unattended swarm
auto-skipped (mostly Nexstar/local-TV; the center/LB bin).

INTERLEAVED batched flow: bot walls are keyed PER-DOMAIN and rate limits bite per-domain, so
we spread load WIDE instead of hammering one station. Each round:

  1. SEED  -- you press-and-hold a BATCH of stations' homepages (one hold each), seeding
              their clearance cookies into the profile;
  2. DRAIN -- it drains ALL the cleared stations' URLs INTERLEAVED (round-robin by domain) at
              a low per-domain cap (--per-domain) with high aggregate concurrency
              (--concurrency). A fresh tab per URL streams continuously: as one finishes its
              station's slot frees and the next flows in (no synchronized wave-stalls);
  3. next batch.

PAUSE-ON-WALL: if a station's wall re-appears mid-drain (--wall-kill same-word-count non-ok
in a row -- clearance lapsed), the WHOLE drain PAUSES, reopens the ACTUAL failing article (not
the homepage -- some sites clear the homepage but keep article walls, so a homepage solve
falsely "succeeds"), brings it to the front, and waits for your press-and-hold; then it
resumes -- "clear it and continue", not a dropped station or a VPN hop. FALLBACK: if a wall
won't clear even after your hold --give-up times in a row, the IP is genuinely flagged at the
vendor -> it stops (resumable; a break or VPN hop resets it) rather than trapping you in a
hold loop.

PAUSE-ON-THIN (OPT-IN, --thin-kill K, default OFF): a JS UNDER-RENDER / metered soft-wall can
hand back a SHORT-but-varying page that the same-word wall rule misses. With --thin-kill K the
drain PAUSES after K 'thin' results in a row from a station and reopens that article so you can
RELOAD until it renders full, then re-captures it. NEVER kills the domain (after MAX_RESOLVES
vain nags it stops pausing that station and lets its thin flow). OFF by default: most 'thin' is
genuinely short -- NYT video pages, teasers, briefs -- that NO reload can fix (a NYT video page
loads fully with just a caption; reloading it forever is pointless). Pausing on those only
stalls the run, so enable --thin-kill ONLY for domains you know truly under-render.

Audio is muted at the browser level (--mute-audio) so autoplay can't blast you. Checkpoints
every 100 completions -> a Ctrl-C never loses the round. NOTE: spreading beats hammering but
can't beat the shared bot-vendor IP ceiling; a fresh VPN exit IP resets it.

NOTE on focus: a headed Chrome on macOS grabs window focus when it opens tabs and when the
solve prompt comes forward -- there's no clean API to stop that. Lower --concurrency for a
smaller startup burst; otherwise run it in its own Space (or just when you're free).

  python3 src/recover_walled.py --bin LB --list            # preview the plan (no browser)
  python3 src/recover_walled.py --bin LB                   # interleaved, audio muted
  python3 src/recover_walled.py --bin LB --batch 12 --per-domain 2 --concurrency 24
  python3 src/recover_walled.py --domains wgntv.com,ktla.com
"""
import argparse
import asyncio
import os
import random
import sys
import time
from collections import defaultdict, deque

import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
import scrape_browser as t2
import scrape_browser_async as sw
import scrape_driver as sd
from patchright.async_api import async_playwright

SOLVE_POLL = 5      # seconds between checks while you solve
MAX_RESOLVES = 3    # give up on a station after this many pause-solve cycles (clearance won't
                    # stick -> stop re-solving it, esp. in --auto-solve so it can't loop)
# challenge-widget iframe URL fingerprints (HUMAN Security / PerimeterX press-and-hold)
CHALLENGE_HOSTS = ("humansecurity", "perimeterx", "px-cloud", "px-cdn", "pxchk",
                   "captcha", "challenge")

# --- manual "this domain is fine" bypass -------------------------------------------------- #
# While seeding/solving, press Enter in the terminal to mark the domain currently in front as
# already-accessible -- overriding a FALSE 'blocked' read (looks_blocked tripping on a page you
# can plainly see loaded). Provisional by nature: if that domain later trips the wall detector
# during the drain, it re-blocks and pauses as usual ("only until it bot-blocks us again").
_enter = asyncio.Event()
_ENTER_ON = False                  # True once a tty stdin listener is wired (else the hint hides)


def _install_enter_listener():
    """Wire Enter-key presses on stdin into _enter. No-op (returns False) when stdin isn't an
    interactive tty -- e.g. an unattended background run -- so it never interferes there."""
    global _ENTER_ON
    if not sys.stdin or not sys.stdin.isatty():
        return False
    try:
        loop = asyncio.get_running_loop()

        def _on_stdin():
            try:
                sys.stdin.readline()       # consume the line so the reader doesn't re-fire
            except Exception:
                pass
            _enter.set()

        loop.add_reader(sys.stdin.fileno(), _on_stdin)
        _ENTER_ON = True
        return True
    except Exception:
        return False


async def _challenge_xy(page):
    """Best-effort center of the press-and-hold widget: the challenge iframe's box, else a
    matching element, else the viewport center (these pages center the button)."""
    for f in page.frames:
        u = (f.url or "").lower()
        if any(h in u for h in CHALLENGE_HOSTS):
            try:
                box = await (await f.frame_element()).bounding_box()
                if box:
                    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            except Exception:
                pass
    for sel in ('#px-captcha', '[id*="px-captcha"]', '[id*="challenge"]',
                'text=/press\\s*&?\\s*(and)?\\s*hold/i'):
        try:
            el = await page.query_selector(sel)
            box = el and await el.bounding_box()
            if box:
                return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        except Exception:
            pass
    try:
        w, h = await page.evaluate("() => [innerWidth, innerHeight]")
        return w / 2, h / 2
    except Exception:
        return None


async def auto_press_hold(page, log, attempts=2):
    """Scripted, human-ish press-and-hold: curve the cursor in, hold ~8-12s with tiny jitter,
    release, re-check. Best-effort -- HUMAN Security is built to resist this. True if cleared."""
    for a in range(1, attempts + 1):
        xy = await _challenge_xy(page)
        if not xy:
            return False
        x, y = xy
        await page.mouse.move(x - 45, y - 30)                 # approach with a few steps
        for i in range(1, 6):
            await page.mouse.move(x - 45 + 45 * i / 5, y - 30 + 30 * i / 5)
            await page.wait_for_timeout(random.randint(15, 55))
        await page.mouse.move(x, y)
        await page.mouse.down()
        held = 0.0
        target = random.uniform(8.0, 12.0)
        while held < target:                                  # hold with micro-jitter
            dt = random.uniform(0.3, 0.7)
            await page.wait_for_timeout(int(dt * 1000))
            held += dt
            try:
                await page.mouse.move(x + random.uniform(-1.5, 1.5),
                                      y + random.uniform(-1.5, 1.5))
            except Exception:
                break
        await page.mouse.up()
        await page.wait_for_timeout(3000)
        try:
            if not t2.looks_blocked(await page.content()):
                return True
        except Exception:
            pass
        log(f"     auto-hold attempt {a}/{attempts} didn't clear")
    return False


def plan(args):
    """Return (rows-by-domain, ordered domain list biggest-first, ledger). Targets = not-ok.
    --domains: ALL non-ok rows for those outlets, ANY tier -- so tier-1-only flagships like NYT
    (5k URLs stuck at tier-1 http_error, never tried at tier-2) get recovered too. --bin: just
    the tier-2 walled pool (don't drag in a whole bin's tier-1 residual)."""
    ledger = sd.load_ledger()
    nonok = [r for r in ledger.values() if r.get("status") not in (None, "ok")]
    if args.domains:
        doms = {d.strip() for d in args.domains.split(",") if d.strip()}
        rows = [r for r in nonok if r.get("domain") in doms]
    elif args.bin:
        rows = [r for r in nonok if r.get("mbfc_bin") == args.bin and r.get("tier") == "2"]
    else:
        rows = []
    by = defaultdict(list)
    for r in rows:
        by[r["domain"]].append(r)
    order = sorted(by, key=lambda d: -len(by[d]))
    if args.top:
        order = order[:args.top]
    return by, order, ledger


async def _page_state(pg):
    """Classify the LIVE page exactly as the scraper would: 'blocked' (bot wall / too short
    to be content), else extract + classify -> 'ok' (>=MIN_WORDS) / 'thin' / 'no_extract'."""
    try:
        html = await pg.content()
    except Exception:
        return "blocked"
    if t2.looks_blocked(html):
        return "blocked"
    try:
        text, _ = sw.t1.extract(html)
    except Exception:
        text = ""
    return sd.classify(text)[1]


async def solve_domain(ctx, dom, solve_wait, log, auto=False, url=None, need_full=False):
    """Open a page on the domain and wait until it's usable, then return True.

    need_full=False (homepage SEED, or a press-and-hold re-solve): "usable" = simply NOT blocked.
        A homepage has no 200-word article body, so requiring a FULL article here was the bug
        that made plainly-accessible homepages sit at "waiting for authorization" then skip.
    need_full=True (a THIN under-render pause): "usable" = renders the FULL article (>=MIN_WORDS),
        giving you a window to RELOAD it into the real text.

    With `url` we open the ACTUAL failing article, not the homepage (some sites clear the
    homepage but keep article walls, e.g. Bloomberg). auto=True scripts the hold (unattended).
    You can also press Enter in the terminal to mark the domain already-fine (manual override)."""
    def _usable(st):
        return st == "ok" if need_full else st != "blocked"

    pg = await ctx.new_page()
    target = url or f"https://www.{dom}/"
    try:
        await pg.goto(target, wait_until="domcontentloaded", timeout=sw.NAV_TIMEOUT)
        await pg.wait_for_timeout(sw.WARMUP_MS)
        st = await _page_state(pg)
        if _usable(st):
            return True
        if auto and st == "blocked":
            log(f"     auto-solving press-and-hold for {dom} ...")
            return await auto_press_hold(pg, log)
        try:
            await pg.bring_to_front()
        except Exception:
            pass
        hint = "   [or press Enter here if it already looks fine]" if _ENTER_ON else ""
        if st == "blocked":
            log(f"     ⛔ {dom}: PRESS-AND-HOLD the wall in the window{hint} "
                f"(up to {solve_wait}s)...")
        else:
            log(f"     ◻ {dom}: RELOAD until the full article loads in the window "
                f"(up to {solve_wait}s)...")
        _enter.clear()                            # drop any stale press from a prior domain
        for _ in range(max(1, solve_wait // SOLVE_POLL)):
            await pg.wait_for_timeout(SOLVE_POLL * 1000)
            if _enter.is_set():                   # manual "this one's fine" override
                _enter.clear()
                log(f"     ⏭  you marked {dom} OK -- continuing (until it re-blocks)")
                return True
            if _usable(await _page_state(pg)):
                return True
        return False
    except Exception as e:
        log(f"     {url or dom} {type(e).__name__}")
        return False
    finally:
        try:
            await pg.close()
        except Exception:
            pass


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


async def drain_interleaved(ctx, cleared, links, ledger, args, log):
    """Drain the cleared stations INTERLEAVED: a pool of workers over a domain-round-robin
    queue, each opening a fresh tab per URL (continuous flow), capped at --per-domain tabs per
    station. Writes results straight into `ledger` and CHECKPOINTS every 100 completions so a
    Ctrl-C never loses the round.

    PAUSE-ON-WALL: if a station's wall re-appears mid-drain (--wall-kill same-word-count
    non-ok in a row), the WHOLE drain pauses, brings the wall to the front, and waits for your
    press-and-hold, then resumes. If a wall won't clear after your hold --give-up times in a
    row, the IP is flagged -> stop. Returns (n_ok, stopped)."""
    work = interleave(cleared)
    queue = asyncio.Queue()
    for r in work:
        queue.put_nowait(r)
    dom_sems = {d: asyncio.Semaphore(args.per_domain) for d in cleared}
    dead, streak, last, resolves = set(), defaultdict(int), {}, defaultdict(int)
    thinrun = defaultdict(int)                   # consecutive 'thin' results (word count varies,
                                                 # so tracked apart from the same-word wall rule)
    nopause = set()                              # domains we've stopped THIN-pausing (gave up
                                                 # re-soliciting a reload -> let thin URLs flow)
    gate = asyncio.Event(); gate.set()          # set = running; cleared = paused
    rlock = asyncio.Lock()
    stop, failed, done, okc = [False], [0], [0], [0]

    async def worker():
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
                rr = await sw.scrape_one(ctx, w, dom_sems[dom])      # fresh tab per URL
                if rr["status"] == "ok":
                    streak[dom] = thinrun[dom] = 0
                else:
                    # standing rule: an identical page repeating verbatim == bot wall.
                    if last.get(dom) == rr["n_words"]:
                        streak[dom] += 1
                    else:
                        streak[dom], last[dom] = 1, rr["n_words"]
                    # NEW: thin-in-a-row (under-render / metered soft-wall; word counts vary so
                    # the same-word rule misses it -- this is the NYT case David flagged).
                    thinrun[dom] = thinrun[dom] + 1 if rr["status"] == "thin" else 0
                    walled = streak[dom] >= args.wall_kill
                    thinned = (args.thin_kill and thinrun[dom] >= args.thin_kill
                               and dom not in nopause)
                    if (walled or thinned) and dom not in dead:
                        async with rlock:        # one re-solve at a time; everyone else pauses
                            if dom not in dead and not stop[0]:
                                gate.clear()
                                resolves[dom] += 1
                                tag = (f"WALL ({streak[dom]}x @ {rr['n_words']}w)" if walled
                                       else f"THIN ({thinrun[dom]} in a row)")
                                log(f"\n  ⏸  {tag} on {dom} -- PAUSED. Clear it on the article "
                                    f"in the window (up to {args.solve_wait}s)...")
                                # solve on the ACTUAL failing URL, not the homepage; a thin
                                # pause needs the FULL article back, a wall just needs unblocked
                                if await solve_domain(ctx, dom, args.solve_wait, log,
                                                      auto=args.auto_solve, url=link,
                                                      need_full=(thinned and not walled)):
                                    streak[dom] = thinrun[dom] = failed[0] = 0
                                    log(f"  ▶  {dom} cleared -- resuming\n")
                                    queue.put_nowait(r)      # re-capture the URL now it's clear
                                    if walled and resolves[dom] >= MAX_RESOLVES:
                                        dead.add(dom)        # clearance won't stick
                                        log(f"  {dom} re-walled {resolves[dom]}x -- skipping "
                                            f"its rest (clearance won't stick)")
                                    gate.set()
                                    queue.task_done()
                                    continue                 # don't persist the failed result
                                elif walled:                 # genuine bot wall -> skip domain
                                    dead.add(dom); failed[0] += 1
                                    log(f"  ✗  {dom} wouldn't clear -- skipping it "
                                        f"({failed[0]} in a row)")
                                    if failed[0] >= args.give_up:
                                        stop[0] = True
                                        log(f"\n  {failed[0]} walls in a row wouldn't clear "
                                            f"even with a hold -- the IP is flagged at the bot "
                                            f"vendor. Stopping (resumable: take a break or hop "
                                            f"VPN, then rerun).")
                                else:                        # thin timed out -- never kill the
                                    thinrun[dom] = 0         # domain (NYT); just move on, and
                                    if resolves[dom] >= MAX_RESOLVES:   # stop nagging if away
                                        nopause.add(dom)
                                        log(f"  …{dom} still thin after {resolves[dom]} pauses "
                                            f"-- will stop pausing it (its URLs flow on)")
                                    else:
                                        log(f"  …{dom} still thin -- moving on")
                                gate.set()
            ledger[rr["uuid"]] = rr              # persist immediately
            done[0] += 1; okc[0] += rr["status"] == "ok"
            if done[0] % 100 == 0:               # checkpoint so an interruption loses nothing
                sd.write_ledger(ledger)
                log(f"     ...{done[0]:,}/{len(work):,} | {okc[0]:,} ok | "
                    f"{len(dead)} walled-off")
            queue.task_done()

    n = min(args.concurrency, max(1, len(work)))
    await asyncio.gather(*[worker() for _ in range(n)])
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

    links = pd.read_csv(sd.SCRAPE_LIST, dtype=str,
                        usecols=["uuid", "link"]).set_index("uuid")["link"].to_dict()
    os.makedirs(sd.FULLTEXT_DIR, exist_ok=True)

    rec_ok, t0, dead_rounds = [0], time.time(), 0
    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(
            t2.PROFILE_DIR, channel="chrome", headless=False, no_viewport=True,
            args=["--mute-audio"])             # silence autoplay that slips the media block
        await ctx.route("**/*", sw.block_assets)
        if _install_enter_listener():
            log("  [tip] press Enter in this terminal to mark the domain in front as "
                "already-fine\n")
        try:
            for start in range(0, len(order), args.batch):
                batch = order[start:start + args.batch]
                rnd = start // args.batch + 1
                log(f"=== round {rnd}: seed {len(batch)} stations (press-and-hold each) ===")
                cleared = {}
                for dom in batch:
                    log(f"  • {dom}  ({len(by[dom])} URLs)")
                    if await solve_domain(ctx, dom, args.solve_wait, log, auto=args.auto_solve):
                        cleared[dom] = by[dom]
                        log(f"     ✓ {dom} accessible -- queued for drain")
                    else:
                        log(f"     ✗ {dom} blocked/timed out -- skipping")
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
                nok, stopped = await drain_interleaved(ctx, cleared, links, ledger, args, log)
                rec_ok[0] += nok
                log(f"  round {rnd}: {nok:,}/{ncle:,} ok | total recovered "
                    f"{rec_ok[0]:,} | {(time.time()-t0)/60:.0f} min\n")
                if stopped:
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
                    help="pause to re-solve a station if its wall re-appears K-in-a-row "
                         "(same word count = an identical bot-wall page)")
    ap.add_argument("--thin-kill", type=int, default=0,
                    help="OPT-IN (0 = off). Pause the whole run after K 'thin' results in a row "
                         "from one station and reopen the article so you can RELOAD it until it "
                         "renders full -- only useful for domains that genuinely UNDER-RENDER "
                         "(clearance-lapse thin that reload fixes, e.g. some TEGNA stations). "
                         "OFF by default because most 'thin' is genuinely short (video pages, "
                         "teasers, briefs) that no reload can fix -- pausing on those just "
                         "stalls the run. Never kills the domain (after MAX_RESOLVES vain pauses "
                         "it stops pausing that station and lets its thin flow).")
    ap.add_argument("--give-up", type=int, default=3,
                    help="stop after this many walls that won't clear / rounds that yield "
                         "nothing (the IP is flagged)")
    ap.add_argument("--auto-solve", action="store_true",
                    help="UNATTENDED: script the press-and-hold instead of waiting for you "
                         "(best-effort; HUMAN Security may defeat it -- circuit-breaker stops it).")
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
