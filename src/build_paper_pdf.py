#!/usr/bin/env python3
"""Typeset the readable cross-arm synthesis paper as a PDF.

Two stages (see `paper/7.7 - Cross-Arm Synthesis — PDF Compilation Handoff.md`):

  python src/build_paper_pdf.py --capture   # screenshot the 3 interactive honeycombs -> PNG
  python src/build_paper_pdf.py             # markdown -> styled HTML -> Chromium print PDF

Source of truth: `paper/7.7 - Cross-Arm Synthesis — Readable Paper Draft.md` (typeset, don't rewrite).
The repo-internal Status blockquote is dropped; a title block, references, and a figure appendix
(A1-A6) are added. Body links to supporting figures are rewired to their appendix anchors so they
stay clickable inside the PDF.

Output: `paper/7.10 - Same Event, Different Story — Paper.pdf`
Honeycomb captures: `outputs/figures/print/*.png` (light theme, 2x scale)
"""

import argparse
import base64
import html as html_mod
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DRAFT = ROOT / "paper" / "7.11 - Same Event, Different Story — Full Paper.md"
OUT_PDF = ROOT / "paper" / "7.10 - Same Event, Different Story — Paper.pdf"
PRINT_DIR = ROOT / "outputs" / "figures" / "print"

# interactive pages -> print captures (handoff §3b: no static twin exists, capture required)
HONEYCOMBS = {
    "results/pvd_word_partisan_lean.html": "pvd_word_partisan_lean.png",
    "results/rights_word_partisan_lean_lgbtq.html": "rights_word_partisan_lean_lgbtq.png",
    "results/pvd_word_baseline_flip.html": "pvd_word_baseline_flip.png",
}

# appendix inventory: (anchor, repo path, caption). PNGs come from --capture.
APPENDIX = [
    ("fig-a1", "outputs/figures/values_stance.svg",
     "Figure A1. The stance audit (Section 3.1): for each value and side, how often a value word is "
     "an endorsement, an attack, or a neutral mention. About two thirds of mentions are neutral."),
    ("fig-a2", "outputs/figures/rights_validation.svg",
     "Figure A2. Rights-classifier accuracy against the human answer key (Section 3.4)."),
    ("fig-a3", "outputs/figures/affected_validation.svg",
     "Figure A3. People-classifier accuracy against the human answer key (Section 3.4)."),
    ("fig-a4", "outputs/figures/print/pvd_word_partisan_lean.png",
     "Figure A4. The values honeycomb (Section 4): every dictionary word placed by how strongly it "
     "leans left or right, grouped by value. Static capture; the interactive original lives in the "
     "project repository (results/pvd_word_partisan_lean.html)."),
    ("fig-a5", "outputs/figures/print/rights_word_partisan_lean_lgbtq.png",
     "Figure A5. The rights-language honeycomb for LGBTQ coverage (Section 4): words from the "
     "classifier's quoted evidence, by partisan lean. Static capture of "
     "results/rights_word_partisan_lean_lgbtq.html."),
    ("fig-a6", "outputs/figures/print/pvd_word_baseline_flip.png",
     "Figure A6. The word-flip view (Section 4): words whose partisan lean reverses from issue to "
     "issue. Static capture of results/pvd_word_baseline_flip.html."),
]

# body link targets -> appendix anchors
LINK_MAP = {
    "../outputs/figures/values_stance.svg": "#fig-a1",
    "../outputs/figures/rights_validation.svg": "#fig-a2",
    "../outputs/figures/affected_validation.svg": "#fig-a3",
    "../results/pvd_word_partisan_lean.html": "#fig-a4",
    "../results/rights_word_partisan_lean_lgbtq.html": "#fig-a5",
    "../results/pvd_word_baseline_flip.html": "#fig-a6",
}

REFERENCES = [
    "Brandle, S. M. (2018). Media coverage of human rights in the USA and UK: The violations "
    "still will not be televised (or published). Human Rights Review, 19(2), 167-191.",
    "Campbell, D. T., and Fiske, D. W. (1959). Convergent and discriminant validation by the "
    "multitrait-multimethod matrix. Psychological Bulletin, 56(2), 81-105.",
    "Chong, D., and Druckman, J. N. (2007). Framing theory. Annual Review of Political Science, "
    "10, 103-126.",
    "Dueck, J., Guzman, M., and Verstappen, B. (2001). Micro-thesauri: A Tool for Documenting "
    "Human Rights Violations. Versoix, Switzerland: HURIDOCS.",
    "Entman, R. M. (1993). Framing: Toward clarification of a fractured paradigm. Journal of "
    "Communication, 43(4), 51-58.",
    "Frimer, J. A. (2020). Do liberals and conservatives use different moral languages? Two "
    "replications and six extensions of Graham, Haidt, and Nosek's (2009) moral text analysis. "
    "Journal of Research in Personality, 84, 103906.",
    "Gentzkow, M., and Shapiro, J. M. (2010). What drives media slant? Evidence from U.S. daily "
    "newspapers. Econometrica, 78(1), 35-71.",
    "Graham, J., Haidt, J., and Nosek, B. A. (2009). Liberals and conservatives rely on different "
    "sets of moral foundations. Journal of Personality and Social Psychology, 96(5), 1029-1046.",
    "Iyengar, S. (1991). Is Anyone Responsible? How Television Frames Political Issues. University "
    "of Chicago Press.",
    "Mark, S., Cingranelli, D., Filippov, M., and Richards, D. L. (2023). The CIRIGHTS Data "
    "Project Scoring Manual (V2.11.06.23). SSRN / cirights.com.",
    "Nelson, T. E., Clawson, R. A., and Oxley, Z. M. (1997). Media framing of a civil liberties "
    "conflict and its effect on tolerance. American Political Science Review, 91(3), 567-583.",
    "Petrocik, J. R. (1996). Issue ownership in presidential elections, with a 1980 case study. "
    "American Journal of Political Science, 40(3), 825-850.",
    "Ponizovskiy, V., Ardag, M., Grigoryan, L., Boyd, R., Dobewall, H., and Holtz, P. (2020). "
    "Development and validation of the Personal Values Dictionary: A theory-driven tool for "
    "investigating references to basic human values in text. European Journal of Personality, "
    "34(5), 885-902. (The 1,068-word refined dictionary is the OSF distribution accompanying "
    "the paper.)",
    "Rose, M. (2011). Pro-life, pro-woman? Frame extension in the American antiabortion movement. "
    "Journal of Women, Politics and Policy, 32(1), 1-27.",
    "Schwartz, S. H. (1992). Universals in the content and structure of values: Theoretical "
    "advances and empirical tests in 20 countries. Advances in Experimental Social Psychology, "
    "25, 1-65.",
    "Smith, A. H., Kumar, S., Yang, Y., and Goel, P. (2025). Locating the asymmetry in "
    "information flow between local and national media on transgender discourses. Bulletin of "
    "Applied Transgender Studies, 4(1-3), 77-119.",
    "Trifiro, B. M. (2026). 'Sometimes banning abortion doesn't mean fewer abortions or fewer "
    "babies die, it just means more women die': A thematic analysis of Roe v. Wade partisan "
    "cable news coverage. Humanities and Social Sciences Communications, 13, 816.",
    "Verhoeven, E., and Verlooy, R. (2025). Debating transness: A critical investigation into "
    "trans topics in opinion pieces. Bulletin of Applied Transgender Studies, 4(4), 243-264.",
]

MATERIALS_NOTE = (
    "Supplementary materials. The three codebooks (rights, v0.3; affected party, v0.2; values "
    "stance, v0.3), the full issue-screen keyword lists (src/build_corpus.py), all classifier "
    "prompts, and every analysis and figure script are versioned in the project repository; each "
    "figure's footer names the script that generates it, and all statistics regenerate from "
    "committed, seeded code.")

CSS = """
@page { size: letter; }
* { box-sizing: border-box; }
body { font-family: Charter, Georgia, 'Times New Roman', serif; font-size: 11pt;
       line-height: 1.5; color: #1a1a1a; margin: 0; }
.titleblock { text-align: center; margin: 0 0 1.4em; }
.titleblock p { text-align: center; }
.titleblock h1 { font-size: 19pt; line-height: 1.25; margin: 0 0 0.7em; }
.titleblock .authors { font-size: 12pt; margin: 0.1em 0; }
.titleblock .affil, .titleblock .date { font-size: 10.5pt; color: #444; margin: 0.1em 0; }
.titleblock .funding { font-size: 9pt; color: #555; margin-top: 0.9em; max-width: 5.6in;
                       margin-left: auto; margin-right: auto; }
h2 { font-size: 13.5pt; margin: 1.5em 0 0.5em; page-break-after: avoid; }
h3 { font-size: 11.5pt; margin: 1.2em 0 0.4em; page-break-after: avoid; }
p { margin: 0 0 0.65em; text-align: justify; hyphens: auto; }
hr { border: none; border-top: 0.5pt solid #bbb; margin: 1.2em auto; width: 40%; }
strong { font-weight: 600; }
img { display: block; max-width: 100%; margin: 0.9em auto 0.4em; page-break-inside: avoid; }
p.caption, p:has(> em:only-child) { font-size: 9.5pt; color: #444; text-align: left;
    margin: 0.2em auto 1.1em; max-width: 5.9in; page-break-before: avoid; }
a { color: #1a4d80; text-decoration: none; }
.appendix h2 { page-break-before: always; }
.appendix .caption { margin-bottom: 2em; }
.refs ul { padding-left: 0; list-style: none; }
.refs li { margin: 0 0 0.55em; padding-left: 0.35in; text-indent: -0.35in; font-size: 10pt; }
"""


def capture():
    from playwright.sync_api import sync_playwright
    PRINT_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1500, "height": 1000},
                                  device_scale_factor=2, color_scheme="light")
        page = ctx.new_page()
        for rel, png in HONEYCOMBS.items():
            src = ROOT / rel
            if not src.exists():
                sys.exit(f"missing interactive page: {src}")
            page.goto(src.as_uri())
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(1500)  # beeswarm layout settles client-side
            out = PRINT_DIR / png
            page.screenshot(path=str(out), full_page=True)
            print(f"captured {rel} -> {out.relative_to(ROOT)} "
                  f"({out.stat().st_size / 1e6:.1f} MB)")
        browser.close()


def img_tag(path: Path, alt: str = "") -> str:
    data = path.read_bytes()
    mime = "image/svg+xml" if path.suffix == ".svg" else "image/png"
    b64 = base64.b64encode(data).decode()
    return f'<img src="data:{mime};base64,{b64}" alt="{html_mod.escape(alt)}"/>'


def build():
    import markdown

    text = DRAFT.read_text(encoding="utf-8")

    # drop the repo-internal Status blockquote (everything from "> **Status.**" to the blank line)
    text = re.sub(r"> \*\*Status\.\*\*.*?\n\n", "", text, count=1, flags=re.S)

    # pull the H1 out; it moves into the title block
    m = re.match(r"# (.+)\n", text)
    title = m.group(1)
    text = text[m.end():]

    # rewire supporting-figure links to appendix anchors
    for target, anchor in LINK_MAP.items():
        text = text.replace(f"]({target})", f"]({anchor})")

    body = markdown.markdown(text, extensions=["tables"])

    # inline every referenced image (paths are relative to paper/)
    body = re.sub(r'<img alt="([^"]*)" src="([^"]+)"\s*/?>', inline_swap, body)

    appendix = ['<div class="appendix"><h2>Appendix: supporting figures</h2>']
    for anchor, rel, caption in APPENDIX:
        p = ROOT / rel
        if not p.exists():
            sys.exit(f"missing appendix figure: {p} (run --capture first?)")
        appendix.append(f'<div id="{anchor}">{img_tag(p)}'
                        f'<p class="caption"><em>{html_mod.escape(caption)}</em></p></div>')
    appendix.append("</div>")

    refs = ['<div class="refs"><h2>References</h2><ul>']
    refs += [f"<li>{html_mod.escape(r)}</li>" for r in REFERENCES]
    refs.append(f"</ul><p class='caption'><em>{html_mod.escape(MATERIALS_NOTE)}</em></p></div>")

    front = f"""<div class="titleblock">
<h1>{html_mod.escape(title)}</h1>
<p class="authors">David Liu</p>
<p class="affil">Northwestern University</p>
<p class="date">July 2026</p>
<p class="funding">Funded by a Northwestern Summer Undergraduate Research Grant (SURG); conducted
with mentorship from Prof. Erik Nisbet, Center for Communication &amp; Public Policy. Gold-standard
coding was LLM-assisted human coding as described in Section 3.4.</p>
</div>"""

    html = (f"<!doctype html><html><head><meta charset='utf-8'>"
            f"<title>{html_mod.escape(title)}</title><style>{CSS}</style></head>"
            f"<body>{front}{body}{''.join(refs)}{''.join(appendix)}</body></html>")

    tmp = ROOT / "outputs" / "reports" / "paper_print.html"
    tmp.write_text(html, encoding="utf-8")

    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.goto(tmp.as_uri())
        page.wait_for_load_state("networkidle")
        page.pdf(path=str(OUT_PDF), format="Letter", print_background=True,
                 display_header_footer=True,
                 header_template="<span></span>",
                 footer_template="<div style='width:100%;text-align:center;"
                                 "font-size:8pt;color:#666;font-family:Georgia,serif;'>"
                                 "<span class='pageNumber'></span></div>",
                 margin={"top": "1in", "bottom": "1in", "left": "1in", "right": "1in"})
        browser.close()
    tmp.unlink()
    print(f"wrote {OUT_PDF.relative_to(ROOT)} ({OUT_PDF.stat().st_size / 1e6:.1f} MB)")


def inline_swap(m):
    """Replace a markdown-emitted <img> with an inlined data-URI version."""
    alt, rel = m.group(1), m.group(2)
    p = (ROOT / "paper" / rel).resolve()
    if not p.exists():
        sys.exit(f"missing figure: {p}")
    return img_tag(p, alt)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--capture", action="store_true",
                    help="screenshot the interactive honeycombs to outputs/figures/print/")
    args = ap.parse_args()
    capture() if args.capture else build()
