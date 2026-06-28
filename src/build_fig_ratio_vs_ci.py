"""
build_fig_ratio_vs_ci.py — the "two lenses" companion panel for the known-groups
result (paper §5.3).

It puts the two views of the SAME four gate values side by side so the apparent
paradox is visible at a glance:
  LEFT panel  — aggregate rate ratio (frequency-weighted), the "how lopsided it
                looks" view. Reproduces the per-value bars of
                results/pvd_word_partisan_lean.html EXACTLY (same plr formula).
  RIGHT panel — Δ(left−right) mean RES with the 95% cluster-bootstrap CI, the
                "how reliable it is" view. Tradition's whisker is the only one
                that crosses zero.

Punchline the figure makes self-evident: tradition has the LONGEST ratio bar
(1.19×) yet the ONLY interval crossing zero — a big ratio resting on a few
religious-right outlets, vs universalism's smaller-but-distributed lean.

Reads ONLY committed canonical outputs (no hardcoded stats):
  outputs/figures/pvd_word_skew.json   -> meta.TL/TR + per-word counts (ratios)
  outputs/tables/pvd_inference.json     -> per-value diff / 95% CI / d / holds

Emits a STATIC SVG (so it embeds inline in the markdown paper) + an openable
self-contained HTML wrapper:
  outputs/figures/values_ratio_vs_ci.svg
  results/values_ratio_vs_ci.html

Usage:  python src/build_fig_ratio_vs_ci.py
"""
from __future__ import annotations

import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

SKEW_JSON = config.OUTPUTS_FIGURES / "pvd_word_skew.json"
INFER_JSON = config.OUTPUTS_TABLES / "pvd_inference.json"
OUT_SVG = config.OUTPUTS_FIGURES / "values_ratio_vs_ci.svg"
OUT_HTML = config.REPO_ROOT / "results" / "values_ratio_vs_ci.html"

# the four known-groups gate values, with their dictionary codes
GATE = [("universalism", "UN"), ("benevolence", "BE"), ("security", "SE"), ("tradition", "TR")]

# palette chosen to read on a white card (markdown renders SVG on the page's bg,
# so the card carries its own white fill — legible in light OR dark viewers)
BLUE, RED, GRAY = "#2563eb", "#dc2626", "#9ca3af"
AMBER, INK, SUB = "#b45309", "#1f2937", "#6b7280"
LINE, CARD, BORDER = "#cbd5e1", "#ffffff", "#e5e7eb"
FONT = ("font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,"
        "sans-serif")


def value_ratios():
    """Per-value aggregate rate ratio, identical to the published word-skew figure."""
    d = json.loads(SKEW_JSON.read_text())
    TL, TR = d["meta"]["TL"], d["meta"]["TR"]
    agg = {}
    for w, code, cl, cr in d["rows"]:
        a = agg.setdefault(code, [0, 0])
        a[0] += cl
        a[1] += cr
    out = {}
    for _name, code in GATE:
        L, R = agg[code]
        plr = math.log2((L / TL) / (R / TR))      # >0 = left-leaning
        out[code] = {"plr": plr, "ratio": 2 ** abs(plr), "side": "left" if plr > 0 else "right"}
    return out


def value_stats():
    d = json.loads(INFER_JSON.read_text())
    return {v["value"]: v for v in d["values"]}


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def main():
    ratios = value_ratios()
    stats = value_stats()

    rows = []
    for name, code in GATE:
        r, s = ratios[code], stats[name]
        rows.append({"name": name, "code": code, "ratio": r["ratio"], "side": r["side"],
                     "diff": s["diff"], "lo": s["lo"], "hi": s["hi"], "d": s["d"],
                     "holds": s["holds"]})
    rows.sort(key=lambda x: -abs(x["ratio"] - 1))   # biggest ratio on top

    # ---- geometry ----
    W, H = 980, 520
    name_x = 38                       # right-aligned value labels end here + width
    PA_C, PA_HALF = 360, 132          # panel A (ratio) center + half-width
    PB_C, PB_HALF = 758, 158          # panel B (CI) center + half-width
    row_top, rowH = 168, 56
    n = len(rows)
    row_bot = row_top + n * rowH
    cy = [row_top + i * rowH + rowH / 2 for i in range(n)]

    dev_max = max(abs(x["ratio"] - 1) for x in rows) * 1.12            # ratio scale
    sA = PA_HALF / dev_max
    ci_max = max(max(abs(x["lo"]), abs(x["hi"])) for x in rows) * 1.12  # CI scale (RES units)
    sB = PB_HALF / ci_max

    P = []
    P.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
             f'font-family="sans-serif" role="img">')
    P.append(f'<rect x="0" y="0" width="{W}" height="{H}" rx="14" fill="{CARD}" stroke="{BORDER}"/>')

    def text(x, y, s, size, fill, anchor="start", weight="400", style=""):
        P.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
                 f'text-anchor="{anchor}" style="{FONT};font-weight:{weight};{style}">{esc(s)}</text>')

    # ---- titles ----
    text(38, 40, "Two lenses on the same four values", 21, INK, weight="600")
    text(38, 63, "Why the most lopsided value (tradition) is the one we cannot confirm — "
                 "significance is not bar length.", 13.5, SUB)

    # ---- panel headers ----
    text(PA_C, 104, "How lopsided it looks", 14, INK, "middle", "600")
    text(PA_C, 123, "aggregate usage — rate ratio", 12, SUB, "middle")
    text(PB_C, 104, "How reliable it is", 14, INK, "middle", "600")
    text(PB_C, 123, "left−right emphasis — 95% CI (clustered by outlet)", 12, SUB, "middle")

    # side hints under each panel header
    text(PA_C - 14, 142, "← left", 11, BLUE, "end")
    text(PA_C + 14, 142, "right →", 11, RED, "start")
    text(PB_C - 14, 142, "← left", 11, BLUE, "end")
    text(PB_C + 14, 142, "right →", 11, RED, "start")

    # ---- center reference lines ----
    for cx in (PA_C, PB_C):
        P.append(f'<line x1="{cx}" y1="{row_top-6}" x2="{cx}" y2="{row_bot+2}" '
                 f'stroke="{LINE}" stroke-width="1.5"/>')
    text(PA_C, row_bot + 20, "1.0×  (no lean)", 11, SUB, "middle")
    text(PB_C, row_bot + 20, "0  (no difference)", 11, SUB, "middle")

    # ---- rows ----
    for i, row in enumerate(rows):
        y = cy[i]
        col = BLUE if row["side"] == "left" else RED
        # value name (shared gutter)
        text(name_x + 122, y - 2, row["name"], 14.5, INK, "end", "600")
        sig = "holds" if row["holds"] else "n.s."
        text(name_x + 122, y + 15, f"d = {row['d']:+.2f}", 11, SUB, "end")

        # --- panel A: ratio bar ---
        dev = (row["ratio"] - 1)
        ln = abs(dev) * sA
        if row["side"] == "left":
            bx, bw = PA_C - ln, ln
            lbl_x, anch = PA_C - ln - 8, "end"
        else:
            bx, bw = PA_C, ln
            lbl_x, anch = PA_C + ln + 8, "start"
        P.append(f'<rect x="{bx:.1f}" y="{y-11:.1f}" width="{bw:.1f}" height="22" rx="3" '
                 f'fill="{col}" opacity="0.9"/>')
        text(lbl_x, y + 4, f"{row['ratio']:.2f}× {row['side']}", 12.5, col, anch, "600")

        # --- panel B: point + CI whisker (screen offset = −diff so sides match panel A) ---
        x_pt = PB_C - row["diff"] * sB
        x_lo = PB_C - row["hi"] * sB      # CI endpoints flip with the negation
        x_hi = PB_C - row["lo"] * sB
        wcol = col if row["holds"] else GRAY
        dash = "" if row["holds"] else ' stroke-dasharray="4 3"'
        P.append(f'<line x1="{x_lo:.1f}" y1="{y}" x2="{x_hi:.1f}" y2="{y}" '
                 f'stroke="{wcol}" stroke-width="2.4"{dash}/>')
        for xc in (x_lo, x_hi):           # end caps
            P.append(f'<line x1="{xc:.1f}" y1="{y-6}" x2="{xc:.1f}" y2="{y+6}" '
                     f'stroke="{wcol}" stroke-width="2.4"/>')
        if row["holds"]:
            P.append(f'<circle cx="{x_pt:.1f}" cy="{y}" r="6" fill="{wcol}"/>')
            text(x_hi + 10 if row["side"] == "right" else x_lo - 10, y + 4,
                 "CI excludes 0", 11, SUB, "start" if row["side"] == "right" else "end")
        else:
            P.append(f'<circle cx="{x_pt:.1f}" cy="{y}" r="6" fill="{CARD}" '
                     f'stroke="{AMBER}" stroke-width="2.2"/>')
            text(x_hi + 10, y + 4, "CI crosses 0 → n.s.", 11.5, AMBER, "start", "600")

    # ---- takeaway caption ----
    capy = row_bot + 48
    P.append(f'<line x1="38" y1="{capy-22}" x2="{W-38}" y2="{capy-22}" stroke="{BORDER}"/>')
    text(38, capy, "Tradition shows the largest ratio (1.19×) yet the only CI that crosses zero — its lean "
                   "rests on a few", 12.5, INK)
    text(38, capy + 19, "religious-right outlets, so it fails outlet clustering. Universalism is smaller "
                        "(1.05×) but spread across", 12.5, INK)
    text(38, capy + 38, "hundreds of outlets, so its CI clears zero.  Read the ratio for direction, the "
                        "clustered CI for confidence.", 12.5, INK)
    P.append("</svg>")
    svg = "\n".join(P)

    OUT_SVG.parent.mkdir(parents=True, exist_ok=True)
    OUT_SVG.write_text(svg, encoding="utf-8")

    html = (f"<!doctype html><meta charset='utf-8'><title>Two lenses — ratio vs. CI</title>"
            f"<body style='margin:0;background:#0b0f17;display:flex;justify-content:center;"
            f"padding:32px;{FONT}'><div style='max-width:1020px;width:100%'>{svg}</div></body>")
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")

    print("[ratio-vs-ci] gate values (sorted by |ratio−1|):")
    for row in rows:
        print(f"  {row['name']:13} ratio={row['ratio']:.3f}× {row['side']:5}  "
              f"diff={row['diff']:+.5f}  CI[{row['lo']:+.5f},{row['hi']:+.5f}]  "
              f"{'HOLDS' if row['holds'] else 'n.s. (crosses 0)'}")
    print(f"[ratio-vs-ci] wrote {OUT_SVG.relative_to(config.REPO_ROOT)}")
    print(f"[ratio-vs-ci] wrote {OUT_HTML.relative_to(config.REPO_ROOT)}")


if __name__ == "__main__":
    main()
