"""
pvd_lemma_check.py — morphological-robustness check for the PVD scoring.

The headline PVD uses EXACT word-form matching (the dictionary is all full forms;
this preserves Ponizovskiy's published validation). Risk: results could hinge on
morphology — the dict has "rights" but maybe misses "right", "protects",
"protecting", etc., and if those misses correlate with pole, the known-groups
result could be an artifact.

This check re-scores a large random sample with **Snowball stemming** applied to
BOTH the dictionary and the text (a stricter collapse than lemmatization — if the
result survives stemming it survives the gentler lemmatizer), then asks:
  (1) does per-article RES correlate with the exact-match RES (robust if r high)?
  (2) does the known-groups direction (LEFT-RIGHT per headline value) hold?

Writes outputs/reports/pvd_lemma_check.txt.

Usage:  python src/pvd_lemma_check.py            # 50k-article sample, seed 42
        python src/pvd_lemma_check.py --sample 0 # full corpus
"""
from __future__ import annotations

import argparse
import csv
import pathlib
import random
import sys

import numpy as np
from nltk.stem import SnowballStemmer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402
import pvd_score as pv  # load_dictionary, DICT_FILE, TOKEN_RE  # noqa: E402

SCORES = config.REPO_ROOT / "data" / "processed" / "pvd_scores.csv"
FULLTEXT = config.REPO_ROOT / "data" / "processed" / "fulltext"
OUT = config.OUTPUTS_REPORTS / "pvd_lemma_check.txt"
VALUES = ["self_direction", "stimulation", "hedonism", "achievement", "power",
          "security", "conformity", "tradition", "benevolence", "universalism"]
HEAD = ["universalism", "benevolence", "security", "tradition"]
LEFT, RIGHT = {"L", "LC"}, {"R", "RC"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=50000, help="0 = full corpus")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    stem = SnowballStemmer("english").stem
    cache = {}

    def st(tok):
        s = cache.get(tok)
        if s is None:
            s = cache[tok] = stem(tok)
        return s

    # stem the dictionary; drop stems that collapse two DIFFERENT values (ambiguous)
    w2v = pv.load_dictionary(pv.DICT_FILE)
    stem2v, clash = {}, 0
    for w, v in w2v.items():
        sv = st(w)
        if sv not in stem2v:
            stem2v[sv] = v
        elif stem2v[sv] is not None and stem2v[sv] != v:
            stem2v[sv] = None  # collapses two different values -> ambiguous, drop
            clash += 1
    stem2v = {k: v for k, v in stem2v.items() if v is not None}

    # rows to score: uuid + bin + exact res_* (for comparison)
    rows = []
    with open(SCORES) as f:
        for r in csv.DictReader(f):
            rows.append(r)
    if args.sample:
        random.Random(args.seed).shuffle(rows)
        rows = rows[:args.sample]

    vi = {v: i for i, v in enumerate(VALUES)}
    stem_res = {v: [] for v in VALUES}
    exact_res = {v: [] for v in VALUES}
    poles = []
    extra_match = 0
    exact_match = 0
    n = 0
    for r in rows:
        fp = FULLTEXT / (r["uuid"] + ".txt")
        if not fp.exists():
            continue
        toks = pv.TOKEN_RE.findall(fp.read_text(encoding="utf-8").lower())
        W = len(toks)
        if W == 0:
            continue
        cnt = np.zeros(len(VALUES))
        em = 0
        for t in toks:
            v = stem2v.get(st(t))
            if v is not None:
                cnt[vi[v]] += 1
                if t in w2v:
                    em += 1
        aps = cnt / W
        res = aps - aps.mean()
        for v in VALUES:
            stem_res[v].append(res[vi[v]])
            exact_res[v].append(float(r["res_" + v]))
        poles.append("L" if r["mbfc_bin"] in LEFT else ("R" if r["mbfc_bin"] in RIGHT else "X"))
        extra_match += cnt.sum() - em
        exact_match += em
        n += 1

    poles = np.array(poles)
    P = []
    P.append("PVD MORPHOLOGICAL-ROBUSTNESS CHECK (Snowball stemming vs exact-match)")
    P.append(f"sample n={n:,} articles{' (full corpus)' if not args.sample else f' (random, seed {args.seed})'}")
    P.append(f"dictionary: {len(w2v)} exact forms -> {len(stem2v)} stems ({clash} dropped as cross-value ambiguous)")
    P.append(f"value-word matches: exact-form {exact_match:,}; stemming adds {extra_match:,.0f} "
             f"(+{extra_match/exact_match*100:.1f}% more hits)\n")

    P.append("== PER-VALUE CORRELATION (exact RES vs stemmed RES, across articles) ==")
    for v in VALUES:
        rr = np.corrcoef(exact_res[v], stem_res[v])[0, 1]
        P.append(f"  {v:15} r = {rr:.3f}")

    P.append("\n== KNOWN-GROUPS DIRECTION under stemming (mean RES diff LEFT-RIGHT; headline values) ==")
    P.append(f"  {'value':15}{'exact diff':>13}{'stemmed diff':>14}  same sign?")
    for v in HEAD:
        sr = np.array(stem_res[v]); er = np.array(exact_res[v])
        sd = sr[poles == "L"].mean() - sr[poles == "R"].mean()
        ed = er[poles == "L"].mean() - er[poles == "R"].mean()
        P.append(f"  {v:15}{ed:>+13.5f}{sd:>+14.5f}  {'✓' if (sd > 0) == (ed > 0) else '✗'}")
    P.append("\n  Robust if correlations are high (≈0.9+) and all headline directions preserved — i.e. the")
    P.append("  exact-match choice is not driving the result; stemming only adds variant hits, leaving the")
    P.append("  partisan structure intact.")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(P) + "\n")
    print("\n".join(P))
    print(f"\n[pvd-lemma] wrote {OUT.relative_to(config.REPO_ROOT)}")


if __name__ == "__main__":
    main()
