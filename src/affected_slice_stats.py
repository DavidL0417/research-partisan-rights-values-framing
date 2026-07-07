"""affected_slice_stats.py — committed reproducer for the affected-party arm's headline stats.

Regenerates every number the paper / preliminary-findings §5-6 report, which were previously
computed by one-off code with no committed script (unlike the rights arm's
``rights_slice_cluster_check.py`` or the values arm's ``pvd_inference.py``). It reads the
Stage-2 slice (``data/processed/affected_slice/``) and reports:

  1. Composition — rights-positive paragraphs and distinct outlets per issue x pole cell.
  2. Headline partisan gaps — for each (issue, party) in Section 5, the left and right shares,
     the two-proportion raw z, and an OUTLET-CLUSTERED bootstrap z + 95% CI that resamples whole
     outlets within pole (same method as rights_slice_cluster_check.py; the clustered number is
     the one the paper leans on). This is what backs §5.1-5.3 and the §6 robustness claim.
  3. The unborn hard-right cliff by MBFC bin (§5.1).
  4. The rights-family x party matrix (§5.4 / affected_matrix.svg), reported BOTH as the figure
     draws it (raw pooled across cells) AND population-weighted by inverse sampling probability.
     The two agree within ~4pp and no family's top party flips — this documents that the raw
     pooling, though it violates the general "don't pool across unequal cells" rule, does not
     distort the family-conditional composition (each family is issue-concentrated).

Outlet and MBFC bin are joined from ``paragraphs.parquet`` by (uuid, para_idx); the slice
instances carry neither. All figures are SALIENCE of the affected party, not sympathy.

Usage:
    python src/affected_slice_stats.py [--reps 3000] [--seed 12345]
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

SLICE_DIR = config.REPO_ROOT / "data" / "processed" / "affected_slice"
PARQUET = config.REPO_ROOT / "data" / "processed" / "paragraphs.parquet"

# The four headline gaps (§5.1-5.2) plus the two immigration contrasts reported as null (§5.3).
GAPS = [("reproductive_rights", "status_based", "women"),
        ("reproductive_rights", "unborn", "the unborn"),
        ("lgbtq", "characteristics_not_tolerated", "LGBTQ people"),
        ("lgbtq", "status_based", "status groups"),
        ("immigration", "vulnerable_situations", "migrants / detainees"),
        ("immigration", "public_state", "the public / the state")]
FAMS = ["privacy_autonomy", "equal_protection", "right_to_life", "justice",
        "empowerment", "physical_integrity", "worker", "other"]


def load_rows():
    """Slice rows joined to outlet + MBFC bin. One paragraph per article (uuid unique)."""
    import pyarrow.parquet as pq
    from rights_slice_data import load_slice

    inst = {(x["uuid"], x["para_idx"]): x
            for x in json.loads((SLICE_DIR / "instances.json").read_text())["instances"]}
    res = json.loads((SLICE_DIR / "llm_gpt-5-mini_apv03.json").read_text())["results"]
    need = set(inst)
    meta = {(r["uuid"], r["para_idx"]): r
            for r in pq.read_table(PARQUET, columns=["uuid", "para_idx", "outlet", "mbfc_bin"]).to_pylist()
            if (r["uuid"], r["para_idx"]) in need}
    rows = []
    for r in res:
        k = (r["uuid"], r["para_idx"])
        m, md = inst[k], meta.get(k, {})
        rows.append({"issue": r["issue"], "pole": m["pole"], "party": r["party"],
                     "stage1": list(m["stage1"].keys()),
                     "outlet": md.get("outlet"), "bin": md.get("mbfc_bin")})

    # per-cell size of the FULL pooled slice (pre rights-filter) -> inverse-probability weights
    n_slice = Counter((d["issue"], d["pole"]) for d in load_slice())
    pop = Counter((r["issue"], r["pole"]) for r in
                  pq.read_table(PARQUET, columns=["issue", "pole", "n_words", "boilerplate"]).to_pylist()
                  if 25 <= r["n_words"] <= 90 and not r["boilerplate"]
                  and r["pole"] in ("left", "right") and r["issue"] in config.ISSUES)
    w_cell = {c: pop[c] / n_slice[c] for c in n_slice if c in pop}
    return rows, w_cell


def cell(rows, issue, pole):
    return [r for r in rows if r["issue"] == issue and r["pole"] == pole]


def two_prop_z(kl, nl, kr, nr):
    pl, pr = kl / nl, kr / nr
    p = (kl + kr) / (nl + nr)
    se = math.sqrt(p * (1 - p) * (1 / nl + 1 / nr))
    return pl, pr, (pl - pr) / se if se else float("nan")


def clustered_gap(rows, issue, party, reps, rnd):
    """Outlet-clustered bootstrap of the left-right share gap (resample whole outlets in pole)."""
    by_pole = {}
    for pole in ("left", "right"):
        d = defaultdict(list)
        for r in cell(rows, issue, pole):
            if r["outlet"]:
                d[r["outlet"]].append(1 if r["party"] == party else 0)
        by_pole[pole] = list(d.values())

    def share(flat):
        return sum(flat) / len(flat) if flat else 0.0

    obs = (share([v for o in by_pole["left"] for v in o])
           - share([v for o in by_pole["right"] for v in o]))
    diffs = []
    for _ in range(reps):
        s = {}
        for pole in ("left", "right"):
            cl = by_pole[pole]
            flat = [v for _ in cl for v in rnd.choice(cl)]
            s[pole] = share(flat)
        diffs.append(s["left"] - s["right"])
    diffs.sort()
    lo, hi = diffs[int(0.025 * reps)], diffs[int(0.975 * reps)]
    return obs, obs / statistics.stdev(diffs), lo, hi


def main(reps=3000, seed=12345):
    rows, w_cell = load_rows()
    rnd = random.Random(seed)
    print(f"[affected-stats] {len(rows):,} rights-positive paragraphs; "
          f"outlet-clustered bootstrap = {reps} reps, seed {seed}\n")

    print(f"[affected-stats] {'cell':28}{'n':>6}{'outlets':>9}")
    for issue in config.ISSUES:
        for pole in ("left", "right"):
            c = cell(rows, issue, pole)
            print(f"[affected-stats] {issue[:20] + '/' + pole:28}{len(c):>6}"
                  f"{len({r['outlet'] for r in c}):>9}")

    print("\n[affected-stats] headline party-share gaps (share of a cell's rights-positive paragraphs):")
    print(f"[affected-stats] {'issue / party':40}{'L':>7}{'R':>7}{'raw z':>8}{'clustered z':>13}   95% CI (pp)")
    for issue, party, nice in GAPS:
        cl, cr = cell(rows, issue, "left"), cell(rows, issue, "right")
        kl = sum(1 for r in cl if r["party"] == party)
        kr = sum(1 for r in cr if r["party"] == party)
        pl, pr, rz = two_prop_z(kl, len(cl), kr, len(cr))
        obs, cz, lo, hi = clustered_gap(rows, issue, party, reps, rnd)
        print(f"[affected-stats] {issue.split('_')[0][:12] + ' / ' + nice:40}"
              f"{pl:>6.1%}{pr:>6.1%}{rz:>+8.1f}{cz:>+13.1f}   [{lo:+.1%}, {hi:+.1%}]")

    print("\n[affected-stats] unborn hard-right cliff by MBFC bin (reproductive):")
    binrows = defaultdict(list)
    for r in cell(rows, "reproductive_rights", "left") + cell(rows, "reproductive_rights", "right"):
        if r["bin"]:
            binrows[r["bin"]].append(1 if r["party"] == "unborn" else 0)
    order = [b for b in config.IDEOLOGY_BINS if b in binrows]
    print("[affected-stats]   " + "   ".join(
        f"{b}:{sum(binrows[b]) / len(binrows[b]):.0%} (n={len(binrows[b])})" for b in order))

    print("\n[affected-stats] rights-family x party matrix — raw pooled (figure) vs population-weighted:")
    print(f"[affected-stats] {'family':20}{'n':>6}   raw top / pop-weighted top (Δ on the raw top party)")
    for fam in FAMS:
        sub = [r for r in rows if fam in r["stage1"]]
        if len(sub) < 40:
            continue
        raw = Counter(r["party"] for r in sub)
        top, ktop = raw.most_common(1)[0]
        raw_sh = ktop / len(sub)
        wsum, tot = defaultdict(float), 0.0
        for r in sub:
            w = w_cell.get((r["issue"], r["pole"]), 0.0)
            wsum[r["party"]] += w
            tot += w
        wshare = {p: v / tot for p, v in wsum.items()}
        wtop = max(wshare, key=wshare.get)
        flip = "" if wtop == top else f"  [top flips -> {wtop} {wshare[wtop]:.0%}]"
        print(f"[affected-stats] {fam:20}{len(sub):>6}   {top} {raw_sh:.0%} / "
              f"pop {wshare[top]:.0%}  (Δ {abs(raw_sh - wshare[top]) * 100:+.0f}pp){flip}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=12345)
    a = ap.parse_args()
    main(a.reps, a.seed)
