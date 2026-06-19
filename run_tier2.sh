#!/usr/bin/env bash
#
# Tier-2 browser-swarm launcher (the all-local full-text fallback run).
#
#   ./run_tier2.sh                 # full residual swarm, all defaults
#   ./run_tier2.sh --concurrency 50 --sample-per-bin 4   # any extra args pass through
#
# Why a wrapper instead of calling python directly:
#   - cd to the project root FIRST: the scraper resolves data/processed/{scrape_status.csv,
#     fulltext,browser_profile} and the scrape list RELATIVE to cwd. The logged-in auth
#     profile lives under data/processed.nosync/ (iCloud-excluded); running from anywhere
#     else makes the profile invisible -> flagships come back thin. This guarantees cwd.
#   - caffeinate: a headed Chrome swarm over ~60k URLs runs a few hours; keep the Mac awake.
#   - tee: mirror progress to a timestamped log so retention can be reviewed afterwards.
#   - pre-flight cookie guard: abort loudly if the auth profile is missing rather than
#     silently scraping every paywalled flagship as a thin snippet.
#
# NYT is excluded by default (it needs babysat DataDome solves). After this finishes, run it
# in its own attended session:  python3 src/scrape_driver.py --domains nytimes.com --solve-wait 120
#
set -euo pipefail
cd "$(dirname "$0")"

PROFILE="data/processed/browser_profile/Default/Cookies"
if [[ ! -f "$PROFILE" ]]; then
  echo "ABORT: no auth cookies at $PROFILE" >&2
  echo "       Log in first:  python3 src/scrape_browser.py --login" >&2
  exit 1
fi

mkdir -p outputs/logs
STAMP="$(date +%Y%m%d_%H%M%S)"
LOG="outputs/logs/tier2_${STAMP}.log"
WLOG="outputs/logs/watchdog_${STAMP}.log"

# Background health watchdog: reads the ledger every 2 min; flags a SYSTEMIC/STALLED failure
# (auth died / network down / tab pool wedged) so a wasted overnight run is distinguishable
# from "just a few walls". Killed when the swarm exits.
python3 src/scrape_watchdog.py --reset --interval 120 > "$WLOG" 2>&1 &
WATCHDOG_PID=$!
trap 'kill "$WATCHDOG_PID" 2>/dev/null || true' EXIT

echo "Tier-2 swarm  |  cwd=$(pwd)"
echo "auth profile  |  cookies present ($(du -sh data/processed/browser_profile | cut -f1))"
echo "swarm log     |  $LOG"
echo "watchdog log  |  $WLOG   (tail -f to watch health live)"
echo "----------------------------------------------------------------------"
caffeinate -s python3 src/scrape_browser_async.py "$@" 2>&1 | tee "$LOG"

# Morning picture: per-flagship tally + the exact mop-up command for the walls it skipped.
echo "----------------------------------------------------------------------"
python3 src/scrape_watchdog.py --summary 2>&1 | tee -a "$LOG"
