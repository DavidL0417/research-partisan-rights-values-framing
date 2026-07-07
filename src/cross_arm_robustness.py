"""cross_arm_robustness.py — is any cross-arm finding carried by a few high-volume outlets?

The outlet-clustered bootstrap in cross_arm_insights.py already widens CIs when a
pole leans on few outlets, but it does not answer the blunt question directly: if we
delete the single biggest masthead in each cell, does the effect survive? This script
does that, for every headline cross-arm finding, and reports three concentration
diagnostics per relevant cell:

  - top1 / top3 share : fraction of the cell's articles (or slice paragraphs) from the
                        1 / 3 largest outlets.
  - Kish n_eff        : effective number of outlet clusters, (Σn)² / Σn², so a cell with
                        200 outlets but two giants has a small n_eff.
  - leave-top-out     : the headline statistic recomputed after dropping the largest
                        outlet in each pole/cell (and, for the slice findings, the top 3).

A finding is "outlet-robust" if its sign and rough magnitude survive leave-top-out.

Full-corpus findings (security flip, autonomy convergence, immigration drift) read
data/processed/pvd_scores.csv; slice findings (coherence couplings, architecture
entropy) read the affected slice joined to outlet. Reuses the loaders in
cross_arm_insights.py so the samples are identical.

Writes outputs/reports/cross_arm_robustness.txt.

Usage:  python src/cross_arm_robustness.py
"""
from __future__ import annotations

import math
import pathlib
import sys
from collections import Counter, defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402
from cross_arm_insights import load_pvd, load_affected, ISSUES, ISSUE_SHORT, COHERENCE  # noqa: E402

OUT = config.OUTPUTS_REPORTS / "cross_arm_robustness.txt"


def kish(counts):
    s = sum(counts)
    return (s * s) / sum(c * c for c in counts) if counts else float("nan")


def conc(rows_by_outlet):
    """rows_by_outlet: {outlet: n}. Returns (n_outlets, top1_share, top3_share, n_eff)."""
    n = sum(rows_by_outlet.values())
    if not n:
        return 0, float("nan"), float("nan"), float("nan")
    top = sorted(rows_by_outlet.values(), reverse=True)
    return len(rows_by_outlet), top[0] / n, sum(top[:3]) / n, kish(list(rows_by_outlet.values()))


def mean_drop_top(obs, k=1):
    """obs: list of (outlet, value). Mean of value overall and after dropping the top-k outlets."""
    by = defaultdict(list)
    for o, v in obs:
        by[o].append(v)
    full = [v for vs in by.values() for v in vs]
    top = [o for o, _ in Counter({o: len(vs) for o, vs in by.items()}).most_common(k)]
    kept = [v for o, vs in by.items() if o not in top for v in vs]
    m = (sum(full) / len(full)) if full else float("nan")
    md = (sum(kept) / len(kept)) if kept else float("nan")
    return 1000 * m, 1000 * md, top


def entropy(parties):
    c = Counter(parties)
    n = sum(c.values())
    return -sum((k / n) * math.log2(k / n) for k in c.values()) if n else float("nan")


def main():
    P = []
    P.append("CROSS-ARM ROBUSTNESS — is any finding carried by a few high-volume outlets?")
    P.append("Leave-top-out = recompute the headline stat after dropping the largest outlet in each "
             "pole/cell. Concentration: top1/top3 outlet share + Kish effective #clusters.\n")

    pvd = load_pvd()
    full = [p for p in pvd.values() if p["issue"] in ISSUES]

    # ---------- A. FULL-CORPUS FINDINGS ----------
    P.append("=" * 96)
    P.append("A. FULL-CORPUS FINDINGS (values corpus; hundreds of outlets per cell)")
    P.append("=" * 96)

    # A1 security flip: L-R security per issue, drop top outlet in EACH pole
    P.append("\n[A1] SECURITY FLIP — L-R security by issue (x1000); leave-top-out per pole")
    P.append(f"  {'issue':14}{'L-R full':>10}{'L-R -top':>10}   {'concentration (top1 | Kish n_eff), L / R'}")
    for iss in ISSUES:
        res = {}
        cinfo = {}
        for pole in ("L", "R"):
            obs = [(p["outlet"], p["vals"]["security"]) for p in full
                   if p["issue"] == iss and p["pole"] == pole]
            by = Counter(o for o, _ in obs)
            res[pole] = mean_drop_top(obs, 1)
            cinfo[pole] = conc(by)
        lr_full = res["L"][0] - res["R"][0]
        lr_drop = res["L"][1] - res["R"][1]
        c = cinfo
        P.append(f"  {ISSUE_SHORT[iss]:14}{lr_full:>+10.2f}{lr_drop:>+10.2f}   "
                 f"L {c['L'][1]:.0%}|{c['L'][3]:.0f}  R {c['R'][1]:.0%}|{c['R'][3]:.0f}")

    # A2 autonomy: poles(L+R) - center(LB) self_direction per issue, drop top in poles and center
    P.append("\n[A2] AUTONOMY — self_direction poles-minus-center by issue (x1000); leave-top-out")
    P.append(f"  {'issue':14}{'diff full':>11}{'diff -top':>11}   concentration (top1|Kish), poles / center")
    for iss in ISSUES:
        poles = [(p["outlet"], p["vals"]["self_direction"]) for p in full
                 if p["issue"] == iss and p["pole"] in ("L", "R")]
        center = [(p["outlet"], p["vals"]["self_direction"]) for p in full
                  if p["issue"] == iss and p["pole"] == "C"]
        mp = mean_drop_top(poles, 1)
        mc = mean_drop_top(center, 1)
        cp, cc = conc(Counter(o for o, _ in poles)), conc(Counter(o for o, _ in center))
        P.append(f"  {ISSUE_SHORT[iss]:14}{mp[0]-mc[0]:>+11.2f}{mp[1]-mc[1]:>+11.2f}   "
                 f"poles {cp[1]:.0%}|{cp[3]:.0f}  center {cc[1]:.0%}|{cc[3]:.0f}")

    # A3 drift: immigration power & benevolence, 2025-2023 per pole, drop top in each year-cell
    P.append("\n[A3] IMMIGRATION DRIFT — 2025 minus 2023 (x1000); leave-top-out per year-cell")
    P.append(f"  {'value/pole':16}{'Δ full':>9}{'Δ -top':>9}   concentration (top1|Kish), 2023 / 2025")
    for val in ("power", "benevolence"):
        for pole in ("L", "R"):
            o23 = [(p["outlet"], p["vals"][val]) for p in full
                   if p["issue"] == "immigration" and p["pole"] == pole and p["year"] == "2023"]
            o25 = [(p["outlet"], p["vals"][val]) for p in full
                   if p["issue"] == "immigration" and p["pole"] == pole and p["year"] == "2025"]
            m23, m25 = mean_drop_top(o23, 1), mean_drop_top(o25, 1)
            c23, c25 = conc(Counter(o for o, _ in o23)), conc(Counter(o for o, _ in o25))
            P.append(f"  {val[:11]+'/'+pole:16}{m25[0]-m23[0]:>+9.2f}{m25[1]-m23[1]:>+9.2f}   "
                     f"'23 {c23[1]:.0%}|{c23[3]:.0f}  '25 {c25[1]:.0%}|{c25[3]:.0f}")

    # ---------- B. SLICE FINDINGS (fewer outlets — higher risk) ----------
    P.append("\n" + "=" * 96)
    P.append("B. SLICE FINDINGS (6,345 rights-positive paragraphs; the rights arm already saw lifenews "
             "dominate the pro-life cell)")
    P.append("=" * 96)
    aff = load_affected()
    joined = [{"party": a["party"], "issue": a["issue"], "pole": a["pole"],
               "outlet": pvd[a["uuid"]]["outlet"], "vals": pvd[a["uuid"]]["vals"]}
              for a in aff if a["uuid"] in pvd]

    # B1 coherence couplings: in-group value mean, drop top-3 outlets among the in-group
    P.append("\n[B1] COHERENCE couplings — in-group value mean (x1000); leave-top-3-out")
    P.append(f"  {'coupling':40}{'in full':>9}{'in -top3':>10}   in-group concentration (top1|top3|Kish)")
    for party, value, label in COHERENCE:
        obs = [(r["outlet"], r["vals"][value]) for r in joined if r["party"] == party]
        m = mean_drop_top(obs, 3)
        c = conc(Counter(o for o, _ in obs))
        P.append(f"  {label:40}{m[0]:>+9.2f}{m[1]:>+10.2f}   {c[1]:.0%}|{c[2]:.0%}|{c[3]:.0f}")

    # B2 architecture entropy: ΔH per issue, drop top outlet in each pole
    P.append("\n[B2] ARCHITECTURE — protagonist entropy ΔH=H(L)-H(R) by issue (bits); leave-top-out per pole")
    P.append(f"  {'issue':14}{'ΔH full':>9}{'ΔH -top':>9}   concentration (top1|Kish), L / R")
    for iss in ISSUES:
        cell = {pole: [r for r in joined if r["issue"] == iss and r["pole"] == pole]
                for pole in ("left", "right")}
        # full ΔH
        HL = entropy([r["party"] for r in cell["left"]])
        HR = entropy([r["party"] for r in cell["right"]])
        # drop top outlet per pole
        def drop_top(rs):
            top = Counter(r["outlet"] for r in rs).most_common(1)[0][0]
            return [r for r in rs if r["outlet"] != top]
        HLd = entropy([r["party"] for r in drop_top(cell["left"])])
        HRd = entropy([r["party"] for r in drop_top(cell["right"])])
        cL = conc(Counter(r["outlet"] for r in cell["left"]))
        cR = conc(Counter(r["outlet"] for r in cell["right"]))
        P.append(f"  {ISSUE_SHORT[iss]:14}{HL-HR:>+9.3f}{HLd-HRd:>+9.3f}   "
                 f"L {cL[1]:.0%}|{cL[3]:.0f}  R {cR[1]:.0%}|{cR[3]:.0f}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(P) + "\n")
    print("\n".join(P))
    print(f"\n[robustness] wrote {OUT.relative_to(config.REPO_ROOT)}")


if __name__ == "__main__":
    main()
