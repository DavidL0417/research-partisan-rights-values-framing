"""
config.py — the shared data contract for the SURG pipeline.

Every program reads/writes against the constants defined here so the schema,
paths, and parameters stay consistent across the whole pipeline (master plan §4/§5).

Import from anywhere:

    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))  # if in src/
    import config

Acceptance (Week 1 T1): `import config` works; data/* (except data/pilot/) is
gitignored and created at runtime; schema constants documented.

Status of placeholders:
  - ENGAGEMENT_METRIC ....... TBD — data-gated (depends on the NewsWhip schema).
  - MODEL_NAME .............. TBD — pinned in Week 2 when the rights classifier is built.
  - RIGHTS_RES_DENOMINATOR .. proposed default; confirm with Nisbet (master plan §8.2).
  - validation thresholds ... conventional defaults; confirm with Nisbet (master plan §7).
"""

from __future__ import annotations
import pathlib

# --------------------------------------------------------------------------- #
# Paths (resolved relative to this file, so cwd doesn't matter)
# --------------------------------------------------------------------------- #
REPO_ROOT = pathlib.Path(__file__).resolve().parent

DATA = REPO_ROOT / "data"
DATA_RAW = DATA / "raw"           # NewsWhip exports (Track B); gitignored
DATA_INTERIM = DATA / "interim"   # labeled + filtered URL tables; gitignored
DATA_SCRAPED = DATA / "scraped"   # gitignored
DATA_CLEAN = DATA / "clean"       # gitignored
DATA_FINAL = DATA / "final"       # gitignored
DATA_PILOT = DATA / "pilot"       # hand-assembled pilot corpus; TRACKED in git
DATA_REFERENCE = DATA / "reference"  # MBFC reference tables; TRACKED in git

CODEBOOK = REPO_ROOT / "codebook"
PROMPTS = REPO_ROOT / "prompts"
VALIDATION = REPO_ROOT / "validation"
OUTPUTS = REPO_ROOT / "outputs"
OUTPUTS_REPORTS = OUTPUTS / "reports"
OUTPUTS_FIGURES = OUTPUTS / "figures"
OUTPUTS_TABLES = OUTPUTS / "tables"

# Reference files.
# PRIMARY (dual-axis: bias + credibility on separate axes; correct for major outlets).
MBFC_IDIAP_FILE = DATA_REFERENCE / "mbfc_idiap_raw.csv"
# FALLBACK (one-hot edit_ecn export from Nisbet; used only for domains Idiap lacks).
MBFC_FILE = REPO_ROOT / "mbfc_05.30_edit_ecn.xlsx"
MBFC_SHEET = "in"
# COMBINED (the pre-merged, resolved reference: output of `mbfc_label.py --dump`).
# One row per host; label off this for a frozen, reproducible snapshot.
MBFC_MERGED_FILE = DATA_REFERENCE / "mbfc_merged_reference.csv"

# Runtime-created data dirs (the gitignored ones). data/pilot/ is tracked, not here.
_RUNTIME_DIRS = [DATA_RAW, DATA_INTERIM, DATA_SCRAPED, DATA_CLEAN, DATA_FINAL,
                 OUTPUTS_REPORTS, OUTPUTS_FIGURES, OUTPUTS_TABLES, VALIDATION / "metrics"]


def ensure_data_dirs() -> None:
    """Create the gitignored runtime dirs (master plan: created at runtime, not committed)."""
    for d in _RUNTIME_DIRS:
        d.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------------------------- #
# Ideology (MBFC) — the 5 one-hot bins and 4 credibility flags in the file.
# Column names below are the EXACT headers in mbfc_05.30_edit_ecn.xlsx (sheet "in").
# --------------------------------------------------------------------------- #
# Maps the dotted MBFC column header -> our canonical short bin code.
MBFC_BIN_COLUMNS = {
    "left": "L",
    "left.center": "LC",
    "least.biased": "LB",
    "right.center": "RC",
    "right": "R",
}
IDEOLOGY_BINS = ["L", "LC", "LB", "RC", "R"]          # canonical order, left -> right
MBFC_BIN_NONE = "none"                                 # flag-only rows (no ideology bin)

# Credibility / sensitivity flags (never co-occur with an ideology bin in this file).
MBFC_FLAG_COLUMNS = ["conspiracy.pseudoscience", "questionable", "pro.science", "satire"]
# Default handling (master plan / Week 1 T3): drop satire; carry questionable &
# conspiracy as default-exclude sensitivity flags; pro.science is irrelevant.
MBFC_FLAGS_DROP = ["satire"]
MBFC_FLAGS_SENSITIVITY = ["questionable", "conspiracy.pseudoscience"]

MBFC_WEBSITE_COLUMN = "Website"

# --------------------------------------------------------------------------- #
# Issues / controversies (tentative — confirm with Nisbet, Week 1 §3 / T2)
# --------------------------------------------------------------------------- #
ISSUES = ["immigration", "reproductive_rights", "lgbtq"]

# --------------------------------------------------------------------------- #
# Measurement vocabularies
# --------------------------------------------------------------------------- #
# 10 Schwartz values (PVD — values scored on FULL article text).
SCHWARTZ_VALUES = [
    "self_direction", "stimulation", "hedonism", "achievement", "power",
    "security", "conformity", "tradition", "benevolence", "universalism",
]
# 4 top-level CIRIGHTS families (rights classified PER PARAGRAPH, multi-label).
RIGHTS_FAMILIES = ["physical_integrity", "empowerment", "worker", "justice"]

# --------------------------------------------------------------------------- #
# Engagement filter (master plan §8.1) — DATA-GATED.
# --------------------------------------------------------------------------- #
ENGAGEMENT_CUTOFF = 0.99          # keep the smallest set making up >= 99% of a day's engagement
ENGAGEMENT_METRIC = None          # TBD — which NewsWhip field is canonical (set in Track B)

# --------------------------------------------------------------------------- #
# Validation thresholds (master plan §7) — conventional defaults, confirm w/ Nisbet.
# --------------------------------------------------------------------------- #
MACRO_F1_GOOD = 0.80
MACRO_F1_ACCEPTABLE = 0.70
AGREEMENT_GOOD = 0.80             # Krippendorff's alpha / Cohen's kappa
AGREEMENT_ACCEPTABLE = 0.67

# Rights RES denominator (master plan §8.2) — proposed default; confirm w/ Nisbet.
RIGHTS_RES_DENOMINATOR = "all_paragraphs"   # alt: "rights_positive"

# --------------------------------------------------------------------------- #
# Model / reproducibility (master plan §8.6) — pinned in Week 2.
# --------------------------------------------------------------------------- #
MODEL_NAME = "gpt-5-nano-2025-08-07"  # pinned 2026-06-25: validated on the stance pilot (nano 85->90% vs
                                  # human gold; gpt-5-mini tested and was WORSE, 75%). Cheap-first per master
                                  # plan §8.6. Rights/affected-party tracks to re-confirm on their own gold.
MODEL_TEMPERATURE = 0

# --------------------------------------------------------------------------- #
# Canonical data schema (master plan §4) — the columns that exist at each stage.
# Programs validate their I/O against these lists.
# --------------------------------------------------------------------------- #
SCHEMA_URL_TABLE = [              # post-label, pre-scrape
    "article_id", "url", "domain", "outlet", "mbfc_bin", "date", "issue",
    "engagement_total", "engagement_breakdown",
]
SCHEMA_SCRAPED = SCHEMA_URL_TABLE + [
    "title", "author", "raw_text", "scrape_status", "extractor_used",
]
SCHEMA_CLEAN_SEGMENTED = [        # one row per paragraph
    "article_id", "clean_text", "word_count",
    "paragraph_id", "paragraph_text", "paragraph_index",
]
SCHEMA_VALUE_SCORES = (           # one row per article
    [f"aps_{v}" for v in SCHWARTZ_VALUES] + [f"res_{v}" for v in SCHWARTZ_VALUES]
)
SCHEMA_RIGHTS_OUTPUT = [          # one row per paragraph
    "paragraph_id", "article_id", "family_labels", "evidence_spans", "confidence",
]
SCHEMA_AFFECTED_PARTY = [         # one row per rights-positive paragraph
    "paragraph_id", "article_id", "affected_party_label", "party_level",
]


# Create runtime dirs on import so downstream programs can assume they exist.
ensure_data_dirs()


if __name__ == "__main__":
    print(f"REPO_ROOT = {REPO_ROOT}")
    print(f"MBFC_FILE exists: {MBFC_FILE.exists()}")
    print(f"Ideology bins: {IDEOLOGY_BINS}")
    print(f"Issues (tentative): {ISSUES}")
    print(f"Engagement: cutoff={ENGAGEMENT_CUTOFF}, metric={ENGAGEMENT_METRIC} (TBD)")
    print("Runtime data dirs ensured.")
