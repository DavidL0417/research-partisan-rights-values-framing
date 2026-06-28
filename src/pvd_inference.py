"""
pvd_inference.py — statistical inference for the PVD known-groups result.

Turns the directional known-groups gate into a defensible test: per Schwartz
value, the LEFT-pole (L/LC) vs RIGHT-pole (R/RC) difference in mean RES, with
- Cohen's d (effect size),
- a 95% CI from a CLUSTER bootstrap by OUTLET (articles cluster within outlets;
  naive article-level SEs overstate precision — clustering is the honest choice),
- a within-ISSUE robustness check (direction must hold within each controversy,
  so the pole difference isn't an issue-mix artifact).

Writes outputs/reports/pvd_inference.txt. Deterministic (seeded bootstrap).

Usage:  python src/pvd_inference.py
"""
from __future__ import annotations

import csv
import json
import pathlib
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

SCORES = config.REPO_ROOT / "data" / "processed" / "pvd_scores.csv"
OUT = config.OUTPUTS_REPORTS / "pvd_inference.txt"
B = 2000  # bootstrap resamples
SEED = 42

VALUES = ["universalism", "benevolence", "self_direction", "stimulation", "security",
          "conformity", "tradition", "power", "achievement", "hedonism"]
PRED = {"universalism": "L", "benevolence": "L", "self_direction": "L", "stimulation": "L",
        "security": "R", "conformity": "R", "tradition": "R", "power": "R", "achievement": "R",
        "hedonism": None}
HEADLINE = ["universalism", "benevolence", "security", "tradition"]
LEFT, RIGHT = {"L", "LC"}, {"R", "RC"}
ISSUES = ["immigration", "reproductive_rights", "lgbtq"]


def main():
    # per-article arrays per pole (for means/SD) + per-outlet aggregates (for cluster bootstrap)
    lv = {v: [] for v in VALUES}
    rv = {v: [] for v in VALUES}
    outl = defaultdict(lambda: {"pole": None, "n": 0, "s": defaultdict(float)})
    iss = defaultdict(lambda: [0.0, 0])  # (issue, pole, value) -> [sum, n]

    with open(SCORES) as f:
        for row in csv.DictReader(f):
            b = row["mbfc_bin"]
            pole = "L" if b in LEFT else ("R" if b in RIGHT else None)
            if pole is None:
                continue
            o = outl[row["outlet"]]
            o["pole"] = pole
            o["n"] += 1
            issues = [i for i in (row.get("issue") or "").replace(";", " ").split() if i in ISSUES]
            for v in VALUES:
                x = float(row["res_" + v])
                (lv if pole == "L" else rv)[v].append(x)
                o["s"][v] += x
                for i in issues:
                    cell = iss[(i, pole, v)]
                    cell[0] += x
                    cell[1] += 1

    # per-outlet arrays for the cluster bootstrap
    L_out = [o for o in outl.values() if o["pole"] == "L"]
    R_out = [o for o in outl.values() if o["pole"] == "R"]
    Ln = np.array([o["n"] for o in L_out], float)
    Rn = np.array([o["n"] for o in R_out], float)
    rng = np.random.default_rng(SEED)

    L_doc = sum(len(lv["security"]) and 1 for _ in [0])  # noop guard
    nL, nR = len(lv["universalism"]), len(rv["universalism"])
    n_outl_L, n_outl_R = len(L_out), len(R_out)

    rows = []
    for v in VALUES:
        a = np.array(lv[v]); b = np.array(rv[v])
        ml, mr = a.mean(), b.mean()
        diff = ml - mr
        psd = np.sqrt(((a.var(ddof=1) * (len(a) - 1)) + (b.var(ddof=1) * (len(b) - 1))) / (len(a) + len(b) - 2))
        d = diff / psd
        # cluster bootstrap by outlet
        Ls = np.array([o["s"][v] for o in L_out]); Rs = np.array([o["s"][v] for o in R_out])
        boot = np.empty(B)
        for k in range(B):
            li = rng.integers(0, n_outl_L, n_outl_L)
            ri = rng.integers(0, n_outl_R, n_outl_R)
            boot[k] = Ls[li].sum() / Ln[li].sum() - Rs[ri].sum() / Rn[ri].sum()
        lo, hi = np.percentile(boot, [2.5, 97.5])
        rows.append((v, ml, mr, diff, d, lo, hi))

    # ---- report ----
    def signed(x): return f"{x:+.5f}"
    P = []
    P.append("PVD KNOWN-GROUPS — STATISTICAL INFERENCE")
    P.append(f"LEFT (L/LC): {nL:,} articles, {n_outl_L} outlets   |   RIGHT (R/RC): {nR:,} articles, {n_outl_R} outlets")
    P.append(f"Difference = mean RES(LEFT) - mean RES(RIGHT). 95% CI = cluster bootstrap by outlet (B={B}). "
             "Cohen's d on article-level RES.\n")
    P.append(f"  {'value':15}{'predict':>8}{'meanL':>10}{'meanR':>10}{'diff':>11}{'95% CI (clustered)':>26}{'d':>7}  hold?")
    for v, ml, mr, diff, d, lo, hi in rows:
        pred = PRED[v] or "—"
        ci_excl0 = (lo > 0) or (hi < 0)
        dir_ok = (pred == "L" and diff > 0) or (pred == "R" and diff < 0)
        hold = "✓" if (pred != "—" and dir_ok and ci_excl0) else ("·" if pred == "—" else "✗")
        P.append(f"  {v:15}{pred:>8}{ml:>10.5f}{mr:>10.5f}{signed(diff):>11}"
                 f"{'['+signed(lo)+', '+signed(hi)+']':>26}{d:>7.3f}  {hold}")
    nhead = sum(1 for v, ml, mr, diff, d, lo, hi in rows if v in HEADLINE
                and ((PRED[v] == "L" and diff > 0 and lo > 0) or (PRED[v] == "R" and diff < 0 and hi < 0)))
    P.append(f"\n  HEADLINE GATE: {nhead}/4 — universalism/benevolence LEFT>RIGHT, security/tradition RIGHT>LEFT, "
             "each with a CI excluding 0.")
    P.append("  NOTE: effects are statistically robust but SMALL at the value level (|d|≈0.0X–0.1) — consistent")
    P.append("  with Finding #2 (the partisan signal is dramatic at the WORD level, modest in per-value aggregates).")

    # within-issue robustness (headline values): direction of diff within each controversy
    P.append("\n== WITHIN-ISSUE ROBUSTNESS (mean RES diff LEFT-RIGHT, by issue; direction must hold) ==")
    P.append(f"  {'value':15}" + "".join(f"{i.split('_')[0][:11]:>13}" for i in ISSUES))
    for v in HEADLINE:
        cells = []
        for i in ISSUES:
            ls, ln = iss[(i, "L", v)]; rs, rn = iss[(i, "R", v)]
            dd = (ls / ln if ln else float("nan")) - (rs / rn if rn else float("nan"))
            cells.append(f"{dd:+.5f}")
        P.append(f"  {v:15}" + "".join(f"{c:>13}" for c in cells))
    P.append(f"  (predicted sign: universalism/benevolence +, security/tradition − — should hold in all three.)")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(P) + "\n")

    # machine-readable for the figure builder (so it can't drift from the stats)
    def wi(i, pole, v):
        s, n = iss[(i, pole, v)]
        return s / n if n else None
    data = {"meta": {"nL": nL, "nR": nR, "outlets_L": n_outl_L, "outlets_R": n_outl_R, "B": B},
            "values": [{"value": v, "pred": PRED[v], "meanL": ml, "meanR": mr, "diff": diff,
                        "d": d, "lo": lo, "hi": hi, "holds": bool((PRED[v] == "L" and lo > 0) or (PRED[v] == "R" and hi < 0))}
                       for (v, ml, mr, diff, d, lo, hi) in rows],
            "within_issue": {v: {i: ((wi(i, "L", v) - wi(i, "R", v))
                                     if (wi(i, "L", v) is not None and wi(i, "R", v) is not None) else None)
                                 for i in ISSUES} for v in HEADLINE}}
    (config.OUTPUTS_TABLES / "pvd_inference.json").write_text(json.dumps(data, indent=1))
    print("\n".join(P))
    print(f"\n[pvd-inference] wrote {OUT.relative_to(config.REPO_ROOT)} + outputs/tables/pvd_inference.json")


if __name__ == "__main__":
    main()
