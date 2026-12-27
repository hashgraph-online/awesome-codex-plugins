#!/usr/bin/env python3
"""Generate and validate CITATION.cff (Citation File Format 1.2.0) for software or datasets.

  make      build CITATION.cff from a JSON metadata file (nothing is invented: missing required data is an error)
  validate  check an existing CITATION.cff against the required keys and the value formats (offline)

Input JSON keys for `make`: title, authors[{family, given, orcid?, affiliation?, email?}] (or {name} for an
organisation), version?, date_released? (YYYY-MM-DD), doi?, license? (SPDX id), repository_code?, url?,
keywords[]?, abstract?, type? ("software" default, or "dataset"), message?.

Usage:
    python cff_tool.py make meta.json --out CITATION.cff
    python cff_tool.py validate CITATION.cff --json -
    python cff_tool.py validate CITATION.cff --require-doi --require-version

The validator reads the flat structure of a normal CITATION.cff (top-level keys, lists of strings, author
mappings). It does not implement full YAML or the full JSON schema; license ids and URLs are shape-checked only.

Exit codes: 0 = valid / written; 1 = validation errors; 2 = unreadable input or bad arguments.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

SCHEMA = "cff_tool/1"
CFF_VERSION = "1.2.0"  # see references/cff_facts.yaml
REQUIRED = ("cff-version", "message", "title", "authors")
DEFAULT_MESSAGE = "If you use this software, please cite it using the metadata from this file."
ORCID_URL = re.compile(r"^https://orcid\.org/(\d{4}-\d{4}-\d{4}-\d{3}[\dX])$")
DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$")
SPDX_SHAPE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.+-]*$")
PLACEHOLDER = re.compile(r"\b(todo|tbd|xxx+|lorem ipsum|fixme|changeme)\b", re.I)


def _utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def orcid_checksum_ok(orcid: str) -> bool:
    digits = orcid.replace("-", "")
    total = 0
    for ch in digits[:-1]:
        total = (total + int(ch)) * 2
    check = (12 - total % 11) % 11
    return digits[-1] == ("X" if check == 10 else str(check))


def q(value: object) -> str:
    """Double-quoted YAML scalar (JSON strings are valid YAML double-quoted strings)."""
    return json.dumps(str(value), ensure_ascii=False)


def parse_cff(text: str) -> dict:
    """Parse the flat subset used by CITATION.cff: scalars, lists of scalars, lists of one-level mappings."""
    data: dict = {}
    key: str | None = None
    item: dict | None = None
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        line = raw.strip()
        if indent == 0:
            m = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
            if not m:
                raise ValueError(f"cannot parse line: {raw!r}")
            key, val = m.group(1), m.group(2).strip()
            data[key] = _scalar(val) if val else []
            item = None
        elif key is not None and line.startswith("- "):
            body = line[2:].strip()
            lst = data[key] if isinstance(data[key], list) else []
            data[key] = lst
            mm = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", body)
            if mm and not body.startswith(('"', "'")):
                item = {mm.group(1): _scalar(mm.group(2))}
                lst.append(item)
            else:
                item = None
                lst.append(_scalar(body))
        elif item is not None:
            mm = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
            if not mm:
                raise ValueError(f"cannot parse line: {raw!r}")
            item[mm.group(1)] = _scalar(mm.group(2))
        elif isinstance(data.get(key), str):
            data[key] += " " + line  # folded continuation of a long scalar
    return data


def _scalar(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
        try:
            return json.loads(val) if val[0] == '"' else val[1:-1]
        except ValueError:
            return val[1:-1]
    return val


def validate(data: dict, require_doi: bool = False, require_version: bool = False) -> list[dict]:
    out: list[dict] = []

    def add(level: str, code: str, msg: str) -> None:
        out.append({"level": level, "code": code, "message": msg})

    for k in REQUIRED:
        if k not in data or data[k] in ("", [], None):
            add("error", "missing-required", f"required key '{k}' is missing or empty")
    if data.get("cff-version") and data["cff-version"] != CFF_VERSION:
        add("warning", "cff-version", f"cff-version is {data['cff-version']!r}; this tool checks {CFF_VERSION}")
    authors = data.get("authors")
    if isinstance(authors, list):
        for i, a in enumerate(authors):
            if not isinstance(a, dict) or not (a.get("family-names") or a.get("name")):
                add("error", "bad-author", f"authors[{i}] needs family-names (and given-names) or name")
                continue
            if "orcid" in a:
                m = ORCID_URL.match(str(a["orcid"]))
                if not m:
                    add("error", "bad-orcid", f"authors[{i}].orcid must look like https://orcid.org/0000-0000-0000-000X")
                elif not orcid_checksum_ok(m.group(1)):
                    add("error", "orcid-checksum", f"authors[{i}].orcid {m.group(1)} fails the check digit")
    elif "authors" in data:
        add("error", "bad-authors", "authors must be a list")
    if "date-released" in data:
        try:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(data["date-released"])):
                raise ValueError
            dt.date.fromisoformat(str(data["date-released"]))
        except ValueError:
            add("error", "bad-date", f"date-released {data['date-released']!r} must be a real date YYYY-MM-DD")
    if "doi" in data and not DOI_RE.match(str(data["doi"])):
        add("error", "bad-doi", f"doi {data['doi']!r} must look like 10.xxxx/suffix (no https://doi.org/ prefix)")
    if require_doi and "doi" not in data:
        add("error", "doi-required", "doi is required by --require-doi (mint one via a repository first)")
    if require_version and not data.get("version"):
        add("error", "version-required", "version is required by --require-version")
    if "license" in data:
        lic = data["license"] if isinstance(data["license"], list) else [data["license"]]
        for v in lic:
            if not isinstance(v, str) or not SPDX_SHAPE.match(v):
                add("error", "bad-license", f"license {v!r} is not shaped like an SPDX id (e.g. MIT, Apache-2.0)")
        add("warning", "license-unchecked", "license id shape checked only; confirm it is a valid SPDX id")
    if "type" in data and data["type"] not in ("software", "dataset"):
        add("error", "bad-type", "type must be 'software' or 'dataset'")
    for k in ("repository-code", "url", "repository", "repository-artifact"):
        if k in data and not str(data[k]).startswith(("https://", "http://")):
            add("error", "bad-url", f"{k} must be an http(s) URL")
    for k, v in data.items():
        if isinstance(v, str) and PLACEHOLDER.search(v):
            add("error", "placeholder", f"{k} contains placeholder text")
    return out


class MissingData(ValueError):
    pass


def build(meta: dict) -> str:
    problems = []
    if not str(meta.get("title", "")).strip():
        problems.append("title")
    authors = meta.get("authors")
    if not authors:
        problems.append("authors")
    elif not isinstance(authors, list) or not all(isinstance(a, dict) and (a.get("family") or a.get("name")) for a in authors):
        problems.append("authors (must be a list of objects, each with family or name)")
    if problems:
        raise MissingData("missing required data: " + ", ".join(problems))
    lines = [f'cff-version: "{CFF_VERSION}"', f"message: {q(meta.get('message') or DEFAULT_MESSAGE)}",
             f"title: {q(meta['title'])}"]
    if meta.get("type"):
        lines.append(f"type: {meta['type']}")
    lines.append("authors:")
    for a in meta["authors"]:
        first = True
        pairs = ([("family-names", a.get("family")), ("given-names", a.get("given"))] if a.get("family") else
                 [("name", a.get("name"))])
        pairs += [("orcid", f"https://orcid.org/{a['orcid']}" if a.get("orcid") and not str(a["orcid"]).startswith("http")
                   else a.get("orcid")), ("affiliation", a.get("affiliation")), ("email", a.get("email"))]
        for k, v in pairs:
            if v:
                lines.append(f"  {'- ' if first else '  '}{k}: {q(v)}")
                first = False
    for src, dst in (("version", "version"), ("date_released", "date-released"), ("doi", "doi"), ("license", "license"),
                     ("repository_code", "repository-code"), ("url", "url"), ("abstract", "abstract")):
        if meta.get(src):
            lines.append(f"{dst}: {q(meta[src])}")
    if meta.get("keywords"):
        lines.append("keywords:")
        lines += [f"  - {q(k)}" for k in meta["keywords"]]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    _utf8()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    mk = sub.add_parser("make", help="build CITATION.cff from JSON metadata")
    mk.add_argument("meta")
    mk.add_argument("--out", default="CITATION.cff")
    va = sub.add_parser("validate", help="validate a CITATION.cff")
    va.add_argument("file")
    va.add_argument("--require-doi", action="store_true")
    va.add_argument("--require-version", action="store_true")
    va.add_argument("--json", help="write the JSON report to this path, or - for stdout")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "make":
            meta = json.loads(Path(args.meta).read_text(encoding="utf-8"))
            try:
                text = build(meta)
            except MissingData as exc:
                print(f"[error] {exc}", file=sys.stderr)
                return 1
            findings = validate(parse_cff(text))
            errors = [f for f in findings if f["level"] == "error"]
            if errors:
                for f in errors:
                    print(f"[error] {f['code']}: {f['message']}", file=sys.stderr)
                return 1
            Path(args.out).write_text(text, encoding="utf-8", newline="\n")
            print(f"wrote {args.out}")
            return 0
        data = parse_cff(Path(args.file).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    findings = validate(data, args.require_doi, args.require_version)
    ok = not any(f["level"] == "error" for f in findings)
    report = {"schema": SCHEMA, "ok": ok, "findings": findings}
    if args.json == "-":
        print(json.dumps(report, indent=2))
    else:
        if args.json:
            Path(args.json).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        for f in findings:
            print(f"[{f['level']}] {f['code']}: {f['message']}")
        print("valid" if ok else "invalid")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
