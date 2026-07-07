"""
affected_party_llm.py — the LLM affected-party classifier (pilot dry-run).

Applies codebook/affected_party_codebook.md (v0.2) to each pilot paragraph:
SINGLE-LABEL over 6 core + 2 provisional party labels + 3 residuals, with an
evidence span (short quote naming/identifying the party), a confidence, and a
one-line rationale. Stage 2 of the two-stage design: the model receives the
paragraph, the full article as context, AND the stage-1 rights labels +
evidence spans (codebook decision #3 — "whose right" is only well-posed
relative to a claim). Cheap model first per the locked policy (gpt-5-nano,
pinned; config.MODEL_NAME / MODEL_TEMPERATURE).

The LLM sees EXACTLY what the human coder sees — paragraph + article +
stage-1 labels — and is BLIND to outlet/pole/sampling-kind, so agreement is a
fair validation.

Usage:
    python src/affected_party_llm.py                       # all 78 pilot paragraphs
    python src/affected_party_llm.py --limit 1             # connectivity smoke test
    python src/affected_party_llm.py --gold affected_pilot_labels_pass1.json

Needs OPENAI_API_KEY in the environment or the .env file at the repo root.

Writes:  data/pilot/affected_pilot_llm_<model>_<tag>.json
Prints:  agreement vs human labels when a gold/labels file exists
         (exact accuracy, per-label P/R/F1, Cohen's kappa, disagreements)
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402
from build_stance_pilot import FULLTEXT  # noqa: E402
from stance_llm import load_api_key  # noqa: E402

INSTANCES = config.REPO_ROOT / "data" / "pilot" / "affected_pilot_instances.json"
# David's coder export (pass 1) — scored against when present.
GOLD = config.REPO_ROOT / "data" / "pilot" / "affected_pilot_labels_pass1.json"

PARTIES = ["individual", "affiliation_based", "status_based",
           "characteristics_not_tolerated", "vulnerable_situations", "protest_context",
           "unborn", "public_state", "other", "unspecified", "unknown"]

PROMPT_TAG = "apv03"  # affected-party prompt rev. Lineage: apv01 (codebook v0.1 zero-shot) -> apv02
                      # (codebook v0.2, round-1 triage: anti-status_based-default warning, identity-
                      # beats-status + protest-basis strengthened with pilot examples, context referent
                      # resolution required before unspecified, other != named person, born-alive ->
                      # unborn, compound woman+fetus -> status_based, chose-life -> chooser, trap rule,
                      # evidence must name the party) -> apv03 (locked-78 error classes: speaker/actor
                      # != party hardened with worked negatives [first-person narrators, pundits, the
                      # official whose action is challenged]; individual gated on which-group-does-this-
                      # person-instantiate; pronoun/generic-'they' referent resolution -> code the
                      # resolved group; DEVELOPS-beats-QUOTES rule for multi-claim paragraphs;
                      # medication-access -> patients; birthright children -> vulnerable_situations;
                      # membership orgs -> affiliation; protest performers -> protest_context;
                      # boilerplate -> unspecified). TUNED ON THE LOCKED 78 — ext1 is the out-of-sample
                      # test (overfitting guard: no further pilot-78 iteration). Bump on SYSTEM change.

# NOTE: the SYSTEM string below says "codebook v0.1" — that inert label is LOCKED as-is because the
# committed apv03 outputs (pilot / ext1 / the 6,345-para slice) were generated with this exact prompt;
# editing it would break the apv03 tag->prompt correspondence. The RULES encoded below are codebook
# v0.2 (see PROMPT_TAG lineage + codebook/changelog.md); the version token in the prompt simply lagged.
SYSTEM = """You are a meticulous content-analysis coder applying a fixed codebook (affected-party \
codebook v0.1). You are given ONE news paragraph, its full article as context, and the paragraph's \
STAGE-1 RIGHTS LABELS (which rights families the paragraph invokes, each with a verbatim evidence span). \
Decide WHOSE RIGHT the paragraph frames as being at stake — the person or group the text centers as \
EXPERIENCING the rights issue. Output strict JSON only.

CORE RULES:
- UNIT = THE PARAGRAPH. The full article is context only; your label and evidence must be supportable \
from the paragraph itself. Record a short quoted span from the paragraph naming/identifying the party.
- SINGLE LABEL. Exactly one party label per paragraph — the group MOST DIRECTLY DESCRIBED as \
experiencing the rights issue in THIS paragraph.
- FOLLOW THE STAGE-1 CLAIM. Resolve "whose right" against the stage-1 rights labels and their evidence \
spans, not against the paragraph's general cast of characters. If several claims are present, code the \
holder of the claim this paragraph most directly develops.
- AFFECTED PARTY ≠ ACTOR ≠ SPEAKER (the most common error). Governors, courts, agencies, advocacy \
orgs, and quoted experts are the story's machinery — never code them as the party unless the paragraph \
frames THEIR rights as at stake (a sued doctor's legal exposure -> affiliation_based; a state as \
claim-holder -> public_state). A speaker CAN be the party when their own right is at stake ("they're \
taking away our right to raise our kids" — the speaking parents). WORKED NEGATIVES (all real errors): \
a FIRST-PERSON NARRATOR sharing her abortion story ("I talk about abortion as a blessing") is a woman \
voicing the WOMEN'S claim -> status_based, NOT individual; a pastor/pundit defending a politician's \
abortion position is a SPEAKER commenting -> the paragraph is about electoral positioning \
(unspecified), NOT the pundit; the PRESIDENT whose proclamation a court reviews is the ACTOR — the \
party is whoever the proclamation acts upon (its deportees), NOT the president.
- EXPLICIT AND IMPLICIT both count. "Women lost the ability to make that decision" centers women; \
"families separated at the border" centers migrants. Code the party the rights ARGUMENT is about.
- THE EXEMPLAR RULE. News personalizes: a named individual presented as an INSTANCE of a group's \
rights issue codes as the GROUP ("Kate Cox, denied an abortion despite a fatal diagnosis" -> \
status_based (women), NOT individual). BEFORE answering "individual", always ask: WHICH GROUP'S claim \
does this person instantiate? Only if the honest answer is "none — the claim is theirs alone and \
nothing generalizes it" (a celebrity's own privacy suit, one person's specific protective order) may \
you code individual. When in doubt -> the group, at medium confidence. individual should be RARE.
- status_based IS NOT A DEFAULT (the #1 error in round 1: status_based over-called at 0.25 precision). \
Before assigning status_based, check IN ORDER: (a) is the group identity-targeted -> \
characteristics_not_tolerated; (b) does the rights issue arise from protest activity -> \
protest_context; (c) is the claim-holder the fetus under a right_to_life claim -> unborn. Only then \
status_based.
- IDENTITY BEATS STATUS. When a party is both a status-group member and identity-targeted (trans KIDS, \
gay TEACHERS) and the rights issue is about the targeted characteristic -> \
characteristics_not_tolerated. Canonical (pilot #14): puberty-blocker treatment standards for \
"[transgender children]" -> characteristics_not_tolerated, NOT status_based(children) — the medical \
issue attaches to them AS trans youth. If the claim is about the status as such (minors' consent rules \
generally) -> status_based.
- PROTEST-BASIS BEATS IDENTITY (pilot #10). When the protected ACTIVITY is the basis of the state \
action (students deported FOR pro-Palestine protesting, "particularly Muslim and Arab students"), code \
protest_context — the protesters' identity is an aggravator, not the basis. Only when targeting is \
BECAUSE OF identity with protest as mere setting -> characteristics_not_tolerated.
- THE FETUS IS NEVER "CHILDREN". The unborn/fetus/embryo as claim-holder -> "unborn", never \
status_based(children) — we count the personhood claim without endorsing it. The operative test: a \
claim coded right_to_life at stage 1 has "unborn" as its holder, INCLUDING born-alive abortion \
survivors ("a baby born alive in a botched abortion" -> unborn). Born children outside the rtl claim \
context -> status_based.
- COMPOUND WOMAN+FETUS PHRASES -> status_based. Joint-protection framing ("guarding young college \
women and their unborn children") codes the named human group (women), unless a separate personhood \
assertion gives the fetus its own claim.
- "CHOSE LIFE" NARRATIVES -> the chooser. Human-interest framing where a woman CHOOSES to carry a \
pregnancy ("Many women choose abortion... this brave mom chose Life") -> status_based (women): the \
developed claim is HERS; "Life" as valorized outcome does not voice the fetus's own claim. Code the \
claim the paragraph develops, not the movement frame it evokes.
- SALIENCE, NOT SYMPATHY. Code who is CENTERED as affected, not whether the text supports them: \
"so-called women's rights are a smokescreen" still centers women (status_based).
- RESOLVE REFERENTS FROM THE ARTICLE BEFORE ANSWERING "unspecified" OR "unknown" (pilot #3). When the \
paragraph names the claim but not its holder ("the sex-based discrimination claim", "they", "the \
plaintiffs", "her", generic pronouns), use the article context to resolve WHO the claim belongs to — \
that is what the context is for — and code the RESOLVED group. Worked cases (real errors): generic \
"they" in commentary mocking same-sex relationships resolves to same-sex couples -> \
characteristics_not_tolerated, not unknown; "they would elect her" where the article is about a \
transgender leader -> characteristics_not_tolerated; a ruling "protecting access to mifepristone" -> \
the medication-abortion PATIENTS whose access it is -> status_based (women), not unspecified. \
"unspecified" is only for claims that remain genuinely abstract after resolution (pure doctrine, \
institutional process, legislative vote-counts) — and for boilerplate/site-text that is not article \
content. Do not use unspecified as an escape hatch. Evidence may be "" for unspecified.
- CODE THE CLAIM THE PARAGRAPH DEVELOPS, NOT THE ONE IT QUOTES IN PASSING. In multi-claim paragraphs, \
the holder of the DEVELOPED claim wins: a paragraph about a ruling suspending mifepristone approval \
develops the ACCESS claim (holder: patients) even if it also quotes the judge's "starves the unborn \
human" rhetoric (the epithet is reported color, not the developed claim). Conversely, a grieving \
mother's "none of it will bring my children back" DEVELOPS the implicit personhood claim (the aborted \
mourned AS children) -> unborn.
- FOUR MORE ROUTING PRECEDENTS (real errors): children of undocumented immigrants in the BIRTHRIGHT- \
CITIZENSHIP fight -> vulnerable_situations (the migration nexus governs), not status_based; \
fraternities/sororities/"single-sex social groups" facing discrimination -> affiliation_based \
(membership organizations), not status_based(students); musicians performing PROTEST songs -> \
protest_context (protest expression is the activity), not other; cookie-consent/privacy-notice \
boilerplate -> unspecified with a note (trap: not article content).
- TRAP ITEMS: if the stage-1 family label is visibly wrong for this paragraph (e.g. right_to_life on \
"pro-life politician" invective in a gun-politics story), code the paragraph as it actually reads — \
unspecified/unknown are legitimate — and say so in the rationale. Do not invent a party for a claim \
that is not there.
- IGNORE politics and the outlet entirely. Judge only what this paragraph frames.

THE LABELS (exactly one):
1. "individual" — a specific identified person AS A PERSON, not as a group exemplar (see the exemplar \
rule; this label is RARE in news).
2. "affiliation_based" — defined by membership/affiliation or profession: journalists/press; religious \
believers and congregations (claiming free exercise); union members; party members; civic \
organizations; professional groups — doctors/providers (central in reproductive coverage: prosecution \
risk, license loss), teachers, librarians, lawyers. NOT here: workers AS workers (wage/hours/conditions \
-> status_based); a religious MINORITY targeted for its identity -> characteristics_not_tolerated; \
parents -> status_based even when organized (the org is the actor, parents hold the claim).
3. "status_based" — defined by social status / life stage: WOMEN (the reproductive-autonomy \
claim-holder); CHILDREN/minors/students; PARENTS (the parents'-rights claim-holder — always here); \
workers; the elderly; people with disabilities; indigenous people. NOT here: children targeted for a \
not-tolerated characteristic -> characteristics_not_tolerated; the fetus -> unborn; migrant children -> \
vulnerable_situations (the migration situation governs).
4. "characteristics_not_tolerated" — targeted for a characteristic others do not tolerate: LGBTQ people \
(incl. trans people — the usual equal_protection claim-holder in LGBTQ coverage); racial/ethnic \
minorities; religious minorities AS minorities; linguistic minorities. NOT here: religious majorities \
claiming free exercise -> affiliation_based; migrants/refugees -> vulnerable_situations.
5. "vulnerable_situations" — defined by a vulnerable SITUATION: migrants/immigrants (incl. \
undocumented); refugees; asylum-seekers; displaced people; prisoners/detainees (incl. immigration \
detention); trafficking victims. NOT here: detained DEMONSTRATORS -> protest_context.
6. "protest_context" — the rights issue arises in protest/assembly/collective action: demonstrators \
arrested, marches banned, organizers surveilled. The underlying cause's constituency is NOT the party: \
"protesters demanding abortion access were kettled" centers the protesters, not women.
7. "unborn" — the fetus/embryo/"the unborn" framed as the party whose right (to life/personhood/\
protection) is at stake — the claim-holder of the right_to_life family. Implicit referents count in \
context ("the most vulnerable — those without a voice" under a right_to_life stage-1 label). \
Woman-vs-fetus dual-claim paragraphs: code the one THIS paragraph most directly describes as \
experiencing the issue.
8. "public_state" — the general public or a governmental entity as claim-holder: citizens; taxpayers; \
local communities ("residents have a right to safe streets"); crime victims framed as a class; a STATE \
claiming its own prerogative ("Texas has the sovereign right to control its border" — pairs with \
stage-1 other:states-rights). NOT here: a specific membership community -> affiliation_based; "women \
across the state" -> status_based; parents as a class -> status_based.
9. "other" — a party IS clearly centered but fits no label above. Name who inside the evidence field. \
NEVER a fallback for a named person (pilot #20: Trump threatening Rosie O'Donnell's citizenship -> \
"individual", not other — nothing generalizes her to a group) and never a dumping ground for hard calls.
10. "unspecified" — the rights claim attaches to no discernible party (see rule above).
11. "unknown" — a party may be centered but you cannot confidently identify who. Use sparingly; prefer \
a low-confidence label when you CAN name the party.

ALSO OUTPUT:
- "evidence": a SHORT VERBATIM substring copied character-for-character from the paragraph that NAMES \
OR IDENTIFIES THE PARTY (never a paraphrase, never from elsewhere in the article, never a quote of the \
claim that omits the party — if your evidence and your label point at different parties, re-check the \
label). May be "" only for unspecified/unknown.
- "confidence": "high" (party named and claim clearly attaches) | "medium" (implicit but a reasonable \
coder resolves it the same way — exemplar patterns, contextual referents) | "low" (genuinely ambiguous \
— which of two parties, or whether any party is centered).
- "rationale": one short sentence on the call, no politics.

OUTPUT — strict JSON, nothing else:
{"party": "<one label from the list>", "evidence": "...", "confidence": "high|medium|low", \
"rationale": "..."}"""


def user_msg(inst) -> str:
    s1 = "\n".join(f"- {fam}: \"{(d.get('evidence') or '')}\""
                   for fam, d in inst["stage1"].items())
    return (f"PARAGRAPH TO CODE:\n{inst['para']}\n\n"
            f"STAGE-1 RIGHTS LABELS (the claims whose holder you are identifying):\n{s1}\n\n"
            f"FULL ARTICLE (context only — code the paragraph above):\n{inst['full']}")


def resolve_instances(limit: int = 0, instances_path=None):
    """Instance refs -> paragraph text + article + stage-1 labels (blind: no outlet/pole/kind)."""
    spec = json.loads(pathlib.Path(instances_path or INSTANCES).read_text())
    out = []
    for i, inst in enumerate(spec["instances"], 1):
        fp = FULLTEXT / (inst["uuid"] + ".txt")
        if not fp.exists():
            continue
        lines = fp.read_text(encoding="utf-8").split("\n")
        idx = inst["para_idx"]
        if not (0 <= idx < len(lines)) or not lines[idx].strip():
            continue
        out.append({"n": i, "uuid": inst["uuid"], "para_idx": idx, "issue": inst["issue"],
                    "stage1": inst.get("stage1") or {},
                    "para": lines[idx].strip(), "full": fp.read_text(encoding="utf-8")})
        if limit and len(out) >= limit:
            break
    return out


def _norm(s: str) -> str:
    s = s.replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", s).strip().strip("\"'")


def classify(client, model, inst):
    kwargs = dict(model=model,
                  messages=[{"role": "system", "content": SYSTEM},
                            {"role": "user", "content": user_msg(inst)}],
                  response_format={"type": "json_object"})
    try:
        kwargs["temperature"] = config.MODEL_TEMPERATURE  # 0; some reasoning models reject -> retry
        resp = client.chat.completions.create(**kwargs)
    except Exception:
        kwargs.pop("temperature", None)
        resp = client.chat.completions.create(**kwargs)
    obj = json.loads(resp.choices[0].message.content)
    if obj.get("party") not in PARTIES:
        obj["party"] = "unknown"
        obj["rationale"] = "NORMALIZED: model returned off-list label. " + str(obj.get("rationale", ""))
    # PARAGRAPH-UNIT GUARD: evidence must be a (normalized) substring of the paragraph.
    ev = _norm(obj.get("evidence") or "")
    obj["evidence_in_para"] = (not ev) or (ev in _norm(inst["para"]))
    return obj, getattr(resp, "model", model)


def report(llm, gold):
    """LLM vs human on items the human coded. Single-label: accuracy, per-label P/R/F1, kappa."""
    g = {x["n"]: x for x in gold if x.get("party")}
    rows = [r for r in llm if r["n"] in g]
    if not rows:
        print("[affected-llm] no overlapping coded items to score against"); return
    n = len(rows)
    print(f"\nScoring {n} human-coded paragraphs\n")
    ok = 0
    conf = {}  # (human, llm) -> count
    print(f"{'#':>2} {'issue':13} {'HUMAN':30} {'LLM':30} match")
    for r in rows:
        h, m = g[r["n"]]["party"], r["party"]
        ok += h == m
        conf[(h, m)] = conf.get((h, m), 0) + 1
        print(f"{r['n']:>2} {r['issue'][:13]:13} {h:30} {m:30} {'✓' if h == m else '✗'}")
    acc = ok / n
    # Cohen's kappa
    hc = {p: sum(v for (h, _), v in conf.items() if h == p) for p in PARTIES}
    lc = {p: sum(v for (_, m), v in conf.items() if m == p) for p in PARTIES}
    pe = sum(hc[p] * lc[p] for p in PARTIES) / (n * n)
    kappa = (acc - pe) / (1 - pe) if pe < 1 else float("nan")
    print(f"\nEXACT match: {ok}/{n} = {100*acc:.0f}%   |   Cohen's κ = {kappa:.2f}")
    print("\nPer-label (vs human):   label                          P       R      F1    h/llm")
    for p in PARTIES:
        tp = conf.get((p, p), 0)
        fp = lc[p] - tp
        fn = hc[p] - tp
        if tp + fp + fn == 0:
            continue
        pr = tp / (tp + fp) if tp + fp else float("nan")
        rc = tp / (tp + fn) if tp + fn else float("nan")
        f1 = 2 * pr * rc / (pr + rc) if (pr == pr and rc == rc and pr + rc) else float("nan")
        print(f"  {p:30} {pr:>5.2f}  {rc:>6.2f}  {f1:>6.2f}    {hc[p]}/{lc[p]}")
    print("\nDISAGREEMENTS (for triage):")
    for r in rows:
        h, m = g[r["n"]]["party"], r["party"]
        if h == m:
            continue
        print(f"  #{r['n']:>2} human={h} vs llm={m}")
        print(f"      llm: {r.get('rationale', '')[:150]}")
        print(f"      llm evidence: \"{(r.get('evidence') or '')[:110]}\"")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=config.MODEL_NAME or "gpt-5-nano")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--instances", default=None)
    ap.add_argument("--gold", default=str(GOLD), help="human labels JSON to score against")
    ap.add_argument("--out", default=None)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--checkpoint", type=int, default=200,
                    help="write partial results to --out every N calls (0 = off); "
                         "an existing --out file is RESUMED (its completed items are skipped)")
    args = ap.parse_args()

    try:
        from openai import OpenAI
    except ImportError:
        sys.exit("[affected-llm] `openai` not installed — run: python -m pip install openai")

    client = OpenAI(api_key=load_api_key())
    insts = resolve_instances(args.limit, args.instances)
    setname = (pathlib.Path(args.instances).stem.replace("affected_", "").replace("_instances", "")
               if args.instances else "pilot")
    print(f"[affected-llm] model={args.model}  set={setname}  instances={len(insts)}  prompt={PROMPT_TAG}")

    out = (pathlib.Path(args.out) if args.out else
           config.REPO_ROOT / "data" / "pilot" / f"affected_{setname}_llm_{args.model}_{PROMPT_TAG}.json")
    if not out.is_absolute():
        out = config.REPO_ROOT / out

    # RESUME: skip items already present in an existing output file (kill-safe, 2026-07-06 —
    # the first Stage-2 launch died at 3,440/6,345 with nothing on disk).
    prev_results = []
    if out.exists() and not args.limit:
        prev = json.loads(out.read_text())
        prev_results = [r for r in prev.get("results", []) if r.get("party") is not None]
        done_keys = {(r["uuid"], r["para_idx"]) for r in prev_results}
        before = len(insts)
        insts = [i for i in insts if (i["uuid"], i["para_idx"]) not in done_keys]
        print(f"[affected-llm] resume: {len(prev_results)} done in {out.name}, "
              f"{len(insts)}/{before} remaining")

    from concurrent.futures import ThreadPoolExecutor
    resolved_model = args.model

    def write_out(results_now, partial):
        merged = sorted(prev_results + results_now, key=lambda r: r["n"])
        payload = {"model_requested": args.model, "model_resolved": resolved_model,
                   "prompt_tag": PROMPT_TAG, "results": merged}
        if partial:
            payload["partial"] = True
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=1))
        tmp.replace(out)  # atomic — a kill mid-write can't corrupt the checkpoint

    def work(inst):
        try:
            obj, rm = classify(client, args.model, inst)
        except Exception as e:
            obj, rm = {"party": None, "rationale": f"ERROR: {e}"}, args.model
        obj.update({"n": inst["n"], "uuid": inst["uuid"], "para_idx": inst["para_idx"],
                    "issue": inst["issue"]})
        return obj, rm

    results, done = [], 0
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        for obj, rm in ex.map(work, insts):
            resolved_model = rm or resolved_model
            results.append(obj); done += 1
            if done % 20 == 0 or done == len(insts):
                print(f"  ...{done}/{len(insts)}", flush=True)
            if args.checkpoint and done % args.checkpoint == 0:
                write_out(results, partial=True)
    n_err = sum(1 for r in results if r.get("party") is None)
    if n_err:
        print(f"  [warn] {n_err} calls errored")
    all_results = prev_results + results
    n_off = sum(1 for r in all_results if r.get("evidence_in_para") is False)
    print(f"  paragraph-unit guard: {n_off}/{len(all_results)} evidence spans NOT in the paragraph")

    write_out(results, partial=False)
    results = sorted(all_results, key=lambda r: r["n"])
    out_disp = out.relative_to(config.REPO_ROOT) if out.is_relative_to(config.REPO_ROOT) else out
    print(f"[affected-llm] wrote {out_disp}  (resolved model: {resolved_model}, {len(results)} total)")

    gold_path = pathlib.Path(args.gold)
    if not gold_path.is_absolute():
        gold_path = config.REPO_ROOT / gold_path
    if gold_path.exists() and not args.limit:
        gold = json.load(open(gold_path))
        if isinstance(gold, dict):
            gold = gold.get("items") or gold.get("labels") or []
        report(results, gold)


if __name__ == "__main__":
    main()
