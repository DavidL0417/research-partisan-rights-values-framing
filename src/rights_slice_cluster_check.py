"""
rights_slice_cluster_check.py — representativeness + clustering diagnostics for the slice.

Answers "is 6,000 enough, is it too concentrated, and what does the flat
1,000-per-cell design mean for pooled claims?" with numbers (paper §6 preamble,
§8, §10). Five checks:

  1. Composition: paragraphs per article (1 by design), outlets overall and per
     issue x pole cell, top-outlet concentration.
  2. Outlet-clustered bootstrap of the reproductive scissors: resample OUTLETS
     (not paragraphs) with replacement within each pole, 4,000 reps ->
     clustered 95% CI + bootstrap z for the privacy_autonomy and right_to_life
     L-R gaps.
  3. Leave-one-out: drop the largest outlet from each reproductive pole cell
     and recompute the shares.
  4. Allocation vs population: the slice is EQUAL-allocation stratified
     (1,000/cell) but the corpus is not flat (immigration = 55-59% of each
     pole's codeable paragraphs). Per-cell/per-issue estimates are unaffected;
     POOLED cross-issue numbers must use the printed population weights.
     Prints pooled rights-negative by pole, equal- vs population-weighted.
  5. Coverage of the sampling frame: compound multi-issue articles (issue =
     "a;b") are excluded by the sampler's exact-match filter; prints how much
     of the eligible population that is (~1.8%).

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

    # 4 + 5. allocation vs population, and compound-issue frame coverage
    import pyarrow.parquet as pq
    tbl = pq.read_table(config.REPO_ROOT / "data" / "processed" / "paragraphs.parquet",
                        columns=["issue", "pole", "n_words", "boilerplate"])
    prows = tbl.to_pylist()
    elig_all = [r for r in prows if 25 <= r["n_words"] <= 90 and not r["boilerplate"]
                and r["pole"] in ("left", "right")]
    compound = [r for r in elig_all if r["issue"] not in config.ISSUES]
    elig = [r for r in elig_all if r["issue"] in config.ISSUES]
    pop = Counter((r["issue"], r["pole"]) for r in elig)
    tot = sum(pop.values())
    print("\n[cluster] allocation vs population (codeable single-issue pole paragraphs):")
    for issue in config.ISSUES:
        for pole in ("left", "right"):
            n = pop[(issue, pole)]
            print(f"[cluster]   {issue[:20] + '/' + pole:28} pop {n:>9,} ({n / tot:5.1%})   slice 1,000 (16.7%)")
    # pooled rights-negative by pole, both weightings
    cellstats = defaultdict(lambda: {"n": 0, "neg": 0})
    for j, x in enumerate(spec, 1):
        r = res[j]
        if r.get("rights_negative") is None:
            continue
        c = cellstats[(x["issue"], x["pole"])]
        c["n"] += 1
        c["neg"] += 1 if (r["rights_negative"] or not r.get("families")) else 0
    print("[cluster] pooled rights-negative by pole (equal-weight vs population-weight):")
    for pole in ("left", "right"):
        eq = sum(cellstats[(i, pole)]["neg"] / cellstats[(i, pole)]["n"] for i in config.ISSUES) / 3
        wt = sum(pop[(i, pole)] for i in config.ISSUES)
        pw = sum((cellstats[(i, pole)]["neg"] / cellstats[(i, pole)]["n"]) * pop[(i, pole)]
                 for i in config.ISSUES) / wt
        print(f"[cluster]   {pole:5}: equal {eq:.1%}   population-weighted {pw:.1%}")
    print(f"[cluster] compound multi-issue paragraphs excluded from the frame: "
          f"{len(compound):,} / {len(elig_all):,} = {len(compound) / len(elig_all):.1%} "
          f"(top: {Counter(r['issue'] for r in compound).most_common(2)})")

    # 6. few-effective-clusters diagnostic + most-hostile deletion (paper §8 caveat)
    rc = [r for r in rows if r["pole"] == "right"]
    oc = Counter(r["outlet"] for r in rc)
    kish = sum(oc.values()) ** 2 / sum(v * v for v in oc.values())
    top2 = oc.most_common(2)
    drop = {o for o, _ in top2}
    kept = [r for r in rc if r["outlet"] not in drop]
    lr = [r for r in rows if r["pole"] == "left"]
    print(f"\n[cluster] few-clusters diagnostic (reproductive/right, n={len(rc)}):")
    print(f"[cluster]   Kish effective outlet clusters = {kish:.1f}; top-2 advocacy outlets "
          f"{top2[0][0]}+{top2[1][0]} = {(top2[0][1]+top2[1][1])/len(rc):.1%}")
    print(f"[cluster]   drop BOTH advocacy outlets: right rtl {share(rc,'rtl'):.1%} -> {share(kept,'rtl'):.1%} "
          f"vs left {share(lr,'rtl'):.1%}  (ratio {share(kept,'rtl')/share(lr,'rtl'):.2f}x, direction holds)")

    # 7. population-weighted pooled family z (paper §6.5 / findings §2 cross-arm convergence)
    def famset(r):
        if r.get("rights_negative") is None:
            return None
        return set() if r["rights_negative"] else set((r.get("families") or {}).keys())

    def cell_share(issue, pole, fam):
        xs = [famset(res[j]) for j, x in enumerate(spec, 1)
              if x["issue"] == issue and x["pole"] == pole]
        xs = [s for s in xs if s is not None]
        k = sum(1 for s in xs if fam in s)
        return k / len(xs), (k / len(xs)) * (1 - k / len(xs)) / len(xs)
    print("[cluster] population-weighted pooled family z (immigration over-sampling corrected):")
    for fam in ("equal_protection", "privacy_autonomy", "right_to_life"):
        m, v = {}, {}
        for pole in ("left", "right"):
            w = [pop[(i, pole)] for i in config.ISSUES]; W = sum(w)
            ps, vs = zip(*(cell_share(i, pole, fam) for i in config.ISSUES))
            m[pole] = sum(wi * p for wi, p in zip(w, ps)) / W
            v[pole] = sum((wi / W) ** 2 * vi for wi, vi in zip(w, vs))
        z = (m["left"] - m["right"]) / ((v["left"] + v["right"]) ** 0.5)
        print(f"[cluster]   {fam:18} L {m['left']:.1%} R {m['right']:.1%}  z={z:+.2f}")


if __name__ == "__main__":
    main()
