"""
build_affected_pilot.py — render the AFFECTED-PARTY pilot blind coding tool.

Adapts build_rights_pilot.py to the affected-party codebook (v0.1): per
rights-positive paragraph the coder assigns EXACTLY ONE party label (single-
label, codebook §1.3) — whose right does the paragraph frame as at stake —
plus an evidence span (short quote naming/identifying the party), a
confidence, and an optional note. The card SHOWS the stage-1 rights labels +
their evidence spans (codebook decision #3: "whose right" is only well-posed
relative to a claim); it stays BLIND to outlet / pole / sampling kind.

Reads data/pilot/affected_pilot_instances.json (references + stage-1 labels;
no scraped text) and pulls paragraph + article from
data/processed/fulltext/<uuid>.txt at build time. Emits:

    results/affected_pilot_coder.html   (GITIGNORED — embeds article text)

Autosaves to localStorage; export JSON when done.

Usage:
    python src/build_affected_pilot.py
"""
from __future__ import annotations

import html
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402
from build_stance_pilot import FULLTEXT  # noqa: E402

INSTANCES = config.REPO_ROOT / "data" / "pilot" / "affected_pilot_instances.json"
OUT = config.REPO_ROOT / "results" / "affected_pilot_coder.html"
# Adjudicated gold prefilled as worked examples once it exists (same mechanism
# as the rights coder); pass --prefill "" for a clean tool.
PREFILL_FILE = config.REPO_ROOT / "data" / "pilot" / "affected_pilot_gold.json"

# Per-label guidance for the (i) icons — condensed from
# codebook/affected_party_codebook.md §3–§5. Keep in sync when the codebook revs (v0.2).
PINFO = {
    "individual":
        "<b>individual</b> — a specific, identified person <i>in their own right</i> — the claim is "
        "about this person specifically, NOT a group they exemplify."
        "<span class='rt'><b>⚠️ The exemplar rule (the big boundary):</b> news personalizes — most named "
        "people are <i>instances</i> of a group's rights issue, and those code as the GROUP. “Kate Cox, "
        "denied an abortion…” is the women/autonomy story → <b>status_based</b>. Code individual only "
        "when no group frame is present (a celebrity's own privacy suit). When in doubt → the group, "
        "medium confidence.</span>"
        "<span class='ex'><b>Example:</b> “The court ruled the tabloid violated the actor's privacy.” → "
        "individual.</span>"
        "<span class='rt'><b>v0.2 — cuts both ways (pilot #20):</b> a named person targeted <i>as that "
        "person</i>, with nothing generalizing them (Trump threatening Rosie O'Donnell's citizenship), "
        "IS individual — never <b>other</b>.</span>",
    "affiliation_based":
        "<b>affiliation_based</b> — defined by what they belong to or do: journalists/press · religious "
        "believers &amp; congregations · union members · party members · civic orgs · <b>professional "
        "groups</b> (doctors/providers — central in reproductive coverage; teachers, librarians, lawyers)."
        "<span class='rt'><b>NOT here →</b> workers <i>as workers</i> (wage/hours claims) → "
        "<b>status_based</b> · a religious <i>minority</i> targeted for its identity → "
        "<b>characteristics_not_tolerated</b> · parents → <b>status_based</b> (even organized, e.g. "
        "“Moms for Liberty” — the claim is held by parents; the org is the actor).</span>"
        "<span class='ex'><b>Examples:</b> “…prosecute doctors who provide the treatment” → "
        "affiliation_based (the providers' legal exposure) · “Reporters were barred from the facility” "
        "→ affiliation_based (press).</span>",
    "status_based":
        "<b>status_based</b> — defined by social status / life stage: <b>women</b> (the reproductive-"
        "autonomy claim-holder) · <b>children / minors / students</b> · <b>parents</b> (the parents'-"
        "rights claim-holder — routed HERE, v0.1) · workers · elderly · disabled · indigenous people."
        "<span class='rt'><b>NOT here →</b> children/students targeted for a not-tolerated "
        "characteristic (trans student barred from sports) → <b>characteristics_not_tolerated</b> (the "
        "targeting characteristic wins, §5b) · the fetus/unborn → <b>unborn</b>, never “children” (§5c) "
        "· migrant children → <b>vulnerable_situations</b> (the migration situation is the operative "
        "frame).</span>"
        "<span class='ex'><b>Examples:</b> “The ruling strips women of the ability to make their own "
        "medical decisions.” → women · “Parents, not bureaucrats, should decide what their kids are "
        "taught.” → parents.</span>",
    "characteristics_not_tolerated":
        "<b>characteristics_not_tolerated</b> — targeted for a characteristic others don't tolerate: "
        "<b>LGBTQ people</b> (incl. trans people — the equal_protection claim-holder in most LGBTQ "
        "coverage) · racial/ethnic minorities · religious minorities <i>as minorities</i> · linguistic "
        "minorities."
        "<span class='rt'><b>NOT here →</b> religious majorities/believers claiming free exercise → "
        "<b>affiliation_based</b> · migrants/refugees → <b>vulnerable_situations</b> (the migration "
        "situation governs; explicit racial profiling of citizens stays here).</span>"
        "<span class='ex'><b>Examples:</b> “The law singles out transgender kids and denies them care "
        "every other child can get” → here (characteristic beats age status) · “Same-sex couples would "
        "lose recognition of their marriages” → here.</span>",
    "vulnerable_situations":
        "<b>vulnerable_situations</b> — defined by a vulnerable <i>situation</i>, not a fixed identity: "
        "migrants/immigrants (incl. undocumented) · refugees · asylum-seekers · displaced people · "
        "<b>prisoners/detainees</b> (incl. immigration detention) · trafficking victims."
        "<span class='rt'><b>NOT here →</b> detained <i>demonstrators</i> → <b>protest_context</b> (the "
        "protest frame wins) · workers in exploitative conditions → <b>status_based</b> (workers), "
        "unless trafficking/forced-labor framing (→ here).</span>"
        "<span class='ex'><b>Examples:</b> “Asylum seekers were returned without a chance to make their "
        "case.” · “Detainees described weeks in shackles.”</span>"
        "<span class='rt'>Will dominate immigration coverage — that's signal. The interesting departures "
        "are paragraphs centering <b>public_state</b> instead.</span>",
    "protest_context":
        "<b>protest_context</b> — the rights issue arises in protest/assembly/collective action: "
        "demonstrators arrested · marches banned · organizers surveilled."
        "<span class='rt'><b>Careful:</b> the underlying cause's constituency is NOT the party — "
        "“protesters demanding abortion access were kettled” centers the <b>protesters</b> (their "
        "assembly claim), not women.</span>"
        "<span class='ex'><b>Example:</b> “Police arrested forty demonstrators outside the capitol.” "
        "(with a stage-1 assembly/justice label) → protest_context.</span>"
        "<span class='rt'><b>v0.2 — protest-basis beats identity (pilot #10):</b> students deported "
        "<i>for</i> pro-Palestine protesting, “particularly Muslim and Arab students” → protest_context "
        "— the identity is an aggravator, not the basis. Identity-targeting with protest as mere "
        "setting → characteristics_not_tolerated.</span>",
    "unborn":
        "<b>unborn</b> <i>(provisional)</i> — the fetus/embryo/“the unborn” framed as the party "
        "whose right (to life / personhood / protection) is at stake — the claim-holder of the "
        "right_to_life family. <b>v0.2 born-alive ruling (pilot #12):</b> an rtl claim's holder is "
        "unborn <i>including</i> born-alive abortion survivors (“a baby born alive in a botched "
        "abortion”)."
        "<span class='rt'><b>NOT “children” (§5c):</b> coding the unborn as status_based(children) "
        "would resolve the personhood dispute by coder fiat. This label counts the claim without "
        "endorsing it (the Dobbs-rule mirror). Born children <i>outside the rtl claim context</i> → "
        "<b>status_based</b>.</span>"
        "<span class='rt'><b>v0.2 (pilots #2, #13):</b> compound woman+fetus phrases (“guarding young "
        "college women and their unborn children”) → <b>status_based</b>; “chose life” narratives → "
        "<b>status_based</b> (the chooser) — unborn only when the fetus's claim is voiced in its own "
        "right (“her baby deserved to live”).</span>"
        "<span class='ex'><b>Examples:</b> “The law recognizes that unborn children have a right to "
        "life.” → unborn · “the most vulnerable — those without a voice” (stage-1 right_to_life) → "
        "unborn, implicit referent, medium.</span>",
    "public_state":
        "<b>public_state</b> <i>(v0.1 provisional)</i> — the general public or a governmental entity as "
        "claim-holder: citizens · taxpayers · local communities · crime victims framed as a class · a "
        "<b>state</b> claiming its own prerogative (pairs with stage-1 other:states-rights)."
        "<span class='rt'><b>NOT here →</b> a specific membership community (congregation, union local) "
        "→ <b>affiliation_based</b> · “women across the state” (a big status group) → "
        "<b>status_based</b> · parents as a class → <b>status_based</b>.</span>"
        "<span class='ex'><b>Examples:</b> “Residents say they have a right to safe streets as the "
        "crisis spills into their neighborhoods.” · “The state has a sovereign right to control its own "
        "border.”</span>",
    "other":
        "<b>other</b> — a party IS clearly centered but fits no label above. Say who in the evidence "
        "field (free-text now; enum candidates later)."
        "<span class='rt'>Not a dumping ground: can't tell who → <b>unknown</b>; no party at all → "
        "<b>unspecified</b>.</span>",
    "unspecified":
        "<b>unspecified</b> — the rights claim attaches to <b>no discernible party</b>: abstract "
        "doctrine (“the Constitution protects privacy”), institutional process, a right discussed in "
        "the abstract."
        "<span class='rt'>Expected to be common and correct — don't force a party onto an abstract "
        "claim. Evidence field can stay empty.</span>"
        "<span class='rt'><b>v0.2 — resolve referents first (pilot #3):</b> when the paragraph names "
        "the <i>claim</i> but not its holder (“the sex-based discrimination claim”), use the ARTICLE "
        "to resolve who it belongs to before falling back here. unspecified is not an escape hatch."
        "</span>"
        "<span class='rt'><b>v0.2 — trap items (pilot #5):</b> if the stage-1 label or issue tag is "
        "visibly wrong, code the paragraph as it reads (unspecified/unknown are fine) and note the "
        "upstream error.</span>",
    "unknown":
        "<b>unknown</b> — a party may be centered but you can't confidently identify who. Use "
        "sparingly; prefer a low-confidence label when you CAN name the party.</span>",
}

GUARD = ("<b>Whose right — not who acts, not who speaks (§5a):</b> governors, courts, agencies, advocacy "
         "orgs, quoted experts are the story's <i>machinery</i> — code them only if <i>their</i> rights "
         "are framed as at stake. &middot; <b>One label:</b> the party most directly described as "
         "experiencing the rights issue — resolve against the stage-1 claim(s) shown above (§5f). "
         "&middot; <b>Exemplar individuals code as their group</b> (§4.1). &middot; <b>Salience, not "
         "sympathy:</b> “so-called women's rights are a smokescreen” still centers women. &middot; "
         "<b>v0.2:</b> code the claim the paragraph <i>develops</i>, not the movement frame it evokes "
         "(§5i) &middot; evidence must <b>name the party</b> — if label and evidence point at different "
         "parties, re-check the label (§3.5). &middot; Genuinely ambiguous → keep the label, mark "
         "<b>low</b>.")


def build(instances_path=None, out_path=None, key="affected_pilot_v0_1", prefill_path=PREFILL_FILE):
    instances_path = pathlib.Path(instances_path) if instances_path else INSTANCES
    out_path = pathlib.Path(out_path) if out_path else OUT
    if not instances_path.is_absolute():
        instances_path = config.REPO_ROOT / instances_path
    if not out_path.is_absolute():
        out_path = config.REPO_ROOT / out_path
    spec = json.loads(instances_path.read_text())

    prefill, pre_ver = {}, 0
    if prefill_path and pathlib.Path(prefill_path).exists():
        pf = json.loads(pathlib.Path(prefill_path).read_text())
        pre_ver = pf.get("prefill_version", 1)
        for x in pf["items"]:
            prefill[str(x["n"])] = {"party": x.get("party"),
                                    "evidence": x.get("evidence", ""),
                                    "confidence": x.get("confidence"),
                                    "why": x.get("why", "")}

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
        stage1 = [{"fam": f, "ev": html.escape((d.get("evidence") or "")[:220])}
                  for f, d in (inst.get("stage1") or {}).items()]
        # BLIND: pole / kind (seed theme) / outlet deliberately not included.
        data.append({"n": i, "uuid": inst["uuid"], "para_idx": idx,
                     "issue": inst["issue"], "para": html.escape(para),
                     "full": full_html, "stage1": stage1})

    html_out = (TEMPLATE.replace("__DATA__", json.dumps(data, separators=(",", ":")))
                        .replace("__PINFO__", json.dumps(PINFO, separators=(",", ":")))
                        .replace("__GUARD__", json.dumps(GUARD))
                        .replace("__PREFILL__", json.dumps(prefill, separators=(",", ":")))
                        .replace("__PREVER__", str(pre_ver))
                        .replace("__KEY__", key))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_out, encoding="utf-8")
    print(f"[affected-pilot] wrote {out_path.relative_to(config.REPO_ROOT)}  "
          f"({len(data)} paragraphs, {len(prefill)} gold-prefilled, {out_path.stat().st_size:,} bytes)")
    if missing:
        print(f"[affected-pilot] WARNING — {len(missing)} unresolved: {', '.join(missing)}")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Affected-Party Pilot — coder</title>
<style>
:root{--font:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
 --bg:#f7f6f2;--card:#fff;--tx:#1a1a18;--tx2:#5f5e5a;--tx3:#8a897f;--bd:rgba(0,0,0,.14);
 --bdh:rgba(0,0,0,.3);--accent:#2f6f4f;--core:#33608f;--prov:#8a5a2f;--focus:#fff7e0;--neg:#a04545;}
@media(prefers-color-scheme:dark){:root{--bg:#1d1d1b;--card:#2a2a27;--tx:#ededeb;--tx2:#b4b2a9;
 --tx3:#888780;--bd:rgba(255,255,255,.14);--bdh:rgba(255,255,255,.3);--accent:#6fbf95;
 --core:#7ea8d8;--prov:#d0a06a;--focus:#39341f;--neg:#d88080;}}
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
.s1{font-size:12.5px;border:0.5px solid var(--bd);border-left:3px solid var(--core);border-radius:8px;
 padding:8px 11px;margin:0 0 10px;background:var(--bg)}
.s1 .h{font-size:11px;color:var(--tx3);text-transform:uppercase;letter-spacing:.04em;margin-bottom:4px}
.s1 .r{margin:3px 0}.s1 b{color:var(--core)}
.s1 .q{color:var(--tx2);font-style:italic}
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
.opt.core.sel{background:rgba(51,96,143,.16);border-color:var(--core)}
.opt.prov.sel{background:rgba(138,90,47,.16);border-color:var(--prov)}
.opt.res.sel{background:rgba(47,111,79,.14);border-color:var(--accent)}
.ib{display:inline-flex;align-items:center;justify-content:center;width:15px;height:15px;border-radius:50%;
 border:0.5px solid var(--bdh);font-size:10.5px;font-style:italic;font-family:Georgia,"Times New Roman",serif;
 color:var(--tx2);cursor:help;margin-left:6px;vertical-align:1px;line-height:1}
.ib:hover,.ib.open{border-color:var(--core);color:var(--core);background:rgba(51,96,143,.12)}
.finfo{font-size:12.5px;color:var(--tx2);border:0.5px solid var(--bd);border-left:3px solid var(--core);
 border-radius:8px;padding:8px 11px;margin:6px 0 8px;line-height:1.55;background:var(--bg)}
.finfo b{color:var(--tx)}
.finfo .rt,.finfo .ex{display:block;margin-top:5px}
.card.goldcard{border-color:#c9a227;border-width:1px}
.t-gold{background:rgba(201,162,39,.18);color:#a97b00}
@media(prefers-color-scheme:dark){.t-gold{color:#e3c25f}}
.why{font-size:12.5px;color:var(--tx2);border:0.5px solid rgba(201,162,39,.45);border-left:3px solid #c9a227;
 border-radius:8px;padding:8px 11px;margin:0 0 10px;line-height:1.55;background:rgba(201,162,39,.06)}
.why b{color:var(--tx)}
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
<h1>Affected-Party Pilot — code these paragraphs</h1>
<p class="sub">Each paragraph already carries <b>stage-1 rights labels</b> (shown per card). Your question: <b>whose right does this paragraph frame as at stake?</b> Assign <b>exactly one</b> party label + an evidence span + confidence. Codebook: <code>codebook/affected_party_codebook.md</code> (v0.1). Autosaves locally — export when done.</p>
<div class="legend">
<b>Pick the ONE party most directly described as experiencing the rights issue.</b>
<div class="fam">🔵 <b>Core</b> — <b>individual:</b> a specific person <i>as</i> a person (rare — see exemplar rule) &nbsp;·&nbsp; <b>affiliation_based:</b> press · believers · unions · professions (doctors!) &nbsp;·&nbsp; <b>status_based:</b> women · children/students · <b>parents</b> · workers · elderly · disabled &nbsp;·&nbsp; <b>characteristics_not_tolerated:</b> LGBTQ/trans · racial/ethnic/religious minorities &nbsp;·&nbsp; <b>vulnerable_situations:</b> migrants · refugees · asylum-seekers · detainees &nbsp;·&nbsp; <b>protest_context:</b> demonstrators</div>
<div class="fam">🟠 <b>Provisional (v0.1)</b> — <b>unborn:</b> the fetal claim-holder (never “children”) &nbsp;·&nbsp; <b>public_state:</b> citizens · taxpayers · communities · crime victims as a class · the state itself</div>
<div class="fam">⚪ <b>Residual</b> — <b>other:</b> a party is centered, no label fits (say who) &nbsp;·&nbsp; <b>unspecified:</b> abstract claim, no discernible party (common + correct!) &nbsp;·&nbsp; <b>unknown:</b> can't tell (sparingly)</div>
🔑 <b>Affected party ≠ actor ≠ speaker.</b> Exemplar individuals → their group. Identity beats status when the issue targets the identity (trans kids → characteristics_not_tolerated). 🙈 You're blind to the outlet — judge the text.
</div>
<div class="bar"><span class="prog" id="prog">0 / 0 coded</span>
<button class="btn" id="exp">⬇ Export JSON</button><button class="btn" id="cpy">⧉ Copy JSON</button></div>
<div id="cards"></div>
</div>
<script>
var D=__DATA__;
var PARTIES=[["individual","core"],["affiliation_based","core"],["status_based","core"],
 ["characteristics_not_tolerated","core"],["vulnerable_situations","core"],["protest_context","core"],
 ["unborn","prov"],["public_state","prov"],
 ["other","res"],["unspecified","res"],["unknown","res"]];
var PINFO=__PINFO__;
var GUARD=__GUARD__;
var PRE=__PREFILL__;
var CONF=[["high","high"],["medium","med"],["low","low"]];
var NOEV={unspecified:1,unknown:1};
var KEY="__KEY__";
var ans=JSON.parse(localStorage.getItem(KEY)||"{}");
var PREFLAG=KEY+"_prefill_v__PREVER__";
if(Object.keys(PRE).length&&!localStorage.getItem(PREFLAG)){
 Object.keys(PRE).forEach(function(k){
   ans[k]={party:PRE[k].party,evidence:PRE[k].evidence||"",confidence:PRE[k].confidence,
           note:(ans[k]&&ans[k].note)||""};});
 localStorage.setItem(PREFLAG,"1");localStorage.setItem(KEY,JSON.stringify(ans));}
function save(){localStorage.setItem(KEY,JSON.stringify(ans));prog();}
function coded(a){return a&&a.party;}
function prog(){var c=D.filter(function(d){return coded(ans[d.n]);}).length;
 document.getElementById("prog").textContent=c+" / "+D.length+" coded";
 D.forEach(function(d){var el=document.getElementById("card"+d.n);if(el)el.classList.toggle("done",coded(ans[d.n]));});}
var box=document.getElementById("cards");
D.forEach(function(d){
 var a=ans[d.n]=ans[d.n]||{};
 var pre=PRE[d.n];
 var c=document.createElement("div");c.className="card"+(pre?" goldcard":"");c.id="card"+d.n;
 var s1=d.stage1.map(function(s){return '<div class="r"><b>'+s.fam+'</b> — <span class="q">“'+s.ev+'”</span></div>';}).join("");
 var btns=PARTIES.map(function(f){
   return '<span class="opt '+f[1]+(a.party===f[0]?" sel":"")+'" data-p="'+f[0]+'">'+f[0]+
     '<span class="ib" data-info="'+f[0]+'">i</span></span>';}).join("");
 c.innerHTML='<div class="meta"><span class="tag t-iss">'+d.issue+'</span>'+
   (pre?'<span class="tag t-gold">★ gold — worked example</span>':'')+
   '<span class="idx">#'+d.n+' / '+D.length+'</span></div>'+
   '<div class="para">'+d.para+'</div>'+
   '<div class="s1"><div class="h">stage-1 rights claim(s) — whose right is at stake?</div>'+s1+'</div>'+
   (pre?'<div class="why"><b>Why this answer:</b> '+pre.why+'</div>':'')+
   '<details><summary>Show full article (context)</summary><div class="full">'+d.full+'</div></details>'+
   '<div class="guard">'+GUARD+'</div>'+
   '<span class="lbl">affected party (exactly one) — ⓘ = definition, routing, examples</span>'+
   '<div class="fams">'+btns+'</div>'+
   '<div class="finfo" id="fi'+d.n+'" hidden></div>'+
   '<div id="subs'+d.n+'"></div>'+
   '<div class="note-wrap"><textarea id="nt'+d.n+'" placeholder="one-line reasoning (esp. if hard / a tie / other)">'+(a.note||"")+'</textarea></div>';
 box.appendChild(c);
 var subs=c.querySelector("#subs"+d.n);
 function subBlock(){
   subs.innerHTML="";
   if(!a.party||NOEV[a.party]&&a.party!=="other")
     {if(a.party){var t=document.createElement("div");t.className="sub-lbl";
       t.innerHTML='<div class="name">'+a.party+'</div>'+
       '<div class="row"><span class="rl">confidence</span>'+CONF.map(function(s){return '<span class="mini'+(a.confidence===s[0]?" sel":"")+'" data-cf="'+s[0]+'">'+s[1]+'</span>';}).join("")+'</div>';
       wire(t);subs.appendChild(t);}return;}
   var div=document.createElement("div");div.className="sub-lbl";
   div.innerHTML='<div class="name">'+a.party+'</div>'+
     '<input type="text" placeholder="evidence span — short quote FROM THIS PARAGRAPH naming/identifying the party'+(a.party==="other"?" + WHO they are":"")+'" value="'+(a.evidence||"").replace(/"/g,"&quot;")+'">'+
     '<div class="row"><span class="rl">confidence</span>'+CONF.map(function(s){return '<span class="mini'+(a.confidence===s[0]?" sel":"")+'" data-cf="'+s[0]+'">'+s[1]+'</span>';}).join("")+'</div>';
   div.querySelector("input").oninput=function(e){a.evidence=e.target.value;save();};
   wire(div);subs.appendChild(div);
 }
 function wire(div){
   div.querySelectorAll("[data-cf]").forEach(function(m){m.onclick=function(){a.confidence=m.getAttribute("data-cf");
     div.querySelectorAll("[data-cf]").forEach(function(x){x.classList.toggle("sel",x===m);});save();};});
 }
 subBlock();
 var fi=c.querySelector("#fi"+d.n),curInfo=null;
 function toggleInfo(p,ib){
   c.querySelectorAll(".ib").forEach(function(x){x.classList.remove("open");});
   if(curInfo===p){fi.hidden=true;curInfo=null;return;}
   fi.innerHTML=PINFO[p]||"";fi.hidden=false;curInfo=p;if(ib)ib.classList.add("open");}
 c.querySelectorAll("[data-p]").forEach(function(b){b.onclick=function(ev){
   var t=ev.target;
   if(t.classList&&t.classList.contains("ib")){toggleInfo(t.getAttribute("data-info"),t);return;}
   var p=b.getAttribute("data-p");
   if(a.party===p){a.party=null;a.evidence="";a.confidence=null;}
   else{a.party=p;if(NOEV[p])a.evidence="";}
   c.querySelectorAll("[data-p]").forEach(function(x){x.classList.toggle("sel",x.getAttribute("data-p")===a.party);});
   subBlock();save();};});
 c.querySelector("#nt"+d.n).oninput=function(e){a.note=e.target.value;save();};
});
function results(){return D.map(function(d){var a=ans[d.n]||{};
 return {n:d.n,uuid:d.uuid,para_idx:d.para_idx,issue:d.issue,
   party:a.party||null,evidence:a.evidence||"",confidence:a.confidence||null,note:a.note||""};});}
document.getElementById("exp").onclick=function(){
 var blob=new Blob([JSON.stringify(results(),null,1)],{type:"application/json"});
 var u=URL.createObjectURL(blob),x=document.createElement("a");x.href=u;x.download="affected_pilot_labels.json";x.click();URL.revokeObjectURL(u);};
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
    ap.add_argument("--key", default="affected_pilot_v0_1", help="localStorage key (unique per coding set)")
    ap.add_argument("--prefill", default=str(PREFILL_FILE),
                    help="gold JSON to prefill as worked examples ('' for a clean tool)")
    a = ap.parse_args()
    build(a.instances, a.out, a.key, a.prefill or None)
