"""
Compile the readable cross-arm synthesis markdown into a polished PDF.

The source markdown remains the text source of truth. This script only performs
compilation work: removes the internal status note from the rendered paper,
captures interactive appendix figures as static light-mode PNGs, appends the
supporting figures, and prints the resulting HTML to PDF.

Usage:
    python src/compile_cross_arm_pdf.py
"""
from __future__ import annotations

import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
PAPER_DIR = REPO_ROOT / "paper"
SOURCE_MD = PAPER_DIR / "7.7 - Cross-Arm Synthesis — Readable Paper Draft.md"
FIG_DIR = REPO_ROOT / "outputs" / "figures"
REPORT_DIR = REPO_ROOT / "outputs" / "reports"
OUT_PDF = REPORT_DIR / "7.7 - Cross-Arm Synthesis — Readable Paper Draft.pdf"

PLAYWRIGHT_NODE = (
    REPO_ROOT.parent.parent.parent
    / ".cache"
    / "codex-runtimes"
    / "codex-primary-runtime"
    / "dependencies"
    / "node"
    / "bin"
    / "node"
)
PLAYWRIGHT_NODE_MODULES = (
    REPO_ROOT.parent.parent.parent
    / ".cache"
    / "codex-runtimes"
    / "codex-primary-runtime"
    / "dependencies"
    / "node"
    / "node_modules"
)

CAPTURES = [
    {
        "html": REPO_ROOT / "results" / "pvd_word_partisan_lean.html",
        "selector": "#ov",
        "out": FIG_DIR / "pdf_appendix_values_honeycomb_overview.png",
    },
    {
        "html": REPO_ROOT / "results" / "pvd_word_partisan_lean.html",
        "selector": "#bsw",
        "out": FIG_DIR / "pdf_appendix_values_honeycomb_words.png",
    },
    {
        "html": REPO_ROOT / "results" / "rights_word_partisan_lean_lgbtq.html",
        "selector": "#ov",
        "out": FIG_DIR / "pdf_appendix_rights_honeycomb_lgbtq_overview.png",
    },
    {
        "html": REPO_ROOT / "results" / "rights_word_partisan_lean_lgbtq.html",
        "selector": "#bsw",
        "out": FIG_DIR / "pdf_appendix_rights_honeycomb_lgbtq_words.png",
    },
    {
        "html": REPO_ROOT / "results" / "pvd_word_baseline_flip.html",
        "selector": "#bsvg",
        "out": FIG_DIR / "pdf_appendix_pvd_word_baseline_flip.png",
    },
]


CSS = r"""
:root {
  color-scheme: light;
  --ink: #171717;
  --muted: #5d5d5d;
  --faint: #777;
  --rule: #d6d6d6;
  --paper: #fff;
}

@page {
  size: Letter;
}

* {
  box-sizing: border-box;
}

html,
body {
  margin: 0;
  padding: 0;
  background: var(--paper);
  color: var(--ink);
}

body {
  font-family: Georgia, "Times New Roman", serif;
  font-size: 10.8pt;
  line-height: 1.5;
  text-rendering: optimizeLegibility;
}

main {
  width: 100%;
}

h1,
h2,
h3,
h4 {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  color: var(--ink);
  break-after: avoid;
}

h1 {
  margin: 0 0 0.28in;
  font-size: 25pt;
  line-height: 1.08;
  font-weight: 650;
  letter-spacing: 0;
}

h2 {
  margin: 0.3in 0 0.13in;
  padding-top: 0.06in;
  font-size: 15pt;
  line-height: 1.2;
  font-weight: 650;
  border-top: 0.5pt solid var(--rule);
}

h3 {
  margin: 0.22in 0 0.08in;
  font-size: 12pt;
  line-height: 1.25;
  font-weight: 650;
}

p {
  margin: 0 0 0.115in;
}

a {
  color: #245f9f;
  text-decoration: none;
}

strong {
  font-weight: 700;
}

em {
  font-style: italic;
}

hr {
  border: 0;
  border-top: 0.5pt solid var(--rule);
  margin: 0.24in 0;
}

figure {
  margin: 0.22in 0 0.24in;
  break-inside: avoid;
}

figure img {
  display: block;
  max-width: 100%;
  max-height: 6.75in;
  margin: 0 auto 0.07in;
}

figcaption {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  color: var(--muted);
  font-size: 8.7pt;
  line-height: 1.35;
}

.body-figure figcaption {
  margin-left: 0.03in;
  margin-right: 0.03in;
}

.appendix-note {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  color: var(--muted);
  font-size: 9.3pt;
}

.appendix-figure {
  break-before: page;
}

.appendix-figure img {
  max-height: 7.85in;
}

.appendix-figure.narrow img {
  max-height: 6.8in;
}

.appendix-figure.wide img {
  width: 100%;
}

.appendix-break {
  break-before: page;
  margin-top: 0;
}

.screen-capture img {
  border: 0.5pt solid var(--rule);
}

.appendix-note + .appendix-figure {
  break-before: auto;
}

.source-path {
  color: var(--faint);
  font-size: 8pt;
}

table {
  width: 100%;
  border-collapse: collapse;
  margin: 0.12in 0 0.18in;
  font-size: 9.2pt;
}

th,
td {
  border-bottom: 0.5pt solid var(--rule);
  padding: 0.05in 0.04in;
  vertical-align: top;
}

th {
  text-align: left;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
}
"""


NODE_DRIVER = r"""
const fs = require("fs");
const { chromium } = require("playwright");

async function launch() {
  try {
    return await chromium.launch({ channel: "chrome", headless: true });
  } catch (err) {
    return await chromium.launch({ headless: true });
  }
}

async function capture(capturesPath) {
  const captures = JSON.parse(fs.readFileSync(capturesPath, "utf8"));
  const browser = await launch();
  const page = await browser.newPage({
    viewport: { width: 1200, height: 1800 },
    deviceScaleFactor: 2,
    colorScheme: "light",
  });
  for (const cap of captures) {
    await page.goto(cap.url, { waitUntil: "load" });
    await page.waitForSelector(cap.selector, { timeout: 15000 });
    await page.waitForTimeout(500);
    await page.locator(cap.selector).screenshot({
      path: cap.out,
      animations: "disabled",
      omitBackground: false,
    });
    console.log(`[capture] ${cap.out}`);
  }
  await browser.close();
}

async function pdf(htmlPath, pdfPath) {
  const browser = await launch();
  const page = await browser.newPage({
    viewport: { width: 1100, height: 1400 },
    colorScheme: "light",
  });
  await page.goto(htmlPath, { waitUntil: "load" });
  await page.emulateMedia({ media: "print", colorScheme: "light" });
  await page.pdf({
    path: pdfPath,
    format: "Letter",
    printBackground: true,
    preferCSSPageSize: true,
    displayHeaderFooter: true,
    headerTemplate: "<div></div>",
    footerTemplate: `
      <div style="width:100%;font-size:8px;color:#777;
                  font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif;
                  text-align:center;">
        <span class="pageNumber"></span>
      </div>`,
    margin: {
      top: "0.72in",
      right: "0.72in",
      bottom: "0.82in",
      left: "0.72in",
    },
  });
  console.log(`[pdf] ${pdfPath}`);
  await browser.close();
}

async function main() {
  const mode = process.argv[2];
  if (mode === "capture") return capture(process.argv[3]);
  if (mode === "pdf") return pdf(process.argv[3], process.argv[4]);
  throw new Error(`unknown mode: ${mode}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
"""


def run(cmd: list[str], *, env: dict[str, str] | None = None) -> None:
    print("$ " + " ".join(cmd))
    subprocess.run(cmd, cwd=REPO_ROOT, env=env, check=True)


def require_file(path: Path) -> None:
    if not path.exists():
        raise FileNotFoundError(f"required file missing: {path}")


def node_env() -> tuple[str, dict[str, str]]:
    node = PLAYWRIGHT_NODE if PLAYWRIGHT_NODE.exists() else Path(shutil.which("node") or "")
    if not node:
        raise RuntimeError("Node.js is required for Playwright rendering.")
    if not PLAYWRIGHT_NODE_MODULES.exists():
        raise RuntimeError("Bundled Playwright node_modules not found.")
    env = os.environ.copy()
    existing = env.get("NODE_PATH")
    env["NODE_PATH"] = (
        str(PLAYWRIGHT_NODE_MODULES)
        if not existing
        else str(PLAYWRIGHT_NODE_MODULES) + os.pathsep + existing
    )
    return str(node), env


def strip_status_note(markdown: str) -> str:
    pattern = re.compile(
        r"^(# .+?\n\n)> \*\*Status\.\*\*.*?\n\n---\n\n",
        flags=re.DOTALL,
    )
    return pattern.sub(r"\1", markdown, count=1)


def resolve_asset(path_text: str) -> str:
    if path_text.startswith("http://") or path_text.startswith("https://"):
        return path_text
    return (PAPER_DIR / path_text).resolve().as_uri()


def resolve_markdown_links(markdown: str) -> str:
    def repl(match: re.Match[str]) -> str:
        prefix, label, target = match.groups()
        return f"{prefix}[{label}]({resolve_asset(target)})"

    return re.sub(r"(^|[^!])\[([^\]]+)\]\((\.\./(?:outputs|results)/[^)]+)\)", repl, markdown)


def html_figure(match: re.Match[str]) -> str:
    alt = " ".join(match.group("alt").split())
    src = resolve_asset(match.group("src"))
    caption = " ".join(match.group("caption").split())
    return (
        '<figure class="body-figure">'
        f'<img src="{html.escape(src, quote=True)}" alt="{html.escape(alt, quote=True)}">'
        f"<figcaption>{html.escape(caption)}</figcaption>"
        "</figure>"
    )


def convert_body_figures(markdown: str) -> str:
    pattern = re.compile(
        r"!\[(?P<alt>.*?)\]\((?P<src>\.\./outputs/figures/[^)]+)\)\n\n"
        r"\*(?P<caption>Figure\s+\d+\..*?)\*",
        flags=re.DOTALL,
    )
    return pattern.sub(html_figure, markdown)


def appendix_figure(
    label: str,
    path: Path,
    caption: str,
    *,
    classes: str = "wide",
    source: str | None = None,
) -> str:
    source_html = f'<br><span class="source-path">{html.escape(source or str(path.relative_to(REPO_ROOT)))}</span>'
    return (
        f'<figure class="appendix-figure {classes}">'
        f'<img src="{path.resolve().as_uri()}" alt="{html.escape(caption, quote=True)}">'
        f"<figcaption><strong>Appendix Figure {html.escape(label)}.</strong> "
        f"{html.escape(caption)}{source_html}</figcaption>"
        "</figure>"
    )


def appendix_markdown() -> str:
    return "\n".join(
        [
            '<hr class="appendix-break">',
            "<h2>Appendix: Supporting Figures</h2>",
            '<p class="appendix-note">These are the supporting figures linked from the body. '
            "The three originally interactive HTML views are included as static light-mode captures.</p>",
            appendix_figure(
                "A1",
                FIG_DIR / "values_stance.svg",
                "Values stance audit: the two-thirds-neutral result behind the salience, not endorsement, reading.",
            ),
            appendix_figure(
                "A2",
                FIG_DIR / "rights_validation.svg",
                "Rights-classifier validation against the human answer key.",
            ),
            appendix_figure(
                "A3",
                FIG_DIR / "affected_validation.svg",
                "People-classifier validation against the human answer key.",
            ),
            appendix_figure(
                "A4a",
                FIG_DIR / "pdf_appendix_values_honeycomb_overview.png",
                "Values honeycomb, aggregate panel: frequency-weighted partisan lean by Schwartz value.",
                classes="wide screen-capture",
                source="results/pvd_word_partisan_lean.html",
            ),
            appendix_figure(
                "A4b",
                FIG_DIR / "pdf_appendix_values_honeycomb_words.png",
                "Values honeycomb, word panel: every dictionary word positioned by left-right salience.",
                classes="wide screen-capture",
                source="results/pvd_word_partisan_lean.html",
            ),
            appendix_figure(
                "A5a",
                FIG_DIR / "pdf_appendix_rights_honeycomb_lgbtq_overview.png",
                "Rights-language honeycomb for LGBTQ coverage, aggregate panel: partisan lean by rights family.",
                classes="wide screen-capture",
                source="results/rights_word_partisan_lean_lgbtq.html",
            ),
            appendix_figure(
                "A5b",
                FIG_DIR / "pdf_appendix_rights_honeycomb_lgbtq_words.png",
                "Rights-language honeycomb for LGBTQ coverage, word panel: claim-carrying evidence words by lean.",
                classes="wide screen-capture",
                source="results/rights_word_partisan_lean_lgbtq.html",
            ),
            appendix_figure(
                "A6",
                FIG_DIR / "pdf_appendix_pvd_word_baseline_flip.png",
                "Word-flip view: overall word lean against issue-specific lean.",
                classes="wide screen-capture",
                source="results/pvd_word_baseline_flip.html",
            ),
        ]
    )


def build_preprocessed_markdown() -> str:
    require_file(SOURCE_MD)
    text = SOURCE_MD.read_text(encoding="utf-8")
    text = strip_status_note(text)
    text = convert_body_figures(text)
    text = resolve_markdown_links(text)
    return text.rstrip() + "\n\n" + appendix_markdown() + "\n"


def pandoc_to_fragment(markdown_path: Path, html_path: Path) -> None:
    pandoc = shutil.which("pandoc")
    if not pandoc:
        raise RuntimeError("pandoc is required to convert markdown to HTML.")
    run(
        [
            pandoc,
            "--from=gfm+raw_html",
            "--to=html5",
            "--wrap=none",
            str(markdown_path),
            "-o",
            str(html_path),
        ]
    )


def write_full_html(fragment_path: Path, out_html: Path) -> None:
    fragment = fragment_path.read_text(encoding="utf-8")
    out_html.write_text(
        "<!doctype html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>Same Event, Different Story</title>\n"
        "<style>\n"
        + CSS
        + "\n</style>\n"
        "</head>\n"
        "<body>\n"
        "<main>\n"
        + fragment
        + "\n</main>\n"
        "</body>\n"
        "</html>\n",
        encoding="utf-8",
    )


def capture_appendix_figures(driver: Path, work_dir: Path) -> None:
    for cap in CAPTURES:
        require_file(cap["html"])
        cap["out"].parent.mkdir(parents=True, exist_ok=True)
    captures_json = work_dir / "captures.json"
    captures_json.write_text(
        json.dumps(
            [
                {
                    "url": cap["html"].resolve().as_uri(),
                    "selector": cap["selector"],
                    "out": str(cap["out"].resolve()),
                }
                for cap in CAPTURES
            ],
            indent=2,
        ),
        encoding="utf-8",
    )
    node, env = node_env()
    run([node, str(driver), "capture", str(captures_json)], env=env)


def print_pdf(driver: Path, html_path: Path) -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    node, env = node_env()
    run([node, str(driver), "pdf", html_path.resolve().as_uri(), str(OUT_PDF.resolve())], env=env)


def main() -> None:
    for path in [
        FIG_DIR / "values_stance.svg",
        FIG_DIR / "rights_validation.svg",
        FIG_DIR / "affected_validation.svg",
    ]:
        require_file(path)

    temp_parent = REPO_ROOT / "tmp" / "pdfs"
    temp_parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cross-arm-pdf-", dir=temp_parent) as tmp:
        work_dir = Path(tmp)
        driver = work_dir / "render_driver.js"
        driver.write_text(NODE_DRIVER, encoding="utf-8")

        capture_appendix_figures(driver, work_dir)

        pre_md = work_dir / "cross_arm_compile.md"
        fragment_html = work_dir / "cross_arm_fragment.html"
        full_html = work_dir / "cross_arm_compile.html"
        pre_md.write_text(build_preprocessed_markdown(), encoding="utf-8")
        pandoc_to_fragment(pre_md, fragment_html)
        write_full_html(fragment_html, full_html)
        print_pdf(driver, full_html)

    print(f"[done] wrote {OUT_PDF.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
    except Exception as exc:
        print(f"[error] {exc}", file=sys.stderr)
        sys.exit(1)
