"""Prepare and check private deployment receipts for user-owned regular files."""

import argparse
import contextlib
import hashlib
import json
import os
import re
import stat
from pathlib import Path


def unique_fields(pairs):
    """Reject duplicate JSON object keys."""
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate receipt key")
    return fields


def reject_constant(token):
    """Reject the non-JSON numeric constants accepted by Python's decoder."""
    raise ValueError("invalid JSON numeric constant: " + token)


@contextlib.contextmanager
def open_stable_file(path, inspected_info):
    """Check the inspected file before opening and after a successful read."""
    if not stat.S_ISREG(inspected_info.st_mode):
        raise OSError("expected a regular file")
    expected = file_snapshot(inspected_info)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        if file_snapshot(os.fstat(descriptor)) != expected:
            raise OSError("file changed before inspection")
        with os.fdopen(descriptor, "rb", closefd=False) as handle:
            yield handle
            if file_snapshot(os.fstat(descriptor)) != expected or file_snapshot(os.lstat(path)) != expected:
                raise OSError("file changed during inspection")
    finally:
        os.close(descriptor)


def validate_target(target, seen):
    """Check one literal path before inspecting any deployed files."""
    if not isinstance(target, str) or not Path(target).is_absolute() or "\0" in target:
        raise ValueError("invalid deployment path")
    os.fsencode(target)
    if target in seen:
        raise ValueError("duplicate deployment path")
    seen.add(target)


def read_receipt(handle, size):
    """Validate all receipt entries before opening any deployed files."""
    raw_receipt = handle.read(size)
    if len(raw_receipt) != size or handle.read(1):
        raise OSError("receipt changed while reading")
    data = json.loads(raw_receipt.decode("utf-8"), object_pairs_hook=unique_fields, parse_constant=reject_constant)
    if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1 or not isinstance(data.get("files"), list) or not data["files"]:
        raise ValueError("invalid deployment receipt")
    paths = set()
    for row in data["files"]:
        if not isinstance(row, dict):
            raise ValueError("invalid deployment file entry")
        target = row.get("path")
        mode = row.get("mode")
        digest = row.get("sha256")
        if type(mode) is not int or not 0 <= mode <= 0o7777 or not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError("invalid deployment file entry")
        validate_target(target, paths)
    return data["files"]


def file_snapshot(info):
    """Record identity and metadata that should stay stable while hashing."""
    return info.st_dev, info.st_ino, info.st_uid, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def owned_regular_file(info):
    """Check that the inspected copy is a regular file owned by the caller."""
    return stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()


def file_digest(path, info):
    """Hash the inspected identity and reject changes during the read."""
    remaining = info.st_size
    digest = hashlib.sha256()
    with open_stable_file(path, info) as handle:
        while remaining:
            chunk = handle.read(min(remaining, 65536))
            if not chunk:
                raise OSError("deployed file shrank while hashing")
            digest.update(chunk)
            remaining -= len(chunk)
        if handle.read(1):
            raise OSError("deployed file grew while hashing")
    return digest.hexdigest()


def matches_file(row):
    """Compare one recorded file to the regular copy at its absolute path."""
    target = row["path"]
    try:
        info = os.lstat(target)
    except (FileNotFoundError, NotADirectoryError):
        return False

    if not owned_regular_file(info) or stat.S_IMODE(info.st_mode) != row["mode"]:
        return False
    return file_digest(target, info) == row["sha256"]


def verify_receipt(path):
    """Compare the deployed files while guarding the accepted receipt."""
    info = os.lstat(path)
    with open_stable_file(path, info) as handle:
        rows = read_receipt(handle, info.st_size)
        return [row["path"] for row in rows if not matches_file(row)]


def candidate_receipt(paths):
    """Describe the explicitly listed copies in their supplied order."""
    paths = list(paths)
    if not paths:
        raise ValueError("candidate requires at least one path")
    seen = set()
    for path in paths:
        validate_target(path, seen)
        path.encode("utf-8")

    files = []
    for path in paths:
        info = os.lstat(path)
        if not owned_regular_file(info):
            raise ValueError("candidate target must be an owned regular file")
        files.append({"path": path, "mode": stat.S_IMODE(info.st_mode), "sha256": file_digest(path, info)})
    return {"version": 1, "files": files}


def main(argv=None):
    """Report a complete candidate receipt or comparison."""
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--receipt", action="append", metavar="PATH", help="check an accepted receipt")
    mode.add_argument("--candidate", action="append", nargs="+", metavar="FILE", help="print a candidate receipt for the listed absolute paths")
    args = parser.parse_args(argv)
    if len(args.candidate or args.receipt) != 1:
        parser.error("Pass one occurrence of --candidate or --receipt.")
    if args.candidate is not None:
        try:
            candidate = candidate_receipt(args.candidate[0])
        except (OSError, ValueError):
            parser.exit(2, "Candidate receipt incomplete; check the selected files.\n")
        print(json.dumps(candidate))
        return 0

    try:
        changed = verify_receipt(args.receipt[0])
    except (OSError, ValueError, RecursionError):
        parser.exit(2, "Deployment receipt unavailable/invalid or check incomplete; reconcile before replacement.\n")
    print(json.dumps({"matches": not changed, "changed": changed}))
    return 1 if changed else 0


if __name__ == "__main__":
    raise SystemExit(main())
