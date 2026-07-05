"""
rights_slice_cluster_check.py — outlet-clustering robustness for the slice findings.

Answers "is 6,000 enough, and is it too concentrated?" with numbers (paper §6
preamble + §8; conversation 2026-07-04). Three checks:

  1. Composition: paragraphs per article (1 by design), outlets overall and per
     issue x pole cell, top-outlet concentration.
  2. Outlet-clustered bootstrap of the reproductive scissors: resample OUTLETS
     (not paragraphs) with replacement within each pole, 4,000 reps ->
     clustered 95% CI + bootstrap z for the privacy_autonomy and right_to_life
     L-R gaps.
  3. Leave-one-out: drop the largest outlet from each reproductive pole cell
     and recompute the shares.

Usage:
    python src/rights_slice_cluster_check.py
"""
from __future__ import annotations

import csv
import json
import pathlib
import random
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

SLICE_DIR = config.REPO_ROOT / "data" / "processed" / "rights_slice"
SCORES = config.REPO_ROOT / "data" / "processed" / "pvd_scores.csv"


def main(reps: int = 4000, seed: int = 7):
    spec = json.loads((SLICE_DIR / "instances.json").read_text())["instances"]
    res = {r["n"]: r for r in json.loads((SLICE_DIR / "llm_gpt-5-nano_pv05.json").read_text())["results"]}
    outlet = {}
    with open(SCORES) as f:
        for r in csv.DictReader(f):
            outlet[r["uuid"]] = r["outlet"]

    # 1. composition
    uuids = [x["uuid"] for x in spec]
    print(f"[cluster] paragraphs={len(spec)}  unique articles={len(set(uuids))}  "
          f"unique outlets={len({outlet[u] for u in uuids})}")
    print(f"[cluster] {'cell':28}{'outlets':>8}{'top-outlet share':>18}{'top-5 share':>12}")
    for issue in config.ISSUES:
        for pole in ("left", "right"):
            cell = [outlet[x["uuid"]] for x in spec if x["issue"] == issue and x["pole"] == pole]
            c = Counter(cell)
            t1, t5 = c.most_common(1)[0], sum(n for _, n in c.most_common(5))
            print(f"[cluster] {issue[:20] + '/' + pole:28}{len(c):>8}"
                  f"{t1[1] / len(cell):>13.1%} ({t1[0][:14]}){t5 / len(cell):>11.1%}")

    # repro rows with outlet + family flags
    rows = []
    for j, x in enumerate(spec, 1):
        if x["issue"] != "reproductive_rights":
            continue
        r = res[j]
        fams = set() if r.get("rights_negative") else set(r.get("families") or {})
        rows.append({"pole": x["pole"], "outlet": outlet[x["uuid"]],
                     "pa": "privacy_autonomy" in fams, "rtl": "right_to_life" in fams})

    def share(rs, key):
        return sum(r[key] for r in rs) / len(rs) if rs else 0.0

    # 2. outlet-clustered bootstrap
    rnd = random.Random(seed)
    by_pole = {}
    for pole in ("left", "right"):
        d = defaultdict(list)
        for r in rows:
            if r["pole"] == pole:
                d[r["outlet"]].append(r)
        by_pole[pole] = list(d.values())
    print(f"\n[cluster] outlet-clustered bootstrap, reproductive scissors ({reps} reps, seed {seed}):")
    for fam, name in (("pa", "privacy_autonomy"), ("rtl", "right_to_life")):
        obs = (share([r for r in rows if r["pole"] == "left"], fam)
               - share([r for r in rows if r["pole"] == "right"], fam))
        diffs = []
        for _ in range(reps):
            s = {}
            for pole in ("left", "right"):
                cl = by_pole[pole]
                flat = [r for _ in cl for r in rnd.choice(cl)]
                s[pole] = share(flat, fam)
            diffs.append(s["left"] - s["right"])
        diffs.sort()
        lo, hi = diffs[int(0.025 * reps)], diffs[int(0.975 * reps)]
        z = obs / statistics.stdev(diffs)
        print(f"[cluster]   {name:18} L-R gap {obs:+.1%}   clustered 95% CI [{lo:+.1%}, {hi:+.1%}]   z={z:.1f}")

    # 3. leave-one-out on the largest outlet per pole
    print("\n[cluster] leave-one-out (drop the largest outlet from each repro pole):")
    for pole in ("left", "right"):
        cell = [r for r in rows if r["pole"] == pole]
        top = Counter(r["outlet"] for r in cell).most_common(1)[0][0]
        kept = [r for r in cell if r["outlet"] != top]
        print(f"[cluster]   {pole:5} minus {top:16}: pa {share(cell, 'pa'):.1%} -> {share(kept, 'pa'):.1%}   "
              f"rtl {share(cell, 'rtl'):.1%} -> {share(kept, 'rtl'):.1%}   (n {len(cell)} -> {len(kept)})")


if __name__ == "__main__":
    main()
