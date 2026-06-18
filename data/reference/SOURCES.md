# Reference data — provenance

Ideology / credibility reference tables used by `src/mbfc_label.py`. Both are **MBFC-derived**
(Media Bias/Fact Check). MBFC's underlying ratings are proprietary; these are research-use
derivatives. *Before any publication, confirm MBFC's terms for the final reference table.*

## `mbfc_idiap_raw.csv` — PRIMARY (dual-axis)
- **Source:** Idiap Research Institute, *Factual-Reporting-and-Political-Bias-Web-Interactions*
  (`data/mbfc_raw.csv`), repo license **Apache-2.0**.
  https://github.com/idiap/Factual-Reporting-and-Political-Bias-Web-Interactions
- **Paper:** "Mapping the Media Landscape: Predicting Factual Reporting and Political Bias Through
  Web Interactions" (arXiv:2410.17655).
- **Retrieved:** 2026-06-14 (repo last pushed 2025-05-26).
- **Shape:** 4,497 rows × 8 cols (`source, country, bias, factual_reporting, press_freedom,
  media_type, popularity, mbfc_credibility_rating`).
- **Why primary:** keeps **bias and credibility as separate axes**, so major outlets (Fox News,
  Breitbart) get a correct ideology bin *and* a credibility rating — unlike the one-hot `edit_ecn`
  file, which forced one or the other (see master plan §8.8).
- **Caveat:** the `bias` column is free-text and messy (60+ variants, some typos);
  `mbfc_label.py` normalizes it onto the 5 canonical bins (audited in the QC report).

## `../../mbfc_05.30_edit_ecn.xlsx` — FALLBACK (coverage)
- **Source:** provided by Prof. Erik Nisbet (CCPP Lab). One-hot encoded MBFC export, 6,391 rows.
- **Role:** used only for domains **absent from the Idiap table** (~2,200 long-tail domains),
  to preserve coverage. Its known limitation (ideology bin XOR credibility flag, never both) is why
  it is the fallback, not the primary.

## Merge rule (in `mbfc_label.py`)
For each domain: **Idiap wins** (dual-axis, correct majors); fall back to `edit_ecn` only when Idiap
lacks the domain. The QC report records counts per source and how many previously-unbinned domains
the Idiap source recovers.

---

# Values dictionary (PVD)

## `ponizovskiy_2020_pvd_refined.dic` — PVD refined dictionary (values track)
- **Source:** Ponizovskiy, Ardag, Grigoryan, Boyd, Dobewall, Holtz (2020), *Development and Validation of the
  Personal Values Dictionary*, authors' OSF https://osf.io/vt8nf/ → `/Dictionaries/Refined_dictionary.txt`.
  Paper: *Eur. J. Personality*, doi 10.1002/per.2294.
- **Retrieved:** 2026-06-18, verbatim (LIWC `.dic` format).
- **Shape:** **1,068 word entries → 10 Schwartz value categories** (`1 SE`…`10 PO`), 0 multi-category words.
- **Why this file:** the **authoritative original**. The `github.com/lastonehome/virtus` CSV was verified
  **byte-identical** to it (same 1,068-word set + value assignments, 0 diffs) — but we use the original, not the
  third-party repackaging. Consumed by the values track (`pvd_score.py`, not yet written).
- **License:** authors' open OSF materials, research use. Confirm terms before publication.
