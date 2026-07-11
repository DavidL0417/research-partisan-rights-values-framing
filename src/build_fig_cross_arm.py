"""build_fig_cross_arm.py — the three-arm synthesis figures.

Reuses the values/rights/affected SVG template (build_fig_values) so all four
figure sets read as siblings. Reads ONLY outputs/tables/cross_arm_insights.json
(written by src/cross_arm_insights.py) so the figures can never drift from the
committed numbers.

  fig 1 "flip"     — security's LEFT-RIGHT lean flips sign by issue (diverging bars
                     with outlet-clustered CIs). The pooled "security = right" is an
                     immigration-weighting effect.
  fig 2 "autonomy" — self_direction at the two poles vs the center (LB), per issue.
                     On the body/identity issues the poles CONVERGE above the center.
  fig 3 "drift"    — within immigration, power rises and benevolence falls 2023->2025
                     (both poles): a care -> control reframing. Inset: the naive
                     pooled "security surge" is mostly an issue-mix artifact.

Writes outputs/figures/cross_arm_{flip,autonomy,drift}.svg + results/cross_arm_figures.html

Usage:  python src/build_fig_cross_arm.py [--fig flip|autonomy|drift|all]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402
from build_fig_values import PAL, _t, write_static_svg, FIGURES  # noqa: E402

DATA = config.OUTPUTS_TABLES / "cross_arm_insights.json"
HTML_OUT = config.REPO_ROOT / "results" / "cross_arm_figures.html"
ISSUE_LABEL = {"immigration": "Immigration", "reproductive_rights": "Reproductive rights",
               "lgbtq": "LGBTQ rights"}


def load():
    return json.loads(DATA.read_text())


# --------------------------------------------------------------------------- #
def fig_flip():
    d = load()["security_flip"]
    lo = min(min(r["ci"][0], r["diff"]) for r in d)
    hi = max(max(r["ci"][1], r["diff"]) for r in d)
    span = max(abs(lo), abs(hi)) * 1.18
    X0, XW = 190, 470          # plot area; 0 at center
    CX = X0 + XW / 2
    def X(v): return CX + (v / span) * (XW / 2)
    RH, y = 46, 20
    inner = []
    # axis
    inner.append(f'<line x1="{CX}" y1="6" x2="{CX}" y2="{20 + len(d) * RH - 8}" '
                 f'stroke="{PAL["tx3"]}" stroke-width="1"/>')
    for gx in (-1, -0.5, 0.5, 1):
        v = gx * span
        px = X(v)
        if px < X0 or px > X0 + XW:
            continue
        inner.append(f'<line x1="{px:.1f}" y1="6" x2="{px:.1f}" y2="{20 + len(d) * RH - 12}" '
                     f'stroke="{PAL["bdcard"]}" stroke-dasharray="3 3"/>')
    inner.append(_t(X0, 20 + len(d) * RH + 6, "← LEFT foregrounds security more", 11, PAL["blue"]))
    inner.append(_t(X0 + XW, 20 + len(d) * RH + 6, "more on the RIGHT →", 11, PAL["red"], anchor="end"))
    for r in d:
        cy = y + RH / 2
        # plot toward the side that uses MORE security: diff is L-R, so a bar for a
        # left lean (diff > 0) points LEFT (blue) and a right lean points RIGHT (red)
        v = -r["diff"]
        vlo, vhi = -r["ci"][1], -r["ci"][0]
        col = PAL["blue"] if r["diff"] > 0 else PAL["red"]
        sig = not (r["ci"][0] <= 0 <= r["ci"][1])
        op = "1" if sig else "0.4"
        inner.append(_t(X0 - 14, cy + 4, ISSUE_LABEL[r["issue"]], 12.5, PAL["tx"], anchor="end", weight="600"))
        # bar from center toward the heavier side
        x1, x2 = min(CX, X(v)), max(CX, X(v))
        inner.append(f'<rect x="{x1:.1f}" y="{cy - 9}" width="{x2 - x1:.1f}" height="18" rx="2.5" '
                     f'fill="{col}" opacity="{op}"/>')
        # CI whisker (same orientation as the bar)
        inner.append(f'<line x1="{X(vlo):.1f}" y1="{cy}" x2="{X(vhi):.1f}" y2="{cy}" '
                     f'stroke="{PAL["tx"]}" stroke-width="1.3"/>')
        for e in (vlo, vhi):
            inner.append(f'<line x1="{X(e):.1f}" y1="{cy - 4}" x2="{X(e):.1f}" y2="{cy + 4}" '
                         f'stroke="{PAL["tx"]}" stroke-width="1.3"/>')
        # label: name the heavier side in words, magnitude unsigned; long bars get a
        # centered label above the bar so nothing clips at the plot edge
        side = "left" if r["diff"] > 0 else "right"
        tag = (f"{side} uses more, gap {abs(r['diff']):.2f}  (z={r['z']:+.1f})" if sig
               else "no clear difference")
        if x2 - x1 > 110:
            inner.append(_t((x1 + x2) / 2, cy - 13, tag, 10.5, col if sig else PAL["tx3"],
                            anchor="middle", weight="600"))
        else:
            lx = X(v) + (10 if v > 0 else -10)
            anc = "start" if v > 0 else "end"
            inner.append(_t(lx, cy - 13, tag, 10.5, col if sig else PAL["tx3"], anchor=anc, weight="600"))
        y += RH
    write_static_svg(
        "cross_arm_flip.svg",
        "Security is not a conservative value — its lean flips by issue",
        "Difference in security-value emphasis (Schwartz RES ×1000) between LEFT (L/LC) and RIGHT (R/RC) "
        "outlets, computed WITHIN each issue. Each bar points toward the side that uses more security words "
        "and carries that side's color. Whiskers = 95% CI, outlet-clustered bootstrap. The values-arm "
        "known-groups gate reported security as a right-leaning value overall — but that is an "
        "immigration-weighting effect: immigration (a high-security issue, 53% of left-pole and 59% of "
        "right-pole coverage) dominates the pooled average, and equal-weighting the three issues collapses "
        "the pooled lean from −0.60 to −0.05 (n.s.). Held to one issue, the lean reverses — the left "
        "foregrounds security in reproductive coverage (clinic safety, maternal health, danger).",
        [(PAL["blue"], "leans left"), (PAL["red"], "leans right"),
         (None, "faded = CI crosses 0 (n.s.)")],
        [{"type": "plot", "inner": "".join(inner), "h": y + 30}],
        "Salience of the value, not endorsement. Pooled across the corpus, security leans right (the known-"
        "groups result stands); this figure shows that result is issue-contingent, not a stable value-level "
        "trait. Source: PVD full corpus, 2023–2025. Generated by src/build_fig_cross_arm.py from "
        "outputs/tables/cross_arm_insights.json.")


# --------------------------------------------------------------------------- #
def fig_autonomy():
    d = load()["autonomy"]
    vals = [v for r in d for v in (r["mean_poles"], r["mean_center"])]
    lo, hi = min(vals + [0]), max(vals)
    pad = (hi - lo) * 0.1
    X0, XW = 250, 380
    def X(v): return X0 + (v - (lo - pad)) / ((hi + pad) - (lo - pad)) * XW
    RH, y = 62, 16
    inner = []
    for gx in range(0, 6):
        px = X(gx)
        if px < X0 - 1 or px > X0 + XW + 1:
            continue
        inner.append(f'<line x1="{px:.1f}" y1="6" x2="{px:.1f}" y2="{16 + len(d) * RH - 18}" '
                     f'stroke="{PAL["bdcard"]}" stroke-dasharray="3 3"/>')
        inner.append(_t(px, 16 + len(d) * RH - 4, f"{gx}", 10, PAL["tx3"], anchor="middle"))
    for r in d:
        cy = y + RH / 2 - 6
        sig = not (r["ci"][0] <= 0 <= r["ci"][1])
        op = "1" if sig else "0.4"
        inner.append(_t(X0 - 14, cy + 4, ISSUE_LABEL[r["issue"]], 12.5, PAL["tx"], anchor="end", weight="600"))
        xc, xp = X(r["mean_center"]), X(r["mean_poles"])
        # connector
        inner.append(f'<line x1="{xc:.1f}" y1="{cy}" x2="{xp:.1f}" y2="{cy}" stroke="{PAL["tx3"]}" '
                     f'stroke-width="2.5" opacity="{op}"/>')
        inner.append(f'<circle cx="{xc:.1f}" cy="{cy}" r="5.5" fill="{PAL["gray"]}" opacity="{op}"/>')
        inner.append(f'<circle cx="{xp:.1f}" cy="{cy}" r="6.5" fill="{PAL["orange"]}" opacity="{op}"/>')
        tag = f"poles +{r['diff']:.2f} above center  (z={r['z']:+.1f})" + ("" if sig else "  n.s.")
        inner.append(_t((xc + xp) / 2, cy - 13, tag, 10.5, PAL["tx"] if sig else PAL["tx3"],
                        anchor="middle", weight="600" if sig else "400"))
        y += RH
    write_static_svg(
        "cross_arm_autonomy.svg",
        "On body & identity issues, the poles converge on autonomy — the center opts out",
        "Self-direction (autonomy / freedom / independence) emphasis (RES ×1000): the two partisan POLES "
        "(orange, L+R pooled) vs CENTER / least-biased outlets (gray), within each issue. On reproductive "
        "and LGBTQ coverage — the two fights about the body — both poles foreground autonomy significantly "
        "above the center, even as they oppose on position (left: 'my body, my choice'; right: 'government "
        "overreach / parental & religious freedom'). Immigration is not framed as autonomy by either side, "
        "so there the pattern is absent.",
        [(PAL["orange"], "both poles (L+R)"), (PAL["gray"], "center (least-biased)"),
         (None, "faded = n.s. (immigration)")],
        [{"type": "plot", "inner": "".join(inner), "h": y + 6}],
        "Salience, not endorsement. A rare convergence: the poles reach for the same VALUE while holding "
        "opposite POSITIONS, and only on the two identity/body controversies. Source: PVD full corpus, "
        "2023–2025. Generated by src/build_fig_cross_arm.py from outputs/tables/cross_arm_insights.json.")


# --------------------------------------------------------------------------- #
def fig_drift():
    d = load()["drift"]
    ser = d["series"]
    YEARS = ["2023", "2024", "2025"]
    PANELS = [("power", "Power / control"), ("benevolence", "Benevolence / care")]
    allv = [ser[v][p][y] for v, _ in PANELS for p in ("L", "R") for y in YEARS]
    lo, hi = min(allv), max(allv)
    pad = (hi - lo) * 0.15
    PW, PGAP, PX0, PTOP, PH = 300, 40, 40, 34, 150
    def Y(v): return PTOP + (hi + pad - v) / ((hi + pad) - (lo - pad)) * PH
    inner = []
    for pi, (val, label) in enumerate(PANELS):
        px0 = PX0 + pi * (PW + PGAP)
        def Xp(j, px0=px0): return px0 + 44 + j * ((PW - 70) / 2)
        inner.append(_t(px0 + PW / 2, 16, label, 13, PAL["tx"], anchor="middle", weight="600"))
        # zero line + frame
        inner.append(f'<line x1="{px0 + 30}" y1="{Y(0):.1f}" x2="{px0 + PW - 8}" y2="{Y(0):.1f}" '
                     f'stroke="{PAL["bdcard"]}"/>')
        inner.append(_t(px0 + 26, Y(0) + 3, "0", 9, PAL["tx3"], anchor="end"))
        for j, yr in enumerate(YEARS):
            inner.append(_t(Xp(j), PTOP + PH + 16, "'" + yr[2:], 10, PAL["tx3"], anchor="middle"))
        for pole, color in (("L", PAL["blue"]), ("R", PAL["red"])):
            pts = [(Xp(j), Y(ser[val][pole][yr])) for j, yr in enumerate(YEARS)]
            inner.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" '
                         f'fill="none" stroke="{color}" stroke-width="2.5"/>')
            for x, yv in pts:
                inner.append(f'<circle cx="{x:.1f}" cy="{yv:.1f}" r="3.6" fill="{color}"/>')
            # end labels
            inner.append(_t(pts[-1][0] + 7, pts[-1][1] + 4, "L" if pole == "L" else "R", 10.5, color, weight="600"))
    # composition inset strip (bottom)
    yb = PTOP + PH + 42
    comp = d["issue_mix_by_year"]
    inner.append(_t(PX0, yb, "Why the naïve reading misleads:", 11.5, PAL["tx"], weight="600"))
    inner.append(_t(PX0, yb + 17,
                    f"the corpus shifts to immigration ({comp['2023']['immigration']:.0%} → "
                    f"{comp['2025']['immigration']:.0%} of coverage, 2023→2025), a high-security issue.",
                    11, PAL["tx2"]))
    naive = d["security_naive_pooled"]; wi = d["security_within_immigration"]
    inner.append(_t(PX0, yb + 37,
                    f"So pooled security 'surges' ({naive['2023']:+.1f}→{naive['2025']:+.1f}) — but held "
                    f"to immigration it is flat ({wi['2023']:+.1f}→{wi['2025']:+.1f}). The real shift is above.",
                    11, PAL["tx2"]))
    imm = d["immigration"]
    def zof(val, pole): return next(r["z"] for r in imm[val] if r["pole"] == pole)
    write_static_svg(
        "cross_arm_drift.svg",
        "Immigration's register shifted from care to control, 2023 → 2025",
        "Within immigration coverage (issue held fixed, so this is not a composition shift): mean emphasis "
        "on POWER / dominance and BENEVOLENCE / care (RES ×1000) by year, for LEFT (blue) and RIGHT (red) "
        f"outlets. Across the Biden→Trump election transition BOTH poles move together — power up (L z="
        f"{zof('power','L'):+.1f}, R z={zof('power','R'):+.1f}), care down (L z={zof('benevolence','L'):+.1f}, "
        f"R z={zof('benevolence','R'):+.1f}) — toward an enforcement frame.",
        [(PAL["blue"], "left outlets"), (PAL["red"], "right outlets")],
        [{"type": "plot", "inner": "".join(inner), "h": yb + 50}],
        "Salience, not endorsement. Method note: this is why within-issue conditioning matters — the "
        "corpus-wide security trend is an artifact of the immigration share rising; the genuine diachronic "
        "signal is the power/benevolence rotation shown here. Source: PVD full corpus, 2023–2025. "
        "Generated by src/build_fig_cross_arm.py from outputs/tables/cross_arm_insights.json.")


# --------------------------------------------------------------------------- #
def fig_spread():
    """The readable draft's §5.2/§5.7 figure: for each issue, two stacked bars
    (left / right outlets) of WHO the rights coverage centers. Shows the left's
    one-big-block focus vs the right's spread — and that on immigration the only
    thing the right adds is the abstract public/state (drawn faded + dashed)."""
    cp = {r["issue"]: r["composition"] for r in load()["counter_protagonist"]}
    ORDER = ["reproductive_rights", "lgbtq", "immigration"]
    TITLE = {"reproductive_rights": "Abortion", "lgbtq": "LGBTQ rights", "immigration": "Immigration"}
    COLORS = {"status_based": "#8a5a2f", "characteristics_not_tolerated": "#33608f",
              "vulnerable_situations": "#2f6f4f", "unborn": "#a04545",
              "public_state": "#6b5b8f", "affiliation_based": "#b08a2e"}
    REST = "#cfccc3"
    # in-segment names; status_based is the same category but holds different people per issue
    def seg_name(issue, party):
        if party == "status_based":
            return {"reproductive_rights": "women", "lgbtq": "parents & girls"}.get(issue)
        return {"vulnerable_situations": "migrants", "characteristics_not_tolerated": "LGBTQ people",
                "unborn": "the unborn", "public_state": "public/state"}.get(party)

    X0, XW, BH, BGAP, HGAP = 170, 550, 24, 8, 26
    inner, y = [], 4
    for issue in ORDER:
        inner.append(_t(24, y + 13, TITLE[issue], 13.5, PAL["tx"], weight="600"))
        y += 22
        for pole in ("left", "right"):
            comp = cp[issue][pole]
            inner.append(_t(X0 - 10, y + BH / 2 + 4, f"{pole} outlets", 11.5, PAL["tx2"], anchor="end"))
            x = X0
            # key parties by share desc, then everything else pooled
            keyed = [(p, s) for p, s in comp.items() if p in COLORS]
            rest = sum(s for p, s in comp.items() if p not in COLORS)
            for party, sh in keyed + [("_rest", rest)]:
                w = XW * sh
                if w < 0.5:
                    continue
                if party == "_rest":
                    inner.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{BH}" fill="{REST}"/>')
                elif party == "public_state":  # the abstraction: faded + dashed
                    inner.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{BH}" '
                                 f'fill="{COLORS[party]}" fill-opacity="0.42"/>')
                    inner.append(f'<rect x="{x + 0.75:.1f}" y="{y + 0.75}" width="{max(w - 1.5, 0):.1f}" '
                                 f'height="{BH - 1.5}" fill="none" stroke="{COLORS[party]}" '
                                 f'stroke-width="1.2" stroke-dasharray="4 3"/>')
                else:
                    inner.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{BH}" fill="{COLORS[party]}"/>')
                # in-segment labels
                name = seg_name(issue, party)
                pct = f"{sh:.0%}"
                dark = party in ("_rest", "public_state")
                tc = PAL["tx"] if dark else "#fff"
                if name and sh >= 0.10 and w >= len(name) * 6.2 + 38:
                    inner.append(_t(x + w / 2, y + BH / 2 + 4, f"{name}  {pct}", 10.5, tc,
                                    anchor="middle", weight="600"))
                elif name and sh >= 0.10 and w >= len(name) * 6.2 + 6:
                    inner.append(_t(x + w / 2, y + BH / 2 + 4, name, 10.5, tc, anchor="middle", weight="600"))
                elif sh >= 0.06 and w >= 30:
                    inner.append(_t(x + w / 2, y + BH / 2 + 4, pct, 10, tc, anchor="middle"))
                x += w
            y += BH + BGAP
        y += HGAP - BGAP
    write_static_svg(
        "cross_arm_spread.svg",
        "One main character or a crowd: who each side's coverage is about",
        "For each issue, the mix of people that left- and right-leaning outlets put at the center of their "
        "rights coverage (share of paragraphs that make a rights claim). On abortion and LGBTQ rights the "
        "left's bar is dominated by one group, while the right keeps that group and adds its own: the unborn "
        "child, and parents & girls. On immigration the two bars look almost identical — the only thing the "
        "right adds is the public and the state (drawn faded and dashed), which is an abstraction rather "
        "than a person. That missing human counter-character is why immigration never shows the pattern the "
        "other two issues do.",
        [(COLORS["affiliation_based"], "professions & religious groups"),
         ("#c2bad4", "the public & the state (faded = not a person)"), (REST, "everyone else")],
        [{"type": "plot", "inner": "".join(inner), "h": y + 2}],
        "The brown category is the same underlying label (status groups) in both issues; we name each bar's "
        "segment by who actually fills it there — women in abortion coverage, parents/children/girls in LGBTQ "
        "coverage (per the evidence words). Who is centered, not who is supported. 6,345 rights-claiming "
        "paragraphs from the pooled representative slice. Generated by src/build_fig_cross_arm.py from "
        "outputs/tables/cross_arm_insights.json.")


# --------------------------------------------------------------------------- #
def fig_dilution():
    """§5.3's 'averaged away', drawn: the right's tradition signal lives in a small
    pile of coverage (the unborn + religious/affiliation groups); the big pile is
    flat, so the pole-level average lands next to the big pile."""
    d = load()["tradition_dilution"]["right"]
    sh = d["share_carriers"]
    pts = [("Stories centering the unborn or religious groups", sh, d["tradition_carriers"]),
           ("Everything else the right publishes", 1 - sh, d["tradition_rest"])]
    avg = d["tradition_overall"]
    vals = [v for _, _, v in pts] + [avg, 0]
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.18
    X0, XW = 40, 640
    def X(v): return X0 + (v - (lo - pad)) / ((hi + pad) - (lo - pad)) * XW
    inner = []
    ROWY = {0: 66, 1: 136}
    # axis with zero tick
    axy = 196
    inner.append(f'<line x1="{X0}" y1="{axy}" x2="{X0 + XW}" y2="{axy}" stroke="{PAL["bdcard"]}"/>')
    for v in (0,):
        inner.append(f'<line x1="{X(v):.1f}" y1="{axy - 4}" x2="{X(v):.1f}" y2="{axy + 4}" '
                     f'stroke="{PAL["tx3"]}"/>')
        inner.append(_t(X(v), axy - 8, "corpus average", 10, PAL["tx3"], anchor="end"))
    inner.append(_t(X0, axy + 16, "← less tradition", 10, PAL["tx3"]))
    inner.append(_t(X0 + XW, axy + 16, "more tradition →", 10, PAL["tx3"], anchor="end"))
    # the pole average: dashed line through both rows
    inner.append(f'<line x1="{X(avg):.1f}" y1="30" x2="{X(avg):.1f}" y2="{axy - 2}" '
                 f'stroke="{PAL["tx"]}" stroke-width="1.4" stroke-dasharray="5 4"/>')
    inner.append(_t(X(avg) + 8, 26, "the average the values arm saw", 10.5, PAL["tx"], weight="600"))
    inner.append(_t(X(avg) + 8, 40, "(lands next to the big pile → reads as 'no tradition lean')",
                    10, PAL["tx2"]))
    # the two piles: dot area = share of coverage
    for i, (label, share, val) in enumerate(pts):
        cy = ROWY[i]
        r = (share ** 0.5) * 46
        col = PAL["red"]
        inner.append(f'<circle cx="{X(val):.1f}" cy="{cy}" r="{r:.1f}" fill="{col}" '
                     f'fill-opacity="{0.85 if i == 0 else 0.35}"/>')
        # the carrier dot sits at the right edge: label it to the LEFT so nothing clips
        anc = "end" if i == 0 else "middle"
        lx = X(val) - r - 10 if i == 0 else X(val)
        ly = cy - 4 if i == 0 else cy - r - 22
        inner.append(_t(lx, ly, f"{label}", 11.5, PAL["tx"], anchor=anc, weight="600"))
        inner.append(_t(lx, ly + 15,
                        f"{share:.0%} of the right's rights coverage · tradition {val:+.1f}",
                        10.5, PAL["tx2"], anchor=anc))
    write_static_svg(
        "cross_arm_dilution.svg",
        "Tradition was never missing from the right — it was averaged away",
        "Right-leaning outlets' rights coverage, split into two piles. Dot position = tradition-value "
        "emphasis (Schwartz RES ×1000, 0 = corpus average); dot area = the pile's share of the right's "
        "rights-claiming paragraphs. The small pile (stories centering the unborn or religious and "
        "professional groups) sits far up the tradition scale; the big pile (everything else: migrants, "
        "women, LGBTQ people, the public) sits at the corpus average. A pole-level average weights the "
        "piles by size, so it lands next to the big flat pile — which is why the values arm, averaging "
        "over all right coverage at once, could not confirm a tradition lean.",
        [(PAL["red"], "the right's coverage (dot area = share)"),
         (None, "dashed line = pole-level average")],
        [{"type": "plot", "inner": "".join(inner), "h": 224}],
        "Slice paragraphs joined to article-level PVD tradition scores; raw pooled shares (population "
        "weighting moves shares ≤4pp, affected-arm audit). Salience, not endorsement. Generated by "
        "src/build_fig_cross_arm.py from outputs/tables/cross_arm_insights.json (block 8).")


# --------------------------------------------------------------------------- #
HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cross-arm synthesis — figures</title>
<style>body{margin:0;background:#f7f6f2;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
.wrap{max-width:820px;margin:0 auto;padding:24px 16px}.fig{margin-bottom:26px}
h1{font-size:22px;color:#1a1a18}p{font-size:13px;color:#5f5e5a;line-height:1.5}
svg{max-width:100%;height:auto}</style></head><body><div class="wrap">
<h1>Cross-arm synthesis — figures</h1>
<p>Joining the three instruments (values / rights / affected party) on the article &amp; paragraph key.
All numbers regenerated by <code>python src/cross_arm_insights.py</code>; figures by
<code>python src/build_fig_cross_arm.py</code>. Salience, not endorsement.</p>
__FIGS__
</div></body></html>"""


def write_html():
    figs = []
    for name in ("cross_arm_spread", "cross_arm_flip", "cross_arm_dilution",
                 "cross_arm_autonomy", "cross_arm_drift"):
        p = FIGURES / f"{name}.svg"
        if p.exists():
            figs.append(f'<div class="fig">{p.read_text()}</div>')
    HTML_OUT.write_text(HTML.replace("__FIGS__", "\n".join(figs)))
    print(f"[fig] wrote results/{HTML_OUT.name} ({len(figs)} figures)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fig", choices=["spread", "flip", "dilution", "autonomy", "drift", "all"],
                    default="all")
    a = ap.parse_args()
    if a.fig in ("spread", "all"):
        fig_spread()
    if a.fig in ("flip", "all"):
        fig_flip()
    if a.fig in ("dilution", "all"):
        fig_dilution()
    if a.fig in ("autonomy", "all"):
        fig_autonomy()
    if a.fig in ("drift", "all"):
        fig_drift()
    write_html()
