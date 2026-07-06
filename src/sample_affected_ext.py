"""
sample_affected_ext.py — keyword/label-enriched extension sampler for the
affected-party gold (the rights ext1/ext2 playbook, stage 2).

The locked 78-item pilot gold starves four labels (affiliation_based 1,
other 1, public_state 0, individual 3 positives) — no per-label F1 with any
power. This sampler draws an ENRICHED batch from the pooled slice's
rights-positive paragraphs, seeded per target label. Enriched ≠ representative:
this set is for validation power only, never for prevalence estimates.

Doubles as the OUT-OF-SAMPLE test for prompt apv02 vs apv03 (both tuned only
on pilot articles, which are excluded here).

Themes (paragraph-text + stage-1 label seeds; both poles where available):
    affiliation   professions/press/unions/clergy in the paragraph text
    public_state  taxpayer/sovereignty/public-safety/citizens language
    other_s1      stage-1 `other` family present (states-rights, gun rights)
    protest       protest/demonstration language with an empowerment/justice claim
    individual    honorific + capitalized-name pattern (Mr./Ms./Dr. X)

Usage:
    python src/sample_affected_ext.py            # ~54, seed 48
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
from build_stance_pilot import FULLTEXT  # noqa: E402

OUT = config.REPO_ROOT / "data" / "pilot" / "affected_ext1_instances.json"
PILOT = config.REPO_ROOT / "data" / "pilot" / "affected_pilot_instances.json"

RX = {
    "affiliation": re.compile(
        r"\b(doctor|physician|nurse|provider|midwife|journalist|reporter|the press|union|"
        r"pastor|clergy|congregation|rabbi|imam|teacher|librarian|attorney|lawyer)s?\b", re.I),
    "public_state": re.compile(
        r"taxpayer|sovereign|states'? rights?|public safety|our communit|citizens'|"
        r"\bthe public\b|crime victims", re.I),
    "protest": re.compile(r"protest|demonstrat|rally|rallies|march(ed|ers|es)?\b", re.I),
    "individual": re.compile(r"\b(Mr|Ms|Mrs|Dr)\.\s+[A-Z][a-z]"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-theme", type=int, default=None,
                    help="override per-theme targets (default: themed dict)")
    ap.add_argument("--seed", type=int, default=48)
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    rnd = random.Random(args.seed)

    targets = {"affiliation": 14, "public_state": 12, "other_s1": 10,
               "protest": 8, "individual": 10}
    if args.per_theme:
        targets = {k: args.per_theme for k in targets}

    used = {x["uuid"] for x in json.loads(PILOT.read_text())["instances"]}
    data = [r for r in load_slice() if not r["rights_negative"]
            and set(r["families"]) - {"unknown"} and r["uuid"] not in used]
    print(f"[affected-ext] {len(data):,} rights-positive candidates (pilot articles excluded)")

    # attach paragraph text (needed for the text seeds)
    cands = []
    for r in data:
        fp = FULLTEXT / (r["uuid"] + ".txt")
        if not fp.exists():
            continue
        lines = fp.read_text(encoding="utf-8").split("\n")
        if not (0 <= r["para_idx"] < len(lines)):
            continue
        r["text"] = lines[r["para_idx"]].strip()
        if r["text"]:
            cands.append(r)

    def strip_stance(fams):
        return {f: {k: v for k, v in d.items() if k != "stance"} for f, d in fams.items()}

    taken: set[str] = set()
    instances = []

    def take(pool, n, kind):
        rnd.shuffle(pool)
        got = 0
        for r in pool:
            if got >= n:
                break
            if r["uuid"] in taken:
                continue
            taken.add(r["uuid"])
            instances.append({"uuid": r["uuid"], "para_idx": r["para_idx"],
                              "issue": r["issue"], "pole": r["pole"], "kind": kind,
                              "stage1": strip_stance(r["families"])})
            got += 1
        return got

    pools = {
        "affiliation": [r for r in cands if RX["affiliation"].search(r["text"])],
        "public_state": [r for r in cands if RX["public_state"].search(r["text"])],
        "other_s1": [r for r in cands if "other" in r["families"]],
        "protest": [r for r in cands if RX["protest"].search(r["text"])
                    and ({"empowerment", "justice"} & set(r["families"]))],
        "individual": [r for r in cands if RX["individual"].search(r["text"])],
    }
    for theme, n in targets.items():
        pool = pools[theme]
        # pole-balance: half from each pole, backfill from the other
        half = n // 2
        got = take([r for r in pool if r["pole"] == "left"], half, "seed:" + theme)
        got += take([r for r in pool if r["pole"] == "right"], n - got, "seed:" + theme)
        if got < n:
            got += take(list(pool), n - got, "seed:" + theme)
        if got < n:
            print(f"[affected-ext] WARNING — {theme}: only {got}/{n} (pool {len(pool)})")

    rnd.shuffle(instances)
    out = {"_about": "Affected-party gold EXTENSION 1 — label-enriched for validation power on the "
                     "rare labels (affiliation/public_state/other/protest/individual). ENRICHED, not "
                     "representative — never use for prevalence. Drawn post-apv03 from non-pilot "
                     "slice articles => also the out-of-sample apv02-vs-apv03 test. Stage-1 labels "
                     "carried (stance stripped). `kind`/`pole` post-hoc only; blind to the coder.",
           "seed": args.seed, "targets": targets, "instances": instances}
    outp = pathlib.Path(args.out)
    if not outp.is_absolute():
        outp = config.REPO_ROOT / outp
    outp.write_text(json.dumps(out, indent=1))
    print(f"[affected-ext] wrote {outp.relative_to(config.REPO_ROOT)}  ({len(instances)} instances)")
    for k, c in Counter(x["kind"] for x in instances).most_common():
        print(f"  {k:<22}{c:>3}")
    by_cell = Counter((x["issue"], x["pole"]) for x in instances)
    for issue in config.ISSUES:
        print("  " + issue.ljust(20) +
              " ".join(f"{p}={by_cell[(issue, p)]}" for p in ("left", "right")))


if __name__ == "__main__":
    main()
