"""
build_fig_reproductive.py — render the reproductive-rights-corpus partisan-lean figure.

Thin, named entry point (one script -> one results/ page) for clear provenance.
The shared HTML template + render logic live in build_word_skew_html.py, so the
four figures share a single source of truth and cannot silently drift apart.
Run after pvd_word_skew.py has produced the scope's JSON.

Output: results/pvd_word_partisan_lean_reproductive_rights.html

Usage:
    python src/build_fig_reproductive.py
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_word_skew_html import build  # noqa: E402

if __name__ == "__main__":
    build("reproductive_rights")
