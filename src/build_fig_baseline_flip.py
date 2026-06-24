"""
build_fig_baseline_flip.py — render the BASELINE-then-FLIP figure.

For a tight, curated set of words, show two things stacked per word:
  - the BASELINE (bar): the word's partisan lean across ALL coverage — the
    "headline" number, like the beeswarm position.
  - the FLIP (dots below): its lean within each issue (immigration / reproductive
    / LGBTQ).
When the dots sit on the opposite side of "balanced" from the bar, the aggregate
HIDES an issue-by-issue flip — e.g. `crisis` reads right overall, but that is
entirely immigration; in the other two issues it leans left.

Encoding: x = left/right lean (log2 rate-ratio); COLOUR = which side uses the word
more (blue left, red red); SHAPE = issue (circle/triangle/square); bar = baseline,
dots = by issue. Few words on purpose — each is a self-contained argument.

Reproducible: the curated word set + grouping are an explicit editorial choice, but
every plotted value is DERIVED from the committed tables (outputs/tables/
pvd_word_skew[_<issue>].csv) at run time, so it regenerates honestly after Tier-2.
Each word must clear a reliability gate (>= RELIABILITY_MIN per side per issue);
failures are dropped and reported in-figure.

NOTE — salience, not endorsement: word-frequency correlations show which side
*invokes* a word, not who endorses the concept (see 6.18 - Findings & Next Steps.md).

Self-contained output (own light/dark theme, no server):
    results/pvd_word_baseline_flip.html

Usage:
    python src/build_fig_baseline_flip.py

Run after pvd_word_skew.py has produced the overall + per-issue CSVs.
"""
from __future__ import annotations

import json
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

ISSUES = ["immigration", "reproductive_rights", "lgbtq"]   # dot order: imm, rep, lgb
RELIABILITY_MIN = 40
OUT_HTML = config.REPO_ROOT / "results" / "pvd_word_baseline_flip.html"

# Curated. The grouping is editorial; numbers are derived from the CSVs. The first
# group's rows are re-sorted by how badly the headline misleads: primarily by how
# many issues CROSS to the opposite side of the baseline, then by max deviation.
# Balanced on purpose, and faithful to the data:
#  - Flip group: equal RIGHT-baseline (crisis/parents/barrier, flip left) and
#    LEFT-baseline (love/humanity/traditional, flip right) words. By construction
#    flippers are WEAK-baseline on both sides (the floor effect — a strongly-leaning
#    word is too far from balanced to cross): across all 619 reliable words only
#    1/17 strong-left and 1/20 strong-right words flip, so there is NO representative
#    "strong word that flips" on EITHER side to show here.
#  - Controls: one STRONG, stable signature word per side — equality (2.4x left,
#    never crosses) mirrored against radical (3x right, never crosses) — so the
#    figure shows both poles own a strong consistent core, not just the right.
# Numbers are still derived live from the CSVs.
GROUPS = [
    ("The headline hides a flip",
     ["crisis", "parents", "barrier", "love", "humanity", "traditional"]),
    ("Consistent — no flip", ["equality", "radical"]),
]

TITLE = "When the average lies — a word's overall lean vs. its lean by issue"
SUBTITLE = (
    "The bar is each word's partisan lean across all coverage (the headline number); the dots show its lean "
    "within each issue. When the dots sit on the other side of “balanced” from the bar, the overall average "
    "hides an issue-by-issue flip. 2023–2025. Source: SURG / CCPP Lab. Full corpus (222,805 articles, "
    "Tier-1 + Tier-2)."
)


def load() -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    base = config.OUTPUTS_TABLES / "pvd_word_skew.csv"
    if not base.exists():
        sys.exit(f"[baseline-flip] missing {base.name} — run pvd_word_skew.py first")
    alldf = pd.read_csv(base).set_index("word")
    issue = {}
    for iss in ISSUES:
        p = config.OUTPUTS_TABLES / f"pvd_word_skew_{iss}.csv"
        if not p.exists():
            sys.exit(f"[baseline-flip] missing {p.name} — run pvd_word_skew.py first")
        issue[iss] = pd.read_csv(p).set_index("word")
    return alldf, issue


def reliable(word: str, issue: dict[str, pd.DataFrame]) -> bool:
    for iss in ISSUES:
        if word not in issue[iss].index:
            return False
        r = issue[iss].loc[word]
        if r.count_left < RELIABILITY_MIN or r.count_right < RELIABILITY_MIN:
            return False
    return True


def build_payload(alldf: pd.DataFrame, issue: dict[str, pd.DataFrame]) -> dict:
    groups, dropped = [], []
    for gi, (header, words) in enumerate(GROUPS):
        rows = []
        for w in words:
            if w not in alldf.index or not reliable(w, issue):
                dropped.append(w)
                continue
            ov = round(float(alldf.loc[w, "log2_ratio"]), 3)
            lrs = [round(float(issue[iss].loc[w, "log2_ratio"]), 3) for iss in ISSUES]
            rows.append({"w": w, "val": str(alldf.loc[w, "value"]), "ov": ov,
                         "imm": lrs[0], "rep": lrs[1], "lgb": lrs[2]})
        if gi == 0:   # flippers first by # of issues crossing the baseline, then by deviation
            def _rank(r):
                issues = (r["imm"], r["rep"], r["lgb"])
                crosses = sum(1 for v in issues
                              if (v > 0.1 and r["ov"] < -0.1) or (v < -0.1 and r["ov"] > 0.1))
                decept = max(abs(v - r["ov"]) for v in issues)
                return (crosses, decept)
            rows.sort(key=_rank, reverse=True)
        if rows:
            groups.append({"h": header, "words": rows})
    if dropped:
        print(f"[baseline-flip] dropped (failed gate / missing): {', '.join(dropped)}")
    return {"groups": groups, "dropped": dropped}


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PVD word lean — baseline vs. by issue — SURG</title>
<style>
:root{
  --font-sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
  --color-background-page:#f7f6f2; --color-background-primary:#ffffff;
  --color-text-primary:#1a1a18; --color-text-secondary:#5f5e5a; --color-text-tertiary:#8a897f;
  --color-border-tertiary:rgba(0,0,0,0.13); --color-border-secondary:rgba(0,0,0,0.28);
  --border-radius-md:8px;
}
@media (prefers-color-scheme: dark){
  :root{
    --color-background-page:#1d1d1b; --color-background-primary:#2a2a27;
    --color-text-primary:#ededeb; --color-text-secondary:#b4b2a9; --color-text-tertiary:#888780;
    --color-border-tertiary:rgba(255,255,255,0.13); --color-border-secondary:rgba(255,255,255,0.28);
  }
}
html,body{margin:0;background:var(--color-background-page);color:var(--color-text-primary);font-family:var(--font-sans)}
.page{max-width:760px;margin:0 auto;padding:32px 20px 64px}
h1{font-size:22px;font-weight:500;margin:0 0 4px}
.sub{font-size:14px;color:var(--color-text-secondary);line-height:1.6;margin:0 0 18px}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}
.blgd{display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px;font-size:13px;color:var(--color-text-secondary);margin-bottom:8px}
.bsw{width:11px;height:11px;border-radius:2px;display:inline-block;vertical-align:-1px;margin-right:5px}
.bsh{color:var(--color-text-secondary);margin-right:5px;font-size:13px}
#bwrap{position:relative}
#btt{position:absolute;pointer-events:none;opacity:0;transition:opacity .08s;background:var(--color-background-primary);border:0.5px solid var(--color-border-secondary);border-radius:var(--border-radius-md);padding:8px 10px;font-size:12px;line-height:1.5;max-width:240px;z-index:5;color:var(--color-text-primary);box-shadow:0 2px 10px rgba(0,0,0,0.12)}
.foot{font-size:12px;color:var(--color-text-tertiary);margin-top:22px;line-height:1.6}
</style>
</head>
<body>
<div class="page">
<h1>__TITLE__</h1>
<p class="sub">__SUB__</p>
<div class="blgd">
<span><span class="bsw" style="background:#378ADD"></span>used more by the left</span>
<span><span class="bsw" style="background:#E24B4A"></span>used more by the right</span>
</div>
<div class="blgd">
<span style="color:var(--color-text-tertiary)">bar = overall (baseline)</span>
<span><span class="bsh">&#9679;</span>immigration</span>
<span><span class="bsh">&#9650;</span>reproductive</span>
<span><span class="bsh">&#9632;</span>LGBTQ</span>
</div>
<div id="bwrap"><svg id="bsvg" width="100%" role="img" aria-label="For each word, an overall-lean bar and per-issue dots showing when the aggregate hides a flip."></svg><div id="btt"></div></div>
<p class="foot">__FOOT__</p>
</div>
<script>
(function(){
var P=__DATA__;var GROUPS=P.groups;
var ISSUE=[["immigration","circle"],["reproductive","triangle"],["LGBTQ","square"]];
var NS="http://www.w3.org/2000/svg",svg=document.getElementById("bsvg");
var Xl=150,Xr=664;
var allv=[];GROUPS.forEach(function(g){g.words.forEach(function(r){allv.push(r.ov,r.imm,r.rep,r.lgb);});});
var LRMAX=Math.max(0.6,Math.max.apply(null,allv)+0.2),LRMIN=Math.min(-0.6,Math.min.apply(null,allv)-0.2);
function X(lr){var v=Math.max(LRMIN,Math.min(LRMAX,lr));return Xl+(LRMAX-v)/(LRMAX-LRMIN)*(Xr-Xl);}
function col(lr){return lr>0.05?"#378ADD":(lr<-0.05?"#E24B4A":"#888780");}
function E(t,a){var e=document.createElementNS(NS,t);for(var k in a)e.setAttribute(k,a[k]);return e;}
function T(x,y,s,fill,size,anchor,weight){var e=E("text",{x:x,y:y,"text-anchor":anchor||"start","font-size":(size||12)});e.style.fill=fill;if(weight)e.style.fontWeight=weight;e.textContent=s;return e;}
function shapeEl(kind,cx,cy,fill){
  if(kind==="circle")return E("circle",{cx:cx,cy:cy,r:4.5,fill:fill});
  if(kind==="square")return E("rect",{x:cx-4,y:cy-4,width:8,height:8,rx:1,fill:fill});
  return E("polygon",{points:cx+","+(cy-5)+" "+(cx-4.6)+","+(cy+4)+" "+(cx+4.6)+","+(cy+4),fill:fill});
}
var X0=X(0),yStart=58,GAP=12,HDR=24,BLOCK=48;
var yEnd=yStart;GROUPS.forEach(function(g,i){yEnd+=(i?GAP:0)+HDR+g.words.length*BLOCK;});
svg.setAttribute("viewBox","0 0 680 "+(yEnd+14));
var ticks=[];for(var t=Math.ceil(LRMIN);t<=Math.floor(LRMAX);t++)ticks.push(t);
ticks.forEach(function(t){var x=X(t);
  svg.appendChild(E("line",{x1:x,y1:40,x2:x,y2:yEnd,style:"stroke:var(--color-border-tertiary)","stroke-width":(t===0?1:0.5),"stroke-dasharray":(t===0?"":"3 3")}));
  svg.appendChild(T(x,32,t===0?"balanced":(Math.pow(2,Math.abs(t))+"× "+(t>0?"left":"right")),"var(--color-text-tertiary)",11,"middle"));
});
var y=yStart;
GROUPS.forEach(function(g,gi){
  if(gi)y+=GAP;
  svg.appendChild(T(6,y+4,g.h,"var(--color-text-secondary)",13,"start",500));
  y+=HDR;
  g.words.forEach(function(r){
    var barCy=y+9;
    svg.appendChild(T(6,barCy+4,r.w,"var(--color-text-primary)",13,"start"));
    var bx=Math.min(X0,X(r.ov)),bw=Math.abs(X0-X(r.ov));
    svg.appendChild(E("rect",{x:bx,y:y+4,width:Math.max(bw,1),height:10,rx:2,fill:col(r.ov)}));
    var mult=Math.pow(2,Math.abs(r.ov)).toFixed(1)+"× "+(r.ov>0.05?"left":(r.ov<-0.05?"right":""));
    if(r.ov<-0.05)svg.appendChild(T(X(r.ov)+6,barCy+4,mult,col(r.ov),11,"start"));
    else svg.appendChild(T(X(r.ov)-6,barCy+4,mult,col(r.ov),11,"end"));
    var vals=[r.imm,r.rep,r.lgb],xs=vals.map(X),lo=Math.min.apply(null,xs),hi=Math.max.apply(null,xs),fy=y+33;
    svg.appendChild(E("line",{x1:lo,y1:fy,x2:hi,y2:fy,style:"stroke:var(--color-border-secondary)","stroke-width":1.2}));
    ISSUE.forEach(function(is,k){
      var el=shapeEl(is[1],xs[k],fy,col(vals[k]));
      el.style.opacity=0.95;el._d={w:r.w,val:r.val,iss:is[0],lr:vals[k]};
      svg.appendChild(el);
    });
    y+=BLOCK;
  });
});
var tt=document.getElementById("btt"),wrap=document.getElementById("bwrap");
function show(d,e){var side=d.lr>0.05?"left":(d.lr<-0.05?"right":"neither"),m=Math.pow(2,Math.abs(d.lr)).toFixed(1);
  var phrase=side==="neither"?"about balanced":(m+"× more by the "+side);
  tt.innerHTML="<span style='font-weight:500;font-size:13px'>"+d.w+"</span> <span style='color:var(--color-text-tertiary)'>· "+d.val+"</span><br><span style='color:var(--color-text-secondary)'>"+d.iss+"</span><br><span style='color:"+col(d.lr)+"'>"+phrase+"</span>";
  var rect=wrap.getBoundingClientRect();var x=e.clientX-rect.left+14;if(x>rect.width-190)x=rect.width-190;
  tt.style.left=x+"px";tt.style.top=(e.clientY-rect.top+10)+"px";tt.style.opacity=1;}
svg.addEventListener("mouseover",function(e){if(e.target._d)show(e.target._d,e);});
svg.addEventListener("mousemove",function(e){if(e.target._d){var rect=wrap.getBoundingClientRect();var x=e.clientX-rect.left+14;if(x>rect.width-190)x=rect.width-190;tt.style.left=x+"px";tt.style.top=(e.clientY-rect.top+10)+"px";}});
svg.addEventListener("mouseout",function(e){if(e.target._d)tt.style.opacity=0;});
})();
</script>
</body>
</html>
"""


def main() -> None:
    config.ensure_data_dirs()
    alldf, issue = load()
    payload = build_payload(alldf, issue)

    foot = ("Bar = overall log2 rate-ratio (left vs. right usage across all coverage); dots = the same within "
            "each issue. Colour = which side uses the word more (blue left / red right); shape = issue. LB "
            f"excluded; words clear a ≥{RELIABILITY_MIN}-per-side-per-issue reliability gate. These are word-"
            "frequency correlations of value SALIENCE, not endorsement — a word can be invoked to praise or "
            "attack the concept. Generated by src/build_fig_baseline_flip.py from outputs/tables/pvd_word_skew*.csv.")
    if payload["dropped"]:
        foot += " Dropped: " + ", ".join(payload["dropped"]) + "."

    html = (TEMPLATE.replace("__TITLE__", TITLE)
                    .replace("__SUB__", SUBTITLE)
                    .replace("__FOOT__", foot)
                    .replace("__DATA__", json.dumps(payload, separators=(",", ":"))))
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    n = sum(len(g["words"]) for g in payload["groups"])
    print(f"[baseline-flip] wrote {OUT_HTML.name}  ({n} words, {OUT_HTML.stat().st_size:,} bytes)")
    for g in payload["groups"]:
        print(f"  [{g['h']}]")
        for r in g["words"]:
            print(f"    {r['w']:<10} overall {r['ov']:+.2f} | imm {r['imm']:+.2f} rep {r['rep']:+.2f} lgb {r['lgb']:+.2f}")


if __name__ == "__main__":
    main()
