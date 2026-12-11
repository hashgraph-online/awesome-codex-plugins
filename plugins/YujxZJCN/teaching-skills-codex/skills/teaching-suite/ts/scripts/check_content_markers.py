#!/usr/bin/env python3
"""Content-marker finalization check.

Scans the artifacts a course has produced for unresolved honesty markers —
`[NEEDS PROFESSOR INPUT: ...]` (institutional/contextual facts the suite refuses to
invent), `[VERIFY: ...]` (domain claims the model could not confirm), plus
`[MATERIAL GAP]`, `[NEEDS CONTENT]`, and `[PENDING RENDER]`.

These markers are correct and expected in a draft; the point of this check is to make
them VISIBLE at finalization (Gate 3.5 / before Stage 4 student release) so a syllabus
never reaches students with an unfilled policy, and a lesson never goes out with an
unverified claim.

Usage:
  python3 scripts/check_content_markers.py <passport.yaml|dir> [--strict] [--json]
  python3 scripts/check_content_markers.py --files a.md b.md [--strict] [--json]

Default: advisory (lists every marker with file:line, exit 0). `--strict` exits 1 if any
unresolved marker remains — use when finalizing (Gate 3.5 / Quality Gate T4).

Exit: 0 = ok (or advisory) · 1 = markers found under --strict · 2 = error
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

MARKER = re.compile(
    r"\[(NEEDS PROFESSOR INPUT|VERIFY|MATERIAL GAP|NEEDS CONTENT|PENDING RENDER|BIAS-CHECK|TONE SHIFT)\b[^\]]*\]"
)
# Ignore markers used purely as meta-documentation:
# - headings that name a bare tag label (e.g. "## [VERIFY] items to confirm"), NOT placeholders with ": ..."
# - inline backticked prose (`[VERIFY]`)
# - resolved-checklist labels like "**[VERIFY] items in this sheet:** none."
META_HEADING_RE = re.compile(
    r"^\s*#{1,6}\s+.*\[(?:VERIFY|NEEDS PROFESSOR INPUT|MATERIAL GAP|NEEDS CONTENT|PENDING RENDER|BIAS-CHECK|TONE SHIFT)\](?!\s*:)",
    re.I,
)
INLINE_CODE_RE = re.compile(r"`[^`]*`")
INLINE_COMMENT_RE = re.compile(r"<!--.*?-->")
META_NONE_RE = re.compile(
    r"^\s*(?:[-*]\s*(?:\[[ xX]\]\s*)?)?(?:\*\*)?\[(?:VERIFY|NEEDS PROFESSOR INPUT)\][^*]*(?:\*\*)?:?\s*(?:none\.?|n/a|0|无)\s*$",
    re.I,
)
META_CHECKLIST_RE = re.compile(
    r"^\s*-\s*\[[ xX]\]\s*All\s+\[(?:VERIFY|NEEDS PROFESSOR INPUT)\]\s+items",
    re.I,
)


def artifact_paths(passport_path):
    target = Path(passport_path)
    if target.is_dir():
        candidate = target / "course_passport.yaml"
        if candidate.is_file():
            target = candidate
        else:
            return sorted(
                p for p in target.rglob("*.md")
                if p.is_file()
                and not any(
                    part.startswith(".") or part in ("node_modules", "__pycache__")
                    for part in p.relative_to(target).parts
                )
            )
    from check_passport import load_passport
    p = load_passport(target)
    base = target.parent
    paths = []
    for a in p.get("artifacts") or []:
        if a.get("path"):
            paths.append(base / a["path"])
    for a in p.get("assessment_plan") or []:
        if a.get("artifact_ref"):
            paths.append(base / a["artifact_ref"])
    for w in p.get("schedule") or []:
        for r in w.get("artifact_refs") or []:
            paths.append(base / r)
    # de-dup, keep only existing markdown/text files
    seen, out = set(), []
    for fp in paths:
        if fp in seen:
            continue
        seen.add(fp)
        if fp.is_file() and fp.suffix in (".md", ".txt", ""):
            out.append(fp)
    return out


def scan(files):
    findings = []
    for fp in files:
        try:
            text = fp.read_text(encoding="utf-8")
        except Exception:
            continue
        in_html_comment = False
        for i, line in enumerate(text.splitlines(), 1):
            work = line
            if in_html_comment:
                end_idx = work.find("-->")
                if end_idx == -1:
                    continue
                work = work[end_idx + 3:]
                in_html_comment = False
            # Strip complete inline HTML comments first
            work = INLINE_COMMENT_RE.sub("", work)
            # Handle start of a multi-line HTML comment
            start_idx = work.find("<!--")
            if start_idx != -1:
                work = work[:start_idx]
                in_html_comment = True
            if not work.strip():
                continue
            if META_NONE_RE.match(work) or META_CHECKLIST_RE.match(work):
                continue
            # Strip inline code spans so prose mentioning `[VERIFY]` as a concept does not trigger
            cleaned = INLINE_CODE_RE.sub("", work)
            # Skip meta-documentation headings like "## [VERIFY] items", while STILL catching
            # unfilled heading placeholders like "## Week 5: [NEEDS PROFESSOR INPUT: topic]"
            if META_HEADING_RE.match(cleaned) and not re.search(
                r"\[(?:NEEDS PROFESSOR INPUT|VERIFY|MATERIAL GAP|NEEDS CONTENT|PENDING RENDER|BIAS-CHECK|TONE SHIFT)\s*:",
                cleaned,
            ):
                continue
            for m in MARKER.finditer(cleaned):
                findings.append({"file": str(fp), "line": i, "marker": m.group(0)})
    return findings


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("passport", nargs="?")
    ap.add_argument("--files", nargs="*")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.files:
            files = [Path(f) for f in args.files]
        elif args.passport:
            files = artifact_paths(args.passport)
        else:
            ap.error("provide a passport or --files")
            return 2
    except Exception as ex:
        print(f"error: {type(ex).__name__}: {ex}", file=sys.stderr)
        return 2

    findings = scan(files)
    n = len(findings)
    needs = sum(1 for f in findings if f["marker"].startswith("[NEEDS PROFESSOR"))
    verify = sum(1 for f in findings if f["marker"].startswith("[VERIFY"))
    other = n - needs - verify

    if args.json:
        print(json.dumps({
            "count": n,
            "needs_professor_input": needs,
            "verify": verify,
            "other": other,
            "files_scanned": len(files),
            "strict_pass": not (n and args.strict),
            "findings": findings,
        }, indent=2, ensure_ascii=False))
    else:
        for f in findings:
            tag = f["marker"][1:].split(":")[0].split("]")[0]
            print(f"[{tag}] {f['file']}:{f['line']}  {f['marker']}")
        print(f"{n} unresolved marker(s): {needs} NEEDS PROFESSOR INPUT, {verify} VERIFY, "
              f"{other} other across {len(files)} artifact(s)")
        if n and args.strict:
            print("STRICT: unresolved markers block finalization", file=sys.stderr)

    if n and args.strict:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
