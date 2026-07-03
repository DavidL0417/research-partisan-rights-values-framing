"""
segment_paragraphs.py — build the corpus-wide PARAGRAPH TABLE (rights-arm step 1).

The rights + affected-party arms code per PARAGRAPH (methodology: unit = the
paragraph; chunking dropped 2026-06-14). This program materializes that unit
once so every downstream program (pilot sampler, LLM classifier, RES
aggregation denominators) reads the same table instead of re-splitting text.

Splitter decision (2026-07-03): **one line = one paragraph.** The Tier-1/Tier-2
scrapers save Trafilatura block output — every fulltext/<uuid>.txt is already
one paragraph block per line with no blank lines — and the stance track's
`para_idx` is already the raw line index. Keeping line-index as `para_idx`
stays byte-compatible with the validated stance harness.

Reads   data/processed/fulltext/<uuid>.txt   (222,805 files, ~1.4 GB)
        data/processed/pvd_scores.csv        (uuid -> issue/outlet/mbfc_bin/date)
Writes  data/processed/paragraphs.parquet    (one row per non-empty paragraph)

Columns: uuid, para_idx (raw line index), text, n_words,
         boilerplate (bool — SKIP-regex hit, e.g. subscribe/©/pic.twitter),
         issue, outlet, mbfc_bin, pole (left/center/right), date.

No filtering here beyond dropping empty lines — n_words + boilerplate are
COLUMNS so each consumer chooses its own gate (the pilot sampler window,
the full-run "codeable paragraph" rule, RES denominators) explicitly.

Usage:
    python src/segment_paragraphs.py
"""
from __future__ import annotations

import csv
import pathlib
import sys
import time

import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402
from build_stance_pilot import FULLTEXT, SCORES, SKIP  # noqa: E402

OUT = config.REPO_ROOT / "data" / "processed" / "paragraphs.parquet"

POLE = {"L": "left", "LC": "left", "LB": "center", "RC": "right", "R": "right"}

SCHEMA = pa.schema([
    ("uuid", pa.string()),
    ("para_idx", pa.int32()),
    ("text", pa.string()),
    ("n_words", pa.int32()),
    ("boilerplate", pa.bool_()),
    ("issue", pa.string()),
    ("outlet", pa.string()),
    ("mbfc_bin", pa.string()),
    ("pole", pa.string()),
    ("date", pa.string()),
])

BATCH_ARTICLES = 20_000  # flush to the parquet writer every N articles


def main():
    t0 = time.time()
    with open(SCORES) as f:
        meta = [(r["uuid"], r["issue"], r["outlet"], r["mbfc_bin"], r["date"])
                for r in csv.DictReader(f)]
    print(f"[segment] {len(meta):,} articles in {SCORES.name}")

    writer = pq.ParquetWriter(OUT, SCHEMA, compression="zstd")
    cols = {name: [] for name in SCHEMA.names}
    n_paras = n_missing = n_flushed = 0

    def flush():
        nonlocal n_flushed
        if not cols["uuid"]:
            return
        writer.write_table(pa.table(cols, schema=SCHEMA))
        n_flushed += len(cols["uuid"])
        for v in cols.values():
            v.clear()

    for k, (uuid, issue, outlet, mbfc_bin, date) in enumerate(meta, 1):
        fp = FULLTEXT / (uuid + ".txt")
        try:
            text = fp.read_text(encoding="utf-8")
        except FileNotFoundError:
            n_missing += 1
            continue
        pole = POLE.get(mbfc_bin, "center")
        for i, line in enumerate(text.split("\n")):
            line = line.strip()
            if not line:
                continue
            cols["uuid"].append(uuid)
            cols["para_idx"].append(i)
            cols["text"].append(line)
            cols["n_words"].append(len(line.split()))
            cols["boilerplate"].append(bool(SKIP.search(line)))
            cols["issue"].append(issue)
            cols["outlet"].append(outlet)
            cols["mbfc_bin"].append(mbfc_bin)
            cols["pole"].append(pole)
            cols["date"].append(date)
            n_paras += 1
        if k % BATCH_ARTICLES == 0:
            flush()
            print(f"[segment] {k:,}/{len(meta):,} articles  ({n_paras:,} paragraphs, {time.time()-t0:.0f}s)")
    flush()
    writer.close()

    print(f"[segment] wrote {OUT.relative_to(config.REPO_ROOT)}")
    print(f"[segment] {n_paras:,} paragraphs from {len(meta) - n_missing:,} articles "
          f"({n_missing} missing fulltext)  in {time.time()-t0:.0f}s, "
          f"{OUT.stat().st_size/1e6:,.0f} MB")

    # quick sanity profile
    tbl = pq.read_table(OUT, columns=["issue", "pole", "n_words", "boilerplate"])
    import collections
    by = collections.Counter(zip(tbl["issue"].to_pylist(), tbl["pole"].to_pylist()))
    print("[segment] paragraphs by issue x pole:")
    for issue in config.ISSUES:
        row = "  " + issue.ljust(20)
        row += " ".join(f"{p}={by.get((issue, p), 0):,}" for p in ("left", "center", "right"))
        print(row)
    nw = tbl["n_words"].to_pylist()
    nb = sum(tbl["boilerplate"].to_pylist())
    nw_sorted = sorted(nw)
    med = nw_sorted[len(nw_sorted) // 2]
    codeable = sum(1 for w in nw if 25 <= w <= 90)
    print(f"[segment] n_words median={med}; 25-90w window={codeable:,} "
          f"({codeable/len(nw):.0%}); boilerplate-flagged={nb:,} ({nb/len(nw):.1%})")


if __name__ == "__main__":
    main()
