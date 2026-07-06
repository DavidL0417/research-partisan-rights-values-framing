"""
build_fig_rights.py — the three rights-arm figures for the Nisbet package.

Reuses the values-arm SVG template (build_fig_values: palette, write_static_svg)
so the rights figures read as siblings of values_knowngroups/values_stance.

  fig 1 "gap"        — the CIRIGHTS coverage gap: per issue, where rights-positive
                       paragraphs land (CIRIGHTS families vs the constitutional
                       layer) in the REPRESENTATIVE slice. Argues Nisbet Q1.
  fig 2 "mirror"     — reproductive issue, by outlet pole: privacy_autonomy vs
                       right_to_life share (the autonomy-vs-life mirror).
                       Argues Nisbet Q2 (instrument symmetry).
  fig 3 "validation" — per-family P/R/F1 vs the 186-item gold + exact-match by
                       set incl. the gpt-5-mini escalation test.

Data: figs 1-2 read the Stage-1 preview slice via rights_slice_data.load_slice()
(data/processed/rights_slice/ — 15,549 random paragraphs pooled across waves 1+2,
classified by gpt-5-nano pv05; allocation is NOT flat across cells, so issue-level
bars are pole-balanced); fig 3 reads the committed gold + run files in data/pilot/.

Writes outputs/figures/rights_{gap,mirror,validation}.svg
   +   results/rights_prelim_figures.html (all three, self-contained)

Usage:
    python src/build_fig_rights.py                # all available figures
    python src/build_fig_rights.py --fig validation
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402
from build_fig_values import PAL, _t, write_static_svg, FIGURES  # noqa: E402
from rights_llm import FAMILIES  # noqa: E402

SLICE_DIR = config.REPO_ROOT / "data" / "processed" / "rights_slice"
SLICE_LLM = SLICE_DIR / "llm_gpt-5-nano_pv05.json"
SLICE_STANCE = SLICE_DIR / "stance_gpt-5-mini_sv02.json"   # second-stage overlay (sv02)
PILOT = config.REPO_ROOT / "data" / "pilot"
HTML_OUT = config.REPO_ROOT / "results" / "rights_prelim_figures.html"

CIRIGHTS = {"physical_integrity", "empowerment", "worker", "justice"}
CONSTITUTIONAL = {"privacy_autonomy", "equal_protection", "right_to_life"}
ISSUE_LABEL = {"immigration": "Immigration", "reproductive_rights": "Reproductive rights",
               "lgbtq": "LGBTQ rights"}

GOLD_SETS = [("pilot", "rights_pilot_gold.json"),
             ("ext1", "rights_ext1_gold.json"),
             ("ext2", "rights_ext2_gold.json")]
NANO, MINI = "gpt-5-nano-2025-08-07", "gpt-5-mini"


def slice_rows():
    """Slice classifications joined to issue/pole; one dict per paragraph (all pooled waves)."""
    from rights_slice_data import load_slice
    return [{"issue": d["issue"], "pole": d["pole"],
             "fams": set() if d["rights_negative"] else set(d["families"]),
             "neg": d["rights_negative"]}
            for d in load_slice()]


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - hw, c + hw


# --------------------------------------------------------------------------- #
def fig_gap():
    rows = slice_rows()
    SEGS = [("rights-negative", PAL["excl"]),
            ("CIRIGHTS only", PAL["green"]),
            ("both", "#7d8f4a"),
            ("constitutional only", PAL["orange"]),
            ("other/unknown", PAL["gray"])]
    BW, X0, XW, RH = 26, 190, 500, 64
    inner, y = [], 8
    for issue in config.ISSUES:
        # pole-balanced: mean of the two pole cells' shares (the pooled waves are
        # NOT flat across cells — wave 2 oversampled immigration for stage-2 power)
        shares = {k: 0.0 for k, _ in SEGS}
        con_pos = []
        for pole in ("left", "right"):
            sub = [r for r in rows if r["issue"] == issue and r["pole"] == pole]
            n = len(sub)
            cats = {k: 0 for k, _ in SEGS}
            for r in sub:
                if r["neg"] or not r["fams"]:
                    cats["rights-negative"] += 1
                else:
                    ci, co = bool(r["fams"] & CIRIGHTS), bool(r["fams"] & CONSTITUTIONAL)
                    if ci and co: cats["both"] += 1
                    elif ci: cats["CIRIGHTS only"] += 1
                    elif co: cats["constitutional only"] += 1
                    else: cats["other/unknown"] += 1
            for k in shares:
                shares[k] += cats[k] / n / 2
            pos = n - cats["rights-negative"]
            con_pos.append((cats["constitutional only"] + cats["both"]) / pos if pos else 0)
        inner.append(_t(X0 - 10, y + BW / 2 + 4, ISSUE_LABEL[issue], 13, PAL["tx"], anchor="end", weight="600"))
        x = X0
        for k, color in SEGS:
            share = shares[k]
            w = XW * share
            if w <= 0:
                continue
            inner.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{BW}" fill="{color}"/>')
            if w > 34 and k != "rights-negative":
                fill = "#fff" if k != "other/unknown" else PAL["tx"]
                inner.append(_t(x + w / 2, y + BW / 2 + 4, f"{share:.0%}", 11, fill, anchor="middle", weight="600"))
            elif k == "rights-negative" and w > 60:
                inner.append(_t(x + w / 2, y + BW / 2 + 4, f"{share:.0%} no rights claim", 11, PAL["tx2"], anchor="middle"))
            x += w
        # of rights-positive, share touching the constitutional layer (pole-balanced)
        note = f"→ {sum(con_pos)/2:.0%} of this issue's rights claims need the constitutional layer"
        inner.append(_t(X0, y + BW + 16, note, 11, PAL["tx2"]))
        y += RH
    write_static_svg(
        "rights_gap.svg",
        "Where rights claims land: the CIRIGHTS coverage gap",
        "Representative sample: 15,549 random paragraphs (two pooled waves, 1,850-4,400 per issue x outlet "
        "pole; issue bars pole-balanced), classified per codebook v0.3 by the validated classifier. "
        "Immigration's rights claims live in the four CIRIGHTS families; reproductive and LGBTQ claims "
        "overwhelmingly need the added constitutional layer "
        "(privacy_autonomy, equal_protection, right_to_life) — without it they fall into 'other'.",
        [(c, l) for l, c in SEGS],
        [{"type": "plot", "inner": "".join(inner), "h": y + 4}],
        "Preliminary Stage-1 preview, pre-sign-off; estimates uncorrected for classifier error "
        "(per-family validation in the companion figure) and robust to dropping evidence-guard-flagged "
        "labels (family shares move <= 5pp, any-claim rates <= 8pp; no qualitative change). Salience of "
        "the rights FRAME, not endorsement. gpt-5-nano, prompt pv05; paragraphs 25-90 words, one per article.")


def fig_mirror():
    rows = [r for r in slice_rows() if r["issue"] == "reproductive_rights"]
    FAMS = [("privacy_autonomy", "bodily autonomy / privacy (the left's frame)"),
            ("right_to_life", "fetal right to life (the right's frame)")]
    X0, XW, BW, GAP = 250, 380, 20, 8
    shares = []
    for fam, _ in FAMS:
        for pole in ("left", "right"):
            cell = [r for r in rows if r["pole"] == pole]
            shares.append(sum(1 for r in cell if fam in r["fams"]) / max(len(cell), 1))
    maxp = max(0.2, math.ceil(max(shares) * 20) / 20 + 0.05)  # headroom for the count label
    inner, y = [], 6
    for fam, sub in FAMS:
        inner.append(_t(X0 - 10, y + BW + 2, fam, 13, PAL["tx"], anchor="end", weight="600"))
        inner.append(_t(X0 - 10, y + BW + 16, sub, 10.5, PAL["tx3"], anchor="end"))
        for pole, color in (("left", PAL["blue"]), ("right", PAL["red"])):
            cell = [r for r in rows if r["pole"] == pole]
            k = sum(1 for r in cell if fam in r["fams"])
            n = len(cell)
            p = k / n if n else 0
            lo, hi = wilson(k, n)
            w = XW * p / maxp
            inner.append(f'<rect x="{X0}" y="{y}" width="{w:.1f}" height="{BW}" rx="3" fill="{color}"/>')
            inner.append(f'<line x1="{X0 + XW * lo / maxp:.1f}" y1="{y + BW / 2}" '
                         f'x2="{X0 + XW * hi / maxp:.1f}" y2="{y + BW / 2}" stroke="{PAL["tx"]}" stroke-width="1.4"/>')
            lx = X0 + max(w, XW * hi / maxp) + 8
            inner.append(_t(lx, y + BW / 2 + 4, f"{p:.1%}  ({k}/{n})", 11.5, PAL["tx2"]))
            y += BW + GAP
        y += 26
    write_static_svg(
        "rights_mirror.svg",
        "The autonomy-vs-life mirror (reproductive issue)",
        "Share of reproductive-rights paragraphs invoking each frame, by outlet ideology (MBFC left = L/LC, "
        "right = R/RC). The two poles make OPPOSITE rights claims about the same controversy — measurable "
        "only because both frames are coded families. Coding the left's claim as a category but the right's "
        "as a residual tag would build partisan asymmetry into the instrument itself.",
        [(PAL["blue"], "left-pole outlets"), (PAL["red"], "right-pole outlets"),
         (None, "whiskers = 95% Wilson CI (unclustered)")],
        [{"type": "plot", "inner": "".join(inner), "h": y}],
        "Representative pooled slice (3,750 reproductive-issue paragraphs, one per article, 198 left / 129 "
        "right outlets), classified by gpt-5-nano pv05 (codebook v0.3); uncorrected for classifier error; "
        "robust to dropping evidence-guard-flagged labels. Both gaps hold under outlet-clustered inference "
        "(z = 7.1 and 4.2; src/rights_slice_cluster_check.py) and survive dropping each pole's largest "
        "outlet. Salience of the rights frame, not endorsement.")


# --------------------------------------------------------------------------- #
def stance_labels():
    """(pole, family, stance) per slice label, stance from the sv02 second stage."""
    spec = json.loads((SLICE_DIR / "instances.json").read_text())["instances"]
    meta = {(j + 1): x for j, x in enumerate(spec)}
    out = []
    for r in json.loads(SLICE_STANCE.read_text())["results"]:
        if r.get("stance_sv"):
            out.append({"pole": meta[r["n"]]["pole"], "family": r["family"],
                        "stance": r["stance_sv"]})
    return out


def fig_contest():
    labs = stance_labels()
    FAMS = [("privacy_autonomy", "the left's signature liberty family"),
            ("equal_protection", "the left's signature equality family"),
            ("right_to_life", "the right's counter-frame"),
            ("justice", "control: due process — both poles assert it")]
    X0, XW, BW, GAP = 250, 360, 20, 8
    maxp = 0.35
    inner, y = [], 6
    for x in (0, .1, .2, .3):
        gx = X0 + XW * x / maxp
        inner.append(f'<line x1="{gx:.0f}" y1="0" x2="{gx:.0f}" y2="{len(FAMS)*76}" stroke="{PAL["bdcard"]}"/>')
        inner.append(_t(gx, len(FAMS) * 76 + 14, f"{x:.0%}", 10.5, PAL["tx3"], anchor="middle"))
    for fam, sub in FAMS:
        inner.append(_t(X0 - 10, y + BW + 2, fam, 13, PAL["tx"], anchor="end", weight="600"))
        inner.append(_t(X0 - 10, y + BW + 16, sub, 10.5, PAL["tx3"], anchor="end"))
        for pole, color in (("left", PAL["blue"]), ("right", PAL["red"])):
            cell = [l for l in labs if l["family"] == fam and l["pole"] == pole]
            k = sum(1 for l in cell if l["stance"] == "contest-deny")
            n = len(cell)
            p = k / n if n else 0
            lo, hi = wilson(k, n)
            w = XW * p / maxp
            inner.append(f'<rect x="{X0}" y="{y}" width="{w:.1f}" height="{BW}" rx="3" fill="{color}"/>')
            inner.append(f'<line x1="{X0 + XW * lo / maxp:.1f}" y1="{y + BW / 2}" '
                         f'x2="{X0 + XW * hi / maxp:.1f}" y2="{y + BW / 2}" stroke="{PAL["tx"]}" stroke-width="1.4"/>')
            lx = X0 + max(w, XW * hi / maxp) + 8
            txt = f"{p:.0%} contested  ({k}/{n})"
            if lx + len(txt) * 5.9 > 710:  # wide CI pushes label off-canvas -> compact form
                txt = f"{p:.0%} ({k}/{n})"
            inner.append(_t(lx, y + BW / 2 + 4, txt, 11.5, PAL["tx2"]))
            y += BW + GAP
        y += 20
    h_a = y + 20

    # panel b: cross-frame contestation VOLUME per 100 pole-paragraphs
    n_para = {"left": 0, "right": 0}
    spec = json.loads((SLICE_DIR / "instances.json").read_text())["instances"]
    for x in spec:
        n_para[x["pole"]] += 1
    r_in_left = sum(1 for l in labs if l["pole"] == "right" and l["stance"] == "contest-deny"
                    and l["family"] in ("privacy_autonomy", "equal_protection"))
    l_in_right = sum(1 for l in labs if l["pole"] == "left" and l["stance"] == "contest-deny"
                     and l["family"] == "right_to_life")
    v_r = 100 * r_in_left / n_para["right"]
    v_l = 100 * l_in_right / n_para["left"]
    inner_b, y = [], 6
    X0b, XWb, BWb = 380, 240, 18
    rows_b = [(f"right-pole paragraphs contesting the left's families (pa+ep)", v_r, PAL["red"]),
              (f"left-pole paragraphs contesting the right's family (rtl)", v_l, PAL["blue"])]
    vmax = max(v_r, v_l) * 1.25
    for lab, v, color in rows_b:
        inner_b.append(_t(X0b - 10, y + BWb / 2 + 4, lab, 11.5, PAL["tx"], anchor="end"))
        w = XWb * v / vmax
        inner_b.append(f'<rect x="{X0b}" y="{y}" width="{max(w, 2):.1f}" height="{BWb}" rx="3" fill="{color}"/>')
        inner_b.append(_t(X0b + max(w, 2) + 8, y + BWb / 2 + 4, f"{v:.1f} per 100 paragraphs", 11.5, PAL["tx2"]))
        y += BWb + 10
    inner_b.append(_t(X0b, y + 10, f"≈{v_r / v_l:.0f}× asymmetry in cross-frame engagement", 12,
                      PAL["tx"], weight="600"))
    h_b = y + 26

    write_static_svg(
        "rights_contest.svg",
        "Asymmetric contestation: who fights on whose terrain",
        "Share of each family's claims handled with contest-deny stance (the paragraph's dominant voice "
        "sides against the claim), by outlet pole. Right-pole coverage contests the autonomy/equality "
        "claims at 2.4x the left's rate (pooled gap z = 8.2); the left, when it touches right_to_life at "
        "all, contests it too — but engages the right's frame an order of magnitude less often.",
        [(PAL["blue"], "left-pole outlets"), (PAL["red"], "right-pole outlets"),
         (None, "whiskers = 95% Wilson CI (unclustered)")],
        [{"type": "plot", "inner": "".join(inner), "h": h_a},
         {"type": "heading", "text": "Cross-frame contestation volume — who shows up on the other side's terrain"},
         {"type": "plot", "inner": "".join(inner_b), "h": h_b}],
        "Stance from the dedicated second-stage classifier (gpt-5-mini sv02; 88% vs 128-label gold, "
        "contest P .77 / R .62) on gpt-5-nano pv05 family labels; Stage-1 preview slice (6,000 random "
        "paragraphs). Stance = the paragraph's dominant voice, not the outlet's editorial position. "
        "Preliminary; pending ext3 out-of-sample stance gold. Salience/handling of the rights frame, "
        "not endorsement.")


# --------------------------------------------------------------------------- #
def _counts(llm_path, gold_path):
    llm = {r["n"]: r for r in json.loads(pathlib.Path(llm_path).read_text())["results"]}
    gold = json.loads(pathlib.Path(gold_path).read_text())["items"]
    tp = {f: 0 for f in FAMILIES}; fp = dict(tp); fn = dict(tp)
    exact = 0
    for g in gold:
        r = llm[g["n"]]
        hs = set() if g["rights_negative"] else set(g["families"])
        ls = set() if r["rights_negative"] else set(r["families"])
        exact += hs == ls
        for f in ls & hs: tp[f] += 1
        for f in ls - hs: fp[f] += 1
        for f in hs - ls: fn[f] += 1
    return tp, fp, fn, exact, len(gold)


def fig_validation():
    # panel a: per-family P/R/F1 over the combined 186 (nano pv05)
    TP = {f: 0 for f in FAMILIES}; FP = dict(TP); FN = dict(TP)
    per_set = {}
    for tag, gf in GOLD_SETS:
        lp = PILOT / f"rights_{tag if tag != 'pilot' else 'pilot'}_llm_{NANO}_zeroshot_pv05.json"
        tp, fp, fn, exact, n = _counts(lp, PILOT / gf)
        per_set[tag] = {"nano": (exact, n)}
        for f in FAMILIES: TP[f] += tp[f]; FP[f] += fp[f]; FN[f] += fn[f]
        mp = PILOT / f"rights_{tag if tag != 'pilot' else 'pilot'}_llm_{MINI}_zeroshot_pv05.json"
        if mp.exists():
            _, _, _, ex_m, n_m = _counts(mp, PILOT / gf)
            per_set[tag]["mini"] = (ex_m, n_m)

    fams = []
    for f in FAMILIES:
        tp, fp, fn = TP[f], FP[f], FN[f]
        gold_n = tp + fn
        if tp + fp + fn == 0 or f == "other":
            continue
        p = tp / (tp + fp) if tp + fp else 0
        r = tp / (tp + fn) if tp + fn else 0
        f1 = 2 * p * r / (p + r) if p + r else 0
        fams.append((f, p, r, f1, gold_n))
    fams.sort(key=lambda x: -x[3])

    X0, XW, RH = 190, 430, 30
    inner, y = [], 6
    for x in (0, .25, .5, .75, 1):
        gx = X0 + XW * x
        inner.append(f'<line x1="{gx}" y1="0" x2="{gx}" y2="{len(fams)*RH+6}" stroke="{PAL["bdcard"]}"/>')
        inner.append(_t(gx, len(fams) * RH + 22, f"{x:.2f}".rstrip("0").rstrip(".") or "0", 10.5, PAL["tx3"], anchor="middle"))
    for f, p, r, f1, gn in fams:
        faded = gn < 5
        cy = y + RH / 2
        inner.append(_t(X0 - 10, cy + 4, f, 12.5, PAL["tx3"] if faded else PAL["tx"], anchor="end",
                        weight="400" if faded else "600"))
        inner.append(f'<line x1="{X0 + XW * min(p, r):.1f}" y1="{cy}" x2="{X0 + XW * max(p, r):.1f}" y2="{cy}" '
                     f'stroke="{PAL["bdcard"]}" stroke-width="2"/>')
        op = 0.45 if faded else 1
        inner.append(f'<circle cx="{X0 + XW * p:.1f}" cy="{cy}" r="4" fill="{PAL["gray"]}" opacity="{op}"/>')
        inner.append(f'<circle cx="{X0 + XW * r:.1f}" cy="{cy}" r="4" fill="{PAL["orange"]}" opacity="{op}"/>')
        inner.append(f'<circle cx="{X0 + XW * f1:.1f}" cy="{cy}" r="6.5" fill="{PAL["green"]}" opacity="{op}"/>')
        inner.append(_t(X0 + XW * f1, cy - 10, f"{f1:.2f}", 10.5, PAL["green"], anchor="middle", weight="600"))
        inner.append(_t(X0 + XW + 12, cy + 4, f"n={gn}", 11, PAL["tx3"]))
        y += RH
    h_a = y + 30

    # panel b: exact set-match by evaluation set, nano vs mini
    inner_b, y = [], 6
    X0b, XWb, BWb = 190, 380, 15
    SETLAB = {"pilot": "pilot — representative (n=78)",
              "ext1": "ext 1 — enriched-hard (n=54)",
              "ext2": "ext 2 — out-of-sample (n=54)"}
    for tag, _ in GOLD_SETS:
        inner_b.append(_t(X0b - 10, y + BWb + 4, SETLAB[tag], 11.5, PAL["tx"], anchor="end"))
        for model, color in (("nano", PAL["green"]), ("mini", PAL["gray"])):
            if model not in per_set[tag]:
                continue
            ex, n = per_set[tag][model]
            w = XWb * (ex / n)
            inner_b.append(f'<rect x="{X0b}" y="{y}" width="{w:.1f}" height="{BWb}" rx="3" fill="{color}"/>')
            inner_b.append(_t(X0b + w + 6, y + BWb / 2 + 4,
                              f"{ex/n:.0%} {'gpt-5-nano' if model == 'nano' else 'gpt-5-mini'}",
                              10.5, PAL["tx2"]))
            y += BWb + 4
        y += 14
    h_b = y + 4

    # panel c: the STANCE axis — the overfit-vs-out-of-sample collapse (retraction)
    stance_rows = [("stance on the TUNED gold (128 labels)", 112, 128, PAL["gray"]),
                   ("stance OUT-OF-SAMPLE (ext3, 54 fresh)", 24, 54, PAL["red"])]
    inner_c, y = [], 6
    X0c, XWc, BWc = 320, 260, 15
    for lab, ok, n, color in stance_rows:
        inner_c.append(_t(X0c - 10, y + BWc / 2 + 4, lab, 11.5, PAL["tx"], anchor="end"))
        w = XWc * (ok / n)
        inner_c.append(f'<rect x="{X0c}" y="{y}" width="{w:.1f}" height="{BWc}" rx="3" fill="{color}"/>')
        inner_c.append(_t(X0c + w + 6, y + BWc / 2 + 4, f"{ok/n:.0%}  ({ok}/{n})", 10.5, PAL["tx2"]))
        y += BWc + 6
    inner_c.append(_t(X0c, y + 12, "κ = 0.20; contest precision 0.18 → the 3-way stance field does NOT ship (retracted).",
                      10.5, PAL["red"]))
    h_c = y + 24

    write_static_svg(
        "rights_validation.svg",
        "Rights classifier validation (186-paragraph gold)",
        "Per-family precision, recall and F1 for gpt-5-nano (prompt pv05, codebook v0.3) against the "
        "adjudicated gold: the 78-item pilot plus two keyword-enriched extension batches built to give the "
        "rare CIRIGHTS families statistical power. Gold provenance: LLM-assisted human coding (Liu + Claude "
        "Fable 5 as adjudicating co-coder).",
        [(PAL["green"], "F1"), (PAL["gray"], "precision"), (PAL["orange"], "recall"),
         (None, "faded = gold n < 5")],
        [{"type": "plot", "inner": "".join(inner), "h": h_a},
         {"type": "heading", "text": "Exact family-set agreement by evaluation set — and the escalation test"},
         {"type": "plot", "inner": "".join(inner_b), "h": h_b},
         {"type": "heading", "text": "The stance field: caught overfitting — out-of-sample validation retired it"},
         {"type": "plot", "inner": "".join(inner_c), "h": h_c}],
        "worker's rarity is a corpus finding (4 gold positives across 186 enriched items), not an "
        "instrument gap. gpt-5-mini is WORSE on family sets (ext1 48% vs nano 70%) - families run on "
        "nano pv05. The stance field scored 88% on the gold it was tuned against but only 44% (κ 0.20) "
        "out-of-sample, so it is retracted - the FAMILY findings never used stance and stand. "
        "physical_integrity recall (0.53) is the known residual family weakness (narrated state violence).")


# --------------------------------------------------------------------------- #
HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rights arm — preliminary figures</title>
<style>body{margin:0;background:#f7f6f2;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
.wrap{max-width:820px;margin:0 auto;padding:24px 16px}.fig{margin-bottom:26px}
h1{font-size:22px;color:#1a1a18}p{font-size:13px;color:#5f5e5a;line-height:1.5}
svg{max-width:100%;height:auto}</style></head><body><div class="wrap">
<h1>Rights arm — preliminary figures</h1>
<p>Figures 1–2: Stage-1 preview on a representative pooled slice — 15,549 paragraphs, waves 1+2
(gpt-5-nano pv05, codebook v0.3).
Figure 3: instrument validation vs the 186-item gold. Regenerate: <code>python src/build_fig_rights.py</code>.</p>
__FIGS__
</div></body></html>"""


def write_html(done):
    figs = []
    # rights_contest intentionally omitted: it visualized the retracted stance finding (§3).
    for name in ("rights_gap", "rights_mirror", "rights_validation"):
        p = FIGURES / f"{name}.svg"
        if p.exists():
            figs.append(f'<div class="fig">{p.read_text()}</div>')
    HTML_OUT.write_text(HTML.replace("__FIGS__", "\n".join(figs)))
    print(f"[fig] wrote results/{HTML_OUT.name} ({len(figs)} figures)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fig", choices=["gap", "mirror", "contest", "validation", "all"], default="all")
    a = ap.parse_args()
    done = []
    slice_ready = SLICE_LLM.exists()
    if a.fig in ("validation", "all"):
        fig_validation(); done.append("validation")
    if a.fig in ("gap", "all"):
        if slice_ready: fig_gap(); done.append("gap")
        else: print("[fig] slice results not ready — skipping gap")
    if a.fig in ("mirror", "all"):
        if slice_ready: fig_mirror(); done.append("mirror")
        else: print("[fig] slice results not ready — skipping mirror")
    # 'contest' only builds on explicit request — the stance finding it showed is retracted (ext3).
    if a.fig == "contest":
        if SLICE_STANCE.exists(): fig_contest(); done.append("contest")
        else: print("[fig] stance overlay not ready — skipping contest")
    write_html(done)
