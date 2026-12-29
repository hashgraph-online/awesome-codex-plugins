#!/usr/bin/env python3
"""Offline-first release notice; never changes files or installs updates."""
import argparse
import http.client
import json
import re
import ssl

# Update together with the public plugin manifest for every release.
CURRENT_VERSION = "0.13.0"
REPOSITORY = "https://github.com/amirrezaardebili/agent-roundtable"
RELEASES = REPOSITORY + "/releases"
HOST = "api.github.com"
PATH = "/repos/amirrezaardebili/agent-roundtable/releases/latest"
TIMEOUT_SECONDS = 10
MAX_RESPONSE_BYTES = 64 * 1024
STABLE_TAG = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")


class UpdateUnavailable(Exception):
    """The latest stable release could not be safely determined."""


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError("invalid JSON constant")


def parse_release(body):
    """Only an exact, stable release tag and canonical URL are accepted."""
    if len(body) > MAX_RESPONSE_BYTES:
        raise UpdateUnavailable()
    try:
        data = json.loads(body.decode("utf-8"), object_pairs_hook=unique_pairs,
                          parse_constant=reject_constant)
    except (ValueError, UnicodeError, RecursionError):
        raise UpdateUnavailable() from None
    if not isinstance(data, dict) or data.get("draft") is not False or data.get("prerelease") is not False:
        raise UpdateUnavailable()
    tag = data.get("tag_name")
    if not isinstance(tag, str) or len(tag) > 64 or not STABLE_TAG.fullmatch(tag):
        raise UpdateUnavailable()
    url = RELEASES + "/tag/" + tag
    if data.get("html_url") != url:
        raise UpdateUnavailable()
    return tag[1:], url


def fetch_latest():
    """Only one unauthenticated fixed GET; TLS validation, no redirect handling."""
    conn = None
    try:
        # create_default_context() can enable SSLKEYLOGFILE from the
        # environment. Use a verified client context without TLS key logging;
        # load the platform's normal trust roots without any app credentials.
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = True
        context.verify_mode = ssl.CERT_REQUIRED
        context.load_default_certs()
        conn = http.client.HTTPSConnection(
            HOST, timeout=TIMEOUT_SECONDS, context=context
        )
        conn.request("GET", PATH, headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "Agent-Roundtable-Update-Check",
        })
        response = conn.getresponse()
        if response.status != 200:
            raise UpdateUnavailable()
        return parse_release(response.read(MAX_RESPONSE_BYTES + 1))
    except (OSError, http.client.HTTPException, ValueError, RecursionError):
        raise UpdateUnavailable() from None
    finally:
        if conn is not None:
            conn.close()


def version_tuple(version):
    return tuple(int(part) for part in version.split("."))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="explicitly allow one public HTTPS request to check GitHub's latest stable release")
    args = parser.parse_args(argv)
    print("Installed Agent Roundtable version (embedded): " + CURRENT_VERSION)
    print("Official releases: " + RELEASES)
    print("Optional release-only notifications: on GitHub, choose Watch > Custom > Releases for " + REPOSITORY)
    if not args.check:
        print("Latest stable release: not checked (offline mode). Use --check only if you want a public GitHub request.")
        return 0
    try:
        latest, url = fetch_latest()
    except UpdateUnavailable:
        print("Latest stable release: unknown (request or validation failed). No update status was established.")
        return 2
    print("Latest stable release: " + latest)
    current_version, latest_version = version_tuple(CURRENT_VERSION), version_tuple(latest)
    if latest_version > current_version:
        print("Update available; review the release and installation instructions yourself.")
    elif latest_version == current_version:
        print("Embedded version matches the latest stable release returned by GitHub.")
    else:
        print("Embedded version is newer than the latest stable release returned by GitHub.")
    print("Review release: " + url)
    print("No download, install or project changes performed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
