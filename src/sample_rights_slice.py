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

Wave-2 supplement (2026-07-05, affected-party power): the affected-party arm runs
only on rights-positive paragraphs, and wave 1 left the immigration cells thin
(313/246 positives). The supplement tops every issue x pole cell up to ~1,000
rights-positive, sized by each cell's observed positive rate. Same population,
new seed, wave-1 articles excluded via --exclude so one-paragraph-per-article
holds across the POOLED sample:
    python src/sample_rights_slice.py --seed 46 \
        --exclude data/processed/rights_slice/instances.json \
        --per-cell immigration:left=2400 --per-cell immigration:right=3400 \
        --per-cell reproductive_rights:left=850 --per-cell reproductive_rights:right=900 \
        --per-cell lgbtq:left=950 --per-cell lgbtq:right=1050 \
        --out data/processed/rights_slice/instances_wave2.json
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
    ap.add_argument("--exclude", action="append", default=[],
                    help="instance JSON(s) whose articles are excluded (e.g. a prior wave)")
    ap.add_argument("--per-cell", action="append", default=[], metavar="ISSUE:POLE=N",
                    help="override --n-per-cell for one cell, e.g. immigration:left=2400")
    args = ap.parse_args()
    rnd = random.Random(args.seed)

    cell_n = {}
    for spec in args.per_cell:
        cell, n = spec.split("=")
        issue, pole = cell.split(":")
        cell_n[(issue, pole)] = int(n)

    used = set()
    for f in GOLD_SETS + [pathlib.Path(p) for p in args.exclude]:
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
            n_target = cell_n.get((issue, pole), args.n_per_cell)
            cands = [r for r in elig if r["issue"] == issue and r["pole"] == pole]
            rnd.shuffle(cands)
            got = 0
            for r in cands:
                if got >= n_target:
                    break
                if r["uuid"] in taken:
                    continue
                taken.add(r["uuid"])
                instances.append({"uuid": r["uuid"], "para_idx": r["para_idx"],
                                  "issue": issue, "pole": pole, "kind": "slice"})
                got += 1
            if got < n_target:
                print(f"[slice] WARNING — {issue}/{pole}: only {got}/{n_target}")

    rnd.shuffle(instances)
    outp = pathlib.Path(args.out)
    if not outp.is_absolute():
        outp = config.REPO_ROOT / outp
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(
        {"_about": "Representative Stage-1 preview slice: RANDOM per issue x pole "
                   "(no keyword enrichment), one paragraph per article, gold articles "
                   "excluded. Supports preliminary prevalence estimates; cluster by "
                   "outlet for inference.",
         "seed": args.seed, "n_per_cell": args.n_per_cell,
         "per_cell_overrides": {f"{i}:{p}": n for (i, p), n in cell_n.items()},
         "excluded_instance_files": args.exclude,
         "min_words": args.min_words, "max_words": args.max_words,
         "instances": instances}, indent=1))
    by = Counter((x["issue"], x["pole"]) for x in instances)
    print(f"[slice] wrote {outp.relative_to(config.REPO_ROOT)}  ({len(instances)} instances)")
    for issue in config.ISSUES:
        print("  " + issue.ljust(20) +
              " ".join(f"{p}={by[(issue, p)]}" for p in ("left", "right")))


if __name__ == "__main__":
    main()
