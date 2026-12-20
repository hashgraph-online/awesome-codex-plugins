"""Shared helpers for the monitoring scripts. Standard library only.

Exit codes: 0 ok, 1 request failed, 2 wrong usage, 3 missing credential.
"""
import json
import os
import sys
import urllib.error
import urllib.request

EXIT_FAILED = 1
EXIT_USAGE = 2
EXIT_NO_CREDENTIAL = 3
TIMEOUT = 30


class ApiError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


def require_env(name, reference):
    value = os.environ.get(name, "").strip()
    if not value:
        print(f"{name} is not set. Setup steps: references/{reference}", file=sys.stderr)
        raise SystemExit(EXIT_NO_CREDENTIAL)
    return value


def request_json(url, body=None, headers=None):
    """GET, or POST when a body is given. Error messages never contain the URL."""
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = dict(headers or {})
    if data is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:600]
        raise ApiError(f"HTTP {error.code}: {detail}", error.code) from None
    except (urllib.error.URLError, OSError) as error:
        raise ApiError(f"request failed: {getattr(error, 'reason', error)}") from None
    try:
        return json.loads(raw) if raw.strip() else {}
    except ValueError:
        raise ApiError("the response is not JSON") from None


def emit(data):
    print(json.dumps(data, indent=2, ensure_ascii=False))


def run(main):
    """Entry point wrapper: turn API errors into a message and exit code 1."""
    try:
        sys.exit(main() or 0)
    except ApiError as error:
        print(str(error), file=sys.stderr)
        sys.exit(EXIT_FAILED)
