"""
stance_llm.py — the LLM stance classifier for the PVD audit + pilot dry-run.

Applies codebook/stance_codebook.md (v0.2.3) to each (paragraph, value) instance:
two axes — stance {endorse / oppose-critique / neutral-reference / exclude} and
voice {own / attributed} — plus confidence + a one-line rationale. Cheap model
first per the locked policy (gpt-5-nano default -> gpt-5-mini on failure ->
never frontier; config.MODEL_TEMPERATURE).

The LLM sees EXACTLY what the human coder saw — value, triggering word, the
paragraph, and the full article as context — and is BLIND to outlet/pole, so the
agreement number is a fair validation.

Usage:
    python src/stance_llm.py                         # dry-run on the 20-instance pilot, gpt-5-nano
    python src/stance_llm.py --model gpt-5-mini      # escalate
    python src/stance_llm.py --limit 1               # connectivity smoke test

Needs OPENAI_API_KEY in the environment or a .env file at the repo root
(OPENAI_API_KEY=sk-...). .env is gitignored; never paste the key into chat/code.

Writes:  data/pilot/stance_pilot_llm_<model>.json   (labels + rationale; no scraped text)
Prints:  agreement vs. the human gold seed (data/pilot/stance_pilot_labels_pass2.json)
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402
import build_stance_pilot as bsp  # reuse instance resolution + find_paragraph  # noqa: E402

GOLD = config.REPO_ROOT / "data" / "pilot" / "stance_pilot_labels_pass2.json"


def load_api_key() -> str:
    if os.environ.get("OPENAI_API_KEY"):
        return os.environ["OPENAI_API_KEY"]
    env = config.REPO_ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line.startswith("OPENAI_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("[stance-llm] no OPENAI_API_KEY — add it to a .env file at the repo root "
             "(OPENAI_API_KEY=sk-...) or `export OPENAI_API_KEY=...`. Never paste it into chat.")


SYSTEM = """You are a meticulous content-analysis coder applying a fixed codebook. You are given ONE news \
paragraph, ONE Schwartz value that a dictionary flagged in it (a specific word appears), and the full article \
as context. Decide the paragraph's STANCE toward that value and whose VOICE it is in. Output strict JSON only.

(1) stance — toward the VALUE itself (never the policy/issue):
  - "endorse": the paragraph frames the value as good / desirable / to be upheld or protected (incl. lamenting its loss).
  - "oppose-critique": frames the value as bad / harmful / to be resisted; the word is invoked to attack the value.
  - "neutral-reference": the value is mentioned descriptively or procedurally with NO evaluative valence.
  - "exclude": the flagged word does NOT actually invoke the value here — a proper noun ("Health and Human \
Services", "Security Council"), a homonym/idiom ("free throw"), a bare label ("a conservative law firm"), or boilerplate.

(2) voice (use null if stance is "exclude"):
  - "own": the value-talk is the article's own narration/analysis.
  - "attributed": the value-talk is reported speech — a quote or close paraphrase of an identified actor \
(cues: quotation marks, "said", "argued", "according to", "critics/supporters say").

CRITICAL RULES:
- EXCLUDE-FIRST GATE (occurrence-scoped). Check whether the TRIGGERING occurrence of the word in the paragraph \
invokes the value. Output "exclude" (voice=null) ONLY if that occurrence is itself part of a PROPER NAME \
("Health and Human Services", "Security Council", "Equal Protection Clause", "Defense of Marriage Act"), a bare \
ACTOR-LABEL ("a conservative group", "conservative-leaning firm"), a HOMONYM/IDIOM ("free throw", "for free"), \
or byline/boilerplate. Do NOT exclude just because a proper name appears ELSEWHERE in the article — if the word \
is used as the value at the triggering spot, proceed to stance.
- ENDORSE/OPPOSE NEEDS A POSITION; NEUTRAL IS POSITION-LESS. Mark "endorse"/"oppose-critique" when someone in \
the passage clearly takes a for/against position on the value — via evaluative wording ("sacred", "draconian", \
"common-sense", "vital"), advocacy, OR a quoted source's clear stance. A QUOTED position COUNTS: "critics argue \
the restrictions are unworkable" = oppose-critique + voice="attributed"; "supporters call them common-sense" = \
endorse + attributed. Mark "neutral-reference" only when the passage REPORTS or DESCRIBES the value with NO one \
taking a position (e.g. "the order protects providers", "the bill adds restrictions in three counties"). When \
genuinely torn -> "neutral-reference".
- Code the VALUE, not the policy. An anti-abortion passage that says "defend the sanctity of life" ENDORSES \
tradition even while opposing the policy. A pro-choice passage attacking "abortion restrictions" \
OPPOSE-CRITIQUEs conformity even while supporting access.
- IGNORE politics entirely. Do not consider which side the outlet is on, the issue topic, or whether the word \
"leans" left or right. Judge only how THIS paragraph frames the value.
- PARAGRAPH-INTRINSIC. If the paragraph is face-neutral description, it is "neutral-reference" — do NOT infer \
the wider article's thesis to override it. If deciding would require guessing the author's overall argument, \
it is "neutral-reference". A large share of paragraphs are genuinely neutral; that is expected and correct.
- CITATION-TO-ATTACK. If the value word sits in an opponent's quote the article later rebuts, code the \
attributed paragraph on its own: voice="attributed", stance = the valence WITHIN that claim. Do not fold a \
later rebuttal in. Attacking the opponent's claim is NOT opposing the value.
- INCIDENTAL referents -> "neutral-reference" (e.g. "...not to be confused with a same-sex marriage" — \
"marriage" is a passing referent, no stance on tradition).

WHAT EACH VALUE LOOKS LIKE:
- universalism: caring for / protecting ALL people & nature; equality, tolerance, rights-for-everyone. \
endorse if championed; oppose if mocked or argued against.
- benevolence: caring for one's own — family, helping, kindness, loyalty. endorse if portrayed as good.
- security: safety, order, stability, protection from threat/harm. endorse if treated as good or needed; \
oppose if dismissed as overblown/fearmongering.
- tradition: respect for established custom, religion, heritage. endorse if upheld as good/sacred; oppose if \
criticized as backward/oppressive.
- conformity: following rules / norms / limits; order, restraint, restrictions. endorse if shown as needed or \
good; oppose if attacked as overreach/authoritarian.

Also output:
- confidence: "high" | "medium" | "low" (low for genuinely ambiguous / mixed / uncertain irony).
- rationale: one short sentence, no politics.

OUTPUT — strict JSON, nothing else:
{"stance":"...","voice":"own"|"attributed"|null,"confidence":"high"|"medium"|"low","rationale":"..."}"""


def user_msg(value: str, word: str, paragraph: str, full: str) -> str:
    return (f'VALUE flagged: {value}   (triggered by the word: "{word}")\n\n'
            f'PARAGRAPH TO CODE:\n{paragraph}\n\n'
            f'FULL ARTICLE (context only — code the paragraph above):\n{full}')


def resolve_instances(limit: int = 0, instances_path=None):
    """uuid-prefix -> full uuid + paragraph (para_idx or word) + full text (blind: no outlet/pole)."""
    spec = json.loads(pathlib.Path(instances_path or bsp.INSTANCES).read_text())
    meta = {}
    import csv
    with open(bsp.SCORES) as f:
        for r in csv.DictReader(f):
            meta[r["uuid"][:8]] = r["uuid"]
    out = []
    for i, inst in enumerate(spec["instances"], 1):
        full_uuid = meta.get(inst["uuid"][:8])
        if not full_uuid:
            continue
        fp = bsp.FULLTEXT / (full_uuid + ".txt")
        if not fp.exists():
            continue
        text = fp.read_text(encoding="utf-8")
        para = bsp.get_paragraph(text, inst)
        if not para:
            continue
        out.append({"n": i, "uuid": full_uuid, "value": inst["value"], "word": inst["word"],
                    "para": para, "full": text})
        if limit and len(out) >= limit:
            break
    return out


FEWSHOT_NS = [1, 2, 5, 6, 8, 11, 12, 14, 18]  # clean, diverse exemplars (avoid contested/hard items)
RECONCILED = config.REPO_ROOT / "data" / "pilot" / "stance_pilot_gold_reconciled.json"


def build_fewshot() -> str:
    """A few worked examples (clean pilot items + reconciled-gold answers) — paragraph only, no full article."""
    recon = {x["n"]: x for x in json.load(open(RECONCILED))}
    pilot = {i["n"]: i for i in resolve_instances()}
    blocks = []
    for n in FEWSHOT_NS:
        if n not in pilot or n not in recon:
            continue
        i, g = pilot[n], recon[n]
        voice = "null" if g["stance"] == "exclude" else json.dumps(g.get("voice"))
        blocks.append(f'VALUE: {i["value"]} (word "{i["word"]}")\nPARAGRAPH: {i["para"]}\n'
                      f'-> {{"stance":"{g["stance"]}","voice":{voice}}}')
    return "WORKED EXAMPLES (same task, correct answers):\n\n" + "\n\n".join(blocks)


def classify(client, model, inst, system=SYSTEM):
    kwargs = dict(model=model,
                  messages=[{"role": "system", "content": system},
                            {"role": "user", "content": user_msg(inst["value"], inst["word"], inst["para"], inst["full"])}],
                  response_format={"type": "json_object"})
    try:
        kwargs["temperature"] = config.MODEL_TEMPERATURE  # 0; some reasoning models reject this -> retry
        resp = client.chat.completions.create(**kwargs)
    except Exception:
        kwargs.pop("temperature", None)
        resp = client.chat.completions.create(**kwargs)
    obj = json.loads(resp.choices[0].message.content)
    return obj, getattr(resp, "model", model)


def report(llm, gold):
    g = {x["n"]: x for x in gold}
    print(f"\n{'#':>2} {'value':12} {'word':12} {'GOLD stance/voice':24} {'LLM stance/voice':24} match")
    s_ok = v_ok = 0
    dis = []
    for r in llm:
        gx = g.get(r["n"], {})
        gs, gv = gx.get("stance"), gx.get("voice")
        ls, lv = r.get("stance"), r.get("voice")
        sm = gs == ls
        vm = (gv == lv) or gs == "exclude"  # voice irrelevant when excluded
        s_ok += sm
        v_ok += vm
        mark = "✓" if sm else "✗"
        print(f"{r['n']:>2} {r['value'][:12]:12} {r['word'][:12]:12} "
              f"{(str(gs)+' / '+str(gv))[:24]:24} {(str(ls)+' / '+str(lv))[:24]:24} {mark}")
        if not sm:
            dis.append((r, gx))
    n = len(llm)
    print(f"\nSTANCE agreement: {s_ok}/{n} = {100*s_ok/n:.0f}%   |   VOICE agreement: {v_ok}/{n} = {100*v_ok/n:.0f}%")
    if dis:
        print("\nDISAGREEMENTS (LLM rationale):")
        for r, gx in dis:
            print(f"  #{r['n']} {r['value']}/{r['word']}: gold={gx.get('stance')} vs llm={r.get('stance')} "
                  f"— {r.get('rationale','')[:130]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=config.MODEL_NAME or "gpt-5-nano")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--instances", default=None, help="instances JSON to classify (default: the pilot set)")
    ap.add_argument("--fewshot", action="store_true", help="prepend clean pilot worked-examples to the prompt")
    ap.add_argument("--gold", default=str(GOLD), help="gold labels JSON to score against")
    ap.add_argument("--workers", type=int, default=8, help="concurrent API calls")
    args = ap.parse_args()

    try:
        from openai import OpenAI
    except ImportError:
        sys.exit("[stance-llm] `openai` not installed — run: python -m pip install openai")

    system = SYSTEM + ("\n\n" + build_fewshot() if args.fewshot else "")
    client = OpenAI(api_key=load_api_key())
    insts = resolve_instances(args.limit, args.instances)
    shot = "fewshot" if args.fewshot else "zeroshot"
    setname = (pathlib.Path(args.instances).stem.replace("stance_", "").replace("_instances", "")
               if args.instances else "pilot")
    print(f"[stance-llm] model={args.model}  set={setname}  {shot}  instances={len(insts)}")

    from concurrent.futures import ThreadPoolExecutor
    resolved_model = args.model

    def work(inst):
        try:
            obj, rm = classify(client, args.model, inst, system)
        except Exception as e:
            obj, rm = {"stance": None, "voice": None, "confidence": None, "rationale": f"ERROR: {e}"}, args.model
        obj.update({"n": inst["n"], "uuid": inst["uuid"], "value": inst["value"], "word": inst["word"]})
        return obj, rm

    results, done = [], 0
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        for obj, rm in ex.map(work, insts):
            resolved_model = rm or resolved_model
            results.append(obj); done += 1
            if done % 50 == 0 or done == len(insts):
                print(f"  ...{done}/{len(insts)}", flush=True)
    results.sort(key=lambda r: r["n"])
    n_err = sum(1 for r in results if r.get("stance") is None)
    if n_err:
        print(f"  [warn] {n_err} calls errored")

    out = config.REPO_ROOT / "data" / "pilot" / f"stance_{setname}_llm_{args.model}_{shot}.json"
    out.write_text(json.dumps({"model_requested": args.model, "model_resolved": resolved_model,
                               "fewshot": args.fewshot, "results": results}, indent=1))
    print(f"[stance-llm] wrote {out.relative_to(config.REPO_ROOT)}  (resolved model: {resolved_model})")

    gold_path = pathlib.Path(args.gold)
    if gold_path.exists() and not args.limit:
        report(results, json.load(open(gold_path)))


if __name__ == "__main__":
    main()
