#!/usr/bin/env python3
"""
EDA / inventory profiler for the NewsWhip 2023-2025 corpus.

The engagement filter, issue filter, and MBFC join are all "data-gated" in the
methodology -- we cannot finalize them until we have read the real schema and
distributions. This script produces those numbers without choking on the
~1.2 GB-per-file CSVs (streamed in chunks, only the columns we need).

For each (folder, year, clean/raw) file it reports:
  - row count
  - date coverage + articles/day (is it really ~5000/day? gaps?)
  - language / country sanity (NewsWhip API already filtered to en + us)
  - distinct domains + top domains by article count
  - MBFC match rate (what % of rows join to an ideology bin?) + bin distribution
  - FB total-engagement distribution (to design the 99%-of-daily cutoff)

Usage:
  python3 src/eda_newswhip.py --variant fb_total_engagement --years 2023 2024 2025 --kind clean
"""
import argparse
import os
from collections import Counter

import numpy as np
import pandas as pd

DATA_ROOT = "data/NewsWhip 2021-2025"
VARIANT_DIR = {
    "fb_total_engagement": "NewsWhip data (fb_total_engagement)",
    "nw_max_score": "NewsWhip data (nw_max_score)",
    "tw_count": "NewsWhip data (tw_count)",
}
MBFC_REF = "data/reference/mbfc_merged_reference.csv"

USECOLS = [
    "date", "source.domain", "source.language", "source.country_code",
    "fb_data.total_engagement_count", "tw_data.tw_count",
]


def load_mbfc():
    """domain -> mbfc_bin (and the set of all known domains)."""
    ref = pd.read_csv(MBFC_REF, dtype=str).fillna("")
    dom2bin = {}
    for _, r in ref.iterrows():
        b = r["mbfc_bin"].strip()
        if not b:
            continue
        for key in (r["reg_domain"], r["host"], r["matched_website"]):
            key = (key or "").strip().lower()
            if key:
                dom2bin.setdefault(key, b)
    return dom2bin


def file_path(variant, year, kind):
    fn = f"US_news_{year}_01_01_{year}_12_31_NewswhipCollection_{kind}.csv"
    return os.path.join(DATA_ROOT, VARIANT_DIR[variant], str(year), fn)


def profile(path, dom2bin, chunksize=200_000):
    n = 0
    dates = Counter()
    langs = Counter()
    countries = Counter()
    domains = Counter()
    bins = Counter()
    matched = 0
    fb_vals = []
    for chunk in pd.read_csv(path, usecols=USECOLS, chunksize=chunksize,
                             dtype=str, on_bad_lines="skip", engine="c"):
        n += len(chunk)
        dates.update(chunk["date"].dropna().tolist())
        langs.update(chunk["source.language"].dropna().tolist())
        countries.update(chunk["source.country_code"].dropna().tolist())
        dom = chunk["source.domain"].fillna("").str.strip().str.lower()
        domains.update(dom.tolist())
        b = dom.map(dom2bin)
        matched += b.notna().sum()
        bins.update(b.dropna().tolist())
        fb = pd.to_numeric(chunk["fb_data.total_engagement_count"], errors="coerce").dropna()
        fb_vals.append(fb.to_numpy())
    fb_arr = np.concatenate(fb_vals) if fb_vals else np.array([])
    return {
        "n": n, "dates": dates, "langs": langs, "countries": countries,
        "domains": domains, "bins": bins, "matched": matched, "fb": fb_arr,
    }


def fmt_report(path, s):
    L = []
    L.append(f"\n{'='*78}\n{path}\n{'='*78}")
    L.append(f"rows                : {s['n']:,}")
    if s["dates"]:
        ds = sorted(s["dates"])
        per_day = np.array(list(s["dates"].values()))
        L.append(f"date range          : {ds[0]} -> {ds[-1]}  ({len(ds)} distinct days)")
        L.append(f"articles/day        : mean {per_day.mean():.0f}  median {np.median(per_day):.0f}  "
                 f"min {per_day.min()}  max {per_day.max()}")
    L.append(f"language            : {dict(s['langs'].most_common(5))}")
    L.append(f"country_code        : {dict(s['countries'].most_common(5))}")
    L.append(f"distinct domains    : {len(s['domains']):,}")
    matched_pct = 100 * s["matched"] / s["n"] if s["n"] else 0
    L.append(f"MBFC ideology match : {s['matched']:,} / {s['n']:,} rows  ({matched_pct:.1f}%)")
    L.append(f"  bin distribution  : {dict(s['bins'].most_common())}")
    L.append("  top 15 domains    :")
    for d, c in s["domains"].most_common(15):
        b = ""  # bin lookup handled in caller if desired
        L.append(f"      {c:>9,}  {d}")
    fb = s["fb"]
    if fb.size:
        pcts = np.percentile(fb, [50, 75, 90, 95, 99, 99.9])
        L.append(f"fb_engagement       : min {fb.min():,.0f}  median {pcts[0]:,.0f}  "
                 f"p90 {pcts[2]:,.0f}  p99 {pcts[4]:,.0f}  max {fb.max():,.0f}")
        L.append(f"  zero-engagement   : {(fb==0).sum():,} rows")
        L.append(f"  total engagement  : {fb.sum():,.0f}")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="fb_total_engagement", choices=list(VARIANT_DIR))
    ap.add_argument("--years", nargs="+", default=["2023", "2024", "2025"])
    ap.add_argument("--kind", default="clean", choices=["clean", "raw"])
    ap.add_argument("--out", default="outputs/reports/newswhip_eda.txt")
    args = ap.parse_args()

    print("loading MBFC reference ...")
    dom2bin = load_mbfc()
    print(f"  {len(dom2bin):,} domains with an ideology bin")

    reports = [f"NewsWhip EDA  |  variant={args.variant}  kind={args.kind}",
               f"MBFC ref: {len(dom2bin):,} ideology-binned domains"]
    for y in args.years:
        p = file_path(args.variant, y, args.kind)
        if not os.path.exists(p):
            reports.append(f"\n!! MISSING: {p}")
            continue
        print(f"profiling {p} ...")
        s = profile(p, dom2bin)
        rep = fmt_report(p, s)
        print(rep)
        reports.append(rep)

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as f:
        f.write("\n".join(reports) + "\n")
    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
