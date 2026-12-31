#!/usr/bin/env python3
"""Prove Google Play publishing works, or say exactly what is missing.

Opens a real Play edit and deletes it again, so it proves the whole path
(credential, token exchange, and the Play Console grant) while changing nothing.

    python3 play-preflight.py <package.name> [--service SERVICE] [--account ACCOUNT]

Defaults suit a single-app setup; pass --service/--account when you keep more
than one publishing credential in the Keychain.

Exit codes are the point:
    0  publishing is wired
    2  credential is valid but Play has not granted it access (the normal state
       of a new service account; the fix is a Play Console UI action)
    1  anything else, with the reason

The service-account JSON is read from the macOS login Keychain, base64-encoded.
`security` hex-encodes any multi-line secret on read, so raw JSON comes back in
one of two shapes; base64 gives one shape and one decode path.
"""
import argparse
import base64
import json
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

try:
    import jwt
except ImportError:
    sys.exit("FAIL  PyJWT is not installed. `pip3 install pyjwt cryptography`")

TOKEN_URL = "https://oauth2.googleapis.com/token"
SCOPE = "https://www.googleapis.com/auth/androidpublisher"
API = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"


def load_credential(service, account):
    result = subprocess.run(
        ["/usr/bin/security", "find-generic-password", "-s", service, "-a", account, "-w"],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        sys.exit(
            f"FAIL  no Keychain item for service {service!r}, account {account!r}.\n"
            f"      Store it with: security add-generic-password -U -s {service} "
            f"-a {account} -w\n"
            f"      Paste the base64 of the service-account JSON, not the raw JSON."
        )
    try:
        return json.loads(base64.b64decode(result.stdout.strip()))
    except Exception:
        sys.exit(
            f"FAIL  {service} did not decode to JSON. It must hold the "
            f"base64 of the service-account file."
        )


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def send(request):
    # Keep signed assertions and bearer headers on the original Google endpoint.
    return urllib.request.build_opener(NoRedirect()).open(request, timeout=30)


def access_token(sa):
    if sa.get("token_uri") != TOKEN_URL:
        sys.exit("FAIL  expected the Google OAuth token endpoint in the service account.")
    now = int(time.time())
    assertion = jwt.encode(
        {"iss": sa["client_email"], "scope": SCOPE, "aud": TOKEN_URL,
         "iat": now, "exp": now + 3600},
        sa["private_key"], algorithm="RS256",
    )
    body = urllib.parse.urlencode({
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": assertion,
    }).encode()
    request = urllib.request.Request(
        TOKEN_URL, data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with send(request) as response:
        return json.load(response)["access_token"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("package", help="Play application id, e.g. com.example.app")
    parser.add_argument("--service", default="GOOGLE_PLAY_SERVICE_ACCOUNT_JSON")
    parser.add_argument("--account", default="play-publisher")
    args = parser.parse_args()

    package = urllib.parse.quote(args.package, safe="")
    if package in ("", ".", ".."):
        parser.error("expected a Play application ID")
    sa = load_credential(args.service, args.account)
    print(f"OK    credential found: {sa['client_email']}")

    token = access_token(sa)
    print("OK    exchanged it for an access token (the key itself is valid)")

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    try:
        with send(urllib.request.Request(
            f"{API}/{package}/edits", data=b"{}", method="POST", headers=headers,
        )) as response:
            edit = json.load(response)
    except urllib.error.HTTPError as error:
        if error.code in (401, 403):
            print(f"PEND  the Play Console has not granted this account access "
                  f"yet (HTTP {error.code}).")
            print(f"      Invite {sa['client_email']} in Play Console ->")
            print( "      Users and permissions, with release permissions on this app.")
            print( "      That is a Console UI action; it cannot be done from the API.")
            print( "      Then re-run this script.")
            return 2
        if error.code == 404:
            sys.exit(f"FAIL  Play does not know the package {args.package!r} for "
                     f"this account. Check the application id.")
        sys.exit(f"FAIL  Play returned HTTP {error.code} while opening the edit.")

    print(f"OK    opened a Play edit for {args.package} "
          f"(id {edit['id'][:12]}...) - publishing is wired")
    edit_id = urllib.parse.quote(edit["id"], safe="")
    if edit_id in ("", ".", ".."):
        sys.exit("FAIL  Play returned an invalid edit ID.")
    send(urllib.request.Request(
        f"{API}/{package}/edits/{edit_id}", method="DELETE", headers=headers,
    )).close()
    print("OK    cleaned up the edit; nothing was changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
