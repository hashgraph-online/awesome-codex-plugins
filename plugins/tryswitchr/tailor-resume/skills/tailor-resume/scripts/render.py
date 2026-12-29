#!/usr/bin/env python3
"""Print an HTML resume to PDF with an installed Chrome, Chromium, Edge or Brave, then report its pages and text.

Usage: python3 render.py tailored.html tailored.pdf [--fit] [--browser PATH]

--fit    For pages made from assets/resume.html: finds the roomiest text size, spacing and margins that still hold
         everything on one page, and saves that setting (--fit in the page's :root) in the HTML.

Uses only Python's standard library. It writes the PDF you name and, with --fit, that one setting in the HTML. Network
requests from the page are blocked, but a page can still embed local files, so keep markup copied from a job posting out.
"""
import argparse
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import zlib

NAMES = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "brave-browser", "chrome", "msedge"]
MAC = ["Google Chrome", "Chromium", "Microsoft Edge", "Brave Browser"]
WINDOWS = ["Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe",
           "BraveSoftware/Brave-Browser/Application/brave.exe"]
ONLINE = re.compile(r"""(?:<link\b[^>]*\bhref|\bsrc)\s*=\s*["']?(?:https?:)?//|url\(\s*["']?(?:https?:)?//|@import\s+["'](?:https?:)?//""", re.I)
SETTING = re.compile(r"(--fit:\s*)([\d.]+)(\s*;)")

DRAWN = ("Fix this: the bullets are drawn, not written, so they are missing from the text. Add these to the page's styles and run "
         'this again: li { list-style: none; } li::before { content: "\u2022"; display: inline-block; width: 1em; margin-left: -1em; }')
JOINS = ('Fix this: letters such as "fi" are joined into one character, which hiring software can misread. Add this to the page\'s '
         "styles and run this again: * { font-variant-ligatures: none !important; }")


def has_joined_letters(pdf):
    """Whether the PDF's own character tables name a joined letter (U+FB00 to U+FB06). pdftotext hides them by splitting them."""
    for stream in re.findall(rb"stream\r?\n(.*?)endstream", pdf, re.S):
        try:
            table = zlib.decompressobj().decompress(stream)
        except zlib.error:
            continue
        if b"begincmap" in table and re.search(rb"<FB0[0-6]>", table, re.I):
            return True
    return False


def warn_about_text(html, pdf):
    """Two things that look right on the page but can reach hiring software wrong."""
    if has_joined_letters(pdf):
        print(JOINS)
    if re.search(r"<li\b", html, re.I) and not re.search(r"\u2022|\\2022|&bull;|&#8226;|&#x2022;", html, re.I):
        print(DRAWN)


def find_browser():
    paths = [shutil.which(name) for name in NAMES]
    paths += [f"/Applications/{app}.app/Contents/MacOS/{app}" for app in MAC]
    folders = ["C:/Program Files", "C:/Program Files (x86)", pathlib.Path.home() / "AppData/Local"]
    paths += [f"{folder}/{app}" for folder in folders for app in WINDOWS]
    return next((path for path in paths if path and pathlib.Path(path).exists()), None)


def run(browser, *options):
    """Run the browser once, out of sight and offline, and return what it printed and any errors."""
    answer = None
    try:
        with tempfile.TemporaryDirectory() as profile:
            command = [browser, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={profile}",
                       "--host-resolver-rules=MAP * ~NOTFOUND", "--proxy-server=http://nowhere.invalid", "--proxy-bypass-list=<-loopback>",
                       *options]
            result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
            answer = result.stdout, result.stderr[-600:]
    except subprocess.TimeoutExpired:
        return "", "It took longer than a minute."
    except OSError as error:
        # The browser can still be writing to its folder as that is cleared, which doesn't matter once it has answered.
        if answer is None:
            return "", str(error)
    return answer


def print_pdf(browser, source, target):
    """Print the page and return how many pages it takes."""
    target.unlink(missing_ok=True)
    _, errors = run(browser, "--no-pdf-header-footer", f"--print-to-pdf={target}", source.as_uri())
    if not target.exists():
        sys.exit(f"The browser made no PDF.\n{errors}")
    return len(re.findall(rb"/Type\s*/Page(?!s)", target.read_bytes()))


# Runs in a copy of the page: lays it out at the paper's width and tries each setting, roomiest first.
MEASURE = """<script>
document.fonts.ready.then(() => {
	const page = [...document.styleSheets].flatMap((sheet) => [...sheet.cssRules]).find((rule) => rule instanceof CSSPageRule).style;
	const letter = /letter/i.test(page.size);
	const mm = 96 / 25.4;
	const probe = document.body.appendChild(document.createElement("div"));
	probe.style.cssText = `position:absolute;margin:${page.margin}`;
	const edge = getComputedStyle(probe);
	const [top, right, bottom, left] = ["Top", "Right", "Bottom", "Left"].map((side) => parseFloat(edge["margin" + side]));
	probe.remove();
	const height = (letter ? 279.4 : 297) * mm - top - bottom;
	document.body.style.width = `${(letter ? 215.9 : 210) * mm - left - right}px`;
	let best = 0;
	for (let step = 20; step > 0; step--) {
		document.documentElement.style.setProperty("--fit", step / 20);
		if (document.body.getBoundingClientRect().height <= height) { best = step / 20; break; }
	}
	document.documentElement.setAttribute("data-best-fit", best);
});
</script>"""


def fit(browser, source, target):
    """Save the largest setting, from 0 (tight) to 1 (roomy), that stays on one page."""
    try:
        original = source.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        sys.exit(f"Can't read {source} as UTF-8 text. Fit this page by hand instead.")
    if len(SETTING.findall(original)) != 1:
        sys.exit("--fit needs the one --fit setting that assets/resume.html has in :root. Fit this page by hand instead.")

    # Measured in a copy beside the page, so its fonts and pictures still load.
    copy = source.with_name(f".{source.stem}-measure.html")
    try:
        copy.write_text(original + MEASURE, encoding="utf-8")
        printed, _ = run(browser, "--virtual-time-budget=4000", "--dump-dom", copy.as_uri())
    finally:
        copy.unlink(missing_ok=True)
    found = re.search(r'data-best-fit="([\d.]+)"', printed)
    value = float(found[1]) if found else 0.5

    # Print to check it, stepping down in case print breaks a line differently.
    try:
        while True:
            source.write_text(SETTING.sub(rf"\g<1>{value:g}\g<3>", original), encoding="utf-8")
            pages = print_pdf(browser, source, target)
            if pages == 1 or value == 0:
                break
            value = max(0, round(value - 0.05, 2))
    except BaseException:
        source.write_text(original, encoding="utf-8")
        raise
    if pages > 1:
        print("Too much for one page even at the tightest setting: cut the weakest lines and run this again.")
    return value, pages


def main():
    parser = argparse.ArgumentParser(usage=__doc__)
    parser.add_argument("source")
    parser.add_argument("target")
    parser.add_argument("--fit", action="store_true")
    parser.add_argument("--browser")
    options = parser.parse_args()
    source, target = pathlib.Path(options.source).resolve(), pathlib.Path(options.target).resolve()
    # Swapped or repeated names would otherwise replace the resume with a PDF.
    if source.suffix.lower() not in (".html", ".htm") or target.suffix.lower() != ".pdf":
        sys.exit("Give the HTML file first and the PDF second, for example: render.py tailored.html tailored.pdf")
    if not source.exists():
        sys.exit(f"No such file: {source}")
    browser = options.browser or find_browser()
    if not browser:
        sys.exit("No Chrome, Chromium, Edge or Brave found. Give its path with --browser, or open the HTML and print it to PDF.")
    html = source.read_text(encoding="utf-8", errors="ignore")
    if ONLINE.search(html):
        print("Note: this page loads fonts, styles or pictures from the internet, which is blocked here, so the PDF will look "
              "different. Save those files beside the HTML and link to them there, or print the page from a browser.")
    if "fonts/" in html and not (source.parent / "fonts").is_dir():
        print("Note: the fonts folder isn't beside the HTML, so another typeface is used.")
    if options.fit:
        value, count = fit(browser, source, target)
        print(f"Fit: {value:g} (0 is tight, 1 is roomy)" + ("  <- crowded: cut the weakest line and run this again" if value < 0.25 else ""))
    else:
        count = print_pdf(browser, source, target)
    print(f"{target}\nPages: {count}" + ("" if count == 1 else "  <- more than one page"))
    if shutil.which("pdftotext"):
        text = subprocess.run(["pdftotext", "-layout", str(target), "-"], capture_output=True, text=True,
                              encoding="utf-8", errors="replace").stdout
        print("\nText that software reads from it:\n\n" + text.strip() + "\n")
    else:
        print("pdftotext isn't installed, so check the wording in the HTML and open the PDF to look at the page.")
    warn_about_text(html, target.read_bytes())


if __name__ == "__main__":
    main()
