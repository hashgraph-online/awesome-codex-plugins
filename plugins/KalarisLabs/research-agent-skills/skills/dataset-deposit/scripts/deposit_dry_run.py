#!/usr/bin/env python3
"""Plan (dry run) a Zenodo deposit: check the files and metadata, then print the exact requests that would be sent.

Default behaviour sends nothing. With --sandbox-live and the environment variable ZENODO_SANDBOX_TOKEN
the script creates a DRAFT on https://sandbox.zenodo.org, uploads the files and sets the metadata. It has no
publish step and refuses any other host: publishing, and any use of the production site, is done by a human.

Usage:
    python deposit_dry_run.py --metadata zenodo.json --files data/ README.md --json plan.json
    python deposit_dry_run.py --metadata zenodo.json --files data/ --sandbox-live      # needs ZENODO_SANDBOX_TOKEN

Checks: files exist and are non-empty; no secret-bearing files or VCS folders (names listed in secret_names.txt);
no duplicate names; count and total size against the limits in references/facts.yaml (override with --max-files,
--max-bytes if the docs changed); metadata has the Zenodo required fields.

Exit codes: 0 = plan is clean (and live draft created, if requested); 1 = plan has errors, or a live call failed;
2 = bad arguments, unreadable metadata, or a refused option (non-sandbox host, missing token).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SCHEMA = "deposit_dry_run/1"
SANDBOX = "https://sandbox.zenodo.org"
USER_AGENT = "dataset-deposit/1.0"  # generic client name; no personal contact details
# Defaults copied from references/facts.yaml (zenodo.files_api_limits), verified 2026-12-22. Re-check before relying.
DEFAULT_MAX_FILES = 100
DEFAULT_MAX_BYTES = 50 * 10**9
REQUIRED_META = ("upload_type", "title", "creators", "description", "access_right")
SECRET_NAMES_FILE = Path(__file__).with_name("secret_names.txt")  # one regex per line; # starts a comment


def _secret_re() -> re.Pattern[str]:
    lines = [ln.strip() for ln in SECRET_NAMES_FILE.read_text(encoding="utf-8").splitlines()]
    return re.compile("(^|/)(" + "|".join(ln for ln in lines if ln and not ln.startswith("#")) + ")$", re.I)



class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect: the bearer token and file bytes must not leave the sandbox host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        return None


_default_opener = urllib.request.build_opener(_NoRedirect()).open


def _require_sandbox_url(url: str, what: str) -> str:
    """Return `url` if it is https on the sandbox host; otherwise raise ValueError."""
    parts, ref = urllib.parse.urlsplit(url), urllib.parse.urlsplit(SANDBOX)
    if parts.scheme != "https" or parts.hostname != ref.hostname or parts.port not in (None, 443):
        raise ValueError(f"refused: {what} {url!r} is not on {SANDBOX}")
    return url.rstrip("/")


def _utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect(paths: list[str]) -> list[tuple[Path, str]]:
    """Return (file, name-in-deposit). Folders are walked; the name is relative to the folder's parent."""
    out: list[tuple[Path, str]] = []
    for raw in paths:
        p = Path(raw)
        if p.is_symlink():
            out.append((p, p.name))  # kept so plan() reports it; links are never deposited
        elif p.is_dir():
            for f in sorted(x for x in p.rglob("*") if x.is_symlink() or x.is_file()):
                out.append((f, f.relative_to(p.parent).as_posix()))
        elif p.is_file():
            out.append((p, p.name))
        else:
            raise FileNotFoundError(raw)
    return out


def plan(files: list[tuple[Path, str]], metadata: dict, max_files: int, max_bytes: int) -> dict:
    findings: list[dict] = []

    def add(level: str, code: str, msg: str) -> None:
        findings.append({"level": level, "code": code, "message": msg})

    entries, seen, total = [], set(), 0
    secret_re = _secret_re()
    for path, name in files:
        if path.is_symlink():  # a link can point at a private file outside the deposit folder
            add("error", "symlink", f"{name} is a symbolic link; copy the real file into the deposit folder instead")
            continue
        size = path.stat().st_size
        total += size
        if name in seen:
            add("error", "duplicate-name", f"{name} appears twice")
        seen.add(name)
        if secret_re.search(name):
            add("error", "secret-or-vcs-file", f"{name} looks like a secret or VCS folder; do not deposit it")
        if size == 0:
            add("warning", "empty-file", f"{name} is empty")
        entries.append({"name": name, "bytes": size, "sha256": sha256(path)})
    if not entries:
        add("error", "no-files", "no files to deposit")
    if len(entries) > max_files:
        add("error", "too-many-files", f"{len(entries)} files > limit {max_files} (facts.yaml zenodo.files_api_limits)")
    if total > max_bytes:
        add("error", "too-large", f"{total} bytes > limit {max_bytes} (facts.yaml zenodo.files_api_limits)")
    md = metadata.get("metadata", metadata)
    for key in REQUIRED_META:
        if not md.get(key):
            add("error", "metadata-missing", f"metadata.{key} is required")
    if md.get("access_right") in ("open", "embargoed") and not md.get("license"):
        add("error", "metadata-missing", "metadata.license is required for open or embargoed access")
    requests = [
        {"step": 1, "method": "POST", "url": f"{SANDBOX}/api/deposit/depositions", "body": {}},
        {"step": 2, "method": "PUT", "url": f"{SANDBOX}/api/deposit/depositions/<id>", "body": {"metadata": md}},
    ] + [{"step": 3 + i, "method": "PUT", "url": f"<bucket_url>/{e['name']}", "body": f"<{e['bytes']} bytes>"}
         for i, e in enumerate(entries)]
    return {"schema": SCHEMA, "host": SANDBOX, "n_files": len(entries), "total_bytes": total, "files": entries,
            "requests": requests, "headers": {"Authorization": "Bearer <redacted>", "User-Agent": USER_AGENT},
            "findings": findings, "ok": not any(f["level"] == "error" for f in findings),
            "publish": "NOT performed. Review the draft on sandbox.zenodo.org, then a human publishes."}


def _call(opener, method: str, url: str, token: str, body: bytes | None, content_type: str) -> dict:
    req = urllib.request.Request(url, data=body, method=method, headers={
        "Authorization": f"Bearer {token}", "User-Agent": USER_AGENT, "Content-Type": content_type})
    with opener(req, timeout=60) as resp:
        raw = resp.read()
    return json.loads(raw) if raw else {}


def live_sandbox(files: list[tuple[Path, str]], metadata: dict, token: str, opener=_default_opener) -> dict:
    """Create a DRAFT deposition on the sandbox, set metadata, upload files. Never publishes."""
    for path, name in files:
        if path.is_symlink():
            raise ValueError(f"refused: {name} is a symbolic link")
    dep = _call(opener, "POST", f"{SANDBOX}/api/deposit/depositions", token, b"{}", "application/json")
    dep_id = dep["id"]
    bucket = _require_sandbox_url(dep["links"]["bucket"], "bucket URL returned by the deposition")
    _call(opener, "PUT", f"{SANDBOX}/api/deposit/depositions/{dep_id}", token,
          json.dumps(metadata if "metadata" in metadata else {"metadata": metadata}).encode("utf-8"), "application/json")
    for path, name in files:
        _call(opener, "PUT", f"{bucket}/{urllib.request.quote(name)}", token, path.read_bytes(), "application/octet-stream")
    return {"deposition_id": dep_id, "state": dep.get("state"), "draft_url": dep.get("links", {}).get("html"),
            "prereserved_doi": (dep.get("metadata", {}).get("prereserve_doi") or {}).get("doi")}


def main(argv: list[str] | None = None, opener=_default_opener) -> int:
    _utf8()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--metadata", required=True, help="Zenodo metadata JSON (from build_datacite.py --zenodo)")
    ap.add_argument("--files", nargs="+", required=True, help="files and folders to deposit")
    ap.add_argument("--max-files", type=int, default=DEFAULT_MAX_FILES)
    ap.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    ap.add_argument("--sandbox-live", action="store_true", help="create a draft on sandbox.zenodo.org (needs ZENODO_SANDBOX_TOKEN)")
    ap.add_argument("--host", default=SANDBOX, help="only the sandbox host is accepted")
    ap.add_argument("--json", help="write the plan as JSON to this path, or - for stdout")
    args = ap.parse_args(argv)
    if args.host.rstrip("/") != SANDBOX:
        print(f"refused: only {SANDBOX} is allowed; production deposits are made by a person", file=sys.stderr)
        return 2
    token = os.environ.get("ZENODO_SANDBOX_TOKEN", "")
    if args.sandbox_live and not token:
        print("refused: --sandbox-live needs ZENODO_SANDBOX_TOKEN (a sandbox-only token, not a production one)",
              file=sys.stderr)
        return 2
    try:
        metadata = json.loads(Path(args.metadata).read_text(encoding="utf-8"))
        files = collect(args.files)
    except (OSError, ValueError) as exc:
        print(f"cannot read input: {exc}", file=sys.stderr)
        return 2
    report = plan(files, metadata, args.max_files, args.max_bytes)
    live = None
    if args.sandbox_live and report["ok"]:
        try:
            live = live_sandbox(files, metadata, token, opener)
        except (urllib.error.URLError, OSError, KeyError, ValueError) as exc:
            report["findings"].append({"level": "error", "code": "live-call-failed", "message": str(exc)[:300]})
            report["ok"] = False
    report["live"] = live
    if args.json == "-":
        print(json.dumps(report, indent=2))
    else:
        if args.json:
            Path(args.json).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"{report['n_files']} file(s), {report['total_bytes']} bytes, ok={report['ok']}, live={'yes' if live else 'no'}")
        for f in report["findings"]:
            print(f"  [{f['level']}] {f['code']}: {f['message']}")
        if live:
            print(f"  draft created: id={live['deposition_id']} {live['draft_url']} (not published)")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
