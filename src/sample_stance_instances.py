"""
sample_stance_instances.py — stratified sampler for stance-audit coding sets.

Draws a REPRESENTATIVE sample (unlike the pilot, which oversampled the at-risk
words): for each value x pole cell, pick random articles that contain the value,
then a random paragraph in them that contains ANY dictionary word for that value,
and a random such word as the trigger. Stores REFERENCES ONLY (uuid + value +
word + pole + para_idx + issue) — no scraped text — same schema build_stance_pilot
consumes. Excludes uuids already used in given instance files (no overlap with the
pilot, so this set is a clean held-out validation set).

Usage:
    python src/sample_stance_instances.py                       # 3/cell -> 30, seed 42
    python src/sample_stance_instances.py --n-per-cell 4 --out data/pilot/stance_val2_instances.json
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402
import pvd_score as pv  # load_dictionary, DICT_FILE, TOKEN_RE  # noqa: E402
import build_stance_pilot as bsp  # FULLTEXT, SCORES, SKIP  # noqa: E402

VALUES = ["universalism", "benevolence", "security", "tradition", "conformity"]
POLES = {"LEFT": {"L", "LC"}, "RIGHT": {"R", "RC"}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-per-cell", type=int, default=3)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--exclude", nargs="*", default=[str(bsp.INSTANCES)],
                    help="instance JSONs whose uuids to exclude (default: the pilot)")
    ap.add_argument("--out", default=str(config.REPO_ROOT / "data" / "pilot" / "stance_val2_instances.json"))
    args = ap.parse_args()
    rnd = random.Random(args.seed)

    w2v = pv.load_dictionary(pv.DICT_FILE)
    v2w = {v: set() for v in VALUES}
    for w, val in w2v.items():
        if val in v2w:
            v2w[val].add(w)

    excl = set()
    for f in args.exclude:
        p = pathlib.Path(f)
        if p.exists():
            for inst in json.loads(p.read_text()).get("instances", []):
                excl.add(inst["uuid"][:8])

    rows = list(csv.DictReader(open(bsp.SCORES)))
    instances = []
    for v in VALUES:
        col = "aps_" + v
        for pole, bins in POLES.items():
            cands = [r for r in rows if r["mbfc_bin"] in bins
                     and float(r[col]) > 0 and r["uuid"][:8] not in excl]
            rnd.shuffle(cands)
            taken = 0
            for r in cands:
                if taken >= args.n_per_cell:
                    break
                fp = bsp.FULLTEXT / (r["uuid"] + ".txt")
                if not fp.exists():
                    continue
                lines = fp.read_text(encoding="utf-8").split("\n")
                hits = []  # (line_idx, [value-words in it])
                for i, ln in enumerate(lines):
                    wc = len(ln.split())
                    if not (25 <= wc <= 90) or bsp.SKIP.search(ln):
                        continue
                    vw = sorted(set(pv.TOKEN_RE.findall(ln.lower())) & v2w[v])
                    if vw:
                        hits.append((i, vw))
                if not hits:
                    continue
                i, vw = rnd.choice(hits)
                instances.append({"uuid": r["uuid"], "value": v, "word": rnd.choice(vw),
                                  "pole": pole, "para_idx": i, "issue": r["issue"]})
                taken += 1

    out = {"_about": "Representative held-out validation set for the stance audit (random value-words, "
                     "not oversampled). References only; build_stance_pilot pulls text via para_idx.",
           "seed": args.seed, "n_per_cell": args.n_per_cell, "instances": instances}
    outp = pathlib.Path(args.out)
    if not outp.is_absolute():
        outp = config.REPO_ROOT / outp
    outp.write_text(json.dumps(out, indent=1))
    from collections import Counter
    by = Counter((x["value"], x["pole"]) for x in instances)
    print(f"[sample] wrote {outp.relative_to(config.REPO_ROOT)}  ({len(instances)} instances)")
    for v in VALUES:
        print("  " + v.ljust(13) + " ".join(f"{p}={by[(v,p)]}" for p in POLES))


if __name__ == "__main__":
    main()
