#!/usr/bin/env python3
"""
First-pass ISSUE SIZER for the NewsWhip corpus.

NOT the final issue classifier. NewsWhip's own `topics`/`entities` fields were
dropped at collection, so we have no topic label. This script does a transparent
keyword/regex match over headline + excerpt + keywords purely to *size* the
issue-filtered corpus (immigration / reproductive rights / LGBTQ) and, crucially,
to break it down by MBFC ideology bin -- so we can see whether each
issue x ideology cell has enough articles to analyze.

Caveats (state these when reporting):
  - Keyword matching over-counts (false positives) and under-counts (paraphrase,
    no keyword). Treat the output as an order-of-magnitude estimate, not truth.
  - Term lists below are a starting point and meant to be tuned.

Usage:
  python3 src/issue_probe.py --variant fb_total_engagement --years 2023 2024 2025
"""
import argparse
import os
import re
import warnings
from collections import Counter, defaultdict

import pandas as pd

warnings.filterwarnings("ignore")  # silence str.contains regex-group notes

DATA_ROOT = "data/NewsWhip 2021-2025"
VARIANT_DIR = {
    "fb_total_engagement": "NewsWhip data (fb_total_engagement)",
    "nw_max_score": "NewsWhip data (nw_max_score)",
    "tw_count": "NewsWhip data (tw_count)",
}
MBFC_REF = "data/reference/mbfc_merged_reference.csv"
USECOLS = ["source.domain", "headline", "excerpt", "keywords",
           "fb_data.total_engagement_count"]

# --- recall-tuned term lists v1 (word-boundary, case-insensitive via ISSUE_RE).
# Tuned 2026-06-16: added proxy terms so issue articles that name the topic only
# obliquely (Roe/Dobbs/Title 42/gender-affirming) still get caught; trimmed bare
# high-noise tokens (visa, citizenship, "the border", bare "fetal"). This is the
# generous Stage-1 RECALL screen -- false positives are fine, Stage-2 full-text
# LLM confirm provides precision. Stage-1 errs toward over-inclusion by design.
ISSUE_TERMS = {
    "immigration": [
        r"immigrant", r"immigration", r"migrant", r"migration",
        r"deport", r"mass deportation", r"asylum", r"asylum seeker",
        r"undocumented", r"illegal immigration", r"illegal alien",
        r"border patrol", r"southern border", r"border wall",
        r"border security", r"border crisis", r"sanctuary cit",
        r"daca", r"dreamers", r"green card", r"refugee",
        r"i\.?c\.?e\. (?:raid|agent)", r"immigration enforcement",
        r"title 42", r"birthright citizenship", r"remain in mexico",
        r"migrant caravan", r"customs and border", r"\bcbp\b",
        r"work visa", r"student visa", r"h-?1b",
    ],
    "reproductive": [
        r"abortion", r"anti-abortion", r"abortion ban", r"abortion pill",
        r"medication abortion", r"reproductive right", r"reproductive health",
        r"reproductive freedom", r"reproductive care", r"\broe\b", r"\bdobbs\b",
        r"pro-life", r"pro-choice", r"planned parenthood", r"contracepti",
        r"plan b\b", r"morning-after pill", r"mifepristone", r"abortifacient",
        r"heartbeat (?:law|bill)", r"six-?week ban", r"fetal personhood",
        r"fetal heartbeat", r"\bivf\b", r"comstock",
    ],
    "lgbtq": [
        r"lgbtq?", r"transgender", r"trans rights", r"trans athlete",
        r"trans youth", r"anti-trans", r"gender-affirming", r"gender affirming",
        r"gender identity", r"gender ideology", r"gender transition",
        r"gender dysphoria", r"nonbinary", r"non-binary", r"same-sex",
        r"same-sex marriage", r"gay marriage", r"marriage equality",
        r"drag queen", r"drag show", r"bathroom bill", r"don'?t say gay",
        r"puberty blocker", r"conversion therapy", r"sex change",
        r"\bqueer\b", r"pronoun",
    ],
}
ISSUE_RE = {k: re.compile("|".join(v), re.IGNORECASE) for k, v in ISSUE_TERMS.items()}


def load_mbfc():
    ref = pd.read_csv(MBFC_REF, dtype=str).fillna("")
    dom2bin = {}
    for _, r in ref.iterrows():
        b = r["mbfc_bin"].strip()
        if not b or b == "none":
            continue
        for key in (r["reg_domain"], r["host"], r["matched_website"]):
            key = (key or "").strip().lower()
            if key:
                dom2bin.setdefault(key, b)
    return dom2bin


def file_path(variant, year):
    fn = f"US_news_{year}_01_01_{year}_12_31_NewswhipCollection_clean.csv"
    return os.path.join(DATA_ROOT, VARIANT_DIR[variant], str(year), fn)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="fb_total_engagement")
    ap.add_argument("--years", nargs="+", default=["2023", "2024", "2025"])
    ap.add_argument("--out", default="outputs/reports/newswhip_issue_sizing.txt")
    args = ap.parse_args()

    dom2bin = load_mbfc()
    BINS = ["L", "LC", "LB", "RC", "R"]
    lines = [f"Issue sizing  |  variant={args.variant}  (MBFC-binned rows only)",
             "First-pass KEYWORD estimate -- over/under-counts; tune terms.\n"]

    grand = defaultdict(lambda: Counter())  # issue -> bin -> count
    grand_any = Counter()                    # bin -> any-issue count
    grand_binned = Counter()                 # bin -> total binned rows

    for y in args.years:
        p = file_path(args.variant, y)
        if not os.path.exists(p):
            lines.append(f"!! MISSING {p}")
            continue
        print(f"sizing {p} ...", flush=True)
        iss = defaultdict(lambda: Counter())
        any_iss = Counter()
        binned = Counter()
        nrows = 0
        for chunk in pd.read_csv(p, usecols=USECOLS, chunksize=200_000,
                                 dtype=str, on_bad_lines="skip"):
            nrows += len(chunk)
            print(f"  ...{y}: {nrows:,} rows", flush=True)
            dom = chunk["source.domain"].fillna("").str.strip().str.lower()
            b = dom.map(dom2bin)
            keep = b.notna()
            chunk = chunk[keep]
            b = b[keep]
            text = (chunk["headline"].fillna("") + " " +
                    chunk["excerpt"].fillna("") + " " +
                    chunk["keywords"].fillna(""))
            for bb in b.value_counts().items():
                binned[bb[0]] += bb[1]
            hit_any = pd.Series(False, index=chunk.index)
            for issue, rx in ISSUE_RE.items():
                m = text.str.contains(rx)
                hit_any = hit_any | m
                for bb, c in b[m].value_counts().items():
                    iss[issue][bb] += c
            for bb, c in b[hit_any].value_counts().items():
                any_iss[bb] += c

        lines.append(f"\n===== {y} =====")
        lines.append(f"{'issue':<14} " + " ".join(f"{bb:>8}" for bb in BINS) + f" {'TOTAL':>10}")
        for issue in ISSUE_TERMS:
            row = iss[issue]
            tot = sum(row.values())
            lines.append(f"{issue:<14} " + " ".join(f"{row.get(bb,0):>8,}" for bb in BINS) + f" {tot:>10,}")
            for bb in BINS:
                grand[issue][bb] += row.get(bb, 0)
        anyrow = any_iss
        lines.append(f"{'ANY issue':<14} " + " ".join(f"{anyrow.get(bb,0):>8,}" for bb in BINS) + f" {sum(anyrow.values()):>10,}")
        lines.append(f"{'(binned rows)':<14} " + " ".join(f"{binned.get(bb,0):>8,}" for bb in BINS) + f" {sum(binned.values()):>10,}")
        for bb in BINS:
            grand_any[bb] += anyrow.get(bb, 0)
            grand_binned[bb] += binned.get(bb, 0)

    lines.append(f"\n===== 2023-2025 TOTAL =====")
    lines.append(f"{'issue':<14} " + " ".join(f"{bb:>8}" for bb in BINS) + f" {'TOTAL':>10}")
    for issue in ISSUE_TERMS:
        row = grand[issue]
        lines.append(f"{issue:<14} " + " ".join(f"{row.get(bb,0):>8,}" for bb in BINS) + f" {sum(row.values()):>10,}")
    lines.append(f"{'ANY issue':<14} " + " ".join(f"{grand_any.get(bb,0):>8,}" for bb in BINS) + f" {sum(grand_any.values()):>10,}")
    lines.append(f"{'(binned rows)':<14} " + " ".join(f"{grand_binned.get(bb,0):>8,}" for bb in BINS) + f" {sum(grand_binned.values()):>10,}")
    anytot = sum(grand_any.values()); binnedtot = sum(grand_binned.values())
    lines.append(f"\nANY-issue share of binned corpus: {anytot:,} / {binnedtot:,} = {100*anytot/binnedtot:.1f}%")

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
