"""Render a trusted PDF or SVG in memory with PyMuPDF and flag review items."""
import argparse
import json
import math
from pathlib import Path


def inspect(path, width_mm=None, min_pt=6, labels=()):
    import fitz
    kind = path.suffix.lower()[1:]
    if kind not in {"pdf", "svg"}:
        raise ValueError("expected PDF or SVG")
    if not math.isfinite(min_pt) or min_pt <= 0:
        raise ValueError("invalid text threshold")
    if width_mm is not None and (not math.isfinite(width_mm) or width_mm <= 0):
        raise ValueError("invalid display width")
    with fitz.open(stream=path.read_bytes(), filetype=kind) as doc:
        if not doc.page_count or doc.needs_pass or (kind == "pdf" and
                                                   (not doc.is_pdf or doc.is_repaired)):
            raise ValueError("incomplete, repaired or locked export")
        if kind == "svg":
            # SVG conversion may turn text into paths. Record that limitation.
            data = doc.convert_to_pdf()
            with fitz.open(stream=data, filetype="pdf") as pdf:
                return inspect_pages(pdf, width_mm, min_pt, labels)
        return inspect_pages(doc, width_mm, min_pt, labels)


def inspect_pages(doc, width, min_pt, labels):
    import fitz
    issues = []
    text = []
    for index, page in enumerate(doc, 1):
        rect = page.rect
        if rect.is_empty or rect.is_infinite:
            raise ValueError("invalid page bounds")
        scale = min(2, 1800 / max(rect.width, rect.height))
        image = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
        if not image.width or not image.height or image.is_unicolor:
            issues.append([index, "blank or uniform rendering"])
        if page.rotation:
            issues.append([index, "verify rotated labels visually"])
        ratio = width * 72 / (25.4 * rect.width) if width else 1
        spans = [s for block in page.get_text("dict", flags=0).get("blocks", [])
                 for line in block.get("lines", []) for s in line.get("spans", [])
                 if s["text"].strip()]
        if not spans:
            issues.append([index, "no extractable labels, inspect raster or paths"])
        for span in spans:
            text.append(span["text"])
            if span["size"] * ratio < min_pt - 0.001:
                issues.append([index, "small text", span["text"]])
            if not rect.contains(fitz.Rect(span["bbox"]) * page.rotation_matrix):
                issues.append([index, "possible clipping", span["text"]])
    for label in labels:
        if label not in " ".join(text):
            issues.append(["document", "missing label", label])
    return {"pages_rendered": len(doc), "review": issues}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--width-mm", type=float)
    parser.add_argument("--min-pt", type=float, default=6)
    parser.add_argument("--labels", nargs="*", default=[])
    try:
        report = inspect(**vars(parser.parse_args()))
    except (ImportError, OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    raise SystemExit(int(bool(report["review"])))
