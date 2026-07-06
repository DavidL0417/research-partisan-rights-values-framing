"""
rights_word_skew.py — per-WORD partisan lean of rights-claim language (the
rights-arm sibling of pvd_word_skew.py).

Unit: the words inside the classifier's EVIDENCE SPANS — the verbatim quotes
that anchor each family label — from the Stage-1 preview slice (pooled waves
via rights_slice_data.load_slice(); 15,549 random paragraphs). Evidence spans
are the rights analog of PVD dictionary hits: the exact language a rights
claim rides on. Labels whose evidence failed the paragraph-unit guard are
EXCLUDED. The pooled allocation is not flat across cells, but every statistic
here is RATE-based per pole (per-million-token rates; Monroe log-odds on pole
totals), so unequal cell sizes don't bias the lean.

For each (word, family): counts by outlet pole (left={L,LC}, right={R,RC}),
log2 rate-ratio (+0.5 smoothing) and Monroe et al. (2008) weighted log-odds z
— same statistics as the PVD figure, so the pages read identically.

Single pass emits 4 scopes: whole slice + per-issue.

Writes  outputs/tables/rights_word_skew[_<scope>].csv
        outputs/figures/rights_word_skew[_<scope>].json   (consumed by
        build_rights_word_html.py; schema matches pvd_word_skew.json)

Usage:
    python src/rights_word_skew.py            # min word count 5 per family
"""
from __future__ import annotations

import csv
import json
import math
import pathlib
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

SLICE_DIR = config.REPO_ROOT / "data" / "processed" / "rights_slice"
TABLES = config.REPO_ROOT / "outputs" / "tables"
FIGJSON = config.REPO_ROOT / "outputs" / "figures"

TOKEN_RE = re.compile(r"[a-z]+")
ALPHA = 0.5
MIN_COUNT = 5  # min left+right occurrences for a (word, family) row

STOP = set("""a an and are as at be been but by can could did do does for from had has have he her his
i if in into is it its me my not of on or our she so than that the their them then there these they
this those to was we were what when which who will with would you your s t re ve ll don didn doesn
isn aren wasn weren won said say says according also more most other others such may might must
should shall us him hers theirs ours mine yours out up down over under after before while during
between against about above below both each few any all some no nor only own same too very just
because until again further once here now new old get got one two three""".split())


def main():
    from rights_slice_data import load_slice
    data = load_slice()  # all pooled waves

    scopes = ["all"] + list(config.ISSUES)
    counts = {s: defaultdict(Counter) for s in scopes}   # scope -> (word,family) -> {L,R}
    tok_tot = {s: Counter() for s in scopes}             # scope -> pole token totals
    n_labels = {s: 0 for s in scopes}
    n_paras = {s: 0 for s in scopes}

    for r in data:
        pole, issue = r["pole"], r["issue"]
        for s in ("all", issue):
            n_paras[s] += 1
        for fam, v in r["families"].items():
            if not isinstance(v, dict) or v.get("evidence_in_para") is False:
                continue  # unit-guard: evidence not from the paragraph
            words = [w for w in TOKEN_RE.findall((v.get("evidence") or "").lower())
                     if len(w) >= 3 and w not in STOP]
            if not words:
                continue
            for s in ("all", issue):
                n_labels[s] += 1
                tok_tot[s][pole] += len(words)
                for w in set(words):  # per-span dedup: a span votes once per word
                    counts[s][(w, fam)][pole] += 1

    for scope in scopes:
        rows = []
        TL, TR = tok_tot[scope]["left"], tok_tot[scope]["right"]
        nL = sum(c["left"] for c in counts[scope].values())
        nR = sum(c["right"] for c in counts[scope].values())
        kept = {k: c for k, c in counts[scope].items()
                if c["left"] + c["right"] >= MIN_COUNT}
        a0 = ALPHA * max(len(kept), 1)
        for (w, fam), c in sorted(kept.items(), key=lambda kv: -(kv[1]["left"] + kv[1]["right"])):
            l, r = c["left"], c["right"]
            rl, rr = (l + .5) / TL * 1e6, (r + .5) / TR * 1e6
            lr = math.log2(rl / rr)
            delta = (math.log((l + ALPHA) / (nL + a0 - l - ALPHA))
                     - math.log((r + ALPHA) / (nR + a0 - r - ALPHA)))
            z = delta / math.sqrt(1 / (l + ALPHA) + 1 / (r + ALPHA))
            rows.append([w, fam, l, r, l + r, round(rl, 3), round(rr, 3),
                         round(lr, 4), round(z, 3)])

        suffix = "" if scope == "all" else f"_{scope}"
        TABLES.mkdir(parents=True, exist_ok=True)
        with open(TABLES / f"rights_word_skew{suffix}.csv", "w", newline="") as f:
            wcsv = csv.writer(f)
            wcsv.writerow(["word", "family", "count_left", "count_right", "count_total",
                           "rate_left_pm", "rate_right_pm", "log2_ratio", "z_logodds"])
            wcsv.writerows(rows)
        (FIGJSON / f"rights_word_skew{suffix}.json").write_text(json.dumps(
            {"meta": {"TL": TL, "TR": TR, "alpha": ALPHA, "N": n_paras[scope],
                      "n_labels": n_labels[scope], "min_count": MIN_COUNT},
             "rows": [[w, fam, l, r] for w, fam, l, r, *_ in rows]},
            separators=(",", ":")))
        print(f"[skew] {scope:20} {len(rows):4} (word,family) rows  "
              f"({n_labels[scope]:,} clean labels, {TL + TR:,} tokens)")


if __name__ == "__main__":
    main()
