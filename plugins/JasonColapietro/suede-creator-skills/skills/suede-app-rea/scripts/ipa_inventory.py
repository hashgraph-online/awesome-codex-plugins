"""Inventory iOS bundles in an IPA and optionally copy one declared executable."""

import argparse
import json
import plistlib
import shutil
import stat
import zipfile
from collections import defaultdict
from pathlib import Path


PLIST_LIMIT = 4 * 1024 * 1024
BUNDLE_SUFFIXES = (".app", ".appex", ".framework")


def archive_index(archive):
    members = defaultdict(list)
    bundles = set()
    for info in archive.infolist():
        path = info.filename.rstrip("/")
        parts = path.split("/")
        if (len(parts) < 2 or parts[0] != "Payload" or not parts[1].endswith(".app")
                or any(part in ("", ".", "..") for part in parts) or "\\" in path):
            continue
        if not info.is_dir():
            members[path].append(info)
        directory_count = len(parts) if info.is_dir() else len(parts) - 1
        for index in range(1, directory_count):
            if parts[index].endswith(BUNDLE_SUFFIXES):
                bundles.add("/".join(parts[:index + 1]))
    return members, sorted(bundles)


def unique_file(members, path):
    matches = members.get(path, [])
    if not matches:
        raise ValueError(f"missing member: {path}")
    if len(matches) != 1:
        raise ValueError(f"duplicate member: {path}")
    info = matches[0]
    mode = stat.S_IFMT(info.external_attr >> 16)
    if info.create_system == 3 and mode not in (0, stat.S_IFREG):
        raise ValueError(f"not a regular file: {path}")
    return info


def read_plist(archive, members, path):
    info = unique_file(members, path)
    if info.file_size > PLIST_LIMIT:
        raise ValueError(f"plist exceeds {PLIST_LIMIT} bytes: {path}")
    try:
        with archive.open(info) as stream:
            data = stream.read(PLIST_LIMIT + 1)
        if len(data) > PLIST_LIMIT:
            raise ValueError("plist size exceeded")
        value = plistlib.loads(data)
    except Exception as error:
        raise ValueError(f"unreadable plist: {path} ({type(error).__name__})") from error
    if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
        raise ValueError(f"plist root must be a dictionary with string keys: {path}")
    return value


def bundle_record(archive, members, bundle):
    record = {"path": bundle, "issues": []}
    try:
        info = read_plist(archive, members, bundle + "/Info.plist")
        for field, key in (("identifier", "CFBundleIdentifier"),
                           ("version", "CFBundleShortVersionString"), ("build", "CFBundleVersion")):
            if isinstance(info.get(key), (str, int)):
                record[field] = str(info[key])
        extension = info.get("NSExtension")
        if isinstance(extension, dict) and isinstance(extension.get("NSExtensionPointIdentifier"), str):
            record["extension_point"] = extension["NSExtensionPointIdentifier"]
        schemes = set()
        url_types = info.get("CFBundleURLTypes", [])
        if isinstance(url_types, list):
            for url_type in url_types:
                if isinstance(url_type, dict) and isinstance(url_type.get("CFBundleURLSchemes"), list):
                    schemes.update(s for s in url_type["CFBundleURLSchemes"] if isinstance(s, str))
        record["url_schemes"] = sorted(schemes)
        record["usage_description_keys"] = sorted(k for k in info if "UsageDescription" in k)
        name = info.get("CFBundleExecutable")
        if not isinstance(name, str) or name in ("", ".", "..") or any(c in name for c in "/\\\x00"):
            raise ValueError(f"missing or invalid CFBundleExecutable: {bundle}/Info.plist")
        path = f"{bundle}/{name}"
        unique_file(members, path)
        record["executable"] = path
    except ValueError as error:
        record["issues"].append(str(error))
    manifest = bundle + "/PrivacyInfo.xcprivacy"
    if manifest in members:
        try:
            record["privacy_manifest_keys"] = sorted(read_plist(archive, members, manifest))
        except ValueError as error:
            record["issues"].append(str(error))
    return record


def copy_executable(archive, members, records, member, output):
    if not any(record.get("executable") == member for record in records):
        raise ValueError(f"not a uniquely resolved bundle executable: {member}")
    with archive.open(unique_file(members, member)) as source:
        destination = output.open("xb")
        try:
            with destination:
                shutil.copyfileobj(source, destination)
        except BaseException:
            output.unlink()
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ipa", type=Path)
    parser.add_argument("--copy-executable", metavar="MEMBER", help="exact executable path from the inventory")
    parser.add_argument("--output", type=Path, help="new file for the selected executable")
    args = parser.parse_args()
    if (args.copy_executable is None) != (args.output is None):
        parser.error("--copy-executable and --output must be supplied together")
    try:
        with zipfile.ZipFile(args.ipa) as archive:
            members, bundles = archive_index(archive)
            if not bundles:
                raise ValueError("no app bundle found under Payload/")
            records = [bundle_record(archive, members, bundle) for bundle in bundles]
            if args.output is not None:
                copy_executable(archive, members, records, args.copy_executable, args.output)
            print(json.dumps({"bundles": records}, indent=2))
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
