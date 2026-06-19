"""
build_fig_heatmap.py — render the cross-issue word-lean HEATMAP TABLE.

Rows = value-words grouped by Schwartz value; columns = the three issue corpora
(immigration / reproductive rights / LGBTQ). Each cell is coloured by the word's
left/right lean in that issue (blue = left-used, red = right-used, saturation =
strength) with the multiplier printed (e.g. "2.4" = that side uses the word 2.4×
as often). A row that changes colour across columns is a word that FLIPS sides
with the controversy; a uniform row is a fixed partisan marker.

Why a heatmap (not the dumbbell): the three issues are *categorical*, not ordered,
so a connecting "trajectory" line is misleading. A heatmap treats them as the
categories they are and makes the flip a one-glance read.

Selection (explicit + reproducible): per value, the SELECT_PER_VALUE most
FREQUENT words that carry a meaningful skew (peak |lean| >= PEAK_MIN in at least
one issue), subject to the reliability gate (>= RELIABILITY_MIN occurrences on
BOTH sides in EVERY issue). Frequency ranking keeps the words recognizable rather
than surfacing rare extremes; the peak floor keeps them informative. Value blocks
are ordered by overall (pooled) lean, left-leaning values first.

NOTE — salience, not endorsement: these are word-frequency correlations. A word
can be foregrounded to praise OR attack the concept; the heatmap shows which side
*invokes* it, not who endorses it. (See 6.18 - Findings & Next Steps.md.)

Outputs:
    results/pvd_word_issue_heatmap.html        (self-contained, openable)
    outputs/figures/pvd_word_issue_heatmap.json (compact payload for the viz)

Usage:
    python src/build_fig_heatmap.py

Run after pvd_word_skew.py has produced the per-issue + overall CSVs.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

ISSUES = ["immigration", "reproductive_rights", "lgbtq"]   # column order
RELIABILITY_MIN = 40        # min occurrences per side, per issue, to be eligible
PEAK_MIN = 0.5              # require a meaningful skew in >=1 issue (log2 units)
SELECT_PER_VALUE = 3        # words shown per Schwartz value

OUT_HTML = config.REPO_ROOT / "results" / "pvd_word_issue_heatmap.html"
OUT_JSON = config.OUTPUTS_FIGURES / "pvd_word_issue_heatmap.json"

VALUE_NAME = {
    "SE": "security", "CO": "conformity", "TR": "tradition", "BE": "benevolence",
    "UN": "universalism", "SD": "self-direction", "ST": "stimulation",
    "HE": "hedonism", "AC": "achievement", "PO": "power",
}

TITLE = "Which values each side foregrounds — and how it shifts by issue"
SUBTITLE = (
    "For each Schwartz value, its most partisan-skewing words and how their left/right lean changes across "
    "the immigration, reproductive-rights, and LGBTQ news corpora (2023–2025). Colour = which side uses the "
    "word more; the number = how many times more often. A row that changes colour flips sides with the "
    "controversy. Source: SURG / CCPP Lab. Tentative — Tier-1 corpus; rerun after Tier-2."
)


def load() -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    base = config.OUTPUTS_TABLES / "pvd_word_skew.csv"
    if not base.exists():
        sys.exit(f"[heatmap] missing {base.name} — run pvd_word_skew.py first")
    alldf = pd.read_csv(base).set_index("word")
    issue = {}
    for iss in ISSUES:
        p = config.OUTPUTS_TABLES / f"pvd_word_skew_{iss}.csv"
        if not p.exists():
            sys.exit(f"[heatmap] missing {p.name} — run pvd_word_skew.py first")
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
    # Pooled lean per value (for ordering value blocks; token constant cancels, so
    # log2(sumL/sumR) preserves the same order as the token-normalised version).
    pooled = {}
    for code, grp in alldf.groupby("code"):
        sl, sr = grp.count_left.sum(), grp.count_right.sum()
        pooled[code] = math.log2(sl / sr)

    blocks = []
    for code in sorted(pooled, key=pooled.get, reverse=True):   # left-leaning values first
        cand = []
        for w, row in alldf[alldf.code == code].iterrows():
            if not reliable(w, issue):
                continue
            lrs = {iss: round(float(issue[iss].loc[w, "log2_ratio"]), 3) for iss in ISSUES}
            peak = max(abs(v) for v in lrs.values())
            if peak < PEAK_MIN:                                 # must carry a real skew somewhere
                continue
            cand.append((w, lrs, int(row.count_total)))
        # Rank by overall frequency -> recognizable, prominent words (not rare extremes).
        cand.sort(key=lambda t: t[2], reverse=True)
        chosen = cand[:SELECT_PER_VALUE]
        chosen.sort(key=lambda t: sum(t[1].values()), reverse=True)   # most-left word on top
        if chosen:
            blocks.append({
                "code": code, "name": VALUE_NAME[code],
                "words": [{"w": w, "imm": lrs["immigration"],
                           "rep": lrs["reproductive_rights"], "lgb": lrs["lgbtq"]}
                          for w, lrs, _ in chosen],
            })
    return {"values": blocks}


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PVD word lean by issue — heatmap — SURG</title>
<style>
:root{
  --font-sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
  --color-background-page:#f7f6f2; --color-background-primary:#ffffff; --color-background-secondary:#efede6;
  --color-text-primary:#1a1a18; --color-text-secondary:#5f5e5a; --color-text-tertiary:#8a897f;
  --color-border-tertiary:rgba(0,0,0,0.13); --color-border-secondary:rgba(0,0,0,0.28);
  --border-radius-md:8px;
}
@media (prefers-color-scheme: dark){
  :root{
    --color-background-page:#1d1d1b; --color-background-primary:#2a2a27; --color-background-secondary:#23231f;
    --color-text-primary:#ededeb; --color-text-secondary:#b4b2a9; --color-text-tertiary:#888780;
    --color-border-tertiary:rgba(255,255,255,0.13); --color-border-secondary:rgba(255,255,255,0.28);
  }
}
html,body{margin:0;background:var(--color-background-page);color:var(--color-text-primary);font-family:var(--font-sans)}
.page{max-width:760px;margin:0 auto;padding:32px 20px 64px}
h1{font-size:22px;font-weight:500;margin:0 0 4px}
.sub{font-size:14px;color:var(--color-text-secondary);line-height:1.6;margin:0 0 18px}
.legwrap{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;font-size:12px;color:var(--color-text-secondary);margin:0 0 14px}
.legbar{height:12px;width:220px;border-radius:3px;border:0.5px solid var(--color-border-tertiary);
  background:linear-gradient(to right,rgba(226,75,74,0.62),rgba(226,75,74,0) 42%,rgba(55,138,221,0) 58%,rgba(55,138,221,0.62))}
#hwrap{position:relative}
table{border-collapse:separate;border-spacing:3px;width:100%;table-layout:fixed}
th{font-size:12px;font-weight:500;color:var(--color-text-secondary);text-align:center;padding:2px 0;vertical-align:bottom}
th.wcol{text-align:left;width:140px}
td.vname{font-size:13px;font-weight:500;color:var(--color-text-primary);padding:12px 0 3px 2px}
td.word{font-size:13px;color:var(--color-text-primary);padding-right:6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
td.cell{text-align:center;font-size:12.5px;color:var(--color-text-primary);height:26px;border-radius:4px;cursor:default}
#htt{position:absolute;pointer-events:none;opacity:0;transition:opacity .08s;background:var(--color-background-primary);border:0.5px solid var(--color-border-secondary);border-radius:var(--border-radius-md);padding:8px 10px;font-size:12px;line-height:1.5;max-width:240px;z-index:5;color:var(--color-text-primary);box-shadow:0 2px 10px rgba(0,0,0,0.12)}
.foot{font-size:12px;color:var(--color-text-tertiary);margin-top:22px;line-height:1.6}
</style>
</head>
<body>
<div class="page">
<h1>__TITLE__</h1>
<p class="sub">__SUB__</p>
<div class="legwrap">
<span>used more by the right</span><span class="legbar"></span><span>used more by the left</span>
<span style="color:var(--color-text-tertiary)">· number = times more often · grey ≈ balanced</span>
</div>
<div id="hwrap"><div id="htable"></div><div id="htt"></div></div>
<p class="foot">__FOOT__</p>
</div>
<script>
(function(){
var P=__DATA__;
var ISSUES=[["imm","immigration"],["rep","reproductive rights"],["lgb","LGBTQ"]];
function fill(lr){var a=Math.min(0.62,Math.abs(lr)/2.4);
  if(lr>0.05)return"rgba(55,138,221,"+a.toFixed(3)+")";
  if(lr<-0.05)return"rgba(226,75,74,"+a.toFixed(3)+")";return"transparent";}
function num(lr){return Math.abs(lr)<0.07?"–":Math.pow(2,Math.abs(lr)).toFixed(1);}
var h='<table><thead><tr><th class="wcol"></th>';
ISSUES.forEach(function(c){h+='<th>'+c[1]+'</th>';});
h+='</tr></thead><tbody>';
P.values.forEach(function(v){
  h+='<tr><td class="vname" colspan="4">'+v.name+'</td></tr>';
  v.words.forEach(function(w){
    h+='<tr><td class="word" title="'+w.w+'">'+w.w+'</td>';
    [["imm",w.imm],["rep",w.rep],["lgb",w.lgb]].forEach(function(c,i){
      h+='<td class="cell" style="background:'+fill(c[1])+'" data-w="'+w.w+'" data-v="'+v.name+'" data-i="'+ISSUES[i][1]+'" data-lr="'+c[1]+'">'+num(c[1])+'</td>';
    });
    h+='</tr>';
  });
});
h+='</tbody></table>';
document.getElementById("htable").innerHTML=h;

var tt=document.getElementById("htt"),wrap=document.getElementById("hwrap"),tbl=document.getElementById("htable");
function show(d,e){var lr=parseFloat(d.lr);var side=lr>0.05?"left":(lr<-0.05?"right":"neither");
  var m=Math.pow(2,Math.abs(lr)).toFixed(1);
  var phrase=side==="neither"?"about balanced":(m+"× more by the "+side);
  var col=lr>0.05?"#378ADD":(lr<-0.05?"#E24B4A":"var(--color-text-secondary)");
  tt.innerHTML="<span style='font-weight:500;font-size:13px'>"+d.w+"</span> <span style='color:var(--color-text-tertiary)'>· "+d.v+"</span><br>"+
    "<span style='color:var(--color-text-secondary)'>"+d.i+"</span><br><span style='color:"+col+"'>"+phrase+"</span>";
  var rect=wrap.getBoundingClientRect();var x=e.clientX-rect.left+14;if(x>rect.width-190)x=rect.width-190;
  tt.style.left=x+"px";tt.style.top=(e.clientY-rect.top+10)+"px";tt.style.opacity=1;}
tbl.addEventListener("mouseover",function(e){if(e.target.dataset&&e.target.dataset.lr!==undefined)show(e.target.dataset,e);});
tbl.addEventListener("mousemove",function(e){if(e.target.dataset&&e.target.dataset.lr!==undefined){var rect=wrap.getBoundingClientRect();var x=e.clientX-rect.left+14;if(x>rect.width-190)x=rect.width-190;tt.style.left=x+"px";tt.style.top=(e.clientY-rect.top+10)+"px";}});
tbl.addEventListener("mouseout",function(e){if(e.target.dataset&&e.target.dataset.lr!==undefined)tt.style.opacity=0;});
})();
</script>
</body>
</html>
"""


def main() -> None:
    config.ensure_data_dirs()
    alldf, issue = load()
    payload = build_payload(alldf, issue)

    foot = (f"Per value, the {SELECT_PER_VALUE} most frequent words that carry a meaningful skew (peak |lean| "
            f"≥ {PEAK_MIN} log2) in at least one issue, clearing a ≥{RELIABILITY_MIN}-per-side-per-issue "
            "reliability gate; value blocks ordered by overall lean (left-leaning values first). Cell colour "
            "= log2 rate-ratio of left- vs. "
            "right-outlet usage; number = the implied multiplier. LB excluded. These are word-frequency "
            "correlations of value SALIENCE, not endorsement — a word can be invoked to praise or to attack "
            "the concept. Generated by src/build_fig_heatmap.py from outputs/tables/pvd_word_skew*.csv.")

    html = (TEMPLATE.replace("__TITLE__", TITLE)
                    .replace("__SUB__", SUBTITLE)
                    .replace("__FOOT__", foot)
                    .replace("__DATA__", json.dumps(payload, separators=(",", ":"))))
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    OUT_JSON.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    nrows = sum(len(v["words"]) for v in payload["values"])
    print(f"[heatmap] wrote {OUT_HTML.name}  ({len(payload['values'])} values, {nrows} words, "
          f"{OUT_HTML.stat().st_size:,} bytes)")
    # Quick text preview of the selection.
    for v in payload["values"]:
        ws = ", ".join(f"{w['w']}({w['imm']:+.1f}/{w['rep']:+.1f}/{w['lgb']:+.1f})" for w in v["words"])
        print(f"  {v['name']:<15} {ws}")


if __name__ == "__main__":
    main()
