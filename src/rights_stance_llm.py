"""
rights_stance_llm.py — SECOND-STAGE stance classifier for rights labels.

Why a second stage: the single-prompt experiment (pv06) showed stance rules
crowd out family accuracy (ext1 exact 70%->61%) while buying little stance
(73%->78% pooled). Architecture fix, mirroring the values arm (PVD counts +
separate stance audit that hit 90%): families stay on the validated pv05
classifier; stance gets its own narrow prompt, one call per (paragraph,
family) label, judged relative to the claim in the label's evidence span.

Baseline to beat: single-stage pv05 stance agreement = 72/99 = 73% on shared
labels; confusion diagnosis (2026-07-04): contest-deny R=0.33 (missed via
assert/neutral), neutral P=0.31 (model neutralizes attributed advocates).

Modes:
    # validate against the adjudicated gold (stance conditional on gold family)
    python src/rights_stance_llm.py --gold

    # overlay stance onto an existing family-run (e.g. the Stage-1 slice)
    python src/rights_stance_llm.py --run data/processed/rights_slice/llm_gpt-5-nano_pv05.json \
        --instances data/processed/rights_slice/instances.json \
        --out data/processed/rights_slice/stance_sv01.json

Writes labels only (no article text). STANCE_TAG versions the prompt.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402
from stance_llm import load_api_key  # noqa: E402
from rights_llm import resolve_instances  # noqa: E402

STANCE_TAG = "sv02"  # sv01: procedure w/ event-based contest check -> contest P collapsed to .38
                     # (violations REPORTED AS violations by the claim's defenders were mis-read as
                     # contest). sv02: dominant-voice guard — stance follows the paragraph's handling,
                     # not the presence of a move against the right.
STANCES = ["assert-defend", "contest-deny", "neutral-mention"]
PILOT = config.REPO_ROOT / "data" / "pilot"

GOLD_SETS = [("pilot", "rights_pilot_instances.json", "rights_pilot_gold.json"),
             ("ext1", "rights_ext1_instances.json", "rights_ext1_gold.json"),
             ("ext2", "rights_ext2_instances.json", "rights_ext2_gold.json")]

SYSTEM = """You are a stance coder for a media-framing study. You are given ONE news paragraph, a rights \
FAMILY, and the EVIDENCE SPAN (verbatim from the paragraph) that anchors a rights claim of that family. \
Code the paragraph's stance toward THAT SPECIFIC CLAIM. Output strict JSON only.

THE CLAIM = the specific entitlement the evidence span invokes (an abortion-access claim, a due-process \
claim, a parental-rights claim, a fetal right-to-life claim, ...). Judge stance toward the claim exactly \
as this paragraph handles it — not the policy, not which political side benefits, not your own view.

GOVERNING PRINCIPLE — DOMINANT VOICE. Stance = how THIS PARAGRAPH'S framing handles the claim, not what \
happens to the claim in the events described. A paragraph can describe the right being violated while \
DEFENDING it (a victim, advocate, or outraged narration recounting the violation = assert-defend). When \
both the claim and its denial appear, the voice that gets framing authority — the last word, the \
narration's side — wins.

PROCEDURE — apply IN ORDER:

STEP 1 — CONTEST CHECK -> "contest-deny" ONLY when the paragraph's dominant voice sides AGAINST the \
claim:
 (a) the justification for RESTRICTING the claim is voiced approvingly or stands unrebutted ("ensures \
fairness and safety in women's sports", said of a trans sports ban, contests the equal-participation \
claim);
 (b) citation-to-attack: the claim is quoted or attributed and then dismissed, mocked, or called \
dishonest ("The Left demands he receive his due process. Once again, they are being dishonest." — the \
dismissal wins);
 (c) scare quotes or verbal distancing around the right itself (defeating a "right" to abortion; \
so-called rights);
 (d) an actor's move against the right (suspending, overriding, denying it) is voiced WITHOUT pushback \
in the paragraph — but if that move is being recounted AS a violation or outrage by a victim, advocate, \
or critical narration, that is the defenders' voice: go to step 2, it is assert-defend. ("My husband was \
illegally detained and disappeared with no due process" = assert-defend; "Miller said the administration \
is actively looking at suspending habeas corpus", reported flatly = contest-deny.)

STEP 2 — POSITION CHECK -> "assert-defend" if anyone in the paragraph — the narration OR a quoted/\
attributed actor — asserts, demands, defends, or advocates the claim, including by recounting or \
condemning its violation. ATTRIBUTED POSITIONS COUNT: 'the ACLU said the policy "violates due process"' \
is assert-defend, NOT neutral — reported speech still takes a side. Do not neutralize a claim merely \
because it sits inside quotation marks, "X said", or a paraphrase.

STEP 3 — otherwise "neutral-mention". Reserve this for NOBODY-takes-a-side content: bare reports of \
rulings, injunctions, filings, or votes ("the judge ruled the detention violated due process" — reporting \
the court's act, no one in the paragraph advocating); descriptions of what a law or policy does; a named \
right appearing as a topic, list item, or electoral stake. GUARD: if the paragraph contains an advocate's \
or critic's voice about the claim, you should have stopped at step 1 or 2 — re-check before answering \
neutral.

OUTPUT — strict JSON, nothing else:
{"stance": "assert-defend|contest-deny|neutral-mention", "rationale": "one short sentence, no politics"}"""


def user_msg(para: str, family: str, evidence: str) -> str:
    return (f"FAMILY: {family}\nEVIDENCE SPAN: {evidence}\n\nPARAGRAPH:\n{para}")


def classify_stance(client, model, task):
    kwargs = dict(model=model,
                  messages=[{"role": "system", "content": SYSTEM},
                            {"role": "user", "content": user_msg(task["para"], task["family"],
                                                                 task["evidence"])}],
                  response_format={"type": "json_object"})
    try:
        kwargs["temperature"] = config.MODEL_TEMPERATURE
        resp = client.chat.completions.create(**kwargs)
    except Exception:
        kwargs.pop("temperature", None)
        resp = client.chat.completions.create(**kwargs)
    obj = json.loads(resp.choices[0].message.content)
    s = obj.get("stance")
    return s if s in STANCES else None


def run_tasks(tasks, model, workers):
    from openai import OpenAI
    client = OpenAI(api_key=load_api_key())
    results, done = [], 0

    def work(t):
        try:
            s = classify_stance(client, model, t)
        except Exception as e:
            s = None
        return {**{k: t[k] for k in t if k not in ("para",)}, "stance_sv": s}

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for r in ex.map(work, tasks):
            results.append(r); done += 1
            if done % 100 == 0 or done == len(tasks):
                print(f"  ...{done}/{len(tasks)}", flush=True)
    n_err = sum(1 for r in results if r["stance_sv"] is None)
    if n_err:
        print(f"  [warn] {n_err} stance calls errored")
    return results


def gold_validate(model, workers):
    """Stance skill conditional on the GOLD family+evidence (pure stance measurement)."""
    tasks = []
    for tag, inst_f, gold_f in GOLD_SETS:
        insts = {i["n"]: i for i in resolve_instances(instances_path=str(PILOT / inst_f))}
        for g in json.loads((PILOT / gold_f).read_text())["items"]:
            for fam, v in (g["families"] or {}).items():
                if (v or {}).get("stance"):
                    tasks.append({"set": tag, "n": g["n"], "family": fam,
                                  "evidence": v.get("evidence") or "",
                                  "gold_stance": v["stance"],
                                  "para": insts[g["n"]]["para"]})
    print(f"[stance-sv] validating on {len(tasks)} gold labels (baseline: single-stage 73%)")
    results = run_tasks(tasks, model, workers)
    out = PILOT / f"rights_stance_gold_{model}_{STANCE_TAG}.json"
    out.write_text(json.dumps({"model": model, "stance_tag": STANCE_TAG, "results": results}, indent=1))
    print(f"[stance-sv] wrote {out.relative_to(config.REPO_ROOT)}")

    conf = Counter()
    for r in results:
        if r["stance_sv"]:
            conf[(r["gold_stance"], r["stance_sv"])] += 1
    tot = sum(conf.values()); ok = sum(conf[(s, s)] for s in STANCES)
    print(f"\nagreement: {ok}/{tot} = {ok/tot:.0%}")
    print(f"{'gold \\ sv01':16}" + "".join(f"{s[:12]:>14}" for s in STANCES))
    for gs in STANCES:
        print(f"{gs:16}" + "".join(f"{conf[(gs, ls)]:>14}" for ls in STANCES))
    for s in STANCES:
        tp = conf[(s, s)]
        fp = sum(conf[(g, s)] for g in STANCES if g != s)
        fn = sum(conf[(s, l)] for l in STANCES if l != s)
        p = tp / (tp + fp) if tp + fp else float("nan")
        r = tp / (tp + fn) if tp + fn else float("nan")
        print(f"  {s:16} P={p:.2f}  R={r:.2f}")


def overlay(run_path, instances_path, out_path, model, workers):
    """Stance for every family label in an existing family-classifier run."""
    insts = {i["n"]: i for i in resolve_instances(instances_path=instances_path)}
    run = json.loads(pathlib.Path(run_path).read_text())["results"]
    tasks = []
    for r in run:
        if r.get("rights_negative") or not r.get("families"):
            continue
        for fam, v in r["families"].items():
            tasks.append({"n": r["n"], "family": fam,
                          "evidence": (v or {}).get("evidence") or "",
                          "para": insts[r["n"]]["para"]})
    print(f"[stance-sv] overlaying stance on {len(tasks)} labels from {run_path}")
    results = run_tasks(tasks, model, workers)
    outp = pathlib.Path(out_path)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps({"model": model, "stance_tag": STANCE_TAG,
                                "source_run": str(run_path), "results": results}, indent=1))
    print(f"[stance-sv] wrote {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold", action="store_true", help="validate vs the adjudicated gold")
    ap.add_argument("--run", help="family-run JSON to overlay stance on")
    ap.add_argument("--instances", help="instances JSON for --run")
    ap.add_argument("--out", help="output path for --run mode")
    ap.add_argument("--model", default=config.MODEL_NAME or "gpt-5-nano")
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    if a.gold:
        gold_validate(a.model, a.workers)
    elif a.run:
        overlay(a.run, a.instances, a.out, a.model, a.workers)
    else:
        ap.error("pick --gold or --run")
