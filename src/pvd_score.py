"""
pvd_score.py — the values arm of the SURG pipeline.

Scores every retrieved article on the 10 Schwartz values using the Personal
Values Dictionary (Ponizovskiy et al. 2020, refined). Pure dictionary count:
NO LLM, no API, deterministic. See `6.18 - PVD Values Track Build Brief.md`.

Two measures per value (config.SCHEMA_VALUE_SCORES):
  - APS (Absolute Prevalence Score) = value_word_count / total_word_count.  [secondary]
  - RES (Relative Emphasis Score)   = APS_v - mean(APS over all 10 values).  [PRIMARY]
    Mean-centered / ipsatized -> isolates which values an article emphasizes
    relative to its own value-talk baseline.

LOCKED decisions (brief §"LOCKED decisions"):
  1. Dictionary of record: data/reference/ponizovskiy_2020_pvd_refined.dic
     (1,068 words, 0 wildcards, 0 multi-category). Do NOT reintroduce virtus.
  2. Scored on the WHOLE article text (counts are additive).
  3. APS + RES as above; RES primary.
  4. Exact word-form matching, NO stemming (dict is all full forms; exact match
     preserves the published validation). Lemmatization is a sensitivity check only.
  5. No LLM / no external calls.

TOKENIZATION (pinned — main correctness risk): lowercase the text, then extract
maximal runs of [a-z]. Every dictionary word is pure lowercase a-z (verified:
0 words contain a hyphen/apostrophe/digit), so apostrophes and hyphens act as
token boundaries at zero cost to dictionary recall ("don't"->don,t; none in dict).
Digits and punctuation are dropped. This is the headline tokenizer.

Idempotent: a full re-scan overwrites data/processed/pvd_scores.csv. Re-run as-is
after Tier-2 adds more texts to data/processed/fulltext/.

Usage:
    python src/pvd_score.py                 # score all retrieved articles + report
    python src/pvd_score.py --limit 2000    # quick smoke test on a subset
"""
from __future__ import annotations

import argparse
import pathlib
import re
import sys
from collections import Counter

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

# --------------------------------------------------------------------------- #
# Paths (the live scraper layout; config.py predates data/processed/).
# --------------------------------------------------------------------------- #
PROCESSED = config.REPO_ROOT / "data" / "processed"
FULLTEXT_DIR = PROCESSED / "fulltext"
SCRAPE_STATUS_CSV = PROCESSED / "scrape_status.csv"      # uuid -> mbfc_bin (ledger)
CORPUS_LIST_CSV = PROCESSED / "corpus_scrape_list.csv"   # uuid -> date/issue/outlet
DICT_FILE = config.DATA_REFERENCE / "ponizovskiy_2020_pvd_refined.dic"

OUT_SCORES = PROCESSED / "pvd_scores.csv"
OUT_REPORT = config.OUTPUTS_REPORTS / "pvd_scores.txt"

# Dictionary category number -> canonical config.SCHWARTZ_VALUES name (brief §parsing).
CODE_TO_VALUE = {
    "SE": "security", "CO": "conformity", "TR": "tradition",
    "BE": "benevolence", "UN": "universalism", "SD": "self_direction",
    "ST": "stimulation", "HE": "hedonism", "AC": "achievement", "PO": "power",
}

TOKEN_RE = re.compile(r"[a-z]+")


# --------------------------------------------------------------------------- #
# 1. Dictionary
# --------------------------------------------------------------------------- #
def load_dictionary(path: pathlib.Path) -> dict[str, str]:
    """Parse a LIWC .dic into {word -> canonical value}.

    Format: a header bracketed by two '%' lines maps category number -> Values_XX;
    subsequent rows are `word<TAB>number`. We require exactly one category per word
    (the PVD refined dict has 0 multi-category words) and zero wildcards.
    """
    num_to_value: dict[str, str] = {}
    word_to_value: dict[str, str] = {}
    pct_seen = 0

    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line == "%":
            pct_seen += 1
            continue
        parts = line.split("\t")
        if pct_seen < 2:
            # Inside the header block: `num <TAB> Values_XX`.
            num, label = parts[0], parts[1]
            code = label.split("_", 1)[1]          # Values_SE -> SE
            num_to_value[num] = CODE_TO_VALUE[code]
        else:
            # Word rows: `word <TAB> num` (refined dict: exactly one category).
            word, num = parts[0].lower(), parts[1]
            if "*" in word:
                raise ValueError(f"unexpected wildcard in dict: {word!r}")
            word_to_value[word] = num_to_value[num]

    # Sanity against the brief's locked figures.
    assert len(num_to_value) == 10, f"expected 10 categories, got {len(num_to_value)}"
    assert set(num_to_value.values()) == set(config.SCHWARTZ_VALUES), "value set mismatch"
    assert len(word_to_value) == 1068, f"expected 1068 words, got {len(word_to_value)}"
    return word_to_value


# --------------------------------------------------------------------------- #
# 2. Score one article
# --------------------------------------------------------------------------- #
def score_text(text: str, word_to_value: dict[str, str]) -> tuple[dict[str, float], dict[str, float], int, int]:
    """Return (aps, res, total_words, value_words) for one article.

    aps[v] = count_v / W ; res[v] = aps[v] - mean(aps over the 10 values).
    Guards W == 0 (and articles with no value words -> all-zero APS -> all-zero RES).
    """
    tokens = TOKEN_RE.findall(text.lower())
    total = len(tokens)

    counts: Counter[str] = Counter()
    for tok in tokens:
        v = word_to_value.get(tok)
        if v is not None:
            counts[v] += 1

    if total == 0:
        aps = {v: 0.0 for v in config.SCHWARTZ_VALUES}
        return aps, dict(aps), 0, 0

    aps = {v: counts[v] / total for v in config.SCHWARTZ_VALUES}
    mean_aps = sum(aps.values()) / len(config.SCHWARTZ_VALUES)
    res = {v: aps[v] - mean_aps for v in config.SCHWARTZ_VALUES}
    return aps, res, total, sum(counts.values())


# --------------------------------------------------------------------------- #
# 3. Score the corpus
# --------------------------------------------------------------------------- #
def score_corpus(word_to_value: dict[str, str], limit: int | None = None) -> pd.DataFrame:
    files = sorted(FULLTEXT_DIR.glob("*.txt"))
    if limit:
        files = files[:limit]
    n = len(files)
    print(f"[pvd] scoring {n:,} articles from {FULLTEXT_DIR}")

    rows = []
    for i, fp in enumerate(files, 1):
        text = fp.read_text(encoding="utf-8", errors="replace")
        aps, res, total, value_words = score_text(text, word_to_value)
        row = {"uuid": fp.stem, "total_words": total, "value_words": value_words}
        row.update({f"aps_{v}": aps[v] for v in config.SCHWARTZ_VALUES})
        row.update({f"res_{v}": res[v] for v in config.SCHWARTZ_VALUES})
        rows.append(row)
        if i % 20000 == 0:
            print(f"[pvd]   {i:,}/{n:,}")

    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- #
# 4. Join metadata (mbfc_bin, issue, date, outlet)
# --------------------------------------------------------------------------- #
def join_metadata(scores: pd.DataFrame) -> pd.DataFrame:
    # mbfc_bin from the scrape ledger.
    status = pd.read_csv(SCRAPE_STATUS_CSV, usecols=["uuid", "mbfc_bin", "domain"])
    out = scores.merge(status, on="uuid", how="left")

    # date / issue / outlet from the corpus list (read only the columns we need).
    usecols = ["uuid", "date", "source.publisher", "source.domain",
               "issue_immigration", "issue_reproductive", "issue_lgbtq"]
    meta = pd.read_csv(CORPUS_LIST_CSV, usecols=usecols)

    # Collapse the three one-hot issue flags into a single label (";"-joined if multi).
    issue_map = {"issue_immigration": "immigration",
                 "issue_reproductive": "reproductive_rights",
                 "issue_lgbtq": "lgbtq"}

    def _issue(r):
        hits = [name for col, name in issue_map.items() if bool(r[col])]
        return ";".join(hits) if hits else "none"

    meta["issue"] = meta.apply(_issue, axis=1)
    meta["outlet"] = meta["source.publisher"].fillna(meta["source.domain"])
    meta = meta[["uuid", "date", "issue", "outlet"]]

    return out.merge(meta, on="uuid", how="left")


# --------------------------------------------------------------------------- #
# 5. Report + known-groups decision gate
# --------------------------------------------------------------------------- #
def write_report(df: pd.DataFrame) -> str:
    n = len(df)
    zero_w = int((df["total_words"] == 0).sum())
    zero_val = int((df["value_words"] == 0).sum())
    med_val = df["value_words"].median()
    med_words = df["total_words"].median()

    lines: list[str] = []
    add = lines.append
    add("PVD VALUES TRACK — SCORING REPORT")
    add("=" * 72)
    add(f"articles scored ............. {n:,}")
    add(f"median total words/article .. {med_words:,.0f}")
    add(f"median value-words/article .. {med_val:,.0f}")
    add(f"articles with W == 0 ........ {zero_w:,} ({zero_w/n:.2%})")
    add(f"articles with 0 value-words . {zero_val:,} ({zero_val/n:.2%})")
    add("")
    add("Tokenizer: lowercase -> [a-z]+ runs (apostrophes/hyphens are boundaries).")
    add("Matching:  exact word-form, no stemming (dict = full forms, 0 wildcards).")
    add("")

    # Per-value corpus frequency + mean APS.
    add("PER-VALUE FREQUENCY (whole corpus)")
    add("-" * 72)
    add(f"{'value':<16}{'total hits':>14}{'mean APS':>14}{'mean RES':>14}")
    for v in config.SCHWARTZ_VALUES:
        hits = int((df[f"aps_{v}"] * df["total_words"]).round().sum())
        add(f"{v:<16}{hits:>14,}{df[f'aps_{v}'].mean():>14.5f}{df[f'res_{v}'].mean():>14.6f}")
    add("")

    # --- Known-groups decision gate ---
    add("KNOWN-GROUPS DECISION GATE  (mean RES by MBFC bin)")
    add("-" * 72)
    add("Prediction: L/LC -> higher universalism & benevolence;")
    add("            R/RC -> higher security & tradition.")
    add("")
    gate_vals = ["universalism", "benevolence", "security", "tradition"]
    bins = [b for b in config.IDEOLOGY_BINS if (df["mbfc_bin"] == b).any()]
    header = f"{'bin':<6}{'n':>9}" + "".join(f"{v[:12]:>14}" for v in gate_vals)
    add(header)
    means = {}
    for b in bins:
        sub = df[df["mbfc_bin"] == b]
        means[b] = {v: sub[f"res_{v}"].mean() for v in gate_vals}
        add(f"{b:<6}{len(sub):>9,}" + "".join(f"{means[b][v]:>14.6f}" for v in gate_vals))
    add("")

    # Directional verdict: left cluster {L,LC} vs right cluster {R,RC}.
    left = [b for b in ("L", "LC") if b in means]
    right = [b for b in ("R", "RC") if b in means]
    if left and right:
        def cluster_mean(cluster, v):
            return sum(means[b][v] for b in cluster) / len(cluster)

        checks = [
            ("universalism", "left>right", cluster_mean(left, "universalism") > cluster_mean(right, "universalism")),
            ("benevolence", "left>right", cluster_mean(left, "benevolence") > cluster_mean(right, "benevolence")),
            ("security", "right>left", cluster_mean(right, "security") > cluster_mean(left, "security")),
            ("tradition", "right>left", cluster_mean(right, "tradition") > cluster_mean(left, "tradition")),
        ]
        add("DIRECTIONAL CHECK  (left={L,LC} vs right={R,RC} cluster means)")
        for v, direction, ok in checks:
            add(f"  {v:<14}{direction:<12}{'PASS' if ok else 'FAIL'}")
        n_pass = sum(ok for *_, ok in checks)
        verdict = "VALIDATED" if n_pass == 4 else ("PARTIAL" if n_pass >= 2 else "FAILED")
        add("")
        add(f"GATE VERDICT: {n_pass}/4 predictions hold -> {verdict}")
        if n_pass < 4:
            add("  -> debug matching/tokenization/preprocessing before scaling (brief §gate).")
    else:
        add("DIRECTIONAL CHECK skipped: need both a left ({L,LC}) and right ({R,RC}) bin present.")

    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- #
def main() -> None:
    ap = argparse.ArgumentParser(description="PVD values scorer (deterministic, no LLM).")
    ap.add_argument("--limit", type=int, default=None, help="score only the first N articles (smoke test)")
    ap.add_argument("--out", type=pathlib.Path, default=OUT_SCORES, help="output scores CSV")
    args = ap.parse_args()

    config.ensure_data_dirs()
    word_to_value = load_dictionary(DICT_FILE)
    print(f"[pvd] dictionary: {len(word_to_value):,} words -> {len(set(word_to_value.values()))} values")

    scores = score_corpus(word_to_value, limit=args.limit)
    scores = join_metadata(scores)

    # Column order: identity + provenance, then the locked schema.
    lead = ["uuid", "mbfc_bin", "issue", "date", "outlet", "total_words", "value_words"]
    scores = scores[lead + list(config.SCHEMA_VALUE_SCORES)]
    scores.to_csv(args.out, index=False)
    print(f"[pvd] wrote {len(scores):,} rows -> {args.out}")

    report = write_report(scores)
    OUT_REPORT.write_text(report, encoding="utf-8")
    print(f"[pvd] wrote report -> {OUT_REPORT}")
    print()
    print(report)


if __name__ == "__main__":
    main()
