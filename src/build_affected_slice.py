"""build_affected_slice.py — reproducible builder for the affected-party Stage-2 input.

The Stage-2 affected-party classifier runs on
``data/processed/affected_slice/instances.json``: the rights-POSITIVE paragraphs of the
pooled rights slice, each carrying its Stage-1 rights labels (family -> evidence span) so
that "whose right" is posed relative to a specific claim (codebook decision #3). That file
was originally materialised by an unscripted step; this script regenerates it deterministically
from the committed rights slice (``src/rights_slice_data.load_slice``), so the Stage-2 input is
reproducible from source rather than resting on an ad-hoc build.

A paragraph is rights-positive iff ``load_slice`` marks it ``rights_negative == False`` (>= 1
real family with evidence). The output schema matches what the classifier expects
(``resolve_instances`` / ``user_msg`` in ``affected_party_llm.py``):
``{uuid, para_idx, issue, pole, kind, stage1{family:{evidence, confidence, evidence_in_para}}}``.
The (retracted) stance field is dropped, matching the committed file.

Default is VERIFY: rebuild in memory, compare against the committed ``instances.json`` at the
(uuid, para_idx) + family-set level, and report any drift WITHOUT touching the file (the slice
was already classified against it). Pass ``--write`` to (re)materialise it.

Usage:
    python src/build_affected_slice.py            # verify the committed file reproduces
    python src/build_affected_slice.py --write    # (re)write instances.json from source
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402
from rights_slice_data import load_slice  # noqa: E402

SLICE_DIR = config.REPO_ROOT / "data" / "processed" / "affected_slice"
OUT = SLICE_DIR / "instances.json"
STAGE1_FIELDS = ("evidence", "confidence", "evidence_in_para")  # drop the retracted stance field


def build():
    """Rights-positive paragraphs of the pooled rights slice, in load_slice order."""
    insts = []
    for r in load_slice():
        if r["rights_negative"]:
            continue  # rights-negative: no claim, so "whose right" is undefined
        stage1 = {fam: {k: d.get(k) for k in STAGE1_FIELDS if k in d}
                  for fam, d in r["families"].items()}
        insts.append({"uuid": r["uuid"], "para_idx": r["para_idx"], "issue": r["issue"],
                      "pole": r["pole"], "kind": "slice", "stage1": stage1})
    return insts


def verify(insts):
    if not OUT.exists():
        print(f"[build-slice] committed {OUT.name} absent — run with --write to create it")
        return False
    have = json.loads(OUT.read_text())["instances"]
    rebuilt = {(x["uuid"], x["para_idx"]): set(x["stage1"]) for x in insts}
    committed = {(x["uuid"], x["para_idx"]): set(x["stage1"]) for x in have}
    only_new = set(rebuilt) - set(committed)
    only_old = set(committed) - set(rebuilt)
    fam_mismatch = [k for k in set(rebuilt) & set(committed) if rebuilt[k] != committed[k]]
    print(f"[build-slice] rebuilt {len(rebuilt):,} vs committed {len(committed):,}")
    print(f"[build-slice]   only-in-rebuild {len(only_new)}   only-in-committed {len(only_old)}   "
          f"family-set mismatches {len(fam_mismatch)}")
    ok = not (only_new or only_old or fam_mismatch)
    print(f"[build-slice] {'MATCH — the committed slice input is reproducible from source' if ok else 'DRIFT — see above'}")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="(re)write instances.json instead of verifying")
    args = ap.parse_args()
    insts = build()
    print(f"[build-slice] rights-positive paragraphs: {len(insts):,}")
    if args.write:
        SLICE_DIR.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps({"instances": insts}, indent=1))
        print(f"[build-slice] wrote {OUT.relative_to(config.REPO_ROOT)}")
    else:
        ok = verify(insts)
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
