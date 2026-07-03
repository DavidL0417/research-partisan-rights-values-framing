"""
sample_rights_pilot.py — stratified sampler for the RIGHTS pilot coding set (step 2).

Adapts sample_stance_instances.py to the rights arm (handoff doc
`7.2 - Rights Arm — Decisions & Next Steps.md`, step 2 + codebook §7.3):

- unit = PARAGRAPH, drawn from data/processed/paragraphs.parquet (step 1);
- stratified by issue x pole, OVERSAMPLING reproductive + LGBTQ (the only
  issues exercising the new constitutional families);
- plus SEEDED KNOWN-HARD CASES (same-sex marriage, "parents' rights",
  abortion-access-for-poor-women, fetal personhood) to stress the
  equal_protection<->empowerment and privacy_autonomy<->empowerment seams;
- max ONE paragraph per article; final order shuffled so seeds don't clump.

Eligibility mirrors the validated stance harness: 25-90 words, not
boilerplate, left/right poles only (the pilot stresses the partisan seams;
center joins in the full run). Stores REFERENCES ONLY (uuid + para_idx +
strata) — no scraped text; build_rights_pilot.py pulls text at build time.
`kind` (random vs. seed theme) is kept for post-hoc analysis but is NEVER
shown to the coder.

Usage:
    python src/sample_rights_pilot.py                 # defaults -> ~78 paragraphs, seed 42
    python src/sample_rights_pilot.py --n-immigration 8 --n-repro 14 --n-lgbtq 14 --n-per-theme 3
"""
from __future__ import annotations

import argparse
import json
import pathlib
import random
import re
import sys
from collections import Counter

import pyarrow.parquet as pq

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

PARAGRAPHS = config.REPO_ROOT / "data" / "processed" / "paragraphs.parquet"
OUT = config.REPO_ROOT / "data" / "pilot" / "rights_pilot_instances.json"

# Known-hard seams (codebook §7.3): theme -> (issue restriction, regex)
THEMES = {
    "same_sex_marriage": ("lgbtq", re.compile(
        r"same[- ]sex (marriage|couple|union)|gay marriage|marriage equality", re.I)),
    "parents_rights": ("lgbtq", re.compile(
        r"parent(al|s['’]?)\s+rights?", re.I)),
    "abortion_access_poor": ("reproductive_rights", re.compile(
        r"(abortion|reproductive)[^.]{0,120}(poor|low[- ]income|medicaid)"
        r"|(poor|low[- ]income)[^.]{0,120}abortion", re.I)),
    "fetal_personhood": ("reproductive_rights", re.compile(
        r"fetal personhood|unborn (child|children|baby|babies|person)"
        r"|right to life|\bpersonhood\b", re.I)),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-immigration", type=int, default=7, help="random draws per pole")
    ap.add_argument("--n-repro", type=int, default=12, help="random draws per pole (oversampled)")
    ap.add_argument("--n-lgbtq", type=int, default=12, help="random draws per pole (oversampled)")
    ap.add_argument("--n-per-theme", type=int, default=2, help="seeded hard cases per theme per pole")
    ap.add_argument("--min-words", type=int, default=25)
    ap.add_argument("--max-words", type=int, default=90)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    rnd = random.Random(args.seed)

    tbl = pq.read_table(PARAGRAPHS,
                        columns=["uuid", "para_idx", "text", "n_words",
                                 "boilerplate", "issue", "pole"])
    rows = tbl.to_pylist()
    elig = [r for r in rows
            if args.min_words <= r["n_words"] <= args.max_words
            and not r["boilerplate"] and r["pole"] in ("left", "right")]
    print(f"[rights-pilot] {len(rows):,} paragraphs -> {len(elig):,} eligible "
          f"({args.min_words}-{args.max_words}w, non-boilerplate, left/right)")

    used_uuids: set[str] = set()
    instances: list[dict] = []

    def take(cands: list[dict], n: int, kind: str):
        rnd.shuffle(cands)
        got = 0
        for r in cands:
            if got >= n:
                break
            if r["uuid"] in used_uuids:
                continue
            used_uuids.add(r["uuid"])
            instances.append({"uuid": r["uuid"], "para_idx": r["para_idx"],
                              "issue": r["issue"], "pole": r["pole"], "kind": kind})
            got += 1
        return got

    # 1) seeded hard cases first (rarer — give them first pick of articles)
    for theme, (issue, rx) in THEMES.items():
        for pole in ("left", "right"):
            cands = [r for r in elig if r["issue"] == issue and r["pole"] == pole
                     and rx.search(r["text"])]
            got = take(cands, args.n_per_theme, "seed:" + theme)
            if got < args.n_per_theme:
                print(f"[rights-pilot] WARNING — seed {theme}/{pole}: "
                      f"only {got}/{args.n_per_theme} found")

    # 2) random stratified draws (issue x pole)
    per_issue = {"immigration": args.n_immigration,
                 "reproductive_rights": args.n_repro, "lgbtq": args.n_lgbtq}
    for issue, n in per_issue.items():
        for pole in ("left", "right"):
            cands = [r for r in elig if r["issue"] == issue and r["pole"] == pole]
            take(cands, n, "random")

    rnd.shuffle(instances)  # seeds must not clump — coder stays blind to WHY sampled

    out = {"_about": "Rights pilot coding set (codebook v0.2). References only — "
                     "build_rights_pilot.py pulls text via uuid+para_idx. `kind` "
                     "(random vs seed:<theme>) is for post-hoc analysis; never shown "
                     "to the coder. One paragraph max per article.",
           "seed": args.seed,
           "params": {k: getattr(args, k.replace("-", "_")) for k in
                      ("n_immigration", "n_repro", "n_lgbtq", "n_per_theme",
                       "min_words", "max_words")},
           "instances": instances}
    outp = pathlib.Path(args.out)
    if not outp.is_absolute():
        outp = config.REPO_ROOT / outp
    outp.write_text(json.dumps(out, indent=1))

    print(f"[rights-pilot] wrote {outp.relative_to(config.REPO_ROOT)}  ({len(instances)} instances)")
    by_cell = Counter((x["issue"], x["pole"]) for x in instances)
    for issue in config.ISSUES:
        print("  " + issue.ljust(20) +
              " ".join(f"{p}={by_cell[(issue, p)]}" for p in ("left", "right")))
    by_kind = Counter(x["kind"] for x in instances)
    print("  " + " · ".join(f"{k}={n}" for k, n in sorted(by_kind.items())))


if __name__ == "__main__":
    main()
