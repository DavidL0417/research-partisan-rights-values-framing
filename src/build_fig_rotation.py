"""
build_fig_rotation.py — render the cross-issue "rotation" figure.

Shows how a value-word's partisan lean changes (or doesn't) across the three
issue corpora: immigration vs. reproductive rights vs. LGBTQ. Some words are
FIXED partisan markers (same lean everywhere); others SWITCH SIDES with the
controversy. This is the per-issue "diff" of the beeswarms.

Encoding (kept deliberately close to the beeswarm's one-thing-to-read clarity):
  - x position = left/right lean (log2 rate-ratio).
  - COLOUR = which side uses the word more (blue = left, red = right, grey = balanced).
    A row whose markers change colour FLIPS sides by issue — the flip is the headline.
  - SHAPE = which issue (circle = immigration, triangle = reproductive, square = LGBTQ).
  - connecting line = how far the lean travels between issues.

Reproducible by construction: the word set + grouping below are an explicit editorial
choice, but every plotted value is DERIVED from the committed per-issue tables
(outputs/tables/pvd_word_skew_<issue>.csv) at run time — nothing is frozen, so it
regenerates honestly after Tier-2. Each word must clear a reliability gate (>=
RELIABILITY_MIN occurrences on BOTH sides in EVERY issue); words that fail are dropped
and reported in-figure (no silent truncation).

Self-contained output (own light/dark theme, no server):
    results/pvd_word_lean_rotation.html

Usage:
    python src/build_fig_rotation.py

Run after pvd_word_skew.py has produced the per-issue CSVs.
"""
from __future__ import annotations

import json
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

ISSUES = ["immigration", "reproductive_rights", "lgbtq"]   # axis order: imm, rep, lgb
RELIABILITY_MIN = 40   # min occurrences per side, per issue, for a word to be shown
OUT_HTML = config.REPO_ROOT / "results" / "pvd_word_lean_rotation.html"

# Curated for clarity: the few words that best carry the story (flippers ordered by
# travel) + a handful of fixed markers for contrast. Only the word lists + grouping are
# editorial; all numbers come from the CSVs.
GROUPS = [
    ("Switch sides depending on the issue",
     ["dignity", "catholic", "wages", "crisis", "parents", "fairness", "mother"]),
    ("Fixed partisan markers — lean barely moves",
     ["rights", "care", "radical", "free"]),
]

TITLE = "Same word, different sides — how partisan lean rotates by issue"
SUBTITLE = (
    "Each value-word's left/right lean in the immigration, reproductive-rights, and LGBTQ news corpora "
    "(2023–2025). Colour shows which side uses the word more; a row whose markers change colour flips "
    "sides with the controversy. Reliability gate: ≥{gate} uses per side per issue. Source: SURG / CCPP "
    "Lab. Tentative — Tier-1 corpus; rerun after Tier-2."
)


def load() -> dict[str, pd.DataFrame]:
    out = {}
    for iss in ISSUES:
        p = config.OUTPUTS_TABLES / f"pvd_word_skew_{iss}.csv"
        if not p.exists():
            sys.exit(f"[rotation] missing {p.name} — run pvd_word_skew.py first")
        out[iss] = pd.read_csv(p).set_index("word")
    return out


def reliable(word: str, tabs: dict[str, pd.DataFrame]) -> bool:
    for iss in ISSUES:
        if word not in tabs[iss].index:
            return False
        row = tabs[iss].loc[word]
        if row.count_left < RELIABILITY_MIN or row.count_right < RELIABILITY_MIN:
            return False
    return True


def build_payload(tabs: dict[str, pd.DataFrame]) -> dict:
    groups, dropped = [], []
    for header, words in GROUPS:
        rows = []
        for w in words:
            if not reliable(w, tabs):
                dropped.append(w)
                continue
            code = str(tabs[ISSUES[0]].loc[w, "code"])
            lrs = [round(float(tabs[iss].loc[w, "log2_ratio"]), 3) for iss in ISSUES]
            rows.append([w, code, *lrs])
        if rows:
            groups.append({"h": header, "words": rows})
    if dropped:
        print(f"[rotation] dropped (failed >={RELIABILITY_MIN}/side/issue gate): {', '.join(dropped)}")
    return {"groups": groups, "dropped": dropped}


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PVD word lean rotation by issue — SURG</title>
<style>
:root{
  --font-sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
  --color-background-page:#f7f6f2; --color-background-primary:#ffffff;
  --color-text-primary:#1a1a18; --color-text-secondary:#5f5e5a; --color-text-tertiary:#8a897f;
  --color-border-secondary:rgba(0,0,0,0.30); --color-border-tertiary:rgba(0,0,0,0.15);
  --border-radius-md:8px;
}
@media (prefers-color-scheme: dark){
  :root{
    --color-background-page:#1d1d1b; --color-background-primary:#2a2a27;
    --color-text-primary:#ededeb; --color-text-secondary:#b4b2a9; --color-text-tertiary:#888780;
    --color-border-secondary:rgba(255,255,255,0.30); --color-border-tertiary:rgba(255,255,255,0.15);
  }
}
html,body{margin:0;background:var(--color-background-page);color:var(--color-text-primary);font-family:var(--font-sans)}
.page{max-width:760px;margin:0 auto;padding:32px 20px 64px}
h1{font-size:22px;font-weight:500;margin:0 0 4px}
.sub{font-size:14px;color:var(--color-text-secondary);line-height:1.6;margin:0 0 20px}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}
#rwrap{position:relative}
#rtt{position:absolute;pointer-events:none;opacity:0;transition:opacity .08s;background:var(--color-background-primary);border:0.5px solid var(--color-border-secondary);border-radius:var(--border-radius-md);padding:8px 10px;font-size:12px;line-height:1.5;max-width:250px;z-index:5;color:var(--color-text-primary);box-shadow:0 2px 10px rgba(0,0,0,0.12)}
.rlgd{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;font-size:13px;color:var(--color-text-secondary);margin-bottom:8px}
.rsw{width:11px;height:11px;border-radius:2px;display:inline-block;vertical-align:-1px;margin-right:5px}
.rsh{color:var(--color-text-secondary);margin-right:5px;font-size:13px}
.foot{font-size:12px;color:var(--color-text-tertiary);margin-top:24px;line-height:1.6}
</style>
</head>
<body>
<div class="page">
<h1>__TITLE__</h1>
<p class="sub">__SUB__</p>
<div id="rwrap">
<h2 class="sr-only">How the partisan lean of selected value-words rotates across the immigration, reproductive-rights, and LGBTQ news corpora. Colour encodes which side uses the word more; shape encodes the issue.</h2>
<div class="rlgd">
<span><span class="rsw" style="background:#378ADD"></span>used more by the left</span>
<span><span class="rsw" style="background:#E24B4A"></span>used more by the right</span>
<span><span class="rsw" style="background:#888780"></span>balanced</span>
</div>
<div class="rlgd">
<span><span class="rsh">&#9679;</span>immigration</span>
<span><span class="rsh">&#9650;</span>reproductive rights</span>
<span><span class="rsh">&#9632;</span>LGBTQ</span>
<span style="color:var(--color-text-tertiary)">line = how far the lean travels</span>
</div>
<svg id="rsvg" width="100%" role="img" aria-label="Connected dot plot showing each word's left/right lean in three issue corpora; colour encodes left/right, shape encodes issue."></svg>
<div id="rtt"></div>
</div>
<p class="foot">__FOOT__</p>
</div>
<script>
(function(){
var P=__DATA__;
var GROUPS=P.groups;
var NAMES={SE:"security",CO:"conformity",TR:"tradition",BE:"benevolence",UN:"universalism",SD:"self-direction",ST:"stimulation",HE:"hedonism",AC:"achievement",PO:"power"};
var ISSUE=[[0,"immigration","circle"],[1,"reproductive rights","triangle"],[2,"LGBTQ","square"]];
var NS="http://www.w3.org/2000/svg",svg=document.getElementById("rsvg");
var Xl=158,Xr=652;
var allv=[];GROUPS.forEach(function(g){g.words.forEach(function(r){allv.push(r[2],r[3],r[4]);});});
var LRMAX=Math.max(0.5,Math.max.apply(null,allv)+0.25),LRMIN=Math.min(-0.5,Math.min.apply(null,allv)-0.25);
function X(lr){var v=Math.max(LRMIN,Math.min(LRMAX,lr));return Xl+(LRMAX-v)/(LRMAX-LRMIN)*(Xr-Xl);}
function dirColor(lr){return lr>0.05?"#378ADD":(lr<-0.05?"#E24B4A":"#888780");}
function E(t,a){var e=document.createElementNS(NS,t);for(var k in a)e.setAttribute(k,a[k]);return e;}
function T(x,y,s,fill,size,anchor,weight){var e=E("text",{x:x,y:y,"text-anchor":anchor||"start","font-size":(size||12)});e.style.fill=fill;if(weight)e.style.fontWeight=weight;e.textContent=s;return e;}
function shapeEl(kind,cx,cy,fill){
  if(kind==="circle")return E("circle",{cx:cx,cy:cy,r:5,fill:fill});
  if(kind==="square")return E("rect",{x:cx-4.5,y:cy-4.5,width:9,height:9,rx:1,fill:fill});
  return E("polygon",{points:cx+","+(cy-5.6)+" "+(cx-5)+","+(cy+4.6)+" "+(cx+5)+","+(cy+4.6),fill:fill});
}

var yStart=70,yEnd=yStart;
GROUPS.forEach(function(g){yEnd+=26+g.words.length*28+14;});
svg.setAttribute("viewBox","0 0 680 "+(yEnd+18));

var ticks=[];for(var t=Math.ceil(LRMIN);t<=Math.floor(LRMAX);t++)ticks.push(t);
ticks.forEach(function(t){var x=X(t);
  svg.appendChild(E("line",{x1:x,y1:54,x2:x,y2:yEnd-8,style:"stroke:var(--color-border-tertiary)","stroke-width":(t===0?1:0.5),"stroke-dasharray":(t===0?"":"3 3")}));
  var lab=t===0?"balanced":(Math.pow(2,Math.abs(t))+"× "+(t>0?"left":"right"));
  svg.appendChild(T(x,46,lab,"var(--color-text-tertiary)",11,"middle"));
});

var y=yStart;
GROUPS.forEach(function(g){
  svg.appendChild(T(6,y+4,g.h,"var(--color-text-secondary)",13,"start",500));
  y+=26;
  g.words.forEach(function(row){
    var w=row[0],vals=[row[2],row[3],row[4]];
    var xs=vals.map(X),lo=Math.min.apply(null,xs),hi=Math.max.apply(null,xs);
    svg.appendChild(E("line",{x1:lo,y1:y,x2:hi,y2:y,style:"stroke:var(--color-border-secondary)","stroke-width":1.4}));
    svg.appendChild(T(6,y+4,w,"var(--color-text-primary)",13,"start"));
    ISSUE.forEach(function(iss,k){
      var el=shapeEl(iss[2],xs[k],y,dirColor(vals[k]));
      el.style.opacity=0.95;el._d={w:w,val:row[1],iss:iss[1],lr:vals[k]};
      svg.appendChild(el);
    });
    y+=28;
  });
  y+=14;
});

var tt=document.getElementById("rtt"),wrap=document.getElementById("rwrap");
function show(d,e){var rect=wrap.getBoundingClientRect();
  var side=d.lr>0.05?"left":(d.lr<-0.05?"right":"neither"),m=Math.pow(2,Math.abs(d.lr)).toFixed(1);
  var phrase=side==="neither"?"balanced":(m+"× more by the "+side);
  tt.innerHTML="<span style='font-weight:500;font-size:13px'>"+d.w+"</span> <span style='color:var(--color-text-tertiary)'>· "+NAMES[d.val]+"</span><br>"+
    "<span style='color:var(--color-text-secondary)'>"+d.iss+"</span><br>"+
    "<span style='color:"+dirColor(d.lr)+"'>"+phrase+"</span>";
  var x=e.clientX-rect.left+14;if(x>rect.width-200)x=rect.width-200;
  tt.style.left=x+"px";tt.style.top=(e.clientY-rect.top+8)+"px";tt.style.opacity=1;}
svg.addEventListener("mouseover",function(e){if(e.target._d)show(e.target._d,e);});
svg.addEventListener("mousemove",function(e){if(e.target._d){var rect=wrap.getBoundingClientRect();var x=e.clientX-rect.left+14;if(x>rect.width-200)x=rect.width-200;tt.style.left=x+"px";tt.style.top=(e.clientY-rect.top+8)+"px";}});
svg.addEventListener("mouseout",function(e){if(e.target._d)tt.style.opacity=0;});
})();
</script>
</body>
</html>
"""


def main() -> None:
    config.ensure_data_dirs()
    tabs = load()
    payload = build_payload(tabs)

    foot = ("x = log2 rate-ratio (left vs. right, +0.5 smoothing). Colour = which side uses the word more "
            "(blue left / red right / grey balanced); shape = issue (● immigration, ▲ reproductive, ■ LGBTQ). "
            "A row whose markers change colour flips sides by issue. LB excluded. These are word-frequency "
            "correlations of value SALIENCE, not endorsement (a word can be invoked to praise or to attack "
            f"the concept). Words shown clear a ≥{RELIABILITY_MIN}-per-side-per-issue gate. Generated by "
            "src/build_fig_rotation.py from outputs/tables/pvd_word_skew_<issue>.csv.")
    if payload["dropped"]:
        foot += " Dropped for low counts: " + ", ".join(payload["dropped"]) + "."

    html = (TEMPLATE.replace("__TITLE__", TITLE)
                    .replace("__SUB__", SUBTITLE.format(gate=RELIABILITY_MIN))
                    .replace("__FOOT__", foot)
                    .replace("__DATA__", json.dumps(payload, separators=(",", ":"))))
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    n = sum(len(g["words"]) for g in payload["groups"])
    print(f"[rotation] wrote {OUT_HTML.name}  ({n} words, {OUT_HTML.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
