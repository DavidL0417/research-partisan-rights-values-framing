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

Scopes (one set of outputs each, all from a single pass):
  - all                  whole corpus
  - immigration          articles tagged issue_immigration
  - reproductive_rights  articles tagged issue_reproductive
  - lgbtq                articles tagged issue_lgbtq
  (an article counts in every issue it is tagged with; multi-issue articles
  appear in more than one slice.)

Outputs (per scope; "all" keeps the bare filenames):
  - outputs/tables/pvd_word_skew[_<scope>].csv   (full table, one row per word)
  - outputs/figures/pvd_word_skew[_<scope>].json (compact array for the viz)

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
    CORPUS_LIST_CSV, DICT_FILE, FULLTEXT_DIR, SCRAPE_STATUS_CSV, TOKEN_RE, load_dictionary,
)

# Short value codes for compact output (inverse of pvd_score.CODE_TO_VALUE).
VALUE_TO_CODE = {
    "security": "SE", "conformity": "CO", "tradition": "TR", "benevolence": "BE",
    "universalism": "UN", "self_direction": "SD", "stimulation": "ST",
    "hedonism": "HE", "achievement": "AC", "power": "PO",
}

GROUP_OF_BIN = {"L": "left", "LC": "left", "R": "right", "RC": "right"}  # LB excluded

# Scope = the corpus slice scored. "all" = whole corpus; the rest are per-issue
# (an article counts in every issue it is tagged with). Issue label -> one-hot column.
ISSUE_COLS = {
    "immigration": "issue_immigration",
    "reproductive_rights": "issue_reproductive",
    "lgbtq": "issue_lgbtq",
}
SCOPE_ALL = "all"
SCOPES = [SCOPE_ALL] + list(ISSUE_COLS)

PRIOR_ALPHA = 0.5   # symmetric Dirichlet prior mass per word (Jeffreys); V = 1068


def out_paths(scope: str) -> tuple[pathlib.Path, pathlib.Path]:
    """CSV + JSON output paths for a scope ('all' keeps the bare filenames)."""
    suffix = "" if scope == SCOPE_ALL else f"_{scope}"
    return (config.OUTPUTS_TABLES / f"pvd_word_skew{suffix}.csv",
            config.OUTPUTS_FIGURES / f"pvd_word_skew{suffix}.json")


def tally(word_to_value: dict[str, str], limit: int | None) -> tuple[dict, dict, dict]:
    """Single pass producing per-scope tallies.

    Returns (counts, tokens, n_articles) where counts[scope][grp] -> Counter,
    tokens[scope][grp] -> int, n_articles[scope] -> int.
    """
    status = pd.read_csv(SCRAPE_STATUS_CSV, usecols=["uuid", "mbfc_bin"])
    uuid2grp = {u: GROUP_OF_BIN.get(b) for u, b in zip(status.uuid, status.mbfc_bin)}

    # uuid -> tuple of issue labels it is tagged with (from the one-hot flags).
    meta = pd.read_csv(CORPUS_LIST_CSV, usecols=["uuid", *ISSUE_COLS.values()])
    uuid2issues: dict[str, tuple[str, ...]] = {}
    for row in meta.itertuples(index=False):
        u = row[0]
        issues = tuple(lbl for lbl, col in ISSUE_COLS.items()
                       if bool(getattr(row, col)))
        if issues:
            uuid2issues[u] = issues

    counts = {s: {"left": Counter(), "right": Counter()} for s in SCOPES}
    tokens = {s: {"left": 0, "right": 0} for s in SCOPES}
    n_articles = {s: 0 for s in SCOPES}

    files = sorted(FULLTEXT_DIR.glob("*.txt"))
    if limit:
        files = files[:limit]
    n = len(files)
    print(f"[skew] scanning {n:,} articles (left={{L,LC}}, right={{R,RC}}, LB excluded)")
    print(f"[skew] scopes: {', '.join(SCOPES)}")

    for i, fp in enumerate(files, 1):
        grp = uuid2grp.get(fp.stem)
        if grp is None:
            continue
        toks = TOKEN_RE.findall(fp.read_text(encoding="utf-8", errors="replace").lower())
        wc = Counter(t for t in toks if t in word_to_value)   # count once per article
        scopes = (SCOPE_ALL, *uuid2issues.get(fp.stem, ()))
        for s in scopes:
            tokens[s][grp] += len(toks)
            counts[s][grp].update(wc)
            n_articles[s] += 1
        if i % 20000 == 0:
            print(f"[skew]   {i:,}/{n:,}")

    for s in SCOPES:
        print(f"[skew] {s:<20} articles={n_articles[s]:>7,}  "
              f"tokens L={tokens[s]['left']:>12,} R={tokens[s]['right']:>12,}")
    return counts, tokens, n_articles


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


def write_json(df: pd.DataFrame, tokens: dict, n_articles: int, path: pathlib.Path) -> None:
    """Ultra-compact payload for the viz: raw counts + token totals only.

    The widget re-derives log2_ratio and the log-odds z from these (keeps the
    embedded payload small and the math in one place / verifiable against the CSV).
    rows = [word, value_code, count_left, count_right].  meta.N = articles in scope.
    """
    payload = {
        "meta": {"TL": tokens["left"], "TR": tokens["right"],
                 "alpha": PRIOR_ALPHA, "N": n_articles},
        "rows": [[r.word, r.code, int(r.count_left), int(r.count_right)]
                 for r in df.itertuples()],
    }
    path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")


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
    counts, tokens, n_articles = tally(word_to_value, args.limit)

    for scope in SCOPES:
        df = compute(word_to_value, counts[scope], tokens[scope])
        csv_path, json_path = out_paths(scope)
        df.to_csv(csv_path, index=False)
        write_json(df, tokens[scope], n_articles[scope], json_path)
        print(f"\n[skew] scope={scope} ({n_articles[scope]:,} articles) -> {csv_path.name}, {json_path.name}")
        print_summary(df)


if __name__ == "__main__":
    main()
