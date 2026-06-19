#!/usr/bin/env python3
"""
scrape_watchdog.py -- a lightweight health poller for the Tier-2 browser swarm.

WHY: the async swarm (src/scrape_browser_async.py) runs UNATTENDED -- when a tab hits a bot
challenge it can't auto-clear (Bloomberg's PerimeterX press-and-hold, NYT DataDome, an
expired flagship session) it just records `blocked`/`thin` and moves on. For the commodity
long tail that's fine: an occasional block is acceptable loss. But for the logged-in
FLAGSHIPS a *streak* of thin/blocked means the wall went up and every article from that
outlet is being lost until someone clears it -- exactly the press-and-hold David had to do
by hand. This watchdog spots that and raises an alert; a human (or Claude on a /loop) then
decides whether to pause + solve.

It only READS the ledger -- never touches the swarm -- so it's safe to run alongside.

Signal (snapshot-diff): each poll it diffs data/processed/scrape_status.csv against the
previous poll to find newly-finished Tier-2 URLs, buckets them by outlet, and keeps a short
rolling window of recent outcomes per outlet. It escalates on:
  - FLAGSHIP_FAILING : a flagship's recent window is mostly non-ok (the solvable case).
  - STALLED          : the swarm process is alive but no new URLs finished this poll
                       (a modal challenge can wedge the whole tab pool).
  - SYSTEMIC         : a big slice of *all* recent completions failed (auth died / network).

Run it next to the swarm:
    python3 src/scrape_watchdog.py                 # poll every 120s, print + write state
    python3 src/scrape_watchdog.py --once          # single poll (the /loop tick uses this)
    python3 src/scrape_watchdog.py --interval 60   # tighter cadence

Outputs:
    outputs/logs/watchdog_state.json     -- {ts, level, stalled, alerts:[...], totals}
    outputs/logs/watchdog_snapshot.json  -- internal: seen uuids + per-outlet rolling window
"""
import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))
import scrape_driver as sd          # STATUS_CSV, load_ledger
import scrape_browser as t2         # FLAGSHIPS

STATE = "outputs/logs/watchdog_state.json"
SNAP = "outputs/logs/watchdog_snapshot.json"
WINDOW = 8                          # rolling outcomes kept per outlet
OK = "ok"

# thresholds. NOTE: the commodity Tier-2 bulk genuinely runs ~20% ok -- most residual
# commodity URLs are soft-paywall/consent TEASERS that no render setting can beat (proven by
# the diag_thin_render.py A/B: single-tab long-settle recovered only 7%). So SYSTEMIC is
# tuned to fire only on a real FLATLINE (auth/network death), not the normal 20%; the
# meaningful alarms are STALLED (pool wedged) and FLAGSHIP_FAILING (auth died on a flagship).
FLAG_MIN = 3                        # min recent flagship attempts before judging
FLAG_BAD_RATE = 0.34               # <= this ok-rate on a flagship window -> alert
SYS_MIN = 40                        # min new completions before a systemic verdict
SYS_BAD_RATE = 0.08                # <= this ok-rate across all new -> systemic FLATLINE alert
STALL_POLLS = 2                     # consecutive no-progress polls (while alive) -> stalled
DOMAIN_STREAK = 10                 # non-flagship outlet: this many recent, all non-ok -> warn


def swarm_alive():
    """True if an async-swarm process is running (so 'no progress' means stalled, not done)."""
    try:
        out = subprocess.run(["pgrep", "-f", "scrape_browser_async"],
                             capture_output=True, text=True)
        return bool(out.stdout.strip())
    except Exception:
        return False


def load_snapshot():
    if os.path.exists(SNAP):
        with open(SNAP) as f:
            return json.load(f)
    return {"seen": {}, "windows": {}, "stall_polls": 0}


def ok_rate(statuses):
    return sum(1 for s in statuses if s == OK) / len(statuses) if statuses else 1.0


def poll(snap, log):
    ledger = sd.load_ledger()
    tier2 = {u: r for u, r in ledger.items() if r.get("tier") == "2"}
    seen = snap["seen"]
    windows = snap["windows"]

    # newly-finished or status-changed Tier-2 records since the last poll
    new = [(u, r) for u, r in tier2.items() if seen.get(u) != r.get("status")]
    for u, r in new:
        seen[u] = r.get("status")
        d = r.get("domain", "?")
        w = windows.setdefault(d, [])
        w.append(r.get("status"))
        del w[:-WINDOW]                              # keep only the last WINDOW

    new_statuses = [r.get("status") for _, r in new]
    n_new, n_new_ok = len(new), sum(1 for s in new_statuses if s == OK)

    alive = swarm_alive()
    if alive and n_new == 0:
        snap["stall_polls"] = snap.get("stall_polls", 0) + 1
    else:
        snap["stall_polls"] = 0
    stalled = alive and snap["stall_polls"] >= STALL_POLLS

    alerts = []
    # flagship streaks -- the solvable case
    for d in t2.FLAGSHIPS:
        w = windows.get(d, [])
        if len(w) >= FLAG_MIN and ok_rate(w) <= FLAG_BAD_RATE:
            alerts.append({"kind": "flagship_failing", "domain": d, "severity": "alert",
                           "recent": w, "ok_rate": round(ok_rate(w), 2)})
    # systemic -- auth died / network down (judged only on a fresh batch)
    if n_new >= SYS_MIN and ok_rate(new_statuses) <= SYS_BAD_RATE:
        alerts.append({"kind": "systemic", "severity": "alert",
                       "n_new": n_new, "ok_rate": round(ok_rate(new_statuses), 2)})
    # non-flagship outlet stuck (lower severity -- commodity loss is usually acceptable)
    for d, w in windows.items():
        if d in t2.FLAGSHIPS:
            continue
        if len(w) >= DOMAIN_STREAK and all(s != OK for s in w[-DOMAIN_STREAK:]):
            alerts.append({"kind": "domain_failing", "domain": d, "severity": "warn",
                           "recent": w[-DOMAIN_STREAK:]})

    level = "ok"
    if any(a["severity"] == "alert" for a in alerts) or stalled:
        level = "ALERT"
    elif alerts:
        level = "warn"

    total = len(tier2)
    total_ok = sum(1 for r in tier2.values() if r.get("status") == OK)
    state = {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "level": level, "stalled": stalled, "swarm_alive": alive,
        "totals": {"tier2_done": total, "tier2_ok": total_ok,
                   "ok_rate": round(total_ok / total, 3) if total else None},
        "interval": {"new": n_new, "new_ok": n_new_ok},
        "alerts": alerts,
    }
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w") as f:
        json.dump(state, f, indent=2)
    with open(SNAP, "w") as f:
        json.dump(snap, f)

    # human-readable line
    tag = {"ok": "ok   ", "warn": "WARN ", "ALERT": "ALERT"}[level]
    log(f"[{state['ts']}] {tag} | tier2 {total:,} done, {total_ok:,} ok "
        f"({100*total_ok/total:.0f}%)" if total else
        f"[{state['ts']}] {tag} | tier2 not started yet")
    log(f"            this poll: +{n_new} done (+{n_new_ok} ok)"
        f"{'  | swarm: alive' if alive else '  | swarm: not running'}"
        f"{'  | STALLED' if stalled else ''}")
    flag_lines = [f"{d}:{''.join('o' if s==OK else '.' for s in windows.get(d, []))}"
                  for d in t2.FLAGSHIPS if windows.get(d)]
    if flag_lines:
        log("            flagships (o=ok .=fail): " + "  ".join(flag_lines))
    for a in alerts:
        log(f"            >>> {a['severity'].upper()} {a['kind']} "
            f"{a.get('domain','')} {a.get('recent', a.get('ok_rate',''))}")
    return state


def summary(log):
    """End-of-run picture: per-flagship Tier-2 tally + the exact mop-up command. This is the
    'how big is the attended pass' number for the skip-real-time-solving plan."""
    ledger = sd.load_ledger()
    tier2 = {u: r for u, r in ledger.items() if r.get("tier") == "2"}
    log("== TIER-2 SWARM SUMMARY ==")
    if not tier2:
        log("  no Tier-2 attempts in the ledger yet."); return
    tot_ok = sum(1 for r in tier2.values() if r.get("status") == "ok")
    log(f"  overall: {len(tier2):,} attempted, {tot_ok:,} ok ({100*tot_ok/len(tier2):.0f}%)")
    log("\n  flagships (the mop-up candidates):")
    need = []
    for d in t2.FLAGSHIPS:
        recs = [r for r in tier2.values() if r.get("domain") == d]
        if not recs:
            continue
        from collections import Counter
        c = Counter(r.get("status") for r in recs)
        blocked = len(recs) - c.get("ok", 0)
        if blocked:
            need.append(d)
        log(f"    {d:<22} {c.get('ok',0):>4} ok  {blocked:>4} to-retry  "
            f"({dict(c)})")
    if need:
        log("\n  MOP-UP (clear these by hand with --solve-wait):")
        log(f"    python3 src/scrape_driver.py --domains {','.join(need)} \\")
        log(f"                                 --retry-blocked --solve-wait 120")
    else:
        log("\n  no flagship walls to mop up -- nothing left to solve.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--interval", type=int, default=120, help="seconds between polls")
    ap.add_argument("--once", action="store_true", help="single poll then exit")
    ap.add_argument("--summary", action="store_true",
                    help="print the end-of-run flagship tally + mop-up command, then exit")
    ap.add_argument("--reset", action="store_true", help="wipe the snapshot and start fresh")
    args = ap.parse_args()
    if args.summary:
        summary(lambda m: print(m, flush=True))
        return
    if args.reset and os.path.exists(SNAP):
        os.remove(SNAP)

    def log(m):
        print(m, flush=True)

    snap = load_snapshot()
    if args.once:
        poll(snap, log)
        return
    log(f"watchdog: polling {sd.STATUS_CSV} every {args.interval}s (Ctrl-C to stop)")
    try:
        while True:
            poll(snap, log)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        log("watchdog stopped.")


if __name__ == "__main__":
    main()
