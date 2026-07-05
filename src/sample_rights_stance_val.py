"""
sample_rights_stance_val.py — OUT-OF-SAMPLE stance validation set (ext3).

The stance stage (mini sv02) scored 88% on the 128-label gold — but that gold
is the set whose errors shaped the sv02 rules, and a few of its quotes appear
as in-prompt examples. ext3 is the held-out exam: fresh (paragraph, family-
label) pairs drawn from the Stage-1 slice — which already excludes every gold
article AND the prompt's example paragraphs — so nothing here trained the
stance prompt.

Sampling: stratified by the sv02 PREDICTED stance x family, oversampling the
load-bearing cells — contest-deny predictions (the weak, finding-critical
class) and the pa / ep / right_to_life families that insight A rests on — so
per-class precision has power. The predicted stance is stored ONLY to drive
stratification and is NEVER shown to the co-coder (blind adjudication).

Writes data/pilot/rights_ext3_stance_instances.json (references + evidence
span; no article text). The co-coder labels true stance blind; scoring vs
mini sv02 follows.

Usage:
    python src/sample_rights_stance_val.py            # ~54 items, seed 46
"""
from __future__ import annotations

import argparse
import json
import pathlib
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

SLICE_DIR = config.REPO_ROOT / "data" / "processed" / "rights_slice"
OUT = config.REPO_ROOT / "data" / "pilot" / "rights_ext3_stance_instances.json"

# how many to draw per predicted-stance class (oversample contest — the weak class)
QUOTA = {"contest-deny": 22, "assert-defend": 18, "neutral-mention": 14}
# within a class, prioritize these families (insight-A terrain) but allow others
PRIORITY_FAMS = ["privacy_autonomy", "equal_protection", "right_to_life", "justice",
                 "physical_integrity", "empowerment"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=46)
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    rnd = random.Random(args.seed)

    spec = json.loads((SLICE_DIR / "instances.json").read_text())["instances"]
    meta = {(j + 1): x for j, x in enumerate(spec)}
    fam_run = {r["n"]: r for r in json.loads((SLICE_DIR / "llm_gpt-5-nano_pv05.json").read_text())["results"]}
    stance = json.loads((SLICE_DIR / "stance_gpt-5-mini_sv02.json").read_text())["results"]

    # candidate pool: (n, family) with a predicted stance + an evidence span
    pool = defaultdict(list)  # predicted stance -> list of candidate dicts
    for s in stance:
        if not s.get("stance_sv"):
            continue
        n, fam = s["n"], s["family"]
        fr = fam_run.get(n, {})
        ev = ((fr.get("families") or {}).get(fam) or {}).get("evidence") or ""
        if not ev:
            continue
        m = meta[n]
        pool[s["stance_sv"]].append({"n": n, "family": fam, "evidence": ev,
                                     "issue": m["issue"], "pole": m["pole"],
                                     "pred_stance": s["stance_sv"]})

    chosen, used_n = [], set()
    for st, q in QUOTA.items():
        cands = pool.get(st, [])
        # round-robin over priority families so no single family dominates a class
        by_fam = defaultdict(list)
        for c in cands:
            by_fam[c["family"]].append(c)
        for fam in by_fam:
            rnd.shuffle(by_fam[fam])
        got, fam_order = 0, [f for f in PRIORITY_FAMS if f in by_fam] + \
            [f for f in by_fam if f not in PRIORITY_FAMS]
        i = 0
        while got < q and any(by_fam.values()):
            fam = fam_order[i % len(fam_order)]
            i += 1
            while by_fam[fam]:
                c = by_fam[fam].pop()
                if c["n"] in used_n:
                    continue
                used_n.add(c["n"])
                chosen.append(c)
                got += 1
                break
            if i > len(fam_order) * 200:
                break
        if got < q:
            print(f"[stance-val] WARNING — {st}: only {got}/{q}")

    rnd.shuffle(chosen)  # so the coder can't infer the predicted-stance blocks
    outp = pathlib.Path(args.out)
    outp.write_text(json.dumps(
        {"_about": "ext3 — out-of-sample stance validation. Fresh slice labels (gold + prompt-example "
                   "articles already excluded), stratified by the sv02 PREDICTED stance to oversample "
                   "contest. pred_stance is for analysis only; NEVER shown to the co-coder.",
         "seed": args.seed, "instances": chosen}, indent=1))
    print(f"[stance-val] wrote {outp.relative_to(config.REPO_ROOT)}  ({len(chosen)} items)")
    print("  predicted-stance mix: " + "  ".join(f"{k}={v}" for k, v in
          Counter(c["pred_stance"] for c in chosen).items()))
    print("  family mix: " + "  ".join(f"{k}={v}" for k, v in
          Counter(c["family"] for c in chosen).most_common()))


if __name__ == "__main__":
    main()
