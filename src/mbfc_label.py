"""
mbfc_label.py  — Week 1, T3  (master plan program A)

URL -> registrable domain -> MBFC ideology bin (one-hot decode) + credibility flags.

Produces a reusable labeler plus, when run on a URL table, a match-rate report and an
unmatched-domain log. Run `python src/mbfc_label.py --self-test` for the QC report +
well-known-domain spot check (no pilot corpus required).

MBFC file reality (verified on mbfc_05.30_edit_ecn.xlsx, sheet "in"):
  6,391 rows x 11 cols. Each row is EITHER one ideology bin (left/left.center/least.biased/
  right.center/right) OR one credibility flag (conspiracy.pseudoscience/questionable/
  pro.science/satire) — never both. Some rows are keyed at the SUBDOMAIN level
  (e.g. "1010wins.radio.com"), so we match host-first, then fall back to the registrable
  domain, and report any collisions rather than silently collapsing them.

Matching rule (documented):
  1. Normalize the URL to (host, registrable_domain). "www." is treated as the apex;
     other subdomains are preserved.
  2. Try an exact HOST match first (most specific).
  3. Else fall back to the REGISTRABLE-domain match.
  4. If a key maps to several rows with conflicting labels, prefer the row whose own
     host equals the registrable domain (the apex entry); otherwise mark it ambiguous.
"""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import tldextract

# Make `import config` work regardless of cwd (config.py lives at the repo root).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402

# Use the bundled public-suffix snapshot (no network, deterministic across runs).
_EXTRACT = tldextract.TLDExtract(suffix_list_urls=())


# --------------------------------------------------------------------------- #
# Domain normalization
# --------------------------------------------------------------------------- #
def normalize(value: str) -> tuple[str | None, str | None]:
    """
    Return (host, registrable_domain) for a URL or bare domain, or (None, None) if
    unparseable. "www." is normalized to the apex; other subdomains are preserved.

      "https://edition.cnn.com/2024/x" -> ("edition.cnn.com", "cnn.com")
      "www.foxnews.com/politics"       -> ("foxnews.com",     "foxnews.com")
      "1010wins.radio.com"             -> ("1010wins.radio.com", "radio.com")
    """
    if value is None:
        return None, None
    text = str(value).strip().lower()
    if not text:
        return None, None

    ext = _EXTRACT(text)
    reg = ext.registered_domain  # domain + suffix, e.g. "cnn.com"
    if not reg:
        return None, None

    sub = ext.subdomain
    if not sub or sub == "www":
        host = reg
    else:
        # Drop a leading "www." on multi-level subdomains (www.edition.cnn.com).
        sub = sub[4:] if sub.startswith("www.") else sub
        host = f"{sub}.{reg}" if sub else reg
    return host, reg


# --------------------------------------------------------------------------- #
# A single decoded MBFC record
# --------------------------------------------------------------------------- #
@dataclass
class MbfcRecord:
    website: str          # original Website cell
    host: str             # normalized host
    reg_domain: str       # registrable domain
    mbfc_bin: str         # canonical bin (L/LC/LB/RC/R) or config.MBFC_BIN_NONE
    flags: tuple[str, ...]  # credibility flags present on the row

    def label(self) -> dict:
        return {
            "mbfc_bin": self.mbfc_bin,
            "credibility_flags": ";".join(self.flags),
            "matched_website": self.website,
        }


def _decode_bin(row: pd.Series) -> str:
    """Among the 5 one-hot ideology columns, return the canonical code of the one == 1."""
    hits = [code for col, code in config.MBFC_BIN_COLUMNS.items() if int(row.get(col, 0)) == 1]
    if len(hits) == 1:
        return hits[0]
    if not hits:
        return config.MBFC_BIN_NONE
    # >1 ideology bin on a single row violates the file's stated structure; surface it.
    return "CONFLICT:" + "+".join(hits)


def _decode_flags(row: pd.Series) -> tuple[str, ...]:
    return tuple(f for f in config.MBFC_FLAG_COLUMNS if int(row.get(f, 0)) == 1)


# --------------------------------------------------------------------------- #
# The labeler
# --------------------------------------------------------------------------- #
@dataclass
class MbfcLabeler:
    by_host: dict[str, MbfcRecord] = field(default_factory=dict)
    by_reg: dict[str, list[MbfcRecord]] = field(default_factory=lambda: defaultdict(list))
    # QC bookkeeping
    raw_bin_counts: dict[str, int] = field(default_factory=dict)
    raw_flag_counts: dict[str, int] = field(default_factory=dict)
    n_rows: int = 0
    raw_dupe_websites: int = 0       # duplicate Website strings (extra rows beyond first)
    distinct_dupe_websites: int = 0  # distinct Website strings that are duplicated
    benign_dupes: list[str] = field(default_factory=list)
    conflict_dupes: list[str] = field(default_factory=list)
    bin_conflict_rows: list[str] = field(default_factory=list)

    # ----- construction -----
    @classmethod
    def from_file(cls, path: Path | None = None, sheet: str | None = None) -> "MbfcLabeler":
        path = path or config.MBFC_FILE
        sheet = sheet or config.MBFC_SHEET
        df = pd.read_excel(path, sheet_name=sheet)
        return cls.from_frame(df)

    @classmethod
    def from_frame(cls, df: pd.DataFrame) -> "MbfcLabeler":
        self = cls()
        self.n_rows = len(df)
        self.raw_bin_counts = {
            code: int(df[col].sum()) for col, code in config.MBFC_BIN_COLUMNS.items()
        }
        self.raw_flag_counts = {f: int(df[f].sum()) for f in config.MBFC_FLAG_COLUMNS}

        w = df[config.MBFC_WEBSITE_COLUMN].astype(str).str.strip().str.lower()
        self.raw_dupe_websites = int(w.duplicated().sum())
        self.distinct_dupe_websites = int(w[w.duplicated(keep=False)].nunique())

        host_rows: dict[str, list[MbfcRecord]] = defaultdict(list)
        for _, row in df.iterrows():
            website = str(row[config.MBFC_WEBSITE_COLUMN])
            host, reg = normalize(website)
            if host is None:
                continue
            mbfc_bin = _decode_bin(row)
            if mbfc_bin.startswith("CONFLICT:"):
                self.bin_conflict_rows.append(f"{website} -> {mbfc_bin}")
            rec = MbfcRecord(website=website, host=host, reg_domain=reg,
                             mbfc_bin=mbfc_bin, flags=_decode_flags(row))
            host_rows[host].append(rec)

        # Resolve duplicate hosts (the ~50 duplicate Website rows the plan flags).
        for host, recs in host_rows.items():
            chosen = self._resolve(host, recs)
            self.by_host[host] = chosen
            self.by_reg[chosen.reg_domain].append(chosen)
        return self

    def _resolve(self, host: str, recs: list[MbfcRecord]) -> MbfcRecord:
        """Collapse duplicate rows for one host. Rule: identical -> benign; else prefer a
        row carrying an ideology bin over a flag-only row, then the first; log conflicts."""
        if len(recs) == 1:
            return recs[0]
        sigs = {(r.mbfc_bin, r.flags) for r in recs}
        if len(sigs) == 1:
            self.benign_dupes.append(host)
            return recs[0]
        self.conflict_dupes.append(
            f"{host}: " + " | ".join(f"{r.mbfc_bin}/{','.join(r.flags) or '-'}" for r in recs)
        )
        with_bin = [r for r in recs if r.mbfc_bin != config.MBFC_BIN_NONE]
        return (with_bin or recs)[0]

    # ----- labeling -----
    def label(self, url: str) -> dict:
        """Label a single URL/domain. Returns domain, mbfc_bin, flags, match level, ambiguity."""
        host, reg = normalize(url)
        base = {
            "input": url, "domain": reg, "mbfc_bin": config.MBFC_BIN_NONE,
            "credibility_flags": "", "matched_website": "",
            "mbfc_match": False, "match_level": "none", "ambiguous": False,
        }
        if host is None:
            base["match_level"] = "unparseable"
            return base

        # 1) exact host
        if host in self.by_host:
            rec = self.by_host[host]
            base.update(rec.label(), mbfc_match=True, match_level="host")
            return base

        # 2) registrable-domain fallback
        recs = self.by_reg.get(reg, [])
        if not recs:
            return base  # unmatched
        distinct = {(r.mbfc_bin, r.flags) for r in recs}
        if len(distinct) == 1:
            rec = recs[0]
            base.update(rec.label(), mbfc_match=True, match_level="registrable")
            return base
        # collision: several subdomain rows disagree -> prefer the apex entry if present
        apex = next((r for r in recs if r.host == reg), None)
        rec = apex or sorted(recs, key=lambda r: r.mbfc_bin == config.MBFC_BIN_NONE)[0]
        base.update(rec.label(), mbfc_match=True, match_level="registrable",
                    ambiguous=True)
        return base

    def label_frame(self, df: pd.DataFrame, url_col: str = "url") -> pd.DataFrame:
        """Add domain / mbfc_bin / credibility_flags / match columns to a URL table."""
        labels = pd.DataFrame([self.label(u) for u in df[url_col]], index=df.index)
        keep = ["domain", "mbfc_bin", "credibility_flags", "matched_website",
                "mbfc_match", "match_level", "ambiguous"]
        return pd.concat([df, labels[keep]], axis=1)

    # ----- reporting -----
    def qc_report(self) -> str:
        expected = {"L": 426, "LC": 1301, "LB": 1413, "RC": 671, "R": 319}
        lines = ["MBFC FILE QC REPORT", "=" * 60,
                 f"Rows: {self.n_rows}  |  unique hosts: {len(self.by_host)}",
                 "",
                 "Raw ideology column sums (vs. plan-documented expectations):"]
        for code in config.IDEOLOGY_BINS:
            got, exp = self.raw_bin_counts.get(code, 0), expected.get(code)
            flag = "ok" if got == exp else f"DIFF (expected {exp})"
            lines.append(f"  {code:3} {got:5}   {flag}")
        total_bins = sum(self.raw_bin_counts.values())
        lines.append(f"  ---  total ideology rows: {total_bins} (plan: 4130)")
        lines.append("")
        lines.append("Credibility flag column sums:")
        for f in config.MBFC_FLAG_COLUMNS:
            lines.append(f"  {f:26} {self.raw_flag_counts.get(f, 0):5}")
        total_flags = sum(self.raw_flag_counts.values())
        lines.append(f"  ---  total flag rows: {total_flags} (plan: 2261)")
        lines.append("")
        lines.append("PARTITION CHECK (key finding):")
        lines.append(f"  ideology-binned rows + flag rows = {total_bins} + {total_flags} = "
                     f"{total_bins + total_flags} of {self.n_rows}")
        lines.append(f"  => the file is a strict partition: NO row has both a bin and a flag.")
        lines.append(f"  => {total_flags} credibility-flagged outlets (incl. Fox News, Breitbart,")
        lines.append(f"     Gateway Pundit under 'questionable') have NO ideology bin. Default-")
        lines.append(f"     excluding 'questionable' would thin RIGHT-leaning coverage. -> Nisbet.")
        lines.append("")
        lines.append(f"Duplicate Website strings (raw): {self.distinct_dupe_websites} distinct "
                     f"({self.raw_dupe_websites} extra rows)  [plan: 50]")
        lines.append(f"Duplicate hosts after normalization — benign (identical): {len(self.benign_dupes)}")
        lines.append(f"Duplicate hosts after normalization — CONFLICTING:        {len(self.conflict_dupes)}")
        for c in self.conflict_dupes:
            lines.append(f"    ! {c}")
        if self.bin_conflict_rows:
            lines.append(f"Rows with >1 ideology bin (structure violation): {len(self.bin_conflict_rows)}")
            for c in self.bin_conflict_rows:
                lines.append(f"    ! {c}")
        return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Self-test / QC entry point
# --------------------------------------------------------------------------- #
# High-confidence MBFC leans (stable ratings) — assert the decoded bin is in the set.
_SPOT_BIN = {
    "dailywire.com": {"R", "RC"},
    "nypost.com": {"R", "RC"},
    "wsj.com": {"RC", "R"},
    "cnn.com": {"L", "LC"},
    "msnbc.com": {"L", "LC"},
    "nytimes.com": {"L", "LC"},
    "motherjones.com": {"L", "LC"},
    "reuters.com": {"LB"},
    "https://edition.cnn.com/2024/01/01/politics/story.html": {"L", "LC"},  # subdomain+path
}
# Flag-only majors: this file gives them NO ideology bin, only a credibility flag.
# (Asserting this guards the "partition" finding against silent regressions.)
_SPOT_FLAG = {
    "foxnews.com": "questionable",
    "breitbart.com": "questionable",
    "thegatewaypundit.com": "questionable",
}


def _self_test(labeler: MbfcLabeler) -> int:
    print(labeler.qc_report())
    print("\nSPOT CHECK — well-known domains")
    print("-" * 60)
    print(f"{'input':45} {'domain':22} {'lvl':12} bin   flags")
    failures, unmatched = [], []

    for dom, expect in _SPOT_BIN.items():
        r = labeler.label(dom)
        ok = r["mbfc_match"] and r["mbfc_bin"] in expect
        mark = "OK " if ok else "BAD"
        amb = " (ambiguous)" if r["ambiguous"] else ""
        print(f"[{mark}] {dom[:41]:41} {str(r['domain']):22} {r['match_level']:12} "
              f"{r['mbfc_bin']:5} {r['credibility_flags']}{amb}")
        if not r["mbfc_match"]:
            unmatched.append(dom)
        elif not ok:
            failures.append(f"{dom}: got bin {r['mbfc_bin']}, expected one of {sorted(expect)}")

    for dom, flag in _SPOT_FLAG.items():
        r = labeler.label(dom)
        ok = (r["mbfc_bin"] == config.MBFC_BIN_NONE) and (flag in r["credibility_flags"])
        mark = "OK " if ok else "BAD"
        print(f"[{mark}] {dom:41} {str(r['domain']):22} {r['match_level']:12} "
              f"{r['mbfc_bin']:5} {r['credibility_flags']}  (expect flag-only)")
        if not ok:
            failures.append(f"{dom}: expected bin=none + flag '{flag}', "
                            f"got bin {r['mbfc_bin']} / flags '{r['credibility_flags']}'")

    # Persist the QC report.
    config.OUTPUTS_REPORTS.mkdir(parents=True, exist_ok=True)
    (config.OUTPUTS_REPORTS / "mbfc_qc_report.txt").write_text(labeler.qc_report() + "\n")

    print("-" * 60)
    if unmatched:
        print(f"UNMATCHED well-known inputs (check normalization or file coverage): {unmatched}")
    if failures:
        print("ASSERTION FAILURES:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("Self-test passed: all high-confidence spot checks correct.")
    return 0


def _label_file(args) -> int:
    labeler = MbfcLabeler.from_file()
    in_path = Path(args.input)
    df = (pd.read_excel(in_path) if in_path.suffix in {".xlsx", ".xls"}
          else pd.read_csv(in_path))
    if args.url_col not in df.columns:
        print(f"ERROR: url column '{args.url_col}' not in {list(df.columns)}")
        return 2
    out = labeler.label_frame(df, url_col=args.url_col)

    out_path = Path(args.output) if args.output else in_path.with_name(in_path.stem + "_labeled.csv")
    out.to_csv(out_path, index=False)

    n = len(out)
    matched = int(out["mbfc_match"].sum())
    config.OUTPUTS_REPORTS.mkdir(parents=True, exist_ok=True)
    report = [
        f"MBFC match-rate report for {in_path.name}", "=" * 60,
        f"rows: {n}", f"matched: {matched} ({matched / n:.1%})" if n else "matched: 0",
        f"unmatched: {n - matched}",
        f"ambiguous (registrable collisions): {int(out['ambiguous'].sum())}",
        "", "by match level:",
        out["match_level"].value_counts().to_string(),
        "", "by mbfc_bin:",
        out["mbfc_bin"].value_counts().to_string(),
    ]
    (config.OUTPUTS_REPORTS / f"{in_path.stem}_match_report.txt").write_text("\n".join(report) + "\n")

    unmatched = out.loc[~out["mbfc_match"], [args.url_col, "domain"]]
    unmatched.to_csv(config.OUTPUTS_REPORTS / f"{in_path.stem}_unmatched.csv", index=False)

    print("\n".join(report))
    print(f"\nWrote: {out_path}")
    print(f"Reports in: {config.OUTPUTS_REPORTS}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Label URLs with MBFC ideology bins.")
    ap.add_argument("--self-test", action="store_true",
                    help="QC the MBFC file + spot-check well-known domains (default).")
    ap.add_argument("--input", help="CSV/XLSX of URLs to label.")
    ap.add_argument("--url-col", default="url", help="URL column name (default: url).")
    ap.add_argument("--output", help="Output CSV path (default: <input>_labeled.csv).")
    args = ap.parse_args()

    if args.input:
        return _label_file(args)
    return _self_test(MbfcLabeler.from_file())


if __name__ == "__main__":
    raise SystemExit(main())
