"""
build_word_skew_html.py — render the per-word partisan-lean beeswarm as a
standalone, openable HTML file (no server, no host CSS needed).

Reads outputs/figures/pvd_word_skew.json (written by pvd_word_skew.py) and
injects it into a self-contained page with its own light/dark theme variables,
so it renders identically whether opened from Finder or a browser.

Output: results/pvd_word_partisan_lean.html

Usage:
    python src/build_word_skew_html.py
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

RESULTS = config.REPO_ROOT / "results"

# scope -> (page title, the noun phrase describing the slice for the subtitle).
# "all" = whole corpus; the rest are per-issue sub-corpora.
SCOPES = {
    "all": ("How news framing splits, word by word",
            "all coverage"),
    "immigration": ("Immigration coverage, word by word",
                    "immigration coverage"),
    "reproductive_rights": ("Reproductive-rights coverage, word by word",
                            "reproductive-rights coverage"),
    "lgbtq": ("LGBTQ coverage, word by word",
              "LGBTQ coverage"),
}


def paths(scope: str) -> tuple[pathlib.Path, pathlib.Path]:
    suffix = "" if scope == "all" else f"_{scope}"
    return (config.OUTPUTS_FIGURES / f"pvd_word_skew{suffix}.json",
            RESULTS / f"pvd_word_partisan_lean{suffix}.html")

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PVD words by partisan lean — SURG</title>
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
#pvdwrap{position:relative}
#tt{position:absolute;pointer-events:none;opacity:0;transition:opacity .08s;background:var(--color-background-primary);border:0.5px solid var(--color-border-secondary);border-radius:var(--border-radius-md);padding:8px 10px;font-size:12px;line-height:1.5;max-width:250px;z-index:5;color:var(--color-text-primary);box-shadow:0 2px 10px rgba(0,0,0,0.12)}
#pvdwrap circle{cursor:pointer}
.lgd{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;font-size:13px;color:var(--color-text-secondary);margin-bottom:12px}
.sw{width:11px;height:11px;border-radius:2px;display:inline-block;vertical-align:-1px;margin-right:5px}
.cap{font-size:13px;color:var(--color-text-secondary);margin:20px 0 4px}
#q{width:220px;height:34px;padding:0 10px;font-size:14px;border:0.5px solid var(--color-border-secondary);border-radius:var(--border-radius-md);background:var(--color-background-primary);color:var(--color-text-primary)}
.foot{font-size:12px;color:var(--color-text-tertiary);margin-top:28px;line-height:1.6}
</style>
</head>
<body>
<div class="page">
<h1>__TITLE__</h1>
<p class="sub">__SUB__</p>
<div id="pvdwrap">
<h2 class="sr-only">Per-word left/right lean for the Personal Values Dictionary, faceted by the ten Schwartz values.</h2>
<div class="lgd">
<span><span class="sw" style="background:#378ADD"></span>used more by the left (L/LC)</span>
<span><span class="sw" style="background:#E24B4A"></span>used more by the right (R/RC)</span>
<span><span class="sw" style="background:#888780"></span>balanced</span>
<span style="color:#7F77DD">&#9670; known-groups gate value</span>
<span>dot size = how often the word appears</span>
</div>
<div class="cap">Aggregate lean of each value (frequency-weighted)</div>
<svg id="ov" viewBox="0 0 680 320" width="100%" role="img" aria-label="Per-value pooled left/right lean for the ten Schwartz values."></svg>
<div class="cap">Every word in the value, by its lean &nbsp;<span style="font-size:12px;color:var(--color-text-tertiary)">— hover a dot for detail</span></div>
<div style="margin:2px 0 6px"><input id="q" type="text" placeholder="highlight a word…" /></div>
<svg id="bsw" viewBox="0 0 680 760" width="100%" role="img" aria-label="Beeswarm of all 1068 dictionary words faceted by the ten values."></svg>
<div id="tt"></div>
</div>
<p class="foot">Position = log2 rate-ratio (left vs. right, +0.5 smoothing); a word one step left of center is used
~2× as often per word written by left-leaning outlets. Tooltip also shows the Monroe et al. (2008) weighted
log-odds z (robust to rare-word noise). LB (least-biased) outlets excluded from the axis. <b>This is SALIENCE —
which side foregrounds a word — NOT endorsement:</b> an LLM stance audit found ~2/3 of value-word uses carry no
endorsement of the value (mostly neutral mention). Generated by src/pvd_word_skew.py + src/build_word_skew_html.py.</p>
</div>
<script>
const D=__DATA__;
const TL=D.meta.TL,TR=D.meta.TR,A=D.meta.alpha,V=D.rows.length,a0=A*V;
let nL=0,nR=0;for(const r of D.rows){nL+=r[2];nR+=r[3];}
const NAMES={SE:"security",CO:"conformity",TR:"tradition",BE:"benevolence",UN:"universalism",SD:"self-direction",ST:"stimulation",HE:"hedonism",AC:"achievement",PO:"power"};
const GATE=new Set(["UN","BE","SE","TR"]);
const NS="http://www.w3.org/2000/svg";
function col(lr){return lr>0.03?"#378ADD":(lr<-0.03?"#E24B4A":"#888780");}
const words=D.rows.map(function(row){var w=row[0],v=row[1],l=row[2],r=row[3];
  var rl=(l+0.5)/TL*1e6, rr=(r+0.5)/TR*1e6, lr=Math.log2(rl/rr);
  var delta=Math.log((l+A)/(nL+a0-l-A))-Math.log((r+A)/(nR+a0-r-A));
  var z=delta/Math.sqrt(1/(l+A)+1/(r+A));
  return {w:w,v:v,l:l,r:r,tot:l+r,lr:lr,z:z};});
const byVal={};for(const o of words){(byVal[o.v]=byVal[o.v]||[]).push(o);}
const agg=Object.keys(NAMES).map(function(v){var L=0,R=0;for(const o of byVal[v]){L+=o.l;R+=o.r;}
  return {v:v,L:L,R:R,plr:Math.log2((L/TL)/(R/TR)),n:byVal[v].length};});
agg.sort(function(a,b){return b.plr-a.plr;});
const order=agg.map(function(a){return a.v;});
function E(t,a){var e=document.createElementNS(NS,t);for(var k in a)e.setAttribute(k,a[k]);return e;}
function T(x,y,s,fill,size,anchor,weight){var e=E("text",{x:x,y:y,"text-anchor":anchor||"start","font-size":(size||12)});e.style.fill=fill;if(weight)e.style.fontWeight=weight;e.textContent=s;return e;}
var sq3=Math.sqrt(3),sqM=Math.sqrt(213198);
function rad(t){var r=2+5*(Math.sqrt(t)-sq3)/(sqM-sq3);return Math.max(2,Math.min(7,r));}

var ov=document.getElementById("ov");
var ovL=160,ovR=600,ovC=380,ovScale=(ovR-ovC)/0.26,rowH=27,ovTop=58;
ov.appendChild(T(ovC-92,30,"used more by left",col(1),12,"middle"));
ov.appendChild(T(ovC+92,30,"used more by right",col(-1),12,"middle"));
ov.appendChild(E("line",{x1:ovC,y1:ovTop-12,x2:ovC,y2:ovTop+agg.length*rowH-6,style:"stroke:var(--color-border-secondary)","stroke-width":1}));
agg.forEach(function(a,i){var y=ovTop+i*rowH+rowH/2;var gate=GATE.has(a.v);
  if(gate)ov.appendChild(T(6,y+4,"◆","#7F77DD",11,"start"));
  ov.appendChild(T(gate?20:6,y+4,NAMES[a.v],"var(--color-text-primary)",13,"start"));
  var w=Math.abs(a.plr)*ovScale,x=a.plr>0?ovC-w:ovC;
  ov.appendChild(E("rect",{x:x,y:y-7,width:Math.max(w,1),height:14,rx:2,fill:col(a.plr)}));
  var m=Math.pow(2,Math.abs(a.plr));
  ov.appendChild(T(614,y+4,m.toFixed(2)+"× "+(a.plr>0?"left":"right"),col(a.plr),12,"start"));
});

var bsw=document.getElementById("bsw");
var pL=130,pR=660,pC=395,pScale=(pR-pC)/2.5,fTop=64,fH=66,bandH=24,DM=2.5;
[-2,-1,0,1,2].forEach(function(g){var x=pC-g*pScale;
  bsw.appendChild(E("line",{x1:x,y1:46,x2:x,y2:fTop+order.length*fH+4,style:"stroke:var(--color-border-tertiary)","stroke-width":(g===0?1:0.5),"stroke-dasharray":(g===0?"":"3 3")}));
  var lab=g===0?"balanced":(Math.pow(2,Math.abs(g))+"× "+(g>0?"left":"right"));
  bsw.appendChild(T(x,fTop+order.length*fH+22,lab,"var(--color-text-tertiary)",11,"middle"));
});
var circEls=[];
order.forEach(function(v,i){var yc=fTop+i*fH+fH/2;var gate=GATE.has(v);
  if(gate)bsw.appendChild(T(6,yc-2,"◆","#7F77DD",11,"start"));
  bsw.appendChild(T(gate?20:6,yc-2,NAMES[v],"var(--color-text-primary)",13,"start"));
  bsw.appendChild(T(6,yc+13,byVal[v].length+" words","var(--color-text-tertiary)",11,"start"));
  var items=byVal[v].map(function(o){var lr=Math.max(-DM,Math.min(DM,o.lr));
    return {o:o,sx:pC-lr*pScale,r:rad(o.tot)};});
  items.sort(function(a,b){return a.sx-b.sx;});
  var placed=[];
  items.forEach(function(it){var done=false;
    for(var k=0;k<240&&!done;k++){var off=k===0?0:((k%2?1:-1)*Math.ceil(k/2)*1.5);
      if(Math.abs(off)>bandH-it.r)continue;var cy=yc+off,ok=true;
      for(var j=0;j<placed.length;j++){var q=placed[j];
        if(Math.abs(q.sx-it.sx)<q.r+it.r+0.6&&Math.abs(q.cy-cy)<q.r+it.r+0.6){ok=false;break;}}
      if(ok){it.cy=cy;done=true;}}
    if(it.cy===undefined)it.cy=yc;placed.push(it);
    var c=E("circle",{cx:it.sx,cy:it.cy,r:it.r,fill:col(it.o.lr)});
    c.style.opacity=0.82;c.dataset.w=it.o.w;
    c._d=it.o;bsw.appendChild(c);circEls.push(c);});
});

var tt=document.getElementById("tt"),wrap=document.getElementById("pvdwrap");
function show(o,e){var rect=wrap.getBoundingClientRect();
  var side=o.lr>0?"left":"right",m=Math.pow(2,Math.abs(o.lr)).toFixed(2);
  tt.innerHTML="<span style='font-weight:500;font-size:13px'>"+o.w+"</span> <span style='color:var(--color-text-tertiary)'>· "+NAMES[o.v]+"</span><br>"+
    "left: "+o.l.toLocaleString()+" · right: "+o.r.toLocaleString()+"<br>"+
    "<span style='color:"+col(o.lr)+"'>"+m+"× more by the "+side+"</span><br>"+
    "<span style='color:var(--color-text-tertiary)'>log-odds z = "+o.z.toFixed(1)+"</span>";
  var x=e.clientX-rect.left+14,y=e.clientY-rect.top+8;
  if(x>rect.width-200)x=rect.width-200;tt.style.left=x+"px";tt.style.top=y+"px";tt.style.opacity=1;}
bsw.addEventListener("mouseover",function(e){if(e.target.tagName==="circle")show(e.target._d,e);});
bsw.addEventListener("mousemove",function(e){if(e.target.tagName==="circle"){var rect=wrap.getBoundingClientRect();var x=e.clientX-rect.left+14;if(x>rect.width-200)x=rect.width-200;tt.style.left=x+"px";tt.style.top=(e.clientY-rect.top+8)+"px";}});
bsw.addEventListener("mouseout",function(e){if(e.target.tagName==="circle")tt.style.opacity=0;});
document.getElementById("q").addEventListener("input",function(e){var Q=e.target.value.trim().toLowerCase();
  circEls.forEach(function(c){if(!Q){c.style.opacity=0.82;c.style.stroke="";}
    else if(c.dataset.w.indexOf(Q)>=0){c.style.opacity=1;c.style.stroke="var(--color-text-primary)";c.style.strokeWidth="1.2";}
    else{c.style.opacity=0.07;c.style.stroke="";}});});
</script>
</body>
</html>
"""


def build(scope: str) -> None:
    title, phrase = SCOPES[scope]
    data_json, out_html = paths(scope)
    if not data_json.exists():
        print(f"[html] SKIP {scope}: {data_json.name} not found (run pvd_word_skew.py first)")
        return
    raw = data_json.read_text(encoding="utf-8")
    n = json.loads(raw)["meta"].get("N")
    n_txt = f"{n:,}" if n is not None else "the"

    if scope == "all":
        sub = (f"Every word in the Personal Values Dictionary (Ponizovskiy et al. 2020), positioned by "
               f"how much left-leaning (L/LC) vs. right-leaning (R/RC) U.S. outlets use it across {n_txt} "
               f"articles (2023–2025; immigration, reproductive rights, and LGBTQ). Faceted by the 10 "
               f"Schwartz values. Source: SURG / CCPP Lab.")
    else:
        sub = (f"Every word in the Personal Values Dictionary (Ponizovskiy et al. 2020), positioned by "
               f"how much left-leaning (L/LC) vs. right-leaning (R/RC) U.S. outlets use it across {n_txt} "
               f"{phrase} articles (2023–2025). Faceted by the 10 Schwartz values. Source: SURG / CCPP Lab.")

    html = (TEMPLATE.replace("__TITLE__", title)
                    .replace("__SUB__", sub)
                    .replace("__DATA__", raw))
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(html, encoding="utf-8")
    print(f"[html] wrote {out_html.name}  ({out_html.stat().st_size:,} bytes)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Render per-scope partisan-lean beeswarm HTML pages.")
    ap.add_argument("--scope", choices=[*SCOPES, "all-scopes"], default="all-scopes",
                    help="which scope to build (default: all four)")
    args = ap.parse_args()
    scopes = list(SCOPES) if args.scope == "all-scopes" else [args.scope]
    for s in scopes:
        build(s)


if __name__ == "__main__":
    main()
