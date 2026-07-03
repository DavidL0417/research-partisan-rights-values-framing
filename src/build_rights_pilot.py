"""
build_rights_pilot.py — render the RIGHTS pilot blind coding tool (step 3).

Adapts build_stance_pilot.py to the rights codebook (v0.2): per paragraph the
coder assigns ANY of the 7 families (+ other/unknown) MULTI-LABEL, and for
each assigned label records an evidence span (short quote from the paragraph),
a confidence (high/med/low), and the piggybacked 3-way stance field
(assert-defend / contest-deny / neutral-mention — codebook §7.4). A paragraph
with no rights framing is coded rights-negative explicitly.

Reads the reference list (data/pilot/rights_pilot_instances.json — uuid +
para_idx only, NO scraped text) and pulls the paragraph + full article from
data/processed/fulltext/<uuid>.txt at build time. Emits a self-contained HTML
coding tool:

    results/rights_pilot_coder.html   (GITIGNORED — embeds scraped article text)

BLIND: outlet / MBFC bin / pole / sampling kind (random vs seeded hard case)
are intentionally NOT embedded — the coder judges the text, not the publisher.
Labels rejoin pole/outlet post-hoc via uuid. Autosaves to localStorage;
export JSON when done.

Usage:
    python src/build_rights_pilot.py
"""
from __future__ import annotations

import html
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402
from build_stance_pilot import FULLTEXT  # noqa: E402

INSTANCES = config.REPO_ROOT / "data" / "pilot" / "rights_pilot_instances.json"
OUT = config.REPO_ROOT / "results" / "rights_pilot_coder.html"


def build(instances_path=None, out_path=None, key="rights_pilot_v0_2"):
    instances_path = pathlib.Path(instances_path) if instances_path else INSTANCES
    out_path = pathlib.Path(out_path) if out_path else OUT
    if not instances_path.is_absolute():
        instances_path = config.REPO_ROOT / instances_path
    if not out_path.is_absolute():
        out_path = config.REPO_ROOT / out_path
    spec = json.loads(instances_path.read_text())

    data, missing = [], []
    for i, inst in enumerate(spec["instances"], 1):
        fp = FULLTEXT / (inst["uuid"] + ".txt")
        if not fp.exists():
            missing.append(inst["uuid"]); continue
        lines = fp.read_text(encoding="utf-8").split("\n")
        idx = inst["para_idx"]
        if not (0 <= idx < len(lines)) or not lines[idx].strip():
            missing.append(f'{inst["uuid"]} (bad para_idx {idx})'); continue
        para = lines[idx].strip()
        full_html = "".join(
            (f'<p class="focus">{html.escape(ln.strip())}</p>' if j == idx
             else f"<p>{html.escape(ln.strip())}</p>")
            for j, ln in enumerate(lines) if ln.strip()
        )
        # BLIND: pole / kind (seed theme) / outlet deliberately not included.
        data.append({"n": i, "uuid": inst["uuid"], "para_idx": idx,
                     "issue": inst["issue"], "para": html.escape(para),
                     "full": full_html})

    html_out = (TEMPLATE.replace("__DATA__", json.dumps(data, separators=(",", ":")))
                        .replace("__KEY__", key))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_out, encoding="utf-8")
    print(f"[rights-pilot] wrote {out_path.relative_to(config.REPO_ROOT)}  "
          f"({len(data)} paragraphs, {out_path.stat().st_size:,} bytes)")
    if missing:
        print(f"[rights-pilot] WARNING — {len(missing)} unresolved: {', '.join(missing)}")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rights Pilot — coder</title>
<style>
:root{--font:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
 --bg:#f7f6f2;--card:#fff;--tx:#1a1a18;--tx2:#5f5e5a;--tx3:#8a897f;--bd:rgba(0,0,0,.14);
 --bdh:rgba(0,0,0,.3);--accent:#2f6f4f;--cir:#33608f;--con:#8a5a2f;--focus:#fff7e0;--neg:#a04545;}
@media(prefers-color-scheme:dark){:root{--bg:#1d1d1b;--card:#2a2a27;--tx:#ededeb;--tx2:#b4b2a9;
 --tx3:#888780;--bd:rgba(255,255,255,.14);--bdh:rgba(255,255,255,.3);--accent:#6fbf95;
 --cir:#7ea8d8;--con:#d0a06a;--focus:#39341f;--neg:#d88080;}}
html,body{margin:0;background:var(--bg);color:var(--tx);font-family:var(--font);line-height:1.55}
.wrap{max-width:820px;margin:0 auto;padding:20px 16px 120px}
h1{font-size:21px;font-weight:600;margin:0 0 2px}
.sub{font-size:13.5px;color:var(--tx2);margin:0 0 14px}
.legend{font-size:12.5px;color:var(--tx2);background:var(--card);border:0.5px solid var(--bd);
 border-radius:10px;padding:10px 12px;margin-bottom:16px}
.legend b{color:var(--tx)}
.legend .fam{margin:2px 0}
.bar{position:sticky;top:0;z-index:10;background:var(--bg);padding:10px 0;margin-bottom:8px;
 border-bottom:0.5px solid var(--bd);display:flex;align-items:center;gap:12px}
.prog{font-size:14px;font-weight:600}
.btn{font:inherit;font-size:13px;border:0.5px solid var(--bdh);background:var(--card);color:var(--tx);
 padding:6px 12px;border-radius:8px;cursor:pointer}
.btn:hover{border-color:var(--accent)}
.card{background:var(--card);border:0.5px solid var(--bd);border-radius:12px;padding:16px;margin-bottom:16px}
.card.done{border-color:var(--accent)}
.meta{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:center;font-size:12px;margin-bottom:10px}
.tag{padding:2px 8px;border-radius:20px;font-weight:600;font-size:11.5px}
.t-iss{background:rgba(47,111,79,.14);color:var(--accent)}
.idx{margin-left:auto;color:var(--tx3);font-size:12px}
.para{font-size:15px;margin:6px 0 10px;background:var(--focus);padding:8px 10px;border-radius:8px}
details{margin:0 0 12px}summary{cursor:pointer;color:var(--accent);font-size:13px}
.full{max-height:300px;overflow:auto;border:0.5px solid var(--bd);border-radius:8px;padding:8px 12px;
 margin-top:8px;font-size:13.5px;color:var(--tx2)}
.full p{margin:0 0 8px}.full p.focus{background:var(--focus);padding:4px 6px;border-radius:4px;color:var(--tx)}
.guard{font-size:11.5px;color:var(--tx2);background:rgba(226,75,74,.09);border:0.5px solid rgba(226,75,74,.32);border-radius:7px;padding:6px 9px;margin:0 0 10px;line-height:1.5}
.guard b{color:var(--tx)}
.lbl{font-size:11.5px;color:var(--tx3);text-transform:uppercase;letter-spacing:.04em;margin:8px 0 4px;display:block}
.fams{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:4px}
.opt{font-size:13px;border:0.5px solid var(--bd);border-radius:8px;padding:6px 10px;cursor:pointer;user-select:none;background:var(--bg)}
.opt:hover{border-color:var(--accent)}
.opt.cir.sel{background:rgba(51,96,143,.16);border-color:var(--cir)}
.opt.con.sel{background:rgba(138,90,47,.16);border-color:var(--con)}
.opt.res.sel{background:rgba(47,111,79,.14);border-color:var(--accent)}
.opt.negb.sel{background:rgba(160,69,69,.14);border-color:var(--neg);color:var(--neg);font-weight:600}
.sub-lbl{border:0.5px solid var(--bd);border-left:3px solid var(--accent);border-radius:8px;padding:8px 10px;margin:8px 0}
.sub-lbl .name{font-size:12.5px;font-weight:600;margin-bottom:5px}
.sub-lbl input[type=text]{width:100%;box-sizing:border-box;font:inherit;font-size:13px;border:0.5px solid var(--bd);
 border-radius:7px;padding:6px 8px;background:var(--bg);color:var(--tx);margin-bottom:6px}
.row{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:4px}
.row .rl{font-size:11px;color:var(--tx3);width:74px}
.mini{font-size:12px;border:0.5px solid var(--bd);border-radius:7px;padding:3px 8px;cursor:pointer;user-select:none;background:var(--bg)}
.mini.sel{background:rgba(47,111,79,.12);border-color:var(--accent)}
textarea{width:100%;box-sizing:border-box;font:inherit;font-size:13px;border:0.5px solid var(--bd);
 border-radius:8px;padding:7px 9px;background:var(--bg);color:var(--tx);resize:vertical;min-height:38px}
.note-wrap{margin-top:8px}
</style></head><body><div class="wrap">
<h1>Rights Pilot — code these paragraphs</h1>
<p class="sub">For each paragraph: which <b>rights families</b> does it invoke (multi-label), with an evidence span + confidence + stance per label? Codebook: <code>codebook/rights_codebook.md</code> (v0.2). Autosaves locally — export when done.</p>
<div class="legend">
<b>Ask first: does the paragraph frame anything as a matter of rights</b> — assert, demand, defend, deny, or contest a right — explicitly <b>or by implicit logic</b> ("detained without a hearing" ⇒ fair trial)? If no → <b>rights-negative</b>. If yes, tag <b>every</b> family that clearly applies:
<div class="fam">🔵 <b>CIRIGHTS</b> — <b>physical_integrity:</b> killing · disappearance · torture · political imprisonment (<i>why</i> detained = who they are) &nbsp;·&nbsp; <b>empowerment:</b> speech/press · religion · movement &amp; travel (immigration!) · assembly · voting · women's/indigenous participation &nbsp;·&nbsp; <b>worker:</b> unions · wages/hours/safety · forced labor · trafficking · <i>workplace-only</i> discrimination &nbsp;·&nbsp; <b>justice:</b> fair trial / due process (<i>how</i> the process failed) · judicial independence · prisoners' treatment</div>
<div class="fam">🟠 <b>Constitutional (v0.2)</b> — <b>privacy_autonomy:</b> bodily autonomy · medical/reproductive decisions · intimate life · marriage-as-<i>liberty</i> · parents' child-rearing · data privacy &nbsp;·&nbsp; <b>equal_protection:</b> equal treatment / legal recognition / anti-discrimination <i>outside the workplace</i> &nbsp;·&nbsp; <b>right_to_life:</b> fetal/unborn personhood, "right to life" (the asserted counter-frame)</div>
<div class="fam">⚪ <b>Residual</b> — <b>other:</b> a rights claim, but no family fits (say what kind) &nbsp;·&nbsp; <b>unknown:</b> maybe-rights, can't confidently classify</div>
🔑 Code the <b>argument, not the keyword</b> (implicit logic is in scope — and the hard part). Liberty + equality are often <b>both</b> framed (same-sex marriage = privacy_autonomy <b>and</b> equal_protection). Each label needs <b>its own evidence span from this paragraph</b>. 🙈 You're blind to the outlet — judge the text.
</div>
<div class="bar"><span class="prog" id="prog">0 / 0 coded</span>
<button class="btn" id="exp">⬇ Export JSON</button><button class="btn" id="cpy">⧉ Copy JSON</button></div>
<div id="cards"></div>
</div>
<script>
var D=__DATA__;
var FAMS=[["physical_integrity","cir"],["empowerment","cir"],["worker","cir"],["justice","cir"],
 ["privacy_autonomy","con"],["equal_protection","con"],["right_to_life","con"],
 ["other","res"],["unknown","res"]];
var CONF=[["high","high"],["medium","med"],["low","low"]];
var STANCE=[["assert-defend","assert-defend"],["contest-deny","contest-deny"],["neutral-mention","neutral-mention"]];
var KEY="__KEY__";
var ans=JSON.parse(localStorage.getItem(KEY)||"{}");
function save(){localStorage.setItem(KEY,JSON.stringify(ans));prog();}
function coded(a){return a&&(a.rights_negative||(a.families&&Object.keys(a.families).length>0));}
function prog(){var c=D.filter(function(d){return coded(ans[d.n]);}).length;
 document.getElementById("prog").textContent=c+" / "+D.length+" coded";
 D.forEach(function(d){var el=document.getElementById("card"+d.n);if(el)el.classList.toggle("done",coded(ans[d.n]));});}
var box=document.getElementById("cards");
D.forEach(function(d){
 var a=ans[d.n]=ans[d.n]||{};a.families=a.families||{};
 var c=document.createElement("div");c.className="card";c.id="card"+d.n;
 var famBtns=FAMS.map(function(f){
   return '<span class="opt '+f[1]+(a.families[f[0]]?" sel":"")+'" data-fam="'+f[0]+'">'+f[0]+'</span>';}).join("");
 c.innerHTML='<div class="meta"><span class="tag t-iss">'+d.issue+'</span><span class="idx">#'+d.n+' / '+D.length+'</span></div>'+
   '<div class="para">'+d.para+'</div>'+
   '<details><summary>Show full article (context)</summary><div class="full">'+d.full+'</div></details>'+
   '<div class="guard"><b>Pure horse-race / logistics / scene-setting → rights-negative.</b> &middot; A claim that merely <b>touches</b> another domain doesn\'t earn its label — each label needs its own claim + evidence. &middot; Genuinely ambiguous → keep the label, mark <b>low</b> confidence (or use <b>unknown</b>).</div>'+
   '<span class="lbl">families invoked (any that apply)</span>'+
   '<div class="fams">'+famBtns+'<span class="opt negb'+(a.rights_negative?" sel":"")+'" data-neg="1">✕ rights-negative (no rights framing)</span></div>'+
   '<div id="subs'+d.n+'"></div>'+
   '<div class="note-wrap"><textarea id="nt'+d.n+'" placeholder="one-line reasoning (esp. if hard / ambiguous / other)">'+(a.note||"")+'</textarea></div>';
 box.appendChild(c);
 var subs=c.querySelector("#subs"+d.n);
 function subBlock(fam){
   var fa=a.families[fam];
   var div=document.createElement("div");div.className="sub-lbl";div.id="sub"+d.n+fam;
   div.innerHTML='<div class="name">'+fam+'</div>'+
     '<input type="text" placeholder="evidence span — short quote FROM THIS PARAGRAPH'+(fam==="other"?" + what kind of right":"")+'" value="'+(fa.evidence||"").replace(/"/g,"&quot;")+'">'+
     '<div class="row"><span class="rl">confidence</span>'+CONF.map(function(s){return '<span class="mini'+(fa.confidence===s[0]?" sel":"")+'" data-cf="'+s[0]+'">'+s[1]+'</span>';}).join("")+'</div>'+
     '<div class="row"><span class="rl">stance</span>'+STANCE.map(function(s){return '<span class="mini'+(fa.stance===s[0]?" sel":"")+'" data-st="'+s[0]+'">'+s[1]+'</span>';}).join("")+'</div>';
   div.querySelector("input").oninput=function(e){a.families[fam].evidence=e.target.value;save();};
   div.querySelectorAll("[data-cf]").forEach(function(m){m.onclick=function(){a.families[fam].confidence=m.getAttribute("data-cf");
     div.querySelectorAll("[data-cf]").forEach(function(x){x.classList.toggle("sel",x===m);});save();};});
   div.querySelectorAll("[data-st]").forEach(function(m){m.onclick=function(){a.families[fam].stance=m.getAttribute("data-st");
     div.querySelectorAll("[data-st]").forEach(function(x){x.classList.toggle("sel",x===m);});save();};});
   return div;
 }
 FAMS.forEach(function(f){if(a.families[f[0]])subs.appendChild(subBlock(f[0]));});
 c.querySelectorAll("[data-fam]").forEach(function(b){b.onclick=function(){
   var fam=b.getAttribute("data-fam");
   if(a.families[fam]){delete a.families[fam];b.classList.remove("sel");
     var e=document.getElementById("sub"+d.n+fam);if(e)e.remove();}
   else{a.families[fam]={evidence:"",confidence:null,stance:null};b.classList.add("sel");
     a.rights_negative=false;c.querySelector("[data-neg]").classList.remove("sel");
     subs.appendChild(subBlock(fam));}
   save();};});
 c.querySelector("[data-neg]").onclick=function(){
   var b=c.querySelector("[data-neg]");
   a.rights_negative=!a.rights_negative;
   if(a.rights_negative){a.families={};subs.innerHTML="";
     c.querySelectorAll("[data-fam]").forEach(function(x){x.classList.remove("sel");});}
   b.classList.toggle("sel",a.rights_negative);save();};
 c.querySelector("#nt"+d.n).oninput=function(e){a.note=e.target.value;save();};
});
function results(){return D.map(function(d){var a=ans[d.n]||{};
 return {n:d.n,uuid:d.uuid,para_idx:d.para_idx,issue:d.issue,
   rights_negative:!!a.rights_negative,families:a.families||{},note:a.note||""};});}
document.getElementById("exp").onclick=function(){
 var blob=new Blob([JSON.stringify(results(),null,1)],{type:"application/json"});
 var u=URL.createObjectURL(blob),x=document.createElement("a");x.href=u;x.download="rights_pilot_labels.json";x.click();URL.revokeObjectURL(u);};
document.getElementById("cpy").onclick=function(){
 navigator.clipboard.writeText(JSON.stringify(results(),null,1)).then(function(){
   var b=document.getElementById("cpy");b.textContent="✓ copied";setTimeout(function(){b.textContent="⧉ Copy JSON";},1200);});};
prog();
</script></body></html>
"""

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--instances", default=None, help="instances JSON (default: the pilot set)")
    ap.add_argument("--out", default=None, help="output HTML path")
    ap.add_argument("--key", default="rights_pilot_v0_2", help="localStorage key (unique per coding set)")
    a = ap.parse_args()
    build(a.instances, a.out, a.key)
