"""
build_stance_pilot.py — render the stance-audit PILOT coding tool.

Reads the curated reference list (data/pilot/stance_pilot_instances.json — uuids +
target words only, NO scraped text) and pulls the paragraph + full article from
data/processed/fulltext/<uuid>.txt at build time, re-finding the first 25-90-word
non-boilerplate paragraph containing the target word (same rule as candidate
extraction). Emits a self-contained HTML coding tool:

    results/stance_pilot_coder.html   (GITIGNORED — embeds scraped article text)

David opens it, codes each instance per codebook/stance_codebook.md (stance +
confidence + note), and exports the JSON. Those become the pilot seed labels and
sharpen codebook §5/§9. Reproducible by anyone with the corpus; the article text
is never committed.

Usage:
    python src/build_stance_pilot.py
"""
from __future__ import annotations

import csv
import html
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

PROCESSED = config.REPO_ROOT / "data" / "processed"
FULLTEXT = PROCESSED / "fulltext"
SCORES = PROCESSED / "pvd_scores.csv"
INSTANCES = config.REPO_ROOT / "data" / "pilot" / "stance_pilot_instances.json"
OUT = config.REPO_ROOT / "results" / "stance_pilot_coder.html"

SKIP = re.compile(r"twitter\.com|All content created|licensing@|pic\.twitter|^RELATED:|subscribe|©|Sign up", re.I)


def get_paragraph(text: str, inst: dict) -> str | None:
    """Exact paragraph by stored line index (representative sampler) else first-match by word (pilot)."""
    idx = inst.get("para_idx")
    if idx is not None:
        lines = text.split("\n")
        if 0 <= idx < len(lines):
            return lines[idx].strip()
    return find_paragraph(text, inst["word"])


def find_paragraph(text: str, word: str) -> str | None:
    """First 25-90-word non-boilerplate line containing `word` (same rule as extraction)."""
    wre = re.compile(r"\b" + re.escape(word) + r"\b", re.I)
    for line in text.split("\n"):
        wc = len(line.split())
        if 25 <= wc <= 90 and not SKIP.search(line) and wre.search(line):
            return line.strip()
    return None


def mark_word(escaped: str, word: str) -> str:
    return re.sub(r"\b(" + re.escape(word) + r")\b",
                  r"<mark>\1</mark>", escaped, flags=re.I)


def build(instances_path=None, out_path=None, key="stance_pilot_v0_3"):
    instances_path = pathlib.Path(instances_path) if instances_path else INSTANCES
    out_path = pathlib.Path(out_path) if out_path else OUT
    if not instances_path.is_absolute():
        instances_path = config.REPO_ROOT / instances_path
    if not out_path.is_absolute():
        out_path = config.REPO_ROOT / out_path
    spec = json.loads(instances_path.read_text())
    # prefix(8) -> (full uuid, outlet, bin, issue)
    meta = {}
    with open(SCORES) as f:
        for r in csv.DictReader(f):
            meta[r["uuid"][:8]] = (r["uuid"], r["outlet"], r["mbfc_bin"], r["issue"])

    data, missing = [], []
    for i, inst in enumerate(spec["instances"], 1):
        pfx = inst["uuid"][:8]
        if pfx not in meta:
            missing.append(inst["uuid"]); continue
        full_uuid, outlet, mbfc_bin, issue = meta[pfx]
        fp = FULLTEXT / (full_uuid + ".txt")
        if not fp.exists():
            missing.append(full_uuid); continue
        text = fp.read_text(encoding="utf-8")
        para = get_paragraph(text, inst)
        if not para:
            missing.append(full_uuid + " (no para)"); continue
        para_html = mark_word(html.escape(para), inst["word"])
        full_html = "".join(
            (f'<p class="focus">{mark_word(html.escape(ln.strip()), inst["word"])}</p>'
             if ln.strip() == para else f"<p>{html.escape(ln.strip())}</p>")
            for ln in text.split("\n") if ln.strip()
        )
        # BLIND CODING: outlet / bin / pole are intentionally NOT embedded for display
        # (they would let the coder read stance off the publisher's ideology — circular).
        # uuid is kept so labels rejoin pole/outlet from pvd_scores.csv post-hoc.
        data.append({
            "n": i, "uuid": full_uuid, "value": inst["value"], "word": inst["word"],
            "issue": issue, "para": para_html, "full": full_html,
        })

    html_out = (TEMPLATE.replace("__DATA__", json.dumps(data, separators=(",", ":")))
                        .replace("__KEY__", key))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_out, encoding="utf-8")
    print(f"[stance-pilot] wrote {out_path.relative_to(config.REPO_ROOT)}  ({len(data)} instances, {out_path.stat().st_size:,} bytes)")
    if missing:
        print(f"[stance-pilot] WARNING — {len(missing)} unresolved: {', '.join(missing)}")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Stance Pilot — coder</title>
<style>
:root{--font:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
 --bg:#f7f6f2;--card:#fff;--tx:#1a1a18;--tx2:#5f5e5a;--tx3:#8a897f;--bd:rgba(0,0,0,.14);
 --bdh:rgba(0,0,0,.3);--accent:#2f6f4f;--mark:#ffe49b;--focus:#fff7e0;}
@media(prefers-color-scheme:dark){:root{--bg:#1d1d1b;--card:#2a2a27;--tx:#ededeb;--tx2:#b4b2a9;
 --tx3:#888780;--bd:rgba(255,255,255,.14);--bdh:rgba(255,255,255,.3);--accent:#6fbf95;
 --mark:#6b5a1f;--focus:#39341f;}}
html,body{margin:0;background:var(--bg);color:var(--tx);font-family:var(--font);line-height:1.55}
.wrap{max-width:780px;margin:0 auto;padding:20px 16px 120px}
h1{font-size:21px;font-weight:600;margin:0 0 2px}
.sub{font-size:13.5px;color:var(--tx2);margin:0 0 14px}
.legend{font-size:12.5px;color:var(--tx2);background:var(--card);border:0.5px solid var(--bd);
 border-radius:10px;padding:10px 12px;margin-bottom:16px}
.legend b{color:var(--tx)}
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
.t-val{background:rgba(47,111,79,.14);color:var(--accent)}
.t-word{background:var(--mark);color:var(--tx)}
.t-pole{border:0.5px solid var(--bd);color:var(--tx2)}
.idx{margin-left:auto;color:var(--tx3);font-size:12px}
.hint{font-size:12px;color:var(--tx2);margin:2px 0 11px;line-height:1.45;padding:6px 9px;background:var(--bg);border:0.5px solid var(--bd);border-radius:7px}
.hint b{color:var(--tx)}
.guard{font-size:11.5px;color:var(--tx2);background:rgba(226,75,74,.09);border:0.5px solid rgba(226,75,74,.32);border-radius:7px;padding:6px 9px;margin:0 0 9px;line-height:1.5}
.guard b{color:var(--tx)}
.para{font-size:15px;margin:6px 0 10px}
mark{background:var(--mark);color:inherit;padding:0 2px;border-radius:3px;font-weight:600}
details{margin:0 0 12px}summary{cursor:pointer;color:var(--accent);font-size:13px}
.full{max-height:300px;overflow:auto;border:0.5px solid var(--bd);border-radius:8px;padding:8px 12px;
 margin-top:8px;font-size:13.5px;color:var(--tx2)}
.full p{margin:0 0 8px}.full p.focus{background:var(--focus);padding:4px 6px;border-radius:4px;color:var(--tx)}
.opts{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px}
.opt{font-size:13px;border:0.5px solid var(--bd);border-radius:8px;padding:6px 10px;cursor:pointer;user-select:none}
.opt:hover{border-color:var(--accent)}
.opt input{margin-right:5px}
.opt.sel{background:rgba(47,111,79,.12);border-color:var(--accent)}
.row{display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin-bottom:8px}
.lbl{font-size:11.5px;color:var(--tx3);text-transform:uppercase;letter-spacing:.04em;margin-right:4px}
.conf .opt{padding:4px 9px}
textarea{width:100%;box-sizing:border-box;font:inherit;font-size:13px;border:0.5px solid var(--bd);
 border-radius:8px;padding:7px 9px;background:var(--bg);color:var(--tx);resize:vertical;min-height:38px}
.note-wrap{margin-top:6px}
</style></head><body><div class="wrap">
<h1>Stance Pilot — code these instances</h1>
<p class="sub">For each (paragraph, value): what stance does the framing take toward <b>the value</b> (not the policy)? Codebook: <code>codebook/stance_codebook.md</code>. Autosaves locally — export when done.</p>
<div class="legend">
<b>Two questions per item.</b> &nbsp;<b>① Stance toward the value:</b> endorse (good/upheld) · oppose-critique (attacked) · neutral-reference (mentioned, no valence) · exclude (not really this value — homonym / proper noun / boilerplate). &nbsp;<b>② Whose voice:</b> the outlet's own framing vs. attributed to a quoted source ("critics argue," "X said").
<br>🔑 Code the <b>value</b> (is <i>conformity</i> treated as good or bad here?), not whether you agree with the policy. &nbsp;🙈 You're coding <b>blind to the outlet</b> — judge the text, not who published it.
<br>🚫 <b>Ignore politics, the issue, and the word's "lean."</b> The tag already gives the value — just ask: does the text make it look good, bad, or neither? If the word is a passing referent or a name → exclude / neutral.
</div>
<div class="bar"><span class="prog" id="prog">0 / 0 coded</span>
<button class="btn" id="exp">⬇ Export JSON</button><button class="btn" id="cpy">⧉ Copy JSON</button></div>
<div id="cards"></div>
</div>
<script>
var D=__DATA__;
var STANCES=[["endorse","endorse"],["oppose-critique","oppose-critique"],["neutral-reference","neutral-reference"],["exclude","exclude"]];
var VOICE=[["own","outlet's own framing"],["attributed","attributed (quoted source)"]];
var CONF=[["high","high"],["medium","med"],["low","low"]];
var VHINT={
 universalism:"caring for / protecting <b>all</b> people & nature; equality, tolerance. &rarr; <b>endorse</b> if shown as good · <b>oppose</b> if attacked · else <b>neutral</b>",
 benevolence:"caring for your own — family, helping, loyalty. &rarr; <b>endorse</b> if shown as good · else <b>neutral</b>",
 security:"safety, order, stability, protection from threat. &rarr; <b>endorse</b> if treated as good/needed · <b>oppose</b> if dismissed as fearmongering · else <b>neutral</b>",
 tradition:"respect for custom, religion, heritage. &rarr; <b>endorse</b> if upheld as good/sacred · <b>oppose</b> if called backward · else <b>neutral</b>",
 conformity:"following rules / limits / restrictions; order, restraint. &rarr; <b>endorse</b> if shown as needed/good · <b>oppose</b> if attacked as overreach · else <b>neutral</b>"};
var KEY="__KEY__";
var ans=JSON.parse(localStorage.getItem(KEY)||"{}");
function save(){localStorage.setItem(KEY,JSON.stringify(ans));prog();}
function prog(){var c=D.filter(function(d){return ans[d.n]&&ans[d.n].stance;}).length;
 document.getElementById("prog").textContent=c+" / "+D.length+" coded";
 D.forEach(function(d){var el=document.getElementById("card"+d.n);if(el)el.classList.toggle("done",!!(ans[d.n]&&ans[d.n].stance));});}
function esc(s){return s;}
var box=document.getElementById("cards");
D.forEach(function(d){
 var a=ans[d.n]||{};
 var c=document.createElement("div");c.className="card";c.id="card"+d.n;
 var opts=STANCES.map(function(s){var sel=a.stance===s[0]?" sel":"";
   return '<label class="opt'+sel+'" data-st="'+s[0]+'"><input type="radio" name="st'+d.n+'" '+(a.stance===s[0]?"checked":"")+'>'+s[1]+'</label>';}).join("");
 var voice=VOICE.map(function(s){var sel=a.voice===s[0]?" sel":"";
   return '<label class="opt'+sel+'" data-vo="'+s[0]+'"><input type="radio" name="vo'+d.n+'" '+(a.voice===s[0]?"checked":"")+'>'+s[1]+'</label>';}).join("");
 var conf=CONF.map(function(s){var sel=a.confidence===s[0]?" sel":"";
   return '<label class="opt'+sel+'" data-cf="'+s[0]+'"><input type="radio" name="cf'+d.n+'" '+(a.confidence===s[0]?"checked":"")+'>'+s[1]+'</label>';}).join("");
 c.innerHTML='<div class="meta"><span class="tag t-val">'+d.value+'</span><span class="tag t-word">'+d.word+'</span><span class="idx">#'+d.n+' / '+D.length+'</span></div>'+
   '<div class="hint">'+(VHINT[d.value]||"")+'</div>'+
   '<div class="para">'+d.para+'</div>'+
   '<details><summary>Show full article (context)</summary><div class="full">'+d.full+'</div></details>'+
   '<div class="guard">Before you pick — <b>politics? ignore it.</b> &middot; <b>just reporting / describing? → neutral-reference.</b> &middot; <b>a name / party / idiom (e.g. "Democrats", "in good conscience")? → exclude.</b></div>'+
   '<div class="row"><span class="lbl">① stance toward value</span></div><div class="opts">'+opts+'</div>'+
   '<div class="row"><span class="lbl">② whose voice</span>'+voice+'</div>'+
   '<div class="row conf"><span class="lbl">confidence</span>'+conf+'</div>'+
   '<div class="note-wrap"><textarea id="nt'+d.n+'" placeholder="one-line reasoning (esp. if hard / ambiguous)">'+(a.note||"")+'</textarea></div>';
 box.appendChild(c);
 c.querySelectorAll('[data-st]').forEach(function(l){l.onclick=function(){
   ans[d.n]=ans[d.n]||{};ans[d.n].stance=l.getAttribute("data-st");
   c.querySelectorAll('[data-st]').forEach(function(x){x.classList.toggle("sel",x===l);});
   l.querySelector("input").checked=true;save();};});
 c.querySelectorAll('[data-vo]').forEach(function(l){l.onclick=function(){
   ans[d.n]=ans[d.n]||{};ans[d.n].voice=l.getAttribute("data-vo");
   c.querySelectorAll('[data-vo]').forEach(function(x){x.classList.toggle("sel",x===l);});
   l.querySelector("input").checked=true;save();};});
 c.querySelectorAll('[data-cf]').forEach(function(l){l.onclick=function(){
   ans[d.n]=ans[d.n]||{};ans[d.n].confidence=l.getAttribute("data-cf");
   c.querySelectorAll('[data-cf]').forEach(function(x){x.classList.toggle("sel",x===l);});
   l.querySelector("input").checked=true;save();};});
 c.querySelector("#nt"+d.n).oninput=function(e){ans[d.n]=ans[d.n]||{};ans[d.n].note=e.target.value;save();};
});
function results(){return D.map(function(d){var a=ans[d.n]||{};
 return {n:d.n,uuid:d.uuid,value:d.value,word:d.word,issue:d.issue,
   stance:a.stance||null,voice:a.voice||null,confidence:a.confidence||null,note:a.note||""};});}
document.getElementById("exp").onclick=function(){
 var blob=new Blob([JSON.stringify(results(),null,1)],{type:"application/json"});
 var u=URL.createObjectURL(blob),x=document.createElement("a");x.href=u;x.download="stance_pilot_labels.json";x.click();URL.revokeObjectURL(u);};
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
    ap.add_argument("--key", default="stance_pilot_v0_3", help="localStorage key (unique per coding set)")
    a = ap.parse_args()
    build(a.instances, a.out, a.key)
