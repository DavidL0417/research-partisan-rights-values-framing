"""
sample_rights_ext.py — targeted gold-EXTENSION sampler for the rare rights families.

The 78-item pilot gold has <=2 positives each for worker / physical_integrity /
justice (the corpus is dominated by the constitutional families), so their
per-family F1 has no power. This draws a batch-2 sample ENRICHED for those
families via keyword seeds (union/wage/trafficking; custody deaths/torture/
force; due process/hearing/counsel), balanced left/right, excluding all
articles already used in the pilot.

NOTE for methods: these are ENRICHED validation cells (like the pilot's seeded
hard cases) — usable for per-family precision/recall, NOT for prevalence
estimates. Keyword match does not guarantee the family is invoked — plenty of
draws will be rights-negative; that is what makes them fair validation items.

Writes data/pilot/rights_ext1_instances.json (references only; same schema as
the pilot instances, consumed by build_rights_pilot.py / rights_llm.py).

Usage:
    python src/sample_rights_ext.py                  # 9 per pole per family -> ~54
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
PILOT = config.REPO_ROOT / "data" / "pilot" / "rights_pilot_instances.json"
EXT1 = config.REPO_ROOT / "data" / "pilot" / "rights_ext1_instances.json"
OUT = config.REPO_ROOT / "data" / "pilot" / "rights_ext1_instances.json"

SEEDS = {
    "worker": re.compile(
        r"\bunion(s|ize|ized|izing)?\b|collective bargain|minimum wage|\bovertime\b|child labor"
        r"|forced labou?r|human trafficking|workplace safety|wage theft|\bstrike(s|rs)?\b|picket", re.I),
    "physical_integrity": re.compile(
        r"tortur|beaten|brutali[sz]|died? in (ice |border patrol |immigration )?custody"
        r"|deaths? in (ice |border patrol |immigration )?custody|disappear(ed|ance)"
        r"|excessive force|solitary confinement|shackl|abuse[sd]? (in|at) (the )?detention", re.I),
    "justice": re.compile(
        r"due process|fair (trial|hearing)|without (a )?(hearing|trial|lawyer|counsel)"
        r"|right to (counsel|a lawyer|an attorney)|habeas|day in court|legal representation"
        r"|access to (a )?lawyer|immigration (court|judge)s? backlog", re.I),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-worker", type=int, default=9, help="per pole")
    ap.add_argument("--n-physint", type=int, default=9, help="per pole")
    ap.add_argument("--n-justice", type=int, default=9, help="per pole")
    ap.add_argument("--exclude", nargs="*", default=[str(PILOT), str(EXT1)],
                    help="instance JSONs whose articles to exclude")
    ap.add_argument("--min-words", type=int, default=25)
    ap.add_argument("--max-words", type=int, default=90)
    ap.add_argument("--seed", type=int, default=43)
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    rnd = random.Random(args.seed)

    used = set()
    for f in args.exclude:
        p = pathlib.Path(f)
        if p.exists():
            used |= {x["uuid"] for x in json.loads(p.read_text())["instances"]}
    tbl = pq.read_table(PARAGRAPHS,
                        columns=["uuid", "para_idx", "text", "n_words",
                                 "boilerplate", "issue", "pole"])
    rows = tbl.to_pylist()
    elig = [r for r in rows
            if args.min_words <= r["n_words"] <= args.max_words
            and not r["boilerplate"] and r["pole"] in ("left", "right")
            and r["uuid"] not in used]
    print(f"[rights-ext] {len(elig):,} eligible paragraphs "
          f"({len(used)} prior articles excluded)")

    per_fam = {"worker": args.n_worker, "physical_integrity": args.n_physint,
               "justice": args.n_justice}
    taken_uuids: set[str] = set()
    taken_texts: set[str] = set()  # syndicated boilerplate recurs verbatim across outlets
    instances = []
    for fam, rx in SEEDS.items():
        n_cell = per_fam[fam]
        for pole in ("left", "right"):
            cands = [r for r in elig if r["pole"] == pole and rx.search(r["text"])]
            rnd.shuffle(cands)
            got = 0
            for r in cands:
                if got >= n_cell:
                    break
                key = " ".join(r["text"].lower().split())
                if r["uuid"] in taken_uuids or key in taken_texts:
                    continue
                taken_uuids.add(r["uuid"])
                taken_texts.add(key)
                instances.append({"uuid": r["uuid"], "para_idx": r["para_idx"],
                                  "issue": r["issue"], "pole": pole, "kind": "ext:" + fam})
                got += 1
            if got < n_cell:
                print(f"[rights-ext] WARNING — {fam}/{pole}: only {got}/{n_cell}")

    rnd.shuffle(instances)
    out = {"_about": "Gold-extension batch 1: ENRICHED cells for the rare families "
                     "(worker/physical_integrity/justice), keyword-seeded, left/right balanced, "
                     "pilot articles excluded. Per-family validation only — NOT prevalence. "
                     "`kind` = which seed drew it (never shown to coders).",
           "seed": args.seed, "n_per_cell": per_fam, "instances": instances}
    outp = pathlib.Path(args.out)
    if not outp.is_absolute():
        outp = config.REPO_ROOT / outp
    outp.write_text(json.dumps(out, indent=1))
    print(f"[rights-ext] wrote {outp.relative_to(config.REPO_ROOT)}  ({len(instances)} instances)")
    by = Counter((x["kind"], x["pole"]) for x in instances)
    for k, p in sorted(by):
        print(f"  {k:26} {p:5} = {by[(k, p)]}")
    by_issue = Counter(x["issue"] for x in instances)
    print("  issues: " + " ".join(f"{i}={n}" for i, n in sorted(by_issue.items())))


if __name__ == "__main__":
    main()
