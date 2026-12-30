#!/usr/bin/env python3
"""Validate deposit metadata and build DataCite and Zenodo metadata JSON from one simple input file.

Input (JSON) keys: title, creators[{family, given, orcid?, affiliation?}], publisher, publication_year,
resource_type, description, keywords[], license{id, url?}, version?, doi?, access ("open" default), language?.
Placeholders (TODO, TBD, XXX, <...>, lorem ipsum) are rejected. Nothing is invented: a missing mandatory
field is an error, not a default. The DOI is never made up; a repository mints it at deposit time.

Usage:
    python build_datacite.py meta.json --check                          # validate only
    python build_datacite.py meta.json --datacite datacite.json --zenodo zenodo.json
    python build_datacite.py meta.json --check --json -                 # machine-readable findings

Exit codes: 0 = valid (outputs written); 1 = validation errors; 2 = unreadable input or bad arguments.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

SCHEMA = "build_datacite/1"
# DataCite mandatory properties: Identifier, Creator, Title, Publisher, PublicationYear, ResourceType (docs, 2026-12-22).
# resourceTypeGeneral values from the DataCite JSON schema file (kernel-4.3), see references/facts.yaml.
RESOURCE_TYPES = ["Audiovisual", "Collection", "DataPaper", "Dataset", "Event", "Image", "InteractiveResource", "Model",
                  "PhysicalObject", "Service", "Software", "Sound", "Text", "Workflow", "Other"]
ZENODO_UPLOAD = {"Dataset": "dataset", "Software": "software", "Image": "image", "Audiovisual": "video",
                 "PhysicalObject": "physicalobject", "Other": "other"}
PLACEHOLDER = re.compile(r"\b(todo|tbd|xxx+|lorem ipsum|fixme|changeme)\b|<[^>]*(here|name|title|your)[^>]*>", re.I)
ORCID_RE = re.compile(r"^(?:https?://orcid\.org/)?(\d{4}-\d{4}-\d{4}-\d{3}[\dX])$")
DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$")


def _utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def orcid_checksum_ok(orcid: str) -> bool:
    """ISO 7064 MOD 11-2 check digit used by ORCID iDs."""
    digits = orcid.replace("-", "")
    total = 0
    for ch in digits[:-1]:
        total = (total + int(ch)) * 2
    check = (12 - total % 11) % 11
    return digits[-1] == ("X" if check == 10 else str(check))


def validate(meta: dict, today: dt.date | None = None) -> list[dict]:
    today = today or dt.date.today()
    out: list[dict] = []

    def err(code: str, msg: str, level: str = "error") -> None:
        out.append({"level": level, "code": code, "message": msg})

    for key in ("title", "publisher"):
        v = meta.get(key)
        if not isinstance(v, str) or not v.strip():
            err(f"missing-{key}", f"{key} is mandatory")
    creators = meta.get("creators")
    if not isinstance(creators, list) or not creators:
        err("missing-creators", "at least one creator is mandatory")
        creators = []
    for i, c in enumerate(creators):
        if not isinstance(c, dict) or not (str(c.get("family", "")).strip() or str(c.get("name", "")).strip()):
            err("bad-creator", f"creators[{i}] needs 'family' (and 'given') or 'name' for an organisation")
            continue
        if c.get("orcid"):
            m = ORCID_RE.match(str(c["orcid"]).strip())
            if not m:
                err("bad-orcid", f"creators[{i}].orcid {c['orcid']!r} is not an ORCID iD (0000-0000-0000-000X)")
            elif not orcid_checksum_ok(m.group(1)):
                err("orcid-checksum", f"creators[{i}].orcid {m.group(1)} fails the check digit; it is mistyped")
    year = meta.get("publication_year")
    if not (isinstance(year, int) and 1000 <= year <= today.year + 1) and not (
            isinstance(year, str) and year.isdigit() and 1000 <= int(year) <= today.year + 1):
        err("bad-publication-year", f"publication_year {year!r} must be a 4-digit year no later than {today.year + 1}")
    rt = meta.get("resource_type")
    if rt not in RESOURCE_TYPES:
        err("bad-resource-type", f"resource_type {rt!r} must be one of {', '.join(RESOURCE_TYPES)}")
    if meta.get("doi") and not DOI_RE.match(str(meta["doi"])):
        err("bad-doi", f"doi {meta['doi']!r} must look like 10.xxxx/suffix; leave it out to let the repository mint one")
    if not str(meta.get("description", "")).strip():
        err("missing-description", "description is recommended by DataCite and required by Zenodo", "warning")
    access = meta.get("access", "open")
    if access in ("open", "embargoed") and not (isinstance(meta.get("license"), dict) and meta["license"].get("id")):
        err("missing-license", f"license.id is required for access '{access}' (Zenodo) and strongly advised by DataCite",
            "warning")
    if rt and rt not in ZENODO_UPLOAD and not meta.get("zenodo_upload_type"):
        err("no-zenodo-upload-type", f"resource_type {rt} has no automatic Zenodo upload_type; set zenodo_upload_type",
            "warning")
    for path, text in _strings(meta):
        if PLACEHOLDER.search(text):
            err("placeholder", f"{path} contains placeholder text: {text[:60]!r}")
    return out


def _strings(obj, path: str = ""):
    if isinstance(obj, str):
        yield path or "(root)", obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _strings(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _strings(v, f"{path}[{i}]")


def creator_name(c: dict) -> str:
    return c["name"] if c.get("name") and not c.get("family") else (
        f"{c['family']}, {c['given']}" if c.get("given") else str(c["family"]))


def to_datacite(meta: dict) -> dict:
    creators = []
    for c in meta["creators"]:
        entry: dict = {"name": creator_name(c), "nameType": "Personal" if c.get("family") else "Organizational"}
        if c.get("family"):
            entry["familyName"] = c["family"]
            if c.get("given"):
                entry["givenName"] = c["given"]
        if c.get("orcid"):
            iD = ORCID_RE.match(str(c["orcid"]).strip()).group(1)  # type: ignore[union-attr]
            entry["nameIdentifiers"] = [{"nameIdentifier": f"https://orcid.org/{iD}", "nameIdentifierScheme": "ORCID",
                                         "schemeUri": "https://orcid.org"}]
        if c.get("affiliation"):
            entry["affiliation"] = [{"name": c["affiliation"]}]
        creators.append(entry)
    attrs: dict = {"creators": creators, "titles": [{"title": meta["title"]}], "publisher": meta["publisher"],
                   "publicationYear": int(meta["publication_year"]), "types": {"resourceTypeGeneral": meta["resource_type"]}}
    if meta.get("doi"):
        attrs["doi"] = meta["doi"]
    if meta.get("description"):
        attrs["descriptions"] = [{"description": meta["description"], "descriptionType": "Abstract"}]
    if meta.get("keywords"):
        attrs["subjects"] = [{"subject": k} for k in meta["keywords"]]
    if isinstance(meta.get("license"), dict) and meta["license"].get("id"):
        lic = {"rights": meta["license"]["id"]}
        if meta["license"].get("url"):
            lic["rightsUri"] = meta["license"]["url"]
        attrs["rightsList"] = [lic]
    if meta.get("version"):
        attrs["version"] = str(meta["version"])
    if meta.get("language"):
        attrs["language"] = meta["language"]
    return {"data": {"type": "dois", "attributes": attrs}}


def to_zenodo(meta: dict) -> dict:
    creators = []
    for c in meta["creators"]:
        e = {"name": creator_name(c)}
        if c.get("affiliation"):
            e["affiliation"] = c["affiliation"]
        if c.get("orcid"):
            e["orcid"] = ORCID_RE.match(str(c["orcid"]).strip()).group(1)  # type: ignore[union-attr]
        creators.append(e)
    md: dict = {"upload_type": meta.get("zenodo_upload_type") or ZENODO_UPLOAD.get(meta["resource_type"]),
                "title": meta["title"], "creators": creators,
                "description": html.escape(str(meta.get("description", ""))), "access_right": meta.get("access", "open"),
                "publication_date": meta.get("publication_date") or f"{int(meta['publication_year'])}-01-01"}
    if isinstance(meta.get("license"), dict) and meta["license"].get("id"):
        md["license"] = meta["license"]["id"]
    if meta.get("keywords"):
        md["keywords"] = list(meta["keywords"])
    if meta.get("version"):
        md["version"] = str(meta["version"])
    if meta.get("language"):
        md["language"] = meta["language"]
    return {"metadata": md}


def main(argv: list[str] | None = None) -> int:
    _utf8()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("meta", help="metadata JSON file")
    ap.add_argument("--check", action="store_true", help="validate only; write nothing")
    ap.add_argument("--datacite", help="write DataCite JSON (REST attributes form) here")
    ap.add_argument("--zenodo", help="write Zenodo deposit metadata JSON here")
    ap.add_argument("--json", help="write the validation report as JSON to this path, or - for stdout")
    args = ap.parse_args(argv)
    try:
        meta = json.loads(Path(args.meta).read_text(encoding="utf-8"))
        if not isinstance(meta, dict):
            raise ValueError("top level must be a JSON object")
    except (OSError, ValueError) as exc:
        print(f"cannot read metadata: {exc}", file=sys.stderr)
        return 2
    if not args.check and not (args.datacite or args.zenodo or args.json):
        print("nothing to do: pass --check, --datacite, --zenodo or --json", file=sys.stderr)
        return 2
    findings = validate(meta)
    errors = [f for f in findings if f["level"] == "error"]
    zenodo_blockers = [f for f in findings if f["code"] in ("missing-description", "missing-license",
                                                            "no-zenodo-upload-type")]
    report = {"schema": SCHEMA, "ok": not errors, "findings": findings,
              "zenodo_ready": not errors and not zenodo_blockers}
    if not errors and not args.check:
        try:
            if args.datacite:
                Path(args.datacite).write_text(json.dumps(to_datacite(meta), indent=2) + "\n", encoding="utf-8")
            if args.zenodo:
                if zenodo_blockers:
                    print("warning: Zenodo metadata is incomplete: " + ", ".join(f["code"] for f in zenodo_blockers),
                          file=sys.stderr)
                Path(args.zenodo).write_text(json.dumps(to_zenodo(meta), indent=2) + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"cannot write output: {exc}", file=sys.stderr)
            return 2
    if args.json == "-":
        print(json.dumps(report, indent=2))
    else:
        if args.json:
            Path(args.json).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        for f in findings:
            print(f"[{f['level']}] {f['code']}: {f['message']}")
        print("valid" if not errors else f"{len(errors)} error(s)")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
