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
# Adjudicated gold prefilled into the tool as WORKED EXAMPLES (badge + why-note per card).
# Auto-used when the file exists; pass --prefill "" to build a clean tool.
PREFILL_FILE = config.REPO_ROOT / "data" / "pilot" / "rights_pilot_gold_1_20.json"

# Per-family guidance shown by the (i) icon next to each chip — condensed from
# codebook/rights_codebook.md §4/§5 (definition, cues, boundary routing, worked
# examples). Keep in sync with the codebook when it revs. Currently: v0.3.
FINFO = {
    "physical_integrity":
        "<b>physical_integrity</b> — bodily security of the person: protection from killing, "
        "disappearance, torture/cruel treatment, imprisonment <i>because of who someone is or what "
        "they believe</i>, mass atrocity."
        "<br><b>Cues:</b> killed in custody · lethal force · disappeared, never seen again · torture · "
        "political imprisonment · genocide / ethnic cleansing."
        "<span class='rt'><b>NOT here →</b> detention framed as lacking a hearing/due process → "
        "<b>justice</b> · conditions of the incarcerated → <b>justice</b> (unless it rises to "
        "torture/violence — then may be both) · restriction on movement → <b>empowerment</b> · fetal "
        "“right to life” → <b>right_to_life</b> (this family is violence against <i>born</i> persons)."
        "</span><span class='ex'><b>Examples:</b> “Officers tortured detainees to extract confessions.” "
        "· implicit: “Dozens were taken from their homes during the raid and have not been seen since.” "
        "(disappearance) · multi: “He was jailed for organizing the protest and beaten in his cell.” → "
        "also <b>empowerment</b> (assembly).</span>"
        "<span class='rt'><b>Seam:</b> <i>why</i> detained (their politics/identity) = "
        "physical_integrity; <i>how</i> the process failed (no hearing/lawyer) = justice — often "
        "both.</span>",
    "empowerment":
        "<b>empowerment</b> — civil &amp; political liberties enabling participation in public life: "
        "expression, belief, movement, assembly, electoral voice; women's / indigenous peoples' "
        "participation rights."
        "<br><b>Cues:</b> speech &amp; press · religion (free exercise, establishment) · domestic "
        "movement · foreign movement &amp; travel (<b>central to immigration</b>) · assembly / protest / "
        "organizing · voting, voter access/suppression · women's political-social-economic rights · "
        "tribal sovereignty, land."
        "<span class='rt'><b>NOT here →</b> collective action <i>as workers</i> (union, strike) → "
        "<b>worker</b> · equal-treatment / anti-discrimination framing of a group's status → "
        "<b>equal_protection</b> · privacy / bodily-autonomy / intimate-liberty → "
        "<b>privacy_autonomy</b> · the court-process side → <b>justice</b>.</span>"
        "<span class='ex'><b>Examples:</b> “The ordinance bans peaceful demonstrations downtown.” "
        "(assembly) · implicit: “The order would stop families from crossing the border to seek "
        "safety.” (foreign movement) · “Reporters covering the raid were arrested and held without "
        "charge.” → press + <b>justice</b>.</span>"
        "<span class='rt'><b>Seam:</b> a “don't say gay” speech restriction or a religious-exemption "
        "clash stays HERE (the 1st-Am. liberty) even in an LGBTQ story — only the <i>equality</i> or "
        "<i>privacy</i> dimension routes to the constitutional families.</span>",
    "worker":
        "<b>worker</b> — rights <i>in the context of work</i>: organizing, fair conditions, fair pay, "
        "freedom from exploitation at work."
        "<br><b>Cues:</b> form unions / bargain collectively · forced or compulsory labor · child labor "
        "· minimum wage · occupational safety &amp; health · working hours · human trafficking · "
        "discrimination in hiring/treatment <b>at work only</b>."
        "<span class='rt'><b>NOT here →</b> general (non-workplace) discrimination → "
        "<b>equal_protection</b> · speech/assembly not tied to labor → <b>empowerment</b> · "
        "trafficking/forced labor framed primarily as bodily violence/captivity → may also be "
        "<b>physical_integrity</b>.</span>"
        "<span class='ex'><b>Examples:</b> “The plant fired workers for trying to form a union.” · "
        "implicit: “Laborers worked 16-hour shifts with no way to refuse and no overtime pay.” (hours + "
        "forced labor + wage).</span>",
    "justice":
        "<b>justice</b> — fair process and the rule of law: fair trials, independent courts, freedom "
        "for rights advocates, humane/lawful treatment of the detained."
        "<br><b>Cues:</b> fair trial — due process, a hearing, counsel, notice (<b>central to "
        "immigration detention</b>) · judicial independence (court-packing, removing judges) · "
        "human-rights-NGO freedom · prisoners' rights (lawful, humane conditions)."
        "<span class='rt'><b>NOT here →</b> detained <i>because of</i> belief/identity → "
        "<b>physical_integrity</b> · torture/violence against detainees → <b>physical_integrity</b> "
        "(may be both) · the substantive liberty at stake (speech, movement, privacy) → "
        "<b>empowerment</b> / <b>privacy_autonomy</b>.</span>"
        "<span class='ex'><b>Examples:</b> “Judges who ruled against the policy were removed from the "
        "bench.” · implicit (canonical): “Asylum seekers were turned back without any chance to make "
        "their case.” (fair trial).</span>"
        "<span class='rt'><b>Seam:</b> “held without a hearing” = justice; “barred from entering” = "
        "empowerment; both together if both framed.</span>",
    "privacy_autonomy":
        "<b>privacy_autonomy</b> — the protected private sphere: control over one's own body, medical "
        "decisions, intimate/family life, personal information. <i>(14th-Am. substantive due process: "
        "Griswold → Lawrence; the liberty CIRIGHTS has no home for.)</i>"
        "<br><b>Cues:</b> bodily autonomy, “my body, my choice” · reproductive &amp; medical "
        "decision-making · contraception · intimate/sexual conduct · marriage &amp; family life framed "
        "as <b>personal freedom</b> · parental control of child-rearing &amp; education (“parents' "
        "rights”) · medical / informational / data privacy · state out of private decisions."
        "<span class='rt'><b>NOT here →</b> speech / religion / assembly → <b>empowerment</b> (don't "
        "re-file 1st-Am. claims) · the equal-treatment framing of the same issue → "
        "<b>equal_protection</b> (the equality claim is a separate label — often BOTH) · fetal “right "
        "to life” → <b>right_to_life</b> · search-and-seizure that's really about fair process → "
        "<b>justice</b>.</span>"
        "<span class='ex'><b>Examples:</b> “Women have a right to make their own decisions about their "
        "own bodies.” · implicit: “The government shouldn't be in the exam room between a woman and her "
        "doctor.” · multi: “Same-sex couples deserve the same freedom to marry the person they love.” → "
        "also <b>equal_protection</b>.</span>"
        "<span class='rt'><b>⚠️ Dobbs rule:</b> code the abortion-autonomy claim as <i>invoked in the "
        "text</i> — it's a contested frame, not settled law; we measure that the claim is made.</span>",
    "equal_protection":
        "<b>equal_protection</b> — equal treatment, equal legal recognition, protection from "
        "discrimination <b>outside the workplace</b>. <i>(14th-Am. Equal Protection: Loving, Obergefell "
        "equality prong, Bostock.)</i>"
        "<br><b>Cues:</b> LGBTQ equality &amp; legal recognition (marriage recognition, equal benefits) "
        "· discrimination by sexual orientation, gender identity, race, sex, religion, national origin "
        "· “equal rights” / “treated the same” · second-class-citizen framing · suspect-class "
        "argumentation."
        "<span class='rt'><b>NOT here →</b> workplace-specific discrimination → <b>worker</b> · women's "
        "political/social/economic <i>participation</i> → <b>empowerment</b> · voting equality / "
        "electoral access → <b>empowerment</b> · the <i>liberty</i> side of the claim (bodily autonomy, "
        "marriage-as-freedom) → <b>privacy_autonomy</b> (often both).</span>"
        "<span class='ex'><b>Examples:</b> “Denying them the right to marry treats gay couples as "
        "second-class citizens.” · implicit: “Trans students are being singled out and shut out of "
        "programs everyone else can join.” · same-sex marriage is the canonical dual-frame → "
        "equal_protection + privacy_autonomy.</span>"
        "<span class='rt'><b>v0.3 — the contest side counts:</b> a paragraph voicing the "
        "<i>justification for restricting</i> the claim invokes this family with stance = "
        "<b>contest-deny</b> — e.g., a governor signing a trans sports ban: “ensures fairness and safety "
        "in women's sports” → equal_protection (contest-deny). The claim-holder doesn't have to speak in "
        "the paragraph.</span>",
    "right_to_life":
        "<b>right_to_life</b> — the asserted fetal/unborn personhood or “right to life” claim: the "
        "pro-life counter-frame to privacy_autonomy. <i>(Asserted &amp; contested, not settled law — "
        "code the framing, not its validity.)</i>"
        "<br><b>Cues:</b> “right to life” · fetal / unborn personhood · “protect the unborn” · "
        "14th-Am. personhood arguments applied to the fetus."
        "<span class='rt'><b>NOT here →</b> bodily-autonomy / choice framing → <b>privacy_autonomy</b> "
        "(the opposing frame) · general “sanctity of life” / religious-morality language asserting no "
        "right or personhood → not a rights label (or <b>other</b>) · state killing of <i>born</i> "
        "persons (death penalty, custody deaths) → <b>physical_integrity</b>.</span>"
        "<span class='ex'><b>Examples:</b> “Every unborn child has a right to life.” · implicit: “At "
        "six weeks there's a heartbeat — that's a person the law should protect.”</span>"
        "<span class='rt'><b>v0.3 — context-dependent implicit case:</b> “protects every child” spoken "
        "<i>at the March for Life</i> → right_to_life, <b>low</b> confidence (“every child” includes the "
        "unborn there). The same words in a child-welfare story → no rights label.</span>",
    "other":
        "<b>other</b> — you're confident the paragraph <b>does</b> make a rights claim, but it fits "
        "none of the seven families. Name what kind of right it is in the evidence field (free-text "
        "now; these become enum candidates later — e.g. property, gun rights/2nd Am., healthcare-as-a-"
        "right)."
        "<span class='rt'><b>v0.3 — states'-rights rule:</b> rights language whose holder is a "
        "<i>government</i> (“Texas' right to act independently,” “states' rights”) is ALWAYS "
        "<b>other</b> (note “states-rights”), never a person-rights family. The seven families code "
        "rights of persons and groups.</span>"
        "<span class='rt'>Not a dumping ground for hard calls — if the problem is that you <i>can't "
        "tell</i>, use <b>unknown</b>; if there's no rights claim at all, use "
        "<b>rights-negative</b>.</span>",
    "unknown":
        "<b>unknown</b> — something rights-adjacent may be present, but you can't confidently say it's "
        "a rights claim or which family it belongs to. Flags the paragraph for review."
        "<span class='rt'>Distinct from <b>rights-negative</b> (confident there's no rights claim). "
        "Prefer a low-confidence family label over unknown when you <i>can</i> name the family.</span>"
        "<span class='rt'><b>v0.3 — not for fights about a right:</b> when the dispute IS about the "
        "right (“what's at stake here is not a constitutional right for women but the fate of field "
        "hockey”), code that right's family + contest-deny/neutral-mention — the argument names its own "
        "family.</span>",
    "rights_negative":
        "<b>rights-negative</b> — the paragraph makes <b>no</b> rights claim: pure horse-race, "
        "logistics, scene-setting, procedural news, legal-fact reporting, or a quote with no rights "
        "framing."
        "<span class='rt'><b>v0.3 — claim, not topic (the #1 pilot error):</b> being <i>about</i> a "
        "rights-adjacent domain is not enough — someone in the paragraph must actually make or contest "
        "a claim. “Loosening labor laws” (policy description) ≠ worker; “the graphic novel is found in "
        "school libraries” (descriptive) ≠ equal_protection; bill horse-race ≠ justice. If the family "
        "only comes to mind because of the article's topic → rights-negative. A label that feels "
        "“very obscure” is usually this gate firing.</span>"
        "<span class='rt'>But: implicit still counts (“detained without a hearing” ⇒ fair trial) and so "
        "does the <b>contest side</b> (a restriction's justification ⇒ the restricted family, "
        "contest-deny) — check both before marking negative.</span>",
}


def build(instances_path=None, out_path=None, key="rights_pilot_v0_2", prefill_path=PREFILL_FILE):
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
            prefill[str(x["n"])] = {"rights_negative": bool(x.get("rights_negative")),
                                    "families": x.get("families") or {},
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
        # BLIND: pole / kind (seed theme) / outlet deliberately not included.
        data.append({"n": i, "uuid": inst["uuid"], "para_idx": idx,
                     "issue": inst["issue"], "para": html.escape(para),
                     "full": full_html})

    html_out = (TEMPLATE.replace("__DATA__", json.dumps(data, separators=(",", ":")))
                        .replace("__FINFO__", json.dumps(FINFO, separators=(",", ":")))
                        .replace("__PREFILL__", json.dumps(prefill, separators=(",", ":")))
                        .replace("__PREVER__", str(pre_ver))
                        .replace("__KEY__", key))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_out, encoding="utf-8")
    print(f"[rights-pilot] wrote {out_path.relative_to(config.REPO_ROOT)}  "
          f"({len(data)} paragraphs, {len(prefill)} gold-prefilled, {out_path.stat().st_size:,} bytes)")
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
.ib{display:inline-flex;align-items:center;justify-content:center;width:15px;height:15px;border-radius:50%;
 border:0.5px solid var(--bdh);font-size:10.5px;font-style:italic;font-family:Georgia,"Times New Roman",serif;
 color:var(--tx2);cursor:help;margin-left:6px;vertical-align:1px;line-height:1}
.ib:hover,.ib.open{border-color:var(--cir);color:var(--cir);background:rgba(51,96,143,.12)}
.finfo{font-size:12.5px;color:var(--tx2);border:0.5px solid var(--bd);border-left:3px solid var(--cir);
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
var FINFO=__FINFO__;
var PRE=__PREFILL__;
var CONF=[["high","high"],["medium","med"],["low","low"]];
var STANCE=[["assert-defend","assert-defend"],["contest-deny","contest-deny"],["neutral-mention","neutral-mention"]];
var KEY="__KEY__";
var ans=JSON.parse(localStorage.getItem(KEY)||"{}");
// Load the gold worked-examples ONCE per prefill version (your edits after that are kept).
var PREFLAG=KEY+"_prefill_v__PREVER__";
if(Object.keys(PRE).length&&!localStorage.getItem(PREFLAG)){
 Object.keys(PRE).forEach(function(k){
   ans[k]={rights_negative:PRE[k].rights_negative,families:PRE[k].families,note:(ans[k]&&ans[k].note)||""};});
 localStorage.setItem(PREFLAG,"1");localStorage.setItem(KEY,JSON.stringify(ans));}
function save(){localStorage.setItem(KEY,JSON.stringify(ans));prog();}
function coded(a){return a&&(a.rights_negative||(a.families&&Object.keys(a.families).length>0));}
function prog(){var c=D.filter(function(d){return coded(ans[d.n]);}).length;
 document.getElementById("prog").textContent=c+" / "+D.length+" coded";
 D.forEach(function(d){var el=document.getElementById("card"+d.n);if(el)el.classList.toggle("done",coded(ans[d.n]));});}
var box=document.getElementById("cards");
D.forEach(function(d){
 var a=ans[d.n]=ans[d.n]||{};a.families=a.families||{};
 var pre=PRE[d.n];
 var c=document.createElement("div");c.className="card"+(pre?" goldcard":"");c.id="card"+d.n;
 var famBtns=FAMS.map(function(f){
   return '<span class="opt '+f[1]+(a.families[f[0]]?" sel":"")+'" data-fam="'+f[0]+'">'+f[0]+
     '<span class="ib" data-info="'+f[0]+'">i</span></span>';}).join("");
 c.innerHTML='<div class="meta"><span class="tag t-iss">'+d.issue+'</span>'+
   (pre?'<span class="tag t-gold">★ gold — worked example</span>':'')+
   '<span class="idx">#'+d.n+' / '+D.length+'</span></div>'+
   '<div class="para">'+d.para+'</div>'+
   (pre?'<div class="why"><b>Why this answer:</b> '+pre.why+'</div>':'')+
   '<details><summary>Show full article (context)</summary><div class="full">'+d.full+'</div></details>'+
   '<div class="guard"><b>Claim, not topic:</b> someone in the paragraph must make/contest a claim — domain-adjacent description → <b>rights-negative</b>. &middot; <b>Contest side counts:</b> a restriction\'s justification invokes the restricted family (contest-deny). &middot; Each label needs its own claim + <b>verbatim</b> evidence. &middot; Genuinely ambiguous → keep the label, mark <b>low</b> confidence.</div>'+
   '<span class="lbl">families invoked (any that apply) — ⓘ = definition, cues, routing, examples</span>'+
   '<div class="fams">'+famBtns+'<span class="opt negb'+(a.rights_negative?" sel":"")+'" data-neg="1">✕ rights-negative (no rights framing)<span class="ib" data-info="rights_negative">i</span></span></div>'+
   '<div class="finfo" id="fi'+d.n+'" hidden></div>'+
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
 var fi=c.querySelector("#fi"+d.n),curInfo=null;
 function toggleInfo(fam,ib){
   c.querySelectorAll(".ib").forEach(function(x){x.classList.remove("open");});
   if(curInfo===fam){fi.hidden=true;curInfo=null;return;}
   fi.innerHTML=FINFO[fam]||"";fi.hidden=false;curInfo=fam;if(ib)ib.classList.add("open");}
 function infoClick(ev){var t=ev.target;
   if(t.classList&&t.classList.contains("ib")){toggleInfo(t.getAttribute("data-info"),t);return true;}
   return false;}
 c.querySelectorAll("[data-fam]").forEach(function(b){b.onclick=function(ev){
   if(infoClick(ev))return;
   var fam=b.getAttribute("data-fam");
   if(a.families[fam]){delete a.families[fam];b.classList.remove("sel");
     var e=document.getElementById("sub"+d.n+fam);if(e)e.remove();}
   else{a.families[fam]={evidence:"",confidence:null,stance:null};b.classList.add("sel");
     a.rights_negative=false;c.querySelector("[data-neg]").classList.remove("sel");
     subs.appendChild(subBlock(fam));}
   save();};});
 c.querySelector("[data-neg]").onclick=function(ev){
   if(infoClick(ev))return;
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
    ap.add_argument("--prefill", default=str(PREFILL_FILE),
                    help="gold JSON to prefill as worked examples ('' for a clean tool)")
    a = ap.parse_args()
    build(a.instances, a.out, a.key, a.prefill or None)
