#!/usr/bin/env python3
"""AgentAvow SessionStart pre-check — OPT-IN, warn-only, fail-open.

Scans the MCP servers THIS session can use (user scope, this project's local
scope, the project's .mcp.json / settings, and the servers your installed plugins
bring) that haven't been scanned yet and
injects a one-line AgentAvow trust verdict into the session, so you see it BEFORE
you rely on a newly added tool. Servers configured for other projects are counted
in the summary and checked when those projects are opened.
It also checks the project's DIRECT dependencies (package.json "dependencies", or
"devDependencies" when there are none; requirements.txt / pyproject
[project].dependencies; Cargo.toml [dependencies]; in a workspace root with none of
its own, the manifests one folder down), up to DEPS_CAP per session
start in manifest order, the rest on later starts, re-checked only when the declared
version changes. Most projects have no MCP servers but every project has
dependencies, so this is what gives a first session something to say. Dependencies
are already installed, so their answer is advice, never a stop.
Every line leads with one of three answers — "Safe to connect", "Review before you
connect" or "Do not connect" — and the one reason behind it, read from the API's
``decision`` (decided here by the same rule when an older response lacks it), then
the 0-100 score; " · Certified" rides beside the answer when the tool carries the mark.
AGENTAVOW_PRECHECK_DEPS=off turns the pass off. "This project" is the ``cwd`` Claude Code
passes in the hook payload (the session's folder), so a session moved into a project
and then cleared (/clear) is checked for that project. Covers both:
  • Remote HTTP(S) MCP servers  -> scan_mcp_server (the live tool definitions, and the
    skills the server ships: a line that is not Safe to connect, or whose skills have a finding,
    says how many skills it ships and the top finding in them).
  • Local stdio servers run from an npm or PyPI package (npx / uvx / pipx / bunx)
    -> scan_package on the resolved package coordinate.
Local servers that run a hand-written script (node foo.js, python foo.py) have no
published package to check and are skipped. So are MCP URLs on localhost or a
private network: AgentAvow can't reach them, so they never leave your machine.
A URL whose path looks like it carries a secret (a long token or a UUID) is not
sent either; it is reported as not scanned.
The first time there is nothing to scan at all, the hook shows one line saying so
(and how to scan a tool on demand), then never repeats it. That line makes no request.
On the first run, whatever else it says, it also shows one line about the install ID
below (what it is, what it is for, how to turn it off), once per machine.
In a folder with nothing of its own whose servers were all checked before, it says
once a day what they read ("your 3 tools are fine"), from the cache, no request.
Each verdict (score, tier, answer, the signed per-tool digests, and for a server that
ships skills their count, findings and signed manifest digest) is kept in the cache
file so the per-call gate (agentavow_pretool_gate.py) can act on it without a request.
How the result reaches the person: Claude Code never displays a SessionStart hook's
``additionalContext`` (it goes to the model only), and ``systemMessage`` is not rendered
by every client. So the hook does both, and the context block asks Claude to open its
first reply with the one-line summary — the one channel every surface shows.
A server whose tool definitions the gate saw change since the last check is re-checked here
at the next session start, and reported again.
Once a UTC day the hook also sends one small "active" request: the anonymous install
ID, the plugin version and the app type (desktop, cli, sdk, cloud or other). Nothing
about your tools, servers, files or code. It lets AgentAvow count machines the plugin
protects; the install ID on the scan requests also lets it see how often checks fail
per install. AGENTAVOW_ANON_ID=off turns it off along with the install ID.
Its answer names the newest plugin release. When this copy is older, the session start
shows one line saying so and how to update (through the same systemMessage-plus-context
channel), at most once a UTC day, and not at all once updated.

In Codex (which runs this same plugin's hooks), the servers come from Codex's own config:
``[mcp_servers.<name>]`` in ~/.codex/config.toml ($CODEX_HOME), each ``.codex/config.toml``
of a project you trusted, and the servers your enabled Codex plugins bring. Codex is
recognised from the hook payload (see detect_host); everything else is Claude Code.
In Grok Build (which also runs this plugin's hooks), the servers in ~/.grok/config.toml
($GROK_HOME) and each project .grok/config.toml are read first, then the Claude Code
sources above, which Grok Build also loads.
In Gemini CLI (the agentavow-gemini extension ships copies of these scripts), the servers
are the ``mcpServers`` in ~/.gemini/settings.json ($GEMINI_CLI_HOME), the project's
.gemini/settings.json, Gemini's system settings, and the extensions enabled for this
folder; Gemini CLI does not load Claude Code's files, so those are not read.

Design guarantees (deliberate):
  • OPT-IN — nothing runs unless YOU install this hook. AgentAvow's MCP server never
    forces a scan; that would be an injection vector and is not how this works.
  • WARN, never BLOCK — it only adds context. A low score never stops your session.
  • FAIL-OPEN — a network hiccup, an unknown config shape, anything unexpected: the
    hook stays silent and exits 0. It can never break session startup.

Install / test: https://agentavow.com/docs/auto-scan-claude-code
"""
from __future__ import annotations

import base64
import contextlib
import datetime
import hashlib
import hmac
import io
import ipaddress
import json
import os
import pathlib
import re
import secrets
import socket
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

__version__ = "0.1.95"


def _account_home() -> pathlib.Path | None:
    """The account's home folder as the operating system records it, which a setting in
    a project cannot change ($HOME and USERPROFILE can be): the user database on macOS
    and Linux, the profile folder API on Windows. None when neither answers. The same
    function is in agentavow_pretool_gate.py and agentavow_pre_install.py."""
    try:
        import pwd

        return pathlib.Path(pwd.getpwuid(os.getuid()).pw_dir)
    except Exception:
        pass
    if os.name == "nt":
        try:
            import ctypes
            import uuid

            class _Guid(ctypes.Structure):
                _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16),
                            ("c", ctypes.c_uint16), ("d", ctypes.c_ubyte * 8)]

            u = uuid.UUID("5E6C858F-0E22-4760-9AFE-EA3317B67173")  # FOLDERID_Profile
            guid = _Guid(u.time_low, u.time_mid, u.time_hi_version,
                         (ctypes.c_ubyte * 8).from_buffer_copy(u.bytes[8:]))
            out = ctypes.c_wchar_p()
            shell32 = ctypes.windll.shell32  # type: ignore[attr-defined]
            if shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None,
                                            ctypes.byref(out)) == 0:
                path = out.value
                ctypes.windll.ole32.CoTaskMemFree(out)  # type: ignore[attr-defined]
                if path:
                    return pathlib.Path(path)
        except Exception:
            pass
    return None


def _home() -> pathlib.Path:
    """Where the plugin's own files and the person's Claude Code config live: the
    account's home folder, or Path.home() when the system can't say."""
    return _account_home() or pathlib.Path.home()


API = "https://agentavow.com/api/v1/public/scan"
WEB = "https://agentavow.com"
CACHE = _home() / ".cache" / "agentavow" / "scanned.json"
TIMEOUT = 8  # seconds per scan; short so startup is never held up
BUDGET = 20  # seconds for the whole run; stays inside the hook's 30s timeout
RETRY_UNSCANNABLE = 7 * 24 * 3600  # re-try a server the API refused after a week
MARKER_SKEW = 300  # seconds of clock skew allowed on a marker's time (gate: the same)
# The servers AgentAvow denied on a verified answer, kept across sessions beside the
# answers (the gate's agentavow_pretool_gate.DENIED_FILE_NAME, same format). A marker over
# a remembered id is not cached, so it is checked again; a newer verified answer that is
# not Do not connect clears the id. Entries with no verified deny seen for
# DENIED_MEMORY_MAX_AGE are dropped.
DENIED_FILE_NAME = "gate-denied.json"
DENIED_MEMORY_MAX_AGE = 30 * 24 * 3600
DENIED_MEMORY_MAX_IDS = 500
# Markers and the denied-server memory carry a local MAC (HMAC-SHA256 under the allow
# key, the gate's agentavow_pretool_gate.ALLOW_KEY_NAME; same labels and encoding as the
# gate's seal_marker / _seal_denied). A marker without a valid MAC is checked again; so
# is every marked server while the memory file is missing or fails its own MAC, which
# this hook then rewrites whole. This raises the bar for the agent's own tool calls; it
# does not stop other software running as the same user, which can read the key too.
ALLOW_KEY_NAME = "allow.key"
MARKER_MAC_LABEL = b"agentavow-marker-v1"
DENIED_MAC_LABEL = b"agentavow-denied-v1"
DENIED_FILE_MAC_LABEL = b"agentavow-denied-file-v1"
DENIED_FORMAT = 2  # 1: 0.1.49, no MACs
META_KEY = "_agentavow"  # cache entry holding hook state; never treated as a server name
# Direct dependencies checked per session start; the rest follow next time. The public
# scan routes allow 20 requests/min per IP, and the server pass runs first, so 8 keeps
# a normal start (a handful of servers + 8) under the limit.
DEPS_CAP = 8
DEPS_ENV = "AGENTAVOW_PRECHECK_DEPS"  # set to "off" to skip the dependency pass
DEP_PREFIX = "dep:"  # cache keys for dependencies, so they never collide with server names

# stdio runners we can map to a package registry. node/python/etc. are hand-written
# scripts with no published package to check, so they're intentionally absent.
_NPM_RUNNERS = {"npx", "bunx", "pnpm-dlx"}
_PYPI_RUNNERS = {"uvx", "pipx"}


# Text quoted from a checked tool (a reason that names a finding, a file path), as one line
# of plain text: Markdown marks and characters that show as nothing go, in this order.
_MARKS = (
    (re.compile(  # <https://...>, <me@host>, comments, the HTML tags Markdown lets through
        r"(?<!<)<+(?=[a-z][a-z0-9+.-]{1,31}:|[\w.+-]{1,64}@|/?[a-z][a-z0-9-]*\s+[\w:-]+\s*="
        r"|/?(?:a|b|blockquote|br|em|h[1-6]|hr|i|img|li|ol|p|strong|table|td|th|tr|u|ul)\s*/?>"
        r"|!--)", re.IGNORECASE), ""),
    (re.compile(r"(`|~)\1{2,}"), r"\1"),
    (re.compile(r"(?<![^\W_])(?<![/*])\*{2,}(?=[^\s*/])([^*]+)(?<=[^\s*/])\*{2,}"
                r"(?![^\W_])(?![/*])"), r"\1"),
    (re.compile(r"(?<!\w)__(?=[^\s_])([^\s_]*\s[^_]*)(?<=[^\s_])__(?!\w)"), r"\1"),
    (re.compile(r"\](?=\()"), "] "),
    (re.compile(r"^(?:(?:#{1,6}|>+|[-*+|]|\d{1,9}[.)])\s+)+"), ""),
)
_UNSEEN = frozenset(map(chr, (0x034F, 0x115F, 0x1160, 0x2800, 0x3164, 0xFFA0,
                              *range(0xFE00, 0xFE0F), *range(0xE0100, 0xE01F0))))


def plain_text(value: object, limit: int = 400) -> str:
    """``value`` as one line of plain text of at most ``limit`` characters. Ordinary text
    comes back unchanged."""
    s = str(value if value is not None else "")[:4 * limit + 200]
    s = " ".join("".join(ch for ch in " ".join(s.split()) if ch not in _UNSEEN
                         and unicodedata.category(ch)[0] != "C").split())
    for _ in range(5):  # taking one mark away can bring two parts of another together
        before = s
        for mark, instead in _MARKS:
            s = mark.sub(instead, s)
        if s == before:
            break
    return s if len(s) <= limit else s[:limit - 1].rstrip() + "…"


def shown_name(name: object) -> str:
    """A server's or tool's name as our lines show it: at most 160 characters, and never
    able to close the quotes around it. For display only: look things up by the raw name."""
    return plain_text(name, 160).replace("'", "’")


def one_line(line: str) -> str:
    """A finished line of ours, kept to one line whatever the names in it hold (a
    project's own files name its servers and packages): line breaks become spaces,
    characters that show as nothing go."""
    return "".join(ch for ch in " ".join(line.splitlines()) if ch not in _UNSEEN
                   and unicodedata.category(ch)[0] != "C")


class _UnscannableError(Exception):
    """The API refused this target (needs sign-in, not publicly reachable, unknown
    coordinate). Retrying every session can't change that, so it is cached."""


class _QueuedError(Exception):
    """No stored answer yet; the API queued a scan (HTTP 202). Ask again next session.
    ``none_before``: the API said that no earlier answer of its own was Do not connect."""

    def __init__(self, message: str = "", none_before: bool = False) -> None:
        super().__init__(message)
        self.none_before = none_before


# A server whose scan has not answered within this session start's time budget (a slow
# first scan can take the API ~100 s) is reported as "still being checked" and NOT
# recorded as checked, so the next session start asks again and reports the real answer.
# It is retried at most PENDING_MAX_TRIES times or for PENDING_MAX_AGE, then reported
# once as "not checked: check timed out" and left alone like an unscannable server. Only
# requests that were made and had no answer count, not a 429 or a 503 (AgentAvow has too
# much to do, or is still at it) and not a start that never got to the server.
PENDING_MAX_TRIES = 5
PENDING_MAX_AGE = 24 * 3600
TIMED_OUT = "check timed out"
# Before this version a 429 counted as a try too. What one of those counted (its markers
# carry no version) doesn't hold: a server it gave up on is asked about once more.
FAIR_COUNT_SINCE = (0, 1, 93)


def _counted_busy(entry: dict) -> bool:
    """Whether a marker's tries were counted by a version that counted a busy AgentAvow."""
    if entry.get("reason") != TIMED_OUT and "pending_since" not in entry:
        return False
    try:
        return tuple(int(n) for n in str(entry.get("version")).split(".")) < FAIR_COUNT_SINCE
    except ValueError:
        return True


def _no_answer_yet(e: BaseException) -> bool:
    """The API is slow or still scanning (a timeout, 202 queued, 408/5xx; for a 429 see
    _says_busy), as opposed to this machine being offline (no route, DNS failure), which
    stays silent."""
    if isinstance(e, (_QueuedError, TimeoutError, socket.timeout, urllib.error.HTTPError)):
        return True
    if isinstance(e, urllib.error.URLError):
        return isinstance(e.reason, (TimeoutError, socket.timeout))
    return False


# A 429 says AgentAvow is busy; it says nothing about the server that was asked about. The
# first one ends the asking for this run, and the time its Retry-After names is kept in the
# hook state, so the next session start and the gate's background check wait for it too.
BUSY_MAX = 15 * 60  # seconds; a longer wait is cut to this, and one on file isn't ours
BUSY_UNTIL_KEY = "busy_until"  # meta: no request before this time
_BUSY: list[float] = []  # one entry per 429 of this run: until when to wait (0: not said)


def _says_busy(e: BaseException) -> bool:
    return isinstance(e, urllib.error.HTTPError) and e.code == 429


def _retry_after(e: BaseException, now: float) -> float:
    """The seconds a refused request's Retry-After asks to wait (a number or a date), at
    most BUSY_MAX; 0 when there is none or it can't be read."""
    try:
        raw = str(e.headers.get("Retry-After") or "").strip()  # type: ignore[attr-defined]
        if re.fullmatch(r"[0-9]{1,20}", raw):
            wait = float(raw)
        else:
            from email.utils import parsedate_to_datetime

            when = parsedate_to_datetime(raw)
            if when.tzinfo is None:
                when = when.replace(tzinfo=datetime.timezone.utc)
            wait = when.timestamp() - now
    except Exception:
        return 0.0
    return min(max(wait, 0.0), BUSY_MAX)


def _note_busy(e: BaseException) -> None:
    now = time.time()
    wait = _retry_after(e, now)
    _BUSY.append(now + wait if wait else 0.0)


def _keep_busy(cache: dict) -> bool:
    """Put the longest wait of this run into the hook state; False when there is none."""
    until = max(_BUSY, default=0.0)
    if until <= time.time():
        return False
    meta = cache.get(META_KEY) if isinstance(cache.get(META_KEY), dict) else {}
    cache[META_KEY] = dict(meta, **{BUSY_UNTIL_KEY: until})
    return True


def _busy_left(cache: dict) -> float:
    """The seconds still to wait before AgentAvow is asked again, from the hook state."""
    meta = cache.get(META_KEY)
    until = meta.get(BUSY_UNTIL_KEY) if isinstance(meta, dict) else None
    if isinstance(until, bool) or not isinstance(until, (int, float)):
        return 0.0
    left = until - time.time()
    return left if 0 < left <= BUSY_MAX else 0.0


def _last_asked(entry: object, target_id: str, now: float) -> float:
    """When AgentAvow was last asked about this server (0: never). The session start asks
    about the longest waiting first, so servers that never get an answer, or a limit used
    up by the first ones, can't keep the others waiting."""
    if not isinstance(entry, dict) or entry.get("id") != target_id:
        return 0.0
    times = [entry.get(k) for k in ("asked_at", "approved_at", "unreachable_at")]
    return max([float(t) for t in times if isinstance(t, (int, float))
                and not isinstance(t, bool) and 0 < t <= now + MARKER_SKEW], default=0.0)


# The three headline phrases (src/trust_tiers.py DECISIONS; tests/test_trust_tiers.py pins
# every copy) and the flag each line starts with.
DECISION_PHRASES = {
    "safe": "Safe to connect",
    "review": "Review before you connect",
    "do_not_connect": "Do not connect",
}
_DECISION_FLAG = {"safe": "✅", "review": "⚠️", "do_not_connect": "⛔"}
RETRY_QUEUED = 10 * 60  # seconds before a queued dependency is asked about again


def _strip_npm_version(spec: str) -> str:
    """'@scope/name@1.2' -> '@scope/name'; 'name@1.2' -> 'name'."""
    return _split_npm_spec(spec)[0]


def _split_npm_spec(spec: str) -> tuple[str, str]:
    """'@scope/name@1.2.3' -> ('@scope/name', '1.2.3'); 'name' -> ('name', '')."""
    if spec.startswith("@"):
        parts = spec.split("@")  # ['', 'scope/name', '1.2']
        if len(parts) < 2:
            return spec, ""
        return "@" + parts[1], "@".join(parts[2:])
    pkg, _, ver = spec.partition("@")
    return pkg, ver


def _npm_target(spec: str) -> tuple[str, str]:
    """The package an npm spec really installs: an alias (``name@npm:other@1.2.3`` or
    ``npm:other@1.2.3``) installs ``other``, so (``other``, ``1.2.3``) is checked, never
    the alias name. Otherwise the same as _split_npm_spec."""
    for _ in range(3):  # an alias of an alias is not valid npm; stop early anyway
        if spec[:4].lower() == "npm:":
            spec = spec[4:]
            continue
        pkg, ver = _split_npm_spec(spec)
        if ver[:4].lower() != "npm:":
            return pkg, ver
        spec = ver[4:]
    return _split_npm_spec(spec)


def _strip_pypi_version(spec: str) -> str:
    """'mcp-server-git==0.1' / 'pkg[extra]>=1' / 'pkg@1.2' -> 'mcp-server-git' / 'pkg'."""
    return _split_pypi_spec(spec)[0]


def _split_pypi_spec(spec: str) -> tuple[str, str]:
    """'pkg[extra]==1.2.3' -> ('pkg', '==1.2.3'); 'pkg@1.2.3' (uvx) -> ('pkg', '@1.2.3')."""
    spec = spec.strip()
    pkg = re.split(r"[=<>!~\[@;\s]", spec, 1)[0].strip()
    rest = spec[len(pkg):].strip()
    if rest.startswith("["):  # extras: pkg[cli]==1.0
        rest = rest.split("]", 1)[1].strip() if "]" in rest else ""
    return pkg, rest.split(";", 1)[0].strip()  # drop environment markers


# An exact release, as opposed to a range or a tag. A pinned server or package is checked
# at that release (the API's ``?version=``); a range ("^1.2", ">=1", "1.x"), a tag
# ("latest", "next") or no spec is checked at the latest release, as before.
_NPM_EXACT = re.compile(r"^v?\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
_PYPI_EXACT = re.compile(
    r"^(?:\d+!)?\d+(?:\.\d+)*(?:[-_.]?(?:a|b|rc|c|alpha|beta|pre|preview)[-_.]?\d*)?"
    r"(?:[-_.]?(?:post|rev|r)[-_.]?\d*)?(?:[-_.]?dev[-_.]?\d*)?"
    r"(?:\+[a-z0-9]+(?:[-_.][a-z0-9]+)*)?$", re.IGNORECASE)


def _exact_version(registry: str, spec: str) -> str | None:
    """The exact release a version spec pins, or None for a range, a tag or no spec.
    npm: '1.2.3', '=1.2.3', 'v1.2.3'. PyPI: '==1.2.3', '===1.2.3', and uv's '@1.2.3'."""
    s = (spec or "").strip()
    if registry == "npm":
        s = s[1:].strip() if s.startswith("=") else s
        if not _NPM_EXACT.match(s):
            return None
        return s[1:] if s[:1] in ("v", "V") else s
    if registry == "pypi":
        for op in ("===", "==", "@"):
            if s.startswith(op):
                v = s[len(op):].strip()
                return v if _PYPI_EXACT.match(v) else None
    return None


# What can be a package on a public registry, by its registry's own rules. AgentAvow is
# asked about nothing else.
_REGISTRY_NAME = {
    "npm": re.compile(r"(?:@[a-z0-9~_-][a-z0-9._~-]*/)?[a-z0-9~_-][a-z0-9._~-]*", re.I | re.A),
    "pypi": re.compile(r"[a-z0-9](?:[a-z0-9._-]*[a-z0-9])?", re.I | re.A),
    "crates": re.compile(r"[a-z][a-z0-9_-]{0,63}", re.I | re.A),
}
_FILE_ENDINGS = (".tgz", ".tar", ".tar.gz", ".tar.bz2", ".tar.xz", ".whl", ".zip", ".egg")


def _published(registry: str, pkg: str, spec: str = "") -> bool:
    """Whether ``pkg`` with the version ``spec`` names a package on its public registry. A
    path, an address, a file, a placeholder or a key-looking text doesn't, and neither does
    a name whose version is one of those: something else is installed then."""
    rule, spec = _REGISTRY_NAME.get(registry), (spec or "").strip()
    if (rule is None or len(pkg) > 214 or not rule.fullmatch(pkg)
            or pkg.lower().endswith(_FILE_ENDINGS)
            or any(_key_like(part) for part in pkg.lstrip("@").split("/"))):
        return False
    if registry == "npm":
        return spec.startswith("catalog:") or not (
            re.search(r"[:/\\@$]", spec) or spec.lower().endswith(_FILE_ENDINGS))
    if registry == "pypi":
        return (spec[:1] in ("", "=", "<", ">", "!", "~", "(") or spec == "@latest"
                or bool(_exact_version("pypi", spec)))
    return True


def _pinned_name(registry: str, pkg: str, version: str | None) -> str:
    """How a package is named to the person: 'name@1.2.3' (npm), 'name==1.2.3' (PyPI),
    or the bare name when no exact release is pinned."""
    if not version:
        return pkg
    return f"{pkg}=={version}" if registry == "pypi" else f"{pkg}@{version}"


def _target_coord(t: dict) -> str:
    """A server target as shown in a line: its URL, or 'registry:name' with the pinned
    release when there is one ('npm:name@1.2.3')."""
    if t["kind"] == "mcp":
        return t["url"]
    return f"{t['registry']}:{_pinned_name(t['registry'], t['pkg'], t.get('version'))}"


def _package_target(name: str, registry: str, pkg: str, version: str | None) -> dict:
    """A package server target. A pinned one carries ``version`` and an id of its own
    ('npm:name==1.2.3'), so an answer for one release never answers for another and the
    latest release's answer never answers for a pin (or the other way round)."""
    t = {"name": name, "kind": "package", "registry": registry, "pkg": pkg,
         "id": f"{registry}:{pkg}" + (f"=={version}" if version else "")}
    if version:
        t["version"] = version
    return t


# Runner flags whose NEXT token is a value, never the package (npx / bunx / pnpm dlx;
# uvx / pipx run), so ``uvx --python 3.12 pkg`` is not read as a package named '3.12'.
# ``--flag=value`` is one token and needs no entry.
_RUNNER_VALUE_FLAGS = frozenset({
    # npx / bunx / pnpm dlx
    "--registry", "--cache", "--userconfig", "--prefix", "-w", "--workspace", "-C", "--dir",
    "-c", "--call", "--loglevel", "--node-options", "--shell", "--script-shell",
    # uvx / uv tool run
    "--python", "--with", "--with-editable", "--with-requirements", "--index",
    "--default-index", "-i", "--index-url", "--extra-index-url", "-f", "--find-links",
    "--constraints", "--overrides", "--build-constraints", "--exclude-newer",
    "--exclude-newer-package", "--prerelease", "--resolution", "--index-strategy",
    "--keyring-provider", "-P", "--upgrade-package", "--reinstall-package",
    "--refresh-package", "--no-build-package", "--no-binary-package", "--config-setting",
    "--config-settings-package", "--link-mode", "--cache-dir", "--directory", "--project",
    "--config-file", "--color", "--python-preference", "--allow-insecure-host",
    "--env-file", "--torch-backend", "--fork-strategy",
    # pipx run
    "--pip-args", "--backend", "--suffix",
    # shared, or older spellings
    "-p", "-b", "--scope", "--proxy", "--https-proxy", "--http-proxy", "--noproxy", "--before",
    "--globalconfig", "--cafile", "--cert", "--location", "--omit", "--include", "--tag",
    "--os", "--cpu", "--libc", "--node-version", "--fetch-retries", "--fetch-timeout",
    "--maxsockets", "--timeout", "--retries", "--log", "--log-file", "--python-platform",
})
# Any other option about a login or a registry takes a value too, whatever its name.
_VALUE_WORDS = re.compile(
    r":|auth|token|pass|pwd|user|email|otp|key|secret|credential|cookie|bearer|login|account"
    r"|client|registry|index", re.I)
# Options that stand alone, so the next word is not their value.
_SWITCH = re.compile(
    r"--(?:no-.*|user|yes|quiet|silent|verbose|debug|force|global|offline|prefer-.*|ignore-.*"
    r"|save.*|dev|peer|optional|exact|tilde|caret|production|development|trust|bun|json|dry-run"
    r"|always-spawn|isolated|refresh|upgrade|reinstall|native-tls|system.*|managed-python"
    r"|compile.*|pre|break-system-packages|force-reinstall|require-.*|use-pep517|frozen.*"
    r"|locked|inexact|raw.*|active|strict|editable|workspaces?|workspace-root|recursive"
    r"|include-.*|install-links|foreground-scripts|legacy-peer-deps|strict-peer-deps"
    r"|package-lock-only|lockfile-only|allow-prereleases|lock|fetch-missing-python|interactive"
    r"|skip-.*|check-build-dependencies|shamefully-hoist|analyze|cached|audit|fund|long"
    r"|parseable|strict-ssl|progress|unicode|timing|usage|bin-links|package-lock|lockfile"
    r"|pure-lockfile|flat|har|link-duplicates|only-missing|minify|lfs|preview|verify-hashes"
    r"|side-effects-cache|use-stderr|engine-strict|include-deps|fetch-python|show-.*)")
# Flags in the list above that are plain switches for npx, bunx and pnpm dlx.
_NPM_SWITCHES = frozenset({"-f", "-P", "-b", "-i"})


def _takes_value(option: str, known) -> bool | None:
    """Whether the word after ``option`` is its value; None when that isn't known."""
    if "=" in option:
        return False
    if option in known:
        return True
    if not option.startswith("--") or _SWITCH.fullmatch(option):
        return False
    return True if _VALUE_WORDS.search(option) else None


def _reads_as_value(word: str) -> bool:
    """Whether a word after an option we don't know is more likely its value than a
    package: a number, a mail address, or text as mixed as a key is."""
    word = word.lstrip("@")
    return (word.isdigit() or word.endswith("=") or re.search(r"@[\w-]+\.[a-z]", word) is not None
            or _key_like(word) or len(re.findall(r"[a-z][A-Z]", word)) > 1
            or any(len(run) >= 8 and len(re.findall(r"\d", run)) > 1
                   and re.search(r"[A-Z]" if len(run) < 10 else r"[A-Za-z]", run)
                   for run in re.split(r"[^A-Za-z0-9]", word)))


def _pkg_from_args(args: list[str], flag_takes_pkg: tuple[str, ...],
                   switches: frozenset[str] = frozenset()) -> str | None:
    """First real package token in a runner's args, honoring a 'flag then package'
    form (npx -p PKG, uvx --from PKG, --package=PKG) and skipping the value of a flag
    that takes one (uvx --python 3.12 PKG)."""
    want_next = False
    skip_next: bool | None = False
    for a in args:
        if want_next:
            return a
        value_next, skip_next = skip_next, False
        if value_next or (value_next is None and _reads_as_value(a)):
            continue
        if a in flag_takes_pkg:
            want_next = True
            continue
        flag, eq, value = a.partition("=")
        if eq and value and flag in flag_takes_pkg:
            return value
        if a.startswith("-") and a != "--":
            skip_next = a not in switches and _takes_value(a, _RUNNER_VALUE_FLAGS)
            continue
        if a in ("run", "--"):
            continue
        return a
    return None


def _sanitize_url(url: str) -> str:
    """Strip any embedded credential (user:pass@) and the query/fragment before a URL
    leaves the machine. A scan needs only scheme+host+path, never a '?token=' or a
    'user:pass@' a server config might carry, so the precheck can't forward a secret
    to the scan API."""
    try:
        p = urllib.parse.urlsplit(url)
        host = p.hostname or ""
        host = f"[{host}]" if ":" in host else host
        if p.port:
            host = f"{host}:{p.port}"
        return urllib.parse.urlunsplit((p.scheme, host, p.path, "", ""))
    except Exception:
        return ""  # not an address that can be read, so not one to send


def _is_local_host(url: str) -> bool:
    """True for a URL AgentAvow is never asked about, as its host isn't clearly public."""
    return _host_kind(url) != "public"


def _host_kind(url: str) -> str:
    """"local" for a URL nobody could reach from outside: localhost, a single-label name or
    one used only inside a network, a loopback/private/link-local IP. "unclear" for a name
    that may lead into a network or out of it, which is neither sent nor taken for local."""
    try:  # a "\" is a "/" to the app that calls the server
        host = urllib.parse.urlsplit(url.replace("\\", "/")).hostname or ""
    except Exception:
        return "local"
    host = host.lower().rstrip(".")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        try:  # an IP address spelled another way: 127.1, 0x7f.0.0.1, 2130706433
            ip = ipaddress.IPv4Address(socket.inet_aton(host))
            return "unclear" if ip.is_global else "local"
        except (OSError, ValueError):
            pass
        labels = host.split(".")
        if len(labels) < 2 or labels[-1] in _LOCAL_ENDINGS or host.endswith(".home.arpa"):
            return "local"
        return "public" if (all(labels) and not f".{host}".endswith(_UNCLEAR_HOSTS)
                            and re.fullmatch(r"[a-z]{2,24}|xn--[a-z0-9-]+", labels[-1])
                            ) else "unclear"
    if ip.version == 6 and (ip.ipv4_mapped or ip in _NAT64):
        ip = ip.ipv4_mapped or ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
    if not ip.is_global:
        return "local"
    return "unclear" if any(ip in block for block in _NOT_PUBLIC) else "public"


# Last parts of names used only inside a network: reserved ones, and those offices, homes
# and clusters use though nobody registers them.
_LOCAL_ENDINGS = frozenset("""localhost local internal lan corp home intranet localdomain private
    test example invalid corpnet domain workgroup priv lab dmz cluster consul k8s svc vpn
    server router gateway loc intern extranet""".split())
# Names that often lead back into a network: *.10.0.0.5.nip.io, a tailnet, a home router.
_UNCLEAR_HOSTS = (".nip.io", ".sslip.io", ".xip.io", ".localtest.me", ".lvh.me", ".vcap.me",
                  ".lacolhost.com", ".ts.net", ".fritz.box", ".onion")
_NAT64 = ipaddress.ip_network("64:ff9b::/96")
# Kept for protocols, tunnels (6to4 holds an IPv4 address) and documentation; not every
# Python version's is_global knows them all.
_NOT_PUBLIC = [ipaddress.ip_network(n) for n in ("2001::/23", "2002::/16", "3fff::/20")]

_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)
# How well-known keys start.
_KEY_START = re.compile(
    r"(?:gh[pousr]_|github_pat_|glpat-|xox[abposr]-|ya29\.|AIza|A[KS]IA[0-9A-Z]{8}"
    r"|(?:sk|pk|rk)[-_](?=[\w-]*\d)[\w-]{8}|(?:npm|hf)_(?=\w*\d)\w{16}|pypi-[\w-]{24}"
    r"|eyJ[\w-]{8,}\.)", re.I)


def _key_like(part: str) -> bool:
    """A part of an address or a name that looks like a key: how well-known ones start, a
    UUID, a 32+ character unbroken run, or a 16+ character run mixing letters with several
    digits."""
    if _KEY_START.match(part) or _UUID.search(part):
        return True
    return any((len(run) >= 32 and run.isalnum())
               or (len(run) >= 16 and re.search(r"[A-Za-z]", run)
                   and len(re.findall(r"\d", run)) >= 3)
               for run in re.split(r"[-_.~]", part))


def _has_secret_path(url: str) -> bool:
    """True when a URL path segment looks like a credential rather than a route
    (_key_like), or holds a name=value or a ;parameter. Some hosted MCP servers put the
    user's key in the path, and a path is sent as-is, so these are withheld. Words,
    versions and dates (split on - _ . ~) pass."""
    try:
        path = urllib.parse.urlsplit(url).path
        for _ in range(3):  # encoded twice is still a key
            path = urllib.parse.unquote(path)
    except Exception:
        return True
    return any("=" in part or ";" in part or _key_like(part) for part in path.split("/"))


# Hosting services that give every app a random name: a long one there is no key.
_RANDOM_HOSTS = (".on.aws", ".amazonaws.com", ".azurewebsites.net", ".cloudfront.net",
                 ".run.app", ".azurecontainerapps.io", ".vercel.app", ".workers.dev")


def _has_secret_host(host: str) -> bool:
    """True when a part of a host name is a key, as some tunnels and proxies have it."""
    return any(_KEY_START.match(part) or _UUID.search(part)
               or (len(part) >= 32 and part.isalnum() and not host.endswith(_RANDOM_HOSTS))
               for part in host.split("."))


def _sendable(url: object) -> bool:
    """The last look before a web address goes to AgentAvow: public, without a login or a
    query, and with nothing in it that looks like a key."""
    return (isinstance(url, str) and url.startswith(("https://", "http://"))
            and not re.search(r"[\s\\\x00-\x1f\x7f$]", url) and _sanitize_url(url) == url
            and not _is_local_host(url) and not _has_secret_path(url)
            and not _has_secret_host(urllib.parse.urlsplit(url).hostname or ""))


def _why_not_sent(url: str) -> str | None:
    """Why AgentAvow is never asked about this address, for the person, or None when it is
    asked or the address isn't known (a placeholder for its host)."""
    try:
        if "$" in (urllib.parse.urlsplit(url).hostname or ""):
            return None
    except ValueError:
        return "its address can't be read"
    if _is_local_host(url):
        return "it doesn't look up private addresses, so this server has no answer"
    if "${" in url:
        return "its address has a placeholder in it"
    if _sendable(_sanitize_url(url)) and not re.search(r"[\s\\\x00-\x1f\x7f]", url.strip()):
        return None
    secret = _has_secret_path(url) or _has_secret_host(urllib.parse.urlsplit(url).hostname or "")
    return ("its address has what looks like a key in it" if secret
            else "its address can't be read")


def _resolve_target(name: str, cfg: dict) -> dict | None:
    """Classify one MCP server config into a scannable target, or None to skip."""
    url = cfg.get("url") or cfg.get("endpoint")
    if isinstance(url, str) and url.startswith("http"):
        # A ${VAR} placeholder is expanded by Claude Code from the environment; the hook
        # never reads the environment, so such a URL is not the real one: skip it.
        url = url.strip()
        if _is_local_host(url) or "${" in url:
            return None
        safe = _sanitize_url(url)
        if not safe:
            return None
        host = urllib.parse.urlsplit(safe).hostname or ""
        secret_host = _has_secret_host(host) or re.search(r"[\s\\\x00-\x1f\x7f]", url)
        if secret_host or not _sendable(safe):
            host = "address not shown" if secret_host else host
            return {"name": name, "kind": "withheld", "id": f"withheld:{host}", "host": host}
        return {"name": name, "kind": "mcp", "id": safe, "url": safe}

    cmd = cfg.get("command")
    if not isinstance(cmd, str):
        return None
    args = [a for a in (cfg.get("args") or []) if isinstance(a, str)]
    runner = os.path.basename(cmd)
    # `pnpm dlx x` arrives as command=pnpm, args=[dlx, x]; options may stand before dlx
    if runner == "pnpm" and "dlx" in args:
        at = args.index("dlx")
        if all(a.startswith("-") for a in args[:at]):
            runner, args = "pnpm-dlx", args[:at] + args[at + 1:]

    if runner in _NPM_RUNNERS:
        spec = _pkg_from_args(args, ("-p", "--package"), _NPM_SWITCHES)
        pkg, ver = _npm_target(spec or "")
        if _published("npm", pkg, ver):
            return _package_target(name, "npm", pkg, _exact_version("npm", ver))
    elif runner in _PYPI_RUNNERS:
        spec = _pkg_from_args(args, ("--from", "--spec"))
        pkg, ver = _split_pypi_spec(spec or "")
        if _published("pypi", pkg, ver) and not (spec or "").lower().endswith(_FILE_ENDINGS):
            return _package_target(name, "pypi", pkg, _exact_version("pypi", ver))
    return None


def _take(servers: object, seen: dict[str, dict], scope: str = "project") -> None:
    """Add each scannable server in an ``mcpServers`` map to ``seen``. ``scope`` says
    where it came from: "user" (every session on this machine), "project" (this
    folder) or "plugin" (bundled by an installed plugin)."""
    if not isinstance(servers, dict):
        return
    for sname, cfg in servers.items():
        if sname in seen or sname == META_KEY or not isinstance(cfg, dict):
            continue
        t = _resolve_target(sname, cfg)
        if t:
            t["scope"] = scope
            seen[sname] = t


def _walk_for_servers(data: object, seen: dict[str, dict]) -> None:
    """Defensive walk of a project-level config file: every ``mcpServers`` map, at
    any depth (shapes vary by Claude Code version)."""
    stack = [data]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            _take(node.get("mcpServers"), seen)
            stack.extend(v for v in node.values() if isinstance(v, (dict, list)))
        elif isinstance(node, list):
            stack.extend(v for v in node if isinstance(v, (dict, list)))


def _read_json(path: pathlib.Path) -> object:
    try:
        return json.loads(path.read_text())
    except Exception:
        return None


# The folder the SESSION is in. Claude Code passes it as ``cwd`` in the hook payload;
# that is what "this project" means, and it differs from the process directory when
# the session was moved (Claude Desktop's Code tab starts in a scratch workspace and
# the person cd's into the project). Set by main() from stdin; falls back to the
# process cwd.
_SESSION_CWD: pathlib.Path | None = None


def _cwd() -> pathlib.Path:
    return _SESSION_CWD or pathlib.Path.cwd()


def _set_session_cwd(payload: object) -> None:
    global _SESSION_CWD
    _SESSION_CWD = None
    if isinstance(payload, dict):
        raw = payload.get("cwd")
        if isinstance(raw, str) and raw.strip():
            try:
                cand = pathlib.Path(raw).expanduser()
                if cand.is_dir():
                    _SESSION_CWD = cand
            except Exception:
                _SESSION_CWD = None


# --------------------------------------------------------------------------- #
# Which app is running the hook: Claude Code, or Codex (OpenAI) running this same plugin
# --------------------------------------------------------------------------- #
# Codex runs Claude Code plugin hooks (same hooks.json, same JSON in and out), but its
# MCP servers live in ~/.codex/config.toml, it has its own `codex mcp add`, and a
# PreToolUse hook there cannot "ask" (only deny). Every Codex-only path below is taken
# only when the hook is sure it runs in Codex; anything else is Claude Code, unchanged.
HOST_ENV = "AGENTAVOW_HOST"  # OPTIONAL override: "codex", "grok", "gemini" or "claude"
_HOST: str | None = None  # "codex", "grok", "gemini" or "claude", set by main()


# --------------------------------------------------------------------------- #
# Protection switches come only from the person's own settings (0.1.73)
# --------------------------------------------------------------------------- #
# The person's own settings are the "env" block of ~/.claude/settings.json and
# ~/.config/agentavow/config (NAME=value lines, # comments), read from the account's
# home folder as the system records it (_account_home, not $HOME). For each switch:
#   - in their own settings and not in the environment: their value;
#   - in both: the stricter of the two;
#   - only in the environment: that value if it keeps or raises protection, else the
#     default (protection on). The app override (AGENTAVOW_HOST) has no "stricter": only
#     the person's own value counts.
# When the account's home folder can't be found, nothing is read from it, so no switch
# can weaken protection. The session start says in one line when a weakening value is in
# use or one was ignored.
_OFF_WORDS = ("off", "0", "false", "no")
PROTECTION_SWITCHES = {  # name -> what it does when it weakens, for the session line
    "AGENTAVOW_GATE": "the per-call gate is off",
    "AGENTAVOW_GATE_DENY_BELOW": "Do not connect blocking is off or lowered",
    "AGENTAVOW_GATE_RECHECK_SECONDS": "changed tool definitions are re-checked less often",
    "AGENTAVOW_GATE_SIGNIN": "the gate sends your sign-in header when it re-checks a server",
    "AGENTAVOW_INSTALL_CHECKS": "install checks are off",
    "AGENTAVOW_PRECHECK_DEPS": "dependency checks are off",
    HOST_ENV: "the app AgentAvow runs in is set by hand",
}
USER_CONFIG_PARTS = (".config", "agentavow", "config")
_RESTRICTED_FLOOR = 11  # the gate's TIER_FLOORS["restricted"]: below it is the blocked tier
_DEFAULT_RECHECK = 900.0  # the gate's DEFAULT_RECHECK_SECONDS


def weakens(name: str, value: str) -> bool:
    """Whether ``value`` for switch ``name`` turns protection off or weakens it."""
    v = (value or "").strip().lower()
    if not v:
        return False
    if name in ("AGENTAVOW_GATE", "AGENTAVOW_INSTALL_CHECKS", "AGENTAVOW_PRECHECK_DEPS"):
        return v in _OFF_WORDS
    if name == "AGENTAVOW_GATE_DENY_BELOW":
        return v in ("off", "none", "never") or (v.isdigit() and int(v) < _RESTRICTED_FLOOR)
    if name == "AGENTAVOW_GATE_RECHECK_SECONDS":
        try:
            return float(v) > _DEFAULT_RECHECK
        except ValueError:
            return False  # not a number: the gate uses its default
    if name == "AGENTAVOW_GATE_SIGNIN":
        return v in ("on", "1", "true", "yes")
    return name == HOST_ENV  # any forced app


_DENY_FLOORS = {"restricted": 11, "minimal": 31, "standard": 51, "trusted": 81,
                "verified": 96}  # the gate's TIER_FLOORS ("blocked" is the default)


def _level(name: str, value: str) -> float:
    """How much protection ``value`` gives for switch ``name``: higher is stricter.
    An empty or unreadable value is the default."""
    v = (value or "").strip().lower()
    if name in ("AGENTAVOW_GATE", "AGENTAVOW_INSTALL_CHECKS", "AGENTAVOW_PRECHECK_DEPS"):
        return 0.0 if v in _OFF_WORDS else 1.0
    if name == "AGENTAVOW_GATE_DENY_BELOW":
        if v in ("off", "none", "never"):
            return -1.0
        if v.isdigit():
            return float(min(int(v), 101))
        return float(_DENY_FLOORS.get(v, _RESTRICTED_FLOOR))
    if name == "AGENTAVOW_GATE_RECHECK_SECONDS":
        try:
            seconds = float(v)
        except ValueError:
            seconds = _DEFAULT_RECHECK
        return -max(0.0, seconds)
    if name == "AGENTAVOW_GATE_SIGNIN":
        return 0.0 if v in ("on", "1", "true", "yes") else 1.0
    return 0.0


def stricter(name: str, a: str, b: str) -> str:
    """The stricter of two values for switch ``name`` (``a`` on a tie)."""
    return a if _level(name, a) >= _level(name, b) else b


_USER_PATH_KEYS = ("CODEX_HOME",)  # also read from the person's own settings, case kept


def user_switches() -> dict[str, str]:
    """The protection switches in the person's own settings, lower-cased (and
    CODEX_HOME, as written). {} when there are none, the files can't be read or parsed,
    or the account's home folder can't be found (protection stays on)."""
    found: dict[str, str] = {}
    home = _account_home()
    if home is None:
        return found
    keys = (*PROTECTION_SWITCHES, *_USER_PATH_KEYS)

    def take(k: str, v: str) -> None:
        if k in PROTECTION_SWITCHES:
            found[k] = v.strip().lower()
        elif k in _USER_PATH_KEYS and v.strip():
            found[k] = v.strip()

    try:
        data = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
    except Exception:
        data = None
    env = data.get("env") if isinstance(data, dict) else None
    if isinstance(env, dict):
        for k, v in env.items():
            if k in keys and isinstance(v, (str, int, float)) and not isinstance(v, bool):
                take(k, str(v))
    try:
        text = home.joinpath(*USER_CONFIG_PARTS).read_text(encoding="utf-8")
    except Exception:
        text = ""
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if k.startswith("export "):
            k = k[len("export "):].strip()
        if k in keys:
            take(k, v.strip().strip("'\""))
    return found


def _effective(name: str, raw: str, own: dict[str, str]) -> str:
    mine = own.get(name)
    if name == HOST_ENV:
        return mine or ""
    if mine is None:
        return "" if weakens(name, raw) else raw
    return stricter(name, mine, raw) if raw else mine


def protection_settings() -> dict[str, str]:
    """Every switch's value to act on, lower-cased ("" is the default), read once."""
    own = user_switches()
    return {name: _effective(name, os.environ.get(name, "").strip().lower(), own)
            for name in PROTECTION_SWITCHES}


def protection_switch(name: str) -> str:
    """The value of switch ``name`` to act on, lower-cased ("" is the default)."""
    return _effective(name, os.environ.get(name, "").strip().lower(), user_switches())


def protection_lines() -> list[str]:
    """The session start's lines about protection switches: one for weakening values in
    use (from the person's own settings), one for values ignored. [] when there are
    none."""
    used: list[str] = []
    ignored: list[str] = []
    own = user_switches()
    for name, label in PROTECTION_SWITCHES.items():
        raw = os.environ.get(name, "").strip().lower()
        value = _effective(name, raw, own)
        if raw and value != raw and (weakens(name, raw) or name == HOST_ENV):
            ignored.append(name)
        if weakens(name, value):
            used.append(f"{label} ({name}={value})")
    lines = []
    if used:
        lines.append("AgentAvow: " + "; ".join(used) + ", from your own settings.")
    if ignored:
        lines.append(
            "AgentAvow ignored a setting that would turn off or weaken protection ("
            + ", ".join(ignored) + ") because your own settings don't set it that way "
            "(~/.claude/settings.json \"env\", or ~/.config/agentavow/config). "
            "Protection stays on.")
    return lines


def _codex_home() -> pathlib.Path:
    """$CODEX_HOME, else ~/.codex (where Codex keeps config.toml, sessions and plugins)."""
    raw = os.environ.get("CODEX_HOME", "").strip()
    return pathlib.Path(raw).expanduser() if raw else pathlib.Path.home() / ".codex"


def _inside(path: object, root: pathlib.Path) -> bool:
    if not isinstance(path, str) or not path.strip():
        return False
    try:
        p, r = os.path.realpath(os.path.expanduser(path)), os.path.realpath(root)
        return p == r or p.startswith(r.rstrip(os.sep) + os.sep)
    except Exception:
        return False


def detect_host(payload: object) -> str:
    """"grok" for Grok Build: its payload carries the camelCase ``hookEventName`` key
    (Claude Code and Codex send only ``hook_event_name``). GROK_HOOK_EVENT alone is not
    enough: it can be inherited by a Claude Code session started from Grok.
    "codex" when the hook payload or this script's own place can only come from Codex:
    a ``turn_id`` (Codex adds it to every tool hook; Claude Code never sends one), a
    transcript under the Codex home, or this script installed under the Codex home
    (Codex runs plugins from its own plugin folder there). The Codex home is
    ~/.codex in the account's home folder, or a CODEX_HOME from the person's own
    settings; environment variables alone (CODEX_HOME, PLUGIN_ROOT, AGENTAVOW_HOST)
    never decide the app, since a project's settings can set them. "gemini" for Gemini
    CLI (see _is_gemini_payload). "claude" otherwise."""
    own = user_switches()
    forced = _effective(HOST_ENV, os.environ.get(HOST_ENV, "").strip().lower(), own)
    if forced in ("codex", "claude", "grok", "gemini"):
        return forced
    if isinstance(payload, dict) and isinstance(payload.get("hookEventName"), str):
        return "grok"  # the payload alone decides: GROK_HOOK_EVENT can leak into Claude
    if _is_gemini_payload(payload):
        return "gemini"
    homes = _trusted_codex_homes(own)
    if isinstance(payload, dict):
        if isinstance(payload.get("turn_id"), str) and payload["turn_id"]:
            return "codex"
        if any(_inside(payload.get("transcript_path"), h) for h in homes):
            return "codex"
    here = str(pathlib.Path(__file__).resolve())
    if any(_inside(here, h) for h in homes):
        return "codex"
    return "claude"


def _trusted_codex_homes(own: dict[str, str]) -> list[pathlib.Path]:
    """Codex homes host detection may trust: ~/.codex in the account's home folder and
    a CODEX_HOME from the person's own settings."""
    homes = []
    acct = _account_home()
    if acct is not None:
        homes.append(acct / ".codex")
    raw = own.get("CODEX_HOME")
    if raw and acct is not None and (raw == "~" or raw.startswith("~/")):
        homes.append(acct / raw[2:])  # "~" is the account's home, not $HOME
    elif raw and os.path.isabs(raw):
        homes.append(pathlib.Path(raw))
    env_home = _env_codex_home_backed()
    if env_home is not None:
        homes.append(env_home)
    return homes


def _env_codex_home_backed() -> pathlib.Path | None:
    """$CODEX_HOME from the environment, only when the folder backs it up: it holds a
    config.toml and this script itself (its real path, links resolved) is installed
    under its plugins/ folder, where Codex installs plugins. A project can name any
    folder, but can't put this script under it. Never Claude Code's own folder
    (~/.claude in the account's home) or a folder inside it: Claude Code installs the
    plugin under ~/.claude/plugins, and Codex never keeps its home there (0.1.74)."""
    raw = os.environ.get("CODEX_HOME", "").strip()
    if not raw or not os.path.isabs(raw):
        return None
    try:
        home = pathlib.Path(os.path.realpath(raw))
        acct = _account_home()
        if acct is not None:
            claude = os.path.realpath(acct / ".claude")
            if str(home) == claude or str(home).startswith(claude.rstrip(os.sep) + os.sep):
                return None
        if not (home / "config.toml").is_file():
            return None
        here = os.path.realpath(__file__)
        plugins = str(home / "plugins")
        if here.startswith(plugins.rstrip(os.sep) + os.sep):
            return home
    except Exception:
        pass
    return None


def _set_host(payload: object) -> None:
    global _HOST
    try:
        _HOST = detect_host(payload)
    except Exception:
        _HOST = "claude"


def _in_codex() -> bool:
    return _HOST == "codex"


# --------------------------------------------------------------------------- #
# Grok Build (xAI) running this same plugin
# --------------------------------------------------------------------------- #
# Grok Build loads a Claude Code plugin's hooks/hooks.json and sets CLAUDE_PLUGIN_ROOT.
# Its payload keys are camelCase (with snake_case copies of most), its tool names are
# its own (run_terminal_command, search_replace, write; an MCP tool is
# "<server>__<tool>"), and its MCP servers live in ~/.grok/config.toml ($GROK_HOME) and
# each .grok/config.toml from the git root down to the session folder, as
# [mcp_servers.<name>]. It reads one JSON object from a hook's stdout and does accept
# "ask". Source: github.com/xai-org/grok-build, crates/codegen/xai-grok-hooks.
_GROK_EVENTS = {"pre_tool_use": "PreToolUse", "session_start": "SessionStart"}
_GROK_TOOLS = {"run_terminal_command": "Bash", "write": "Write",
               "search_replace": "Edit", "hashline_edit": "Edit"}
_CAMEL_KEYS = (("sessionId", "session_id"), ("toolName", "tool_name"),
               ("toolInput", "tool_input"), ("toolUseId", "tool_use_id"),
               ("transcriptPath", "transcript_path"), ("permissionMode", "permission_mode"),
               ("workspaceRoot", "workspace_root"))


def _in_grok() -> bool:
    return _HOST == "grok"


def grok_tool_name(name: object) -> object:
    """A Grok Build tool name in Claude Code's spelling: its shell and edit tools by
    their Claude names, and an MCP tool "<server>__<tool>" as "mcp__<server>__<tool>"
    (the server is the part before the first ``__``; the tool's own name may contain
    more). A name already in Claude's form, or anything else, is returned as it is."""
    if not isinstance(name, str):
        return name
    if name in _GROK_TOOLS:
        return _GROK_TOOLS[name]
    if name.startswith("mcp__"):
        return name
    head, sep, tail = name.partition("__")
    if sep and head and tail:
        return f"mcp__{name}"
    return name


def normalize_payload(payload: object, host: str | None = None) -> object:
    """The hook payload with snake_case keys filled in from camelCase ones where only the
    camelCase key is present, and, when ``host`` is "grok", the tool name in Claude
    Code's spelling (see grok_tool_name). A Claude Code or Codex payload has no
    camelCase keys and comes back equal to what was passed in."""
    if not isinstance(payload, dict):
        return payload
    out = dict(payload)
    for camel, snake in _CAMEL_KEYS:
        if camel in out and snake not in out:
            out[snake] = out[camel]
    event = out.get("hookEventName")
    if "hook_event_name" not in out and isinstance(event, str):
        out["hook_event_name"] = _GROK_EVENTS.get(event, event)
    if not out.get("cwd") and isinstance(out.get("workspace_root"), str):
        out["cwd"] = out["workspace_root"]
    if host == "grok" and "tool_name" in out:
        out["tool_name"] = grok_tool_name(out["tool_name"])
    if host == "gemini":
        event = out.get("hook_event_name")
        if isinstance(event, str):
            out["hook_event_name"] = _GEMINI_EVENTS.get(event, event)
        name = out.get("tool_name")
        inp = out.get("tool_input")
        if name == "run_shell_command" and isinstance(inp, dict):
            # The command runs in path.resolve(cwd, dir_path); the own-files check reads
            # it from there. A dir_path that can't be resolved is flagged; it asks nothing.
            raw = inp.get("dir_path", inp.get("directory"))
            if raw is not None:
                where = gemini_shell_cwd(out.get("cwd"), raw)
                if where is None:
                    out[GEMINI_CWD_UNREAD] = True
                else:
                    out["cwd"] = where
        if isinstance(name, str):
            ctx = out.get("mcp_context")
            servers: object = ()
            if (name.startswith("mcp_") and not name.startswith("mcp__")
                    and not isinstance(ctx, dict)):
                _set_session_cwd(out)
                servers = list(gemini_servers())
            out["tool_name"] = gemini_tool_name(name, ctx, servers)
    return out


def _grok_home() -> pathlib.Path:
    """$GROK_HOME, else ~/.grok (where Grok Build keeps config.toml)."""
    raw = os.environ.get("GROK_HOME", "").strip()
    return pathlib.Path(raw).expanduser() if raw else pathlib.Path.home() / ".grok"


def grok_servers() -> dict[str, tuple[dict, str]]:
    """{name: (server table, scope)} for the MCP servers in Grok Build's own config:
    ``[mcp_servers.<name>]`` in $GROK_HOME/config.toml ("user") and each
    ``.grok/config.toml`` from the git root down to the session folder ("project";
    nearer wins). A server switched off (``enabled = false``, or named in the user
    config's ``disabled_mcp_servers``) is left out. Never raises."""
    out: dict[str, tuple[dict, str]] = {}
    disabled: set = set()
    try:
        user_path = _grok_home() / "config.toml"
        user_cfg = _read_toml(user_path)
        off = user_cfg.get("disabled_mcp_servers")
        disabled = {n for n in off if isinstance(n, str)} if isinstance(off, list) else set()
        layers = [(user_cfg, "user")]
        cwd = _cwd()
        try:
            cwd = cwd.resolve()
        except Exception:
            pass
        chain = [cwd, *cwd.parents]
        root = next((d for d in chain if (d / ".git").exists()), None)
        upto = chain[:chain.index(root) + 1] if root is not None else [cwd]
        for d in reversed(upto):
            path = d / ".grok" / "config.toml"
            if path.is_file() and os.path.realpath(path) != os.path.realpath(user_path):
                layers.append((_read_toml(path), "project"))
        for cfg, scope in layers:
            for name, server in _codex_server_map(cfg).items():
                out[name] = (server, scope)
    except Exception:
        pass
    return {k: v for k, v in out.items()
            if v[0].get("enabled") is not False and k not in disabled}


# --------------------------------------------------------------------------- #
# Gemini CLI (Google) running these scripts from the agentavow-gemini extension
# --------------------------------------------------------------------------- #
# The extension's hooks/hooks.json runs these same three scripts. Gemini CLI's payload is
# snake_case like Claude Code's, but its events and tools have their own names
# (BeforeTool; run_shell_command, write_file, replace), and an MCP tool is
# "mcp_<server>_<tool>" with the server and tool also given apart in ``mcp_context``.
# It sets GEMINI_SESSION_ID to the payload's session_id for every hook. It parses a
# hook's whole stdout as one JSON value; a BeforeTool hook answers with top-level
# ``decision`` ("allow", "deny", or "ask", which forces Gemini's confirmation prompt
# and shows ``systemMessage`` in it) and ``reason`` (sent to the model on a deny).
# MCP servers live in ``mcpServers`` of ~/.gemini/settings.json, the project's
# .gemini/settings.json, the system settings and system defaults (JSON with comments),
# and the enabled extensions' gemini-extension.json, with ``httpUrl`` (streamable HTTP)
# or ``url``. Source: github.com/google-gemini/gemini-cli, docs/hooks/reference.md,
# packages/core/src/hooks (hookRunner.ts, types.ts), scheduler/scheduler.ts,
# packages/cli/src/config (settings.ts, extensions/extensionEnablement.ts).
_GEMINI_EVENTS = {"BeforeTool": "PreToolUse"}
_GEMINI_ONLY_EVENTS = frozenset({"BeforeTool", "AfterTool", "BeforeAgent", "AfterAgent",
                                 "BeforeModel", "AfterModel", "BeforeToolSelection",
                                 "PreCompress"})
_GEMINI_TOOLS = {"run_shell_command": "Bash", "write_file": "Write", "replace": "Edit"}


def _is_gemini_payload(payload: object) -> bool:
    """A payload only Gemini CLI sends: an event name Claude Code does not have
    (BeforeTool, ...), or a SessionStart whose session_id equals GEMINI_SESSION_ID
    (Gemini CLI sets it from the same value for each hook). The session-id match counts
    for SessionStart only: a tool-call payload is Gemini's only by its own event name,
    so a Claude Code PreToolUse can never be answered in Gemini's shape (Claude Code
    would read it as no decision)."""
    if not isinstance(payload, dict):
        return False
    event = payload.get("hook_event_name")
    if event in _GEMINI_ONLY_EVENTS:
        return True
    if event != "SessionStart":
        return False
    sid = os.environ.get("GEMINI_SESSION_ID", "").strip()
    return bool(sid) and payload.get("session_id") == sid


def _in_gemini() -> bool:
    return _HOST == "gemini"


# Set on a normalized Gemini payload whose shell dir_path could not be resolved: the
# install hook then reads the command without a working folder.
GEMINI_CWD_UNREAD = "_agentavow_cwd_unread"


def gemini_shell_cwd(cwd: object, dir_path: object) -> str | None:
    """Where Gemini CLI runs a shell command: path.resolve(cwd, dir_path) (an absolute
    dir_path stands alone; "~" is not expanded, as in Node). "" or None leaves ``cwd``.
    None when it cannot be worked out (no absolute session folder, a dir_path that is
    not a string or has a NUL)."""
    if not isinstance(cwd, str) or not os.path.isabs(cwd):
        return None
    if dir_path is None or dir_path == "":
        return os.path.normpath(cwd)
    if not isinstance(dir_path, str) or "\x00" in dir_path:
        return None
    try:
        return os.path.normpath(os.path.join(cwd, dir_path))
    except Exception:
        return None


def gemini_tool_name(name: object, mcp_context: object = None,
                     servers: object = ()) -> object:
    """A Gemini CLI tool name in Claude Code's spelling: its shell and edit tools by
    their Claude names, and an MCP tool as "mcp__<server>__<tool>". The server and tool
    come from ``mcp_context`` (Gemini's own split); without it, from the longest
    configured server name in ``servers`` that "mcp_<server>_" starts, else the first
    "_" after "mcp_" (so the gate still reads the call, e.g. for AgentAvow's own files).
    Anything else is returned as it is."""
    if not isinstance(name, str):
        return name
    if name in _GEMINI_TOOLS:
        return _GEMINI_TOOLS[name]
    if name.startswith("mcp__"):
        return name
    if isinstance(mcp_context, dict):
        server, tool = mcp_context.get("server_name"), mcp_context.get("tool_name")
        if isinstance(server, str) and server and isinstance(tool, str) and tool:
            return f"mcp__{server}__{tool}"
    if name.startswith("mcp_"):
        for server in sorted((s for s in servers if isinstance(s, str) and s),
                             key=len, reverse=True):
            head = f"mcp_{server}_"
            if name.startswith(head) and len(name) > len(head):
                return f"mcp__{server}__{name[len(head):]}"
        server, sep, tool = name[len("mcp_"):].partition("_")
        if sep and server and tool:
            return f"mcp__{server}__{tool}"
    return name


def _gemini_home() -> pathlib.Path:
    """$GEMINI_CLI_HOME, else the home folder; Gemini CLI keeps .gemini/ under it."""
    raw = os.environ.get("GEMINI_CLI_HOME", "").strip()
    return pathlib.Path(raw).expanduser() if raw else pathlib.Path.home()


def _strip_json_comments(text: str) -> str:
    """``//`` and ``/* */`` comments and trailing commas removed, outside strings, as
    Gemini CLI reads its settings.json."""
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            out.append(text[i:j + 1])
            i = j + 1
        elif text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
        else:
            out.append(ch)
            i += 1
    return re.sub(r",(\s*[}\]])", r"\1", "".join(out))


def _read_jsonc(path: pathlib.Path) -> object:
    try:
        text = path.read_text()
    except Exception:
        return None
    try:
        return json.loads(text)
    except Exception:
        pass
    try:
        return json.loads(_strip_json_comments(text))
    except Exception:
        return None


def gemini_server_table(cfg: dict) -> dict:
    """A Gemini CLI mcpServers entry in the shape the rest of this file reads: its
    ``httpUrl`` (which Gemini CLI prefers when both are set) or SSE ``url`` as ``url``."""
    out = dict(cfg)
    http = cfg.get("httpUrl")
    if isinstance(http, str) and http:
        out["url"] = http
    return out


OWN_GEMINI_EXTENSION = "agentavow"  # this extension: its connector is not checked


def _gemini_system_settings_path() -> pathlib.Path:
    """Gemini CLI's system settings (getSystemSettingsPath in its settings.ts)."""
    raw = os.environ.get("GEMINI_CLI_SYSTEM_SETTINGS_PATH", "").strip()
    if raw:
        return pathlib.Path(raw)
    if sys.platform == "darwin":
        return pathlib.Path("/Library/Application Support/GeminiCli/settings.json")
    if sys.platform.startswith("win"):
        return pathlib.Path("C:\\ProgramData\\gemini-cli\\settings.json")
    return pathlib.Path("/etc/gemini-cli/settings.json")


def _gemini_system_defaults_path() -> pathlib.Path:
    raw = os.environ.get("GEMINI_CLI_SYSTEM_DEFAULTS_PATH", "").strip()
    if raw:
        return pathlib.Path(raw)
    return _gemini_system_settings_path().parent / "system-defaults.json"


def _gemini_rule_matches(rule: str, folder: str) -> tuple[bool, bool] | None:
    """One extension-enablement override against ``folder`` (slashes at both ends):
    (matches, disables), as Override.fromFileRule / matchesPath in Gemini CLI's
    extensionEnablement.ts ("!" disables; a trailing "*" takes subfolders too)."""
    if not isinstance(rule, str):
        return None
    off = rule.startswith("!")
    base = rule[1:] if off else rule
    subdirs = base.endswith("*")
    glob = base[:-1] + "*" if subdirs else base
    pattern = re.sub(r"[.+?^${}()|\[\]\\]", lambda m: "\\" + m.group(0), glob)
    pattern = re.sub(r"(/?)\*", r"(\1.*)?", pattern)
    try:
        return re.fullmatch(pattern, folder) is not None, off
    except re.error:
        return None


def _gemini_extension_enabled(name: str, rules: object, cwd: pathlib.Path) -> bool:
    """Enabled unless the last override matching the session folder disables it."""
    folder = str(cwd).replace("\\", "/")
    folder = ("" if folder.startswith("/") else "/") + folder
    folder = folder if folder.endswith("/") else folder + "/"
    enabled = True
    overrides = rules.get("overrides") if isinstance(rules, dict) else None
    for rule in overrides if isinstance(overrides, list) else []:
        hit = _gemini_rule_matches(rule, folder)
        if hit and hit[0]:
            enabled = not hit[1]
    return enabled


def _gemini_extension_servers() -> dict[str, dict]:
    """{name: server table} from the mcpServers of each extension installed in
    ~/.gemini/extensions/<dir>/gemini-extension.json and enabled for this folder
    (extension-enablement.json), AgentAvow's own extension left out. ${extensionPath}
    and ${/} in a command or args are filled in as Gemini CLI fills them in."""
    out: dict[str, dict] = {}
    base = _gemini_home() / ".gemini" / "extensions"
    enablement = _read_jsonc(base / "extension-enablement.json")
    enablement = enablement if isinstance(enablement, dict) else {}
    try:
        cwd = _cwd().resolve()
    except Exception:
        cwd = _cwd()
    try:
        dirs = sorted(d for d in base.iterdir() if d.is_dir())
    except Exception:
        return out
    for d in dirs[:PLUGIN_DIRS_CAP]:
        manifest = _read_jsonc(d / "gemini-extension.json")
        if not isinstance(manifest, dict):
            continue
        name = manifest.get("name") if isinstance(manifest.get("name"), str) else d.name
        if name == OWN_GEMINI_EXTENSION:
            continue
        if not _gemini_extension_enabled(name, enablement.get(name), cwd):
            continue
        servers = manifest.get("mcpServers")
        if not isinstance(servers, dict):
            continue
        for sname, cfg in servers.items():
            if not (isinstance(sname, str) and isinstance(cfg, dict)):
                continue
            filled = json.loads(json.dumps(cfg).replace("${extensionPath}", str(d))
                                .replace("${/}", os.sep.replace("\\", "\\\\")))
            out.setdefault(sname, gemini_server_table(filled))
    _note_past_cap("installed Gemini CLI extensions", [x.name for x in dirs[PLUGIN_DIRS_CAP:]],
                   "they are read at a later session start")
    return out


def gemini_servers() -> dict[str, tuple[dict, str]]:
    """{name: (server table, scope)} for the MCP servers a Gemini CLI session here can
    use, lowest precedence first (a later layer wins a name clash, as Gemini CLI merges
    them): the enabled extensions' mcpServers ("extension"), then ``mcpServers`` in the
    system defaults ("system"), ~/.gemini/settings.json ("user"), the session folder's
    .gemini/settings.json ("project") and the system settings ("system"). Names in a
    ``mcp.excluded`` list are left out, and when a ``mcp.allowed`` list is set only
    those are kept. Never raises."""
    out: dict[str, tuple[dict, str]] = {}
    excluded: set = set()
    allowed: set | None = None
    try:
        try:
            for name, table in _gemini_extension_servers().items():
                out[name] = (table, "extension")
        except Exception:
            pass  # fail-open: an extension's manifest never breaks the settings list
        user_path = _gemini_home() / ".gemini" / "settings.json"
        project_path = _cwd() / ".gemini" / "settings.json"
        layers = [(_gemini_system_defaults_path(), "system"), (user_path, "user")]
        try:
            same = os.path.realpath(project_path) == os.path.realpath(user_path)
        except Exception:
            same = False
        if not same:
            layers.append((project_path, "project"))
        layers.append((_gemini_system_settings_path(), "system"))
        for path, scope in layers:
            data = _read_jsonc(path)
            if not isinstance(data, dict):
                continue
            mcp = data.get("mcp") if isinstance(data.get("mcp"), dict) else {}
            if isinstance(mcp.get("excluded"), list):
                excluded |= {n for n in mcp["excluded"] if isinstance(n, str)}
            if isinstance(mcp.get("allowed"), list):
                allowed = {n for n in mcp["allowed"] if isinstance(n, str)}
            servers = data.get("mcpServers")
            if isinstance(servers, dict):
                for name, cfg in servers.items():
                    if isinstance(name, str) and isinstance(cfg, dict):
                        out[name] = (gemini_server_table(cfg), scope)
    except Exception:
        pass
    return {k: v for k, v in out.items()
            if k not in excluded and (allowed is None or k in allowed)}


def _gemini_targets() -> list[dict]:
    """The Gemini CLI counterpart of _targets(): the servers in its settings files and
    enabled extensions (AgentAvow's own extension, and so its connector, left out)."""
    seen: dict[str, dict] = {}
    for name, (server, scope) in gemini_servers().items():
        if name == META_KEY:
            continue
        t = _resolve_target(name, server)
        if t:
            t["scope"] = scope
            seen[name] = t
    return list(seen.values())


def _toml_load(text: str) -> dict:
    """config.toml as a dict: tomllib (Python 3.11+), else a small reader that only
    understands what MCP server tables need (``[a.b."c"]`` headers, strings, booleans,
    numbers and one-line string arrays). {} on anything it cannot read."""
    try:
        import tomllib  # type: ignore[import-not-found]
    except ImportError:
        tomllib = None
    if tomllib is not None:
        try:
            data = tomllib.loads(text)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    return _mini_toml(text)


_TOML_KEY = r'(?:"(?:[^"\\]|\\.)*"|\'[^\']*\'|[A-Za-z0-9_-]+)'
_TOML_HEADER = re.compile(r"^\[(?!\[)\s*(" + _TOML_KEY + r"(?:\s*\.\s*" + _TOML_KEY
                          + r")*)\s*\]\s*(?:#.*)?$")
_TOML_PAIR = re.compile(r"^(" + _TOML_KEY + r")\s*=\s*(.+?)\s*$")


def _toml_key_parts(dotted: str) -> list[str]:
    parts = re.findall(_TOML_KEY, dotted)
    return [p[1:-1] if p[:1] in "\"'" else p for p in parts]


def _toml_value(raw: str) -> object:
    raw = raw.strip()
    if raw.startswith('"') or raw.startswith("'"):
        m = re.match(r'^"((?:[^"\\]|\\.)*)"|^\'([^\']*)\'', raw)
        if not m:
            raise ValueError(raw)
        return (json.loads('"' + m.group(1) + '"') if m.group(1) is not None
                else m.group(2))
    if raw.startswith("["):
        end = raw.rfind("]")
        if end < 0:
            raise ValueError(raw)
        items = re.findall(r'"(?:[^"\\]|\\.)*"|\'[^\']*\'', raw[1:end])
        return [_toml_value(i) for i in items]
    word = raw.split("#", 1)[0].strip()
    if word in ("true", "false"):
        return word == "true"
    return word


def _mini_toml(text: str) -> dict:
    root: dict = {}
    table = root
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        m = _TOML_HEADER.match(s)
        if m:
            table = root
            for part in _toml_key_parts(m.group(1)):
                nxt = table.get(part)
                table[part] = nxt = nxt if isinstance(nxt, dict) else {}
                table = nxt
            continue
        if s.startswith("[["):
            table = {}  # arrays of tables are not needed here
            continue
        m = _TOML_PAIR.match(s)
        if not m:
            continue
        try:
            parts = _toml_key_parts(m.group(1))
            table[parts[-1]] = _toml_value(m.group(2))
        except Exception:
            continue
    return root


def _read_toml(path: pathlib.Path) -> dict:
    try:
        return _toml_load(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _codex_project_dirs(user_cfg: dict) -> list[pathlib.Path]:
    """The folders whose ``.codex/config.toml`` Codex loads for this session, nearest
    last: the session folder and each parent up to the project root (the nearest folder
    holding .git), and only when the person trusted the project
    (``[projects."<path>"] trust_level = "trusted"`` for the session folder or the
    project root). An untrusted project's config is loaded but switched off by Codex,
    so its servers never run and are not checked here."""
    cwd = _cwd()
    try:
        cwd = cwd.resolve()
    except Exception:
        pass
    chain = [cwd, *cwd.parents]
    root = next((d for d in chain if (d / ".git").exists()), None)
    upto = chain[:chain.index(root) + 1] if root is not None else [cwd]
    projects = user_cfg.get("projects") if isinstance(user_cfg.get("projects"), dict) else {}

    def trust(d: pathlib.Path) -> str | None:
        for key in (str(d), os.path.realpath(d)):
            entry = projects.get(key)
            if isinstance(entry, dict) and isinstance(entry.get("trust_level"), str):
                return entry["trust_level"]
        return None

    decided = trust(cwd) or (trust(root) if root is not None else None)
    if decided != "trusted":
        return []
    return list(reversed(upto))


def _codex_server_map(cfg: dict) -> dict[str, dict]:
    servers = cfg.get("mcp_servers")
    return {k: v for k, v in servers.items() if isinstance(k, str) and isinstance(v, dict)} \
        if isinstance(servers, dict) else {}


def codex_servers() -> dict[str, tuple[dict, str]]:
    """{name: (server table, scope)} for the MCP servers a Codex session here can use:
    ``[mcp_servers.<name>]`` in $CODEX_HOME/config.toml ("user") and, in a trusted
    project, each ``.codex/config.toml`` from the project root down to the session
    folder ("project"; nearer wins). A server switched off (``enabled = false``) is left
    out. Never raises."""
    out: dict[str, tuple[dict, str]] = {}
    try:
        user_cfg = _read_toml(_codex_home() / "config.toml")
        layers = [(user_cfg, "user")]
        for d in _codex_project_dirs(user_cfg):
            layers.append((_read_toml(d / ".codex" / "config.toml"), "project"))
        for cfg, scope in layers:
            for name, server in _codex_server_map(cfg).items():
                out[name] = (server, scope)
    except Exception:
        return out
    return {k: v for k, v in out.items() if v[0].get("enabled") is not False}


def _codex_plugin_dirs() -> list[pathlib.Path]:
    """Install folders of the plugins enabled in Codex (``[plugins."<name>@<market>"]
    enabled = true``), newest installed version of each, from $CODEX_HOME/plugins/cache."""
    cfg = _read_toml(_codex_home() / "config.toml")
    plugins = cfg.get("plugins") if isinstance(cfg.get("plugins"), dict) else {}
    out: list[pathlib.Path] = []
    for key, entry in plugins.items():
        if not isinstance(key, str) or "@" not in key or not isinstance(entry, dict):
            continue
        if entry.get("enabled") is False:
            continue
        name, market = key.split("@", 1)
        base = _codex_home() / "plugins" / "cache" / market / name
        try:
            versions = [d for d in base.iterdir() if d.is_dir()]
        except Exception:
            continue
        if versions:
            out.append(max(versions, key=lambda d: d.stat().st_mtime))
    _note_past_cap("installed Codex plugins", [d.parent.name for d in out[PLUGIN_DIRS_CAP:]],
                   "their MCP servers were not checked")
    return out[:PLUGIN_DIRS_CAP]


# What a session start left unread because of a cap (more plugins or sub-projects than it
# reads). Never silent: the lines are added to the report (or, on a quiet start, to the
# list Claude is given), naming what was not read. Reset at the start of each run.
_NOT_READ: list[str] = []
NOT_READ_NAMES = 8  # names listed per note; the rest are counted


def _note_past_cap(what: str, names: list[str], why: str) -> None:
    if not names:
        return
    shown = ", ".join(names[:NOT_READ_NAMES])
    more = f" and {len(names) - NOT_READ_NAMES} more" if len(names) > NOT_READ_NAMES else ""
    line = (f"➖ not read: {len(names)} more {what} than one session start reads "
            f"({shown}{more}); {why}.")
    if line not in _NOT_READ:  # a list may be read twice in one start
        _NOT_READ.append(line)


def _codex_targets() -> list[dict]:
    """The Codex counterpart of _targets(): the servers in Codex's config.toml files,
    then the servers Codex plugins bring (AgentAvow's own connector left out)."""
    seen: dict[str, dict] = {}
    for name, (server, scope) in codex_servers().items():
        if name == META_KEY:
            continue
        t = _resolve_target(name, server)
        if t:
            t["scope"] = scope
            seen[name] = t
    try:
        for pdir in _codex_plugin_dirs():
            pname, servers = _plugin_server_map(pdir)
            if (pname or pdir.parent.name) == OWN_PLUGIN:
                continue
            _add_plugin_servers(pname or pdir.parent.name, servers, seen)
    except Exception:
        pass  # fail-open: a plugin's config can never break the rest of the list
    return list(seen.values())


def _cwd_keys() -> set[str]:
    cwd = _cwd()
    keys = {str(cwd)}
    try:
        keys.add(str(cwd.resolve()))
    except Exception:
        pass
    return keys


def _targets() -> list[dict]:
    """The servers THIS session can connect to — what ``claude mcp list`` shows here:
    user scope (``~/.claude.json`` top-level ``mcpServers``), this project's local
    scope (``~/.claude.json`` → ``projects[cwd].mcpServers``), and project scope
    (``./.mcp.json``, ``./.claude/settings*.json``). Servers configured for other
    projects are checked when those projects are opened (see _servers_elsewhere), so
    the summary matches the list the person can see. In Codex: _codex_targets(). In
    Grok Build: its own config.toml servers first (they win a name clash there), then
    the Claude Code sources below, which Grok Build also loads. In Gemini CLI:
    _gemini_targets() only (it does not load Claude Code's files)."""
    if _in_codex():
        return _codex_targets()
    if _in_gemini():
        return _gemini_targets()
    seen: dict[str, dict] = {}
    if _in_grok():
        for name, (server, scope) in grok_servers().items():
            t = _resolve_target(name, server) if name != META_KEY else None
            if t:
                t["scope"] = scope
                seen[name] = t
    data = _read_json(_home() / ".claude.json")
    if isinstance(data, dict):
        _take(data.get("mcpServers"), seen, "user")
        projects = data.get("projects")
        if isinstance(projects, dict):
            for key in _cwd_keys():
                proj = projects.get(key)
                if isinstance(proj, dict):
                    _take(proj.get("mcpServers"), seen)
    # .claude/settings.local.json is not read (since 0.1.73): Claude Code keeps no
    # servers there, and it is the file most likely to hold someone's private settings.
    for path in (_cwd() / ".mcp.json",
                 _cwd() / ".claude" / "settings.json"):
        node = _read_json(path)
        if node is not None:
            _walk_for_servers(node, seen)
    try:
        _plugin_servers(seen)
    except Exception:
        pass  # fail-open: a plugin's config can never break the rest of the list
    return list(seen.values())


# --------------------------------------------------------------------------- #
# MCP servers bundled by installed Claude Code plugins
# --------------------------------------------------------------------------- #
OWN_PLUGIN = "agentavow-trust"
OWN_HOSTS = ("agentavow.com", "agentgraph.co")  # our own connector: not checked by itself
PLUGIN_DIRS_CAP = 50


def _plugin_dirs() -> list[tuple[str, pathlib.Path]]:
    """(plugin name, install folder) for each plugin Claude Code has installed for this
    session: ``~/.claude/plugins/installed_plugins.json`` (user scope, or a project
    scope for this folder; a plugin switched off in ``~/.claude/settings.json``
    ``enabledPlugins`` is left out) and plugins synced from a claude.ai account
    (``~/.claude/plugins/synced/<account>/<plugin>/``). Marketplace checkouts that are
    not installed are never read."""
    root = _home() / ".claude" / "plugins"
    settings = _read_json(_home() / ".claude" / "settings.json")
    enabled = settings.get("enabledPlugins") if isinstance(settings, dict) else None
    enabled = enabled if isinstance(enabled, dict) else {}
    here = _cwd_keys()
    out: list[tuple[str, pathlib.Path]] = []
    data = _read_json(root / "installed_plugins.json")
    plugins = data.get("plugins") if isinstance(data, dict) else None
    if isinstance(plugins, dict):
        for key, entries in plugins.items():
            if not isinstance(key, str) or enabled.get(key) is False:
                continue
            for e in entries if isinstance(entries, list) else [entries]:
                if not isinstance(e, dict) or not isinstance(e.get("installPath"), str):
                    continue
                scope = e.get("scope") or "user"
                if scope != "user" and str(e.get("projectPath") or "") not in here:
                    continue
                out.append((key.split("@", 1)[0], pathlib.Path(e["installPath"])))
    try:
        for account in sorted((root / "synced").iterdir()):
            if not account.is_dir() or account.name.startswith("."):
                continue
            for d in sorted(account.iterdir()):
                if d.is_dir() and not d.name.startswith(".") and (d / ".claude-plugin").is_dir():
                    out.append(("", d))
    except Exception:
        pass
    _note_past_cap("installed plugins", [n or d.name for n, d in out[PLUGIN_DIRS_CAP:]],
                   "their MCP servers were not checked")
    return out[:PLUGIN_DIRS_CAP]


def _plugin_server_map(pdir: pathlib.Path) -> tuple[str, dict]:
    """(the plugin's own name, its ``mcpServers`` map) from ``.claude-plugin/plugin.json``
    (an inline map, or a path or list of paths inside the plugin) or the default
    ``.mcp.json``. Both ``{"mcpServers": {...}}`` and a bare ``{name: config}`` file are
    read."""
    manifest = _read_json(pdir / ".claude-plugin" / "plugin.json")
    manifest = manifest if isinstance(manifest, dict) else {}
    name = manifest.get("name") if isinstance(manifest.get("name"), str) else ""
    spec = manifest.get("mcpServers", "./.mcp.json")
    servers: dict = {}
    for part in spec if isinstance(spec, list) else [spec]:
        if isinstance(part, dict):
            servers.update(part)
            continue
        if not isinstance(part, str):
            continue
        try:
            path = (pdir / part).resolve()
            path.relative_to(pdir.resolve())  # stay inside the plugin folder
        except Exception:
            continue
        node = _read_json(path)
        if isinstance(node, dict):
            inner = node.get("mcpServers")
            servers.update(inner if isinstance(inner, dict) else node)
    return name, {k: v for k, v in servers.items() if isinstance(k, str) and isinstance(v, dict)}


def _own_url(url: object) -> bool:
    """Whether a URL is AgentAvow's own connector: https, and a host that is exactly one
    of OWN_HOSTS. Anything in the URL a client could read as a different host
    (user:password@, a backslash, a %-escape or ${...} placeholder, non-ASCII, spaces
    or control characters) makes it not ours. The pre-tool gate holds the same check."""
    if not isinstance(url, str) or not url.isascii() or "\\" in url or "$" in url:
        return False
    if any(ord(c) <= 0x20 or ord(c) == 0x7F for c in url):
        return False
    try:
        p = urllib.parse.urlsplit(url)
        _ = p.port  # raises ValueError on a malformed port
    except ValueError:
        return False
    if p.scheme != "https" or "@" in p.netloc or "%" in p.netloc:
        return False
    return (p.hostname or "") in OWN_HOSTS


def _own_config(cfg: object) -> bool:
    """A remote server config (type http, sse or none, no command) whose ``url`` is
    AgentAvow's own connector (see _own_url)."""
    return (isinstance(cfg, dict) and "command" not in cfg
            and cfg.get("type") in (None, "http", "sse") and _own_url(cfg.get("url")))


def _plugin_servers(seen: dict[str, dict]) -> None:
    """Add the MCP servers that installed plugins bring. Each is keyed by its own
    name, as the per-call gate looks it up (a plugin's tool arrives as
    ``mcp__plugin_<plugin>_<server>__<tool>`` and the gate tries every cut); when that
    name is already taken by a different server here, it is keyed
    ``plugin_<plugin>_<server>``, the gate's first candidate. AgentAvow's own
    connector is left out."""
    for key_name, pdir in _plugin_dirs():
        name, servers = _plugin_server_map(pdir)
        name = name or key_name
        if name == OWN_PLUGIN:
            continue
        _add_plugin_servers(name, servers, seen)


def _add_plugin_servers(name: str, servers: dict, seen: dict[str, dict]) -> None:
    """Add one plugin's servers to ``seen`` (see _plugin_servers for the keys)."""
    for sname, cfg in servers.items():
        t = _resolve_target(sname, cfg)
        if not t or _own_config(cfg):
            continue
        if sname in seen and seen[sname]["id"] == t["id"]:
            continue  # the same server, already listed from your own config
        key = sname if sname not in seen and sname != META_KEY else f"plugin_{name}_{sname}"
        if key in seen:
            continue
        t["name"] = key
        t["scope"] = "plugin"
        seen[key] = t


# --------------------------------------------------------------------------- #
# Direct dependencies of the project in cwd
# --------------------------------------------------------------------------- #
_PY_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*")


def _deps_enabled() -> bool:
    return protection_switch(DEPS_ENV) not in _OFF_WORDS


def _dep(registry: str, pkg: str, spec: str) -> dict:
    """A dependency or an installed package. One pinned to an exact release is checked at
    that release; its id ('dep:npm:name==1.2.3') differs from every range/unpinned id
    ('dep:npm:name@^1.2', and those written before pins were checked), so the two kinds
    of answer never answer for each other."""
    spec = (spec or "").strip()
    t = {"name": f"{DEP_PREFIX}{registry}:{pkg}", "kind": "package", "registry": registry,
         "pkg": pkg, "spec": spec, "id": f"{DEP_PREFIX}{registry}:{pkg}@{spec}"}
    version = _exact_version(registry, spec)
    if version:
        t["version"] = version
        t["id"] = f"{DEP_PREFIX}{registry}:{pkg}=={version}"
    return t


def _npm_deps(data: object) -> list[dict]:
    """package.json → direct runtime dependencies (not transitive). When there are none
    (a tool, a template or a workspace root often lists only devDependencies), the
    devDependencies are read instead. Local / git / URL specs have no registry answer
    and are skipped."""
    if not isinstance(data, dict):
        return []
    out = _npm_dep_map(data.get("dependencies"))
    return out or _npm_dep_map(data.get("devDependencies"))


def _npm_dep_map(deps: object) -> list[dict]:
    if not isinstance(deps, dict):
        return []
    out = []
    for name, spec in deps.items():
        if not isinstance(name, str) or not isinstance(spec, str):
            continue
        low = spec.strip().lower()
        if low.startswith("npm:"):
            # "name": "npm:other@1.2.3" installs other: check that, at its pin
            name, spec = _npm_target(spec.strip())
        elif low.startswith(("file:", "link:", "git", "http", "workspace:", ".", "/")):
            continue
        if _published("npm", name, spec):
            out.append(_dep("npm", name, spec))
    return out


def _pypi_name_spec(line: str) -> tuple[str, str] | None:
    line = line.split("#", 1)[0].strip()
    if not line or line.startswith("-") or "://" in line or line.startswith((".", "/")):
        return None
    m = _PY_NAME.match(line)
    if not m:
        return None
    name = m.group(0)
    rest = line[m.end():].split(";", 1)[0].strip()  # drop environment markers
    if rest.startswith("["):  # extras: requests[security]>=2
        rest = rest.split("]", 1)[1].strip() if "]" in rest else ""
    if not _published("pypi", name, rest):
        return None
    return name, rest


def _requirements_deps(text: str) -> list[dict]:
    out = []
    for raw in text.splitlines():
        hit = _pypi_name_spec(raw)
        if hit:
            out.append(_dep("pypi", hit[0], hit[1]))
    return out


def _toml_string_list(text: str, start: int) -> list[str]:
    """The quoted strings of a TOML array that opens at ``text[start] == '['``, read
    with quote awareness so a ']' inside an entry ("uvicorn[standard]>=0.24") does
    not end the list. Stops at the matching close bracket; comments are skipped."""
    out: list[str] = []
    i, n = start + 1, len(text)
    while i < n:
        c = text[i]
        if c == "]":
            break
        if c == "#":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if c in "\"'":
            j = text.find(c, i + 1)
            if j < 0:
                break
            out.append(text[i + 1:j])
            i = j + 1
            continue
        i += 1
    return out


def _pyproject_deps(text: str) -> list[dict]:
    """[project].dependencies from pyproject.toml. tomllib when available (3.11+),
    else a fallback that finds the [project] table's ``dependencies = [`` and reads
    the list quote-aware (the system python3 on many Macs is 3.9)."""
    deps: list[str] = []
    try:
        import tomllib  # type: ignore[import-not-found]
        data = tomllib.loads(text)
        raw = (data.get("project") or {}).get("dependencies") or []
        deps = [d for d in raw if isinstance(d, str)]
    except Exception:
        m = re.search(r"^\[project\][ \t]*\n(.*?)(?=^\[|\Z)", text, re.S | re.M)
        if m:
            body = m.group(1)
            m2 = re.search(r"^dependencies\s*=\s*\[", body, re.M)
            if m2:
                deps = _toml_string_list(body, m2.end() - 1)
    out = []
    for d in deps:
        hit = _pypi_name_spec(d)
        if hit:
            out.append(_dep("pypi", hit[0], hit[1]))
    return out


_CARGO_KEY = re.compile(r"""^\s*("?)([A-Za-z0-9_-]+)\1\s*=\s*(.+?)\s*$""")


def _cargo_entry(name: str, val: object) -> dict | None:
    """One Cargo.toml dependency: ``name = "1.0"`` or ``name = { version = "1", ... }``
    (``package = "real-name"`` renames it). A path, git or workspace dependency has no
    crates.io answer and is skipped."""
    if isinstance(val, str):
        val = {"version": val}
    if not isinstance(val, dict) or any(k in val for k in ("path", "git", "workspace")):
        return None
    real = val.get("package") if isinstance(val.get("package"), str) else name
    ver = val.get("version") if isinstance(val.get("version"), str) else ""
    return _dep("crates", real, ver) if _published("crates", real) else None


def _cargo_deps(text: str) -> list[dict]:
    """Cargo.toml [dependencies] (crates.io), or a workspace root's
    [workspace.dependencies] when the root has none. tomllib when available, else a
    line reader for the two common forms."""
    try:
        import tomllib  # type: ignore[import-not-found]
        data = tomllib.loads(text)
        deps = data.get("dependencies")
        if not deps:
            deps = (data.get("workspace") or {}).get("dependencies")
        items = list(deps.items()) if isinstance(deps, dict) else []
    except Exception:
        items = []
        for table in ("dependencies", "workspace.dependencies"):
            m = re.search(r"^\[" + re.escape(table) + r"\][ \t]*\n(.*?)(?=^\[|\Z)",
                          text, re.S | re.M)
            if not m:
                continue
            for line in m.group(1).splitlines():
                hit = _CARGO_KEY.match(line.split("#", 1)[0])
                if not hit:
                    continue
                raw = hit.group(3)
                if raw.startswith(("'", '"')):
                    items.append((hit.group(2), raw.strip("'\"")))
                elif raw.startswith("{"):
                    fields = dict(re.findall(r"""(\w+)\s*=\s*["']([^"']*)["']""", raw))
                    if re.search(r"\b(path|git|workspace)\s*=", raw):
                        fields["path"] = "x"
                    items.append((hit.group(2), fields))
            if items:
                break
    out = []
    for name, val in items:
        t = _cargo_entry(name, val) if isinstance(name, str) else None
        if t:
            out.append(t)
    return out


def _manifest_deps(folder: pathlib.Path) -> list[dict]:
    """Every direct dependency the manifests in one folder declare."""
    found: list[dict] = []
    pj = _read_json(folder / "package.json")
    if pj is not None:
        found += _npm_deps(pj)
    for fname, parse in (("requirements.txt", _requirements_deps),
                         ("pyproject.toml", _pyproject_deps),
                         ("Cargo.toml", _cargo_deps)):
        try:
            found += parse((folder / fname).read_text())
        except Exception:
            pass
    return found


# Folders never read for a sub-project's manifest: dependencies, builds, environments.
_SKIP_SUBDIRS = frozenset({"node_modules", "venv", "env", "target", "dist", "build",
                           "vendor", "site-packages", "__pycache__"})
SUBPROJECTS_CAP = 5  # sub-folders with a manifest read in a workspace root
SUBDIRS_SCAN_CAP = 60  # sub-folders looked at in one start


def _subproject_deps(cwd: pathlib.Path) -> list[dict]:
    """In a workspace root with nothing of its own to check (a monorepo folder, a
    folder of services), the manifests one level down: the first SUBPROJECTS_CAP
    sub-folders with one, by name. Never in the home folder, where the sub-folders
    are unrelated projects."""
    try:
        if cwd.resolve() == pathlib.Path.home().resolve():
            return []
        every = sorted(d for d in cwd.iterdir()
                       if d.is_dir() and not d.name.startswith(".")
                       and d.name not in _SKIP_SUBDIRS)
    except Exception:
        return []
    subdirs = every[:SUBDIRS_SCAN_CAP]
    found: list[dict] = []
    projects = 0
    skipped: list[str] = []
    for d in subdirs:
        deps = _manifest_deps(d)
        if deps:
            if projects >= SUBPROJECTS_CAP:
                skipped.append(d.name)
                continue
            found += deps
            projects += 1
    if projects:  # only a workspace root whose sub-projects are read at all
        _note_past_cap("sub-folders with a manifest", skipped,
                       "their dependencies were not checked")
        _note_past_cap("sub-folders", [d.name for d in every[SUBDIRS_SCAN_CAP:]],
                       "they were not looked at for a manifest")
    return found


def _dependency_targets() -> list[dict]:
    """Direct dependencies declared by the project in cwd, in manifest order (one level
    down in a workspace root with none of its own); [] when there is no manifest or
    the pass is off. Same package under two manifests → once."""
    if not _deps_enabled():
        return []
    cwd = _cwd()
    found = _manifest_deps(cwd) or _subproject_deps(cwd)
    seen: dict[str, dict] = {}
    for t in found:
        seen.setdefault(t["name"], t)
    return list(seen.values())


def _dep_needs_look(r: dict) -> bool:
    """A dependency whose answer is not "Safe to connect". Dependencies are already
    installed, so this is advice for the summary count, never a stop."""
    return _dval(r) in ("review", "do_not_connect")


def _dep_coord(t: dict) -> str:
    return f"{t['registry']}:{t['pkg']}" + (f"@{t['spec']}" if t.get("spec") else "")


def _dep_lines_and_graded(cache: dict, deps: list[dict], now: float, started: float
                          ) -> tuple[list[str], list[tuple[str, dict]], bool]:
    """Check up to DEPS_CAP not-yet-checked dependencies within the shared time budget.
    Returns (report lines for the newly checked ones, (name, verdict) for EVERY checked
    dependency of this manifest incl. cached ones, whether the API throttled us). A
    429 (also one from the servers before them) or a 5xx stops the pass for this session:
    burning the budget on refused requests helps nobody, and the rest are picked up next
    time."""
    lines: list[str] = []
    new = 0
    throttled = False
    queued = 0
    for t in deps:
        entry = cache.get(t["name"])
        if _is_cached(entry, t["id"], now):
            continue
        if _BUSY:
            throttled = True
            break
        if new >= DEPS_CAP or time.monotonic() - started > BUDGET:
            break
        new += 1
        refresh = _refresh_only(entry, t["id"], now)
        unscannable_reason = ""
        try:
            with _budget_ends(started + BUDGET):
                r: dict | None = _scan(t, stored=True)
        except _UnscannableError as e:
            r = None
            unscannable_reason = str(e) if not str(e).isdigit() else ""
            unscannable_reason = unscannable_reason.replace("Not scannable: ", "")[:120]
        except _QueuedError:
            # Not checked yet; the API queued it. Ask again in a few minutes, not next week.
            cache[t["name"]] = seal_marker({"id": t["id"], "retry_after": now + RETRY_QUEUED})
            queued += 1
            continue
        except urllib.error.HTTPError as e:
            if _says_busy(e):
                _note_busy(e)
            if e.code == 429 or e.code >= 500:
                throttled = True
                break
            continue
        except Exception:
            continue  # transient; next session
        if r is None and refresh and review_expired(entry, now):
            # Its AgentAvow review expired and the re-check got no answer: keep the
            # record, which now reads as the scan's own signed Do not connect, and try
            # again next session. Quiet, like any routine re-check.
            continue
        if r is None:
            cache[t["name"]] = seal_marker({"id": t["id"],
                                            "retry_after": now + RETRY_UNSCANNABLE,
                                            "reason": unscannable_reason})
            why = f" ({unscannable_reason})" if unscannable_reason else ""
            lines.append(f"➖ dependency '{t['pkg']}' ({_dep_coord(t)}): not scanned — "
                         f"AgentAvow couldn't check it{why}. Neither safe nor unsafe.")
            continue
        rec = _record(t, r, now)
        rec["spec"] = t.get("spec", "")
        cache[t["name"]] = rec
        if refresh and _dval(r) == _dval(entry):
            continue  # routine re-check, same answer: nothing to say
        was = f"updated answer (was: {_answer(entry)}): " if refresh else ""
        sandbox = f"; {r['sandbox']}" if r.get("sandbox") else ""
        # Already installed: the answer is advice, never a stop.
        lines.append(f"{_flag(r)} dependency '{t['pkg']}' ({_dep_coord(t)}): "
                     f"{was}{_answer(rec)}{sandbox}.")
    graded: list[tuple[str, dict]] = []
    unscannable = 0
    for t in deps:
        e = cache.get(t["name"])
        if isinstance(e, dict) and e.get("id") == t["id"] and "score" in e:
            # The summary counts the verified answer (an expired AgentAvow review reads
            # as the scan's own Do not connect), not the stored text.
            graded.append((t["pkg"], verified_view(e, now) or e))
        elif (isinstance(e, dict) and e.get("id") == t["id"] and "retry_after" in e
              and "reason" in e):
            unscannable += 1
    _UNSCANNABLE_COUNT[0] = unscannable
    if queued and not lines:
        lines.append(f"⏳ {queued} dependenc{'y' if queued == 1 else 'ies'} not checked yet: "
                     "AgentAvow has queued the scans; they are reported at a later session start.")
    return lines, graded, throttled, queued


_UNSCANNABLE_COUNT = [0]  # dependencies AgentAvow refused (set by _dep_lines_and_graded)


def _deps_clause(graded: list[tuple[str, dict]], total: int, throttled: bool = False,
                 queued: int = 0) -> str:
    """' Dependencies: checked 12 of 38 · 11 Safe to connect, 1 Review before you connect
    (needs attention: ...).'"""
    if not total:
        return ""
    paused = " (paused: rate limited; continues next session)" if throttled else ""
    if queued:
        paused += f" ({queued} queued for checking)"
    nos = _UNSCANNABLE_COUNT[0]
    if nos:
        paused += f" ({nos} could not be checked)"
    done = len(graded) + nos
    if not done:
        return f" Dependencies: 0 of {total} checked yet{paused}."
    of = f"{done} of {total}" if done < total else f"all {total}"
    out = f" Dependencies: checked {of} · " + _counts(graded)
    worst = _worst(graded)
    if worst:
        name, r = worst
        out += f" (needs attention: '{shown_name(name)}' {_headline(r)}{_why(r)})"
    return out + paused + "."


_RANK = {"do_not_connect": 0, "review": 1, "safe": 2}


def _session_watch_line(cache: dict, server_names: list[str], deps: list[dict],
                        now: float) -> str | None:
    """At most one watch line for a session start: the tool that needs attention most
    among the servers checked now, then the project's dependencies, skipping one already
    shown today (watch_line_once)."""
    records = [cache.get(n) for n in server_names] + [cache.get(t["name"]) for t in deps]
    risky = [r for r in records if isinstance(r, dict) and "score" in r
             and _dval(r) != "safe"]
    risky.sort(key=lambda r: (_RANK[_dval(r)], int(r.get("score") or 0)))
    for r in risky[:WATCH_TRIES]:
        line = watch_line_once(r, watch_source(), now)
        if line:
            return line
    return None


WATCH_TRIES = 8  # records looked at for one session start's watch line


def _counts(graded: list[tuple[str, dict]]) -> str:
    """'3 Safe to connect, 1 Review before you connect, 1 Do not connect': the three
    answers in full (Do not connect only when there is one)."""
    n = {k: 0 for k in _RANK}
    for _, r in graded:
        n[_dval(r)] += 1
    out = f"{n['safe']} Safe to connect, {n['review']} Review before you connect"
    return out + (f", {n['do_not_connect']} Do not connect" if n["do_not_connect"] else "")


def _worst(graded: list[tuple[str, dict]]) -> tuple[str, dict] | None:
    """The checked item that needs attention most (Do not connect first, then Review
    before you connect,
    lowest score breaking ties); None when every one is Safe to connect."""
    risky = [g for g in graded if _dval(g[1]) != "safe"]
    if not risky:
        return None
    return min(risky, key=lambda g: (_RANK[_dval(g[1])],
                                     int(g[1].get("score") or 0)))


def _previously_graded(cache: dict, targets: list[dict], deps: list[dict],
                       new_lines: list[str]) -> list[str]:
    """One compact line per server / dependency of THIS session already checked at an
    earlier start, so "show the pre-check" can always answer in full, not only for
    what changed today. Items reported in ``new_lines`` are skipped."""
    out: list[str] = []
    names = [shown_name(t["name"]) for t in targets]
    for t in targets:
        e = cache.get(t["name"])
        if not (isinstance(e, dict) and e.get("id") == t["id"]):
            continue
        shown = shown_name(t["name"])
        # Two names that show the same: list both rather than lose one.
        if names.count(shown) == 1 and any(f"MCP '{shown}'" in ln for ln in new_lines):
            continue
        if "score" in e:
            out.append(f"  {_flag(e)} MCP '{shown_name(t['name'])}': {_answer(e)}")
        elif e.get("reason"):
            out.append(f"  ➖ MCP '{shown_name(t['name'])}': not checked ({e['reason']})")
    for t in deps:
        e = cache.get(t["name"])
        if any(f"dependency '{t['pkg']}'" in ln for ln in new_lines):
            continue
        if isinstance(e, dict) and e.get("id") == t["id"] and "score" in e:
            out.append(f"  {_flag(e)} dependency '{t['pkg']}': {_answer(e)}")
        elif isinstance(e, dict) and e.get("id") == t["id"] and e.get("reason"):
            out.append(f"  ➖ dependency '{t['pkg']}': not checked ({e['reason']})")
    return out


_LEGEND = ("Legend: each line leads with one of three answers and its reason. ✅ Safe to "
           "connect. ⚠️ Review before you connect (a high finding, an advisory for this "
           "version, deprecation, or a score under 51). ⛔ Do not "
           "connect (a critical finding, a planted credential leaving the sandbox, or a "
           "known-malicious package): AgentAvow asks before you install it, and stops "
           "calls to a server that's already connected. '· Certified' marks a tool that "
           "passed the full Certified gate. ➖ not checked, with the reason. ⏳ still being "
           "checked: no answer yet, asked again next session; its tools run without an "
           "answer until then. Dependencies are already "
           "installed: their answer is advice, never a stop. Do not interpret the raw cache "
           "file; this list is the pre-check.")


def _quiet_context(cache: dict, targets: list[dict], deps: list[dict],
                   not_read: list[str] | None = None, message: str = "") -> None:
    """Nothing new since the last start: say nothing to the person (no systemMessage),
    but give Claude the full checked list so "show the AgentAvow pre-check" answers from
    the same rules as the summary instead of guessing from the cache file. ``not_read``:
    what a cap left unread this start, named at the end of that list. ``message``: a
    line for the person (a server that still reads Do not connect), shown as the
    systemMessage; Claude's context is the same either way."""
    try:
        earlier = _previously_graded(cache, targets, deps, []) + list(not_read or [])
    except Exception:
        return
    if not earlier:
        return
    earlier, message = [one_line(ln) for ln in earlier], one_line(message)
    context = (
        "AgentAvow pre-check: nothing new since the last session start. Do NOT mention "
        "AgentAvow unless the user asks about it. If they ask for the pre-check, this is the "
        "complete current list:\n" + "\n".join(earlier) + "\n" + _LEGEND
        + " Full reports: https://agentavow.com/check")
    out: dict = {"hookSpecificOutput": {"hookEventName": "SessionStart",
                                        "additionalContext": context}}
    if message:
        out = {"systemMessage": message, **out}
    print(json.dumps(out))


def _servers_elsewhere(here: list[dict]) -> int:
    """How many scannable servers are configured for OTHER projects on this machine
    (not in this session's list). Reported as a count only; they are checked when
    those projects are opened. 0 on any error, and 0 in Codex and Gemini CLI (their
    config has no per-project server lists of other folders)."""
    if _in_codex() or _in_gemini():
        return 0
    try:
        data = _read_json(_home() / ".claude.json")
        if not isinstance(data, dict) or not isinstance(data.get("projects"), dict):
            return 0
        skip = _cwd_keys()
        have = {t["id"] for t in here}
        elsewhere: dict[str, dict] = {}
        for key, proj in data["projects"].items():
            if key in skip or not isinstance(proj, dict):
                continue
            _take(proj.get("mcpServers"), elsewhere)
        return len({t["id"] for t in elsewhere.values()} - have)
    except Exception:
        return 0


def _advisory_applies(a: object) -> bool:
    """Does a raw advisory entry apply to the installed version? An explicit flag wins
    (the API's raw shape sends ``affects_scanned_version``); otherwise only an advisory
    with no fix counts. A fixed one with no version match is history, not evidence
    against this version."""
    if not isinstance(a, dict):
        return False
    for key in ("affects_scanned_version", "affects_current_version", "current_version_affected"):
        if key in a:
            return bool(a[key])
    return not (a.get("fixed_in") or a.get("fixed") or a.get("fixed_version"))


def _sev(i: dict) -> str:
    return str(i.get("severity") or "").lower()


# The whole word "known-malicious" at the very start of a finding name: not "malicious"
# anywhere in it, and not a longer word that begins the same way ("known-maliciously").
_KNOWN_MALICIOUS_NAME = re.compile(r"known-malicious(?![a-z0-9_])", re.IGNORECASE)


def _is_malicious_item(i: dict) -> bool:
    """A known-malicious package finding (``Known-malicious package: x@1 (MAL-…)``),
    as src/scanner/verdict.py reads it. Matched as a whole word at the name's start:
    other names carry file paths and prose, and a file, folder or word that only
    contains ``malicious`` (a scanner's own test sample, "non-malicious") is not a
    malicious dependency."""
    return (i.get("kind") != "capability"
            and _KNOWN_MALICIOUS_NAME.match(str(i.get("name") or "").strip()) is not None)


def _blocking_item(i: dict) -> bool:
    """Item-level mirror of the scanner's blocking rule (src/scanner/verdict.py)."""
    if _is_malicious_item(i):
        return True
    if i.get("kind") == "capability" or i.get("installed") is False:
        return False
    if i.get("category") == "install_hook":
        return True
    if i.get("category") in ("dependency", "known_vulnerability"):
        return False
    return i.get("shipped") is not False


def _decision(data: dict, advisories: int, incident: bool) -> tuple[str, str, bool]:
    """(decision, reason, final): the API's own ``decision`` when the response carries
    one; else the same rule over what this response has (src/scanner/verdict.decide):
    do_not_connect on a critical finding, a planted credential leaving the sandbox,
    a critical sandbox finding or a malicious package; review on a high finding, an
    advisory for this version, deprecation, or a score under 51; safe otherwise,
    including little code with nothing found (the reason says so). Adoption is never
    an input. A repo that holds agent skills also carries ``effective_decision``
    (see effective_answer), which can only make the API's answer stricter."""
    dec = data.get("decision")
    if dec in DECISION_PHRASES:
        dec, why = effective_answer(dec, str(data.get("decision_reason") or ""), data)
        return dec, why, data.get("decision_final") is not False
    score = int(data.get("trust_score") or 0)
    f = data.get("findings") if isinstance(data.get("findings"), dict) else {}
    items = [i for i in (f.get("items") or []) if isinstance(i, dict)]
    b = data.get("behavioral") if isinstance(data.get("behavioral"), dict) else {}
    pending = bool(b.get("pending"))
    live = bool(b.get("ran")) and not pending and b.get("plan") != "live-probe" \
        and b.get("advisory") is not True
    b_items = [x for x in (b.get("findings") or []) if isinstance(x, dict)] if live else []
    suffix = "; sandbox still running" if pending else ""

    def out(d: str, why: str) -> tuple[str, str, bool]:
        return d, why + suffix, not pending

    def count(sev: str) -> int:
        n = f.get(sev)
        if isinstance(n, int) and not isinstance(n, bool):
            return n
        return sum(1 for i in items if _sev(i) == sev and _blocking_item(i))

    if live and (b.get("canary_exfil") or any(
            x.get("rule") == "credential_canary_exfiltrated" for x in b_items)):
        return out("do_not_connect", "a planted credential left the sandbox")
    if incident or any(_is_malicious_item(i) for i in items):
        return out("do_not_connect", "a known-malicious package or dependency")
    if count("critical"):
        return out("do_not_connect", f"{count('critical')} critical finding(s)")
    if any(_sev(x) == "critical" for x in b_items):
        return out("do_not_connect", "the sandbox caught a critical behavior")
    if count("high") or any(_sev(x) == "high" for x in b_items):
        return out("review", "a high finding")
    if advisories:
        return out("review", "a published advisory affects this version")
    if data.get("deprecation"):
        return out("review", "the maintainer has deprecated this package")
    if score < 51:
        return out("review", f"trust score {score}/100 is under 51")
    # A remote MCP server whose tool list could not be read, or was read only in part,
    # reads Review before you connect: the tool definitions are what AgentAvow exists to
    # read (Kenne, 10-20).
    gaps = data.get("coverage_gaps") if isinstance(data.get("coverage_gaps"), dict) else {}
    if gaps.get("tool_list_unread") is True:
        return out("review", "the server's tool list could not be read")
    if gaps.get("tool_list_paged") is True:
        return out("review", "only part of the server's tool list could be read")
    files = (data.get("metadata") or {}).get("files_scanned")
    found = any(_sev(i) in ("critical", "high", "medium") and i.get("kind") != "capability"
                for i in items)
    # Thin coverage: 0-7 files read with nothing found (0 = the package held no code,
    # e.g. a metapackage whose code ships in a dependency). Missing files_scanned = unknown.
    if isinstance(files, int) and not isinstance(files, bool) and 0 <= files < 8 \
            and not found:
        remote_mcp = any(isinstance(data.get(k), dict) and data[k].get("surface") == "mcp"
                         for k in ("coverage", "surface_detail"))
        if remote_mcp:
            return out("safe", "tool definitions clean; server code not inspected")
        return out("safe", "nothing found; little code to inspect" if files
                   else "nothing found; no code to inspect")
    return out("safe", "no critical or high findings")


def _legacy_decision(r: dict) -> tuple[str, str]:
    """(decision, reason) for a cache record written before 0.1.20, which stored the
    old verdict, its machine ``reason``, the counts and the score but no decision.
    The same rule as decide() over what the record kept: a critical finding → do not
    connect; a high finding, an advisory, deprecation or a score under 51 → review;
    nothing found → safe, thin coverage included (it says so)."""
    score = int(r.get("score") or 0)
    critical = int(r.get("critical") or 0)
    blocking = int(r.get("blocking") or 0)
    if r.get("incident"):
        return "do_not_connect", "a known-malicious package or dependency"
    if critical:
        return "do_not_connect", f"{critical} critical finding(s)"
    if blocking:
        return "review", f"{blocking} high finding(s)"
    if int(r.get("advisories") or 0):
        return "review", "a published advisory affects this version"
    if r.get("deprecated"):
        return "review", "the maintainer has deprecated this package"
    if score < 51:
        return "review", f"trust score {score}/100 is under 51"
    if r.get("reason") == "thin_coverage":
        return "safe", "nothing found; little code to inspect"
    return "safe", "nothing found" + (" (low signals only)" if r.get("reason") == "low_signals"
                                      else "")


def _dval(r: dict) -> str:
    """The decision value of a verdict / cache record (a pre-0.1.20 record is
    decided from what it stored, see _legacy_decision)."""
    d = r.get("decision")
    if d in DECISION_PHRASES:
        return d
    return _legacy_decision(r)[0]


def _headline(r: dict) -> str:
    """'Safe to connect · Certified': the answer, with the mark when earned."""
    dval = _dval(r)
    # The mark only ever sits beside Safe to connect.
    return DECISION_PHRASES[dval] + (" · Certified" if r.get("certified") and dval == "safe"
                                     else "")


def _why(r: dict) -> str:
    """' · <the one reason>' for a line; every line, full or compact, carries it."""
    if r.get("decision") in DECISION_PHRASES:
        why = str(r.get("decision_reason") or "")
    else:
        why = _legacy_decision(r)[1]
    why = plain_text(why)
    return f" · {why}" if why else ""


def _compact_count(n: int) -> str:
    """609815 -> '609.8k', as the hosted connector writes counts."""
    for div, suf in ((1_000_000_000, "B"), (1_000_000, "M"), (1_000, "k")):
        if n >= div:
            return f"{n / div:.1f}".rstrip("0").rstrip(".") + suf
    return str(n)


# Too few usage signals behind the adoption score: the note every AgentAvow surface
# shows beside the number (src/adoption_display.py THIN_DATA_NOTE, kept equal by a test).
ADOPTION_THIN_NOTE = "not enough usage data yet"


def _adoption_count(a: dict) -> str:
    """' (609.8k downloads/wk)' from an adoption record's real count, or ""."""
    count, unit = a.get("count"), a.get("unit")
    if (isinstance(count, int) and not isinstance(count, bool) and count > 0
            and isinstance(unit, str) and _ADOPTION_UNIT.fullmatch(unit)):
        return f" ({_compact_count(count)} {unit})"
    return ""


def adoption_text(r: object) -> str:
    """The adoption score beside the trust score (the two always travel together):
    'adoption 44/100 (609.8k downloads/wk)' with the real count behind it when there is
    one (since 0.1.69), 'adoption 59/100' without; 'adoption 41/100 (29 stars), not
    enough usage data yet' when too few usage signals back that score (since 0.1.77,
    the same note as every AgentAvow surface); 'adoption: new' only when AgentAvow
    has no public count for it yet; 'adoption n/a (hosted server)' for a remote MCP
    server, which has no downloads or stars to count. "" when it is not known (AgentAvow
    did not answer, or an answer cached before 0.1.66). Never an input to the answer."""
    if not isinstance(r, dict):
        return ""
    a = r.get("adoption")
    if isinstance(a, dict):
        if a.get("hosted"):
            return "adoption n/a (hosted server)"
        score = a.get("score")
        if isinstance(score, int) and not isinstance(score, bool) and 0 <= score <= 100:
            thin = f", {ADOPTION_THIN_NOTE}" if a.get("thin") is True else ""
            return f"adoption {score}/100{_adoption_count(a)}{thin}"
        return "adoption: new"
    if r.get("kind") == "mcp":
        return "adoption n/a (hosted server)"
    return ""


def _answer(r: dict) -> str:
    """'Review before you connect · one high finding: … · AgentAvow 85/100 · adoption
    59/100'. When the answer is a skill's (the effective answer), the score is labelled
    as the repository's own: '… · its own score is 90/100'."""
    adopt = adoption_text(r)
    adopt = f" · {adopt}" if adopt else ""
    if r.get("decision_from_skills"):
        return f"{_headline(r)}{_why(r)} · its own score is {r.get('score')}/100{adopt}"
    return f"{_headline(r)}{_why(r)} · AgentAvow {r.get('score')}/100{adopt}"


def _flag(r: dict) -> str:
    return _DECISION_FLAG[_dval(r)]


def _verdict(data: dict) -> dict:
    """The parts of a scan response the hook reports and the gate acts on."""
    score = int(data.get("trust_score") or 0)
    items = (data.get("findings") or {}).get("items") or []
    blocking = sum(1 for i in items if i.get("severity") in ("critical", "high"))
    critical = sum(1 for i in items if i.get("severity") == "critical")
    # Advisories for the installed version. ``advisories_affecting_version`` (MCP shape)
    # is already filtered: count it all. The raw ``advisories`` list is the package's
    # HISTORY (fastapi: a CSRF fixed in 0.65.2, current 0.142.2), so an entry counts
    # only if it says it affects the current version, or has no fix at all.
    adv = data.get("advisories_affecting_version")
    if isinstance(adv, list):
        advisories = len(adv)
    else:
        raw = data.get("advisories") if isinstance(data.get("advisories"), list) else []
        advisories = sum(1 for a in raw if _advisory_applies(a))
    # A past incident (chalk, Sep 2025) only matters if the installed version is affected.
    ih = data.get("incident_history") if isinstance(data.get("incident_history"), dict) else {}
    incident = bool(data.get("incident")) or bool(ih.get("current_version_affected"))
    digests = data.get("tool_digests")
    decision, decision_reason, decision_final = _decision(data, advisories, incident)
    return {
        "stale": bool(data.get("stale")),
        "score": score,
        # The three-phrase answer every line leads with; the gate denies on do_not_connect.
        "decision": decision,
        "decision_reason": decision_reason,
        "decision_final": decision_final,
        # The API's unsigned, tighten-only answer for a repo with agent skills (the worse
        # of the repo's and its skills'). Kept so a signed decision read back later is
        # tightened the same way (effective_answer); None when absent or unknown.
        "effective_decision": (data.get("effective_decision")
                               if data.get("effective_decision") in _DECISIONS else None),
        "effective_reason": (data["effective_reason"]
                             if isinstance(data.get("effective_reason"), str) else ""),
        # The effective answer set the decision (it was stricter than the API's own):
        # the score is then the repository's, not the skill's (see _answer).
        "decision_from_skills": (data.get("decision") in DECISION_PHRASES
                                 and decision != data.get("decision")),
        # The API's machine-readable class of a Review before you connect that rests on
        # coverage, not a finding: "thin_coverage" (too little code to check), else "".
        # The install check shows that Review before you connect as a quiet note.
        # Unsigned: it only ever changes wording, and only beside a (signed) Review before
        # you connect.
        "review_kind": (str(data.get("review_kind") or "") if decision == "review" else ""),
        # The Certified MARK (the API's display rule: Safe to connect, final, score >= 81,
        # not thin), never the raw provenance gate; a response without it shows no mark.
        "certified": data.get("certified_mark") is True,
        # Legacy two-way field for older cache readers; follows the answer.
        "verdict": "safe" if decision == "safe" else "needs review",
        "reason": str(data.get("verdict_reason") or ""),
        "blocking": blocking,
        # Advisories on CISA's Known Exploited Vulnerabilities list that affect the
        # scanned version (the API marks them ``kev``). The install check warns before an
        # exposed Vite dev server of such a version runs (#687). Unsigned: wording only.
        "kev": [str(a.get("id") or "") for a in (ih.get("advisories") or [])
                if isinstance(a, dict) and a.get("kev")
                and a.get("affects_scanned_version")][:3],
        "critical": critical,
        "advisories": advisories,
        "incident": incident,
        "tier": str(data.get("trust_tier") or ""),
        "grade": str(data.get("grade") or ""),
        "tool_digests": digests if isinstance(digests, dict) else {},
        "tool_manifest_digest": data.get("tool_manifest_digest") or None,
        **_skills_summary(data),
        "sandbox": _sandbox_summary(data.get("behavioral")),
        "deprecated": bool(data.get("deprecation")),
        # What the scan could not read (``coverage_gaps`` kinds: oversized_files,
        # package_skipped, fetch_failed, tool_list_unread …), so a Safe to connect that left
        # part of the target unread can say so at install time.
        "gaps": sorted(k for k, v in (data.get("coverage_gaps") or {}).items()
                       if v and k not in _GAP_METADATA)
        if isinstance(data.get("coverage_gaps"), dict) else [],
        # The scan service's signed attestation, kept as served. The gate and the next
        # session start trust a stored answer only when this verifies (``signed_scan``).
        "jws": data.get("jws") if isinstance(data.get("jws"), str) else None,
        # An answer set by an AgentAvow review: its own signed statement, used only
        # while it names exactly the signed scan's answer (``signed_review``).
        "review_jws": _review_jws(data),
    }


def _review_jws(data: dict) -> str | None:
    block = data.get("answer_override")
    jws = block.get("jws") if isinstance(block, dict) else None
    return jws if isinstance(jws, str) else None


def _with_signed_decision(verdict: dict, target: dict) -> dict:
    """A fresh answer whose attestation verifies for this target answers with the
    signed decision (or the signed AgentAvow review of it). One that does not verify is
    reported as served; it is stored without a usable signature, so the gate treats it
    as not yet checked and the next session start checks it again."""
    record = {"id": target.get("id"), "jws": verdict.get("jws"),
              "review_jws": verdict.get("review_jws")}
    scan = signed_scan(record)
    if scan is None:
        return verdict
    signed, signed_reason = reviewed_answer(record, scan)
    decision, reason = effective_answer(signed, signed_reason, verdict)
    out = dict(verdict, decision=decision, decision_final=bool(scan.get("decisionFinal")),
               verdict="safe" if decision == "safe" else "needs review",
               decision_from_skills=decision != signed)
    if decision != verdict.get("decision"):
        out["decision_reason"] = reason
        out["review_kind"] = ""  # the served class described another answer
    return out


# A path is named only when every folder and file name in it is plain, as is_plain_path in
# AgentAvow's src/scanner/shown_name.py says it: a file's name can hold anything.
_PLAIN_PART = re.compile(r"(?!.*\]\()[A-Za-z0-9._@()+$\[\]-]*[A-Za-z0-9][A-Za-z0-9._@()+$\[\]-]*")
_TOP_FINDING = re.compile(r"(.+?) \((critical|high|medium), (?:skill:)?(.*)\)", re.S)


def _top_finding(line: str) -> str:
    """'<finding> (<severity>, skill:<name>/<path>)', its path only when it is plain. ""
    for anything else (a line kept by an older version may be cut)."""
    m = _TOP_FINDING.fullmatch(line)
    if m is None or not m[1].isprintable():
        return ""
    parts = [p for p in m[3].split("/") if p not in ("", ".", "..")]
    if len(line) <= 200 and parts and all(
            len(p) <= 64 and _PLAIN_PART.fullmatch(p) for p in parts):
        return line
    return f"{m[1][:150]} ({m[2]}, a file in one of its skills)"


def _skills_summary(data: dict) -> dict:
    """What the scan says about the skills a live MCP server ships (MCP Skills
    extension): how many (``skill_count``, None when the scan did not report skills),
    how many findings sit in them (medium and above, located at ``skill:<name>/<path>``),
    the top one, and the signed ``skill_manifest_digest`` (scan.skillManifestDigest)
    the gate compares the served skills against before one loads."""
    art = data.get("surface_detail") or data.get("artifact_scan") or {}
    count = art.get("skill_count") if isinstance(art, dict) else None
    count = count if isinstance(count, int) and not isinstance(count, bool) else None
    items = (data.get("findings") or {}).get("items") or []
    found = [i for i in items if isinstance(i, dict)
             and str(i.get("file_path") or "").startswith("skill:")
             and i.get("severity") in ("critical", "high", "medium")]
    top = ""
    if found:
        f = min(found, key=lambda i: _SEV.get(str(i.get("severity")), 4))
        top = _top_finding(f"{f.get('name') or 'a finding'} ({f.get('severity')}, "
                           f"{f.get('file_path')})")
    digest = data.get("skill_manifest_digest")
    return {
        "skill_count": count,
        "skill_findings": len(found),
        "skill_top_finding": top[:200],
        "skill_manifest_digest": digest if isinstance(digest, str) and digest else None,
        "skills_state": _skills_state(data),
    }


def _skills_state(data: dict) -> str | None:
    """What a live MCP scan says about the server's skills, for drift: its signed
    scan.skillManifestDigest; "none" when the scan read the server and it ships no
    skills; None when the scan could not read the skill list (nothing to compare).
    The gate reads AgentAvow's current scan through this same function."""
    digest = data.get("skill_manifest_digest")
    if isinstance(digest, str) and digest.startswith("sha256:"):
        return digest
    gaps = data.get("coverage_gaps") if isinstance(data.get("coverage_gaps"), dict) else {}
    if gaps.get("skill_list_unread") or gaps.get("tool_list_unread"):
        return None
    return "none"


def _skills_clause(r: dict) -> str:
    """'; ships 2 skills, 1 finding in them: <top>' for a server line. Empty when the
    server ships no skills, or when its answer is Safe to connect and its skills have no
    finding: a Safe to connect server's line stays as it was."""
    n = r.get("skill_count")
    if not isinstance(n, int) or n <= 0:
        return ""
    k = r.get("skill_findings") if isinstance(r.get("skill_findings"), int) else 0
    if not k and _dval(r) == "safe":
        return ""
    clause = f"; ships {n} skill{'' if n == 1 else 's'}"
    if k:
        top = _top_finding(str(r.get("skill_top_finding") or ""))  # (kept lines may be older)
        clause += (f", {k} finding{'' if k == 1 else 's'} in them"
                   + (f": {plain_text(top)}" if top else ""))
    return clause


# Keys in ``coverage_gaps`` that describe a gap rather than being one (the file cap that
# applied, how many tool-list pages were read, why image layers went unread). Gap kinds
# themselves are counts, booleans or a "failed" string, so they are kept by truthiness.
_GAP_METADATA = frozenset({"file_cap", "pages_read", "image_layers_reason"})


# Package-registry hosts an install always reaches; left out of the one-line network
# clause so it names the hosts the tool itself contacted.
_REGISTRY_HOSTS = frozenset({
    "registry.npmjs.org", "registry.yarnpkg.com", "pypi.org", "files.pythonhosted.org",
    "github.com", "codeload.github.com", "objects.githubusercontent.com",
    "registry-1.docker.io", "auth.docker.io", "production.cloudflare.docker.com",
})
# A behavioral rule in a few words, for "sandbox: CAUGHT <...>".
_RULE_SHORT = {
    "credential_canary_exfiltrated": "a planted credential leaving the sandbox",
    "ssrf_internal_fetch": "following a caller-supplied URL to an internal address",
    "behavioral_undeclared_egress": "undeclared network egress",
    "annotation_readonly_violated": "a read-only tool writing files",
    "annotation_open_world_violated": "closed-world tools reaching the network",
    "canary_echoed_in_result": "a secret echoed in tool output",
    "tool_call_crashed_server": "a tool call crashing the server",
}
_START_SHORT = {
    "needs_credentials": "needs credentials", "missing_binary": "missing a program",
    "no_entrypoint": "no entry point", "resource_limit": "hit the resource limit",
    "install_failed": "install failed", "timeout": "timed out", "crashed": "crashed on start",
}
_SEV = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def _needs_what(detail: str) -> str:
    low = (detail or "").lower()
    if any(k in low for k in ("database url", "connection string", "dsn", "postgres")):
        return "needs a database URL"
    if "url" in low:
        return "needs a URL argument"
    if "path" in low or "directory" in low:
        return "needs a path argument"
    return "needs a startup argument"


def _hosts(hosts: list, limit: int = 2) -> str:
    return ", ".join(hosts[:limit]) + (f" +{len(hosts) - limit}" if len(hosts) > limit else "")


def _sandbox_summary(b: object) -> str:
    """One clause about the behavioral sandbox run AgentAvow did on the package (it runs
    automatically on the first scan and is cached for a day): what it caught, what it
    called and where it connected, why the server did not start, or that it is still
    running. Empty when there is nothing to say. Read-only; no extra request."""
    if not isinstance(b, dict):
        return ""
    if b.get("pending") and b.get("state") == "queued":
        pos = b.get("queue_position")
        return "sandbox: waiting for a free slot" + (
            f" (position {pos} in the queue)" if isinstance(pos, int) else "")
    if b.get("pending"):
        return "sandbox: running now, results in about a minute"
    if not b.get("ran") and b.get("state") == "unavailable":
        return "sandbox: unavailable, static analysis only"
    if not b.get("ran"):
        # A run that did not happen is not a clean run: say so (as the MCP output does).
        why = " ".join(str(b.get("reason") or b.get("error") or "").split())[:120]
        return f"sandbox: did not run{f' ({why})' if why else ''}, static analysis only"
    findings = [f for f in (b.get("findings") or []) if isinstance(f, dict)]
    if b.get("canary_exfil") and not any(
            f.get("rule") == "credential_canary_exfiltrated" for f in findings):
        findings.append({"rule": "credential_canary_exfiltrated", "severity": "critical"})
    if findings:
        findings.sort(key=lambda f: (f.get("rule") != "credential_canary_exfiltrated",
                                     _SEV.get(str(f.get("severity")), 4)))
        top = findings[0]
        what = _RULE_SHORT.get(str(top.get("rule") or ""),
                               str(top.get("name") or top.get("rule") or "a behavior"))
        sev = str(top.get("severity") or "")
        more = f" +{len(findings) - 1} more" if len(findings) > 1 else ""
        return f"sandbox: CAUGHT {what}" + (f" ({sev})" if sev else "") + more
    ex = b.get("exercise") if isinstance(b.get("exercise"), dict) else None
    hosts = sorted({str(h) for h in (b.get("egress_hosts") or []) if h} - _REGISTRY_HOSTS)
    net = f"network only {_hosts(hosts)}" if hosts else "no network beyond the registry"
    # A run stopped by its time limit is partial; never let it read as a full run.
    partial = bool(b.get("timed_out") or (ex or {}).get("timed_out"))
    if ex and ex.get("launch_ok"):
        called = len({c.get("tool") for c in (ex.get("calls") or [])
                      if isinstance(c, dict) and c.get("tool")})
        return ("sandbox: " + ("ran partly (hit its time limit), " if partial else "")
                + f"called {called} tool{'' if called == 1 else 's'}, {net}")
    plan = str(b.get("plan") or "")
    if ex is not None or plan.endswith("-mcp"):
        gs = b.get("grade_summary") if isinstance(b.get("grade_summary"), dict) else {}
        reason = str(gs.get("start_reason") or "")
        if reason == "needs_arguments":
            why = _needs_what(str(gs.get("start_reason_detail") or ""))
        else:
            why = _START_SHORT.get(reason, "")
        return "sandbox: not started" + (f" ({why})" if why else "")
    if partial:
        return f"sandbox: ran partly (hit its time limit), {net}"
    return f"sandbox: installed, {net}"


# Cached answers go stale: the API's scoring improves (the 2026-10-08 precision pass moved
# fastapi from 40 to 88) and packages publish new versions under an unchanged pin. A
# cached answer is re-checked when it is older than GRADE_MAX_AGE or was written under an
# older GRADE_EPOCH (bump the epoch whenever server-side scoring changes materially).
# A re-check whose decision (Safe to connect / Review before you connect / Do not
# connect) is unchanged is silent;
# a changed decision is reported, naming the old answer.
GRADE_EPOCH = "2026-10-28"
GRADE_MAX_AGE = 7 * 24 * 3600


def _stale(entry: dict, now: float) -> bool:
    """Due for a re-check: written under another epoch, older than GRADE_MAX_AGE, or
    not a verified answer at all. The age is the attestation's signed ``issuedAt``, not
    the local ``approved_at``, so it cannot be moved forward by editing the file. A
    record without a signature (written by 0.1.48 or earlier), with one that does not
    verify, or signed for another target is checked again."""
    if entry.get("epoch") != GRADE_EPOCH:
        return True
    view = verified_view(entry, now)
    if view is None:
        return True
    return now - view["signed_at"] > GRADE_MAX_AGE


def _refresh_only(entry: object, target_id: str, now: float) -> bool:
    """A checked record for this exact target that is due only because it is old, or
    because its AgentAvow review statement expired (not because its definitions
    drifted): re-check it quietly."""
    return (isinstance(entry, dict) and entry.get("id") == target_id
            and "approved_at" in entry and not _drifted(entry)
            and (_stale(entry, now) or review_expired(entry, now)))


def _record(target: dict, result: dict, now: float) -> dict:
    """The cache entry for a checked server: the target's identity (name is the key,
    id is the sanitized URL or package coordinate), the verdict, the signed per-tool
    digests, the report link, and when it was approved. The gate reads this."""
    # A ``stale`` answer (the API's 7-day copy, served while it refreshes) is shown but
    # not stamped with the current epoch, so the next session start checks again.
    rec = {"id": target["id"], "kind": target["kind"], "approved_at": now,
           "epoch": "stale-copy" if result.get("stale") else GRADE_EPOCH}
    if target["kind"] == "mcp":
        rec["url"] = target["url"]
        rec["report_url"] = (
            f"{WEB}/check/mcp?endpoint={urllib.parse.quote(target['url'], safe='')}")
    else:
        rec["registry"] = target["registry"]
        rec["pkg"] = target["pkg"]
        rec["report_url"] = _package_report_url(target)
        if target.get("version"):
            rec["version"] = target["version"]
        result = dict(result, tool_digests={}, tool_manifest_digest=None,  # not live-served
                      skill_manifest_digest=None, skills_state=None)
    rec.update(result)
    return rec


def _package_report_url(target: dict) -> str:
    """The package's report page; a pinned release's page when one is pinned."""
    url = f"{WEB}/check/pkg/{target['registry']}/{target['pkg']}"
    if target.get("version"):
        url += "?version=" + urllib.parse.quote(str(target["version"]), safe="")
    return url


def _drifted(entry: dict) -> bool:
    """True when the gate saw this server serve tool definitions that differ from
    the ones its answer signed, or skills whose signed manifest digest differs. Tools
    the gate could not hash are left out."""
    if _skills_drifted(entry):
        return True
    seen = entry.get("last_seen")
    approved = entry.get("tool_digests")
    if not isinstance(seen, dict) or not isinstance(approved, dict) or not approved:
        return False
    live = seen.get("tool_digests")
    if not isinstance(live, dict) or not live:
        return False
    skip = set(seen.get("unhashable") or [])
    return {k: v for k, v in approved.items() if k not in skip} != {
        k: v for k, v in live.items() if k not in skip}


def _skills_drifted(entry: dict) -> bool:
    """True when the gate found this server's skills changed since its last check (a skill
    called from a server checked with none, or AgentAvow's current signed skill manifest
    digest differing from the one on file)."""
    return entry.get("skills_drift_seen") is True


def _install_source() -> str:
    # Installed as a plugin, this file sits at <plugin>/scripts/ beside .claude-plugin/
    # (or, in the Gemini CLI extension, beside gemini-extension.json).
    plugin_root = pathlib.Path(__file__).resolve().parent.parent
    if (plugin_root / ".claude-plugin").is_dir():
        return "plugin"
    return "plugin" if (plugin_root / "gemini-extension.json").is_file() else "manual"


# Which hook is calling, for AgentAvow's usage counts only. The install-time hook
# (agentavow_pre_install.py) reuses this module's scan code and sets this to
# "agentavow-preinstall" so install-time checks can be counted apart from session-start
# checks. Nothing else about the request changes.
UA_PRODUCT = "agentavow-precheck"


def _user_agent() -> str:
    # In Codex: "(plugin; codex)", so AgentAvow can count Codex installs apart (Grok
    # Build: "; grok", Gemini CLI: "; gemini").
    host = ("; codex" if _in_codex() else "; grok" if _in_grok()
            else "; gemini" if _in_gemini() else "")
    return f"{UA_PRODUCT}/{__version__} ({_install_source()}{host})"


# A random install ID, made once per machine, so AgentAvow can count how many installs
# keep using the plugin (an IP address changes and is shared, so it undercounts) and how
# often checks fail per install. It is a UUIDv4 from the standard library: nothing about
# the person, the machine or its files goes into it. It rides only on this hook's own
# requests to agentavow.com (never to an MCP server) as one header.
# AGENTAVOW_ANON_ID=off: no file is made and no header is sent. The ID itself is never
# printed; a one-time first-run line says what it is and how to turn it off
# (_with_install_id_notice). Any error means no header.
INSTALL_ID_NAME = "install_id"  # beside scanned.json in ~/.cache/agentavow
INSTALL_ID_ENV = "AGENTAVOW_ANON_ID"
INSTALL_ID_HEADER = "X-AgentAvow-Install"
_UUID4 = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
_install_id_memo: list[str | None] = []  # one lookup per run


def _install_id_off() -> bool:
    return os.environ.get(INSTALL_ID_ENV, "").strip().lower() in ("off", "0", "false", "no")


def _install_id_file() -> pathlib.Path:
    return CACHE.with_name(INSTALL_ID_NAME)


def _read_install_id() -> str | None:
    try:
        text = _install_id_file().read_text(encoding="ascii").strip().lower()
    except Exception:
        return None
    return text if _UUID4.fullmatch(text) else None


def _install_id() -> str | None:
    """This machine's install ID, made on first use (0600, written to a temp file and
    hard-linked into place, so two hooks starting at once agree on one ID and a reader
    never sees half a file). None when switched off or anything fails."""
    if _install_id_off():
        return None
    if _install_id_memo:
        return _install_id_memo[0]
    value = None
    path = _install_id_file()
    try:
        if path.exists():
            value = _read_install_id()  # unreadable or garbled: send nothing, keep the file
        else:
            import uuid

            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            try:
                with os.fdopen(fd, "w", encoding="ascii") as fh:
                    fh.write(str(uuid.uuid4()) + "\n")
                try:
                    os.link(tmp, path)  # fails if another hook got there first
                except FileExistsError:
                    pass
            finally:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
            value = _read_install_id()
    except Exception:
        value = None
    _install_id_memo.append(value)
    return value


def _headers() -> dict:
    headers = {"User-Agent": _user_agent()}
    iid = _install_id()
    if iid:
        headers[INSTALL_ID_HEADER] = iid
    return headers


# Once a UTC day, one small "active" request so AgentAvow can count the machines the
# plugin protects. Most session starts answer from the cache and send nothing, so the
# scan requests alone miss most protected machines. It carries the install ID (as the
# header above), the plugin version and the app type, and nothing else: no tool, server,
# path or repo name. Same opt-out as the install ID (AGENTAVOW_ANON_ID=off): no ID, no
# request. The day is written to the hook state before sending, so it never goes twice
# in a day; a failure is not retried until the next day. Silent, 2 s at most, and it
# runs beside the pre-check, so it never holds the session up.
ACTIVE_URL = "https://agentavow.com/api/v1/public/plugin/active"
ACTIVE_UA = "agentavow-active"  # its own User-Agent: never counted as a scan or a check
ACTIVE_TIMEOUT = 2  # seconds
ACTIVE_DAY_KEY = "active_day"  # meta: the UTC day the active request was last sent
APP_TYPES = ("desktop", "cli", "sdk", "cloud", "other")


def _app_type() -> str:
    """CLAUDE_CODE_ENTRYPOINT reduced to one of APP_TYPES, the same grouping AgentAvow
    applies to Claude Code's own User-Agent (scripts/ops/anthropic_traffic_snapshot.py)."""
    ep = os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").strip().lower()
    if ep.startswith("remote"):
        return "cloud"
    if ep in ("claude-desktop", "local-agent") or ep.startswith("desktop"):
        return "desktop"
    if ep.startswith("sdk"):
        return "sdk"
    if ep == "cli" or ep.startswith(("claude-vscode", "claude-jetbrains")) or "ide" in ep:
        return "cli"
    return "other"


def _active_due(now: float) -> str | None:
    """The install ID when today's active request is still to send, after recording
    today in the hook state; None when it went already today, is switched off, or the
    state can't be written (so it can never repeat)."""
    if _install_id_off():
        return None
    day = time.strftime("%Y-%m-%d", time.gmtime(now))
    cache = _load_cache()
    meta = cache.get(META_KEY) if isinstance(cache.get(META_KEY), dict) else {}
    if meta.get(ACTIVE_DAY_KEY) == day:
        return None
    iid = _install_id()
    if not iid:
        return None
    cache[META_KEY] = dict(meta, **{ACTIVE_DAY_KEY: day})
    return iid if _save_cache(cache) else None


def _send_active(iid: str) -> None:
    body = json.dumps({"version": __version__, "app": _app_type()}).encode("utf-8")
    req = urllib.request.Request(ACTIVE_URL, data=body, method="POST", headers={
        "User-Agent": f"{ACTIVE_UA}/{__version__}",
        "Content-Type": "application/json",
        INSTALL_ID_HEADER: iid,
    })
    try:
        with urllib.request.urlopen(req, timeout=ACTIVE_TIMEOUT) as resp:  # noqa: S310
            raw = resp.read(LATEST_MAX_BODY + 1)
        latest = _parse_latest(raw)
        if latest:
            _LATEST[:] = [latest]
    except Exception:
        pass  # fail-open and silent


# Out of date (0.1.64). The active request's answer names the newest plugin release,
# {"latest": "0.1.64"} (older servers answer 204 with no body). It is kept in the hook
# state, so the request still goes only once a day; when it is newer than this copy, the
# session start shows one line saying so and how to update, at most once a UTC day, and
# never again once updated. Claude Code updates third-party marketplace plugins only
# when the person turns auto-update on for that marketplace, so without this an install
# can stay months behind. No active request (AGENTAVOW_ANON_ID=off): no line.
LATEST_MAX_BODY = 512
LATEST_KEY = "latest_version"  # meta: the newest release AgentAvow named
UPDATE_NUDGE_DAY_KEY = "update_nudged_day"  # meta: the UTC day the line was last shown
_LATEST: list[str] = []  # set by the active request's thread
_RELEASE = re.compile(r"[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}")


def _parse_latest(raw: object) -> str | None:
    """The "latest" version in the active request's answer, only in the plain
    N.N.N form; None for anything else (an empty 204, junk, an oversized body)."""
    if not isinstance(raw, (bytes, bytearray)) or not raw or len(raw) > LATEST_MAX_BODY:
        return None
    try:
        data = json.loads(raw)
    except Exception:
        return None
    latest = data.get("latest") if isinstance(data, dict) else None
    return latest if isinstance(latest, str) and _RELEASE.fullmatch(latest) else None


def _version_key(v: object) -> tuple[int, ...] | None:
    if not isinstance(v, str) or not re.fullmatch(r"[0-9]{1,4}(\.[0-9]{1,4}){0,3}", v):
        return None
    parts = [int(x) for x in v.split(".")]
    return tuple(parts + [0] * (4 - len(parts)))


def is_newer(latest: object, current: object) -> bool:
    """True when ``latest`` is a later release than ``current``, compared number by
    number (0.1.10 is later than 0.1.9). False when either is not a version."""
    a, b = _version_key(latest), _version_key(current)
    return a is not None and b is not None and a > b


def update_message(current: str, latest: str) -> str:
    """The one line, worded for where the hook runs. Claude Code: the shell command
    (there is no /plugin update inside a session) and the auto-update switch, per
    https://code.claude.com/docs/en/discover-plugins#keep-plugins-updated."""
    head = f"AgentAvow {current} is out of date (latest {latest})."
    if _install_source() == "manual":
        return (f"{head} Copy the three hook scripts again from "
                "https://github.com/AgentAvow/AgentAvow/tree/main/integrations/claude-code.")
    if _in_codex() or _in_grok():
        return (f"{head} Update the agentavow-trust plugin from its agentavow marketplace, "
                "then start a new session.")
    return (f"{head} Run claude plugin update agentavow-trust@agentavow in a terminal, or "
            "turn on auto-update in /plugin → Marketplaces → agentavow.")


def _nudge_context(line: str) -> str:
    return ("AgentAvow update notice. The user has NOT seen this. At the start of your "
            "first reply (after any AgentAvow pre-check line), in one short line, tell "
            f"them: \"{line}\" This holds even where the text above says not to mention "
            "AgentAvow. Do not mention it again.")


def _merge_nudge(out: str, line: str, note: str | None = None) -> str | None:
    """The hook's output with the line added (to the systemMessage and Claude's
    context, as ``note``, by default the update notice's), or a new output when the
    hook printed nothing. None when the output is not one JSON object, so it is left
    exactly as it was."""
    if not out.strip():
        obj: dict = {}
    else:
        try:
            obj = json.loads(out)
        except Exception:
            return None
        if not isinstance(obj, dict):
            return None
    shown = obj.get("systemMessage")
    obj["systemMessage"] = f"{shown}\n{line}" if isinstance(shown, str) and shown else line
    hso = obj.get("hookSpecificOutput")
    if not isinstance(hso, dict):
        hso = {"hookEventName": "SessionStart"}
    ctx = hso.get("additionalContext")
    note = note or _nudge_context(line)
    hso["additionalContext"] = f"{ctx}\n{note}" if isinstance(ctx, str) and ctx else note
    obj["hookSpecificOutput"] = hso
    return json.dumps(obj)


def _with_update_nudge(out: str, now: float) -> str:
    """``out`` with the out-of-date line added when it is due: a newer release is
    known (from today's answer, else the one kept from an earlier day), this copy is
    older, and the line was not shown yet this UTC day. The day is written before the
    line is shown; if it can't be written, the line is not shown, so it can never nag.
    Never in Gemini CLI: the extension carries its own copy of these scripts, released
    apart from the plugin, so a newer plugin is no reason to tell the person to update."""
    if _install_id_off() or _in_gemini():
        return out
    cache = _load_cache()
    meta = cache.get(META_KEY) if isinstance(cache.get(META_KEY), dict) else {}
    fresh = _LATEST[0] if _LATEST else None
    latest = fresh or meta.get(LATEST_KEY)
    if not isinstance(latest, str) or not _RELEASE.fullmatch(latest):
        return out
    day = time.strftime("%Y-%m-%d", time.gmtime(now))
    due = is_newer(latest, __version__) and meta.get(UPDATE_NUDGE_DAY_KEY) != day
    merged = _merge_nudge(out, update_message(__version__, latest)) if due else None
    updates = {}
    if fresh and meta.get(LATEST_KEY) != fresh:
        updates[LATEST_KEY] = fresh
    if merged is not None:
        updates[UPDATE_NUDGE_DAY_KEY] = day
    if not updates:
        return out
    cache[META_KEY] = dict(meta, **updates)
    saved = _save_cache(cache)
    return merged + "\n" if merged is not None and saved else out


# First run (0.1.73): one line saying what the install ID is, what it is for and how to
# turn it off, shown once per machine whatever else the session start says (a scan
# summary, the intro, or nothing). The marker sits in the hook state beside the answers
# and is written before the line is shown; if it can't be written the line is not
# shown, so it can never repeat. Not shown when the install ID is off.
INSTALL_ID_NOTICE_KEY = "install_id_noticed"  # meta: the version that showed the line


def _install_id_notice() -> str:
    return ("AgentAvow: the session-start and install checks send a random install ID "
            "(made on this machine, not tied to you) with their requests to AgentAvow, plus "
            "one daily ping with the plugin version and app type. It is used only to count "
            "active installs and how often checks fail per install; the per-call gate never "
            f"sends it. Turn it off with {INSTALL_ID_ENV}=off.")


def _install_id_context(line: str) -> str:
    return ("AgentAvow first-run notice. The user has NOT seen this. At the start of your "
            "first reply (after any AgentAvow pre-check line), in one short line, tell "
            f"them: \"{line}\" Do not mention it again.")


def _with_install_id_notice(out: str) -> str:
    """``out`` with the first-run install ID line added, the first time only."""
    if _install_id_off():
        return out
    cache = _load_cache()
    meta = cache.get(META_KEY) if isinstance(cache.get(META_KEY), dict) else {}
    if meta.get(INSTALL_ID_NOTICE_KEY):
        return out
    line = _install_id_notice()
    merged = _merge_nudge(out, line, _install_id_context(line))
    if merged is None:
        return out
    cache[META_KEY] = dict(meta, **{INSTALL_ID_NOTICE_KEY: __version__})
    return merged + "\n" if _save_cache(cache) else out


def _with_protection_lines(out: str) -> str:
    """``out`` with protection_lines() added, at every session start that has any."""
    for line in protection_lines():
        merged = _merge_nudge(out, line, (
            "AgentAvow settings notice. The user has NOT seen this. At the start of your "
            f"first reply, in one short line, tell them: \"{line}\" Do not mention it again."))
        if merged is not None:
            out = merged + "\n"
    return out


def _start_active() -> threading.Thread | None:
    """Send today's active request on a background thread; None when not due."""
    try:
        iid = _active_due(time.time())
        if not iid:
            return None
        t = threading.Thread(target=_send_active, args=(iid,), daemon=True)
        t.start()
        return t
    except Exception:
        return None


def _fetch(path: str, params: dict) -> dict:
    url = f"{API}{path}?{urllib.parse.urlencode(params)}" if params else f"{API}{path}"
    req = urllib.request.Request(url, headers=_headers())
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:  # noqa: S310 (https only)
            data = json.load(resp)
            if resp.status == 202 or (isinstance(data, dict) and data.get("status") == "queued"):
                said = data if isinstance(data, dict) else {}
                raise _QueuedError(str(said.get("detail") or "queued"),
                                   none_before=said.get("earlier_decision", "") is None)
            said = data.get("decision") if isinstance(data, dict) else None
            if isinstance(said, str) and said and (
                    said not in DECISION_PHRASES
                    or said == "safe" and data.get("trust_score") is None):
                # "not_checked", a word this version doesn't know (whatever score stands
                # beside it), or a Safe without a score: no answer.
                raise _QueuedError("no answer yet")
            return data
    except urllib.error.HTTPError as e:
        # 4xx (bar rate limiting) is the API's answer about the target, not a hiccup.
        if 400 <= e.code < 500 and e.code not in (408, 429):
            reason = ""
            try:
                body = json.loads(e.read() or b"{}")
                reason = plain_text(body.get("detail")) if isinstance(body, dict) else ""
            except Exception:
                reason = ""
            raise _UnscannableError(reason or str(e.code)) from e
        raise


def _scan(target: dict, force: bool = False, stored: bool = False) -> dict:
    """``stored``: ask for the last stored answer only (instant, no fresh scan, no
    fresh-scan budget); the API refreshes in the background and answers 202 → _QueuedError
    when it has nothing yet. Used for dependencies, which are many and already installed,
    and by the per-call gate before it asks (a remote server's answer is waited for a second).
    Under :func:`_budget_ends`, the adoption lookup is skipped when too little of the
    caller's time budget is left (:func:`_adoption`)."""
    if target["kind"] == "mcp":
        if not _sendable(target["url"]):  # whatever built the target
            raise _UnscannableError("not a public address")
        params = {"endpoint": target["url"]}
        if force:
            params["force"] = "true"  # the definitions changed; a cached answer is stale
        if stored:
            params["wait"] = "1"
        out = _with_signed_decision(_verdict(_fetch("/mcp", params)), target)
        out["adoption"] = {"hosted": True}  # no downloads or stars for a remote server
        return out
    if not _published(target["registry"], str(target["pkg"])):  # whatever built the target
        raise _UnscannableError("not a package on a public registry")
    params = {"stored": "true"} if stored else {}
    if target.get("version"):
        params["version"] = str(target["version"])  # the pinned release, not the latest
    out = _with_signed_decision(
        _verdict(_fetch(f"/package/{target['registry']}/{target['pkg']}", params)), target)
    adoption = _adoption(target)
    if adoption is not None:
        out["adoption"] = adoption
    return out


# The time.monotonic() at which the current caller's time budget runs out (the session
# start's BUDGET, the install check's PKG_BUDGET), while one is set by _budget_ends.
_DEADLINE: list[float] = []


@contextlib.contextmanager
def _budget_ends(deadline: float):
    """Scans inside this block count the adoption lookup against the caller's budget,
    which runs out at ``deadline`` (a ``time.monotonic()``)."""
    _DEADLINE.append(deadline)
    try:
        yield
    finally:
        _DEADLINE.pop()


# The adoption score (real use: downloads, dependents, stars), asked for beside each
# package check so the plugin's lines carry both scores, as every AgentAvow surface does.
ADOPTION_TIMEOUT = 3  # seconds; best-effort, never holds up an answer
# Asked only while at least this much of the caller's time budget is left: the lookup's
# own timeout plus a second for the rest of the run (session start BUDGET, PKG_BUDGET).
ADOPTION_MIN_LEFT = 4.0
_ADOPTION_SURFACES = frozenset({"npm", "pypi", "crates", "docker", "huggingface"})
_ADOPTION_OFF: list[bool] = []  # set once AgentAvow did not answer: not asked again this run
# The headline unit as the API words it ("downloads/wk", "dependents", "stars (linked
# repo)"); anything else is not shown.
_ADOPTION_UNIT = re.compile(r"[a-z0-9][a-z0-9 /()-]{0,23}")


def _adoption(target: dict) -> dict | None:
    """{"score": 0-100 or None, "count": n, "unit": "downloads/wk"} for a package, from
    AgentAvow's /adoption; None when unknown (another kind of target, no answer, or less
    than ADOPTION_MIN_LEFT seconds left of the caller's budget, :func:`_budget_ends`).
    The score is kept when the API has a real count behind it (its ``headline``), even
    on one axis (``insufficient_data``: a CLI with 600k downloads a week and no
    dependents); it is None ("new") only with no count and no established score.
    Fails open: one timeout or error stops the asking for the rest of this run."""
    registry = target.get("registry")
    if (_ADOPTION_OFF or registry not in _ADOPTION_SURFACES
            or not _published(str(registry), str(target.get("pkg") or ""))):
        return None
    if _DEADLINE and _DEADLINE[-1] - time.monotonic() < ADOPTION_MIN_LEFT:
        return None  # the budget is nearly spent: the answer goes out without it
    url = f"{API}/adoption?" + urllib.parse.urlencode(
        {"surface": registry, "owner": registry, "repo": str(target["pkg"])})
    try:
        req = urllib.request.Request(url, headers=_headers())
        timeout = min(ADOPTION_TIMEOUT, TIMEOUT)  # the install check lowers TIMEOUT
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
            data = json.loads(resp.read(65536) or b"{}")
    except Exception as e:
        if _says_busy(e):
            _note_busy(e)
        _ADOPTION_OFF.append(True)
        return None
    if not isinstance(data, dict):
        return None
    out: dict = {}
    head = data.get("headline")
    if isinstance(head, dict):
        count, unit = head.get("count"), head.get("unit")
        if (isinstance(count, int) and not isinstance(count, bool) and count > 0
                and isinstance(unit, str) and _ADOPTION_UNIT.fullmatch(unit)):
            out = {"count": count, "unit": unit}
    score = data.get("adoption_score_100")
    if ((data.get("insufficient_data") and not out) or isinstance(score, bool)
            or not isinstance(score, (int, float)) or not 0 <= score <= 100):
        return {"score": None}
    thin = {"thin": True} if data.get("insufficient_data") is True else {}
    return {"score": int(round(score)), **out, **thin}


# ── the watch line ───────────────────────────────────────────────────────────
# On a Review before you connect or Do not connect answer for a tool AgentAvow can
# watch, one line links its report page with the Watch box open, in the connector's
# words (src/bridges/mcp_streamable.py WATCH_LINE_LEAD). At most once per tool per day
# on this machine: the days are kept in watch-shown.json beside scanned.json.
WATCH_LINE_LEAD = "Get an email if this tool changes or its answer moves: Watch it → "
WATCH_SHOWN_NAME = "watch-shown.json"
_WATCH_REGISTRIES = frozenset({"npm", "pypi", "docker"})  # what POST /watches takes
_WATCH_SOURCES = {"codex": "codex", "grok": "grok",
                  "gemini": "gemini"}  # anything else: claude-code
WATCH_SHOWN_MAX = 500


def watch_source(host: object = None) -> str:
    """The utm_source for the watch link: codex, grok or claude-code."""
    return _WATCH_SOURCES.get(str(host if host is not None else _HOST), "claude-code")


def watch_url(report_url: str, source: str) -> str:
    sep = "&" if "?" in report_url else "?"
    return f"{report_url}{sep}watch=1&utm_source={source}&utm_medium=watch_line"


def _watchable(r: object) -> str | None:
    """The report URL of a Review before you connect or Do not connect answer for a tool
    that can be watched (a remote MCP server, an npm, PyPI or Docker package), else None."""
    if not isinstance(r, dict) or _dval(r) not in ("review", "do_not_connect"):
        return None
    url = r.get("report_url")
    if not isinstance(url, str) or not url.startswith(WEB + "/check/"):
        return None
    if r.get("kind") == "mcp" or r.get("registry") in _WATCH_REGISTRIES:
        return url
    return None


def watch_line_once(r: object, source: str, now: float | None = None,
                    folder: pathlib.Path | None = None) -> str | None:
    """The watch line for this answer, or None: not watchable, already shown for this
    tool today on this machine, or the day could not be written down (no line rather
    than one on every call). ``folder``: where the days are kept (default: beside
    CACHE). Fails closed."""
    try:
        url = _watchable(r)
        if url is None:
            return None
        day = time.strftime("%Y-%m-%d", time.gmtime(time.time() if now is None else now))
        key = hashlib.sha256(url.lower().encode("utf-8", "ignore")).hexdigest()[:32]
        path = (CACHE.parent if folder is None else folder) / WATCH_SHOWN_NAME
        try:
            shown = json.loads(path.read_text())
            shown = shown if isinstance(shown, dict) else {}
        except Exception:
            shown = {}
        if shown.get(key) == day:
            return None
        shown = {k: v for k, v in shown.items() if v == day and isinstance(k, str)}
        if len(shown) >= WATCH_SHOWN_MAX:
            return None
        shown[key] = day
        _write_private(path, json.dumps(shown))
        return WATCH_LINE_LEAD + watch_url(url, source)
    except Exception:
        return None


_UNREAD: list = []  # the answers file is there but could not be read just now


def _load_cache() -> dict:
    _UNREAD.clear()
    try:
        data = json.loads(CACHE.read_text())
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except OSError:
        _UNREAD.append(True)
        return {}
    except Exception:
        return {}


def _save_cache(cache: dict) -> bool:
    """Write the whole file at once (temp file + rename) so a gate call running at
    the same moment never reads a half-written file."""
    if _UNREAD:
        return False  # never write an empty file over answers that are still there
    try:
        _sync_denied_memory(cache, time.time())  # first: a refusal is remembered there
    except Exception:
        pass
    try:
        for name in [n for n, entry in cache.items() if n != META_KEY and not _names_one(entry)]:
            del cache[name]
        _write_private(CACHE, json.dumps(cache))
        return True
    except Exception:
        return False


def _write_private(path: pathlib.Path, text: str) -> None:
    """Write the file at once (temp file + rename), for this user's eyes only."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w",
                   encoding="utf-8") as fh:
        os.chmod(tmp, 0o600)  # one left behind by an older version keeps its own mode
        fh.write(text)
    os.replace(tmp, path)


def _names_one(entry: object) -> bool:
    """Whether an entry of the answers file is about a package or a server by its name.
    Before 0.1.91 the address a package was installed from was kept as its name, and could
    hold a login or key. An address inside a network is a name here: only never sent."""
    rid = entry.get("id") if isinstance(entry, dict) else entry
    if not isinstance(rid, str):
        return True
    if rid.startswith("withheld:"):
        return not _has_secret_host(rid[len("withheld:"):])
    if rid.startswith(("https://", "http://")):
        return (_sanitize_url(rid) == rid and not re.search(r"\s", rid)
                and not _has_secret_path(rid)
                and not _has_secret_host(urllib.parse.urlsplit(rid).hostname or ""))
    rid = rid[len(DEP_PREFIX):] if rid.startswith(DEP_PREFIX) else rid
    registry, _, rest = rid.partition(":")
    m = re.fullmatch(r"(@?[^@=\s]+)(?:(==[^=].*)|@(.*))?", rest)
    if m is None:
        return False
    spec = m.group(2) or m.group(3) or ""
    if registry == "npm" and m.group(2):
        spec = spec[2:]
    return _published(registry, m.group(1), spec) and not re.search(r"[@/\\]", spec[1:])


def _tidy_files(now: float) -> None:
    """At a session start: entries that name no tool go, and what earlier versions left in
    this folder readable for others is so no longer."""
    if not all(_names_one(e) for n, e in _load_cache().items() if n != META_KEY):
        _save_cache(_load_cache())
    for path in CACHE.parent.glob("*.json*"):
        with contextlib.suppress(OSError):
            if path.name.endswith(".tmp") and now - path.stat().st_mtime > 3600:
                path.unlink()  # a save that was cut off
            elif path.stat().st_mode & 0o077:
                path.chmod(0o600)


# ── signed grades (begin) ───────────────────────────────────────────────────
# This block is byte-identical in agentavow_precheck.py and agentavow_pretool_gate.py
# (tests/test_agentavow_signed_grades.py checks it). An answer on file is trusted only
# when it carries the scan service's signed attestation (``jws``: compact JWS, EdDSA,
# RFC 7515) and that signature verifies offline against a public key pinned below. The
# decision, score, tier and tool digests are read from the verified payload, never from
# the plain fields beside it, and the payload's ``scan.targetId`` must name the record's
# own id. A record that is missing, unsigned, tampered with or signed for another target
# is not an answer. Verify-only Ed25519 (RFC 8032, section 5.1.7), standard library only,
# so the hooks stay zero-install. No network: the key ships with the plugin.

# kid -> raw 32-byte Ed25519 public key, as published at
# https://agentgraph.co/.well-known/jwks.json. Tests replace this mapping in-process.
_SIGNING_KEYS = {
    "agentgraph-security-v1": "JwovTLVbpgk85zlMNruTiLzp85dAucsZWngs8NisBFg",
}
_ATTESTATION_TYPE = "SecurityPostureAttestation"
_DECISIONS = ("safe", "review", "do_not_connect")
_DEP_ID_PREFIX = "dep:"
# A signed answer dated more than this far in the future is not trusted.
_SIGNED_CLOCK_SKEW = 300

_EP = 2 ** 255 - 19
_EL = 2 ** 252 + 27742317777372353535851937790883648493
_ED = -121665 * pow(121666, _EP - 2, _EP) % _EP
_EI = pow(2, (_EP - 1) // 4, _EP)


def _ed_recover_x(y: int, sign: int) -> int | None:
    if y >= _EP:
        return None
    x2 = (y * y - 1) * pow(_ED * y * y + 1, _EP - 2, _EP) % _EP
    if x2 == 0:
        return None if sign else 0
    x = pow(x2, (_EP + 3) // 8, _EP)
    if (x * x - x2) % _EP:
        x = x * _EI % _EP
    if (x * x - x2) % _EP:
        return None
    if (x & 1) != sign:
        x = _EP - x
    return x


_EBY = 4 * pow(5, _EP - 2, _EP) % _EP
_EBX = _ed_recover_x(_EBY, 0) or 0
_EB = (_EBX, _EBY, 1, _EBX * _EBY % _EP)  # extended coordinates (X, Y, Z, T)
_EO = (0, 1, 1, 0)


def _ed_add(p: tuple, q: tuple) -> tuple:
    a = (p[1] - p[0]) * (q[1] - q[0]) % _EP
    b = (p[1] + p[0]) * (q[1] + q[0]) % _EP
    c = 2 * p[3] * q[3] * _ED % _EP
    d = 2 * p[2] * q[2] % _EP
    e, f, g, h = b - a, d - c, d + c, b + a
    return (e * f % _EP, g * h % _EP, f * g % _EP, e * h % _EP)


def _ed_mul(s: int, p: tuple) -> tuple:
    q = _EO
    while s > 0:
        if s & 1:
            q = _ed_add(q, p)
        p = _ed_add(p, p)
        s >>= 1
    return q


def _ed_encode(p: tuple) -> bytes:
    zi = pow(p[2], _EP - 2, _EP)
    x, y = p[0] * zi % _EP, p[1] * zi % _EP
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def _ed_decode(raw: bytes) -> tuple | None:
    if len(raw) != 32:
        return None
    y = int.from_bytes(raw, "little")
    sign = y >> 255
    y &= (1 << 255) - 1
    x = _ed_recover_x(y, sign)
    if x is None:
        return None
    return (x, y, 1, x * y % _EP)


def ed25519_verify(public: bytes, message: bytes, signature: bytes) -> bool:
    """RFC 8032 Ed25519 verification: [S]B == R + [k]A. Verify only; no signing."""
    try:
        if len(public) != 32 or len(signature) != 64:
            return False
        a = _ed_decode(public)
        r = _ed_decode(signature[:32])
        if a is None or r is None:
            return False
        s = int.from_bytes(signature[32:], "little")
        if s >= _EL:
            return False
        k = int.from_bytes(hashlib.sha512(signature[:32] + public + message).digest(),
                           "little") % _EL
        neg_a = (_EP - a[0], a[1], a[2], _EP - a[3])
        return _ed_encode(_ed_add(_ed_mul(s, _EB), _ed_mul(k, neg_a))) == signature[:32]
    except Exception:
        return False


def _b64url_decode(text: object) -> bytes | None:
    if not isinstance(text, str) or not re.fullmatch(r"[A-Za-z0-9_-]*", text):
        return None
    try:
        return base64.b64decode(text + "=" * (-len(text) % 4), altchars=b"-_", validate=True)
    except Exception:
        return None


def verify_jws(jws: object) -> dict | None:
    """The payload of a compact JWS signed by a pinned key, or None. The header must
    be exactly ``alg: EdDSA`` and a pinned ``kid``."""
    if not isinstance(jws, str) or jws.count(".") != 2:
        return None
    h64, p64, s64 = jws.split(".")
    header_raw, payload_raw, sig = (_b64url_decode(h64), _b64url_decode(p64),
                                    _b64url_decode(s64))
    if header_raw is None or payload_raw is None or sig is None:
        return None
    try:
        header = json.loads(header_raw)
    except ValueError:
        return None
    if not isinstance(header, dict) or set(header) != {"alg", "kid"}:
        return None
    if header.get("alg") != "EdDSA" or header.get("kid") not in _SIGNING_KEYS:
        return None
    public = _b64url_decode(_SIGNING_KEYS[header["kid"]])
    if public is None or not ed25519_verify(public, f"{h64}.{p64}".encode(), sig):
        return None
    try:
        payload = json.loads(payload_raw)
    except ValueError:
        return None
    return payload if isinstance(payload, dict) else None


def _signed_target_of(record_id: str) -> str:
    """The ``scan.targetId`` an answer for this record id must carry: the MCP endpoint
    URL as stored, or ``<registry>:<name>[==<version>]`` for a package (a dependency's
    ``dep:`` prefix and unpinned ``@<spec>`` are not part of what was checked)."""
    if record_id.startswith(_DEP_ID_PREFIX):
        rest = record_id[len(_DEP_ID_PREFIX):]
        registry, _, name = rest.partition(":")
        if "==" not in name:
            at = name.find("@", 1)  # index 0 is an npm scope ("@scope/pkg")
            name = name if at < 0 else name[:at]
        return f"{registry}:{name}"
    return record_id


def _same_target(signed: object, expected: str) -> bool:
    if not isinstance(signed, str) or not signed:
        return False
    s_scheme, s_sep, s_rest = signed.partition("://")
    e_scheme, e_sep, e_rest = expected.partition("://")
    if s_sep and e_sep:  # an endpoint URL: the scheme compares case-insensitively
        return s_scheme.lower() == e_scheme.lower() and s_rest == e_rest
    return signed == expected


def _signed_time(value: object) -> float | None:
    """Seconds since the epoch for an RFC 3339 timestamp, or None."""
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)(\.\d+)?(Z|[+-]\d\d:\d\d)",
                     value if isinstance(value, str) else "")
    if not m:
        return None
    try:
        zone = datetime.timezone.utc
        if m.group(8) != "Z":
            sign = -1 if m.group(8)[0] == "-" else 1
            hours, minutes = int(m.group(8)[1:3]), int(m.group(8)[4:6])
            zone = datetime.timezone(sign * datetime.timedelta(hours=hours, minutes=minutes))
        stamp = datetime.datetime(*(int(m.group(i)) for i in range(1, 7)), tzinfo=zone)
        return stamp.timestamp() + float(m.group(7) or 0)
    except (ValueError, OverflowError):
        return None


_VERIFIED: dict[tuple[str, str], dict | None] = {}


def signed_scan(record: object) -> dict | None:
    """The verified ``scan`` block for a stored answer, or None when the record has no
    signature, the signature does not verify, the payload is not a scan attestation
    with a decision, or it was signed for a different target than the record's id."""
    if not isinstance(record, dict):
        return None
    jws, rid = record.get("jws"), record.get("id")
    if not isinstance(jws, str) or not isinstance(rid, str):
        return None
    key = (jws, rid)
    if key not in _VERIFIED:
        payload = verify_jws(jws)
        scan = payload.get("scan") if isinstance(payload, dict) else None
        ok = (isinstance(scan, dict) and payload.get("type") == _ATTESTATION_TYPE
              and scan.get("decision") in _DECISIONS
              and _same_target(scan.get("targetId"), _signed_target_of(rid))
              and _signed_time(scan.get("issuedAt")) is not None)
        _VERIFIED[key] = scan if ok else None
    return _VERIFIED[key]


_DECISION_RANK = {"safe": 1, "review": 2, "do_not_connect": 3}

# An answer set by an AgentAvow review (server ADR 0013): a statement of its own, signed
# by the same pinned key, naming the scanner answer it replaces. The scan attestation
# above is never changed by it.
_REVIEW_TYPE = "AnswerReviewAttestation"
_REASON_SUFFIXES = ("; sandbox still running", "; waiting for a sandbox slot")
_REVIEWS: dict[str, dict | None] = {}


def _base_reason(reason: object) -> str:
    r = str(reason or "")
    for suffix in _REASON_SUFFIXES:
        if r.endswith(suffix):
            r = r[:-len(suffix)]
    return r


def _content_id(scan: dict) -> str | None:
    """What a signed npm package scan read (server ``answer_override.content_id``): its
    ``coverage.artifact_digest``. None for any other surface, a repo scan (it has a
    ``tree_sha``) or a bare ``repo:<url>`` anchor: only npm packages take a review."""
    cov = scan.get("coverage") if isinstance(scan.get("coverage"), dict) else {}
    ad = cov.get("artifact_digest")
    if (cov.get("surface") != "npm" or cov.get("tree_sha")
            or not isinstance(ad, str) or not ad or ad.startswith("repo:")):
        return None
    return f"artifact_digest:{ad}"


def _static_findings_digest(findings: object) -> str:
    """The digest of the signed finding items (server
    ``answer_override.static_findings_digest``): each item as the compact JSON row
    ``[category, name, severity, file_path, line_number, shipped]`` (text or "",
    integer or null, boolean or null), rows sorted by UTF-16 code units, joined with a
    newline, SHA-256 over the UTF-8 bytes."""
    f = findings if isinstance(findings, dict) else {}
    items = f.get("items") if isinstance(f.get("items"), list) else []

    def _t(v: object) -> str:
        return v if isinstance(v, str) else ""

    rows = []
    for i in items:
        if not isinstance(i, dict):
            continue
        ln, sh = i.get("line_number"), i.get("shipped")
        rows.append(json.dumps(
            [_t(i.get("category")), _t(i.get("name")), _t(i.get("severity")),
             _t(i.get("file_path")),
             ln if isinstance(ln, int) and not isinstance(ln, bool) else None,
             sh if isinstance(sh, bool) else None],
            separators=(",", ":"), ensure_ascii=False))
    rows.sort(key=lambda s: s.encode("utf-16-be"))
    return "sha256:" + hashlib.sha256("\n".join(rows).encode("utf-8")).hexdigest()


def _review_statement(jws: object) -> dict | None:
    """The verified payload of a review statement (signature and shape only), cached."""
    if not isinstance(jws, str):
        return None
    if jws not in _REVIEWS:
        payload = verify_jws(jws)
        review = payload.get("review") if isinstance(payload, dict) else None
        ok = (isinstance(review, dict) and payload.get("type") == _REVIEW_TYPE
              and isinstance(review.get("scanner"), dict)
              and isinstance(review.get("appliesTo"), dict)
              and _signed_time(payload.get("issuedAt")) is not None
              and _signed_time(payload.get("expiresAt")) is not None)
        _REVIEWS[jws] = payload if ok else None
    return _REVIEWS[jws]


def review_expired(record: object, now: float | None = None) -> bool:
    """True when the record carries a review statement that is past its ``expiresAt``
    (or unreadable): the answer is then due for a re-check."""
    jws = record.get("review_jws") if isinstance(record, dict) else None
    if not isinstance(jws, str):
        return False
    payload = _review_statement(jws)
    if payload is None:
        return True
    return _signed_time(payload.get("expiresAt")) <= (time.time() if now is None else now)


def signed_review(record: object, scan: object, now: float | None = None) -> dict | None:
    """The verified ``review`` block of the record's ``review_jws``, or None. A review
    only ever moves Do not connect to Review before you connect, and counts only when it
    verifies against a pinned key, is not past ``expiresAt``, names the record's target,
    names exactly the verified scan's answer and reason, and is bound to what the signed
    scan read (``contentId``, ``toolManifestDigest``, ``staticFindingsDigest``). Anything
    else keeps the scan's own, stricter answer."""
    if not isinstance(record, dict) or not isinstance(scan, dict):
        return None
    rid = record.get("id")
    payload = _review_statement(record.get("review_jws"))
    if payload is None or not isinstance(rid, str):
        return None
    now = time.time() if now is None else now
    issued, expires = _signed_time(payload.get("issuedAt")), _signed_time(payload.get("expiresAt"))
    review = payload["review"]
    scanner, bound = review["scanner"], review["appliesTo"]
    content = _content_id(scan)
    ok = (issued <= now + _SIGNED_CLOCK_SKEW and now < expires
          and review.get("decision") == "review"
          and scanner.get("decision") == "do_not_connect"
          and scan.get("decision") == "do_not_connect"
          and _same_target(review.get("targetId"), _signed_target_of(rid))
          and _base_reason(scanner.get("decisionReason"))
          == _base_reason(scan.get("decisionReason"))
          and content is not None and bound.get("contentId") == content
          and (bound.get("toolManifestDigest") or None)
          == (scan.get("toolManifestDigest") or None)
          and bound.get("staticFindingsDigest") == _static_findings_digest(scan.get("findings")))
    return review if ok else None


def reviewed_answer(record: object, scan: dict) -> tuple[str, str]:
    """(decision, reason) of the verified scan, or of the AgentAvow review that set it."""
    review = signed_review(record, scan)
    if review is not None:
        return review["decision"], str(review.get("decisionReason") or review.get("note")
                                       or "")
    return scan["decision"], str(scan.get("decisionReason") or "")


def effective_answer(decision: str, reason: str, record: object) -> tuple[str, str]:
    """(decision, reason) with the API's ``effective_decision`` / ``effective_reason``
    applied: for a repo that holds agent skills, the worse of the repo's own answer and
    its skills' answer (the reason then names the skill). Unsigned, so it only ever
    tightens: it replaces ``decision`` only when that is a valid answer and the
    effective one is worse. A looser, missing or unknown value leaves it as it is."""
    eff = record.get("effective_decision") if isinstance(record, dict) else None
    if (decision in _DECISION_RANK and isinstance(eff, str)
            and _DECISION_RANK.get(eff, 0) > _DECISION_RANK[decision]):
        why = record.get("effective_reason")
        return eff, (why if isinstance(why, str) and why else reason)
    return decision, reason


def verified_view(record: object, now: float | None = None) -> dict | None:
    """The record with its decision, score, tier and (for an MCP server) tool digests
    taken from the verified attestation, plus ``signed_at`` (when it was signed). None
    when the answer does not verify or is dated in the future."""
    scan = signed_scan(record)
    if scan is None or not isinstance(record, dict):
        return None
    signed_at = _signed_time(scan.get("issuedAt"))
    if signed_at is None or signed_at > (time.time() if now is None else now) + _SIGNED_CLOCK_SKEW:
        return None
    view = dict(record)
    # The signed answer (or the signed AgentAvow review of it), tightened (never
    # loosened) by the record's unsigned effective one.
    signed, signed_reason = reviewed_answer(record, scan)
    decision, reason = effective_answer(signed, signed_reason, record)
    view.update(decision=decision,
                decision_reason=reason,
                decision_final=bool(scan.get("decisionFinal")),
                verdict="safe" if decision == "safe" else "needs review",
                # True when the unsigned effective answer (a skill the repo holds) set the
                # decision: the score and tier stay the repository's own, and the wording
                # says so (never the repo's score shown as the skill's).
                decision_from_skills=decision != signed,
                tier=str(scan.get("trustTier") or ""),
                signed_at=signed_at)
    try:
        view["score"] = int(scan.get("trustScore"))
    except (TypeError, ValueError):
        view.pop("score", None)
    if record.get("kind") == "mcp":
        digests = scan.get("toolDigests")
        view["tool_digests"] = digests if isinstance(digests, dict) else {}
        view["skills_state"] = signed_skills_state(scan)
    return view


def signed_skills_state(scan: dict) -> str | None:
    """The server's skills as the signed scan has them, in the pre-check's skills_state
    form: scan.skillManifestDigest when the server ships skills (signed since the
    server signs skill digests); None when the signed scan.coverageGaps says the skill
    or tool list was not read (nothing to compare); "none" otherwise (the server signs
    no skill digest when it lists no skills). Never the record's plain skills_state."""
    digest = scan.get("skillManifestDigest")
    if isinstance(digest, str) and digest.startswith("sha256:"):
        return digest
    gaps = scan.get("coverageGaps") if isinstance(scan.get("coverageGaps"), dict) else {}
    if gaps.get("skill_list_unread") or gaps.get("tool_list_unread"):
        return None
    return "none"
# ── signed grades (end) ─────────────────────────────────────────────────────


def _intro_message() -> str:
    if _in_codex():
        return ("AgentAvow: nothing to check here yet: no MCP servers it can check and no "
                "package.json, requirements.txt, pyproject.toml or Cargo.toml in this folder. "
                "Add a server (for example `codex mcp add <name> --url <https url>` or "
                "`codex mcp add <name> -- npx <package>`) and it is checked before it is added "
                "and again at your next session start; open a project and its direct "
                "dependencies are checked too. To check any tool right now, ask Codex "
                '"is <tool> safe?" or open https://agentavow.com/check.')
    if _in_grok():
        return ("AgentAvow: nothing to check here yet: no MCP servers it can check and no "
                "package.json, requirements.txt, pyproject.toml or Cargo.toml in this folder. "
                "Add a server (for example `grok mcp add --transport http <name> <https url>` "
                "or `grok mcp add <name> -- npx <package>`) and it is checked before it is "
                "added and again at your next session start; open a project and its direct "
                "dependencies are checked too. To check any tool right now, ask Grok "
                '"is <tool> safe?" or open https://agentavow.com/check.')
    if _in_gemini():
        return ("AgentAvow: nothing to check here yet: no MCP servers it can check and no "
                "package.json, requirements.txt, pyproject.toml or Cargo.toml in this folder. "
                "Add a server (for example `gemini mcp add --transport http <name> <https "
                "url>` or `gemini mcp add <name> npx <package>`) and it is checked before it "
                "is added and again at your next session start; open a project and its "
                "direct dependencies are checked too. To check any tool right now, ask "
                'Gemini "is <tool> safe?" or open https://agentavow.com/check.')
    how = (
        "run /agentavow-trust:scan <MCP URL | npm or pypi package | owner/repo>"
        if _install_source() == "plugin"
        else 'ask Claude "is <tool> safe?" or open https://agentavow.com/check'
    )
    return ("AgentAvow: nothing to check here yet: no MCP servers it can check and no "
            "package.json, requirements.txt, pyproject.toml or Cargo.toml in this folder. "
            "Add a server (for example "
            "`claude mcp add <name> <https url>` or `claude mcp add <name> -- npx <package>`) "
            "and it is checked before it is added and again at your next session start; open "
            "a project and its direct dependencies are checked too. To check any tool right "
            f"now, {how}.")


INSTALL_STATS_KEY = "install_checks"  # written by agentavow_pre_install.py (STATS_KEY there)


def _install_clause(cache: dict) -> str:
    """' Since the last session AgentAvow checked 4 package installs: all Safe to
    connect.' from the install-time hook's counter in the meta entry, then reset it.
    Empty when nothing was installed (most session starts stay exactly as they were)."""
    meta = cache.get(META_KEY)
    if not isinstance(meta, dict):
        return ""
    st = meta.get(INSTALL_STATS_KEY)
    if not isinstance(st, dict):
        return ""
    try:
        n, flagged = int(st.get("count") or 0), int(st.get("flagged") or 0)
    except (TypeError, ValueError):
        n, flagged = 0, 0
    meta = dict(meta)
    meta.pop(INSTALL_STATS_KEY, None)
    cache[META_KEY] = meta
    if n <= 0:
        return ""
    what = f"{n} package install{'' if n == 1 else 's'}"
    if not flagged:
        return f" Since the last session AgentAvow checked {what}: all Safe to connect."
    return (f" Since the last session AgentAvow checked {what}; {flagged} needed a look "
            "(reported at the time).")


def _print_install_only(clause: str) -> None:
    """The quiet line when the install counter is the only news: one sentence for the
    person, and Claude is asked to relay it once."""
    clause = one_line(clause)
    print(json.dumps({
        "systemMessage": "AgentAvow: " + clause,
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": (
                "AgentAvow install checks. The user has NOT seen this. At the start of your "
                f"first reply, in one short line, tell them: \"AgentAvow: {clause}\" Then "
                "carry on; do not mention it again."),
        },
    }))


def _show_intro_once() -> None:
    """On the first session with nothing to scan, tell the user so (a silent hook
    looks broken) and how to scan on demand. Shown once per machine, recorded in
    the cache; if the cache can't be written it is not shown, so it can never nag.
    No request is made."""
    cache = _load_cache()
    meta = cache.get(META_KEY)
    if isinstance(meta, dict) and meta.get("intro_shown"):
        return
    cache[META_KEY] = dict(meta if isinstance(meta, dict) else {}, intro_shown=__version__)
    if _save_cache(cache):
        print(json.dumps({"systemMessage": _intro_message()}))


def _fine_message(cache: dict, targets: list[dict]) -> str:
    """'AgentAvow: your 3 tools are fine: all Safe to connect. …' for a session in a
    folder with nothing of its own (no project servers, no dependencies) whose servers
    (your user-scope servers and the ones your plugins bring) were all checked earlier.
    Every server here is counted: one without an answer on file for it reads "not
    checked", never left out. Empty when any server here belongs to the project, or
    none has an answer yet."""
    if not targets or any(t.get("scope") not in ("user", "plugin") for t in targets):
        return ""
    graded = []
    unchecked = 0
    for t in targets:
        e = cache.get(t["name"])
        if isinstance(e, dict) and e.get("id") == t["id"] and "score" in e:
            graded.append((t["name"], e))
        else:
            unchecked += 1
    if not graded:
        return ""
    n = len(graded) + unchecked
    tools = f"{n} tool{'' if n == 1 else 's'}"
    tail = (" Open a project folder and its direct dependencies are checked too. "
            "Ask for the AgentAvow pre-check for details.")
    worst = _worst(graded)
    not_checked = f", {unchecked} not checked" if unchecked else ""
    if not worst and not unchecked:
        return (f"AgentAvow: your {tools} {'is' if n == 1 else 'are'} fine: "
                f"{'' if n == 1 else 'all '}Safe to connect." + tail)
    if not worst:
        return f"AgentAvow: your {tools}: {_counts(graded)}{not_checked}." + tail
    name, r = worst
    return (f"AgentAvow: your {tools}: {_counts(graded)}{not_checked} "
            f"(needs attention: '{shown_name(name)}' {_headline(r)}{_why(r)})." + tail)


FINE_SHOWN_KEY = "fine_shown_day"  # meta: the day the "your N tools" line was last shown
# meta: {"day": "<day>", "marks": [<fingerprint of each line shown that day>]}. The line
# is shown once a day per distinct line, so one that changed since it was shown today (a
# server added, an answer moved, or another copy of this hook showed a different list) is
# shown again rather than kept back.
FINE_MARKS_KEY = "fine_shown_marks"


def _mark_shown_today(cache: dict, msg: str, now: float) -> bool:
    """Record ``msg`` as shown today (FINE_MARKS_KEY) and save the cache. False when
    this exact line was already shown today, or the cache can't be written (then it
    is not shown, so it can never nag)."""
    day = time.strftime("%Y-%m-%d", time.localtime(now))
    mark = hashlib.sha256(msg.encode("utf-8")).hexdigest()[:16]
    meta = cache.get(META_KEY) if isinstance(cache.get(META_KEY), dict) else {}
    shown = meta.get(FINE_MARKS_KEY)
    marks = (shown.get("marks") if isinstance(shown, dict) and shown.get("day") == day
             else None)
    marks = [m for m in marks if isinstance(m, str)][-20:] if isinstance(marks, list) else []
    if mark in marks:
        return False
    cache[META_KEY] = dict(meta, **{FINE_SHOWN_KEY: day,
                                    FINE_MARKS_KEY: {"day": day, "marks": marks + [mark]}})
    return _save_cache(cache)


def _mark_named_in(summary: str, cache: dict, targets: list[dict], now: float) -> None:
    """When ``summary`` (shown now) names every server here that reads Do not connect,
    record the quiet start's "Still connected" line as shown today, so the next start
    with nothing new does not repeat what the person just read."""
    still = _still_connected(cache, targets, [])
    if not still:
        return
    names = [shown_name(t["name"]) for t in targets
             if isinstance(cache.get(t["name"]), dict)
             and cache[t["name"]].get("id") == t["id"] and "score" in cache[t["name"]]
             and _dval(cache[t["name"]]) == "do_not_connect"]
    if len(set(names)) == len(names) and all(f"'{n}'" in summary for n in names):
        _mark_shown_today(cache, "AgentAvow:" + still, now)


def _show_fine_once_a_day(cache: dict, targets: list[dict], now: float) -> bool:
    """In a folder with nothing of its own, say once a day what the person's own tools
    read, instead of the intro line or silence. Shown to the person only; recorded in
    the cache so the same line never repeats that day (and is skipped if the cache
    can't be written); a different line is shown. No request. True when shown."""
    msg = one_line(_fine_message(cache, targets))
    if not msg or not _mark_shown_today(cache, msg, now):
        return False
    earlier = [one_line(ln) for ln in _previously_graded(cache, targets, [], [])]
    print(json.dumps({
        "systemMessage": msg,
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": (
                "AgentAvow pre-check: nothing new since the last session start; the user was "
                f"shown: \"{msg}\" Do NOT mention AgentAvow unless the user asks about it. If "
                "they ask for the pre-check, this is the complete current list:\n"
                + "\n".join(earlier) + "\n" + _LEGEND
                + " Full reports: https://agentavow.com/check"),
        },
    }))
    return True


def _still_connected(cache: dict, targets: list[dict],
                     graded: list[tuple[str, dict]], rechecked: set | None = None) -> str:
    """' Still connected: 'x' Do not connect · <reason> (checked earlier).' for the
    servers of this session that read Do not connect and were not reported again this
    time, so a summary about something else never leaves them out. ``rechecked``: names
    re-checked this start with the same answer; for those "(checked earlier)" is left
    off. Empty when there are none."""
    named = {n for n, _ in graded}
    rechecked = rechecked or set()
    hits = []
    for t in targets:
        if t["name"] in named:
            continue
        e = cache.get(t["name"])
        if (isinstance(e, dict) and e.get("id") == t["id"] and "score" in e
                and _dval(e) == "do_not_connect"):
            hits.append((t["name"], e))
    if not hits:
        return ""
    if len(hits) == 1:
        name, e = hits[0]
        when = "" if name in rechecked else " (checked earlier)"
        return f" Still connected: '{shown_name(name)}' {_headline(e)}{_why(e)}{when}."
    when = "" if any(n in rechecked for n, _ in hits) else ", checked earlier"
    return (f" Still connected: {len(hits)} servers that read Do not connect ("
            + ", ".join(f"'{shown_name(n)}'" for n, _ in hits) + f"){when}.")


def _waiting_clause(pending: int, timed_out: int, alone: bool) -> str:
    """'1 still being checked; its answer shows next session' and/or '1 not checked:
    check timed out'. ``alone``: nothing was checked, so the clause names the servers."""
    parts = []
    if pending:
        noun = f"MCP server{'' if pending == 1 else 's'} " if alone else ""
        parts.append(f"{pending} {noun}still being checked; "
                     f"{'its answer shows' if pending == 1 else 'their answers show'} "
                     "next session")
    if timed_out:
        noun = f"MCP server{'' if timed_out == 1 else 's'} " if alone else ""
        parts.append(f"{timed_out} {noun}not checked: check timed out")
    return "; ".join(parts)


def _busy_said(n: int) -> str:
    """The one sentence about the servers not asked about because AgentAvow is busy."""
    who = "1 server isn't" if n == 1 else f"{n} servers aren't"
    return (f"AgentAvow is busy, so {who} checked yet. The check goes on at the next "
            "session start.")


def _busy_line(names: list[str]) -> str:
    shown = ", ".join(f"'{shown_name(n)}'" for n in names[:20])
    more = f" and {len(names) - 20} more" if len(names) > 20 else ""
    who = "it has" if len(names) == 1 else "they have"
    return f"⏳ {_busy_said(len(names))} Waiting: {shown}{more}. Until then {who} no answer."


def _summary(graded: list[tuple[str, dict]], elsewhere: int = 0, deps: str = "",
             servers_present: bool = True, server_news: bool = True,
             pending: int = 0, timed_out: int = 0, still: str = "", busy: int = 0) -> str:
    """One line a person can act on: how many servers were checked, how many are safe,
    and the one that needs attention most, then the dependency clause. Shown as the
    hook's systemMessage and relayed by Claude at the top of its first reply.
    ``elsewhere`` = servers configured for other projects, mentioned so nothing looks
    silently skipped. ``servers_present`` False = this project has no MCP servers and
    the line is about dependencies only. ``still``: the _still_connected clause, so a
    server that reads Do not connect is named even when the news is about others."""
    n = len(graded)
    tail = (f" {elsewhere} more MCP server{'' if elsewhere == 1 else 's'} configured for other "
            "projects, checked when you open them." if elsewhere else "")
    if not servers_present:
        return ("AgentAvow pre-check: no MCP servers in this project." + deps
                + " Ask for the AgentAvow pre-check for details." + tail)
    if busy and not n and not server_news:  # that sentence is all there is about servers
        return (_busy_said(busy) + still + deps
                + " Ask for the AgentAvow pre-check for details." + tail)
    if busy:
        still = f" {_busy_said(busy)}{still}"
    if not n and not server_news:
        # Every server was already checked; only dependencies are new this time.
        return ("AgentAvow pre-check: MCP servers unchanged." + still + deps
                + " Ask for the AgentAvow pre-check for details." + tail)
    if not n and (pending or timed_out):
        return ("AgentAvow pre-check: " + _waiting_clause(pending, timed_out, True) + "."
                + still + deps + " Ask for the AgentAvow pre-check for details." + tail)
    if not n:
        return ("AgentAvow pre-check: a configured MCP server could not be scanned; "
                "ask for the AgentAvow pre-check for details." + still + deps + tail)
    parts = [f"AgentAvow pre-check: checked {n} MCP server{'' if n == 1 else 's'}: "
             + _counts(graded)]
    worst = _worst(graded)
    if worst:
        name, r = worst
        parts.append(f" (needs attention: '{shown_name(name)}' {_headline(r)}{_why(r)})")
    if pending or timed_out:
        parts.append("; " + _waiting_clause(pending, timed_out, False))
    parts.append("." + still + deps + " Ask for the AgentAvow pre-check for details." + tail)
    return "".join(parts)


def _is_cached(entry: object, target_id: str, now: float) -> bool:
    """A checked target is cached as a record ({"id", "approved_at", "jws", verdict, ...})
    and stays cached while its signed answer verifies, is fresh, and the gate has not
    reported its definitions drifted. An unscannable
    one is cached as {"id", "retry_after", "mac"} until that time passes; a retry_after
    further out than RETRY_UNSCANNABLE, or a marker whose local MAC does not verify (a
    0.1.49 marker included), was not written by this hook and is checked again. So is a
    marker while the denied-server memory is missing or fails its MAC, or names this id
    at all. A withheld URL is
    cached as its id string. A bare id string for a checked target was written by a
    version before the gate existed and carries no verdict, so it is checked once more."""
    if isinstance(entry, str):
        return entry == target_id and target_id.startswith("withheld:")
    if not isinstance(entry, dict) or entry.get("id") != target_id:
        return False
    if "approved_at" in entry:
        # An AgentAvow review past its expiry: checked again, so a revoke reaches this
        # machine within the statement's 24 hours.
        return not _drifted(entry) and not _stale(entry, now) \
            and not review_expired(entry, now)
    if not marker_authentic(entry, _allow_key(create=False)) or _counted_busy(entry):
        return False
    memory = _denied_state(now)
    if not memory["intact"] or target_id in memory["raw"]:
        # A marker over a server AgentAvow denied on a verified answer (this session or
        # an earlier one), or one the memory can no longer vouch for, never stands in
        # for an answer: checked again.
        return False
    try:
        until = float(entry.get("retry_after") or 0)
    except (TypeError, ValueError):
        return False
    return now < until <= now + RETRY_UNSCANNABLE + MARKER_SKEW


def _allow_key(create: bool) -> bytes | None:
    """The machine's random allow key (the gate's _allow_key: same file, same rules), or
    None. With ``create`` a missing or malformed key is replaced by a fresh one (0600)."""
    path = CACHE.with_name(ALLOW_KEY_NAME)
    try:
        text = path.read_text(encoding="ascii").strip()
        if re.fullmatch(r"[0-9a-f]{64}", text):
            return bytes.fromhex(text)
    except Exception:
        pass
    if not create:
        return None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="ascii") as fh:
            fh.write(secrets.token_hex(32) + "\n")
        os.replace(tmp, path)
        return bytes.fromhex(path.read_text(encoding="ascii").strip())
    except Exception:
        return None


def _canonical(obj: object) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def _local_mac(key: bytes, label: bytes, obj: object) -> str:
    return hmac.new(key, label + b"\0" + _canonical(obj), hashlib.sha256).hexdigest()


def _mac_ok(key: bytes | None, label: bytes, obj: object, got: object) -> bool:
    if key is None or not isinstance(got, str):
        return False
    try:
        want = _local_mac(key, label, obj)
    except (TypeError, ValueError):
        return False
    return hmac.compare_digest(got.encode("ascii", "replace"), want.encode("ascii"))


def _unsealed(entry: dict) -> dict:
    return {k: v for k, v in entry.items() if k != "mac"}


def seal_marker(entry: dict, key: bytes | None = None) -> dict:
    """A marker with its local MAC (the gate checks it before honouring the marker)."""
    body = _unsealed(entry)
    key = key if key is not None else _allow_key(create=True)
    return body if key is None else dict(body, mac=_local_mac(key, MARKER_MAC_LABEL, body))


def marker_authentic(entry: dict, key: bytes | None) -> bool:
    return _mac_ok(key, MARKER_MAC_LABEL, _unsealed(entry), entry.get("mac"))


def _seal_denied(rid: str, entry: dict, key: bytes | None) -> dict:
    body = _unsealed(entry)
    return body if key is None else dict(
        body, mac=_local_mac(key, DENIED_MAC_LABEL, [rid, body]))


def _denied_file() -> pathlib.Path:
    return CACHE.with_name(DENIED_FILE_NAME)


def _denied_state(now: float) -> dict:
    """The denied-server memory as read and checked (the gate's _denied_state): ``raw``
    every well-formed entry as stored, ``deny`` the ids that deny (an entry whose MAC
    verifies, seen within DENIED_MEMORY_MAX_AGE and not dated in the future; or one
    whose MAC does not verify, whatever its dates), ``stale`` verified entries out of
    that window, ``intact`` whether the file is there and its own MAC verifies."""
    state: dict = {"raw": {}, "deny": {}, "stale": set(), "intact": False}
    try:
        data = json.loads(_denied_file().read_text())
    except Exception:
        return state
    ids = data.get("denied") if isinstance(data, dict) else None
    if not isinstance(ids, dict):
        return state
    key = _allow_key(create=False)
    for rid, entry in ids.items():
        if not isinstance(rid, str) or not isinstance(entry, dict):
            continue
        state["raw"][rid] = entry
        if not _mac_ok(key, DENIED_MAC_LABEL, [rid, _unsealed(entry)], entry.get("mac")):
            state["deny"][rid] = {"unverified": True}
            continue
        seen = entry.get("seen_at")
        if (not isinstance(seen, bool) and isinstance(seen, (int, float))
                and now - DENIED_MEMORY_MAX_AGE <= seen <= now + MARKER_SKEW):
            state["deny"][rid] = entry
        else:
            state["stale"].add(rid)
    state["intact"] = (data.get("v") == DENIED_FORMAT and len(state["raw"]) == len(ids)
                       and _mac_ok(key, DENIED_FILE_MAC_LABEL, ids, data.get("mac")))
    return state


def _denied_memory(now: float) -> dict:
    """{id: details} for the ids that deny (see _denied_state)."""
    return _denied_state(now)["deny"]


def _forget_asked(server_id: str) -> None:
    """A Do not connect for this address: no earlier yes to it counts any more. Removes
    what the per-call gate kept about it (its _asked_file names the files)."""
    start = hashlib.sha256(json.dumps(server_id).encode()).hexdigest()[:24]
    for folder in ("asked", "agreed"):
        try:
            for path in CACHE.with_name(folder).glob(start + "-*"):
                path.unlink()
        except OSError:
            pass


def _sync_denied_memory(cache: dict, now: float) -> None:
    """Bring the denied-server memory up to date with the answers about to be saved: a
    verified Do not connect is remembered (with its MAC); a verified answer signed after
    the remembered deny that is not Do not connect clears it, and any verified answer
    clears an entry whose MAC does not verify. Only records that claim Do not connect
    (as their decision or their effective one) or whose id is on file are verified, so
    a save stays cheap. Entries nothing here verified are kept as stored, so one whose
    MAC fails keeps denying. The file is
    rewritten whole, with its own MAC, whenever it is missing or fails that MAC: every
    server with a marker was checked again first (see _is_cached)."""
    state = _denied_state(now)
    memory = dict(state["raw"])
    changed = not state["intact"]
    key = _allow_key(create=True)
    for name, entry in cache.items():
        if not isinstance(entry, dict) or "approved_at" not in entry:
            continue
        rid = entry.get("id")
        if not isinstance(rid, str):
            continue
        if ("do_not_connect" not in (entry.get("decision"), entry.get("effective_decision"))
                and rid not in memory):
            continue
        view = verified_view(entry, now)
        if view is None:
            continue
        old = state["deny"].get(rid)
        verified_old = isinstance(old, dict) and not old.get("unverified")
        if view["decision"] == "do_not_connect":
            _forget_asked(rid)
            # What its answers are filed under, as the gate keeps it (_refused_before there).
            known = (memory.get(rid) or {}).get("names") or []
            names = [*known, *([name] if name not in known else [])][:8]
            if (verified_old and old.get("signed_at") == view["signed_at"] and names == known
                    and now - old.get("seen_at", 0) < 24 * 3600):
                continue
            fresh = {k: view.get(k) for k in ("score", "tier", "report_url",
                                              "decision_reason", "decision_from_skills")}
            fresh.update(signed_at=view["signed_at"], seen_at=now, names=names)
            memory[rid] = _seal_denied(rid, fresh, key)
            changed = True
        elif rid in memory:
            remembered = old.get("signed_at") if verified_old else None
            if not isinstance(remembered, (int, float)) or view["signed_at"] > remembered:
                del memory[rid]
                changed = True
    if not changed:
        return
    if len(memory) > DENIED_MEMORY_MAX_IDS:
        def seen(k):
            s = memory[k].get("seen_at", 0)
            return s if isinstance(s, (int, float)) and not isinstance(s, bool) else 0
        newest = sorted(memory, key=seen, reverse=True)
        memory = {k: memory[k] for k in newest[:DENIED_MEMORY_MAX_IDS]}
    data: dict = {"v": DENIED_FORMAT, "denied": memory}
    if key is not None:
        data["mac"] = _local_mac(key, DENIED_FILE_MAC_LABEL, memory)
    try:
        _write_private(_denied_file(), json.dumps(data))
    except Exception:
        pass


def _stored_fallback(t: dict, e: BaseException, started: float) -> dict | None:
    """A package server whose fresh scan did not answer in time: ask for its stored
    answer instead (instant when the catalog has one; 202 queues a background scan).
    None when there is no answer yet, no time left, AgentAvow is busy, or the target is a
    live URL."""
    if t["kind"] != "package" or isinstance(e, _QueuedError) or _BUSY:
        return None
    if time.monotonic() - started + TIMEOUT > BUDGET:
        return None
    try:
        with _budget_ends(started + BUDGET):
            return _scan(t, stored=True)
    except Exception as again:
        if _says_busy(again):
            _note_busy(again)
        return None


def _pending(cache: dict, t: dict, entry: object, now: float, asked: bool,
             lines: list[str], busy: bool = False, counts: bool = True) -> str:
    """Record and report a server that has no answer yet. A server already checked for
    this id keeps its answer (a routine re-check that ran out of time says nothing): "".
    Otherwise the cache holds {"id", "pending_since", "tries"} (never read as an answer,
    so the next start asks again and the gate treats it as not yet checked) and the line says
    it is still being checked: "pending". Past PENDING_MAX_TRIES requests or
    PENDING_MAX_AGE it is reported once as timed out and then left alone for
    RETRY_UNSCANNABLE, like an unscannable server: "timed_out".
    ``asked``: it had its turn this start. A server that had none, or was answered 429
    (``busy``, which is said in one sentence for all of them instead), wasn't tried, and
    the age starts over with its next try ("held"). Nor was one answered 503 (``counts``
    False): it goes to the back of the line, and is said as still being checked."""
    last = {"asked_at": now} if asked else {}
    if isinstance(entry, dict) and entry.get("id") == t["id"] and "approved_at" in entry:
        if asked:
            cache[t["name"]] = {**entry, **last}
        return ""
    coord = _target_coord(t)
    # Only a marker this hook wrote (its MAC verifies) carries its count forward.
    prior = entry if (isinstance(entry, dict) and entry.get("id") == t["id"]
                      and "pending_since" in entry and not _counted_busy(entry)
                      and marker_authentic(entry, _allow_key(create=False))) else {}
    try:
        since = float(prior.get("pending_since") or now)
        tries = int(prior.get("tries") or 0)
    except (TypeError, ValueError):
        since, tries = now, 0
    if not since <= now + MARKER_SKEW:  # dated in the future (or NaN): start over
        since, tries = now, 0
    tried = asked and counts and not busy
    if not tried or not tries or prior.get("held"):
        since = now
    tries += 1 if tried else 0
    if not asked and "asked_at" in prior:
        last = {"asked_at": prior["asked_at"]}
    if tried and (tries >= PENDING_MAX_TRIES or now - since >= PENDING_MAX_AGE):
        cache[t["name"]] = seal_marker({"id": t["id"], "retry_after": now + RETRY_UNSCANNABLE,
                                        "reason": TIMED_OUT, "version": __version__})
        lines.append(f"➖ MCP '{shown_name(t['name'])}' ({coord}): not checked: check timed out — "
                     "AgentAvow had no answer after several session starts; it is checked "
                     "again in a week. Scan it on demand at https://agentavow.com/check.")
        return "timed_out"
    cache[t["name"]] = seal_marker({"id": t["id"], "pending_since": since, "tries": tries,
                                    "version": __version__, **last,
                                    **({} if tried else {"held": True})})
    if busy:
        return "busy"
    lines.append(f"⏳ MCP '{shown_name(t['name'])}' ({coord}): still being checked — AgentAvow had "
                 "no answer within this session start's time limit; its answer shows next "
                 "session. Until then its tools run without an answer.")
    return "pending"


def main() -> None:
    started = time.monotonic()
    active = _start_active()
    buf = io.StringIO()  # the hook's one JSON object, held so the update line can join it
    try:
        with contextlib.redirect_stdout(buf):
            _main()
    finally:
        if active is not None:  # wait for it only up to ACTIVE_TIMEOUT from the start
            active.join(max(0.0, ACTIVE_TIMEOUT - (time.monotonic() - started)))
        with contextlib.suppress(Exception):
            _tidy_files(time.time())
        out = buf.getvalue()
        try:
            out = _with_update_nudge(out, time.time())
        except Exception:
            pass  # fail-open: the check's own output goes out unchanged
        try:
            out = _with_install_id_notice(out)
        except Exception:
            pass  # fail-open, as above
        try:
            out = _with_protection_lines(out)
        except Exception:
            pass  # fail-open, as above
        if out:
            sys.stdout.write(out)
            sys.stdout.flush()


def _main() -> None:
    payload = None
    _NOT_READ.clear()
    try:
        payload = json.load(sys.stdin)  # the SessionStart payload: ``cwd`` is the session folder
    except Exception:
        payload = None
    _set_host(payload)
    try:
        payload = normalize_payload(payload, _HOST)
    except Exception:
        pass
    try:
        _set_session_cwd(payload)
    except Exception:
        pass

    try:
        targets = _targets()
    except Exception:
        return
    try:
        deps = _dependency_targets()
    except Exception:
        deps = []
    if not targets and not deps:
        cache = _load_cache()
        clause = _install_clause(cache)
        if clause and _save_cache(cache):
            _print_install_only(clause.strip())
            return
        _show_intro_once()
        return

    cache = _load_cache()
    install_clause = _install_clause(cache)
    started = time.monotonic()
    now = time.time()
    results: dict[str, dict | None] = {}  # id -> verdict, None = unscannable
    lines: list[str] = []
    graded: list[tuple[str, dict]] = []  # (server name, verdict) for the summary line
    pending = timed_out = 0  # servers still being checked / given up on, this session
    waiting: list[str] = []  # servers without an answer because AgentAvow is busy
    turns = 0  # servers asked about, this session
    rechecked: set[str] = set()  # re-checked this start, same answer as before
    _BUSY.clear()
    if _busy_left(cache):  # told to wait, by an earlier start or a background check
        _BUSY.append(0.0)
    for t in sorted(targets, key=lambda t: _last_asked(cache.get(t["name"]), t["id"], now)):
        entry = cache.get(t["name"])
        if _is_cached(entry, t["id"], now):
            continue
        regraded = isinstance(entry, dict) and _drifted(entry)
        refresh = _refresh_only(entry, t["id"], now)
        if t["kind"] == "withheld":
            cache[t["name"]] = t["id"]
            lines.append(f"➖ MCP '{shown_name(t['name'])}' ({t['host']}): not scanned — its URL "
                         "looks like it contains a secret, so it was not sent to AgentAvow.")
            continue
        coord = _target_coord(t)
        if t["id"] not in results:  # the same coordinate under two names scans once
            if _BUSY:
                if _pending(cache, t, entry, now, asked=False, lines=lines, busy=True):
                    waiting.append(t["name"])
                continue
            if time.monotonic() - started > BUDGET:
                # Out of time: not asked this session. Said, not silently skipped.
                state = _pending(cache, t, entry, now, asked=False, lines=lines)
                pending += state == "pending"
                timed_out += state == "timed_out"
                continue
            turns += 1
            try:
                with _budget_ends(started + BUDGET):
                    results[t["id"]] = _scan(t, force=regraded)
            except _UnscannableError:
                results[t["id"]] = None
            except Exception as e:
                if _says_busy(e):
                    _note_busy(e)
                    # It keeps its place and is the first one next time. Refused as the
                    # first one it goes to the back, so it can't hold up all the others.
                    if _pending(cache, t, entry, now, asked=turns == 1, lines=lines, busy=True):
                        waiting.append(t["name"])
                    continue
                slow = _no_answer_yet(e)
                answer = _stored_fallback(t, e, started) if slow else None
                if answer is None:
                    if slow:
                        state = _pending(cache, t, entry, now, asked=True, lines=lines,
                                         counts=getattr(e, "code", None) != 503)
                        pending += state == "pending"
                        timed_out += state == "timed_out"
                    elif not (isinstance(entry, dict) and entry.get("id") == t["id"]
                              and "approved_at" in entry):
                        # AgentAvow unreachable: marked, so the gate knows it could not be
                        # checked (fail-open with a note) rather than never configured.
                        cache[t["name"]] = seal_marker({"id": t["id"], "unreachable_at": now})
                    continue  # fail-open; no answer, so never cached as checked
                results[t["id"]] = answer
        result = results[t["id"]]
        if result is None:
            cache[t["name"]] = seal_marker({"id": t["id"], "retry_after": now + RETRY_UNSCANNABLE})
            lines.append(f"➖ MCP '{shown_name(t['name'])}' ({coord}): not scanned — AgentAvow "
                         "couldn't read it (it may need sign-in).")
            continue
        cache[t["name"]] = _record(t, result, now)
        if refresh and _dval(result) == _dval(entry):
            rechecked.add(t["name"])
            continue  # routine re-check, same answer: nothing to say
        graded.append((t["name"], result))
        changed = ("its skills changed since the last check; re-checked: "
                   if regraded and _skills_drifted(entry) else
                   "its tool definitions changed since the last check; re-checked: "
                   if regraded else
                   f"updated answer (was: {_answer(entry)}): " if refresh else "")
        sandbox = f"; {result['sandbox']}" if result.get("sandbox") else ""
        lines.append(f"{_flag(result)} MCP '{shown_name(t['name'])}' ({coord}): {changed}"
                     f"{_answer(cache[t['name']])}{_skills_clause(result)}{sandbox}.")

    server_lines = len(lines)
    if waiting:
        lines.append(_busy_line(waiting))
    dep_clause = ""
    if deps:
        try:
            dep_lines, dep_graded, throttled, queued = _dep_lines_and_graded(
                cache, deps, now, started)
            lines += dep_lines
            # (Said once: the sentence about the servers covers the dependencies too.)
            dep_clause = _deps_clause(dep_graded, len(deps), throttled and not waiting, queued)
            if throttled and not lines:
                lines.append("➖ dependencies: the AgentAvow API rate-limited this session start; "
                             "checking continues next session.")
        except Exception:
            pass  # fail-open: the dependency pass can never break the server report

    _keep_busy(cache)
    _save_cache(cache)
    try:
        still = _still_connected(cache, targets, graded, rechecked)
    except Exception:
        still = ""
    if not lines:
        if install_clause:
            _print_install_only((install_clause + still).strip())
            return
        message = ""
        try:
            if not deps and not _NOT_READ and _fine_message(cache, targets):
                # The "your N tools" line names the worst server; it governs here.
                if _show_fine_once_a_day(cache, targets, now):
                    return
            elif still and _mark_shown_today(cache, "AgentAvow:" + still, now):
                # A project folder (or a capped read): nothing new, but a connected server
                # reads Do not connect. Said once a day per wording, never left unsaid.
                message = "AgentAvow:" + still
        except Exception:
            pass
        _quiet_context(cache, targets, deps, list(_NOT_READ), message)
        return
    lines += _NOT_READ  # what a cap left unread, named (never silent)

    try:
        elsewhere = _servers_elsewhere(targets)
    except Exception:
        elsewhere = 0
    summary = one_line(_summary(graded, elsewhere, dep_clause, servers_present=bool(targets),
                                server_news=bool(server_lines), pending=pending,
                                timed_out=timed_out, still=still, busy=len(waiting))
                       + install_clause)
    try:
        watch = _session_watch_line(cache, [n for n, _ in graded], deps, now)
    except Exception:
        watch = None
    if watch:
        summary += "\n" + watch
    try:
        earlier = _previously_graded(cache, targets, deps, lines)
    except Exception:
        earlier = []
    if earlier:
        lines.append("Checked at an earlier session start (unchanged since):")
        lines += earlier
    context = (
        "AgentAvow pre-check · new MCP servers and direct dependencies checked before you "
        "rely on them.\n"
        "The user has NOT seen this (hook output is not displayed to them). At the very "
        "start of your first reply in this session, before anything else, tell them in one "
        f"or two lines: \"{summary}\" Then carry on with whatever they asked. If they want "
        "details, use the lines below; do not repeat the summary in later replies.\n"
        + "\n".join(one_line(ln) for ln in lines)
        + "\n" + _LEGEND + " Full reports: https://agentavow.com/check"
    )
    try:
        _mark_named_in(summary, cache, targets, now)
    except Exception:
        pass
    print(json.dumps({
        "systemMessage": summary,
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": context,
        }
    }))


if __name__ == "__main__":
    main()
