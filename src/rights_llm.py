"""
rights_llm.py — the LLM rights-family classifier (pilot dry-run, step 5).

Applies codebook/rights_codebook.md (v0.2) to each pilot paragraph: MULTI-LABEL
over the 7 families + other/unknown, with a per-label evidence span (short
quote from the paragraph), confidence, and the piggybacked 3-way stance field
(assert-defend / contest-deny / neutral-mention). Explicit rights_negative for
no-rights paragraphs. Cheap model first per the locked policy (gpt-5-nano;
config.MODEL_NAME / MODEL_TEMPERATURE).

The LLM sees EXACTLY what the human coder saw — the paragraph + the full
article as context — and is BLIND to outlet/pole/sampling-kind, so the
agreement number is a fair validation.

Usage:
    python src/rights_llm.py                          # all 78 pilot paragraphs, gpt-5-nano
    python src/rights_llm.py --limit 1                # connectivity smoke test
    python src/rights_llm.py --gold rights_pilot_labels.json   # score vs a coder export

Needs OPENAI_API_KEY in the environment or the .env file at the repo root.

Writes:  data/pilot/rights_pilot_llm_<model>_<shot>.json  (labels + rationale; no scraped text)
Prints:  agreement vs. the human labels (family sets, per-family P/R, stance on shared labels)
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

INSTANCES = config.REPO_ROOT / "data" / "pilot" / "rights_pilot_instances.json"
# Default gold = the adjudicated 78 (provenance: Claude-adjudicated, human-supervised on #1-34).
GOLD = config.REPO_ROOT / "data" / "pilot" / "rights_pilot_gold.json"

FAMILIES = ["physical_integrity", "empowerment", "worker", "justice",
            "privacy_autonomy", "equal_protection", "right_to_life",
            "other", "unknown"]

PROMPT_TAG = "pv05"  # prompt rev (codebook still v0.3). Lineage: cbv02 zero-shot -> cbv03 (v0.3 rules)
                     # -> pv04 (full-78 punch-list: commentary over-calls, parents'-rights routing,
                     # contest-side stance, program-label rule, statute-content rule) -> pv05
                     # (physical_integrity recall: narrated state violence, disappearance routing,
                     # shackling-as-mistreatment, trafficking dual-label; from ext1, validate on ext2).
                     # Bump on any SYSTEM change so run files never collide across prompt versions.

SYSTEM = """You are a meticulous content-analysis coder applying a fixed codebook (rights-framing codebook \
v0.3). You are given ONE news paragraph and its full article as context. Decide which RIGHTS FAMILIES the \
paragraph invokes — i.e., appeals to, asserts, demands, defends, denies, or contests something AS A RIGHTS \
MATTER — when framing a U.S. policy controversy (immigration, reproductive rights, or LGBTQ rights). Output \
strict JSON only.

CORE RULES:
- UNIT = THE PARAGRAPH. The full article is context only (to understand references); every label must be \
anchored in evidence located IN THE PARAGRAPH ITSELF. Record a short quoted span from the paragraph per label.
- MULTI-LABEL. Assign EVERY family whose claim the paragraph clearly makes (same-sex marriage framed as both \
freedom and equality = privacy_autonomy AND equal_protection). But a claim that merely TOUCHES another domain \
does not earn that label — each label needs its own claim and its own evidence span.
- EXPLICIT AND IMPLICIT both count. Code the ARGUMENT, not the keyword: "detained without a hearing" invokes \
fair trial (justice) with no rights word; "the government shouldn't be in the exam room" invokes \
privacy_autonomy. Most rights framing in news is implicit — do not require the word "rights".
- SALIENCE, NOT VALIDITY OR ENDORSEMENT. You code that a rights claim is made/invoked/contested in the text — \
not whether it is settled law, and not whether the outlet agrees with it. Dobbs rule: post-Dobbs the \
abortion-autonomy claim is contested law — STILL code privacy_autonomy when the text invokes it.
- CLAIM, NOT TOPIC. A family label requires an actor or argument IN THE PARAGRAPH asserting, demanding, \
defending, denying, or contesting a right. Being ABOUT a rights-adjacent domain is not enough: "loosening \
labor laws and retiring later" (economic-policy description) is NOT worker; "the graphic novel is found in \
school libraries" (descriptive fact) is NOT equal_protection; a bill's horse-race or procedural \
play-by-play is NOT justice.
- COMMENTARY, LABELS, AND NARRATIVES ARE NOT CLAIMS (the most common over-call). All of these are \
rights-negative unless the paragraph also voices the actual claim: culture-war invective and \
media-criticism rants; personal narratives and human-interest scenes (someone's circumstances, hopes, or \
choices described); representation/inclusion commentary (casting, role models, "progress for X people"); \
political endorsements and electoral strategy; PROGRAM LABELS standing alone — "pro-life legislation", \
"the issue of life", "anti-abortion values", "pro-abortion package" are movement/program labels, NOT \
personhood or autonomy claims (contrast: "Embryos are unborn children and thus people" IS a claim). A \
named right appearing only as a passing referent or electoral stake ("whether abortion rights can help \
Democrats") earns at most a LOW-confidence label.
- RIGHTS-NEGATIVE. If the paragraph makes NO rights claim at all (pure horse-race/polling, logistics, \
scene-setting, procedural or legislative play-by-play, legal-fact reporting, a quote with no rights \
framing) -> "rights_negative": true and "families": {}. A large share of news paragraphs are \
rights-negative; that is expected and correct. Do NOT stretch a label onto a paragraph because the ARTICLE \
is about a rights issue — the paragraph itself must make or report a rights claim.
- THE CONTEST SIDE COUNTS (critical — the most-missed case). A paragraph voicing the JUSTIFICATION FOR \
RESTRICTING a claim invokes the restricted claim's family with stance="contest-deny" — the claim-holder \
does not have to speak in the paragraph. Canonical: a governor signing a bill restricting transgender \
athletes, quoted "ensures fairness and safety in women's sports by maintaining integrity and competitive \
balance" -> equal_protection, contest-deny (the equal-participation claim is being denied via its \
counter-justification). Likewise "advocating medical testing" after a trans athlete is stripped of a title \
-> equal_protection, contest-deny. Before answering rights_negative on a restriction/ban paragraph, ask: \
whose claim does this restriction deny, and does the paragraph voice that denial or its justification? \
STANCE DISCIPLINE for these: the restriction/justification side gets stance "contest-deny" — NEVER \
"assert-defend" ("stealing the already few opportunities for women at the collegiate level", said of a \
transgender athlete, is equal_protection with stance contest-deny: it DENIES the athlete's \
equal-participation claim; assert-defend is reserved for the claim-holder's side).
- STATUTE/BILL CONTENT NAMES THE FAMILY. A paragraph quoting or describing what a law bans or permits \
invokes the restricted claim's family even in a neutral report: a ban on gender-affirming medical care \
(hormones, puberty blockers, surgeries) for minors -> privacy_autonomy; a sports-participation ban -> \
equal_protection; stance contest-deny (if the ban's denial/justification is voiced) or neutral-mention \
(bare report).
- A FIGHT OVER WHETHER A RIGHT EXISTS IS RIGHTS FRAMING. When the paragraph's dispute is about the right \
itself ("what's at stake here is not a constitutional right for women but the fate of field hockey"), code \
the disputed right's family (+ contest-deny or neutral-mention per how it is handled) — do NOT use \
"unknown" for these; the argument names its own family.
- IGNORE politics and the outlet entirely. Judge only what this paragraph frames.

THE FAMILIES:
1. "physical_integrity" (CIRIGHTS) — bodily security of the person: killing/lethal force, disappearance, \
torture or cruel treatment, imprisonment BECAUSE OF who someone is or what they believe (political \
imprisonment), mass atrocity. NARRATED STATE VIOLENCE COUNTS (the most-missed case): the outlet's or a \
source's narration of state violence IS an implicit claim — enforced disappearance ("has not been heard \
from since", "the government has refused to provide a list", "not a forced disappearance", "the families \
were disappeared"), torture allegations ("allegedly subjected to torture"), deaths/abuse in custody. \
DISAPPEARANCE ROUTES HERE, not to justice — the missing-process side is a separate justice label only if \
separately voiced. Shackling/restraint described AS MISTREATMENT (weeks shackled in a shipping container; \
"all of the detainees have been in shackles" as the story's point) -> physical_integrity at LOW-to-MEDIUM \
confidence; a bare procedural mention of restraints stays rights-negative. Trafficking victims' abuse \
("so tortured by their traffickers they can barely function") -> worker (trafficking) AND \
physical_integrity. NOT here: detention framed as lacking a hearing -> justice; conditions of the \
incarcerated -> justice (unless torture/violence — then both); movement restriction -> empowerment; fetal \
"right to life" -> right_to_life. Seam: WHY detained (identity/politics) = physical_integrity; HOW the \
process failed (no hearing/lawyer) = justice — often both.
2. "empowerment" (CIRIGHTS) — civil & political participation liberties: speech & press, religion (free \
exercise/establishment), domestic movement, foreign movement & travel (CENTRAL to immigration — "seeking \
asylum/crossing to seek safety" framed as a liberty), assembly/protest/organizing, voting & electoral access, \
women's political-social-economic participation rights, indigenous rights. NOT here: workplace collective \
action -> worker; equal-treatment/anti-discrimination framing -> equal_protection; privacy/bodily \
autonomy/intimate liberty AND "parents' rights" -> privacy_autonomy. A "don't say gay" speech restriction \
or religious-exemption clash stays HERE (1st-Amendment liberty) even in an LGBTQ story.
3. "worker" (CIRIGHTS) — rights in the context of work: unions/collective bargaining, forced labor, child \
labor, minimum wage, occupational safety, working hours, trafficking, discrimination at work ONLY. NOT here: \
non-workplace discrimination -> equal_protection.
4. "justice" (CIRIGHTS) — fair process & rule of law: fair trial/due process/a hearing/counsel (central to \
immigration detention), judicial independence, human-rights-NGO freedom, prisoners' rights (lawful humane \
conditions). NOT here: the underlying substantive liberty -> empowerment/privacy_autonomy. "Held without a \
hearing" = justice; "barred from entering" = empowerment; both if both framed.
5. "privacy_autonomy" (constitutional) — the protected private sphere: bodily autonomy ("my body, my \
choice"), reproductive & medical decision-making, contraception, intimate/sexual conduct, marriage & family \
life framed as PERSONAL FREEDOM, parental control of child-rearing/education, \
medical/informational/data privacy, state out of private decisions. PARENTS'-RIGHTS RULE: "parental \
rights" / "parents' rights" claims (what children are taught, pronoun policies, curricula) ALWAYS belong \
here — the child-rearing liberty — NEVER in empowerment. NOT here: speech/religion/assembly -> \
empowerment; the equality framing of the same issue -> equal_protection (separate label — often BOTH); fetal \
claims -> right_to_life.
6. "equal_protection" (constitutional) — equal treatment, equal legal recognition, protection from \
discrimination OUTSIDE the workplace: LGBTQ equality & recognition, discrimination by orientation/gender \
identity/race/sex/religion/national origin, "equal rights"/"treated the same"/second-class-citizen framing. \
NOT here: workplace discrimination -> worker; women's participation rights & voting equality -> empowerment; \
the liberty side of the claim -> privacy_autonomy (often both).
7. "right_to_life" (constitutional) — the asserted fetal/unborn personhood or "right to life" claim (the \
pro-life counter-frame): "right to life", fetal personhood, "protect the unborn". Context-dependent \
implicit case: "protects every child" spoken AT a pro-life event (March for Life) -> right_to_life with \
LOW confidence ("every child" includes the unborn there); the same words in a child-welfare story -> no \
rights label. NOT here: general sanctity-of-life or religious-morality language that asserts no \
right/personhood -> not a rights label; bodily-autonomy framing -> privacy_autonomy; state killing of BORN \
persons -> physical_integrity.
8. "other" — you are confident the paragraph DOES make a rights claim, but it fits none of the seven \
families (e.g. property rights, gun rights/2nd Amendment, healthcare-as-a-right). STATES'-RIGHTS RULE: \
rights language whose holder is a GOVERNMENT ("Texas' right to act independently", "states' rights") is \
ALWAYS "other" (note "states-rights" in the evidence field), never a person-rights family like \
empowerment. Name the kind of right inside the evidence field.
9. "unknown" — something rights-adjacent may be present but you cannot confidently say it is a rights claim \
or which family. Use sparingly; prefer a low-confidence family label when you CAN name the family, and \
never use it for a dispute over a named right (see the fight-over-a-right rule).

PER ASSIGNED LABEL, also output:
- "evidence": a SHORT VERBATIM substring copied character-for-character from the paragraph (never a \
paraphrase, never from elsewhere in the article) that anchors this label.
- "confidence": "high" (explicit rights language or unambiguous implicit logic) | "medium" (implicit but a \
reasonable coder reads it the same way) | "low" (genuinely ambiguous — prefer a low-confidence label over \
dropping a plausible claim).
- "stance": how the paragraph handles the claim — "assert-defend" (someone in the passage asserts, demands, \
or defends the right), "contest-deny" (someone denies/attacks the right or its application), \
"neutral-mention" (the claim is reported/described with no one taking a position in this paragraph). A quoted \
actor's position counts (attributed assertion is still assert-defend).

OUTPUT — strict JSON, nothing else:
{"rights_negative": true|false,
 "families": {"<family>": {"evidence": "...", "confidence": "high|medium|low", "stance": \
"assert-defend|contest-deny|neutral-mention"}, ...},
 "rationale": "one short sentence on the overall call, no politics"}
If rights_negative is true, families must be {}. Family keys must be exactly from the list above."""


def user_msg(paragraph: str, full: str) -> str:
    return (f"PARAGRAPH TO CODE:\n{paragraph}\n\n"
            f"FULL ARTICLE (context only — code the paragraph above):\n{full}")


def resolve_instances(limit: int = 0, instances_path=None):
    """Instance refs -> paragraph text + full article (blind: no outlet/pole/kind)."""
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
                    "para": lines[idx].strip(), "full": fp.read_text(encoding="utf-8")})
        if limit and len(out) >= limit:
            break
    return out


def _norm(s: str) -> str:
    """Quote/whitespace-normalize for the evidence-in-paragraph check."""
    s = s.replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", s).strip().strip("\"'")


def classify(client, model, inst):
    kwargs = dict(model=model,
                  messages=[{"role": "system", "content": SYSTEM},
                            {"role": "user", "content": user_msg(inst["para"], inst["full"])}],
                  response_format={"type": "json_object"})
    try:
        kwargs["temperature"] = config.MODEL_TEMPERATURE  # 0; some reasoning models reject -> retry
        resp = client.chat.completions.create(**kwargs)
    except Exception:
        kwargs.pop("temperature", None)
        resp = client.chat.completions.create(**kwargs)
    obj = json.loads(resp.choices[0].message.content)
    # normalize
    fams = obj.get("families") or {}
    obj["families"] = {k: v for k, v in fams.items() if k in FAMILIES}
    obj["rights_negative"] = bool(obj.get("rights_negative")) and not obj["families"]
    # PARAGRAPH-UNIT GUARD: a label whose evidence is not a (normalized) substring of the
    # paragraph was justified from elsewhere in the article — flag it (round-1 rate ~9%).
    para_n = _norm(inst["para"])
    for f, v in obj["families"].items():
        if isinstance(v, dict):
            ev = _norm(v.get("evidence") or "")
            v["evidence_in_para"] = bool(ev) and ev in para_n
    return obj, getattr(resp, "model", model)


def famset(x, drop_unknown=False):
    s = set((x.get("families") or {}).keys())
    if drop_unknown:
        s -= {"unknown"}
    return s


def report(llm, gold):
    """Compare LLM vs human on items the human actually coded."""
    g = {x["n"]: x for x in gold if x.get("rights_negative") or x.get("families")}
    rows = [r for r in llm if r["n"] in g]
    if not rows:
        print("[rights-llm] no overlapping coded items to score against"); return
    print(f"\nScoring {len(rows)} human-coded paragraphs "
          f"(gold coded by David, pass 1 — treat as provisional, not ground truth)\n")
    exact = jacc_sum = 0
    tp = {f: 0 for f in FAMILIES}; fp = dict(tp); fn = dict(tp)
    st_ok = st_tot = 0
    print(f"{'#':>2} {'issue':13} {'HUMAN':42} {'LLM':42} match")
    for r in rows:
        gx = g[r["n"]]
        hs, ls = famset(gx), famset(r)
        if gx.get("rights_negative"): hs = set()
        if r.get("rights_negative"): ls = set()
        inter, union = hs & ls, hs | ls
        j = 1.0 if not union else len(inter) / len(union)
        jacc_sum += j
        em = hs == ls
        exact += em
        for f in ls & hs: tp[f] += 1
        for f in ls - hs: fp[f] += 1
        for f in hs - ls: fn[f] += 1
        for f in inter:
            gs = (gx["families"].get(f) or {}).get("stance")
            rs = (r["families"].get(f) or {}).get("stance")
            if gs and rs:
                st_tot += 1
                st_ok += gs == rs
        mark = "✓" if em else ("~" if inter else "✗")
        hstr = "NEG" if not hs else ",".join(sorted(hs))
        lstr = "NEG" if not ls else ",".join(sorted(ls))
        print(f"{r['n']:>2} {r['issue'][:13]:13} {hstr[:42]:42} {lstr[:42]:42} {mark}")
    n = len(rows)
    print(f"\nEXACT family-set match: {exact}/{n} = {100*exact/n:.0f}%   |   mean Jaccard: {jacc_sum/n:.2f}"
          + (f"   |   stance agreement on shared labels: {st_ok}/{st_tot} = {100*st_ok/st_tot:.0f}%"
             if st_tot else ""))
    print("\nPer-family (vs gold):   family                P(llm)   R(llm)     F1    tp/fp/fn")
    for f in FAMILIES:
        if tp[f] + fp[f] + fn[f] == 0:
            continue
        p = tp[f] / (tp[f] + fp[f]) if tp[f] + fp[f] else float("nan")
        rr = tp[f] / (tp[f] + fn[f]) if tp[f] + fn[f] else float("nan")
        f1 = 2 * p * rr / (p + rr) if (p == p and rr == rr and p + rr) else float("nan")
        print(f"  {f:22} {p:>6.2f}  {rr:>7.2f}  {f1:>6.2f}    {tp[f]}/{fp[f]}/{fn[f]}")
    print("\nDISAGREEMENTS (for triage — LLM rationale + evidence):")
    for r in rows:
        gx = g[r["n"]]
        hs, ls = famset(gx), famset(r)
        if gx.get("rights_negative"): hs = set()
        if r.get("rights_negative"): ls = set()
        if hs == ls:
            continue
        print(f"  #{r['n']:>2} human={sorted(hs) or 'NEG'} vs llm={sorted(ls) or 'NEG'}")
        print(f"      llm: {r.get('rationale','')[:150]}")
        for f in sorted(ls - hs):
            ev = (r["families"].get(f) or {}).get("evidence", "")
            cf = (r["families"].get(f) or {}).get("confidence", "")
            print(f"      +{f} ({cf}): \"{ev[:110]}\"")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=config.MODEL_NAME or "gpt-5-nano")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--instances", default=None)
    ap.add_argument("--gold", default=str(GOLD), help="human labels JSON to score against")
    ap.add_argument("--out", default=None, help="output JSON path (default: data/pilot/rights_<set>_llm_...)")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    try:
        from openai import OpenAI
    except ImportError:
        sys.exit("[rights-llm] `openai` not installed — run: python -m pip install openai")

    client = OpenAI(api_key=load_api_key())
    insts = resolve_instances(args.limit, args.instances)
    setname = (pathlib.Path(args.instances).stem.replace("rights_", "").replace("_instances", "")
               if args.instances else "pilot")
    print(f"[rights-llm] model={args.model}  set={setname}  instances={len(insts)}")

    from concurrent.futures import ThreadPoolExecutor
    resolved_model = args.model

    def work(inst):
        try:
            obj, rm = classify(client, args.model, inst)
        except Exception as e:
            obj, rm = {"rights_negative": None, "families": {}, "rationale": f"ERROR: {e}"}, args.model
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
    results.sort(key=lambda r: r["n"])
    n_err = sum(1 for r in results if r.get("rights_negative") is None)
    if n_err:
        print(f"  [warn] {n_err} calls errored")
    n_lab = sum(len(r.get("families") or {}) for r in results)
    n_off = sum(1 for r in results for v in (r.get("families") or {}).values()
                if isinstance(v, dict) and v.get("evidence_in_para") is False)
    if n_lab:
        print(f"  paragraph-unit guard: {n_off}/{n_lab} labels have evidence NOT in the paragraph "
              f"(justified from the article — inspect in triage)")

    out = (pathlib.Path(args.out) if args.out else
           config.REPO_ROOT / "data" / "pilot" / f"rights_{setname}_llm_{args.model}_zeroshot_{PROMPT_TAG}.json")
    if not out.is_absolute():
        out = config.REPO_ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"model_requested": args.model, "model_resolved": resolved_model,
                               "prompt_tag": PROMPT_TAG, "results": results}, indent=1))
    out_disp = out.relative_to(config.REPO_ROOT) if out.is_relative_to(config.REPO_ROOT) else out
    print(f"[rights-llm] wrote {out_disp}  (resolved model: {resolved_model})")

    gold_path = pathlib.Path(args.gold)
    if not gold_path.is_absolute():
        gold_path = config.REPO_ROOT / gold_path
    if gold_path.exists() and not args.limit:
        gold = json.load(open(gold_path))
        if isinstance(gold, dict):  # rights_pilot_gold.json wraps the list in {"items": [...]}
            gold = gold["items"]
        report(results, gold)


if __name__ == "__main__":
    main()
