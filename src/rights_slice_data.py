"""
rights_slice_data.py — shared loader for the Stage-1 preview slice, all waves.

Wave 1 (2026-07-04): 6,000 paragraphs, flat 1,000 per issue x pole, seed 45.
Wave 2 (2026-07-05): 9,550 paragraphs, rate-adjusted per cell (imm 2400L/3400R,
repro 850/900, lgbtq 950/1050), seed 46 — drawn for affected-party stage-2
power, targeting ~1,000 rights-positive per cell pooled. Same population, same
codeable-paragraph filter, wave-1 + gold articles excluded, so the pooled
15,550 is a valid per-cell random sample (sequential draws without replacement
at the article level). Same pinned model + prompt (nano pv05), so waves pool.

NOTE the allocation is no longer flat across cells: per-cell and per-pole
estimates are unaffected, but ISSUE-level pooled numbers should use
equal-pole weighting (mean of the two pole rates) or explicit population
weights — never raw pooling across unequal cells.

Every slice consumer (build_fig_rights, rights_slice_cluster_check,
rights_word_skew, the affected-party sampler) should load through here so a
wave-3 supplement is a one-line change.
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import config  # noqa: E402

SLICE_DIR = config.REPO_ROOT / "data" / "processed" / "rights_slice"

WAVES = [("instances.json", "llm_gpt-5-nano_pv05.json"),
         ("instances_wave2.json", "llm_gpt-5-nano_pv05_wave2.json")]


def load_slice(slice_dir: pathlib.Path | None = None, waves=None):
    """Joined per-paragraph rows across all classified waves.

    Returns a list of dicts: uuid, para_idx, issue, pole, wave,
    rights_negative (bool), families (dict family -> {evidence, confidence,
    stance, evidence_in_para}). Paragraphs whose classification errored
    (rights_negative is None) are dropped with a stderr note.
    """
    d = slice_dir or SLICE_DIR
    rows, n_err = [], 0
    for wi, (inst_f, res_f) in enumerate(waves or WAVES, 1):
        inst_p, res_p = d / inst_f, d / res_f
        if not res_p.exists():
            print(f"[slice-data] wave {wi}: {res_f} missing — skipped", file=sys.stderr)
            continue
        spec = json.loads(inst_p.read_text())["instances"]
        res = {(r["uuid"], r["para_idx"]): r
               for r in json.loads(res_p.read_text())["results"]}
        for x in spec:
            r = res.get((x["uuid"], x["para_idx"]))
            if r is None:
                continue  # fulltext missing at classify time
            if r.get("rights_negative") is None:
                n_err += 1
                continue  # API error row
            rows.append({"uuid": x["uuid"], "para_idx": x["para_idx"],
                         "issue": x["issue"], "pole": x["pole"], "wave": wi,
                         "rights_negative": bool(r["rights_negative"]) or not r.get("families"),
                         "families": r.get("families") or {}})
    if n_err:
        print(f"[slice-data] dropped {n_err} errored classifications", file=sys.stderr)
    return rows
