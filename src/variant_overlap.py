#!/usr/bin/env python3
"""
Measure overlap between the three NewsWhip engagement variants.

The 3 folders (fb_total_engagement / nw_max_score / tw_count) are the same daily
field ranked 3 ways, so they overlap heavily -- but each may add unique articles.
Decision (#3): is fb_total_engagement enough, or do we need the union of all three?

This streams all 3 variants x 3 years (clean files), filters to MBFC-binned rows,
runs the Stage-1 issue keyword screen (reusing issue_probe's tuned terms), and
reports overlap on (a) the whole binned corpus and (b) the issue-matched subset --
keyed by `link` (hashed to bound memory).

The decision number is: how many issue articles do nw + tw add BEYOND fb?

Usage:
  python3 src/variant_overlap.py --years 2023 2024 2025
"""
import argparse
import os

import pandas as pd

from issue_probe import load_mbfc, ISSUE_RE, file_path

VARIANTS = ["fb_total_engagement", "nw_max_score", "tw_count"]
USECOLS = ["link", "source.domain", "headline", "excerpt", "keywords"]


def scan_variant(variant, years, dom2bin):
    """Return (all_binned_link_hashes, issue_matched_link_hashes) as sets."""
    all_links, issue_links = set(), set()
    for y in years:
        p = file_path(variant, y)
        if not os.path.exists(p):
            print(f"  !! MISSING {p}", flush=True)
            continue
        n = 0
        for chunk in pd.read_csv(p, usecols=USECOLS, chunksize=200_000,
                                 dtype=str, on_bad_lines="skip"):
            n += len(chunk)
            dom = chunk["source.domain"].fillna("").str.strip().str.lower()
            keep = dom.map(dom2bin).notna()
            chunk = chunk[keep]
            link_h = chunk["link"].fillna("").map(hash)
            all_links.update(link_h.tolist())
            text = (chunk["headline"].fillna("") + " " +
                    chunk["excerpt"].fillna("") + " " +
                    chunk["keywords"].fillna(""))
            hit = pd.Series(False, index=chunk.index)
            for rx in ISSUE_RE.values():
                hit = hit | text.str.contains(rx)
            issue_links.update(link_h[hit].tolist())
            print(f"    {variant} {y}: {n:,} rows", flush=True)
    return all_links, issue_links


def report_overlap(label, sets):
    fb, nw, tw = sets["fb_total_engagement"], sets["nw_max_score"], sets["tw_count"]
    union = fb | nw | tw
    L = [f"\n===== {label} =====",
         f"fb_total_engagement : {len(fb):,}",
         f"nw_max_score        : {len(nw):,}",
         f"tw_count            : {len(tw):,}",
         f"union (all 3)       : {len(union):,}",
         f"fb ∩ nw             : {len(fb & nw):,}",
         f"fb ∩ tw             : {len(fb & tw):,}",
         f"nw ∩ tw             : {len(nw & tw):,}",
         f"nw NOT in fb        : {len(nw - fb):,}",
         f"tw NOT in fb        : {len(tw - fb):,}",
         f"(nw ∪ tw) NOT in fb : {len((nw | tw) - fb):,}"]
    extra = len((nw | tw) - fb)
    if fb:
        L.append(f">> nw+tw add {extra:,} unique beyond fb = +{100*extra/len(fb):.1f}% over fb")
        L.append(f">> fb covers {100*len(fb)/len(union):.1f}% of the 3-variant union")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs="+", default=["2023", "2024", "2025"])
    ap.add_argument("--out", default="outputs/reports/newswhip_variant_overlap.txt")
    args = ap.parse_args()

    dom2bin = load_mbfc()
    print(f"MBFC: {len(dom2bin):,} ideology-binned domains", flush=True)

    all_sets, issue_sets = {}, {}
    for v in VARIANTS:
        print(f"scanning {v} ...", flush=True)
        a, i = scan_variant(v, args.years, dom2bin)
        all_sets[v], issue_sets[v] = a, i
        print(f"  {v}: {len(a):,} binned, {len(i):,} issue", flush=True)

    out = ["NewsWhip variant-overlap report (link-keyed, MBFC-binned)",
           f"years={args.years}",
           report_overlap("WHOLE BINNED CORPUS", all_sets),
           report_overlap("ISSUE-MATCHED SUBSET (the decision number)", issue_sets)]
    text = "\n".join(out) + "\n"
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as f:
        f.write(text)
    print(text)
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
