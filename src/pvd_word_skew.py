"""
pvd_word_skew.py — per-WORD left/right lean for the PVD values dictionary.

The values arm (`pvd_score.py`) validated at the VALUE level (10 Schwartz values,
known-groups gate 4/4). This script goes granular: for every one of the 1,068
dictionary words it measures how much the word skews left vs. right across the
corpus, so we can see *which specific words* drive each value's partisan signal.

Method (deterministic, no LLM):
  - Group outlets: left = {L, LC}, right = {R, RC}. LB (least-biased) is excluded
    from the axis (same left/right split as the known-groups gate).
  - Re-scan data/processed/fulltext/, tally each dictionary word's occurrences and
    total tokens per side (same tokenizer as pvd_score: lowercase -> [a-z]+ runs).
  - Per word, two complementary measures:
      * log2_ratio = log2( rate_left_per_million / rate_right_per_million )   [+0.5 smoothing]
        Interpretable: +1 => the left uses the word ~2x as often per word written.
      * z_logodds  = Monroe et al. (2008) "Fightin' Words" weighted log-odds with
        an informative-symmetric Dirichlet prior over the 1,068-word value vocabulary.
        Robust to rare-word noise; sign = direction (+ left, - right), |z| ~ reliability.

Outputs:
  - outputs/tables/pvd_word_skew.csv  (full table, one row per dictionary word)
  - outputs/figures/pvd_word_skew.json (compact array for the interactive viz)

Idempotent full re-scan; re-run after Tier-2.

Usage:
    python src/pvd_word_skew.py
    python src/pvd_word_skew.py --limit 5000   # smoke test
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
from collections import Counter

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402
# Reuse the locked dictionary loader + tokenizer so word-level matches article-level.
from pvd_score import (  # noqa: E402
    DICT_FILE, FULLTEXT_DIR, SCRAPE_STATUS_CSV, TOKEN_RE, load_dictionary,
)

# Short value codes for compact output (inverse of pvd_score.CODE_TO_VALUE).
VALUE_TO_CODE = {
    "security": "SE", "conformity": "CO", "tradition": "TR", "benevolence": "BE",
    "universalism": "UN", "self_direction": "SD", "stimulation": "ST",
    "hedonism": "HE", "achievement": "AC", "power": "PO",
}

GROUP_OF_BIN = {"L": "left", "LC": "left", "R": "right", "RC": "right"}  # LB excluded

OUT_CSV = config.OUTPUTS_TABLES / "pvd_word_skew.csv"
OUT_JSON = config.OUTPUTS_FIGURES / "pvd_word_skew.json"

PRIOR_ALPHA = 0.5   # symmetric Dirichlet prior mass per word (Jeffreys); V = 1068


def tally(word_to_value: dict[str, str], limit: int | None) -> tuple[dict, dict]:
    """Return (counts, tokens): counts[grp] -> Counter(word->n), tokens[grp] -> int."""
    status = pd.read_csv(SCRAPE_STATUS_CSV, usecols=["uuid", "mbfc_bin"])
    uuid2grp = {u: GROUP_OF_BIN.get(b) for u, b in zip(status.uuid, status.mbfc_bin)}

    counts = {"left": Counter(), "right": Counter()}
    tokens = {"left": 0, "right": 0}

    files = sorted(FULLTEXT_DIR.glob("*.txt"))
    if limit:
        files = files[:limit]
    n = len(files)
    print(f"[skew] scanning {n:,} articles (left={{L,LC}}, right={{R,RC}}, LB excluded)")

    for i, fp in enumerate(files, 1):
        grp = uuid2grp.get(fp.stem)
        if grp is None:
            continue
        toks = TOKEN_RE.findall(fp.read_text(encoding="utf-8", errors="replace").lower())
        tokens[grp] += len(toks)
        c = counts[grp]
        for tok in toks:
            if tok in word_to_value:
                c[tok] += 1
        if i % 20000 == 0:
            print(f"[skew]   {i:,}/{n:,}")

    print(f"[skew] tokens: left={tokens['left']:,}  right={tokens['right']:,}")
    return counts, tokens


def compute(word_to_value: dict[str, str], counts: dict, tokens: dict) -> pd.DataFrame:
    cl_tot, cr_tot = tokens["left"], tokens["right"]
    # Dirichlet prior over the value vocabulary (Monroe et al. 2008).
    V = len(word_to_value)
    a0 = PRIOR_ALPHA * V
    # n_i = total VALUE-vocabulary tokens per side (denominator for the log-odds model).
    n_left = sum(counts["left"].values())
    n_right = sum(counts["right"].values())

    rows = []
    for w, v in word_to_value.items():
        cl, cr = counts["left"][w], counts["right"][w]
        rate_l = (cl + 0.5) / cl_tot * 1e6     # per million ALL tokens (matches APS denom)
        rate_r = (cr + 0.5) / cr_tot * 1e6
        log2_ratio = math.log2(rate_l / rate_r)

        # Weighted log-odds with informative-symmetric Dirichlet prior.
        delta = (math.log((cl + PRIOR_ALPHA) / (n_left + a0 - cl - PRIOR_ALPHA))
                 - math.log((cr + PRIOR_ALPHA) / (n_right + a0 - cr - PRIOR_ALPHA)))
        var = 1.0 / (cl + PRIOR_ALPHA) + 1.0 / (cr + PRIOR_ALPHA)
        z = delta / math.sqrt(var)

        rows.append({
            "word": w, "value": v, "code": VALUE_TO_CODE[v],
            "count_left": cl, "count_right": cr, "count_total": cl + cr,
            "rate_left_pm": round(rate_l, 3), "rate_right_pm": round(rate_r, 3),
            "log2_ratio": round(log2_ratio, 4), "z_logodds": round(z, 3),
        })

    df = pd.DataFrame(rows).sort_values(["value", "z_logodds"], ascending=[True, False])
    return df.reset_index(drop=True)


def write_json(df: pd.DataFrame, tokens: dict) -> None:
    """Ultra-compact payload for the viz: raw counts + token totals only.

    The widget re-derives log2_ratio and the log-odds z from these (keeps the
    embedded payload small and the math in one place / verifiable against the CSV).
    rows = [word, value_code, count_left, count_right].
    """
    payload = {
        "meta": {"TL": tokens["left"], "TR": tokens["right"], "alpha": PRIOR_ALPHA},
        "rows": [[r.word, r.code, int(r.count_left), int(r.count_right)]
                 for r in df.itertuples()],
    }
    OUT_JSON.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")


def print_summary(df: pd.DataFrame) -> None:
    print("\nMost partisan word per value (by log-odds z):")
    print(f"{'value':<16}{'most-LEFT word':<22}{'most-RIGHT word':<22}")
    for v in config.SCHWARTZ_VALUES:
        sub = df[df.value == v]
        left_w = sub.iloc[sub.z_logodds.values.argmax()]
        right_w = sub.iloc[sub.z_logodds.values.argmin()]
        print(f"{v:<16}{left_w.word + f' (z={left_w.z_logodds:+.1f})':<22}"
              f"{right_w.word + f' (z={right_w.z_logodds:+.1f})':<22}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Per-word left/right skew for the PVD dictionary.")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()

    config.ensure_data_dirs()
    word_to_value = load_dictionary(DICT_FILE)
    counts, tokens = tally(word_to_value, args.limit)
    df = compute(word_to_value, counts, tokens)

    df.to_csv(OUT_CSV, index=False)
    write_json(df, tokens)
    print(f"\n[skew] wrote {len(df):,} words -> {OUT_CSV}")
    print(f"[skew] wrote viz data -> {OUT_JSON}")
    print_summary(df)


if __name__ == "__main__":
    main()
