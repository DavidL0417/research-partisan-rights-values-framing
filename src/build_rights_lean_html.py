"""
build_rights_lean_html.py — "who claims which right": the left-vs-right
rights-family dumbbell page (the intuitive headline comparison).

For each issue, one row per rights family: a blue dot (share of left-pole
paragraphs invoking it) vs a red dot (right-pole share), connected. Solid =
two-proportion |z| >= 2; faded = not significant at this slice size. Hovering
a row shows counts, the gap, and each side's top claim-carrying WORDS in that
family x issue (from rights_word_skew) — so the page explains WHY a family
leans (e.g. privacy/autonomy tilts right on LGBTQ because its right-pole
words are children/parents/school = parents' rights).

Reads  data/processed/rights_slice/  +  outputs/figures/rights_word_skew_<issue>.json
Writes results/rights_family_partisan_lean.html   (self-contained)

Usage:
    python src/build_rights_lean_html.py
"""
from __future__ import annotations

import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

SLICE_DIR = config.REPO_ROOT / "data" / "processed" / "rights_slice"
OUT = config.REPO_ROOT / "results" / "rights_family_partisan_lean.html"

FAMS = ["privacy_autonomy", "equal_protection", "right_to_life", "justice",
        "physical_integrity", "empowerment", "worker", "other"]
NICE = {"privacy_autonomy": "privacy / autonomy", "equal_protection": "equal protection",
        "right_to_life": "right to life", "justice": "justice",
        "physical_integrity": "physical integrity", "empowerment": "empowerment",
        "worker": "worker", "other": "other"}
ISSUE_LABEL = {"immigration": "Immigration", "reproductive_rights": "Reproductive rights",
               "lgbtq": "LGBTQ rights"}
MIN_RATE = 0.02  # show a family when either pole reaches this


def z2(k1, n1, k2, n2):
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return (k1 / n1 - k2 / n2) / se if se else 0.0


def top_words(issue, fam, k=4):
    """Top claim words per pole for family x issue (by Monroe z, count >= 5)."""
    p = config.OUTPUTS_FIGURES / f"rights_word_skew_{issue}.json"
    d = json.loads(p.read_text())
    TL, TR, A = d["meta"]["TL"], d["meta"]["TR"], d["meta"]["alpha"]
    rows = [r for r in d["rows"] if r[1] == fam]
    nL = sum(r[2] for r in rows); nR = sum(r[3] for r in rows)
    a0 = A * max(len(rows), 1)
    scored = []
    for w, _, l, r in rows:
        delta = (math.log((l + A) / (nL + a0 - l - A)) - math.log((r + A) / (nR + a0 - r - A)))
        z = delta / math.sqrt(1 / (l + A) + 1 / (r + A))
        scored.append((w, z))
    scored.sort(key=lambda x: -x[1])
    return [w for w, z in scored[:k] if z > 0.5], [w for w, z in scored[::-1][:k] if z < -0.5]


def main():
    spec = json.loads((SLICE_DIR / "instances.json").read_text())["instances"]
    meta = {j + 1: x for j, x in enumerate(spec)}
    res = json.loads((SLICE_DIR / "llm_gpt-5-nano_pv05.json").read_text())["results"]
    rows = []
    for r in res:
        if r.get("rights_negative") is None:
            continue
        m = meta[r["n"]]
        fams = {f for f, v in (r.get("families") or {}).items()
                if not (isinstance(v, dict) and v.get("evidence_in_para") is False)}
        rows.append({"issue": m["issue"], "pole": m["pole"], "fams": fams})

    data = []
    for issue in config.ISSUES:
        cells = {p: [r for r in rows if r["issue"] == issue and r["pole"] == p]
                 for p in ("left", "right")}
        block = {"issue": issue, "label": ISSUE_LABEL[issue], "rows": []}
        # summary row: any rights claim
        kl = sum(1 for r in cells["left"] if r["fams"]); nl = len(cells["left"])
        kr = sum(1 for r in cells["right"] if r["fams"]); nr = len(cells["right"])
        block["any"] = {"kl": kl, "nl": nl, "kr": kr, "nr": nr, "z": round(z2(kl, nl, kr, nr), 2)}
        for f in FAMS:
            kl = sum(1 for r in cells["left"] if f in r["fams"])
            kr = sum(1 for r in cells["right"] if f in r["fams"])
            if kl / nl < MIN_RATE and kr / nr < MIN_RATE:
                continue
            wl, wr = top_words(issue, f)
            block["rows"].append({"fam": f, "nice": NICE[f], "kl": kl, "nl": nl,
                                  "kr": kr, "nr": nr, "z": round(z2(kl, nl, kr, nr), 2),
                                  "wl": wl, "wr": wr})
        block["rows"].sort(key=lambda r: -(r["kl"] / r["nl"] + r["kr"] / r["nr"]))
        data.append(block)
        print(f"[lean] {issue}: {len(block['rows'])} family rows")

    html = TEMPLATE.replace("__DATA__", json.dumps(data, separators=(",", ":")))
    OUT.write_text(html, encoding="utf-8")
    print(f"[lean] wrote results/{OUT.name}  ({OUT.stat().st_size:,} bytes)")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Who claims which right — SURG</title>
<style>
:root{
  --font-sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
  --color-background-page:#f7f6f2; --color-background-primary:#ffffff;
  --color-text-primary:#1a1a18; --color-text-secondary:#5f5e5a; --color-text-tertiary:#8a897f;
  --color-border-secondary:rgba(0,0,0,0.30); --color-border-tertiary:rgba(0,0,0,0.15);
}
@media (prefers-color-scheme: dark){
  :root{
    --color-background-page:#1d1d1b; --color-background-primary:#2a2a27;
    --color-text-primary:#ededeb; --color-text-secondary:#b4b2a9; --color-text-tertiary:#888780;
    --color-border-secondary:rgba(255,255,255,0.34); --color-border-tertiary:rgba(255,255,255,0.16);
  }
}
html,body{margin:0;background:var(--color-background-page);color:var(--color-text-primary);
  font-family:var(--font-sans);line-height:1.5}
.wrap{max-width:760px;margin:0 auto;padding:22px 14px 60px}
h1{font-size:21px;font-weight:600;margin:0 0 4px}
.sub{font-size:13.5px;color:var(--color-text-secondary);margin:0 0 12px}
.lgd{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:12.5px;color:var(--color-text-secondary);margin:6px 0 2px}
.sw{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px;vertical-align:-1px}
#card{position:relative;background:var(--color-background-primary);
  border:0.5px solid var(--color-border-tertiary);border-radius:8px;padding:14px}
#tt{position:absolute;pointer-events:none;opacity:0;background:var(--color-background-primary);
  border:0.5px solid var(--color-border-secondary);border-radius:6px;padding:8px 10px;font-size:12px;
  max-width:250px;transition:opacity .08s;z-index:5;box-shadow:0 2px 10px rgba(0,0,0,.12);line-height:1.5}
.foot{font-size:12px;color:var(--color-text-tertiary);margin-top:16px;line-height:1.6}
svg text{font-family:var(--font-sans)}
</style>
</head>
<body>
<div class="wrap">
<h1>Who claims which right</h1>
<p class="sub">For each issue: the share of each side's paragraphs invoking each rights family, from a
representative 6,000-paragraph slice (1,000 per issue &times; outlet pole). The distance between the dots is
the partisan gap in that right's salience. <b>Hover a row</b> to see each side's actual claim words.</p>
<div id="card">
<div class="lgd">
<span><span class="sw" style="background:#378ADD"></span>left-pole outlets (L/LC)</span>
<span><span class="sw" style="background:#E24B4A"></span>right-pole outlets (R/RC)</span>
<span style="color:var(--color-text-tertiary)">faded = gap not significant (|z| &lt; 2)</span>
</div>
<svg id="db" width="100%"></svg>
<div id="tt"></div>
</div>
<p class="foot">Classifier: gpt-5-nano (prompt pv05, codebook v0.3; per-family validation F1 .57&ndash;.85 on a
186-item gold). Labels failing the paragraph-unit evidence guard excluded; estimates uncorrected for
classifier error; z = two-proportion test, unadjusted for outlet clustering. <b>PRELIMINARY (pre-Stage-1)
and SALIENCE, not endorsement</b> &mdash; a side can invoke a right to contest it (the tooltip's words show
whose vocabulary carries each family). Generated by src/build_rights_lean_html.py.</p>
</div>
<script>
const D=__DATA__;
const NS="http://www.w3.org/2000/svg",BLUE="#378ADD",RED="#E24B4A";
function E(t,a){var e=document.createElementNS(NS,t);for(var k in a)e.setAttribute(k,a[k]);return e;}
function T(x,y,s,fill,size,anchor,weight){var e=E("text",{x:x,y:y,"text-anchor":anchor||"start","font-size":size||12});
  e.style.fill=fill;if(weight)e.style.fontWeight=weight;e.textContent=s;return e;}
var X0=185,X1=640,MAXP=0.55,ROW=30,GAPB=48,TOPPAD=34;
function X(p){return X0+(X1-X0)*Math.min(p,MAXP)/MAXP;}
var svg=document.getElementById("db");
var nRows=0;D.forEach(function(b){nRows+=b.rows.length+1;});
var H=TOPPAD+nRows*ROW+D.length*GAPB+30;
svg.setAttribute("viewBox","0 0 680 "+H);
[0,.1,.2,.3,.4,.5].forEach(function(g){var x=X(g);
  svg.appendChild(E("line",{x1:x,y1:TOPPAD-10,x2:x,y2:H-26,style:"stroke:var(--color-border-tertiary)","stroke-width":0.5,"stroke-dasharray":"3 3"}));
  svg.appendChild(T(x,H-10,(g*100)+"%","var(--color-text-tertiary)",10.5,"middle"));});
var y=TOPPAD,hot=[];
D.forEach(function(b){
  svg.appendChild(T(6,y+6,b.label,"var(--color-text-primary)",15,"start","600"));
  // 'any claim' summary row
  var a=b.any,pl=a.kl/a.nl,pr=a.kr/a.nr,sig=Math.abs(a.z)>=2,op=sig?1:0.45;
  y+=ROW*0.75;
  svg.appendChild(T(X0-10,y+4,"any rights claim","var(--color-text-secondary)",12,"end"));
  svg.appendChild(E("line",{x1:X(Math.min(pl,pr)),y1:y,x2:X(Math.max(pl,pr)),y2:y,style:"stroke:var(--color-border-secondary)","stroke-width":1.6,opacity:op}));
  svg.appendChild(E("circle",{cx:X(pl),cy:y,r:6,fill:BLUE,opacity:op}));
  svg.appendChild(E("circle",{cx:X(pr),cy:y,r:6,fill:RED,opacity:op}));
  var hr={x:0,y:y-ROW/2,d:{nice:"any rights claim",kl:a.kl,nl:a.nl,kr:a.kr,nr:a.nr,z:a.z,wl:[],wr:[]}};hot.push(hr);
  y+=ROW*0.9;
  b.rows.forEach(function(r){
    var pl=r.kl/r.nl,pr=r.kr/r.nr,sig=Math.abs(r.z)>=2,op=sig?1:0.4;
    svg.appendChild(T(X0-10,y+4,r.nice,"var(--color-text-primary)",12.5,"end",sig?"600":"400"));
    svg.appendChild(E("line",{x1:X(Math.min(pl,pr)),y1:y,x2:X(Math.max(pl,pr)),y2:y,style:"stroke:var(--color-border-secondary)","stroke-width":1.6,opacity:op}));
    svg.appendChild(E("circle",{cx:X(pl),cy:y,r:6,fill:BLUE,opacity:op}));
    svg.appendChild(E("circle",{cx:X(pr),cy:y,r:6,fill:RED,opacity:op}));
    if(sig){var lead=pl>pr?"left":"right";var ratio=(Math.max(pl,pr)/Math.max(Math.min(pl,pr),1e-9)).toFixed(1);
      svg.appendChild(T(X(Math.max(pl,pr))+10,y+4,ratio+"× "+lead,pl>pr?BLUE:RED,11,"start","600"));}
    hot.push({x:0,y:y-ROW/2,d:r});
    y+=ROW;});
  y+=GAPB;});
// hover bands
var tt=document.getElementById("tt"),card=document.getElementById("card");
hot.forEach(function(h){
  var band=E("rect",{x:0,y:h.y,width:680,height:ROW,fill:"transparent"});
  band.style.cursor="default";
  band.addEventListener("mousemove",function(e){
    var rect=card.getBoundingClientRect(),d=h.d;
    var pl=(d.kl/d.nl*100).toFixed(1),pr=(d.kr/d.nr*100).toFixed(1);
    var html="<b>"+d.nice+"</b><br>"+
      "<span style='color:"+BLUE+"'>left "+pl+"%</span> ("+d.kl+"/"+d.nl+") &nbsp;·&nbsp; "+
      "<span style='color:"+RED+"'>right "+pr+"%</span> ("+d.kr+"/"+d.nr+")<br>"+
      "<span style='color:var(--color-text-tertiary)'>two-proportion z = "+d.z+"</span>";
    if(d.wl&&d.wl.length)html+="<br><span style='color:"+BLUE+"'>left's words:</span> "+d.wl.join(", ");
    if(d.wr&&d.wr.length)html+="<br><span style='color:"+RED+"'>right's words:</span> "+d.wr.join(", ");
    tt.innerHTML=html;
    var x=e.clientX-rect.left+14,yy=e.clientY-rect.top+8;
    if(x>rect.width-260)x=rect.width-260;
    tt.style.left=x+"px";tt.style.top=yy+"px";tt.style.opacity=1;});
  band.addEventListener("mouseout",function(){tt.style.opacity=0;});
  svg.appendChild(band);});
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
