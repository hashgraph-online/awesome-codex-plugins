#!/usr/bin/env python3
"""Convert the PNG and JPEG files of a directory to WebP or AVIF, next to the originals.

Usage: images.py DIR --to webp|avif [--quality 0-100]

Originals are never changed or removed; update the references in the code yourself. A result
that is not smaller than its source is discarded. Exit code 3: the encoder is not installed.
"""
import argparse
import json
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

SOURCES = (".png", ".jpg", ".jpeg")
SKIP_DIRS = {".git", "node_modules", "vendor"}
TOOLS = {"webp": "cwebp", "avif": "avifenc"}
INSTALL = {
    "cwebp": "apt install webp | dnf install libwebp-tools | brew install webp",
    "avifenc": "apt install libavif-bin | dnf install libavif-tools | brew install libavif",
}


def plan(directory, target):
    """Return [(source, output)]; sources sharing a stem keep their extension in the output name."""
    sources = sorted(
        path for path in directory.rglob("*")
        if path.is_file() and path.suffix.lower() in SOURCES
        and not SKIP_DIRS.intersection(path.relative_to(directory).parts[:-1])
    )
    stems = Counter(path.with_suffix("") for path in sources)
    return [(path, path.with_name(f"{path.name}.{target}") if stems[path.with_suffix("")] > 1
             else path.with_suffix(f".{target}")) for path in sources]


def command(tool, source, output, quality):
    if tool == "cwebp":
        return [tool, "-quiet", "-q", str(quality), str(source), "-o", str(output)]
    return [tool, "-q", str(quality), str(source), str(output)]


def convert(directory, target, quality, tool):
    result = {"converted": [], "skipped": [], "failed": []}
    for source, output in plan(directory, target):
        if output.exists():
            result["skipped"].append({"source": str(source), "reason": "output already exists"})
            continue
        run = subprocess.run(command(tool, source, output, quality), capture_output=True, text=True)
        if run.returncode or not output.exists():
            output.unlink(missing_ok=True)
            result["failed"].append({"source": str(source), "error": run.stderr.strip()[-300:]})
            continue
        before, after = source.stat().st_size, output.stat().st_size
        if after >= before:
            output.unlink()
            result["skipped"].append({"source": str(source), "reason": "result was not smaller"})
            continue
        result["converted"].append(
            {"source": str(source), "output": str(output), "bytes_before": before, "bytes_after": after})
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description="Convert images to WebP or AVIF.")
    parser.add_argument("directory", type=Path)
    parser.add_argument("--to", required=True, choices=sorted(TOOLS), dest="target")
    parser.add_argument("--quality", type=int, help="default: 80 for webp, 60 for avif")
    args = parser.parse_args(argv)
    if not args.directory.is_dir():
        print(f"error: {args.directory} is not a directory", file=sys.stderr)
        return 2
    tool = TOOLS[args.target]
    if not shutil.which(tool):
        print(f"error: {tool} is not in PATH. To install it: {INSTALL[tool]}", file=sys.stderr)
        return 3
    quality = args.quality if args.quality is not None else {"webp": 80, "avif": 60}[args.target]
    result = convert(args.directory, args.target, quality, tool)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
