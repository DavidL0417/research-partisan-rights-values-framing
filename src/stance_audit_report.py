"""
stance_audit_report.py — summarize the corpus-scale LLM stance audit.

Reads the validated-nano classification of the 1,500-paragraph representative
sample (src/stance_llm.py on data/pilot/stance_audit_instances.json) and writes
the salience-vs-endorsement breakdown — overall and per value x pole — to
outputs/reports/stance_audit.txt.

This is the IN-SCOPE audit: it quantifies, with a validated classifier (κ=0.76 vs
human), how often a PVD value-count is a genuine endorsement vs a neutral mention
vs a false trigger. It is NOT the (out-of-scope) multi-human-coder ground-truth study.

Usage:  python src/stance_audit_report.py
"""
from __future__ import annotations

import glob
import json
import pathlib
import sys
from collections import Counter, defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

RESULTS = sorted(glob.glob(str(config.REPO_ROOT / "data" / "pilot" / "stance_audit_llm_*zeroshot.json")))
INSTANCES = config.REPO_ROOT / "data" / "pilot" / "stance_audit_instances.json"
OUT = config.OUTPUTS_REPORTS / "stance_audit.txt"
VALUES = ["universalism", "benevolence", "security", "tradition", "conformity"]
ORDER = ["endorse", "oppose-critique", "neutral-reference", "exclude"]


def main():
    R = json.load(open(RESULTS[-1]))["results"]
    model = json.load(open(RESULTS[-1])).get("model_resolved", "?")
    inst = json.loads(INSTANCES.read_text())["instances"]
    pole = {i + 1: inst[i]["pole"] for i in range(len(inst))}  # n is 1-based index

    scored = [x for x in R if x.get("stance")]
    c = Counter(x["stance"] for x in scored)
    tot = sum(c.values())
    L = []
    L.append("LLM STANCE AUDIT — salience vs. endorsement at corpus scale")
    L.append(f"model={model}  n={len(R)}  scored={tot}  errors={sum(1 for x in R if not x.get('stance'))}")
    L.append("Representative sample (150 / value x pole, held out from the validation sets).")
    L.append("Validated classifier: nano vs human gold kappa=0.76 (substantial).\n")

    L.append("== OVERALL ==")
    for k in ORDER:
        L.append(f"  {k:18} {c[k]:>5}  ({c[k]/tot*100:4.1f}%)")
    stance = (c["endorse"] + c["oppose-critique"]) / tot * 100
    L.append(f"  --------------------------------")
    L.append(f"  genuine stance (endorse+oppose): {stance:.1f}%")
    L.append(f"  neutral mention                : {c['neutral-reference']/tot*100:.1f}%")
    L.append(f"  false-trigger (exclude)        : {c['exclude']/tot*100:.1f}%")
    L.append(f"  => ~{100-stance:.0f}% of PVD value-counts carry NO endorsement of the value.\n")

    L.append("== PER VALUE x POLE  (% of that cell's value-counts) ==")
    L.append(f"  {'value':13}{'pole':6}{'endorse':>9}{'oppose':>8}{'neutral':>9}{'exclude':>9}{'n':>6}")
    cell = defaultdict(Counter)
    for x in scored:
        cell[(x["value"], pole.get(x["n"]))][x["stance"]] += 1
    for v in VALUES:
        for p in ("LEFT", "RIGHT"):
            cc = cell[(v, p)]
            t = sum(cc.values())
            if not t:
                continue
            L.append(f"  {v:13}{p:6}{cc['endorse']/t*100:>8.0f}%{cc['oppose-critique']/t*100:>7.0f}%"
                     f"{cc['neutral-reference']/t*100:>8.0f}%{cc['exclude']/t*100:>8.0f}%{t:>6}")

    L.append("\n== READING NOTES ==")
    L.append("- The endorse/neutral boundary is the fuzzy one (kappa 0.76). Human endorse-rate estimates")
    L.append("  ranged 5%-30% across samples; nano leans high. Treat the STRUCTURE as the finding, not a")
    L.append("  precise endorse %: neutral dominates, false-triggers substantial, endorsement a minority.")
    L.append("- Where endorsement DOES vary by pole it aligns with the PVD salience pattern (e.g. universalism")
    L.append("  endorsed more by the LEFT; conformity opposed more by the LEFT — the 'restrictions' critique).")
    L.append("- Universalism carries the highest false-trigger rate (~35%): 'united/social/Democrats/protect'")
    L.append("  as proper names / actor-labels — a dictionary-quality caveat specific to universalism.")
    L.append("- OUT OF SCOPE / future work: a rigorous multi-independent-human-coder ground-truth study.")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    print(f"\n[stance-audit] wrote {OUT.relative_to(config.REPO_ROOT)}")


if __name__ == "__main__":
    main()
