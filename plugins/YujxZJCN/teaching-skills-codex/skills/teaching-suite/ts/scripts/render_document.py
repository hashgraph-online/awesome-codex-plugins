#!/usr/bin/env python3
"""Document renderer — Markdown teaching artifacts → DOCX / PDF.

Closes the adoption gap where the syllabus, exam paper, rubric, and project brief were
Markdown-only. Uses Pandoc (DOCX) and Pandoc + a PDF engine (PDF), with automatic
CJK font detection (so Chinese documents never silently drop glyphs), automatic
--resource-path resolution (so images work from any working directory), and honest
graceful degradation.

Usage:
  python3 scripts/render_document.py syllabus.md --to docx
  python3 scripts/render_document.py exam.md --to pdf -o exam.pdf
  python3 scripts/render_document.py syllabus.md --to docx --reference-doc dept_template.docx
  python3 scripts/render_document.py exam_zh.md --to pdf --cjk-font "Songti SC"
  python3 scripts/render_document.py syllabus.md --to pdf --require-tools

Exit: 0 = rendered (or source-only fallback reported) · 1 = render failed ·
      2 = usage/input error · 3 = missing required tool (--require-tools)
"""

import argparse
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

PDF_ENGINES = ["tectonic", "xelatex", "weasyprint", "wkhtmltopdf"]
CJK_RE = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")
PREFERRED_CJK_FONTS = [
    "Noto Serif CJK SC",
    "Noto Sans CJK SC",
    "PingFang SC",
    "Songti SC",
    "Hiragino Sans GB",
    "STSong",
    "SimSun",
    "Microsoft YaHei",
]


def have(tool):
    return shutil.which(tool) is not None


def detect():
    return {"pandoc": have("pandoc"),
            "pdf_engines": [e for e in PDF_ENGINES if have(e)]}


def has_cjk(path):
    try:
        text = Path(path).read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return False
    return bool(CJK_RE.search(text))


def detect_cjk_font():
    """Detect an available CJK system font, or fall back to a sensible OS default."""
    if have("fc-list"):
        try:
            out = subprocess.run(
                ["fc-list", ":lang=zh", "family"],
                capture_output=True, text=True, timeout=5,
            ).stdout
            available = {f.strip() for line in out.splitlines() for f in line.split(",") if f.strip()}
            for cand in PREFERRED_CJK_FONTS:
                if cand in available:
                    return cand
        except Exception:
            pass
    sysname = platform.system().lower()
    if sysname == "darwin":
        return "PingFang SC"
    if sysname == "windows":
        return "Microsoft YaHei"
    return "Noto Serif CJK SC"


def build_pandoc_cmd(src, to, out, engine=None, reference_doc=None, cjk_font=None):
    src = Path(src)
    cmd = ["pandoc", str(src), "-o", str(out), f"--resource-path={src.resolve().parent}"]
    if to == "docx":
        if reference_doc:
            cmd += ["--reference-doc", str(reference_doc)]
    elif to == "pdf":
        cmd += [f"--pdf-engine={engine}"]
        if engine in ("xelatex", "tectonic") and (cjk_font or has_cjk(src)):
            chosen = cjk_font or detect_cjk_font()
            cmd += ["-V", f"CJKmainfont={chosen}"]
    return cmd


def render(src, to, out=None, reference_doc=None, cjk_font=None, require_tools=False):
    src = Path(src)
    if not src.exists():
        raise FileNotFoundError(src)
    out = Path(out) if out else src.with_suffix("." + to)
    tools = detect()

    if not tools["pandoc"]:
        print("Pandoc not found — cannot render. Markdown source is unchanged.\n"
              "  Install: brew install pandoc   (macOS) | apt-get install pandoc (Debian)\n"
              f"  Would produce: {out}", file=sys.stderr)
        return 3 if require_tools else 0

    engine = None
    if to == "pdf":
        engine = tools["pdf_engines"][0] if tools["pdf_engines"] else None
        if not engine:
            print("Pandoc is installed but no PDF engine found.\n"
                  f"  Install one of: {', '.join(PDF_ENGINES)}  (e.g. brew install tectonic)\n"
                  "  DOCX works now: rerun with --to docx", file=sys.stderr)
            return 3 if require_tools else 0
    elif to != "docx":
        print(f"error: unknown target '{to}' (use docx or pdf)", file=sys.stderr)
        return 2

    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = build_pandoc_cmd(src, to, out, engine=engine, reference_doc=reference_doc, cjk_font=cjk_font)
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"render failed:\n{res.stderr.strip()}", file=sys.stderr)
        return 1
    if not out.exists():
        print("render reported success but output is missing", file=sys.stderr)
        return 1
    print(f"rendered: {out}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("source", nargs="?", help="markdown artifact")
    ap.add_argument("--to", choices=["docx", "pdf"])
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--reference-doc", default=None,
                    help="institutional .docx template to match (DOCX only)")
    ap.add_argument("--cjk-font", default=None,
                    help="override CJKmainfont for Chinese/Japanese/Korean PDF rendering")
    ap.add_argument("--require-tools", action="store_true",
                    help="exit with code 3 instead of 0 when Pandoc/PDF engine is absent")
    ap.add_argument("--detect", action="store_true", help="report available toolchain and exit")
    args = ap.parse_args(argv)
    if args.detect:
        t = detect()
        print(f"pandoc: {'yes' if t['pandoc'] else 'no'} · "
              f"pdf engines: {', '.join(t['pdf_engines']) or 'none'} · "
              f"default CJK font: {detect_cjk_font()}")
        return 0
    if not args.source or not args.to:
        ap.error("source and --to are required (or use --detect)")
        return 2
    try:
        return render(args.source, args.to, args.out, args.reference_doc,
                      cjk_font=args.cjk_font, require_tools=args.require_tools)
    except Exception as ex:
        print(f"error: {type(ex).__name__}: {ex}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
