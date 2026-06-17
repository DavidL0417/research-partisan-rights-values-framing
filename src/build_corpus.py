#!/usr/bin/env python3
"""
Build the scrape-ready issue corpus from the NewsWhip variants (pipeline steps 1-4).

Locked decisions (2026-06-16):
  1. NET    : union the fb_total_engagement + tw_count variant folders, 2023-2025.
              nw_max_score is DROPPED -- it adds only ~10% of issue articles beyond
              fb∪tw and, being a *predicted* score, has no real engagement metric to
              cut on, so it doesn't fit the "cut each variant on its own metric" rule.
  2. MBFC   : join source.domain -> mbfc_bin; keep L/LC/LB/RC/R, drop everything that
              doesn't carry an ideology bin. (The join is also a filter.)
  3. ISSUE  : Stage-1 RECALL keyword screen over headline + excerpt + keywords
              (immigration / reproductive / lgbtq), reusing issue_probe's tuned terms.
              Generous by design; a Stage-2 full-text LLM confirm adds precision later.
  4. ENGAGE : per (variant, day), WITHIN the issue set, keep the top articles that
              together capture FRAC (default 0.99) of that day's engagement, ranked by
              the variant's OWN native metric (fb -> fb_data.total_engagement_count,
              tw -> tw_data.tw_count). Union the survivors, dedup by uuid. Computing
              the cut within the issue set insulates issue articles from viral
              non-issue content (the "Super Bowl / Taylor Swift" problem).

Outputs:
  data/processed/issue_filtered.parquet  -- steps 1-3 (one row per article x variant)
  data/processed/corpus_scrape_list.csv  -- step 4 survivors, deduped (the scrape list)
  outputs/reports/corpus_build.txt       -- funnel + breakdowns

Usage:
  python3 src/build_corpus.py --years 2023 2024 2025 --frac 0.99
  python3 src/build_corpus.py --max-chunks 1            # fast end-to-end smoke test
  python3 src/build_corpus.py --recut --frac 0.95       # re-run step 4 from the cache
"""
import argparse
import os

import numpy as np
import pandas as pd

from issue_probe import load_mbfc, ISSUE_RE

DATA_ROOT = "data/NewsWhip 2021-2025"
# variant tag -> (folder name, that variant's native engagement metric column)
VARIANTS = {
    "fb": ("NewsWhip data (fb_total_engagement)", "fb_data.total_engagement_count"),
    "tw": ("NewsWhip data (tw_count)", "tw_data.tw_count"),
}
USECOLS = ["uuid", "link", "headline", "excerpt", "keywords",
           "source.domain", "source.publisher", "date",
           "fb_data.total_engagement_count", "tw_data.tw_count"]
ISSUES = list(ISSUE_RE)                       # immigration / reproductive / lgbtq
ISSUE_COLS = [f"issue_{i}" for i in ISSUES]

PROC_DIR = "data/processed"
INTERMEDIATE = os.path.join(PROC_DIR, "issue_filtered.parquet")
SCRAPE_LIST = os.path.join(PROC_DIR, "corpus_scrape_list.csv")
REPORT = "outputs/reports/corpus_build.txt"


def file_path(variant_dir, year):
    fn = f"US_news_{year}_01_01_{year}_12_31_NewswhipCollection_clean.csv"
    return os.path.join(DATA_ROOT, variant_dir, str(year), fn)


# --- Steps 1-3: stream a variant, keep MBFC-binned + issue-matched rows ----------
def scan(variant, years, dom2bin, max_chunks, log):
    variant_dir = VARIANTS[variant][0]
    keep, stat = [], dict(scanned=0, binned=0, issue=0)
    for y in years:
        p = file_path(variant_dir, y)
        if not os.path.exists(p):
            log(f"  !! MISSING {p}")
            continue
        for i, chunk in enumerate(pd.read_csv(p, usecols=USECOLS, chunksize=200_000,
                                              dtype=str, on_bad_lines="skip")):
            stat["scanned"] += len(chunk)
            dom = chunk["source.domain"].fillna("").str.strip().str.lower()
            b = dom.map(dom2bin)
            chunk = chunk[b.notna()].copy()
            chunk["mbfc_bin"] = b[b.notna()].to_numpy()
            stat["binned"] += len(chunk)
            text = (chunk["headline"].fillna("") + " " +
                    chunk["excerpt"].fillna("") + " " +
                    chunk["keywords"].fillna(""))
            hit_any = pd.Series(False, index=chunk.index)
            for issue, rx in ISSUE_RE.items():
                m = text.str.contains(rx)
                chunk[f"issue_{issue}"] = m.to_numpy()
                hit_any = hit_any | m
            chunk = chunk[hit_any]
            stat["issue"] += len(chunk)
            chunk["variant"] = variant
            keep.append(chunk)
            log(f"    {variant} {y}: scanned {stat['scanned']:,} | "
                f"binned {stat['binned']:,} | issue {stat['issue']:,}")
            if max_chunks and i + 1 >= max_chunks:
                break
    df = pd.concat(keep, ignore_index=True) if keep else pd.DataFrame()
    return df, stat


# --- Step 4: per (variant, day) keep top articles capturing `frac` of engagement -
def engagement_cut(df, frac, log):
    out_parts = []
    for variant, vdf in df.groupby("variant"):
        metric_col = VARIANTS[variant][1]
        vdf = vdf.copy()
        vdf["_m"] = pd.to_numeric(vdf[metric_col], errors="coerce").fillna(0.0)
        survivors, n_in = [], len(vdf)
        for _day, g in vdf.groupby("date"):
            g = g.sort_values("_m", ascending=False)
            total = g["_m"].sum()
            if total <= 0:                       # no engagement signal -> keep all
                survivors.append(g)
                continue
            cum = g["_m"].cumsum().to_numpy()
            cutoff = int((cum >= frac * total).argmax())   # first row crossing frac
            survivors.append(g.iloc[:cutoff + 1])
        out = pd.concat(survivors, ignore_index=True).drop(columns="_m")
        log(f"  {variant}: {n_in:,} issue rows -> {len(out):,} kept "
            f"({100*len(out)/n_in:.1f}%) after {frac:.0%} daily-engagement cut")
        out_parts.append(out)
    return pd.concat(out_parts, ignore_index=True)


# --- union + dedup to one row per article, recording which net(s) caught it ------
def dedup(df, log):
    n = len(df)
    df = df.copy()
    key = df["uuid"].fillna("").str.strip()
    df["_key"] = key.where(key != "", df["link"].fillna(""))
    nets = (df.sort_values("variant").groupby("_key")["variant"]
              .agg(lambda s: "+".join(sorted(set(s)))))
    out = df.sort_values("variant").drop_duplicates("_key", keep="first").copy()
    out["nets"] = out["_key"].map(nets)
    out = out.drop(columns="_key")
    log(f"  union+dedup: {n:,} survivor rows -> {len(out):,} unique articles")
    return out


# --- reporting -------------------------------------------------------------------
def breakdowns(df):
    L = []
    df = df.copy()
    df["year"] = df["date"].str[:4]
    BINS = ["L", "LC", "LB", "RC", "R"]

    L.append("\n-- final corpus by issue x MBFC bin (articles are multi-label) --")
    L.append(f"{'issue':<14} " + " ".join(f"{b:>8}" for b in BINS) + f" {'TOTAL':>10}")
    for issue in ISSUES:
        sub = df[df[f"issue_{issue}"]]
        vc = sub["mbfc_bin"].value_counts()
        L.append(f"{issue:<14} " + " ".join(f"{int(vc.get(b,0)):>8,}" for b in BINS)
                 + f" {len(sub):>10,}")
    vc = df["mbfc_bin"].value_counts()
    L.append(f"{'ANY (unique)':<14} " + " ".join(f"{int(vc.get(b,0)):>8,}" for b in BINS)
             + f" {len(df):>10,}")

    L.append("\n-- final corpus by year --")
    for y, c in df["year"].value_counts().sort_index().items():
        L.append(f"  {y}: {c:,}")

    L.append("\n-- which net caught each article --")
    for net, c in df["nets"].value_counts().items():
        L.append(f"  {net:<8}: {c:,}")

    L.append("\n-- top 20 domains in the scrape list --")
    for d, c in df["source.domain"].value_counts().head(20).items():
        L.append(f"      {c:>7,}  {d}")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs="+", default=["2023", "2024", "2025"])
    ap.add_argument("--frac", type=float, default=0.99,
                    help="fraction of daily issue-engagement to retain (step 4)")
    ap.add_argument("--max-chunks", type=int, default=None,
                    help="limit chunks/file for a fast smoke test")
    ap.add_argument("--recut", action="store_true",
                    help="skip the scan; reload the cached intermediate and re-run step 4")
    args = ap.parse_args()
    os.makedirs(PROC_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)

    report = []
    def log(msg):
        print(msg, flush=True)
        report.append(msg)

    # ---- Steps 1-3 (or reload cache) ----
    if args.recut:
        log(f"RECUT: loading cached {INTERMEDIATE}")
        issue_df = pd.read_parquet(INTERMEDIATE)
        scan_stats = {}
    else:
        dom2bin = load_mbfc()
        log(f"MBFC reference: {len(dom2bin):,} ideology-binned domains")
        log(f"years={args.years}  frac={args.frac}  "
            f"{'[SMOKE max_chunks=%d]' % args.max_chunks if args.max_chunks else ''}")
        parts, scan_stats = [], {}
        for v in VARIANTS:
            log(f"\nscanning variant '{v}' ...")
            d, s = scan(v, args.years, dom2bin, args.max_chunks, log)
            scan_stats[v] = s
            parts.append(d)
        issue_df = pd.concat(parts, ignore_index=True)
        issue_df.to_parquet(INTERMEDIATE, index=False)
        log(f"\nwrote {INTERMEDIATE}  ({len(issue_df):,} rows: article x variant)")

    # ---- Step 4: engagement cut + union/dedup ----
    log(f"\nengagement cut @ {args.frac:.0%} of daily issue-engagement (per variant, per day):")
    cut = engagement_cut(issue_df, args.frac, log)
    final = dedup(cut, log)

    # ---- write the scrape list ----
    col_order = (["uuid", "link", "date", "source.domain", "source.publisher",
                  "mbfc_bin"] + ISSUE_COLS +
                 ["fb_data.total_engagement_count", "tw_data.tw_count", "nets",
                  "headline", "excerpt", "keywords"])
    final = final[[c for c in col_order if c in final.columns]]
    final.to_csv(SCRAPE_LIST, index=False)

    # ---- funnel + breakdowns ----
    log("\n" + "=" * 70)
    log("FUNNEL")
    if scan_stats:
        for v, s in scan_stats.items():
            log(f"  {v}: scanned {s['scanned']:,} -> MBFC-binned {s['binned']:,} "
                f"-> issue-matched {s['issue']:,}")
        tot_scan = sum(s["scanned"] for s in scan_stats.values())
        tot_issue = sum(s["issue"] for s in scan_stats.values())
        log(f"  TOTAL: scanned {tot_scan:,} -> issue rows (pre-dedup) {tot_issue:,}")
    log(f"  after {args.frac:.0%} engagement cut: {len(cut):,} survivor rows")
    log(f"  after union+dedup: {len(final):,} UNIQUE articles  <-- scrape-list size")
    log(breakdowns(final))
    log(f"\nwrote {SCRAPE_LIST}")
    log(f"wrote {INTERMEDIATE}")

    with open(REPORT, "w") as f:
        f.write("\n".join(report) + "\n")
    print(f"\nwrote {REPORT}", flush=True)


if __name__ == "__main__":
    main()
