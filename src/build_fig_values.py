"""
build_fig_values.py — the two headline figures for the values arm.

  results/values_knowngroups.html  — forest plot of the LEFT-RIGHT difference in
     value emphasis (RES) per Schwartz value, with cluster-bootstrap 95% CIs and a
     0-line, so "3/4 hold, tradition's CI crosses 0" is visible; plus a small
     per-issue panel showing the leans are issue-driven (universalism the constant).
     Source: outputs/tables/pvd_inference.json (src/pvd_inference.py).

  results/values_stance.html — stacked bars of the LLM stance audit (endorse /
     oppose-critique / neutral-reference / exclude) overall and per value x pole,
     showing ~2/3 of PVD value-counts carry no endorsement ("emphasis, not advocacy").
     Source: data/pilot/stance_audit_llm_*.json + stance_audit_instances.json.

Each figure is emitted TWICE from the same plotting code (so they can't drift):
  - a self-contained interactive HTML (own light/dark theme) in results/, and
  - a static, light-palette SVG in outputs/figures/ that embeds inline in the
    markdown paper (renderers strip CSS vars / JS, so the HTML can't inline).

Usage:  python src/build_fig_values.py
"""
from __future__ import annotations

import glob
import json
import pathlib
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

INF = config.OUTPUTS_TABLES / "pvd_inference.json"
AUDIT = sorted(glob.glob(str(config.REPO_ROOT / "data" / "pilot" / "stance_audit_llm_*zeroshot.json")))
AUDIT_INST = config.REPO_ROOT / "data" / "pilot" / "stance_audit_instances.json"
RESULTS = config.REPO_ROOT / "results"
FIGURES = config.OUTPUTS_FIGURES
VALUES = ["universalism", "benevolence", "security", "tradition", "conformity"]
HEAD = ["universalism", "benevolence", "security", "tradition"]
ISSUES = ["immigration", "reproductive_rights", "lgbtq"]

SHELL = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>__T__</title>
<style>
:root{--font:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
 --bg:#f7f6f2;--card:#fff;--tx:#1a1a18;--tx2:#5f5e5a;--tx3:#8a897f;--bd:rgba(0,0,0,.14);
 --blue:#378ADD;--red:#E24B4A;--green:#3a9e5c;--orange:#E0883a;--gray:#9a988f;--excl:#cfccc3;}
@media(prefers-color-scheme:dark){:root{--bg:#1d1d1b;--card:#2a2a27;--tx:#ededeb;--tx2:#b4b2a9;
 --tx3:#888780;--bd:rgba(255,255,255,.16);--excl:#54514a;}}
html,body{margin:0;background:var(--bg);color:var(--tx);font-family:var(--font)}
.wrap{max-width:780px;margin:0 auto;padding:26px 20px 60px}
h1{font-size:21px;font-weight:600;margin:0 0 4px}.sub{font-size:13.5px;color:var(--tx2);line-height:1.6;margin:0 0 12px}
.lg{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:12.5px;color:var(--tx2);margin:4px 0 6px}
.sw{width:11px;height:11px;border-radius:2px;display:inline-block;vertical-align:-1px;margin-right:5px}
.foot{font-size:12px;color:var(--tx3);margin-top:18px;line-height:1.6}
svg text{fill:var(--tx)}
</style></head><body><div class="wrap">
<h1>__T__</h1><p class="sub">__S__</p>__LG____BODY__<p class="foot">__F__</p></div></body></html>"""

# concrete light palette mirroring :root, for the static (markdown-embeddable) SVG
PAL = {"bg": "#f7f6f2", "card": "#fff", "tx": "#1a1a18", "tx2": "#5f5e5a", "tx3": "#8a897f",
       "bd": "rgba(0,0,0,0.14)", "bdcard": "#e5e7eb", "blue": "#378ADD", "red": "#E24B4A",
       "green": "#3a9e5c", "orange": "#E0883a", "gray": "#9a988f", "excl": "#cfccc3"}
FONT = ("font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,"
        "sans-serif")


def esc(s): return str(s).replace("&", "&amp;").replace("<", "&lt;")


def static(s):
    """Resolve var(--X) -> concrete hex so the SVG renders standalone (as an <img>)."""
    return re.sub(r"var\(--([a-z0-9]+)\)", lambda m: PAL.get(m.group(1), "#000"), s)


def plain(s):
    """Strip the limited inline HTML used in sub/foot so it can be SVG <text>."""
    s = re.sub(r"</?(b|i)>", "", s)
    return s.replace("&amp;", "&").replace("&nbsp;", " ")


def wrap(s, n):
    out, line = [], ""
    for w in s.split():
        if line and len(line) + 1 + len(w) > n:
            out.append(line)
            line = w
        else:
            line = (line + " " + w) if line else w
    if line:
        out.append(line)
    return out


def _t(x, y, s, size, fill, anchor="start", weight="400"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'style="{FONT};font-weight:{weight}">{esc(s)}</text>')


def write_static_svg(fname, title, sub, legend, blocks, foot):
    """Assemble a self-contained light-palette SVG: title, sub, legend, plot blocks, footer.
    blocks: list of {"type":"plot","inner":str,"h":int} | {"type":"heading","text":str}."""
    PADX, W, CW = 24, 768, 720
    out, y = [], 34
    out.append(_t(PADX, y, title, 19, PAL["tx"], weight="600"))
    for ln in wrap(plain(sub), 96):
        y += 18
        out.append(_t(PADX, y, ln, 12.5, PAL["tx2"]))
    # legend strip
    y += 26
    lx = PADX
    for color, label in legend:
        if color:
            out.append(f'<rect x="{lx}" y="{y-10}" width="11" height="11" rx="2" fill="{color}"/>')
            out.append(_t(lx + 16, y, label, 12, PAL["tx2"]))
            lx += 16 + 8 + len(label) * 6.7 + 16
        else:
            out.append(_t(lx, y, label, 12, PAL["tx3"]))
            lx += len(label) * 6.4 + 20
    # blocks
    for b in blocks:
        if b["type"] == "heading":
            y += 26
            out.append(_t(PADX, y, b["text"], 14, PAL["tx"], weight="600"))
            y += 4
        else:
            h = b["h"]
            y += 8
            out.append(f'<svg x="{PADX}" y="{y}" width="{CW}" height="{h}" '
                       f'viewBox="0 0 {CW} {h}">{static(b["inner"])}</svg>')
            y += h
    # footer
    y += 18
    out.append(f'<line x1="{PADX}" y1="{y}" x2="{W-PADX}" y2="{y}" stroke="{PAL["bdcard"]}"/>')
    for ln in wrap(plain(foot), 116):
        y += 16
        out.append(_t(PADX, y, ln, 11, PAL["tx3"]))
    y += 16
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {y}" '
           f'font-family="sans-serif" role="img">'
           f'<rect x="0" y="0" width="{W}" height="{y}" rx="14" fill="#fff" '
           f'stroke="{PAL["bdcard"]}"/>' + "".join(out) + "</svg>")
    FIGURES.mkdir(parents=True, exist_ok=True)
    (FIGURES / fname).write_text(svg, encoding="utf-8")
    print(f"[fig] wrote outputs/figures/{fname}")


def fig_knowngroups():
    d = json.loads(INF.read_text())
    order = ["universalism", "benevolence", "self_direction", "stimulation",
             "security", "conformity", "tradition", "power", "achievement", "hedonism"]
    byv = {v["value"]: v for v in d["values"]}
    rows = [byv[v] for v in order if v in byv]
    # plot RIGHT-minus-LEFT so right-leaning sits on the RIGHT of the screen (normal political axis)
    plos = [-r["hi"] for r in rows]; phis = [-r["lo"] for r in rows]
    dmin = min(plos + [0]); dmax = max(phis + [0]); pad = (dmax - dmin) * 0.12
    lo, hi = dmin - pad, dmax + pad
    Xl, Xr = 168, 690
    def X(x): return Xl + (x - lo) / (hi - lo) * (Xr - Xl)
    rh, y0 = 27, 72
    H = y0 + len(rows) * rh + 30
    fs = []   # forest inner content (no <svg> wrapper, so both emitters can wrap it)
    import math
    step = 0.0005
    t = math.ceil(lo / step) * step
    while t <= hi + 1e-9:
        x = X(t)
        fs.append(f'<line x1="{x:.1f}" y1="{y0-18}" x2="{x:.1f}" y2="{y0+len(rows)*rh-6}" '
                  f'style="stroke:var(--bd);stroke-width:{1 if abs(t)<1e-9 else 0.5};'
                  f'{"" if abs(t)<1e-9 else "stroke-dasharray:3 3"}"/>')
        fs.append(f'<text x="{x:.1f}" y="{y0-22}" text-anchor="middle" font-size="10" fill="var(--tx3)">{t:+.4f}</text>')
        t += step
    fs.append(f'<text x="{X(lo)+4:.1f}" y="{y0+len(rows)*rh+18}" font-size="11" fill="var(--blue)">← favors LEFT</text>')
    fs.append(f'<text x="{X(hi)-4:.1f}" y="{y0+len(rows)*rh+18}" text-anchor="end" font-size="11" fill="var(--red)">favors RIGHT →</text>')
    for i, r in enumerate(rows):
        y = y0 + i * rh + rh / 2
        head = r["value"] in HEAD
        col = "var(--blue)" if r["diff"] > 0 else "var(--red)"
        crosses = r["lo"] <= 0 <= r["hi"]
        op = "0.35" if crosses else "1"
        fs.append(f'<text x="158" y="{y+4:.0f}" text-anchor="end" font-size="{12.5 if head else 11.5}" '
                  f'font-weight="{600 if head else 400}" fill="{"var(--tx)" if head else "var(--tx2)"}">{esc(r["value"])}</text>')
        fs.append(f'<line x1="{X(-r["hi"]):.1f}" y1="{y:.1f}" x2="{X(-r["lo"]):.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="2" opacity="{op}"/>')
        for e in (-r["hi"], -r["lo"]):
            fs.append(f'<line x1="{X(e):.1f}" y1="{y-4:.1f}" x2="{X(e):.1f}" y2="{y+4:.1f}" stroke="{col}" stroke-width="2" opacity="{op}"/>')
        fs.append(f'<circle cx="{X(-r["diff"]):.1f}" cy="{y:.1f}" r="4.5" fill="{col}" opacity="{op}"/>')
        if head:
            mark = "✓" if r["holds"] else "n.s."
            mc = "var(--green)" if r["holds"] else "var(--tx3)"
            fs.append(f'<text x="715" y="{y+4:.0f}" text-anchor="end" font-size="11" fill="{mc}">{mark}</text>')
    forest = "".join(fs)

    # per-issue panel
    wi = d["within_issue"]
    gw, gx0, gy0 = 150, 200, 24
    GH = gy0 + len(HEAD) * 26 + 24
    gs = []
    for j, iss in enumerate(ISSUES):
        gs.append(f'<text x="{gx0+gw*j+gw/2:.0f}" y="14" text-anchor="middle" font-size="11" fill="var(--tx2)">{iss.split("_")[0]}</text>')
    for i, v in enumerate(HEAD):
        y = gy0 + i * 26
        gs.append(f'<text x="190" y="{y+16:.0f}" text-anchor="end" font-size="12" fill="var(--tx)">{v}</text>')
        for j, iss in enumerate(ISSUES):
            val = wi[v][iss]
            col = "var(--blue)" if (val or 0) > 0 else "var(--red)"
            x = gx0 + gw * j
            gs.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{gw-8}" height="22" rx="3" fill="{col}" opacity="{min(0.85, 0.18+abs(val)*180):.2f}"/>')
            gs.append(f'<text x="{x+(gw-8)/2:.0f}" y="{y+15:.0f}" text-anchor="middle" font-size="10.5" fill="var(--tx)">{val:+.4f}</text>')
    grid = "".join(gs)

    intertitle = "Where the lean comes from — by issue"
    lg = ('<div class="lg"><span><span class="sw" style="background:var(--blue)"></span>left-leaning</span>'
          '<span><span class="sw" style="background:var(--red)"></span>right-leaning</span>'
          '<span style="color:var(--tx3)">faded = CI crosses 0 (not significant)</span></div>')
    sub = ("Difference in mean value-emphasis (RES) between LEFT (L/LC) and RIGHT (R/RC) outlets, per Schwartz "
           f"value. Whiskers = 95% CI from a cluster bootstrap by outlet (B={d['meta']['B']}; "
           f"{d['meta']['nL']:,}+{d['meta']['nR']:,} articles, {d['meta']['outlets_L']}+{d['meta']['outlets_R']} outlets). "
           "Headline values in bold. <b>3 of 4 hold</b> (universalism/benevolence lean left, security right); "
           "<b>tradition's CI crosses 0</b> — not distinguishable.")
    foot = ("This is SALIENCE (which values outlets foreground), not endorsement. Effects are statistically robust "
            "but small at the value level (|d|≈0.05–0.15) — the dramatic partisan contrasts live at the WORD "
            "level (see pvd_word_partisan_lean.html). Source: SURG / CCPP Lab, 2023–2025. "
            "Generated by src/build_fig_values.py from outputs/tables/pvd_inference.json.")

    # interactive HTML (unchanged output)
    body = (f'<svg viewBox="0 0 720 {H}" width="100%" role="img" aria-label="Left-right difference in value emphasis with confidence intervals">{forest}</svg>'
            f'<h1 style="font-size:15px;margin:18px 0 2px">{intertitle}</h1>'
            '<p class="sub" style="margin-bottom:6px">Same difference (LEFT−RIGHT), computed within each controversy. '
            'Blue = left-leaning, red = right-leaning. Universalism is the only value left-leaning everywhere; '
            'security &amp; tradition flip.</p>'
            f'<svg viewBox="0 0 720 {GH}" width="100%">{grid}</svg>')
    html = (SHELL.replace("__T__", "Do left &amp; right outlets emphasize different values?")
            .replace("__S__", sub).replace("__LG__", lg).replace("__BODY__", body).replace("__F__", foot))
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "values_knowngroups.html").write_text(html, encoding="utf-8")
    print("[fig] wrote results/values_knowngroups.html")

    # static SVG for the paper
    write_static_svg(
        "values_knowngroups.svg",
        "Do left & right outlets emphasize different values?",
        sub, [(PAL["blue"], "left-leaning"), (PAL["red"], "right-leaning"),
              (None, "faded = CI crosses 0 (not significant)")],
        [{"type": "plot", "inner": forest, "h": H},
         {"type": "heading", "text": intertitle},
         {"type": "plot", "inner": grid, "h": GH}],
        foot)


def fig_stance():
    R = json.load(open(AUDIT[-1]))["results"]
    inst = json.loads(AUDIT_INST.read_text())["instances"]
    pole = {i + 1: inst[i]["pole"] for i in range(len(inst))}
    order = ["endorse", "oppose-critique", "neutral-reference", "exclude"]
    colmap = {"endorse": "var(--green)", "oppose-critique": "var(--orange)",
              "neutral-reference": "var(--gray)", "exclude": "var(--excl)"}
    overall = Counter(x["stance"] for x in R if x.get("stance"))
    cell = defaultdict(Counter)
    for x in R:
        if x.get("stance"):
            cell[(x["value"], pole.get(x["n"]))][x["stance"]] += 1

    bars = [("ALL value-counts", overall)]
    for v in VALUES:
        for p in ("LEFT", "RIGHT"):
            bars.append((f"{v} · {p.lower()}", cell[(v, p)]))

    Xl, Xr = 196, 690
    bh, gap, y = 22, 7, 14
    bs = []
    for label, cc in bars:
        tot = sum(cc.values())
        if not tot:
            continue
        x = Xl
        big = label.startswith("ALL")
        bs.append(f'<text x="188" y="{y+bh/2+4:.0f}" text-anchor="end" font-size="{12 if big else 11}" '
                  f'font-weight="{600 if big else 400}" fill="{"var(--tx)" if big else "var(--tx2)"}">{esc(label)}</text>')
        for st in order:
            w = cc[st] / tot * (Xr - Xl)
            if w <= 0:
                continue
            bs.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{bh}" fill="{colmap[st]}"/>')
            if cc[st] / tot >= 0.10:
                bs.append(f'<text x="{x+w/2:.1f}" y="{y+bh/2+4:.0f}" text-anchor="middle" font-size="10" '
                          f'fill="#fff">{round(cc[st]/tot*100)}</text>')
            x += w
        y += bh + (gap + 6 if big else gap)
    H = y + 10
    bars_inner = "".join(bs)

    lg = ('<div class="lg">'
          '<span><span class="sw" style="background:var(--green)"></span>endorse</span>'
          '<span><span class="sw" style="background:var(--orange)"></span>oppose-critique</span>'
          '<span><span class="sw" style="background:var(--gray)"></span>neutral mention</span>'
          '<span><span class="sw" style="background:var(--excl)"></span>false trigger (excl.)</span></div>')
    g = (overall["endorse"] + overall["oppose-critique"]) / sum(overall.values()) * 100
    sub = (f"What a PVD value-count actually <i>is</i>, per the LLM stance audit (gpt-5-nano, validated κ=0.76 vs "
           f"human; n={sum(overall.values()):,}, 150/cell). Each bar = the stance composition of that cell's value-counts. "
           f"<b>~{100-g:.0f}% carry no endorsement</b> (neutral mention + false trigger). Genuine stance is the minority "
           "— “emphasis, not advocacy.”")
    foot = ("Even tradition — where you'd most expect a values war — is mostly neutral mention on both sides. The "
            "endorse/neutral line is fuzzy (κ=0.76; nano leans high on endorse), so read the STRUCTURE, not exact %. "
            "Source: SURG / CCPP Lab. Generated by src/build_fig_values.py.")

    body = f'<svg viewBox="0 0 720 {H}" width="100%" role="img" aria-label="Stance breakdown of value-counts">{bars_inner}</svg>'
    html = (SHELL.replace("__T__", "When a value is mentioned, is it actually endorsed?")
            .replace("__S__", sub).replace("__LG__", lg).replace("__BODY__", body).replace("__F__", foot))
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "values_stance.html").write_text(html, encoding="utf-8")
    print("[fig] wrote results/values_stance.html")

    write_static_svg(
        "values_stance.svg",
        "When a value is mentioned, is it actually endorsed?",
        sub, [(PAL["green"], "endorse"), (PAL["orange"], "oppose-critique"),
              (PAL["gray"], "neutral mention"), (PAL["excl"], "false trigger (excl.)")],
        [{"type": "plot", "inner": bars_inner, "h": H}],
        foot)


if __name__ == "__main__":
    RESULTS.mkdir(exist_ok=True)
    fig_knowngroups()
    fig_stance()
