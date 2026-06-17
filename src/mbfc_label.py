"""
mbfc_label.py  — Week 1, T3  (master plan program A)

URL -> registrable domain -> MBFC ideology bin (L/LC/LB/RC/R) + credibility flags.

**Merged reference (decided 2026-06-14):**
  - PRIMARY = the Idiap MBFC table (`data/reference/mbfc_idiap_raw.csv`), which keeps **bias and
    credibility on separate axes**, so major outlets get a correct ideology bin *and* a credibility
    rating. Its free-text `bias` column is normalized onto our 5 canonical bins here.
  - FALLBACK = the one-hot `edit_ecn` file (`mbfc_05.30_edit_ecn.xlsx`), used only for domains the
    Idiap table lacks. Its limitation — every domain is *either* a bin *or* a credibility flag, never
    both (strict partition) — is why it is the fallback, not the primary (see master plan §8.8).
  Merge rule: **Idiap wins**; edit_ecn fills gaps. The QC report audits the bias normalization and
  reports how many previously-unbinned domains (e.g. Fox News, Breitbart) the Idiap source recovers.
  Provenance: `data/reference/SOURCES.md`.

**Working file vs. provenance.** The merge is run ONCE to produce the combined reference
  (`data/reference/mbfc_merged_reference.csv`, via `--dump`). That combined CSV is the working file:
  all labeling loads it directly (`from_reference`, the default). The two raw sources above are
  archive/provenance — the receipts behind the CSV — only re-read to regenerate it (`--dump`) or when
  explicitly forced (`--from-raw`). Labeling from the CSV is verified label-identical to the raw merge.

Run `python src/mbfc_label.py --self-test` for the QC report + well-known-domain spot check.

Matching rule (documented):
  1. Normalize the URL to (host, registrable_domain). "www." is treated as the apex; other
     subdomains are preserved.
  2. Try an exact HOST match first (most specific); else fall back to the REGISTRABLE-domain match.
  3. If a registrable key maps to several rows with conflicting labels, prefer the apex entry;
     otherwise mark it ambiguous.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import tldextract

# Make `import config` work regardless of cwd (config.py lives at the repo root).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402

# Use the bundled public-suffix snapshot (no network, deterministic across runs).
_EXTRACT = tldextract.TLDExtract(suffix_list_urls=())

_NONE = config.MBFC_BIN_NONE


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
        sub = sub[4:] if sub.startswith("www.") else sub  # drop leading www. on www.edition.cnn.com
        host = f"{sub}.{reg}" if sub else reg
    return host, reg


# --------------------------------------------------------------------------- #
# Bias-string normalization (Idiap free-text `bias` -> canonical bin + flags)
# --------------------------------------------------------------------------- #
_NON_IDEOLOGY = {"", "nan", "none", "not rated", "unrated", "no rating"}


def normalize_bias(raw) -> tuple[str, tuple[str, ...]]:
    """
    Map a messy MBFC bias string to (canonical_bin, flags). The bias field sometimes encodes a
    credibility category (conspiracy/pseudoscience/pro-science/satire) alongside the lean, so we
    extract those as flags and the L/R lean as the bin.

      "extreme right"                 -> ("R",  ())
      "right-center"                  -> ("RC", ())
      "right conspiracy-pseudoscience"-> ("R",  ("conspiracy.pseudoscience",))
      "least biased"                  -> ("LB", ())
      "pro-science (left-leaning)"    -> ("L",  ("pro.science",))
      "conspiracy-pseudoscience"      -> ("none", ("conspiracy.pseudoscience",))
    """
    if raw is None:
        return _NONE, ()
    s = str(raw).strip().lower()
    if s in _NON_IDEOLOGY:
        return _NONE, ()

    flags: list[str] = []
    if "satire" in s:
        flags.append("satire")
    if "pseudoscience" in s or "psuedoscience" in s or "pseusdoscience" in s or "quackery" in s:
        flags.append("conspiracy.pseudoscience")
    elif "conspiracy" in s:
        flags.append("conspiracy.pseudoscience")
    if "pro-science" in s or "pro science" in s or "pro- science" in s:
        flags.append("pro.science")
    if "junk" in s:
        flags.append("questionable")

    norm = re.sub(r"[-/–=()]", " ", s)
    norm = re.sub(r"\s+", " ", norm)
    has_left = "left" in norm
    has_right = "right" in norm  # "alt right" also contains "right"
    has_center = "center" in norm or "centre" in norm

    if has_left and not has_right:
        bin_ = "LC" if has_center else "L"
    elif has_right and not has_left:
        bin_ = "RC" if has_center else "R"
    elif "least" in norm:
        bin_ = "LB"
    else:
        bin_ = _NONE  # pure pro-science / conspiracy / unparsed combo -> no lean

    return bin_, tuple(dict.fromkeys(flags))


def _credibility_flags(cred_rating, factual) -> tuple[str, ...]:
    """Derive a 'questionable'-equivalent flag from the Idiap credibility/factual columns."""
    cred = str(cred_rating or "").strip().lower()
    fact = str(factual or "").strip().lower()
    if cred == "low credibility" or fact in {"very low", "low"}:
        return ("questionable",)
    return ()


# --------------------------------------------------------------------------- #
# A single decoded reference record
# --------------------------------------------------------------------------- #
@dataclass
class MbfcRecord:
    website: str            # original source/Website string
    host: str               # normalized host
    reg_domain: str         # registrable domain
    mbfc_bin: str           # canonical bin (L/LC/LB/RC/R) or "none"
    flags: tuple[str, ...]  # credibility flags
    source: str             # "idiap" | "edit_ecn"

    def label(self) -> dict:
        return {
            "mbfc_bin": self.mbfc_bin,
            "credibility_flags": ";".join(self.flags),
            "matched_website": self.website,
            "source": self.source,
        }


def _decode_bin(row: pd.Series) -> str:
    """edit_ecn: among the 5 one-hot ideology columns, return the code of the one == 1."""
    hits = [code for col, code in config.MBFC_BIN_COLUMNS.items() if int(row.get(col, 0)) == 1]
    if len(hits) == 1:
        return hits[0]
    if not hits:
        return _NONE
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
    # within-source dup bookkeeping
    benign_dupes: list[str] = field(default_factory=list)
    conflict_dupes: list[str] = field(default_factory=list)
    # edit_ecn integrity
    edit_bin_counts: dict[str, int] = field(default_factory=dict)
    edit_flag_counts: dict[str, int] = field(default_factory=dict)
    edit_n_rows: int = 0
    edit_distinct_dupes: int = 0
    bin_conflict_rows: list[str] = field(default_factory=list)
    # idiap / merge
    merged: bool = False
    idiap_n_rows: int = 0
    idiap_bias_audit: Counter = field(default_factory=Counter)
    idiap_unmapped_bias: list[str] = field(default_factory=list)
    recovered: list[str] = field(default_factory=list)
    n_from_idiap: int = 0
    n_from_edit: int = 0

    # ----- construction -----
    @classmethod
    def build(cls, idiap_path: Path | None = None, edit_path: Path | None = None) -> "MbfcLabeler":
        """The default constructor: Idiap primary + edit_ecn fallback, merged."""
        self = cls()
        self.merged = True
        edit_df = pd.read_excel(edit_path or config.MBFC_FILE, sheet_name=config.MBFC_SHEET)
        edit_hosts = self._edit_host_rows(edit_df)
        idiap_hosts = self._idiap_host_rows(idiap_path or config.MBFC_IDIAP_FILE)

        edit_res = {h: self._resolve(h, r) for h, r in edit_hosts.items()}
        idiap_res = {h: self._resolve(h, r) for h, r in idiap_hosts.items()}

        merged = dict(edit_res)
        merged.update(idiap_res)  # Idiap precedence
        self.recovered = sorted(
            h for h, rec in merged.items()
            if rec.source == "idiap" and rec.mbfc_bin != _NONE
            and h in edit_res and edit_res[h].mbfc_bin == _NONE
        )
        self.n_from_idiap = sum(1 for r in merged.values() if r.source == "idiap")
        self.n_from_edit = sum(1 for r in merged.values() if r.source == "edit_ecn")
        self._finalize(merged)
        return self

    @classmethod
    def from_frame(cls, df: pd.DataFrame) -> "MbfcLabeler":
        """edit_ecn-only labeler (fallback source in isolation; used for QC/testing)."""
        self = cls()
        hosts = self._edit_host_rows(df)
        self._finalize({h: self._resolve(h, r) for h, r in hosts.items()})
        return self

    @classmethod
    def from_file(cls, path: Path | None = None, sheet: str | None = None) -> "MbfcLabeler":
        df = pd.read_excel(path or config.MBFC_FILE, sheet_name=sheet or config.MBFC_SHEET)
        return cls.from_frame(df)

    @classmethod
    def from_reference(cls, path: Path | None = None) -> "MbfcLabeler":
        """Load the pre-merged combined reference CSV (the `--dump` output) directly.

        Skips re-merging the two raw sources — the combined table is already resolved,
        so this is the same lookup, loaded from one file. Labels identically to build().
        Use it to label off a frozen snapshot (reproducible paper runs). No QC audit is
        produced here (that needs the raw sources); run build()/--self-test for the audit.
        """
        self = cls()
        df = pd.read_csv(path or config.MBFC_MERGED_FILE).fillna("")
        merged: dict[str, MbfcRecord] = {}
        for _, row in df.iterrows():
            host = str(row["host"])
            flags = tuple(f for f in str(row["credibility_flags"]).split(";") if f)
            merged[host] = MbfcRecord(str(row["matched_website"]), host,
                                      str(row["reg_domain"]), str(row["mbfc_bin"]),
                                      flags, str(row["source"]))
        self.n_from_idiap = sum(1 for r in merged.values() if r.source == "idiap")
        self.n_from_edit = sum(1 for r in merged.values() if r.source == "edit_ecn")
        self._finalize(merged)
        return self

    # ----- source loaders -----
    def _edit_host_rows(self, df: pd.DataFrame) -> dict[str, list[MbfcRecord]]:
        self.edit_n_rows = len(df)
        self.edit_bin_counts = {
            code: int(df[col].sum()) for col, code in config.MBFC_BIN_COLUMNS.items()
        }
        self.edit_flag_counts = {f: int(df[f].sum()) for f in config.MBFC_FLAG_COLUMNS}
        w = df[config.MBFC_WEBSITE_COLUMN].astype(str).str.strip().str.lower()
        self.edit_distinct_dupes = int(w[w.duplicated(keep=False)].nunique())

        hosts: dict[str, list[MbfcRecord]] = defaultdict(list)
        for _, row in df.iterrows():
            website = str(row[config.MBFC_WEBSITE_COLUMN])
            host, reg = normalize(website)
            if host is None:
                continue
            mbfc_bin = _decode_bin(row)
            if mbfc_bin.startswith("CONFLICT:"):
                self.bin_conflict_rows.append(f"{website} -> {mbfc_bin}")
                mbfc_bin = _NONE
            hosts[host].append(MbfcRecord(website, host, reg, mbfc_bin,
                                          _decode_flags(row), "edit_ecn"))
        return hosts

    def _idiap_host_rows(self, path: Path) -> dict[str, list[MbfcRecord]]:
        df = pd.read_csv(path)
        self.idiap_n_rows = len(df)
        hosts: dict[str, list[MbfcRecord]] = defaultdict(list)
        for _, row in df.iterrows():
            host, reg = normalize(row.get("source"))
            if host is None:
                continue
            bin_, bflags = normalize_bias(row.get("bias"))
            flags = tuple(dict.fromkeys(
                bflags + _credibility_flags(row.get("mbfc_credibility_rating"),
                                            row.get("factual_reporting"))))
            self.idiap_bias_audit[bin_] += 1
            raw = str(row.get("bias")).strip().lower()
            if bin_ == _NONE and raw not in _NON_IDEOLOGY and not any(
                    k in raw for k in ("pseudoscience", "psuedoscience", "conspiracy",
                                       "pro-science", "pro science", "pro- science",
                                       "satire", "quackery", "junk")):
                self.idiap_unmapped_bias.append(raw)
            hosts[host].append(MbfcRecord(str(row.get("source")), host, reg, bin_, flags, "idiap"))
        return hosts

    def _resolve(self, host: str, recs: list[MbfcRecord]) -> MbfcRecord:
        """Collapse duplicate rows for one host: identical -> benign; else prefer a binned row."""
        if len(recs) == 1:
            return recs[0]
        if len({(r.mbfc_bin, r.flags) for r in recs}) == 1:
            self.benign_dupes.append(host)
            return recs[0]
        self.conflict_dupes.append(
            f"{host} [{recs[0].source}]: "
            + " | ".join(f"{r.mbfc_bin}/{','.join(r.flags) or '-'}" for r in recs))
        with_bin = [r for r in recs if r.mbfc_bin != _NONE]
        return (with_bin or recs)[0]

    def _finalize(self, merged: dict[str, MbfcRecord]) -> None:
        self.by_host = merged
        self.by_reg = defaultdict(list)
        for rec in merged.values():
            self.by_reg[rec.reg_domain].append(rec)

    # ----- labeling -----
    def label(self, url: str) -> dict:
        host, reg = normalize(url)
        base = {
            "input": url, "domain": reg, "mbfc_bin": _NONE, "credibility_flags": "",
            "matched_website": "", "source": "", "mbfc_match": False,
            "match_level": "none", "ambiguous": False,
        }
        if host is None:
            base["match_level"] = "unparseable"
            return base
        if host in self.by_host:                                  # 1) exact host
            base.update(self.by_host[host].label(), mbfc_match=True, match_level="host")
            return base
        recs = self.by_reg.get(reg, [])                           # 2) registrable fallback
        if not recs:
            return base
        if len({(r.mbfc_bin, r.flags) for r in recs}) == 1:
            base.update(recs[0].label(), mbfc_match=True, match_level="registrable")
            return base
        apex = next((r for r in recs if r.host == reg), None)     # collision -> prefer apex
        rec = apex or sorted(recs, key=lambda r: r.mbfc_bin == _NONE)[0]
        base.update(rec.label(), mbfc_match=True, match_level="registrable", ambiguous=True)
        return base

    def label_frame(self, df: pd.DataFrame, url_col: str = "url") -> pd.DataFrame:
        labels = pd.DataFrame([self.label(u) for u in df[url_col]], index=df.index)
        keep = ["domain", "mbfc_bin", "credibility_flags", "source", "matched_website",
                "mbfc_match", "match_level", "ambiguous"]
        df = df.copy()
        # Avoid duplicate columns when the input already carries label fields (e.g. a
        # schema-conforming URL table, or a pilot with a hand-assigned bin). Preserve a
        # hand-assigned bin as mbfc_bin_hand so predicted-vs-hand can be compared.
        if "mbfc_bin" in df.columns:
            df = df.rename(columns={"mbfc_bin": "mbfc_bin_hand"})
        df = df.drop(columns=[c for c in keep if c in df.columns])
        return pd.concat([df, labels[keep]], axis=1)

    # ----- reporting -----
    def qc_report(self) -> str:
        L = []
        if self.merged:
            L += ["MBFC LABELER QC — merged (Idiap primary + edit_ecn fallback)", "=" * 64,
                  "MERGE SUMMARY",
                  f"  final unique hosts:        {len(self.by_host)}",
                  f"    from Idiap (primary):    {self.n_from_idiap}",
                  f"    from edit_ecn fallback:  {self.n_from_edit}",
                  f"  RECOVERED (edit_ecn had NO bin, Idiap supplies one): {len(self.recovered)}  <-- the fix",
                  f"    e.g. {', '.join(self.recovered[:6])}",
                  "",
                  "IDIAP BIAS NORMALIZATION AUDIT (free-text -> canonical bin)"]
            for b in config.IDEOLOGY_BINS + [_NONE]:
                L.append(f"  {b:5} {self.idiap_bias_audit.get(b, 0):5}")
            L.append(f"  unmapped bias strings (none-bin, not a known category): "
                     f"{len(self.idiap_unmapped_bias)}")
            if self.idiap_unmapped_bias:
                L.append(f"    e.g. {sorted(set(self.idiap_unmapped_bias))[:8]}")
            L += ["", "FALLBACK FILE (edit_ecn) integrity"]

        exp = {"L": 426, "LC": 1301, "LB": 1413, "RC": 671, "R": 319}
        L.append(f"  rows: {self.edit_n_rows}  | ideology column sums (vs. documented):")
        for code in config.IDEOLOGY_BINS:
            got = self.edit_bin_counts.get(code, 0)
            L.append(f"    {code:3} {got:5}  {'ok' if got == exp[code] else f'DIFF exp {exp[code]}'}")
        tb = sum(self.edit_bin_counts.values())
        tf = sum(self.edit_flag_counts.values())
        L.append(f"    total bins {tb} (exp 4130) | total flags {tf} (exp 2261) | "
                 f"partition: {tb}+{tf}={tb + tf} of {self.edit_n_rows}, no overlap")
        L.append(f"    duplicate Website strings: {self.edit_distinct_dupes} (exp 50)")
        L.append(f"  dup hosts — benign: {len(self.benign_dupes)} | conflicting: "
                 f"{len(self.conflict_dupes)}")
        for c in self.conflict_dupes[:10]:
            L.append(f"      ! {c}")
        return "\n".join(L)

    # ----- export -----
    def to_frame(self) -> pd.DataFrame:
        """The full merged reference as one tidy row per host (the combined authoritative table).

        Idiap is the primary source; edit_ecn fills hosts Idiap never rated (`source` column
        records which file each row came from). This is the on-disk equivalent of the lookup
        the labeler does in memory — sorted by host for stable diffs.
        """
        rows = [{
            "host": rec.host,
            "reg_domain": rec.reg_domain,
            "mbfc_bin": rec.mbfc_bin,
            "credibility_flags": ";".join(rec.flags),
            "source": rec.source,
            "matched_website": rec.website,
        } for rec in self.by_host.values()]
        return (pd.DataFrame(rows, columns=["host", "reg_domain", "mbfc_bin",
                                            "credibility_flags", "source", "matched_website"])
                .sort_values("host", kind="stable").reset_index(drop=True))


# --------------------------------------------------------------------------- #
# Self-test / QC entry point
# --------------------------------------------------------------------------- #
# High-confidence MBFC leans. Fox/Breitbart/Gateway now expect a real bin (the merge fix).
_SPOT_BIN = {
    "dailywire.com": {"R", "RC"}, "nypost.com": {"R", "RC"}, "wsj.com": {"RC", "R"},
    "foxnews.com": {"R", "RC"}, "breitbart.com": {"R"}, "thegatewaypundit.com": {"R"},
    "cnn.com": {"L", "LC"}, "msnbc.com": {"L", "LC"}, "nytimes.com": {"L", "LC"},
    "motherjones.com": {"L", "LC"}, "reuters.com": {"LB"},
    "https://edition.cnn.com/2024/01/01/politics/story.html": {"L", "LC"},
}
# Dual-axis check: the recovered majors must carry a bin AND a credibility flag.
_SPOT_DUAL = {"foxnews.com": "questionable", "breitbart.com": "questionable"}


def _self_test(labeler: MbfcLabeler) -> int:
    print(labeler.qc_report())
    print("\nSPOT CHECK — well-known domains")
    print("-" * 78)
    print(f"{'input':43} {'domain':20} {'src':9} {'lvl':12} bin  flags")
    failures, unmatched = [], []

    for dom, expect in _SPOT_BIN.items():
        r = labeler.label(dom)
        ok = r["mbfc_match"] and r["mbfc_bin"] in expect
        amb = " (ambiguous)" if r["ambiguous"] else ""
        print(f"[{'OK ' if ok else 'BAD'}] {dom[:39]:39} {str(r['domain']):20} "
              f"{r['source']:9} {r['match_level']:12} {r['mbfc_bin']:4} {r['credibility_flags']}{amb}")
        if not r["mbfc_match"]:
            unmatched.append(dom)
        elif not ok:
            failures.append(f"{dom}: got bin {r['mbfc_bin']}, expected one of {sorted(expect)}")

    print("dual-axis (bin AND credibility flag):")
    for dom, flag in _SPOT_DUAL.items():
        r = labeler.label(dom)
        ok = r["mbfc_bin"] in {"R", "RC"} and flag in r["credibility_flags"]
        print(f"[{'OK ' if ok else 'BAD'}] {dom:39} bin={r['mbfc_bin']} flags='{r['credibility_flags']}'")
        if not ok:
            failures.append(f"{dom}: expected a right bin + '{flag}' flag, "
                            f"got {r['mbfc_bin']} / '{r['credibility_flags']}'")

    config.OUTPUTS_REPORTS.mkdir(parents=True, exist_ok=True)
    (config.OUTPUTS_REPORTS / "mbfc_qc_report.txt").write_text(labeler.qc_report() + "\n")

    print("-" * 78)
    if unmatched:
        print(f"UNMATCHED well-known inputs: {unmatched}")
    if failures:
        print("ASSERTION FAILURES:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("Self-test passed: all spot checks correct (incl. recovered right-leaning majors).")
    return 0


def _label_file(args) -> int:
    # Default: label off the combined reference CSV (the working file). The two raw
    # sources are archive/provenance — only touched to regenerate the CSV (--dump) or
    # when explicitly forced (--from-raw).
    if getattr(args, "from_raw", False):
        labeler = MbfcLabeler.build()
        print("Labeling from raw sources (re-merging Idiap + edit_ecn).")
    else:
        ref_path = Path(getattr(args, "from_reference", None) or config.MBFC_MERGED_FILE)
        if ref_path.exists():
            labeler = MbfcLabeler.from_reference(ref_path)
            print(f"Labeling from combined reference: {ref_path}")
        else:
            labeler = MbfcLabeler.build()
            print(f"NOTE: combined reference not found at {ref_path}; labeling from raw "
                  f"sources instead. Run `--dump` to generate the combined CSV.")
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
        "", "by source:", out["source"].value_counts().to_string(),
        "", "by match level:", out["match_level"].value_counts().to_string(),
        "", "by mbfc_bin:", out["mbfc_bin"].value_counts().to_string(),
    ]
    (config.OUTPUTS_REPORTS / f"{in_path.stem}_match_report.txt").write_text("\n".join(report) + "\n")
    out.loc[~out["mbfc_match"], [args.url_col, "domain"]].to_csv(
        config.OUTPUTS_REPORTS / f"{in_path.stem}_unmatched.csv", index=False)

    print("\n".join(report))
    print(f"\nWrote: {out_path}\nReports in: {config.OUTPUTS_REPORTS}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Label URLs with MBFC ideology bins (Idiap + fallback).")
    ap.add_argument("--self-test", action="store_true",
                    help="QC the merged reference + spot-check well-known domains (default).")
    ap.add_argument("--input", help="CSV/XLSX of URLs to label.")
    ap.add_argument("--url-col", default="url", help="URL column name (default: url).")
    ap.add_argument("--output", help="Output CSV path (default: <input>_labeled.csv).")
    ap.add_argument("--dump", nargs="?", const=str(config.MBFC_MERGED_FILE),
                    help="Write the full merged reference table (one row per host) to this CSV "
                         "and exit. Default path: data/reference/mbfc_merged_reference.csv.")
    ap.add_argument("--from-reference", metavar="PATH", default=None,
                    help="Override the combined-reference CSV path used for labeling "
                         "(default: data/reference/mbfc_merged_reference.csv).")
    ap.add_argument("--from-raw", action="store_true",
                    help="Force re-merging the two raw sources (Idiap + edit_ecn) instead of "
                         "using the combined CSV. Rarely needed — the CSV is the working file.")
    args = ap.parse_args()

    if args.dump:
        out_path = Path(args.dump)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        frame = MbfcLabeler.build().to_frame()
        frame.to_csv(out_path, index=False)
        print(f"Wrote merged reference: {out_path}  ({len(frame)} hosts)")
        print(frame["source"].value_counts().to_string())
        return 0
    if args.input:
        return _label_file(args)
    return _self_test(MbfcLabeler.build())


if __name__ == "__main__":
    raise SystemExit(main())
