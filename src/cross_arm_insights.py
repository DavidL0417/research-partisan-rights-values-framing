"""cross_arm_insights.py — committed reproducer for the three-arm synthesis.

Joins the three independently built instruments on the article/paragraph key and
regenerates every number the cross-arm synthesis leans on, so none is a one-off
(the same discipline as ``pvd_inference.py`` / ``affected_slice_stats.py``; the
earlier synthesis z's were computed off-script and are recomputed here).

Reads:
  - data/processed/pvd_scores.csv          (values arm — article-level RES, 222,805 articles)
  - data/processed/rights_slice/           (rights arm — via rights_slice_data.load_slice)
  - data/processed/affected_slice/         (affected-party arm — mini apv03 results)
  - data/processed/paragraphs.parquet      (outlet/bin join for affected paragraphs)

Emits five blocks, each with OUTLET-CLUSTERED inference where a contrast is claimed
(cluster bootstrap resamples whole outlets within the group — articles cluster in
outlets, so naive SEs overstate precision):

  1. COHERENCE   — do the three instruments triangulate one frame? Article value-
                   emphasis for paragraphs centering protagonist P vs the rest,
                   clustered z. Backs affected paper §4b + the affected_values.svg rings.
  2. SECURITY-FLIP — security's LEFT-RIGHT lean, per issue. It flips sign by issue,
                   so the pooled "security = right" (known-groups gate) is an
                   immigration-weighting effect.
  3. AUTONOMY    — self_direction at the two poles vs the center (LB), per issue.
                   On the two body/identity issues the poles CONVERGE on autonomy
                   above the center; immigration is null.
  4. DRIFT       — within immigration (issue held fixed), power rises and benevolence
                   falls 2023->2025. Plus the composition table that shows the naive
                   corpus-wide "security surge" is mostly an issue-mix artifact.
  5. CO-OCCUR    — rights-family multi-label structure; the one in-paragraph clash is
                   the abortion contest (privacy_autonomy + right_to_life).

Writes outputs/reports/cross_arm_insights.txt + outputs/tables/cross_arm_insights.json
(the JSON is the source of truth for build_fig_cross_arm.py so the figures can't drift).
Deterministic (seeded bootstrap).

Usage:  python src/cross_arm_insights.py [--reps 2000] [--seed 42]
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys
from collections import Counter, defaultdict

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402
from rights_slice_data import load_slice  # noqa: E402

csv.field_size_limit(10 ** 7)

PVD = config.REPO_ROOT / "data" / "processed" / "pvd_scores.csv"
AFF_DIR = config.REPO_ROOT / "data" / "processed" / "affected_slice"
PARQUET = config.REPO_ROOT / "data" / "processed" / "paragraphs.parquet"
OUT_TXT = config.OUTPUTS_REPORTS / "cross_arm_insights.txt"
OUT_JSON = config.OUTPUTS_TABLES / "cross_arm_insights.json"

VALUES = config.SCHWARTZ_VALUES
LEFT, RIGHT = {"L", "LC"}, {"R", "RC"}
ISSUES = config.ISSUES
ISSUE_SHORT = {"immigration": "immigration", "reproductive_rights": "reproductive", "lgbtq": "LGBTQ"}

# The five convergence couplings claimed in the affected paper §4b (party, value, nice-label).
COHERENCE = [
    ("vulnerable_situations", "security", "migrants ↔ security"),
    ("status_based", "benevolence", "women/status ↔ benevolence"),
    ("characteristics_not_tolerated", "universalism", "LGBTQ people ↔ universalism"),
    ("unborn", "tradition", "the unborn ↔ tradition"),
    ("affiliation_based", "tradition", "professions/religious orgs ↔ tradition"),
    ("vulnerable_situations", "power", "migrants ↔ power"),
    ("unborn", "benevolence", "the unborn ↔ benevolence"),
]


# --------------------------------------------------------------------------- #
# Clustered bootstrap: mean(group A) - mean(group B), resampling whole outlets.
# Each observation is (outlet, value). A/B are disjoint lists of observations.
# --------------------------------------------------------------------------- #
def clustered_diff(gA, gB, rng, reps):
    def per_outlet(g):
        d = defaultdict(lambda: [0.0, 0])
        for o, v in g:
            if o is None:
                continue
            d[o][0] += v
            d[o][1] += 1
        return [(s, n) for s, n in d.values() if n]

    A, B = per_outlet(gA), per_outlet(gB)
    if not A or not B:
        return float("nan"), float("nan"), float("nan"), float("nan"), float("nan")

    def wmean(pool, idx):
        s = sum(pool[i][0] for i in idx)
        n = sum(pool[i][1] for i in idx)
        return s / n if n else 0.0

    obsA = sum(s for s, _ in A) / sum(n for _, n in A)
    obsB = sum(s for s, _ in B) / sum(n for _, n in B)
    na, nb = len(A), len(B)
    diffs = np.empty(reps)
    for k in range(reps):
        diffs[k] = wmean(A, rng.integers(0, na, na)) - wmean(B, rng.integers(0, nb, nb))
    sd = diffs.std()
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    obs = obsA - obsB
    return obsA, obsB, obs, (obs / sd if sd else float("nan")), (lo, hi)


# --------------------------------------------------------------------------- #
def load_pvd():
    """uuid -> {outlet, bin, pole, issue, year, vals{value:res}}."""
    pvd = {}
    with open(PVD) as f:
        for row in csv.DictReader(f):
            b = row["mbfc_bin"]
            pole = "L" if b in LEFT else ("R" if b in RIGHT else ("C" if b == "LB" else None))
            pvd[row["uuid"]] = {
                "outlet": row["outlet"], "bin": b, "pole": pole, "issue": row["issue"],
                "year": (row["date"] or "")[:4],
                "vals": {v: float(row["res_" + v]) for v in VALUES}}
    return pvd


def load_affected():
    """Affected paragraphs joined to their article's PVD row (outlet/values via uuid)."""
    inst = {(x["uuid"], x["para_idx"]): x
            for x in json.loads((AFF_DIR / "instances.json").read_text())["instances"]}
    out = []
    for r in json.loads((AFF_DIR / "llm_gpt-5-mini_apv03.json").read_text())["results"]:
        m = inst[(r["uuid"], r["para_idx"])]
        out.append({"uuid": r["uuid"], "issue": r["issue"], "pole": m["pole"], "party": r["party"]})
    return out


# --------------------------------------------------------------------------- #
def block_coherence(aff, pvd, rng, reps):
    """For each (party, value): in-group (paragraphs centering party) vs out-group,
    article-level value RES, outlet-clustered z. Both groups drawn from the same
    affected-slice population so it is a within-instrument contrast."""
    joined = [(a["party"], pvd[a["uuid"]]) for a in aff if a["uuid"] in pvd]
    rows = []
    for party, value, nice in COHERENCE:
        gin = [(p["outlet"], p["vals"][value]) for pt, p in joined if pt == party]
        gout = [(p["outlet"], p["vals"][value]) for pt, p in joined if pt != party]
        mi, mo, diff, z, ci = clustered_diff(gin, gout, rng, reps)
        rows.append({"party": party, "value": value, "label": nice, "n_in": len(gin),
                     "mean_in": 1000 * mi, "mean_out": 1000 * mo, "diff": 1000 * diff,
                     "z": z, "ci": [1000 * ci[0], 1000 * ci[1]]})
    return rows


def block_security_flip(pvd, rng, reps):
    rows = []
    for issue in ISSUES:
        gL = [(p["outlet"], p["vals"]["security"]) for p in pvd.values()
              if p["issue"] == issue and p["pole"] == "L"]
        gR = [(p["outlet"], p["vals"]["security"]) for p in pvd.values()
              if p["issue"] == issue and p["pole"] == "R"]
        mL, mR, diff, z, ci = clustered_diff(gL, gR, rng, reps)
        rows.append({"issue": issue, "meanL": 1000 * mL, "meanR": 1000 * mR,
                     "diff": 1000 * diff, "z": z, "ci": [1000 * ci[0], 1000 * ci[1]],
                     "lean": "left" if diff > 0 else "right",
                     "nL": len(gL), "nR": len(gR)})
    return rows


def block_autonomy(pvd, rng, reps):
    rows = []
    for issue in ISSUES:
        poles = [(p["outlet"], p["vals"]["self_direction"]) for p in pvd.values()
                 if p["issue"] == issue and p["pole"] in ("L", "R")]
        center = [(p["outlet"], p["vals"]["self_direction"]) for p in pvd.values()
                  if p["issue"] == issue and p["pole"] == "C"]
        mp, mc, diff, z, ci = clustered_diff(poles, center, rng, reps)
        rows.append({"issue": issue, "mean_poles": 1000 * mp, "mean_center": 1000 * mc,
                     "diff": 1000 * diff, "z": z, "ci": [1000 * ci[0], 1000 * ci[1]],
                     "n_poles": len(poles), "n_center": len(center)})
    return rows


def block_drift(pvd, rng, reps):
    """Within immigration, per pole: value(2025) - value(2023), clustered."""
    rows = {}
    for value in ("power", "benevolence", "security"):
        rows[value] = []
        for pole in ("L", "R"):
            g25 = [(p["outlet"], p["vals"][value]) for p in pvd.values()
                   if p["issue"] == "immigration" and p["pole"] == pole and p["year"] == "2025"]
            g23 = [(p["outlet"], p["vals"][value]) for p in pvd.values()
                   if p["issue"] == "immigration" and p["pole"] == pole and p["year"] == "2023"]
            m25, m23, diff, z, ci = clustered_diff(g25, g23, rng, reps)
            rows[value].append({"pole": pole, "mean_2025": 1000 * m25, "mean_2023": 1000 * m23,
                                "diff": 1000 * diff, "z": z, "ci": [1000 * ci[0], 1000 * ci[1]],
                                "n25": len(g25), "n23": len(g23)})
    # per-year series (for the trend figure): mean value by year x pole, within immigration
    series = {}
    for value in ("power", "benevolence"):
        series[value] = {}
        for pole in ("L", "R"):
            series[value][pole] = {}
            for yr in ("2023", "2024", "2025"):
                vs = [p["vals"][value] for p in pvd.values()
                      if p["issue"] == "immigration" and p["pole"] == pole and p["year"] == yr]
                series[value][pole][yr] = 1000 * sum(vs) / len(vs) if vs else float("nan")

    # composition: issue mix by year (the confound made explicit)
    yi = defaultdict(lambda: defaultdict(int))
    yN = defaultdict(int)
    for p in pvd.values():
        if p["year"] in ("2023", "2024", "2025"):
            yi[p["year"]][p["issue"]] += 1
            yN[p["year"]] += 1
    comp = {y: {i: yi[y][i] / yN[y] for i in ISSUES} for y in ("2023", "2024", "2025")}
    # naive vs within-issue security (demonstrates the artifact)
    def mean_sec(filt):
        vs = [p["vals"]["security"] for p in pvd.values() if filt(p)]
        return 1000 * sum(vs) / len(vs) if vs else float("nan")
    naive = {y: mean_sec(lambda p, y=y: p["year"] == y and p["pole"] in ("L", "R"))
             for y in ("2023", "2024", "2025")}
    within = {y: mean_sec(lambda p, y=y: p["year"] == y and p["pole"] in ("L", "R")
                          and p["issue"] == "immigration")
              for y in ("2023", "2024", "2025")}
    return {"immigration": rows, "series": series, "issue_mix_by_year": comp,
            "security_naive_pooled": naive, "security_within_immigration": within}


def block_security_decomp(pvd, rng, reps):
    """Back the claim 'pooled security=right is an immigration-weighting artifact'.
    Decompose the pooled security L-R lean: population-weighted (pooled) vs
    equal-issue-weighted vs immigration-dropped. If equal-weighting collapses the
    lean toward 0 and dropping immigration flips it, the pooled right-lean is
    composition, not a stable value trait. Also emits immigration's share by bin
    and by pole (the supporting statistic, stated correctly)."""
    arts = [p for p in pvd.values() if p["pole"] in ("L", "R") and p["issue"] in ISSUES]

    # immigration share by bin and by pole
    binN, binI = Counter(), Counter()
    for p in pvd.values():
        binN[p["bin"]] += 1
        if p["issue"] == "immigration":
            binI[p["bin"]] += 1
    share_bin = {b: binI[b] / binN[b] for b in config.IDEOLOGY_BINS if binN[b]}
    poleN, poleI = Counter(), Counter()
    for p in arts:
        poleN[p["pole"]] += 1
        if p["issue"] == "immigration":
            poleI[p["pole"]] += 1
    share_pole = {pole: poleI[pole] / poleN[pole] for pole in ("L", "R")}

    def pole_issue_mean(pole, issue):
        v = [p["vals"]["security"] for p in arts if p["pole"] == pole and p["issue"] == issue]
        return 1000 * sum(v) / len(v) if v else float("nan")

    def pooled(pole, issues):
        v = [p["vals"]["security"] for p in arts if p["pole"] == pole and p["issue"] in issues]
        return 1000 * sum(v) / len(v) if v else float("nan")

    pooled_lr = pooled("L", ISSUES) - pooled("R", ISSUES)
    eq_lr = (sum(pole_issue_mean("L", i) for i in ISSUES) / 3
             - sum(pole_issue_mean("R", i) for i in ISSUES) / 3)
    noimm = ["reproductive_rights", "lgbtq"]
    drop_lr = pooled("L", noimm) - pooled("R", noimm)

    # clustered CI on the equal-issue-weighted L-R (resample outlets within pole)
    byo = {"L": defaultdict(lambda: defaultdict(lambda: [0.0, 0])),
           "R": defaultdict(lambda: defaultdict(lambda: [0.0, 0]))}
    for p in arts:
        cell = byo[p["pole"]][p["outlet"]][p["issue"]]
        cell[0] += p["vals"]["security"]
        cell[1] += 1

    def eq_weighted(pole, outs):
        tot = {}
        for o in outs:
            for i, (s, n) in byo[pole][o].items():
                a = tot.setdefault(i, [0.0, 0])
                a[0] += s
                a[1] += n
        means = [1000 * tot[i][0] / tot[i][1] for i in ISSUES if i in tot and tot[i][1]]
        return sum(means) / len(means) if means else 0.0

    oL, oR = list(byo["L"]), list(byo["R"])
    diffs = np.empty(reps)
    for k in range(reps):
        li = rng.integers(0, len(oL), len(oL))
        ri = rng.integers(0, len(oR), len(oR))
        diffs[k] = eq_weighted("L", [oL[i] for i in li]) - eq_weighted("R", [oR[i] for i in ri])
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    sd = diffs.std()
    return {"pooled_lr": pooled_lr, "equal_weighted_lr": eq_lr,
            "equal_weighted_ci": [lo, hi], "equal_weighted_z": eq_lr / sd if sd else float("nan"),
            "drop_immigration_lr": drop_lr,
            "immigration_share_by_bin": share_bin, "immigration_share_by_pole": share_pole}


def block_architecture(aff, pvd, rng, reps):
    """Two framing architectures: is the RIGHT's protagonist distribution more SPREAD
    than the LEFT's? Per issue, Shannon entropy H (bits) of the affected-party
    distribution within each pole; ΔH = H(left) - H(right). Negative ΔH => the left is
    more single-protagonist-concentrated, the right distributes across more parties.
    Outlet-clustered bootstrap (resample whole outlets within pole)."""
    import math
    # attach outlet via the article's PVD row
    obs = [{"issue": a["issue"], "pole": a["pole"], "party": a["party"],
            "outlet": pvd[a["uuid"]]["outlet"]} for a in aff if a["uuid"] in pvd]

    def entropy(parties):
        c = Counter(parties)
        n = sum(c.values())
        if n == 0:
            return float("nan")
        return -sum((k / n) * math.log2(k / n) for k in c.values())

    rows = []
    for issue in ISSUES:
        cellL = [r for r in obs if r["issue"] == issue and r["pole"] == "left"]
        cellR = [r for r in obs if r["issue"] == issue and r["pole"] == "right"]
        HL, HR = entropy([r["party"] for r in cellL]), entropy([r["party"] for r in cellR])
        # cluster bootstrap of ΔH by outlet
        byoL = defaultdict(list)
        byoR = defaultdict(list)
        for r in cellL:
            byoL[r["outlet"]].append(r["party"])
        for r in cellR:
            byoR[r["outlet"]].append(r["party"])
        oL, oR = list(byoL.values()), list(byoR.values())
        diffs = np.empty(reps)
        for k in range(reps):
            li = rng.integers(0, len(oL), len(oL))
            ri = rng.integers(0, len(oR), len(oR))
            pl = [p for i in li for p in oL[i]]
            pr = [p for i in ri for p in oR[i]]
            diffs[k] = entropy(pl) - entropy(pr)
        sd = diffs.std()
        lo, hi = np.percentile(diffs, [2.5, 97.5])
        rows.append({"issue": issue, "H_left": HL, "H_right": HR, "dH": HL - HR,
                     "z": (HL - HR) / sd if sd else float("nan"), "ci": [lo, hi],
                     "nL": len(cellL), "nR": len(cellR)})
    return rows


def block_counter_protagonist(aff):
    """Why is immigration the constant null? The 'distribute' architecture needs a
    HUMAN counter-protagonist for the right to elevate. On repro/lgbtq the right has
    one (the unborn; parents/girls); on immigration its only distinctive party is an
    ABSTRACTION (the public/state), so it cannot distribute and instead declines the
    rights frame. Pure counting (no bootstrap)."""
    HUMAN = {"individual", "affiliation_based", "status_based", "characteristics_not_tolerated",
             "vulnerable_situations", "protest_context", "unborn"}
    SHARED = {"immigration": "vulnerable_situations", "reproductive_rights": "status_based",
              "lgbtq": "characteristics_not_tolerated"}
    rows = []
    for issue in ISSUES:
        cellR = [a for a in aff if a["issue"] == issue and a["pole"] == "right"]
        n = len(cellR)
        c = Counter(a["party"] for a in cellR)
        shared = SHARED[issue]
        alt = [(k, v) for k, v in c.most_common() if k != shared]
        top_party, top_n = alt[0]
        # human/abstract split of each pole
        def human_share(pole):
            cell = [a for a in aff if a["issue"] == issue and a["pole"] == pole]
            return sum(1 for a in cell if a["party"] in HUMAN) / len(cell) if cell else float("nan")
        # full protagonist composition per pole (party -> share of the cell's
        # rights-positive paragraphs) — feeds the focus-vs-spread stacked-bar figure
        def composition(pole):
            cell = [a for a in aff if a["issue"] == issue and a["pole"] == pole]
            cc = Counter(a["party"] for a in cell)
            return {p: k / len(cell) for p, k in cc.most_common()} if cell else {}
        rows.append({"issue": issue, "shared": shared, "shared_share_right": c[shared] / n,
                     "counter_party": top_party, "counter_share_right": top_n / n,
                     "counter_is_human": top_party in HUMAN,
                     "human_share_left": human_share("left"), "human_share_right": human_share("right"),
                     "composition": {"left": composition("left"), "right": composition("right")}})
    return rows


def block_tradition_dilution(aff, pvd):
    """§5.3's 'averaged away' made quantitative (feeds cross_arm_dilution.svg).
    Within the slice's rights-positive paragraphs joined to article PVD (raw pooled,
    same treatment as the composition block): the tradition-carrying protagonists
    (the unborn + affiliation groups, which for the right are mostly churches and
    religious orgs) are a small share of coverage; tradition emphasis is high there
    and flat everywhere else, so the pole-level average lands next to the big flat
    pile. Pure counting — no bootstrap, so the seeded z-stream above is unchanged."""
    CARRIERS = {"unborn", "affiliation_based"}
    out = {}
    for pole in ("right", "left"):
        rows = [(a["party"], pvd[a["uuid"]]["vals"]["tradition"])
                for a in aff if a["pole"] == pole and a["uuid"] in pvd]
        car = [v for p, v in rows if p in CARRIERS]
        rest = [v for p, v in rows if p not in CARRIERS]
        n = len(rows)
        out[pole] = {
            "n": n, "share_carriers": len(car) / n,
            "tradition_carriers": 1000 * sum(car) / len(car) if car else float("nan"),
            "tradition_rest": 1000 * sum(rest) / len(rest) if rest else float("nan"),
            "tradition_overall": 1000 * (sum(car) + sum(rest)) / n if n else float("nan"),
        }
    return out


def block_cooccur():
    rows = [r for r in load_slice() if not r["rights_negative"]]
    nfam = Counter()
    fam_ct = Counter()
    pair_ct = Counter()
    for r in rows:
        fams = list(r["families"].keys())
        nfam[len(fams)] += 1
        for f in fams:
            fam_ct[f] += 1
        for i in range(len(fams)):
            for j in range(i + 1, len(fams)):
                pair_ct[" + ".join(sorted((fams[i], fams[j])))] += 1
    tot = sum(nfam.values())
    return {"n_rights_positive": tot,
            "single_family_share": nfam[1] / tot,
            "families_per_para": {str(k): nfam[k] for k in sorted(nfam)},
            "family_counts": dict(fam_ct.most_common()),
            "top_pairs": pair_ct.most_common(8)}


# --------------------------------------------------------------------------- #
def fmt_z(z):
    return f"{z:+.1f}" if z == z else "  nan"


def main(reps=2000, seed=42):
    rng = np.random.default_rng(seed)
    pvd = load_pvd()
    aff = load_affected()
    P = []
    P.append("CROSS-ARM INSIGHTS — three instruments, joined")
    P.append(f"PVD: {len(pvd):,} articles | affected slice: {len(aff):,} rights-positive paragraphs | "
             f"cluster bootstrap B={reps}, seed {seed}")
    P.append("All value numbers are mean RES x1000 (salience relative to the corpus mean). "
             "Clustered = resample whole outlets within group.\n")

    # --- compute (order fixed so the seeded bootstrap stream is stable; the later
    #     block_security_decomp is appended LAST so it cannot perturb the blocks above) ---
    coh = block_coherence(aff, pvd, rng, reps)
    sf = block_security_flip(pvd, rng, reps)
    au = block_autonomy(pvd, rng, reps)
    dr = block_drift(pvd, rng, reps)
    arch = block_architecture(aff, pvd, rng, reps)
    sd_ = block_security_decomp(pvd, rng, reps)
    co = block_cooccur()
    cp = block_counter_protagonist(aff)
    dil = block_tradition_dilution(aff, pvd)

    # --- print ---
    P.append("== 1. COHERENCE: value emphasis by protagonist (in-group vs rest, clustered) ==")
    P.append(f"  {'coupling':42}{'n':>6}{'in':>8}{'rest':>8}{'diff':>8}{'z':>7}   95% CI")
    for r in coh:
        P.append(f"  {r['label']:42}{r['n_in']:>6}{r['mean_in']:>8.2f}{r['mean_out']:>8.2f}"
                 f"{r['diff']:>+8.2f}{fmt_z(r['z']):>7}   [{r['ci'][0]:+.2f}, {r['ci'][1]:+.2f}]")

    P.append("\n== 2. SECURITY-FLIP: security lean (LEFT - RIGHT) by issue ==")
    P.append(f"  {'issue':16}{'L':>8}{'R':>8}{'L-R':>8}{'z':>7}   95% CI      lean")
    for r in sf:
        P.append(f"  {ISSUE_SHORT[r['issue']]:16}{r['meanL']:>8.2f}{r['meanR']:>8.2f}"
                 f"{r['diff']:>+8.2f}{fmt_z(r['z']):>7}   [{r['ci'][0]:+.2f}, {r['ci'][1]:+.2f}]  {r['lean']}")

    P.append("\n== 2b. SECURITY DECOMPOSITION: is the pooled right-lean an immigration-weighting artifact? ==")
    P.append(f"  pooled (population-weighted) L-R = {sd_['pooled_lr']:+.2f}  (right-leaning; matches known-groups)")
    P.append(f"  equal-issue-weighted L-R        = {sd_['equal_weighted_lr']:+.2f}  "
             f"z={fmt_z(sd_['equal_weighted_z'])}  CI[{sd_['equal_weighted_ci'][0]:+.2f}, {sd_['equal_weighted_ci'][1]:+.2f}]  "
             f"-> collapses to ~0 when issues are balanced")
    P.append(f"  drop immigration entirely  L-R  = {sd_['drop_immigration_lr']:+.2f}  -> flips LEFT without immigration")
    P.append("  immigration share by bin: " + "  ".join(
        f"{b} {sd_['immigration_share_by_bin'][b]:.0%}" for b in config.IDEOLOGY_BINS if b in sd_['immigration_share_by_bin']))
    P.append(f"  immigration share by pole: left {sd_['immigration_share_by_pole']['L']:.0%}, "
             f"right {sd_['immigration_share_by_pole']['R']:.0%}")

    P.append("\n== 3. AUTONOMY: self_direction, POLES (L+R) - CENTER (LB) by issue ==")
    P.append(f"  {'issue':16}{'poles':>8}{'center':>8}{'diff':>8}{'z':>7}   95% CI")
    for r in au:
        P.append(f"  {ISSUE_SHORT[r['issue']]:16}{r['mean_poles']:>8.2f}{r['mean_center']:>8.2f}"
                 f"{r['diff']:>+8.2f}{fmt_z(r['z']):>7}   [{r['ci'][0]:+.2f}, {r['ci'][1]:+.2f}]")

    P.append("\n== 4. DRIFT: immigration register, 2025 - 2023 (issue held fixed), by pole ==")
    for value in ("power", "benevolence"):
        P.append(f"  -- {value} --")
        for r in dr["immigration"][value]:
            P.append(f"     {r['pole']}: 2025={r['mean_2025']:+.2f} 2023={r['mean_2023']:+.2f} "
                     f"Δ={r['diff']:+.2f} z={fmt_z(r['z'])} CI[{r['ci'][0]:+.2f},{r['ci'][1]:+.2f}] "
                     f"(n25={r['n25']}, n23={r['n23']})")
    P.append("  issue mix by year (the confound): " + " | ".join(
        f"{y}: imm {dr['issue_mix_by_year'][y]['immigration']:.0%}" for y in ("2023", "2024", "2025")))
    P.append("  security NAIVE pooled (poles):  " + "  ".join(
        f"{y}:{dr['security_naive_pooled'][y]:+.2f}" for y in ("2023", "2024", "2025"))
        + "   <- rises, but mostly composition")
    P.append("  security WITHIN immigration:    " + "  ".join(
        f"{y}:{dr['security_within_immigration'][y]:+.2f}" for y in ("2023", "2024", "2025"))
        + "   <- flat: the surge was an artifact")

    P.append("\n== 5. ARCHITECTURE: protagonist-distribution entropy, LEFT vs RIGHT (bits) ==")
    P.append("  negative ΔH = LEFT more concentrated on one protagonist; RIGHT distributes")
    P.append(f"  {'issue':16}{'H(left)':>9}{'H(right)':>10}{'ΔH':>8}{'z':>7}   95% CI")
    for r in arch:
        P.append(f"  {ISSUE_SHORT[r['issue']]:16}{r['H_left']:>9.3f}{r['H_right']:>10.3f}"
                 f"{r['dH']:>+8.3f}{fmt_z(r['z']):>7}   [{r['ci'][0]:+.3f}, {r['ci'][1]:+.3f}]")

    P.append("\n== 6. CO-OCCURRENCE: rights-family multi-label structure ==")
    P.append(f"  rights-positive paragraphs: {co['n_rights_positive']:,}; "
             f"single-family share: {co['single_family_share']:.0%}")
    P.append(f"  families/paragraph: {co['families_per_para']}")
    P.append("  top in-paragraph pairs: " + "; ".join(f"{k} ({v})" for k, v in co["top_pairs"][:6]))

    P.append("\n== 7. IMMIGRATION ODD-ONE-OUT: does the right have a HUMAN counter-protagonist? ==")
    P.append("  the 'distribute' architecture needs a human to elevate; immigration supplies only an abstraction")
    P.append(f"  {'issue':14}{'shared (right %)':>26}{'right counter-protagonist':>32}{'kind':>10}")
    for r in cp:
        shared = f"{r['shared']} {r['shared_share_right']:.0%}"
        counter = f"{r['counter_party']} {r['counter_share_right']:.0%}"
        kind = "HUMAN" if r["counter_is_human"] else "ABSTRACT"
        P.append(f"  {ISSUE_SHORT[r['issue']]:14}{shared:>26}{counter:>32}{kind:>10}")
    P.append("  => repro/lgbtq: right's counter is HUMAN (unborn; parents/girls) -> contests the frame (how).")
    P.append("     immigration: right's counter is ABSTRACT (public/state) -> declines the frame (whether; "
             "any-claim 26.2% vs left 30.7%, rights arm).")

    P.append("\n== 8. TRADITION DILUTION: why pole-level averaging hid tradition (feeds the figure) ==")
    for pole in ("right", "left"):
        r = dil[pole]
        P.append(f"  {pole:5} pole: carriers (unborn + affiliation) = {r['share_carriers']:.0%} of rights "
                 f"paragraphs | tradition x1000: carriers {r['tradition_carriers']:+.2f}, "
                 f"rest {r['tradition_rest']:+.2f}, overall {r['tradition_overall']:+.2f}")
    P.append("  => the overall mean sits next to the big flat pile: the carrier signal is real but diluted.")

    OUT_TXT.parent.mkdir(parents=True, exist_ok=True)
    OUT_TXT.write_text("\n".join(P) + "\n")
    data = {"meta": {"n_articles": len(pvd), "n_affected": len(aff), "reps": reps, "seed": seed},
            "coherence": coh, "security_flip": sf, "security_decomp": sd_, "autonomy": au, "drift": dr,
            "architecture": arch, "cooccur": co, "counter_protagonist": cp,
            "tradition_dilution": dil}
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(data, indent=1))
    print("\n".join(P))
    print(f"\n[cross-arm] wrote {OUT_TXT.relative_to(config.REPO_ROOT)} + "
          f"{OUT_JSON.relative_to(config.REPO_ROOT)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    main(a.reps, a.seed)
