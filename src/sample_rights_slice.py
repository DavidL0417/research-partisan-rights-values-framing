"""
sample_rights_slice.py — REPRESENTATIVE random slice for the Stage-1 preview run.

Unlike the pilot/ext samplers (stratified + keyword-enriched, validation-only),
this draws a plain random sample per issue x pole cell, so the classified
output supports PRELIMINARY PREVALENCE ESTIMATES (rights-negative share,
family salience by pole, the autonomy-vs-life mirror) ahead of the full
Stage-1 run. Population definition = the Stage-1 "codeable paragraph": 25-90
words, non-boilerplate, left/right pole (center joins in the full run), max
ONE paragraph per article (inference note: cluster by outlet when computing
CIs later, per the values-arm lesson).

Gold articles (pilot + ext1 + ext2) are excluded so the slice stays clean of
anything the prompt was iterated against.

Writes data/processed/rights_slice/instances.json (references only; the
classified results land next to it — both gitignored, reproducible by seed).

Usage:
    python src/sample_rights_slice.py                 # 1000/cell -> 6,000, seed 45
"""
from __future__ import annotations

import argparse
import json
import pathlib
import random
import sys
from collections import Counter

import pyarrow.parquet as pq

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

PARAGRAPHS = config.REPO_ROOT / "data" / "processed" / "paragraphs.parquet"
GOLD_SETS = [config.REPO_ROOT / "data" / "pilot" / f for f in
             ("rights_pilot_instances.json", "rights_ext1_instances.json",
              "rights_ext2_instances.json")]
OUT_DIR = config.REPO_ROOT / "data" / "processed" / "rights_slice"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-per-cell", type=int, default=1000)
    ap.add_argument("--min-words", type=int, default=25)
    ap.add_argument("--max-words", type=int, default=90)
    ap.add_argument("--seed", type=int, default=45)
    ap.add_argument("--out", default=str(OUT_DIR / "instances.json"))
    args = ap.parse_args()
    rnd = random.Random(args.seed)

    used = set()
    for f in GOLD_SETS:
        if f.exists():
            used |= {x["uuid"] for x in json.loads(f.read_text())["instances"]}

    tbl = pq.read_table(PARAGRAPHS,
                        columns=["uuid", "para_idx", "n_words",
                                 "boilerplate", "issue", "pole"])
    rows = tbl.to_pylist()
    elig = [r for r in rows
            if args.min_words <= r["n_words"] <= args.max_words
            and not r["boilerplate"] and r["pole"] in ("left", "right")
            and r["issue"] in config.ISSUES and r["uuid"] not in used]
    print(f"[slice] {len(elig):,} eligible paragraphs ({len(used)} gold articles excluded)")

    taken: set[str] = set()
    instances = []
    for issue in config.ISSUES:
        for pole in ("left", "right"):
            cands = [r for r in elig if r["issue"] == issue and r["pole"] == pole]
            rnd.shuffle(cands)
            got = 0
            for r in cands:
                if got >= args.n_per_cell:
                    break
                if r["uuid"] in taken:
                    continue
                taken.add(r["uuid"])
                instances.append({"uuid": r["uuid"], "para_idx": r["para_idx"],
                                  "issue": issue, "pole": pole, "kind": "slice"})
                got += 1
            if got < args.n_per_cell:
                print(f"[slice] WARNING — {issue}/{pole}: only {got}/{args.n_per_cell}")

    rnd.shuffle(instances)
    outp = pathlib.Path(args.out)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(
        {"_about": "Representative Stage-1 preview slice: RANDOM per issue x pole "
                   "(no keyword enrichment), one paragraph per article, gold articles "
                   "excluded. Supports preliminary prevalence estimates; cluster by "
                   "outlet for inference.",
         "seed": args.seed, "n_per_cell": args.n_per_cell,
         "min_words": args.min_words, "max_words": args.max_words,
         "instances": instances}, indent=1))
    by = Counter((x["issue"], x["pole"]) for x in instances)
    print(f"[slice] wrote {outp.relative_to(config.REPO_ROOT)}  ({len(instances)} instances)")
    for issue in config.ISSUES:
        print("  " + issue.ljust(20) +
              " ".join(f"{p}={by[(issue, p)]}" for p in ("left", "right")))


if __name__ == "__main__":
    main()
