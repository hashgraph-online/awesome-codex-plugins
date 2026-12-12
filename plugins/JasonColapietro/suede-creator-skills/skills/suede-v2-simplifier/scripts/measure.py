"""Read-only scoped source inventory and comparison. Python 3.9+, no dependencies."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

EXT = set("py rb rs go js jsx cjs mjs ts tsx mts cts vue svelte swift kt kts java css scss html sql php c cpp h hpp sh dart cs md mdx".split())
SKIP = {".git", ".next", ".venv", "node_modules", "vendor", "dist", "build", "coverage", "__pycache__", "generated", "target"}
METRICS = ("files", "nonblank_lines", "bytes", "duplicate_copies")


def inventory(root, scope):
    # Git respects ignore rules and includes new, untracked source in the working tree.
    result = subprocess.run(["git", "--literal-pathspecs", "ls-files", "-z", "--cached",
                             "--others", "--exclude-standard", "--", *scope],
                            cwd=root, check=True, stdout=subprocess.PIPE)
    files = {}
    skipped = []
    for name in sorted(set(result.stdout.decode().split("\0")) - {""}):
        rel = Path(name)
        if SKIP.intersection(rel.parts) or rel.suffix[1:].lower() not in EXT:
            continue
        if name.endswith((".min.js", ".min.css", ".generated.ts", ".generated.tsx")):
            continue
        path = root / rel
        if path.is_symlink() or path.resolve() != path:
            skipped.append(name)
            continue
        if not path.exists():  # tracked deletion
            continue
        if not path.is_file() or path.stat().st_size > 2_000_000:
            skipped.append(name)
            continue
        raw = path.read_bytes()
        try:
            lines = raw.decode("utf-8").splitlines()
        except UnicodeDecodeError:
            skipped.append(name)
            continue
        if b"\0" in raw:
            skipped.append(name)
            continue
        files[name] = {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
                       "nonblank_lines": sum(bool(line.strip()) for line in lines)}
    return files, skipped


def totals(files):
    hashes = [f["sha256"] for f in files.values() if f["nonblank_lines"]]
    return {"files": len(files), "duplicate_copies": len(hashes) - len(set(hashes)),
            **{k: sum(f[k] for f in files.values()) for k in ("nonblank_lines", "bytes")}}


def compare(before, after):
    if before["version"] != after["version"] or before["scope"] != after["scope"]:
        raise ValueError("mismatched scope or schema")
    a, b = before["inventory"], after["inventory"]
    old, new = totals(a), totals(b)
    return {"before": old, "after": new, "delta": {k: new[k] - old[k] for k in METRICS},
            "removed": sorted(a.keys() - b.keys()), "added": sorted(b.keys() - a.keys()),
            "modified": sorted(k for k in a.keys() & b.keys() if a[k] != b[k]),
            "skipped_before": before["skipped"], "skipped_after": after["skipped"],
            "behavior": "unverified by source counts"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", help="literal paths relative to Git root")
    parser.add_argument("--baseline", type=Path, help="previous snapshot JSON")
    args = parser.parse_args()
    root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip()).resolve()
    scope = sorted({str(Path(p)) for p in args.paths})
    for p in scope:
        if not p or Path(p).is_absolute() or ".." in Path(p).parts or (root / p).resolve() != root / p:
            parser.error("use literal, relative paths within the checkout, without symlinks")
    files, skipped = inventory(root, scope)
    snap = {"version": 1, "scope": scope, "inventory": files, "skipped": skipped, "summary": totals(files)}
    if args.baseline:
        before = json.loads(args.baseline.read_text(encoding="utf-8"))
        if not before["inventory"]:
            parser.error("empty baseline")
        output = compare(before, snap)
    elif not files:
        parser.error("no supported source found")
    else:
        output = snap
    print(json.dumps(output, indent=2, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError, KeyError, TypeError) as exc:
        sys.exit(f"Cannot measure: {exc}")
