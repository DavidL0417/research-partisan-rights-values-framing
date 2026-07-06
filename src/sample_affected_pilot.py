"""
sample_affected_pilot.py — stratified sampler for the AFFECTED-PARTY pilot
coding set (the rights-pilot playbook, stage 2).

Draws from the POOLED Stage-1 preview slice (rights_slice_data.load_slice())
— i.e. paragraphs ALREADY classified rights-positive by nano pv05 — because
the affected-party arm runs only on rights-positive paragraphs (codebook §1).
Each instance carries its stage-1 family labels + evidence spans (codebook
decision #3: "whose right" is only well-posed relative to a claim), with the
retracted stance field STRIPPED.

Strata:
- random core stratified by issue x pole (all six cells — every issue has a
  party story: women/unborn, LGBTQ/parents, migrants/public);
- SEEDED HARD CASES from the classified labels (better than raw-text regex —
  we can target label combinations directly):
    dual_claim      repro paragraphs carrying BOTH privacy_autonomy and
                    right_to_life (the woman-vs-fetus tie, codebook §3.3b)
    rtl_only        repro right_to_life without privacy_autonomy (unborn
                    positives for §4.7)
    parents_rights  lgbtq privacy_autonomy whose evidence names parents/
                    children/school (status_based-parents vs
                    characteristics_not_tolerated seam, §5b)
    public_state    `other` label or sovereignty/taxpayer/citizens evidence
                    (public_state positives for §4.8)
    protest         empowerment evidence naming protest/demonstration
                    (protest_context positives, §4.6)
- max ONE paragraph per article is inherited from the slice design; `kind`
  is for post-hoc analysis and never shown to the coder.

Usage:
    python src/sample_affected_pilot.py         # defaults -> ~78, seed 47
"""
from __future__ import annotations

import argparse
import json
import pathlib
import random
import re
import sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402
from rights_slice_data import load_slice  # noqa: E402

OUT = config.REPO_ROOT / "data" / "pilot" / "affected_pilot_instances.json"

RX_PARENTS = re.compile(r"parent|child|kids?\b|school|curricul", re.I)
RX_PUBLIC = re.compile(r"sovereign|states'? right|taxpayer|\bcitizens\b|\bcommunit", re.I)
RX_PROTEST = re.compile(r"protest|demonstrat|march|rally", re.I)


def ev_text(r, fam=None):
    """Concatenated evidence text for a paragraph's labels (or one family's)."""
    fams = [fam] if fam else list(r["families"])
    return " ".join((r["families"][f].get("evidence") or "")
                    for f in fams if f in r["families"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-per-cell", type=int, default=10,
                    help="random rights-positive draws per issue x pole (lgbtq gets n-1)")
    ap.add_argument("--n-per-theme", type=int, default=2, help="seeded cases per theme per pole")
    ap.add_argument("--seed", type=int, default=47)
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    rnd = random.Random(args.seed)

    data = load_slice()
    # rights-positive with at least one REAL family (an unknown-only paragraph
    # makes the party question ill-posed — not pilot material)
    pos = [r for r in data if not r["rights_negative"]
           and set(r["families"]) - {"unknown"}]
    print(f"[affected-pilot] {len(data):,} pooled slice paragraphs -> "
          f"{len(pos):,} rights-positive with a real family")

    used: set[str] = set()
    instances: list[dict] = []

    def strip_stance(fams):
        return {f: {k: v for k, v in d.items() if k != "stance"}
                for f, d in fams.items()}

    def take(cands, n, kind):
        rnd.shuffle(cands)
        got = 0
        for r in cands:
            if got >= n:
                break
            if r["uuid"] in used:
                continue
            used.add(r["uuid"])
            instances.append({"uuid": r["uuid"], "para_idx": r["para_idx"],
                              "issue": r["issue"], "pole": r["pole"], "kind": kind,
                              "stage1": strip_stance(r["families"])})
            got += 1
        return got

    # 1) seeded hard cases first (rarer — first pick of articles)
    themes = {
        "dual_claim": [r for r in pos if r["issue"] == "reproductive_rights"
                       and "privacy_autonomy" in r["families"] and "right_to_life" in r["families"]],
        "rtl_only": [r for r in pos if r["issue"] == "reproductive_rights"
                     and "right_to_life" in r["families"] and "privacy_autonomy" not in r["families"]],
        "parents_rights": [r for r in pos if r["issue"] == "lgbtq"
                           and "privacy_autonomy" in r["families"]
                           and RX_PARENTS.search(ev_text(r, "privacy_autonomy"))],
        "public_state": [r for r in pos
                         if "other" in r["families"] or RX_PUBLIC.search(ev_text(r))],
        "protest": [r for r in pos if "empowerment" in r["families"]
                    and RX_PROTEST.search(ev_text(r, "empowerment"))],
    }
    for theme, cands in themes.items():
        for pole in ("left", "right"):
            got = take([r for r in cands if r["pole"] == pole], args.n_per_theme,
                       "seed:" + theme)
            if got < args.n_per_theme:
                print(f"[affected-pilot] WARNING — seed {theme}/{pole}: only {got}/{args.n_per_theme}")

    # 2) random stratified core (issue x pole; lgbtq n-1 to land on ~78 total)
    for issue in config.ISSUES:
        n = args.n_per_cell - (1 if issue == "lgbtq" else 0)
        for pole in ("left", "right"):
            take([r for r in pos if r["issue"] == issue and r["pole"] == pole], n, "random")

    rnd.shuffle(instances)  # seeds must not clump — coder is blind to WHY sampled

    out = {"_about": "Affected-party pilot coding set (codebook v0.1). References + stage-1 "
                     "rights labels/evidence (stance stripped — retracted). "
                     "build_affected_pilot.py pulls text via uuid+para_idx. `kind` and `pole` "
                     "are post-hoc only; never shown to the coder. One paragraph per article.",
           "seed": args.seed,
           "params": {"n_per_cell": args.n_per_cell, "n_per_theme": args.n_per_theme},
           "instances": instances}
    outp = pathlib.Path(args.out)
    if not outp.is_absolute():
        outp = config.REPO_ROOT / outp
    outp.write_text(json.dumps(out, indent=1))

    print(f"[affected-pilot] wrote {outp.relative_to(config.REPO_ROOT)}  ({len(instances)} instances)")
    by_cell = Counter((x["issue"], x["pole"]) for x in instances)
    for issue in config.ISSUES:
        print("  " + issue.ljust(20) +
              " ".join(f"{p}={by_cell[(issue, p)]}" for p in ("left", "right")))
    by_kind = Counter(x["kind"] for x in instances)
    print("  " + " · ".join(f"{k}={n}" for k, n in sorted(by_kind.items())))


if __name__ == "__main__":
    main()
