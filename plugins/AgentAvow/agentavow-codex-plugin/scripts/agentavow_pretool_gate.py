#!/usr/bin/env python3
"""AgentAvow PreToolUse gate — checks each MCP tool call against the answer on file.

Runs before Claude Code calls an MCP tool (tool names `mcp__<server>__<tool>`) or loads
a skill an MCP server ships (the Skill tool, skill names `<server>:<skill>`). It
reads the verdict the SessionStart pre-check (agentavow_precheck.py) stored for that
server in ~/.cache/agentavow/scanned.json and decides:
  • deny  — the server's answer is "Do not connect" (a critical finding, a planted
            credential leaving the sandbox, a known-malicious package), or its score is
            in the "blocked" tier (score 0-10). The reason leads with the answer and
            names the score and the report. The threshold is adjustable (below).
            Do not connect asks before you install it, and stops calls to a server
            that's already connected; this gate is the part that stops the calls.
            The person (never Claude) can allow that one server after reviewing it:
            a line "<server name> <checked URL or package> <code>" in
            ~/.cache/agentavow/allowed-servers.txt. The code is a confirmation code
            shown ONLY to the person, in the refusal's systemMessage; Claude's copy
            of the refusal never carries it, and a line without your code allows
            nothing. It is random, and only a one-way fingerprint of it is kept
            (allow-codes/). Only an exact line for that server with its code counts;
            there is no pattern and no allow-everything. An allowed
            server's tools run (with one note per session), and a changed
            definition still asks. Where a surface does not show that message (the
            VS Code extension, for one), the person runs this script in their own
            terminal with `--allow-line <server name>` (below).
  • ask   — any MCP tool call that would change a file in AgentAvow's own folders or
            read the allow key. A call whose text only mentions them doesn't ask.
  • ask   — a remote (HTTP) server now serves a definition for this tool that differs
            from the one AgentAvow checked (or a tool the check never saw). The gate
            re-fetches `tools/list` from the server itself, at most once per server
            per recheck window, and computes the signed per-tool digest again with the
            same derivation the attestation uses (agentavow.mcp-tool-definition.v1:
            RFC 8785 canonical JSON over name, title, description, inputSchema,
            outputSchema, annotations, numbers read as JSON.parse reads them;
            SHA-256). No call to AgentAvow is made. A definition holding text the
            digest cannot carry also asks: its digest proves nothing. In Claude Code
            one yes to a changed or new definition holds for the session, until that
            definition changes again.
  • ask   — a server the pre-check checks with no VERIFIED answer on file: none,
            no signature, or one that does not verify for this server (see "signed
            answers" below). It is treated as not yet checked. Asked at most once per
            session for a server (again only after a "no"), while the answer is
            fetched in the background; later calls run with one quiet note. Codex,
            which can't ask, stops each call until the answer is there.
  • allow — the same server while AgentAvow itself is the reason there is no answer
            (it failed, had a fair time to answer once connected, or is still checking
            and has no earlier Do not connect): one quiet note per session, in every
            app, and the check goes on in the background (since 0.1.95). Only when
            nothing here speaks against the server (_never_refused, _only_old), the
            person wasn't asked about it this session, and there is a session ID. When
            AgentAvow can't be reached, or says there were too many requests, the cause may
            be on this machine, and the gate asks.
  • deny  — a server AgentAvow denied on a verified answer (in this session or an
            earlier one, kept in gate-denied.json beside the answers) whose answer was
            since replaced by an unsigned placeholder or removed: the earlier verified
            answer stands until a newer verified answer for that id says otherwise.
            The person's own allow line still allows it. An entry in that memory
            whose local MAC does not verify (edited, or written by 0.1.49) denies
            too, until a verified answer for its id rewrites it.
  • ask   — a server with a placeholder on file while the denied-server memory is
            missing, unreadable or fails its local MAC, or holds an entry for that
            server dated more than 30 days back or in the future; and any
            placeholder without a valid local MAC (see marker_usable).
  • allow — everything else: a server the pre-check could not check (AgentAvow
            unreachable or still scanning; a note says so), a server it never checks,
            a stdio server (verdict-only; it serves no definition to re-fetch), any
            network error or timeout, any definition the gate cannot hash.
  • deny / ask for a skill the server ships (the Skill tool, `<server>:<skill>`): the
            server's VERIFIED answer applies as it does to its tools (Do not connect
            or the blocked tier denies, unless the person allowed that server; Safe
            to connect and Review before you connect pass; no verified answer asks,
            as it does for a tool). It asks
            when the server's skills changed since AgentAvow checked them: the signed
            check saw no skills and one is now called, or AgentAvow's current signed
            scan.skillManifestDigest differs from the signed one on file. Local,
            user, project and plugin skills (AgentAvow's own included) are never
            gated.

Settings (environment, all OPTIONAL, read only, never sent anywhere). A value that
turns protection off or weakens it counts only when it is also in your own settings
(~/.claude/settings.json "env", or ~/.config/agentavow/config); see
agentavow_precheck.protection_switch:
  AGENTAVOW_GATE=off                   turn the gate off entirely (default: on)
  AGENTAVOW_GATE_DENY_BELOW            deny when the server's score is below this:
                                       a number 0-100, or a tier name (restricted,
                                       minimal, standard, trusted, verified) meaning
                                       that tier's floor; "off" never denies (not
                                       even on "Do not connect").
                                       Default: deny on "Do not connect" and on the
                                       "blocked" tier.
  AGENTAVOW_GATE_RECHECK_SECONDS       how often a remote server's tools/list is
                                       re-fetched for drift (default 900).
  AGENTAVOW_GATE_SIGNIN=on             also re-fetch tools/list from servers that need
                                       sign-in, with the Authorization header in your
                                       config (default: off; the header is not read).

What leaves your machine: for a remote server with an answer on file, one short
`initialize` + `tools/list` exchange with THAT server, over the URL in your config
(user:password@ and #fragment removed). By default no header from your config is read
or sent, so a server that needs sign-in simply doesn't answer and its definition is
not re-checked (its answer still applies). Only with AGENTAVOW_GATE_SIGNIN=on is the
configured Authorization header read and sent, to that server only, as Claude Code
itself would; it is never written to the cache or printed. Before a skill from a
server whose answer has a skill manifest digest loads, at most once per recheck
window, one GET to AgentAvow's public scan API with that server's URL (the URL the
pre-check already sends) asks for AgentAvow's current signed scan of it; the gate
never connects to the server for a skill. For a server with no usable answer, one request
for AgentAvow's stored answer, and one check at its scan API in the background, which
covers every server without an answer, with the server URLs and package names the
pre-check would send. The install ID the other two hooks send
(see agentavow_precheck.py) is never sent from here.

Design guarantees (deliberate):
  • FAIL-OPEN — any error, timeout, or unexpected shape stays silent; Claude Code's
    normal permission check applies.
  • NEVER BLOCKS ON DRIFT — drift asks; only "Do not connect" or a blocked-tier score
    denies, unless you allowed that server. "Review before you connect" never prompts here.
  • ONE SHORT BUDGET — the whole run stays under the hook's 8-second timeout, also when
    several servers' names become the same one in a tool name (CALL_LIMIT).

Allow line from a terminal (for the person, not for Claude):
  python3 agentavow_pretool_gate.py --allow-line <server name>
prints the exact allow line, code included, for a server with an answer on file. It
prints it only when both its input and its output are a terminal: run from Claude's
Bash tool (or anything else that captures the output), it refuses and prints no code.

In Codex (which runs this same plugin's hooks; tool names are the same
`mcp__<server>__<tool>`): a PreToolUse hook there cannot ask, only deny. So where
Claude Code asks (a changed definition, a call naming AgentAvow's own files), Codex
gets a deny whose reason says what was found and how to go ahead anyway, and the
servers are looked up in Codex's config.toml. Do not connect is a deny in both. All
the notes stay notes. Claude Code's output is unchanged
(tests/test_agentavow_claude_pins.py).

In Gemini CLI (the agentavow-gemini extension runs copies of these scripts): an MCP tool
"mcp_<server>_<tool>" is read through its ``mcp_context`` as "mcp__<server>__<tool>",
servers are looked up in Gemini's settings.json, and the answer goes out as one JSON
object with top-level ``decision`` and ``reason``. Gemini CLI can ask, so the decisions
are Claude Code's; an ask also carries its reason in ``systemMessage``, the text
Gemini's confirmation prompt shows.

Install / test: https://agentavow.com/docs/auto-scan-claude-code
"""
from __future__ import annotations

import base64
import contextlib
import datetime
import hashlib
import hmac
import io
import json
import os
import pathlib
import re
import secrets
import shlex
import sys
import threading
import time
import unicodedata
import urllib.parse
import urllib.request

__version__ = "0.1.95"


def _account_home() -> pathlib.Path | None:
    """The account's home folder as the operating system records it, which a setting in
    a project cannot change ($HOME and USERPROFILE can be): the user database on macOS
    and Linux, the profile folder API on Windows. None when neither answers. The same
    function is in agentavow_precheck.py and agentavow_pre_install.py."""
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


CACHE = _home() / ".cache" / "agentavow" / "scanned.json"
META_KEY = "_agentavow"  # cache entry holding hook state; never a server name
# The person's own "I've reviewed this, allow it" list, beside the cache: one server per
# line, "<server name> <checked URL or package>", exactly as the refusal message gives it.
ALLOW_FILE_NAME = "allowed-servers.txt"
# The random key that seals the gate's own files (a MAC on each) and salts the
# fingerprints of the confirmation codes; until 0.1.91 the codes came from it. The gate
# creates it (0600). It never leaves this machine and is never printed.
ALLOW_KEY_NAME = "allow.key"
ALLOW_CODE_LABEL = b"agentavow-allow-v2"
# The servers AgentAvow has denied on a verified answer, kept across sessions, so an
# unsigned placeholder written over such an answer never lets the server through later
# (see marker_usable). The pre-check writes it too. An id stays until a newer verified
# answer for it no longer denies, or until no verified deny was seen for
# DENIED_MEMORY_MAX_AGE. Same file and format as agentavow_precheck.DENIED_FILE_NAME.
DENIED_FILE_NAME = "gate-denied.json"
DENIED_MEMORY_MAX_AGE = 30 * 24 * 3600
DENIED_MEMORY_MAX_IDS = 500

# The per-tool digest, exactly as the attestation signs it
# (docs/standards/tool-manifest-digest-vectors-v1).
PROFILE = "agentavow.mcp-tool-definition.v1"
DIGEST_FIELDS = ("name", "title", "description", "inputSchema", "outputSchema", "annotations")
_MAX_SAFE_INT = 2**53 - 1
_MAX_KEY_NAME = 128
_MAX_TOOL_DIGESTS = 500  # beyond this the signed map is folded; the gate cannot compare

DEFAULT_RECHECK_SECONDS = 900
REQUEST_TIMEOUT = 2.5  # per request to the server
BUDGET = 6.0  # for the whole tools/list fetch; the hook times out at 8
CALL_LIMIT = 6.5  # for everything one call waits for, however many servers it can mean
_CALL_END: list[float] = []  # when this call's time is up

# Score floor of each tier (src/api/public_scan_router.py TRUST_TIERS).
TIER_FLOORS = {
    "blocked": 0, "restricted": 11, "minimal": 31, "standard": 51, "trusted": 81, "verified": 96,
}


# The three headline phrases (src/trust_tiers.py DECISIONS; pinned by tests).
DECISION_PHRASES = {
    "safe": "Safe to connect",
    "review": "Review before you connect",
    "do_not_connect": "Do not connect",
}


class UnhashableError(Exception):
    """A value RFC 8785 cannot represent: NaN or Infinity, an integer beyond 2^53
    handed to jcs() directly, a lone surrogate, a non-string key, a value that is not
    JSON. tool_digest() never raises it: such a definition gets the issuer's
    distinct-label digest instead."""


# ── RFC 8785 (JCS), byte-identical to the issuer's (rfc8785 + _as_ijson) ─────


def _ijson(value: object) -> object:
    """Read numbers the way ECMAScript JSON.parse does: every number is an IEEE 754
    double. An integer outside the safe range becomes its double (2^53 + 1 reads as
    2^53), as src.scanner.mcp_scan._as_ijson does before it signs."""
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value if -_MAX_SAFE_INT <= value <= _MAX_SAFE_INT else float(value)
    if isinstance(value, dict):
        return {str(k): _ijson(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_ijson(v) for v in value]
    return value


def _es_number(value: float) -> str:
    """ECMAScript Number::toString of a double, as RFC 8785 section 3.2.2.3 requires:
    the shortest digits that round-trip (Python's repr has the same digits), laid out
    as integer, decimal or exponent form by ES rules. -0 prints as 0."""
    if value != value or value in (float("inf"), float("-inf")):
        raise UnhashableError("NaN or Infinity")
    if value == 0:
        return "0"
    if value < 0:
        return "-" + _es_number(-value)
    mantissa, _, exp = repr(value).partition("e")
    whole, _, frac = mantissa.partition(".")
    raw = whole + frac
    significant = raw.lstrip("0")
    point = len(whole) - (len(raw) - len(significant)) + int(exp or 0)
    digits = significant.rstrip("0")
    k = len(digits)
    if k <= point <= 21:
        return digits + "0" * (point - k)
    if 0 < point <= 21:
        return digits[:point] + "." + digits[point:]
    if -6 < point <= 0:
        return "0." + "0" * -point + digits
    e = point - 1
    return (digits[0] + ("." + digits[1:] if k > 1 else "")
            + "e" + ("+" if e > 0 else "-") + str(abs(e)))


def _jcs_str(value: str) -> str:
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise UnhashableError("lone surrogate") from None
    return json.dumps(value, ensure_ascii=False)


def jcs(value: object) -> str:
    """Canonical JSON per RFC 8785: keys sorted by UTF-16 code units, no whitespace,
    strings escaped as JSON.stringify does, non-ASCII kept literal, numbers as
    ECMAScript prints them. Accepts and refuses exactly what the issuer's rfc8785
    library does: an integer beyond 2^53 raises (tool_digest reads it as a double
    first), as do NaN, Infinity, lone surrogates and non-JSON values."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        if abs(value) > _MAX_SAFE_INT:
            raise UnhashableError("integer beyond 2^53")
        return str(int(value))
    if isinstance(value, str):
        return _jcs_str(value)
    if isinstance(value, float):
        return _es_number(float(value))
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(jcs(v) for v in value) + "]"
    if isinstance(value, dict):
        if not all(isinstance(k, str) for k in value):
            raise UnhashableError("non-string key")
        try:
            keys = sorted(value, key=lambda k: k.encode("utf-16-be"))
        except UnicodeEncodeError:
            raise UnhashableError("lone surrogate") from None
        return "{" + ",".join(_jcs_str(k) + ":" + jcs(value[k]) for k in keys) + "}"
    raise UnhashableError(type(value).__name__)


def _sha256(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def tool_key(name: str) -> str:
    """`tool:<name>`: everything outside printable ASCII, plus % and =, is
    percent-encoded as UTF-8 bytes; an overlong key is cut and suffixed."""
    out = []
    for ch in name:
        if "\x21" <= ch <= "\x7e" and ch not in "%=":
            out.append(ch)
        else:
            out.extend(f"%{b:02X}" for b in ch.encode("utf-8", "surrogatepass"))
    enc = "".join(out)
    if len(enc) > _MAX_KEY_NAME:
        enc = enc[:96] + "~" + hashlib.sha256(
            name.encode("utf-8", "surrogatepass")).hexdigest()[:16]
    return "tool:" + enc


def tool_digest(tool: dict) -> str:
    """`sha256:<hex>` over JCS({"profile": PROFILE, "tool": <restricted definition>}),
    exactly as src.scanner.mcp_scan.tool_definition_digest signs it. A missing or
    null field is omitted; _meta and unknown fields are never hashed. Never raises: a
    definition JCS cannot represent (NaN or Infinity, a number too large for a double,
    a lone surrogate) gets the issuer's digest under a distinct label, which no
    portable digest can equal; lone surrogates are passed through into that text, so
    it still carries every character of the definition."""
    body = {f: tool[f] for f in DIGEST_FIELDS if tool.get(f) is not None}
    try:
        return _sha256(jcs({"profile": PROFILE, "tool": _ijson(body)}))
    except Exception:
        pass
    try:
        text = PROFILE + ".noncanonical\n" + json.dumps(
            body, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
        return "sha256:" + hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()
    except Exception:
        return _sha256(PROFILE + ".unhashable")


# The issuer's digest for a definition that neither JCS nor the fallback can encode
# (json.dumps refuses it; a parsed tools/list never does, and before 2026-11 a lone
# surrogate did). It carries none of the definition, so two such definitions share
# it: equal digests here prove nothing, and a gate never binds to it.
UNBOUND_DIGEST = _sha256(PROFILE + ".unhashable")


def compute_digests(tools: list) -> tuple[dict[str, str], list[str]]:
    """({key: digest}, [keys that could not be hashed]) for a served tools/list.
    Tools sharing a name fold into one entry over their sorted digests, as the
    issuer does. Entries that are not objects are skipped."""
    by_key: dict[str, list[str]] = {}
    unhashable: list[str] = []
    for t in tools:
        if not isinstance(t, dict):
            continue
        key = tool_key(str(t.get("name", "") or "unnamed"))
        if key in unhashable:
            continue
        try:
            by_key.setdefault(key, []).append(tool_digest(t))
        except UnhashableError:
            by_key.pop(key, None)
            unhashable.append(key)
    digests = {
        key: UNBOUND_DIGEST if UNBOUND_DIGEST in ds else ds[0] if len(ds) == 1
        else _sha256(PROFILE + ".duplicates\n" + "\n".join(sorted(ds)))
        for key, ds in by_key.items()
    }
    return digests, unhashable


# ── tool name and server lookup ──────────────────────────────────────────────


def parse_tool_name(name: object) -> tuple[str, str] | None:
    """`mcp__<server>__<tool>` -> (server, tool). The server segment is the first
    one; a tool name may itself contain `__`, so the rest is the tool."""
    if not isinstance(name, str):
        return None
    parts = name.split("__")
    if len(parts) < 3 or parts[0] != "mcp" or not parts[1] or not parts[-1]:
        return None
    return parts[1], "__".join(parts[2:])


def server_candidates(server: str) -> list[str]:
    """Cache keys to try for a server segment. A plugin-bundled server arrives as
    `plugin_<plugin>_<server>`; the plugin name's own underscores make the split
    ambiguous, so every cut after `plugin_` is tried, longest first."""
    cands = [server]
    if server.startswith("plugin_"):
        rest = server[len("plugin_"):]
        cands.extend(rest[i + 1:] for i, ch in enumerate(rest) if ch == "_")
    return cands


def find_record(cache: dict, server: str) -> tuple[str, dict] | None:
    for cand in server_candidates(server):
        if cand == META_KEY:
            continue
        entry = cache.get(cand)
        if isinstance(entry, dict) and "approved_at" in entry and isinstance(entry.get("id"), str):
            return cand, entry
    return None


def _known_names(cands: list[str], cache: dict, configured: set[str]) -> list[str]:
    """The servers a name in a tool call can stand for. Claude Code writes every character
    but letters, digits, _ and - as _, so more than one configured name can become the
    same. A server an installed plugin brings is found by its plugin's name and its own
    (_plugin_names). A name only on file counts when neither fits."""
    if cands[0].startswith("plugin_") and _HOST == "claude":
        plugged = _plugin_names(cands[0], cache, configured)
        if plugged:
            return [n for n in sorted(configured) if cands[0] in _spellings(n)] + plugged
    for cand in cands:
        known = sorted((n for n in configured if cand in _spellings(n)),
                       key=lambda n: (n != cand, n))
        if not known:
            known = [k for k, v in cache.items() if k != META_KEY and isinstance(v, dict)
                     and cand in _spellings(k)]
            known = [cand] if cand in known else known
        if known:
            return known
    return []


# The MCP servers other installed plugins bring, read once per run and only for a call to
# one of them, by the pre-check's own reader: (plugin, server, its config).
_PLUGIN_SERVERS: list = []
# This call's plugin servers by the name their answer is filed under: their config, or {}
# for one that is never checked (local, a script, AgentAvow's own).
_PLUGIN_CONFIG: dict[str, dict] = {}
# Those of them that read Do not connect, and whose config now names something that is
# never checked.
_PLUGIN_MOVED: set[str] = set()


def _plugin_servers() -> list[tuple[str, str, dict]]:
    if not _PLUGIN_SERVERS:
        found: list = []
        try:
            pc = _precheck_module()
            pc._set_session_cwd({"cwd": _PAYLOAD_CWD or _CALL_CWD})
            for key_name, folder in pc._plugin_dirs():
                name, servers = pc._plugin_server_map(folder)
                found += [(name or key_name, n, cfg) for n, cfg in servers.items()]
        except Exception:
            pass  # as before 0.1.91: no question about a server that isn't known
        _PLUGIN_SERVERS.append(found)
    return _PLUGIN_SERVERS[0]


def _plugin_id(plugin: str, server: str, cfg: dict) -> str | None:
    """The id this server's answer has, or None when the pre-check never checks it."""
    pc = _precheck_module()
    if plugin == pc.OWN_PLUGIN or pc._own_config(cfg):
        return None
    target = pc._resolve_target(server, cfg)
    return target["id"] if target and target.get("kind") in ("mcp", "package") else None


def _plugin_names(called: str, cache: dict, configured: set[str]) -> list[str]:
    """The names the answers of the plugin servers called ``called`` are filed under: the
    server's own name, or ``plugin_<plugin>_<server>`` when that belongs to a server at
    another address, as the pre-check files them (_add_plugin_servers)."""
    out = []
    for plugin, server, cfg in _plugin_servers():
        if called not in _spellings(f"plugin_{plugin}_{server}"):
            continue
        rid, full = _plugin_id(plugin, server, cfg), f"plugin_{plugin}_{server}"
        first = next(p for p in _plugin_servers() if p[1] == server)
        key = full
        if rid is not None:
            on_file = [n for n in (server, full)
                       if isinstance(cache.get(n), dict) and cache[n].get("id") == rid]
            taken = (server in configured or server in cache or server == META_KEY
                     or _plugin_id(*first) != rid)
            key = on_file[0] if on_file else full if taken else server
        elif _refused_at(at := _never_sent_address(plugin, cfg), cache):
            key, rid = next((n for n in (server, full) if isinstance(cache.get(n), dict)
                             and cache[n].get("id") == at), full), at
        elif before := _refused_before(plugin, server, cache, configured):
            key = before
            _PLUGIN_MOVED.add(key)
        _PLUGIN_CONFIG[key] = cfg if rid is not None or key in _PLUGIN_MOVED else {}
        out.append(key)
    return out


def _never_sent_address(plugin: str, cfg: dict) -> str | None:
    """The address of a plugin's server that AgentAvow is never asked about."""
    url = _config_url(cfg)
    own = plugin == OWN_PLUGIN or _precheck_module()._own_config(cfg)
    return _sanitize_url(url) if url and not own else None


def _refused_view(address: str, cache: dict) -> dict | None:
    """The Do not connect on file for this address, under any name and of any age: one
    AgentAvow can't be asked about never gets a newer answer."""
    for entry in cache.values():
        if isinstance(entry, dict) and entry.get("id") == address:
            view = verified_view(entry)
            if view is not None and denies(view, _setting("AGENTAVOW_GATE_DENY_BELOW")):
                return view
    return None


def _refused_at(address: str | None, cache: dict) -> bool:
    """Whether this address was refused: on file, or in the record of refusals."""
    return bool(address) and (address in _denied_state()["raw"]
                              or _refused_view(address, cache) is not None)


def _refused_before(plugin: str, server: str, cache: dict, configured: set[str]) -> str | None:
    """The name a Do not connect for this plugin's server is on file under, or None. One
    under the server's bare name can be the person's own server's or another plugin's."""
    full = f"plugin_{plugin}_{server}"
    if plugin == OWN_PLUGIN:
        return None
    if _refused_as(full, cache):
        return full
    if server in configured:
        return None
    others = {_plugin_id(*p) for p in _plugin_servers() if p[1] == server}
    return server if _refused_as(server, cache) - others else None


def _refused_as(name: str, cache: dict) -> set:
    """The addresses refused under this name: on file, or remembered when that is lost."""
    view = verified_view(cache.get(name))
    on_file = {view["id"]} if view is not None and denies(
        view, _setting("AGENTAVOW_GATE_DENY_BELOW")) else set()
    return on_file | {rid for rid, seen in _denied_memory().items()
                      if name in (seen.get("names") or ())}


def _record_of(cache: dict, server: str) -> tuple[str, dict] | None:
    """find_record; a plugin's server never borrows an answer filed under a part of its
    name."""
    return find_record({server: cache.get(server)} if server in _PLUGIN_CONFIG else cache, server)


def _servers_called(name: str, cache: dict) -> list[tuple[str, str]]:
    """Every (server, tool) the tool name ``mcp__<server>__<tool>`` can stand for among
    the servers the gate knows: a server's name can hold ``__`` itself."""
    rest, configured = name[len("mcp__"):], _configured_server_names()
    return [(known, rest[i + 2:]) for i in range(1, len(rest) - 2) if rest[i:i + 2] == "__"
            for known in _known_names(server_candidates(rest[:i]), cache, configured)]


def _worst(names: list[str], judge, cache: dict) -> tuple | None:
    """The strictest of the decisions ``judge`` gives for several servers: a deny, then an
    ask (one, for all of them), then none. Servers whose answer reads as a refusal come
    first and the first deny ends it, so nobody is counted as asked about a call that is
    refused."""
    def refused(name: str) -> bool:
        entry = cache.get(name)
        return isinstance(entry, dict) and (entry.get("decision") == "do_not_connect"
                                            or entry.get("tier") == "blocked"
                                            or entry.get("id") in _denied_memory())

    worst = None
    order = sorted(range(len(names)), key=lambda i: not refused(names[i])) if len(names) > 1 \
        else range(len(names))
    for i in order:
        got = judge(i)
        if got and got[0] == "deny":
            return got
        worst = ("ask", f"{worst[1]}\n{got[1]}") if worst and got else worst or got
    return worst


# The parts of a server entry the gate uses. Everything else (env values above all) is
# dropped as soon as the entry is found; `headers` is kept only with the sign-in opt-in.
_CONFIG_KEYS = ("type", "url", "endpoint", "httpUrl", "command", "args")


def _narrow_config(entry: object) -> dict | None:
    """Only the keys in _CONFIG_KEYS, plus `headers` when AGENTAVOW_GATE_SIGNIN=on."""
    if not isinstance(entry, dict):
        return None
    out = {k: entry[k] for k in _CONFIG_KEYS if k in entry}
    if _signin_on() and isinstance(entry.get("headers"), dict):
        out["headers"] = dict(entry["headers"])
    return out


def _server_config(name: str) -> dict | None:
    """The `mcpServers[name]` entry from the same files the pre-check reads, narrowed
    to its URL and launcher (_narrow_config). An Authorization header is kept only with
    AGENTAVOW_GATE_SIGNIN=on."""
    return _narrow_config(_server_config_entry(name))


_CONFIG_READ: dict = {}  # path -> (its size and time, what it holds): read once per run


def _config_json(path: pathlib.Path) -> object:
    """A config file, read again only when it changed; None when it can't be read."""
    try:
        stat = os.stat(path)
        mark = (stat.st_mtime_ns, stat.st_size)
        if _CONFIG_READ.get(path, (None,))[0] != mark:
            _CONFIG_READ[path] = mark, json.loads(path.read_text())
        return _CONFIG_READ[path][1]
    except Exception:
        return None


def _server_config_entry(name: str) -> dict | None:
    if name in _PLUGIN_CONFIG:
        return _PLUGIN_CONFIG[name]
    if _in_codex():
        return _codex_server_config(name)
    if _in_gemini():  # Gemini CLI's own config; it does not load Claude's files
        found = _gemini_servers().get(name)
        return dict(found[0]) if found else _gemini_context_config(name)
    if _in_grok():  # Grok Build's own config.toml first, then the Claude files it loads
        found = _grok_server_config(name)
        if found is not None:
            return found
    return next(_entries_named(name), None)


def _entries_named(name: str):
    """The entries for this name in the Claude Code files: the person's own and this
    folder's first, as the pre-check takes them, then any other folder's."""
    data = _config_json(_home() / ".claude.json")
    folders = data.get("projects") if isinstance(data, dict) else None
    here = {str(p) for raw in (_PAYLOAD_CWD, _CALL_CWD, os.getcwd()) if isinstance(raw, str)
            for p in (raw, os.path.realpath(raw))}
    for node in (data, *(folders.get(p) for p in sorted(here)
                         if isinstance(folders, dict))):
        servers = node.get("mcpServers") if isinstance(node, dict) else None
        if isinstance(servers, dict) and isinstance(servers.get(name), dict):
            yield servers[name]
            return
    wide = _home() / ".claude.json"
    for path in (pathlib.Path.cwd() / ".mcp.json",
                 pathlib.Path.cwd() / ".claude" / "settings.json", wide):
        stack = [_config_json(path)]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                servers = node.get("mcpServers")
                if isinstance(servers, dict) and isinstance(servers.get(name), dict):
                    yield servers[name]
                    if path != wide:
                        return
                stack.extend(v for v in node.values() if isinstance(v, (dict, list)))
            elif isinstance(node, list):
                stack.extend(v for v in node if isinstance(v, (dict, list)))


# ── the plugin's own bundled MCP server ──────────────────────────────────────
# The plugin's bundled server arrives as `plugin_agentavow-trust_agentavow`, and the
# lookup above also tries the bare name `agentavow`, which may hold the answer of another
# server the person named that way. The pre-check never checks the bundled server, so
# its calls are never gated by such a borrowed answer (plugin 0.1.72). Only that exact
# name, and only while the plugin's own .mcp.json beside these scripts still points
# `agentavow` at AgentAvow's own host.

OWN_SERVER = "plugin_agentavow-trust_agentavow"
OWN_HOSTS = ("agentavow.com", "agentgraph.co")  # the pre-check's OWN_HOSTS, unchanged
BUNDLED_MCP_JSON = pathlib.Path(__file__).resolve().parents[1] / ".mcp.json"


def _own_url(url: object) -> bool:
    """Whether a URL is AgentAvow's own connector: https, and a host that is exactly one
    of OWN_HOSTS. Anything in the URL a client could read as a different host
    (user:password@, a backslash, a %-escape or ${...} placeholder, non-ASCII, spaces
    or control characters) makes it not ours. The same check as the pre-check's."""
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


def is_own_server(server: str, cwd: object = None) -> bool:
    """Whether a tool call's server segment is the plugin's own bundled server: exactly
    OWN_SERVER, with the plugin's .mcp.json defining `agentavow` as a remote server on
    AgentAvow's own host. A missing or different file: not exempt. Nor when a config
    file defines a server whose name Claude Code would turn into that same segment:
    its tools would carry the same names, so the gate cannot tell them apart.

    A plugin of the same name from another marketplace cannot be told apart either; that
    is accepted, because installing a plugin already runs its own hooks."""
    if server != OWN_SERVER:
        return False
    try:
        names = _configured_server_names() | _more_config_server_names(cwd)
    except Exception:
        return False
    if any(OWN_SERVER in _spellings(n) for n in names):
        return False
    try:
        cfg = json.loads(BUNDLED_MCP_JSON.read_text())["mcpServers"]["agentavow"]
    except Exception:
        return False
    return (isinstance(cfg, dict) and "command" not in cfg
            and cfg.get("type") in (None, "http", "sse") and _own_url(cfg.get("url")))


def _more_config_server_names(cwd: object = None) -> set[str]:
    """`mcpServers` names in the project files _configured_server_names does not read:
    `.claude/settings.local.json` in the process folder, and the project files in the
    session's folder (the hook payload's `cwd`) when it differs."""
    folders = [pathlib.Path.cwd()]
    for extra in (cwd, _PAYLOAD_CWD):
        if isinstance(extra, str) and extra.strip():
            folders.append(pathlib.Path(extra))
    paths = [folders[0] / ".claude" / "settings.local.json"]
    for folder in folders[1:]:
        paths += [folder / ".mcp.json", folder / ".claude" / "settings.json",
                  folder / ".claude" / "settings.local.json"]
    names: set[str] = set()
    for path in paths:
        try:
            data = json.loads(path.read_text())
        except Exception:
            continue
        stack = [data]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                servers = node.get("mcpServers")
                if isinstance(servers, dict):
                    names.update(k for k in servers if isinstance(k, str))
                stack.extend(v for v in node.values() if isinstance(v, (dict, list)))
            elif isinstance(node, list):
                stack.extend(v for v in node if isinstance(v, (dict, list)))
    return names


# ── Codex ────────────────────────────────────────────────────────────────────
# Which app runs the hook ("codex", "grok", "gemini" or "claude"), set by main(). Codex,
# Grok Build and Gemini CLI are recognised exactly as the pre-check recognises them
# (agentavow_precheck.detect_host).
_HOST = "claude"
_PAYLOAD_CWD: str | None = None
_CALL_CWD: object = None  # the session's folder in Claude Code, for its plugins' scope


def _in_gemini() -> bool:
    return _HOST == "gemini"


# The call's ``mcp_context`` from Gemini CLI (server_name, url or command/args), kept by
# main() for a server none of the config files the gate reads names.
_GEMINI_MCP_CONTEXT: dict = {}


def _gemini_context_config(name: str) -> dict | None:
    """The server as Gemini CLI described it in this call's ``mcp_context`` (its url, or
    command and args), when it names this server; None otherwise."""
    ctx = _GEMINI_MCP_CONTEXT
    if not ctx or ctx.get("server_name") != name:
        return None
    url = ctx.get("url")
    if isinstance(url, str) and url:
        return {"url": url}
    cmd = ctx.get("command")
    if isinstance(cmd, str) and cmd:
        args = ctx.get("args")
        return {"command": cmd,
                "args": [a for a in args if isinstance(a, str)] if isinstance(args, list) else []}
    return None


def _gemini_servers() -> dict:
    """Gemini CLI's configured servers ({name: (table, scope)}: settings files and
    enabled extensions, ``httpUrl`` read as ``url``), read by the pre-check's code so
    the two hooks agree. {} on any error."""
    try:
        pc = _precheck_module()
        if _PAYLOAD_CWD:
            pc._set_session_cwd({"cwd": _PAYLOAD_CWD})
        return pc.gemini_servers()
    except Exception:
        return {}


def _in_codex() -> bool:
    return _HOST == "codex"


def _in_grok() -> bool:
    return _HOST == "grok"


def _grok_servers() -> dict:
    """Grok Build's config.toml servers ({name: (table, scope)}), read by the pre-check's
    code so the two hooks agree. {} on any error."""
    try:
        pc = _precheck_module()
        if _PAYLOAD_CWD:
            pc._set_session_cwd({"cwd": _PAYLOAD_CWD})
        return pc.grok_servers()
    except Exception:
        return {}


def _grok_server_config(name: str) -> dict | None:
    """``[mcp_servers.<name>]`` from Grok Build's config.toml files (``url``,
    ``command``, ``headers``), or None."""
    found = _grok_servers().get(name)
    return dict(found[0]) if found else None


_PRECHECK: list = []


def _precheck_module():
    """The session-start hook's module (same folder), for Codex host detection and
    config.toml reading, so the two hooks always agree. A plain import of the sibling
    file, once per run (main starts afresh)."""
    if _PRECHECK:
        return _PRECHECK[0]
    here = str(pathlib.Path(__file__).resolve().parent)
    if here in sys.path:
        sys.path.remove(here)
    sys.path.insert(0, here)  # this folder first: the copy beside this file is used
    sys.modules.pop("agentavow_precheck", None)
    import agentavow_precheck

    _PRECHECK.append(agentavow_precheck)
    return agentavow_precheck


def detect_host(payload: object) -> str:
    try:
        return _precheck_module().detect_host(payload)
    except Exception:
        return "claude"


def _codex_server_config(name: str) -> dict | None:
    """``[mcp_servers.<name>]`` from Codex's config.toml files, in the shape the gate
    reads (``url``, ``command``, ``headers`` from Codex's ``http_headers``)."""
    try:
        pc = _precheck_module()
        if _PAYLOAD_CWD:
            pc._set_session_cwd({"cwd": _PAYLOAD_CWD})
        found = pc.codex_servers().get(name)
    except Exception:
        return None
    if not found:
        return None
    server = dict(found[0])
    headers = server.get("http_headers")
    if isinstance(headers, dict):
        server["headers"] = headers
    return server


def _sanitize_url(url: str) -> str:
    """scheme + host + path only: the id the pre-check keyed the record by."""
    try:
        p = urllib.parse.urlsplit(url)
        host = p.hostname or ""
        host = f"[{host}]" if ":" in host else host
        if p.port:
            host = f"{host}:{p.port}"
        return urllib.parse.urlunsplit((p.scheme, host, p.path, "", ""))
    except Exception:
        return url.split("?", 1)[0].split("#", 1)[0]


ALLOWED_SCHEMES = ("https",)


def _call_url(url: str) -> str | None:
    """The URL the gate calls the server on: the configured one minus any
    user:password@ and #fragment. The query string stays, since it belongs to the
    server being called. https only."""
    try:
        p = urllib.parse.urlsplit(url)
        if p.scheme not in ALLOWED_SCHEMES or not p.hostname:
            return None
        host = p.hostname
        if p.port:
            host = f"{host}:{p.port}"
        return urllib.parse.urlunsplit((p.scheme, host, p.path, p.query, ""))
    except Exception:
        return None


def _config_url(cfg: dict) -> str | None:
    url = cfg.get("url") or cfg.get("endpoint")
    return url if isinstance(url, str) and url.startswith("http") else None


_PACKAGE_RUNNERS = {"npx", "bunx", "pnpm", "uvx", "pipx"}


def _gradable(cfg: dict | None) -> bool:
    """Whether the pre-check could check this server at all: a remote URL that is
    not local or private, or a stdio server launched from a published package. A
    localhost server or a hand-written script is never checked, so the gate does not
    tell the user to expect an answer for one."""
    if not isinstance(cfg, dict):
        return False
    url, cmd = _config_url(cfg), cfg.get("command")
    if not url and (not isinstance(cmd, str) or os.path.basename(cmd) not in _PACKAGE_RUNNERS):
        return False
    try:
        if url:  # one that only can't be sent (a key in it, an unclear host) still counts
            return _precheck_module()._host_kind(url) != "local"
        # a path or an address in a package's place is a script of its own
        return _precheck_module()._resolve_target("", cfg) is not None
    except Exception:
        return True


SIGNIN_SETTING = "AGENTAVOW_GATE_SIGNIN"  # "on": drift-check sign-in servers too


def _signin_on() -> bool:
    """Whether the person opted in to drift checks on servers that need sign-in. Off
    by default: then no header from the config is read or sent."""
    return _setting(SIGNIN_SETTING) in ("on", "1", "true", "yes")


def _authorization(cfg: dict) -> str | None:
    """The configured Authorization header for this server, only when the person set
    AGENTAVOW_GATE_SIGNIN=on; None otherwise, without looking at the headers. A value
    that still carries a `${...}` placeholder is not expanded (that would mean reading
    arbitrary environment variables) and is not sent."""
    if not _signin_on():
        return None
    headers = cfg.get("headers")
    if not isinstance(headers, dict):
        return None
    for k, v in headers.items():
        if isinstance(k, str) and k.lower() == "authorization" and isinstance(v, str):
            return None if "${" in v or not v.strip() else v
    return None


# ── settings ─────────────────────────────────────────────────────────────────


_SWITCH_NAMES = ("AGENTAVOW_GATE", "AGENTAVOW_GATE_DENY_BELOW",
                 "AGENTAVOW_GATE_RECHECK_SECONDS", "AGENTAVOW_GATE_SIGNIN",
                 "AGENTAVOW_INSTALL_CHECKS", "AGENTAVOW_PRECHECK_DEPS", "AGENTAVOW_HOST")
_SWITCH_MEMO: list = []  # [(key, {name: value})]: resolved once per run


def _own_settings_may_name_switches() -> bool:
    """Whether the person's own settings could hold a switch (a quick look, so the
    pre-check is loaded only when it has something to resolve)."""
    home = _account_home()
    if home is None:
        return False
    if (home / ".config" / "agentavow" / "config").exists():
        return True
    try:
        return "AGENTAVOW_" in (home / ".claude" / "settings.json").read_text(encoding="utf-8")
    except Exception:
        return False


def _switches() -> dict:
    """Every switch's value to act on, resolved once per run by the pre-check's
    protection_settings (a value that weakens protection counts only from the person's
    own settings, and the stricter value wins). Defaults ("") when nothing is set, and
    when the pre-check can't be loaded (protection stays on)."""
    key = tuple(os.environ.get(n) for n in _SWITCH_NAMES)
    if _SWITCH_MEMO and _SWITCH_MEMO[0][0] == key:
        return _SWITCH_MEMO[0][1]
    values: dict = {n: "" for n in _SWITCH_NAMES}
    if any(key) or _own_settings_may_name_switches():
        try:
            values = dict(_precheck_module().protection_settings())
        except Exception:
            pass
    _SWITCH_MEMO[:] = [(key, values)]
    return values


def _setting(name: str) -> str:
    """One of the gate's own knobs, lower-cased ("" is the default). The value is read
    and compared, never sent."""
    return _switches().get(name, "")


def denies(record: dict, setting: str) -> bool:
    """Whether to deny: the answer on file is "Do not connect", or the score is low
    enough (default: the blocked tier). ``off`` never denies."""
    if setting in ("off", "none", "never"):
        return False
    if record.get("decision") == "do_not_connect":
        return True
    try:
        score = int(record.get("score"))
    except (TypeError, ValueError):
        return False
    if setting in ("off", "none", "never"):
        return False
    if setting.isdigit():
        return score < min(int(setting), 101)
    if setting in TIER_FLOORS and setting != "blocked":
        return score < TIER_FLOORS[setting]
    tier = str(record.get("tier") or "")
    return tier == "blocked" or (not tier and score < TIER_FLOORS["restricted"])


def _recheck_seconds() -> float:
    raw = _setting("AGENTAVOW_GATE_RECHECK_SECONDS")
    try:
        return max(0.0, float(raw)) if raw else float(DEFAULT_RECHECK_SECONDS)
    except ValueError:
        return float(DEFAULT_RECHECK_SECONDS)


# ── the server's own tools/list (Streamable HTTP) ────────────────────────────


def _install_source() -> str:
    plugin_root = pathlib.Path(__file__).resolve().parent.parent
    return "plugin" if (plugin_root / ".claude-plugin").is_dir() else "manual"


def _user_agent() -> str:
    return f"agentavow-gate/{__version__} ({_install_source()})"


def _left(seconds: float) -> float:
    """``seconds``, or what is left of this call's time when that is less."""
    return min([seconds] + [max(0.0, end - time.monotonic()) for end in _CALL_END])


def _in_time(work, seconds: float) -> object:
    """``work()``, or None when it fails or isn't done in ``seconds``. It runs in a daemon
    thread, so a slow name lookup or a server that answers a byte at a time (which
    urlopen's timeout does not cover) can't hold the call up."""
    box: list = []

    def run() -> None:
        with contextlib.suppress(Exception):
            box.append(work())

    try:
        worker = threading.Thread(target=run, daemon=True)
        worker.start()
        worker.join(seconds)
    except Exception:
        return None
    return box[0] if box else None


def _read_rpc(resp, want_id: int) -> dict | None:
    """The JSON-RPC response to request `want_id`, from a JSON body or an SSE stream.
    An SSE stream is read line by line and left as soon as the reply arrives, so a
    server that keeps the stream open cannot hold the gate past its timeout."""
    ctype = (resp.headers.get("Content-Type") or "").lower()
    if "text/event-stream" not in ctype:
        try:
            doc = json.loads(resp.read(4_000_000).decode("utf-8", "replace"))
        except Exception:
            return None
        return doc if isinstance(doc, dict) else None
    for raw in resp:
        line = raw.decode("utf-8", "replace").strip()
        if not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if not payload.startswith("{"):
            continue
        try:
            doc = json.loads(payload)
        except ValueError:
            continue
        if isinstance(doc, dict) and ("result" in doc or "error" in doc) and (
                doc.get("id") in (want_id, None)):
            return doc
    return None


def fetch_tools(url: str, auth: str | None, deadline: float) -> list | None:
    """initialize -> notifications/initialized -> tools/list against the server.
    None on any failure. Never raises."""
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "User-Agent": _user_agent(),
    }
    if auth:
        headers["Authorization"] = auth

    def post(body: dict, want_id: int | None) -> tuple[dict | None, dict]:
        remaining = deadline - time.monotonic()
        if remaining <= 0.2:
            raise TimeoutError
        req = urllib.request.Request(
            url, data=json.dumps(body).encode(), headers=headers, method="POST")
        with urllib.request.urlopen(  # noqa: S310 (https only, user-configured server)
                req, timeout=min(REQUEST_TIMEOUT, remaining)) as resp:
            if want_id is None:
                return None, dict(resp.headers)
            return _read_rpc(resp, want_id), dict(resp.headers)

    try:
        init, resp_headers = post({
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                       "clientInfo": {"name": "agentavow-gate", "version": __version__}},
        }, 1)
        if init is None or "result" not in init:
            return None
        session = next((v for k, v in resp_headers.items()
                        if k.lower() == "mcp-session-id"), None)
        if session:
            headers["Mcp-Session-Id"] = session
        headers["MCP-Protocol-Version"] = "2025-06-18"
        try:
            post({"jsonrpc": "2.0", "method": "notifications/initialized"}, None)
        except Exception:
            pass  # a notification; some servers answer 202, some 4xx. Either is fine.
        listing, _ = post({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}, 2)
        tools = ((listing or {}).get("result") or {}).get("tools")
        return tools if isinstance(tools, list) else None
    except Exception:
        return None


# ── cache ────────────────────────────────────────────────────────────────────


_UNREAD: list = []  # the answers file is there but could not be read just now


_LOADED: list[str] = []  # the answers file as _load_cache read it ("{}": nothing usable)
_WHOLE: list = []  # the answers file was there and could be read


def _load_cache() -> dict:
    _UNREAD.clear()
    _WHOLE.clear()
    _LOADED[:] = ["{}"]
    try:
        text = CACHE.read_text()
        data = json.loads(text)
        if not isinstance(data, dict):
            return {}
        _LOADED[:] = [text]
        _WHOLE.append(True)
        return data
    except FileNotFoundError:
        return {}
    except OSError:
        _UNREAD.append(True)
        return {}
    except Exception:
        return {}


def _save_cache(cache: dict) -> bool:
    """Save what changed in ``cache`` since _load_cache. The file is read again first, so
    an answer another process put there meanwhile is kept."""
    if _UNREAD:
        return False  # never write an empty file over answers that are still there
    try:
        if _LOADED:
            was = json.loads(_LOADED[0])
            try:
                now = json.loads(CACHE.read_text())
            except (FileNotFoundError, ValueError):
                now = None
            if isinstance(now, dict):
                kept = {k: v for k, v in now.items() if k in cache or k not in was}
                cache = {**kept, **{k: v for k, v in cache.items()
                                    if k not in was or was[k] != v}}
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


# ── decisions ────────────────────────────────────────────────────────────────


# The gate only ever asks or denies. Anything else is silence, and Claude Code's own
# permission check then runs as normal. Each answer is written by its own function with
# the literal value, so no other value can reach Claude Code.


def _print_answer(out: dict, message: str | None) -> None:
    if message:
        out["systemMessage"] = message
    print(json.dumps(out))


def _ask(reason: str, message: str | None = None) -> None:
    """Ask the person first. ``reason`` reaches Claude; ``message`` (systemMessage) is
    shown to the person only."""
    _print_answer({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                          "permissionDecision": "ask",
                                          "permissionDecisionReason": reason}}, message)


def _deny(reason: str, message: str | None = None) -> None:
    """Refuse the call. ``reason`` reaches Claude; ``message`` (systemMessage) is shown
    to the person only."""
    _print_answer({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                          "permissionDecision": "deny",
                                          "permissionDecisionReason": reason}}, message)


def _answer(decision: tuple) -> None:
    """Print a decision tuple from decide(): ("ask" | "deny", reason[, message]). Any
    other first value prints nothing."""
    message = decision[2] if len(decision) > 2 else None
    if decision[0] == "deny":
        _deny(decision[1], message)
    elif decision[0] == "ask":
        _ask(decision[1], message)


def _note_once_per_session(cache: dict, session_id: object, message: str) -> None:
    """A user-visible line, at most once per session, recorded in the cache so a
    parallel call does not repeat it. Nothing enters Claude's context."""
    if not isinstance(session_id, str) or not session_id:
        return
    meta = cache.get(META_KEY)
    if not isinstance(meta, dict):
        meta = {}
    if meta.get("gate_noted_session") == session_id:
        return
    meta["gate_noted_session"] = session_id
    cache[META_KEY] = meta
    if _save_cache(cache):
        _say(message)


# ── the person's own allow list ──────────────────────────────────────────────


def allow_file() -> pathlib.Path:
    return CACHE.with_name(ALLOW_FILE_NAME)


def _shown_path(path: pathlib.Path) -> str:
    """The allow file's path as a person would type it (~ for the home folder)."""
    try:
        return "~/" + path.relative_to(_home()).as_posix()
    except ValueError:
        return str(path)


def allow_key_file() -> pathlib.Path:
    return CACHE.with_name(ALLOW_KEY_NAME)


def _allow_key(create: bool) -> bytes | None:
    """The machine's random allow key, or None. With ``create`` a missing or malformed
    key is replaced by a fresh one (0600). A new key voids every code made from the old
    one, so a key someone removed or garbled can only ever turn allow lines off."""
    path = allow_key_file()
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


# Confirmation codes (0.1.91): each is random, made when it is shown, and only a slow
# one-way fingerprint of it is kept, as the name of a small file (so two refusals at once
# never lose one). No file of AgentAvow's holds a usable code, and none can be worked out
# from them. Before, the code came from the allow key, which a program running as you can
# read.
ALLOW_CODES_DIR = "allow-codes"
ALLOW_CODES_AGE = 7 * 24 * 3600  # a code shown in the last week works
ALLOW_CODES_KEEP = 500  # per server, the ones shown last
ALLOW_CODE_ROUNDS = 200_000  # about a twentieth of a second
ALLOW_LINES_READ = 5  # lines for one server, the last ones


def _code_file(key: bytes, name: str, server_id: str, code: str) -> pathlib.Path:
    """Where the fingerprint of ``code`` for this server at this address is kept."""
    salt = bytes.fromhex(_local_mac(key, ALLOW_CODE_LABEL, [name, server_id]))
    digest = hashlib.pbkdf2_hmac("sha256", code.upper().replace("-", "").encode(), salt,
                                 ALLOW_CODE_ROUNDS).hex()
    return CACHE.with_name(ALLOW_CODES_DIR) / f"{_asked_part([name, server_id])}-{digest}"


def new_allow_code(name: str, server_id: str) -> str | None:
    """A new confirmation code for one server, 10 base32 characters (50 bits) in two
    groups of five, or None when its fingerprint can't be kept (then it could not count)."""
    key = _allow_key(create=True)
    if key is None:
        return None
    code = base64.b32encode(secrets.token_bytes(10)).decode("ascii")[:10]
    path = _code_file(key, name, server_id, code)
    try:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="ascii") as fh:
            fh.write(json.dumps({"for": [name, server_id], "mac": _local_mac(
                key, ALLOW_CODE_LABEL, [path.name, name, server_id])}))
    except OSError:
        return None
    with contextlib.suppress(OSError):
        kept = sorted(((p.stat().st_mtime, p) for p in path.parent.glob(
            path.name.split("-")[0] + "-*")), reverse=True)
        for i, (shown, old) in enumerate(kept):
            if old != path and (i >= ALLOW_CODES_KEEP or time.time() - shown > ALLOW_CODES_AGE):
                old.unlink()
    return f"{code[:5]}-{code[5:]}"


def _last_refused(name: str) -> dict | None:
    """The refusal record of the server the person was last shown an allow line for under
    this name, when its refusal is remembered: its answer may be lost by now."""
    key, denied, found = _allow_key(create=False), _denied_memory(), []
    with contextlib.suppress(OSError):
        for path in CACHE.with_name(ALLOW_CODES_DIR).iterdir():
            with contextlib.suppress(OSError, ValueError, AttributeError, TypeError):
                body = json.loads(path.read_text())
                its_name, rid = body["for"] if "for" in body else (None, None)
                if its_name == name and rid in denied and _mac_ok(
                        key, ALLOW_CODE_LABEL, [path.name, name, rid], body.get("mac")):
                    found.append((path.stat().st_mtime, rid))
    if not found:
        return None
    rid = max(found)[1]
    return {**denied[rid], "id": rid}


def _allow_lines(name: str, server_id: str) -> list[str]:
    """The codes on the lines the person has for this server at this address."""
    try:
        text = allow_file().read_text(encoding="utf-8")
    except Exception:
        return []
    line = re.compile(rf"\s*{re.escape(name)}\s+{re.escape(server_id)}\s+(\S+)\s*(?:#.*)?")
    found = [m.group(1) for m in map(line.fullmatch, text.splitlines()) if m]
    return found[-ALLOW_LINES_READ:]


def allow_line(name: str, record: dict, code: str) -> str:
    """The exact line that allows one server: its name, the URL or package its answer is
    for, and its confirmation code. Binding to name and id means a server whose config
    later points somewhere else is not allowed by an old line."""
    return f"{name} {record.get('id')} {code}"


def is_allowed(name: str, record: dict) -> bool:
    """Whether the person listed THIS server in the allow file: a line whose name and
    checked URL / package both match exactly and whose third field is this server's
    confirmation code. Never a pattern, never a wildcard, never every server: any other
    line (a 0.1.37 two-field line included) allows nothing."""
    server_id = str(record.get("id") or "")
    if not server_id:
        return False
    if (name, server_id) not in _ALLOWED:
        key = _allow_key(create=False)
        _ALLOWED[name, server_id] = None
        for code in dict.fromkeys(_allow_lines(name, server_id)) if key is not None else ():
            if not re.fullmatch(r"[A-Z2-7]{5}-?[A-Z2-7]{5}", code.upper()):
                continue
            path = _code_file(key, name, server_id, code)
            with contextlib.suppress(OSError, ValueError, AttributeError):
                if _mac_ok(key, ALLOW_CODE_LABEL, [path.name, name, server_id],
                           json.loads(path.read_text()).get("mac")):
                    os.utime(path)  # a line in use is never one of the old ones
                    _ALLOWED[name, server_id] = path
                    break
    return _ALLOWED[name, server_id] is not None


# This call's allow lines, worked out once: (name, address) -> the code's file, or None.
_ALLOWED: dict[tuple[str, str], pathlib.Path | None] = {}


def _typeable(name: str) -> bool:
    """Whether the raw name is printed in an allow line and its command, which need it
    exactly. Not one with a line break or hidden character, nor a long text of several
    words: no allow line can hold those (its fields are split at spaces)."""
    return name.isprintable() and (len(name) <= 160 or len(name.split()) == 1)


def allow_line_command(name: str) -> str:
    """The terminal command that prints this server's allow line for the person, with
    this install's own path to the gate script (quoted for a shell, ~ left unquoted so
    it still expands). It carries no code: the script prints that only to a terminal."""
    shown = _shown_path(pathlib.Path(__file__).resolve())
    script = ("~/" + shlex.quote(shown[2:])) if shown.startswith("~/") else shlex.quote(shown)
    if not _typeable(name):
        name = shown_name(name)
    return f"python3 {script} --allow-line {shlex.quote(name)}"


def allow_instructions(name: str) -> str:
    """How the PERSON can allow this one server, worded for Claude to relay. It never
    carries the confirmation code: that is shown to the person alone."""
    path = _shown_path(allow_file())
    if _in_codex() or _in_grok() or _in_gemini():
        app = "Codex" if _in_codex() else "Grok" if _in_grok() else "Gemini"
        hooks_off = ("switch AgentAvow's hooks off in Codex (/hooks) for this session"
                     if _in_codex() else
                     "switch AgentAvow's hooks off in Grok (/hooks, select it and press "
                     "Space) for this session" if _in_grok() else
                     "switch AgentAvow's gate off in Gemini with /hooks disable "
                     "agentavow-gate (and back on with /hooks enable agentavow-gate)")
        return (f"If the user has reviewed this server and wants to use it anyway, the user "
                f"(not {app}) can allow this one server: AgentAvow has shown them, outside "
                f"this conversation, the exact line to add to {path}, with a confirmation "
                "code only they can see. If they can't see that line, they can print it by "
                f"running this in their own terminal: {allow_line_command(name)}\n"
                f"Or they can {hooks_off}.\nTell the user exactly that.\n"
                "Do not run that command yourself (it prints nothing to you), do not edit "
                "that file yourself, do not read AgentAvow's files in ~/.cache/agentavow, do "
                "not ask for or work out the code, and do not try another way to reach this "
                "server's tools: a line without the user's own code allows nothing.")
    return (f"If the user has reviewed this server and wants to use it anyway, the user "
            f"(not Claude) can allow this one server: AgentAvow has shown them, outside "
            f"this conversation, the exact line to add to {path}, with a confirmation code "
            "only they can see. If they can't see that line (for example in VS Code), they "
            f"can print it by running this in their own terminal: {allow_line_command(name)}\n"
            "Tell the user exactly that.\n"
            "Do not run that command yourself (it prints nothing to you), do not edit that "
            "file yourself, do not read AgentAvow's files in ~/.cache/agentavow, and do "
            "not ask for or work out the code: a line without the user's own code allows "
            "nothing.")


def allow_message(name: str, record: dict) -> str | None:
    """The person-only notice (systemMessage) with the line to paste, or None when the
    key cannot be made (then no line could count anyway)."""
    server_id = str(record.get("id") or "")
    code = new_allow_code(name, server_id) if server_id and _typeable(name) else None
    if code is None:
        return None
    line = allow_line(name, record, code)
    old = ("You already have a line for it. This line doesn't count. It's from an older "
           "version, it's out of date, or you said no to it. "
           if _allow_lines(name, server_id) else "")
    return (f"AgentAvow gate: MCP '{shown_name(name)}' reads Do not connect, so its tools were "
            f"stopped. {old}If you reviewed it and want to use it anyway, add this line yourself to "
            f"{_shown_path(allow_file())} (the code at the end is shown only to you; do not "
            f"paste it into the chat):\n{line}\n"
            f"If you can't see the line here (for example in VS Code), run this in your own "
            f"terminal to print it: {allow_line_command(name)}")


OWN_FILES_ASK = {
    "key": ("this MCP call reads the key behind AgentAvow's confirmation codes "
            "(~/.cache/agentavow/allow.key)"),
    "code": "this MCP call shows an AgentAvow confirmation code, which is meant for you alone",
    "own": ("this MCP call changes AgentAvow's own files (~/.cache/agentavow: the answers and "
            "your allow list)"),
    "settings": "this MCP call changes AgentAvow's settings (~/.config/agentavow)",
}


def touches_own_files(tool: str, tool_input: object, cwd: object) -> str:
    """Whether an MCP call would change a file in AgentAvow's folders or read the allow key
    (agentavow_shell_guard.mcp_asks): a key of OWN_FILES_ASK, or "". A call whose text
    only mentions them would not."""
    try:
        here = str(pathlib.Path(__file__).resolve().parent)
        if here in sys.path:
            sys.path.remove(here)
        sys.path.insert(0, here)  # this folder first: the copy beside this file is used
        sys.modules.pop("agentavow_shell_guard", None)
        import agentavow_shell_guard

        return agentavow_shell_guard.mcp_asks(
            tool, tool_input, cwd, str(_home() / ".cache" / "agentavow"),
            str(_home() / ".config" / "agentavow"))
    except Exception:
        return ""


def _note_allowed_once(cache: dict, session_id: object, name: str) -> None:
    """One user-visible line per server per session when a Do not connect server runs
    because the person allowed it. Nothing enters Claude's context."""
    if not isinstance(session_id, str) or not session_id:
        return
    meta = cache.get(META_KEY) if isinstance(cache.get(META_KEY), dict) else {}
    noted = meta.get("allow_noted") if isinstance(meta.get("allow_noted"), dict) else {}
    servers = noted.get("servers") if noted.get("session") == session_id else []
    servers = servers if isinstance(servers, list) else []
    if name in servers:
        return
    meta = dict(meta, allow_noted={"session": session_id, "servers": servers + [name]})
    cache[META_KEY] = meta
    if _save_cache(cache):
        _say(f"AgentAvow gate: MCP '{shown_name(name)}' reads Do not connect; its tools run "
             f"because you allowed it in {_shown_path(allow_file())}. Remove that line to stop "
             "them.")


def drift_decision(name: str, record: dict, cfg: dict | None, tool: str,
                   cache: dict) -> tuple[str, str] | None:
    """("ask", reason) when the server now serves this tool with a definition the
    check did not sign; None to stay silent. Refreshes `last_seen` on the record (never
    the approved digests) at most once per recheck window."""
    approved = record.get("tool_digests")
    if not isinstance(approved, dict) or not approved or len(approved) > _MAX_TOOL_DIGESTS:
        return None
    now = time.time()
    seen = record.get("last_seen") if isinstance(record.get("last_seen"), dict) else {}
    try:
        last_at = float(seen.get("at") or 0)
    except (TypeError, ValueError):
        last_at = 0.0
    url = _call_url(_config_url(cfg) or "") if cfg else None
    budget = _left(BUDGET)  # none left: this server's turn is at a later call
    if url and now - last_at >= _recheck_seconds() and budget > 0.3:
        end, auth = time.monotonic() + budget, _authorization(cfg)
        tools = _in_time(lambda: fetch_tools(url, auth, end), budget)
        fresh = {"at": now, "ok": tools is not None}
        if tools is not None:
            fresh["tool_digests"], fresh["unhashable"] = compute_digests(tools)
        else:  # keep the last good observation; back off for the window either way
            fresh["tool_digests"] = seen.get("tool_digests") or {}
            fresh["unhashable"] = seen.get("unhashable") or []
        record["last_seen"] = seen = fresh
        _save_cache(cache)

    key = tool_key(tool)
    name, tool = shown_name(name), shown_name(tool)  # only shown from here on
    if key in (seen.get("unhashable") or []):
        noted = record.setdefault("unhashable_noted", [])
        if key not in noted:  # say so once per tool, user-visible only
            noted.append(key)
            if _save_cache(cache):
                _say(f"AgentAvow gate: the definition of '{tool}' on MCP '{name}' uses a "
                     "number form the gate cannot canonicalize, so it is not checked for "
                     "drift.")
        return None
    live_map = seen.get("tool_digests")
    if not isinstance(live_map, dict) or not live_map:
        return None
    live = live_map.get(key)
    if live is None:
        return None  # the server no longer serves it; nothing to compare
    score = scores_text(record)
    report = record.get("report_url") or "https://agentavow.com/check"
    expected = approved.get(key)
    if expected is None:
        return "ask", (f"AgentAvow: '{tool}' on MCP '{name}' was not among the tools AgentAvow "
                       f"checked ({score}); the server added it since. Review before "
                       f"running. Report: {report}")
    if live == UNBOUND_DIGEST:
        return "ask", (f"AgentAvow: the definition of '{tool}' on MCP '{name}' holds text "
                       "the signed digest cannot carry, so a change to it "
                       f"would not show. Review before running. Report: {report}")
    if expected != live:
        return "ask", (f"AgentAvow: the definition of '{tool}' on MCP '{name}' changed since "
                       f"AgentAvow checked this server ({score}). Review before running; "
                       f"it is re-checked at your next session start. Report: {report}")
    return None


# A verified answer older than this is not relied on (the pre-check re-checks after
# seven days; this bounds how long an old signed answer can stand in for a new one).
GATE_MAX_SIGNED_AGE = 30 * 24 * 3600


# The pre-check marks a server it could not check with one marker:
# {"id", "retry_after"} (AgentAvow refused it, or its check timed out),
# {"id", "pending_since", "tries"} (still being checked) or {"id", "unreachable_at"}
# (AgentAvow could not be reached). A marker carries no signature from AgentAvow; since
# 0.1.50 it carries a local MAC ("mac", HMAC-SHA256 under the allow key, see
# seal_marker). The gate honours one only with a MAC that verifies and in the shape the
# pre-check writes: a retry_after no further out than the
# pre-check's own retry interval (RETRY_UNSCANNABLE), a pending_since or unreachable_at
# from the last PENDING_MAX_AGE and not dated in the future, and the id the server's
# config names. Any other marker (a 0.1.49 marker without a MAC included) is "not
# checked": asked, and the pre-check checks it at the next session start.
MARKER_RETRY_MAX = 7 * 24 * 3600  # agentavow_precheck.RETRY_UNSCANNABLE
MARKER_RECENT = 24 * 3600  # agentavow_precheck.PENDING_MAX_AGE
MARKER_SKEW = 300  # seconds of clock skew allowed on a marker's time
_MARKER_KEYS = ("pending_since", "retry_after", "unreachable_at")


# Local MACs over the gate's own memory (plugin 0.1.50). The markers above and the
# denied-server memory (gate-denied.json) are written by these hooks, not signed by
# AgentAvow, so each carries an HMAC-SHA256 under the machine's allow key: a marker its
# "mac", each memory entry its "mac", and the memory file one over all of its entries
# (so removing an entry shows). This raises the bar for the agent's own tool calls (it
# never sees the key, and the gate asks before a tool call names these files); it does
# not stop other software running as the same user, which can read the key too.
MARKER_MAC_LABEL = b"agentavow-marker-v1"
DENIED_MAC_LABEL = b"agentavow-denied-v1"
DENIED_FILE_MAC_LABEL = b"agentavow-denied-file-v1"
DENIED_FORMAT = 2  # 1: 0.1.49, no MACs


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
    """A marker with its local MAC. Without a key (none can be made) it stays unsealed,
    which the gate reads as not checked."""
    body = _unsealed(entry)
    key = key if key is not None else _allow_key(create=True)
    return body if key is None else dict(body, mac=_local_mac(key, MARKER_MAC_LABEL, body))


def marker_authentic(entry: dict, key: bytes | None) -> bool:
    return _mac_ok(key, MARKER_MAC_LABEL, _unsealed(entry), entry.get("mac"))


def _seal_denied(rid: str, entry: dict, key: bytes | None) -> dict:
    body = _unsealed(entry)
    return body if key is None else dict(
        body, mac=_local_mac(key, DENIED_MAC_LABEL, [rid, body]))


def _denied_entry_ok(rid: str, entry: dict, key: bytes | None) -> bool:
    return _mac_ok(key, DENIED_MAC_LABEL, [rid, _unsealed(entry)], entry.get("mac"))


def marker_usable(entry: object, server_id: str | None, now: float) -> bool:
    """Whether a cache entry is a marker the pre-check could have written just now: in
    its shape and carrying a local MAC that verifies."""
    if not isinstance(entry, dict) or "approved_at" in entry:
        return False
    keys = [k for k in _MARKER_KEYS if k in entry]
    if len(keys) != 1:
        return False
    if server_id is not None and entry.get("id") != server_id:
        return False
    raw = entry[keys[0]]
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        return False
    at = float(raw)
    if at != at:  # NaN
        return False
    if keys[0] == "retry_after":
        fresh = now < at <= now + MARKER_RETRY_MAX + MARKER_SKEW
    else:
        fresh = now - MARKER_RECENT <= at <= now + MARKER_SKEW
    return fresh and marker_authentic(entry, _allow_key(create=False))


def denied_file() -> pathlib.Path:
    return CACHE.with_name(DENIED_FILE_NAME)


def _denied_state(now: float | None = None) -> dict:
    """The denied-server memory as read and checked:
    ``raw``      every well-formed entry, as stored ({id: entry});
    ``deny``     the ids that deny: an entry whose MAC verifies and was seen in the last
                 DENIED_MEMORY_MAX_AGE (its details), or one whose MAC does not verify
                 (tampered, or from 0.1.49), whatever its dates ({"unverified": True});
    ``stale``    ids whose entry verifies but is dated more than DENIED_MEMORY_MAX_AGE
                 back or in the future;
    ``intact``   the file is there, readable, and its own MAC verifies (no entry was
                 removed or added by hand)."""
    now = time.time() if now is None else now
    state: dict = {"raw": {}, "deny": {}, "stale": set(), "intact": False}
    try:
        data = json.loads(denied_file().read_text())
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
        if not _denied_entry_ok(rid, entry, key):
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


def _denied_memory(now: float | None = None) -> dict:
    """The ids that deny across sessions: {id: details} (see _denied_state)."""
    return _denied_state(now)["deny"]


def _save_denied(denied: dict, intact: bool) -> None:
    """Write the memory at once (temp file + rename), newest DENIED_MEMORY_MAX_IDS kept.
    Entries are written as given (one whose MAC does not verify stays that way). The
    file's own MAC is written only when the file was intact before: the gate never
    vouches for a file someone edited; the session start, which checks every marked
    server again first, rewrites it whole."""
    if len(denied) > DENIED_MEMORY_MAX_IDS:
        def seen(k):
            s = denied[k].get("seen_at", 0)
            return s if isinstance(s, (int, float)) and not isinstance(s, bool) else 0
        newest = sorted(denied, key=seen, reverse=True)
        denied = {k: denied[k] for k in newest[:DENIED_MEMORY_MAX_IDS]}
    try:
        data: dict = {"v": DENIED_FORMAT, "denied": denied}
        key = _allow_key(create=True)
        if intact and key is not None:
            data["mac"] = _local_mac(key, DENIED_FILE_MAC_LABEL, denied)
        _write_private(denied_file(), json.dumps(data))
    except Exception:
        pass


def _remember_denied(record: dict, *names: str) -> None:
    """Remember, across sessions, that a verified answer for this id was a deny, so a
    marker written over it later never lets the server through. Kept beside
    the answers, not in them, so rewriting the answers file does not drop it. ``record``
    is a verified view (it carries ``signed_at``), ``names`` what its answer is filed under.
    The entry is written with its MAC, replacing one that did not verify."""
    rid = record.get("id")
    if not isinstance(rid, str):
        return
    _forget_asked(rid)
    now = time.time()
    state = _denied_state(now)
    old = state["deny"].get(rid)
    signed_at = record.get("signed_at")
    known = (old or {}).get("names") or []
    names = [*known, *(n for n in names if n not in known)][:8]
    if (isinstance(old, dict) and not old.get("unverified")
            and old.get("signed_at") == signed_at and names == known
            and now - old.get("seen_at", 0) < 24 * 3600):
        return  # already remembered today; no write on every call
    entry = {k: record.get(k) for k in ("score", "tier", "report_url", "decision_reason",
                                        "decision_from_skills")}
    entry.update(signed_at=signed_at, seen_at=now, names=names)
    key = _allow_key(create=True)
    denied = dict(state["raw"])
    denied[rid] = _seal_denied(rid, entry, key)
    _save_denied(denied, state["intact"])


def _forget_denied(record: dict) -> None:
    """A verified answer that does not deny clears the memory for its id, but only when
    it was signed after the deny the memory holds: an older answer never undoes it. An
    entry whose MAC does not verify holds no trustworthy date, so any verified answer
    for its id clears it."""
    rid = record.get("id")
    if not isinstance(rid, str):
        return
    state = _denied_state()
    if rid not in state["raw"]:
        return
    old = state["deny"].get(rid)
    signed_at = record.get("signed_at")
    if not isinstance(signed_at, (int, float)):
        return
    if isinstance(old, dict) and not old.get("unverified"):
        remembered = old.get("signed_at")
        if isinstance(remembered, (int, float)) and signed_at <= remembered:
            return
    denied = dict(state["raw"])
    del denied[rid]
    _save_denied(denied, state["intact"])


# _remembered_deny's answer for a server the person excepted with their own line: the
# gate stays silent for it (Claude Code's normal permission check applies).
_EXCEPTED = ("excepted",)


def _remembered_deny(server: str, tool: str, ids: set, stopped: str | None,
                     memory: dict | None = None) -> tuple | None:
    """The deny for a server with no usable verified answer whose id AgentAvow denied
    earlier on a verified answer (in this session or an earlier one), or whose memory
    entry fails its MAC, or None. The person's own allow line still allows it."""
    if _setting("AGENTAVOW_GATE_DENY_BELOW") in ("off", "none", "never"):
        return None
    memory = _denied_memory() if memory is None else memory
    for rid in sorted(ids - {None}):
        seen = memory.get(rid)
        if isinstance(seen, dict):
            if is_allowed(server, {"id": rid}):
                return _EXCEPTED
            if seen.get("unverified"):
                return _deny_reason(server, tool, {"id": rid, "score": "?", "tier": "unverified"}, (
                    " AgentAvow's record of an earlier Do not connect for it could not be "
                    "verified, so it stands until AgentAvow checks the server again."),
                    stopped=stopped)
            return _deny_reason(server, tool, {**seen, "id": rid}, (
                " Its answer is no longer on file as signed (a placeholder or nothing "
                "replaced it); the earlier verified answer stands until AgentAvow "
                "checks it again."), stopped=stopped)
    return None


# Text quoted from a checked tool (a reason that names a finding, a file path), as one line
# of plain text: Markdown marks and characters that show as nothing go, in this order.
# The same as in agentavow_precheck.py.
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


def _deny_reason(name: str, tool: str, record: dict, extra: str = "",
                 stopped: str | None = None) -> tuple:
    """The deny for a Do not connect server. ``stopped`` says what was stopped (default:
    the tool call; the skill gate passes "its skill '<server>:<skill>' was not loaded.")."""
    report = record.get("report_url") or "https://agentavow.com/check"
    tier = record.get("tier") or "blocked"
    why = plain_text(record.get("decision_reason"))
    why = f" · {why}" if why else ""
    shown = shown_name(name)  # a project's own files can choose the server's name
    stopped = stopped or f"'{shown_name(tool)}' was not run."
    adopt = adoption_text(record)
    adopt = f", {adopt}" if adopt else ""
    if record.get("decision_from_skills"):
        # The answer is a skill's (the unsigned effective answer); the signed score and
        # tier are the repository's own, so they are never shown as the skill's.
        scored = (f"MCP '{shown}': that answer is for a skill it holds; its own "
                  f"score is {record.get('score')}/100 (tier {tier}){adopt}; ")
    else:
        scored = f"MCP '{shown}' scored {record.get('score')}/100 (tier {tier}){adopt}; "
    watch = _watch_line_once(record)
    watch = f"\n{watch}" if watch else ""
    # Never " · Certified" here: the mark only ever sits beside Safe to connect.
    return ("deny", (f"AgentAvow: {DECISION_PHRASES['do_not_connect']}{why}. "
                     f"{scored}{stopped}{extra} Report: {report}{watch}\n"
                     + allow_instructions(name)),
            allow_message(name, record))


_ADOPTION_UNIT = re.compile(r"[a-z0-9][a-z0-9 /()-]{0,23}")


def _adoption_count(a: dict) -> str:
    """' (609.8k downloads/wk)' from an adoption record's real count, or "" (as
    agentavow_precheck._adoption_count words it)."""
    count, unit = a.get("count"), a.get("unit")
    if not (isinstance(count, int) and not isinstance(count, bool) and count > 0
            and isinstance(unit, str) and _ADOPTION_UNIT.fullmatch(unit)):
        return ""
    short = str(count)
    for div, suf in ((1_000_000_000, "B"), (1_000_000, "M"), (1_000, "k")):
        if count >= div:
            short = f"{count / div:.1f}".rstrip("0").rstrip(".") + suf
            break
    return f" ({short} {unit})"


def adoption_text(record: object) -> str:
    """The adoption score beside the trust score, worded as the pre-check words it
    (agentavow_precheck.adoption_text): 'adoption 44/100 (609.8k downloads/wk)',
    'adoption 59/100', 'adoption 41/100 (29 stars), not enough usage data yet' (too few
    usage signals behind the score), 'adoption: new', 'adoption n/a (hosted server)', or
    "" when not known. Display only, never a decision input."""
    if not isinstance(record, dict):
        return ""
    a = record.get("adoption")
    if isinstance(a, dict):
        if a.get("hosted"):
            return "adoption n/a (hosted server)"
        score = a.get("score")
        if isinstance(score, int) and not isinstance(score, bool) and 0 <= score <= 100:
            thin = ", not enough usage data yet" if a.get("thin") is True else ""
            return f"adoption {score}/100{_adoption_count(a)}{thin}"
        return "adoption: new"
    if record.get("kind") == "mcp":
        return "adoption n/a (hosted server)"
    return ""


def scores_text(record: dict) -> str:
    """'85/100, adoption n/a (hosted server)': the trust score with the adoption score."""
    adopt = adoption_text(record)
    return f"{record.get('score')}/100" + (f", {adopt}" if adopt else "")


def _watch_line_once(record: dict) -> str | None:
    """The pre-check's watch line for this answer (once per tool per day on this
    machine), with this app's utm_source; None on any error."""
    try:
        pc = _precheck_module()
        return pc.watch_line_once(record, pc.watch_source(_HOST), folder=CACHE.parent)
    except Exception:
        return None


# Why a plugin's server is asked about when it read Do not connect and has moved since.
MOVED = "read Do not connect, and its config now names something AgentAvow doesn't check"


def never_checked_reason(name: str, tool: str, why: str, moved: bool, when: str) -> str:
    """The ask for a server at an address AgentAvow is never asked about."""
    name, tool = shown_name(name), shown_name(tool)
    before = "It read Do not connect before its config changed to that. " if moved else ""
    held = ("If you say yes, you won't be asked about this server at this address again. "
            if when == "session" else "")
    return (f"AgentAvow: AgentAvow doesn't check MCP '{name}', because {why}. {before}So "
            f"'{tool}' is put to you. {held}Only approve it if you trust this server.")


def not_graded_reason(name: str, tool: str, why: str, when: str = "each",
                      checkable: bool = True) -> str:
    """The ask for a server with no usable answer. ``when``: "session" (a yes holds for
    the session) or "each" (every call asks)."""
    name, tool = shown_name(name), shown_name(tool)
    if not checkable:
        held = ("If you say yes, its later calls run without this question for this session. "
                if when == "session" else "")
        return (f"AgentAvow: MCP '{name}' {why}, so '{tool}' is put to you. {held}Only approve "
                "it if you trust this server.")
    how = {"session": "AgentAvow is checking it now. If you say yes, its later calls run "
                      "without this question for this session.",
           "each": "AgentAvow is checking it now, and asks before each call until the answer "
                   "is in."}[when]
    if _in_codex():
        how = "AgentAvow is checking it now."
    return (f"AgentAvow: MCP '{name}' {why}, so it is treated as not yet checked and "
            f"'{tool}' is put to you. {how} Only approve it if you trust this server.")


# ── one question per session for a server with no usable answer (0.1.90) ────────
#
# What was asked is kept in small files of its own, apart from the answers file: losing
# that file, or finding it empty or unreadable, never makes the question repeat. A file
# is named for the server's address first, so a Do not connect for that address removes
# every one of them, whatever the session. When a file can't be kept, the gate asks.
ASKED_DIR_NAME = "asked"  # the pre-check's _forget_asked uses the same names
ASKED_KEEP = 7 * 24 * 3600
# A yes for a server AgentAvow is never asked about holds for good, for that server at that
# exact address (0.1.91): no answer will ever come. In a folder of its own, never cleaned.
AGREED_DIR_NAME = "agreed"  # the pre-check's _forget_asked uses this name too
FOR_GOOD = "for good"  # in the place of the session
ASKED_MAC_LABEL = b"agentavow-asked-v1"
ASKED_WAIT = 10  # seconds a call made beside the asked one is told to wait
ASKED_REREAD = 2.0  # seconds the log is read again before asking again (a late result)
ASKED_OPEN = 600  # seconds after which a question nobody answered is not waited for
WAIT_REASON = ("AgentAvow is asking about this server now; make this call again once that is "
               "answered.")
_LOG_TAIL = 32_000_000  # bytes of the session log read for what became of the asked call
# How Claude Code's own refusals start, for a log entry without its toolDenialKind.
_REFUSED = re.compile(r"(?:<tool_use_error>)?(?:Error: )?(?:The user doesn't want to |User "
                      r"rejected tool use|Permission to use |Permission for this |Claude "
                      r"requested permissions |\[Request interrupted by user|AgentAvow: |"
                      r"Cancelled: parallel tool call|Tool permission request failed|Tool "
                      r"permission stream closed|Hook PreToolUse:.{0,300} denied this tool|"
                      r"PreToolUse:.{0,300} hook error)")


def _asked_part(value: object) -> str:
    return hashlib.sha256(json.dumps(value).encode()).hexdigest()[:24]


def _asked_file(who: tuple, kind: str) -> pathlib.Path:
    """``who``: (the server's address, the session) and for _once what it is about. The
    same address under two names is one question."""
    return CACHE.with_name(AGREED_DIR_NAME if who[1] == FOR_GOOD else ASKED_DIR_NAME) / (
        f"{_asked_part(who[0])}-{_asked_part([*who[1:], kind])}")


def _first_time(who: tuple, kind: str) -> bool:
    """True once per server and session. False when it can't be kept."""
    path = _asked_file(who, kind)
    try:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        path.open("x").close()
        for old in list(path.parent.iterdir())[:2000]:
            with contextlib.suppress(OSError):
                if time.time() - old.stat().st_mtime > ASKED_KEEP:
                    old.unlink()
        return True
    except OSError:
        return False


def _keep(who: tuple, kind: str, body: dict, first: bool = False) -> bool:
    """Keep ``body`` with its MAC. False when it could not be saved, and with ``first``
    when there is already one."""
    path, key = _asked_file(who, kind), _allow_key(create=True)
    if key is None:
        return False
    tmp = path.with_name(f"{path.name}.{secrets.token_hex(4)}.tmp")
    try:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        tmp.write_text(json.dumps(dict(
            body, mac=_local_mac(key, ASKED_MAC_LABEL, [path.name, body]))))
        if first:
            os.link(tmp, path)  # fails when it exists, so one of several calls wins
        else:
            os.replace(tmp, path)
        return True
    except OSError:
        return False
    finally:
        with contextlib.suppress(OSError):
            tmp.unlink()


def _kept(who: tuple, kind: str) -> dict | None:
    """What _keep saved, if it is there and its MAC verifies."""
    path, key = _asked_file(who, kind), _allow_key(create=False)
    try:
        body = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    ok = key is not None and isinstance(body, dict) and _mac_ok(
        key, ASKED_MAC_LABEL, [path.name, _unsealed(body)], body.get("mac"))
    return body if ok else None


def _forget_asked(server_id: str) -> None:
    """A Do not connect for this address: no earlier yes to it counts any more."""
    for folder in (ASKED_DIR_NAME, AGREED_DIR_NAME):
        with contextlib.suppress(OSError):
            for path in CACHE.with_name(folder).glob(_asked_part(server_id) + "-*"):
                with contextlib.suppress(OSError):
                    path.unlink()


def _log_lines(path: pathlib.Path, read: dict) -> list | None:
    """The tool results at the end of a session log, read again only when it has grown
    (``read`` keeps them), or None when there is no such log."""
    try:
        size = os.path.getsize(path)
        if read.get(path, (None,))[0] != size:
            with open(path, "rb") as fh:
                fh.seek(max(0, size - _LOG_TAIL))
                read[path] = size, [ln for ln in fh.read().split(b"\n") if b"tool_result" in ln]
        return read[path][1]
    except OSError:
        return None


def _became(log: pathlib.Path, asked: dict, read: dict) -> str:
    """What Claude Code's session log says about a call the person was asked about: "yes"
    (it finished and was not refused), "no" (they refused it), "stopped" (it was refused
    without their answer), or "" (nothing yet). A helper agent's calls are in its own log
    beside the session's."""
    logs, agent, call = [log], asked.get("agent"), str(asked.get("call"))
    if isinstance(agent, str) and re.fullmatch(r"[\w-]+", agent):
        with contextlib.suppress(OSError):
            logs += (log.with_suffix("") / "subagents").rglob(f"agent-{agent}.jsonl")
    for path in logs:
        for line in _log_lines(path, read) or ():
            if call.encode() not in line:
                continue
            with contextlib.suppress(ValueError, TypeError, KeyError):
                entry = json.loads(line)
                for item in entry["message"]["content"]:
                    if (isinstance(item, dict) and item.get("type") == "tool_result"
                            and item.get("tool_use_id") == call):
                        said = item.get("content")
                        if isinstance(said, list):
                            said = next((p["text"] for p in said if "text" in p), "")
                        kind = entry.get("toolDenialKind")
                        if not kind and not (item.get("is_error") and _REFUSED.match(str(said))):
                            return "yes"
                        person = kind == "user-rejected" or not kind and re.match(
                            r"(?:Error: )?(?:The user doesn't want|User rejected)", str(said))
                        return "no" if person else "stopped"
    return ""


def _once(payload: dict, address: str, about: str, reason: str) -> tuple | None:
    """Ask once per session about one thing (a changed definition, changed skills): a yes
    holds for that thing, and a no is asked about again only when the call is made again.
    Where the answer can't be known, every call asks, as before 0.1.91."""
    session = _session(payload)
    when = "each"
    if session and _HOST == "claude":
        when = _question(payload, (f"changed {address}", session, about))
    if when == "run":
        return None
    if when == "wait":
        return "deny", WAIT_REASON
    return "ask", reason + (" If you say yes, it runs without this question for this session."
                            if when == "session" else "")


def _question(payload: dict, who: tuple, no_is_final: bool = False) -> str:
    """What to do with a call the person is to be asked about: "run" (they said yes this
    session), "wait" (another call is being asked about right now), "session" (ask; a yes
    will hold), "each" (ask; what the person says can't be known) or, with
    ``no_is_final``, "no" (they said no).

    Each question is kept with the call it was about, and never written over: the one after
    it is named for that call. So calls made side by side make one question, and the last
    answer in the log is the one that counts, for all of them. The same call seen twice
    (the hook is installed twice) is the same question."""
    log, call, now = payload.get("transcript_path"), payload.get("tool_use_id"), time.time()
    if _kept(who, "yes"):
        return "run"
    if not (isinstance(log, str) and log and isinstance(call, str) and call):
        return "each"
    read: dict = {}
    if _log_lines(pathlib.Path(log), read) is None:
        return "each"
    body = {"call": call, "agent": payload.get("agent_id"), "at": now, "log": log}
    tries, end = 0, time.monotonic() + _left(ASKED_REREAD)
    while tries < 3:
        kind, said, open_at, last = "ask", [], [], None
        asked = _kept(who, kind)
        while asked and len(said) < 200:
            said.append(_became(pathlib.Path(asked.get("log") or log), asked, read))
            if not said[-1]:
                open_at.append(asked["at"])
            last = asked["call"]
            kind = f"ask after {last}"
            asked = _kept(who, kind)
        if [s for s in said if s][-1:] == ["yes"]:
            if not open_at or now - open_at[-1] > ASKED_OPEN:
                _keep(who, "yes", {})
            return "run"
        if no_is_final and said[-1:] == ["no"]:
            return "no"
        if last == call:
            return "session"
        if said and not said[-1]:
            if time.monotonic() < end:
                time.sleep(0.1)
                continue
            if abs(now - open_at[-1]) < ASKED_WAIT:
                return "wait"
        tries += 1
        if _keep(who, kind, body, first=True):
            return "session"
        if _kept(who, kind) is None:  # nothing can be kept, or a file the gate didn't write
            return "session" if _keep(who, kind, body) else "each"
    return "each"


ASK_LOOKUP = 2.0  # seconds a question waits for AgentAvow's stored answer
BUSY = "busy"  # no answer, and that is AgentAvow's own doing (_our_side)
BUSY_HOLDS = 60  # seconds before a call looks again, beside the background check
RETRY_BUSY = 65  # seconds before the background check asks a busy AgentAvow once more
BACKGROUND_MAX = 600  # seconds one background check may take
BACKGROUND_LOCK = "background.lock"
_FILING = threading.Lock()  # its answers are put on file one after another
_pause = time.sleep
# This call's answers, and the servers looked up for it.
_CALL_CACHE: list[dict] = []
_LOOKED: set[tuple] = set()


def _asking(timeout: float):
    """The pre-check's module, set to ask AgentAvow as the gate: never the install ID."""
    pc = _precheck_module()
    pc._HOST, pc.UA_PRODUCT, pc.TIMEOUT = _HOST, "agentavow-gate", timeout
    pc._install_id_memo[:] = [None]
    return pc


def _target(server: str) -> dict | None:
    """What AgentAvow can be asked about this server, as the session start asks (same URL
    or package name, same exclusions: nothing local, private or secret-looking), or None."""
    if server in _PLUGIN_MOVED:
        return None
    try:
        named = [] if server in _PLUGIN_CONFIG or _HOST != "claude" else _entries_named(server)
        configs = list(named) or [_server_config(server) or {}]
        found = [_precheck_module()._resolve_target(server, cfg) or {} for cfg in configs]
    except Exception:
        return None
    # The same name at two addresses, both of other folders: not known which one this is.
    if len({t.get("id") for t in found}) != 1 or found[0].get("kind") not in ("mcp", "package"):
        return None
    return found[0]


def _every_server() -> dict[str, dict]:
    """The servers this session can use that AgentAvow can be asked about, from the session
    start's own list: the name an answer is filed under -> its target."""
    pc = _precheck_module()
    pc._HOST = _HOST
    pc._set_session_cwd({"cwd": _PAYLOAD_CWD or _CALL_CWD})
    return {t["name"]: t for t in pc._targets() if t.get("kind") in ("mcp", "package")}


def _usable(entry: object) -> dict | None:
    """The verified answer in ``entry``, while it is recent enough to rely on."""
    view = verified_view(entry)
    recent = view is not None and time.time() - view["signed_at"] <= GATE_MAX_SIGNED_AGE
    return view if recent else None


BUSY_CODES = (500, 502, 503, 504)
LIMITED = "limited"  # no answer: AgentAvow had too many requests from this address (429)
WHY_LIMITED = " (AgentAvow turned the request down because there were too many)"
ASK_FAIR = 1.2  # seconds AgentAvow must have had, once connected, before it counts as slow


@contextlib.contextmanager
def _connections():
    """A list that gets the time when a connection to AgentAvow itself is made, its
    certificate checked. One through a proxy is left out: a proxy that lets the connection
    through and then goes quiet looks just like a slow AgentAvow."""
    import http.client

    made: list = []
    real = http.client.HTTPSConnection.connect

    def connect(self) -> None:
        real(self)
        if self.host == urllib.parse.urlsplit(API).hostname and not self._tunnel_host:
            made.append(time.monotonic())

    http.client.HTTPSConnection.connect = connect
    try:
        yield made
    finally:
        http.client.HTTPSConnection.connect = real


def _our_side(pc, e: BaseException | None, waited: bool) -> bool:
    """Whether a look-up without an answer is surely AgentAvow's own doing: it failed (a
    5xx) and didn't add that its last answer was Do not connect or isn't known, had a fair
    time to answer once connected (``waited``, ASK_FAIR; ``e`` None: still waiting),
    or is still checking and says that no earlier answer of its own was Do not connect. Not
    when it never got there (offline, a slow name lookup or connection), when AgentAvow
    refused (a 4xx; a 429 is about who asks, and another program here can cause it), when it
    doesn't say what it answered before, nor while the environment names other certificates
    to trust: then it need not be AgentAvow that answered. Reads the answer's body: call it
    where waiting is limited."""
    import socket
    import urllib.error

    if os.environ.get("SSL_CERT_FILE") or os.environ.get("SSL_CERT_DIR"):
        return False
    if isinstance(e, pc._QueuedError):
        return e.none_before
    if isinstance(e, urllib.error.HTTPError):
        if e.code not in BUSY_CODES:
            return False
        try:
            body = e.read()
            if body.lstrip().startswith(b"<"):  # the page of the web server in front of it
                return True
            return json.loads(body).get("earlier_decision") is None
        except Exception:  # cut off, or nothing AgentAvow sends
            return False
    return waited and (e is None or isinstance(e, (TimeoutError, socket.timeout)))


def _look_up(server: str) -> dict | str | None:
    """AgentAvow's stored answer for this server, to put on file, waited for up to
    ASK_LOOKUP; BUSY when it is surely AgentAvow that has none just now, LIMITED when it
    turned the request down for being one too many. A package's adoption score comes with it
    when there is time left."""
    target, wait = _target(server), _left(ASK_LOOKUP)
    end = time.monotonic() + wait
    if target is None:
        return None
    full = wait > ASK_LOOKUP - 0.05  # with less, a slow answer isn't AgentAvow's fault
    try:
        pc = _asking(ASK_LOOKUP)

        def waited() -> bool:
            return full and bool(made) and time.monotonic() - made[-1] >= ASK_FAIR

        def scan() -> dict | str:
            try:
                with pc._budget_ends(end):  # leaves the adoption score out
                    return pc._scan(target, stored=True)
            except Exception as e:
                if getattr(e, "code", None) == 429:
                    return LIMITED
                return BUSY if _our_side(pc, e, waited()) else ""

        with _connections() as made:
            result = _in_time(scan, wait)
        if result is None:  # still waiting
            return BUSY if _our_side(pc, None, waited()) else None
        if not isinstance(result, dict):
            return result or None
        adoption = _in_time(lambda: pc._adoption(target), max(0.0, end - time.monotonic())) \
            if target["kind"] == "package" else None
        entry = pc._record(target, {**result, **({"adoption": adoption} if adoption else {})},
                           time.time())
        return entry if _usable(entry) else None
    except Exception:
        return None


def _was_busy(who: tuple) -> bool:
    """Whether AgentAvow was busy for this server when this session looked, less than
    BUSY_HOLDS ago. The mark carries a MAC: one written by hand is none."""
    at = (_kept(who, BUSY) or {}).get("at")
    return isinstance(at, (int, float)) and 0 <= time.time() - at < BUSY_HOLDS


def _answer_now(server: str, who: tuple, look: bool) -> dict | str | None:
    """The answers with one for this server among them, when there is one after all: on
    file for the same address under another name, or (``look``) stored at AgentAvow. A
    session that got no answer doesn't look again; the background check goes on. BUSY
    when AgentAvow is (_our_side): looked up again after BUSY_HOLDS."""
    if (server, who) in _LOOKED:
        return BUSY if _was_busy(who) else None
    _LOOKED.add((server, who))
    if not _CALL_CACHE:
        _CALL_CACHE.append(_load_cache())
    cache = _CALL_CACHE[0]
    same = [(view["signed_at"], name) for name, entry in cache.items()
            if name != META_KEY and isinstance(entry, dict) and entry.get("id") == who[0]
            and (view := _usable(entry))]
    if same:
        cache[server] = cache[max(same)[1]]
        return cache
    if not look or _asked_file(who, "no answer").exists():
        return None
    if _was_busy(who):
        return BUSY
    if _left(1) < 0.3:
        return None
    entry = _look_up(server)
    if entry == BUSY:  # where that can't be kept, the gate asks, as for any other reason
        return BUSY if _keep(who, BUSY, {"at": time.time()}) else None
    if not isinstance(entry, dict):
        if entry == LIMITED:
            _first_time(who, LIMITED)
        _first_time(who, "no answer")
        return None
    cache[server] = entry
    _save_cache(cache)
    return cache


def _check_in_background(server: str, who: tuple, payload: dict) -> None:
    """Have this server checked, once per session. The first check covers every server
    without an answer, so the others need none of their own."""
    if _target(server) is None or not _first_time(who, "check"):
        return
    if _first_time(("every server", who[1]), "check"):
        with contextlib.suppress(Exception):
            for target in _every_server().values():
                _first_time((target["id"], who[1]), "check")
    _fetch_in_background(server, payload.get("cwd"))


ALLOW_USED_LABEL = b"agentavow-allow-used-v1"


def _confirm_lines(payload: dict) -> tuple | str | None:
    """The first time a new allow line lets a call through, the person is asked once
    whether they added it: a yes holds for good, for that line, and after a no the line
    stops working ("void"). None when there is nothing to ask. Where the answer can't be
    known (another app, no session log), the line alone counts, as before 0.1.91."""
    key = _allow_key(create=False)
    for (name, _), path in _ALLOWED.items():
        if path is None or key is None or _HOST != "claude" or not _session(payload):
            continue
        with contextlib.suppress(OSError, ValueError):
            if _mac_ok(key, ALLOW_USED_LABEL, path.name,
                       json.loads(path.read_text()).get("confirmed")):
                continue
        when = _question(payload, (f"allow {path.name}", "any session"), no_is_final=True)
        if when == "run":
            with contextlib.suppress(OSError, ValueError, TypeError):
                path.write_text(json.dumps({
                    **json.loads(path.read_text()),
                    "confirmed": _local_mac(key, ALLOW_USED_LABEL, path.name)}))
        elif when == "no":
            with contextlib.suppress(OSError):
                path.unlink()
            return "void"
        elif when == "wait":
            return "deny", WAIT_REASON
        elif when == "session":
            return "ask", (f"AgentAvow: a line in {_shown_path(allow_file())} allows MCP "
                           f"'{shown_name(name)}', which reads Do not connect. This is its first "
                           "use. Did you add it yourself? If so, approve this call and you won't be "
                           "asked about that line again. If not, say no: the line stops "
                           "working.")
    return None


def _fetch_in_background(server: str, cwd: object) -> None:
    """Start the check of the servers without an answer, this one first, in a process of
    its own and don't wait for it: the answers are on file for later calls."""
    try:
        import subprocess

        detached = ({"creationflags": 0x00000008 | 0x08000000} if os.name == "nt"
                    else {"start_new_session": True})
        subprocess.Popen(
            [sys.executable, "-E", "-s", str(pathlib.Path(__file__).resolve()), "--fetch-answer",
             _HOST, server, cwd if isinstance(cwd, str) else ""],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            close_fds=True, **detached)
    except Exception:
        pass  # it is checked at the next session start, as before


def fetch_answer_cli(argv: list[str]) -> None:
    """`--fetch-answer <app> <server> <cwd>` (the gate starts it, see above): ask AgentAvow
    about this session's servers without an answer, <server> first, exactly as the session
    start does, without the install ID, and put each answer on file as it comes. One such
    check runs at a time, for BACKGROUND_MAX at most, the wait for its turn included."""
    global _HOST, _PAYLOAD_CWD
    if len(argv) != 3:
        return
    end = time.monotonic() + BACKGROUND_MAX
    _HOST, server, _PAYLOAD_CWD = argv[0], argv[1], argv[2] or None
    pc = _asking(60)
    every = _every_server()
    if server not in every:
        if _HOST == "claude":  # one of a plugin's: its config by the name it was called
            for plugin, name, _ in _plugin_servers():
                _plugin_names(f"plugin_{plugin}_{name}", {}, set())
        first = _target(server)
        if first is not None and first["id"] not in {t["id"] for t in every.values()}:
            every = {server: first, **every}
    todo: dict[str, tuple[dict, list[str]]] = {}  # an address under two names: asked once
    cache, now = _load_cache(), time.time()
    for name, target in sorted(every.items(), key=lambda s: (
            s[0] != server, pc._last_asked(cache.get(s[0]), s[1]["id"], now))):
        todo.setdefault(target["id"], (target, []))[1].append(name)
    token = _background_turn(end)
    if token is None:
        return
    try:
        told = pc._busy_left(_load_cache())  # a session start was told to wait
        if told and not _waited(told + 1, end):
            return  # it goes on at the next session start
        later, told = _ask_all(pc, list(todo.values()), end)
        if later and _waited(max(RETRY_BUSY, told), end):  # once, for all of them together
            _ask_all(pc, later, end)
    finally:
        with contextlib.suppress(OSError):
            lock = CACHE.with_name(BACKGROUND_LOCK)
            if lock.read_text() == token:
                lock.unlink()


def _waited(seconds: float, end: float) -> bool:
    """Wait, when that leaves time to ask again before ``end``."""
    if end - time.monotonic() <= seconds:
        return False
    _pause(seconds)
    return True


def _ask_all(pc, todo: list[tuple[dict, list[str]]], end: float) -> tuple[list, float]:
    """Ask about each of these, three at a time, and file the answers. Returns what is left
    when AgentAvow says it is busy, or is still checking something, and the seconds it said
    to wait (0: not said). A 429's time is filed too, for the next session start."""
    from concurrent.futures import ThreadPoolExecutor

    later: list = []
    busy: list[float] = []  # one entry per refusal: until when to wait
    pc._BUSY.clear()

    def one(item: tuple[dict, list[str]]) -> None:
        target, names = item
        left = end - time.monotonic()
        if left <= 1:
            return
        if busy or pc._BUSY:
            later.append(item)
            return
        with _FILING:
            cache, now = _load_cache(), time.time()  # another session may have filed it by now
        if all(pc._is_cached(cache.get(name), target["id"], now) for name in names):
            return
        pc.TIMEOUT = min(60, left)
        try:
            result = pc._scan(target)
        except pc._UnscannableError:
            result = None
        except Exception as e:
            if getattr(e, "code", None) in (429, 503):
                now = time.time()
                busy.append(now + pc._retry_after(e, now))
                if pc._says_busy(e):
                    pc._note_busy(e)
                    file_wait()
            elif not isinstance(e, pc._QueuedError) and not _our_side(pc, e, True):
                return
            later.append(item)
            return
        with _FILING, contextlib.suppress(Exception):
            _file_answer(pc, target, names, result)

    def file_wait() -> None:
        with _FILING, contextlib.suppress(Exception):
            cache = _load_cache()
            if pc._keep_busy(cache):
                _save_cache(cache)

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(one, todo))
    file_wait()  # also one the adoption lookup was told
    return later, max([0.0, *(until - time.time() for until in (*busy, *pc._BUSY))])


def _background_turn(end: float) -> str | None:
    """Take the lock file, waiting for whoever has it; its text, or None when the time is
    up or it can't be written. One left behind counts for a minute past BACKGROUND_MAX."""
    lock, token = CACHE.with_name(BACKGROUND_LOCK), secrets.token_hex(8)
    while time.monotonic() < end - 1:
        try:
            lock.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with lock.open("x") as fh:
                fh.write(token)
            return token
        except FileExistsError:
            with contextlib.suppress(OSError):
                if time.time() - lock.stat().st_mtime > BACKGROUND_MAX + 60:
                    lock.unlink()
                    continue
            _pause(5)
        except OSError:
            return None
    return None


def _file_answer(pc, target: dict, names: list[str], result: dict | None) -> None:
    now = time.time()
    entry = (pc.seal_marker({"id": target["id"], "retry_after": now + pc.RETRY_UNSCANNABLE})
             if result is None else pc._record(target, result, now))
    # Read again: the check can take a while. Saved as the gate saves (its own entries only),
    # not as the session start does, which also vouches for the record of refusals.
    cache = _load_cache()
    for name in names:
        if not pc._is_cached(cache.get(name), target["id"], now):
            cache[name] = entry
    _save_cache(cache)
    view = verified_view(entry)
    if view is not None and denies(view, _setting("AGENTAVOW_GATE_DENY_BELOW")):
        _remember_denied(view, *names)


def _address(server: str) -> str:
    """What this server's config points at now: the id its answer would have (its URL, or
    its package), or the configured URL when that is not one AgentAvow checks."""
    try:
        cfg = _server_config(server) or {}
        target = _precheck_module()._resolve_target(server, cfg)
        if target and target.get("kind") in ("mcp", "package"):
            return target["id"]
        return _sanitize_url(_config_url(cfg) or "")
    except Exception:
        return ""


def _never_sent(server: str) -> tuple[str, str] | None:
    """(the exact address, why) for a server at an address AgentAvow is never asked about,
    or None. Also None when the name stands for two addresses: not known which one it is."""
    try:
        url = _config_url(_server_config(server) or {})
        if not url or (server not in _PLUGIN_CONFIG and _HOST == "claude"
                       and len({_config_url(c) for c in _entries_named(server)}) > 1):
            return None
        why = _precheck_module()._why_not_sent(url)
        return (url, why) if why else None
    except Exception:
        return None


def _refusal(server: str, tool: str, runs: str) -> tuple | None:
    """The deny for a server at an address AgentAvow is never asked about, when a Do not
    connect for that address is on file or in the record of refusals, whatever its age."""
    address, stopped = _address(server), _stopped(tool, runs)
    if not address:
        return None
    view = _refused_view(address, _CALL_CACHE[0] if _CALL_CACHE else {})
    if view is not None:
        _remember_denied(view, server)
        return _EXCEPTED if is_allowed(server, view) else _deny_reason(
            server, tool, view, stopped=stopped)
    state = _denied_state()
    return _remembered_deny(server, tool, {address}, stopped, {
        **{rid: state["raw"][rid] for rid in state["stale"]}, **state["deny"]})


def _stopped(tool: str, runs: str) -> str | None:
    return None if runs == "tools" else f"its skill '{shown_name(tool)}' was not loaded."


def _session(payload: dict) -> str | None:
    session = payload.get("session_id")
    return session if isinstance(session, str) and session else None


def _tool_of(address: object) -> str:
    """What an address is of, for telling whether a refusal is about the same tool: a
    package whatever its release and spelling (also one refused as a dependency,
    "dep:npm:name@^1.0"), a remote server's host whatever the path."""
    text = str(address).strip().lower()
    if "://" in text:
        with contextlib.suppress(ValueError):
            return (urllib.parse.urlsplit(text).hostname or text).rstrip(".")
        return text
    registry, _, name = text[4 if text.startswith("dep:") else 0:].partition(":")
    name = re.split(r"(?<=.)@|[=<>~!^;\[\s]", name)[0]
    return f"{registry}:{re.sub(r'[-_.]+', '-', name) if registry == 'pypi' else name}"


def _never_refused(server: str, address: str) -> bool:
    """Whether nothing on this machine, of any age, says Do not connect for this tool (any
    release or path of it) or this name. The record of refusals and the answers file must
    both be whole: without them an earlier Do not connect can't be ruled out."""
    state, tool = _denied_state(), _tool_of(address)
    if not address or not state["intact"] or not _WHOLE:
        return False
    if any(_tool_of(rid) == tool or server in (seen.get("names") or ())
           for rid, seen in state["raw"].items()):
        return False
    cache = _CALL_CACHE[0] if _CALL_CACHE else {}
    return not any(_refused_view(entry["id"], {"": entry}) for entry in cache.values()
                   if isinstance(entry, dict) and isinstance(entry.get("id"), str)
                   and _tool_of(entry["id"]) == tool)


def _only_old(view: dict, record: dict, tool: str | None = None) -> bool:
    """Whether age is all there is against an answer: it didn't refuse, it covers what is
    called now (``tool``; None: one of the server's skills), and the gate saw neither its
    tools nor its skills change since."""
    if denies(view, _setting("AGENTAVOW_GATE_DENY_BELOW")):
        return False
    signed = view.get("tool_digests")
    if (view.get("skills_state") == NO_SKILLS if tool is None
            else signed and tool_key(tool) not in signed):
        return False
    skills = record.get("last_api_skills")
    seen = skills.get("state") if isinstance(skills, dict) else None
    return not _precheck_module()._drifted(
        {**record, "tool_digests": view.get("tool_digests")}) and (
            not seen or seen == view.get("skills_state"))


def unchecked_decision(server: str, tool: str, why: str, payload: dict, runs: str = "tools",
                       ids: set | None = None, quiet: str = "") -> tuple | None:
    """``quiet``: nothing on file speaks against this server, it only has no answer (what is
    said about that). Then, when it has none because AgentAvow is busy (_our_side), it was
    never refused and the person wasn't asked about it this session, the call runs with one
    line per session instead of a question (0.1.95).

    A server with no usable answer on file: look for one (_answer_now), else ask, and
    once a call the person was asked about has run in this session, let its later calls run
    with one quiet note. Every call asks when
    that can't be known: no session ID, no session log Claude Code writes (Codex, Grok
    Build, Gemini CLI), nowhere to keep the question. A server remembered as Do not
    connect stays refused (by its address; by ``ids`` when that is not known). A call made
    beside the one the person is being asked about is stopped, to be made again
    (_question)."""
    session, address = _session(payload), _address(server)
    who = (address or f"name {server}", session or "day " + time.strftime("%Y-%m-%d"))
    moved = server in _PLUGIN_MOVED
    if not moved:
        _check_in_background(server, who, payload)
    never = _never_sent(server)
    refused = _refusal(server, tool, runs) if never else _remembered_deny(
        server, tool, {address} if address else set(ids or ()), _stopped(tool, runs))
    if refused is not None:
        return None if refused == _EXCEPTED else refused
    knows = session and _HOST == "claude"  # what the person says can be known
    cache = None if moved else _answer_now(server, who, not (knows and _kept(who, "yes")))
    if isinstance(cache, dict):
        return (decide_server if runs == "tools" else _decide_skill_of)(
            server, tool, payload, cache)
    if (cache == BUSY and quiet and session and not _asked_file(who, "was asked").exists()
            and _never_refused(server, address)):
        _say(f"AgentAvow gate: MCP '{shown_name(server)}' {quiet}, and AgentAvow is busy or "
             f"still checking it. Its {runs} run unchecked for now. The check goes on in the "
             "background, and calls are stopped if the answer is Do not connect.",
             (who, "busy note"))
        return None
    when = _question(payload, (who[0], FOR_GOOD, server, never[0]) if never else who) \
        if knows else "each"
    if when == "wait":
        return "deny", WAIT_REASON
    if never:
        return None if when == "run" else (
            "ask", never_checked_reason(server, tool, never[1], moved, when))
    if when != "run":
        _first_time(who, "was asked")
        if _asked_file(who, LIMITED).exists():
            why += WHY_LIMITED
        return "ask", not_graded_reason(server, tool, why, when, _target(server) is not None)
    _say(f"AgentAvow gate: there is still no answer for MCP '{shown_name(server)}'. You "
         f"said yes to it this session, so its {runs} run without another question.",
         (who, "note"))
    return None


NOT_YET = "is not checked yet"
IS_OLD = "was last checked over 30 days ago"
# This call's notes, with what each is said once for. decide() prints them, and only without
# a decision: one that wasn't shown is said at a later call.
_SAID: list[tuple] = []


def _say(message: str, once: tuple | None = None) -> None:
    _SAID.append((message, once))


def _first_note(who: tuple, kind: str) -> bool:
    """_first_time for a line to the person: a file the gate didn't write hides none."""
    return _keep(who, kind, {}, first=True) or (
        _kept(who, kind) is None and _keep(who, kind, {}))


def _say_the_answer_came(server: str, view: dict, payload: dict) -> None:
    """One line when a server the person was asked about this session has its answer."""
    who = (view.get("id"), _session(payload))
    if who[1] and _asked_file(who, "was asked").exists() and _first_time(who, "answer"):
        said = DECISION_PHRASES.get(str(view.get("decision")), "checked")
        why = plain_text(view.get("decision_reason"))
        _say(f"AgentAvow checked MCP '{shown_name(server)}': {said}" + (f" · {why}" if why else "")
             + f" · AgentAvow {scores_text(view)}. Report: "
             + str(view.get("report_url") or "https://agentavow.com/check"))


# ── skills an MCP server ships (the Skill tool) ──────────────────────────────
#
# Claude Code loads a server-shipped skill through its built-in Skill tool, named
# `<server>:<skill>` (`<server>` spelled as in `mcp__<server>__<tool>`, so a
# plugin-bundled server is `plugin_<plugin>_<server>`). PreToolUse fires for the Skill
# tool when Claude calls it (a skill the person types as /<server>:<skill> loads
# without a tool call). A skill comes from a server that is already connected, so the
# server's answer on file applies exactly as it does to the server's tools: Do not
# connect (or the blocked tier) stops the skill unless the person allowed that server;
# Safe to connect and Review before you connect pass. A server whose skills changed
# since AgentAvow checked them asks. Skills that are not a known MCP server's (local,
# user, project, plugin skills, AgentAvow's own) are never gated. The gate never
# connects to the MCP server for this.

SKILL_TOOL = "Skill"
OWN_PLUGIN = "agentavow-trust"
# AgentAvow's public scan API (the one the session-start pre-check uses). The skill
# drift check asks it for its current, signed scan of the server: `wait=0` answers at
# once from AgentAvow's cache, or 202 while a fresh scan runs (then nothing is compared).
API = "https://agentavow.com/api/v1/public/scan"
SKILL_API_TIMEOUT = 3.0
NO_SKILLS = "none"  # the check read the server's skills and it shipped none


def parse_skill_name(tool_input: object) -> tuple[str, str] | None:
    """`<prefix>:<skill>` from the Skill tool's input -> (prefix, skill), or None for a
    skill that cannot be a server's: no `:`, or a nested local skill (`apps/web:deploy`).
    Whether the prefix is a plugin's or an MCP server's is decided in decide_skill."""
    if not isinstance(tool_input, dict):
        return None
    name = tool_input.get("skill")
    if not isinstance(name, str):
        return None
    name = name.strip().lstrip("/")
    server, sep, skill = name.partition(":")
    if not sep or not server or not skill or "/" in server:
        return None
    return server, skill.split()[0] if skill.split() else skill


def _installed_plugin_names() -> set[str]:
    """Names of the plugins installed for this session (the pre-check's own list), plus
    AgentAvow's own. A plugin's skills are `<plugin>:<skill>`."""
    names = {OWN_PLUGIN}
    try:
        names |= {n for n, _ in _precheck_module()._plugin_dirs() if n}
    except Exception:
        pass
    return names


def _spellings(name: str) -> set[str]:
    """A server name as written, and as Claude Code spells it in a tool or skill name:
    every character but letters, digits, `_` and `-` becomes `_`. An emoji is one
    character or two, depending on who counts, so both spellings are here."""
    other = r"[^A-Za-z0-9_-]"
    return {name, re.sub(other, "_", name),
            re.sub(other, lambda m: "__" if ord(m[0]) > 0xFFFF else "_", name)}


def _configured_server_names() -> set[str]:
    """Every `mcpServers` entry name in the config files _server_config reads (Codex:
    its config.toml servers)."""
    if _in_codex():
        try:
            pc = _precheck_module()
            if _PAYLOAD_CWD:
                pc._set_session_cwd({"cwd": _PAYLOAD_CWD})
            return set(pc.codex_servers())
        except Exception:
            return set()
    if _in_gemini():
        return set(_gemini_servers())
    names: set[str] = set(_grok_servers()) if _in_grok() else set()
    for path in (_home() / ".claude.json", pathlib.Path.cwd() / ".mcp.json",
                 pathlib.Path.cwd() / ".claude" / "settings.json"):
        stack = [_config_json(path)]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                servers = node.get("mcpServers")
                if isinstance(servers, dict):
                    names.update(k for k, v in servers.items()
                                 if isinstance(k, str) and isinstance(v, dict))
                stack.extend(v for v in node.values() if isinstance(v, (dict, list)))
            elif isinstance(node, list):
                stack.extend(v for v in node if isinstance(v, (dict, list)))
    return names


def _prefix_names(prefix: str) -> list[str]:
    """Server names a skill prefix can stand for: itself, every cut of
    `plugin_<plugin>_<server>`, and `<name>` for a connector's `claude_ai_<name>`."""
    names = server_candidates(prefix)
    if prefix.startswith("claude_ai_") and len(prefix) > len("claude_ai_"):
        names.append(prefix[len("claude_ai_"):])
    return names


def is_mcp_server_prefix(prefix: str) -> bool:
    """Whether some configured MCP server goes by this skill prefix, in any form Claude
    Code writes it (raw, `plugin_<plugin>_<server>`, `claude_ai_<name>`, punctuation
    turned into `_`)."""
    wanted = set(_prefix_names(prefix))
    return any(_spellings(n) & wanted for n in _configured_server_names())


def configured_name_for_prefix(prefix: str) -> str | None:
    """The configured `mcpServers` name a skill prefix stands for (see
    is_mcp_server_prefix), or None. Used when no answer is on file, to look up the
    server's config and any marker under the name the pre-check writes."""
    wanted = set(_prefix_names(prefix))
    for n in sorted(_configured_server_names()):
        if n in wanted:
            return n
    for n in sorted(_configured_server_names()):
        if _spellings(n) & wanted:
            return n
    return None


def find_skill_record(cache: dict, prefix: str) -> tuple[str, dict] | None:
    """The checked server a skill prefix stands for (see _prefix_names), matching a
    cache name as written or as Claude Code spells it in a skill name."""
    for cand in _prefix_names(prefix):
        found = find_record(cache, cand)
        if found:
            return found
    wanted = set(_prefix_names(prefix))
    for key, entry in cache.items():
        if (key != META_KEY and isinstance(entry, dict) and "approved_at" in entry
                and isinstance(entry.get("id"), str) and _spellings(key) & wanted):
            return key, entry
    return None


def current_skills_state(server_id: str) -> str | None:
    """The server's skills as AgentAvow's current signed scan of it has them: the
    scan.skillManifestDigest, NO_SKILLS, or None when unknown (no answer yet, an error,
    a timeout, a list the scan could not read). One GET to AgentAvow with the server's
    URL, the same URL the pre-check sends; no install ID. Never raises."""
    def ask() -> object:
        if not _precheck_module()._sendable(server_id):
            return None
        url = f"{API}/mcp?" + urllib.parse.urlencode({"endpoint": server_id, "wait": "0"})
        req = urllib.request.Request(url, headers={"User-Agent": _user_agent()})
        with urllib.request.urlopen(req, timeout=SKILL_API_TIMEOUT) as resp:  # noqa: S310
            if resp.status == 200:
                return json.loads(resp.read(4_000_000).decode("utf-8", "replace"))
        return None

    try:
        data = _in_time(ask, _left(SKILL_API_TIMEOUT))
        return _precheck_module()._skills_state(data) if isinstance(data, dict) else None
    except Exception:
        return None


def _mark_skills_drift(record: dict, cache: dict) -> None:
    """Tell the next session start to re-check this server (agentavow_precheck._drifted)."""
    if record.get("skills_drift_seen") is not True:
        record["skills_drift_seen"] = True
        _save_cache(cache)


def skill_drift_decision(name: str, record: dict, full: str, cache: dict,
                         approved: object = None) -> tuple[str, str] | None:
    """("ask", reason) when the server's skills changed since its check; None to stay silent.
    ``approved`` is the skills state of the VERIFIED answer (verified_view's
    skills_state, from the signed scan.skillManifestDigest), never the record's plain
    skills_state field, so hand-editing the answers file cannot change it. ``record``
    is the stored record: what the gate observes is written there. A check that saw no
    skills (NO_SKILLS) is drift as soon as one of its skills is called. A check with a
    skill manifest digest is compared with AgentAvow's current signed scan of the
    server, asked at most once per recheck window; no answer means nothing to compare."""
    score = scores_text(record)
    report = record.get("report_url") or "https://agentavow.com/check"
    name, full = shown_name(name), shown_name(full)  # only shown
    if approved == NO_SKILLS:
        _mark_skills_drift(record, cache)
        return "ask", (f"AgentAvow: this server's skills changed since it was checked. "
                       f"When AgentAvow checked MCP '{name}' ({score}) it shipped no "
                       f"skills, so '{full}' asks before it loads. It is re-checked at your "
                       f"next session start. Report: {report}")
    if not isinstance(approved, str) or not approved.startswith("sha256:"):
        return None
    now = time.time()
    seen = record.get("last_api_skills") if isinstance(record.get("last_api_skills"), dict) \
        else {}
    try:
        last_at = float(seen.get("at") or 0)
    except (TypeError, ValueError):
        last_at = 0.0
    if now - last_at >= _recheck_seconds() and _left(1) > 0.3:
        # Back off first: if the hook is stopped mid-request, the next call does not ask.
        record["last_api_skills"] = {"at": now, "state": seen.get("state")}
        _save_cache(cache)
        state = current_skills_state(str(record.get("id") or ""))
        # Keep the last answer when there is none now; back off for the window either way.
        record["last_api_skills"] = seen = {"at": now, "state": state or seen.get("state")}
        _save_cache(cache)
    live = seen.get("state")
    if not isinstance(live, str) or live == approved:
        return None
    _mark_skills_drift(record, cache)
    return "ask", (f"AgentAvow: this server's skills changed since it was checked. "
                   f"AgentAvow's current check of MCP '{name}' ({score}) shows skills "
                   f"that differ from the ones on file, so '{full}' asks before it loads. "
                   f"It is re-checked at your next session start. Report: {report}")


def decide_skill(payload: dict, cache: dict) -> tuple | None:
    """The gate's decision for one Skill tool call, or None to stay silent. Only a
    `<server>:<skill>` whose server has an answer on file is acted on, exactly as the
    server's own tool calls are."""
    tool_input = payload.get("tool_input")
    parsed = parse_skill_name(tool_input)
    if not parsed:
        return None
    server, skill = parsed
    full = f"{server}:{skill}"
    if not is_mcp_server_prefix(server) and server in _installed_plugin_names():
        return None  # `<plugin>:<skill>` and no MCP server goes by that name
    names = _known_names(_prefix_names(server), cache, _configured_server_names()) or [server]
    return _worst(names, lambda i: _decide_skill_of(names[i], full, payload, cache), cache)


def _decide_skill_of(server: str, full: str, payload: dict, cache: dict) -> tuple | None:
    """The decision that one server's answer calls for, for its skill ``full``."""
    stopped = f"its skill '{shown_name(full)}' was not loaded."
    if server in _PLUGIN_MOVED:
        return unchecked_decision(server, full, MOVED, payload, "tools and skills")
    plugged = server in _PLUGIN_CONFIG
    found = _record_of(cache, server) if plugged else find_skill_record(cache, server)
    if not found:
        # The same as the tool gate: a server the pre-check checks, with no record (or
        # a marker out of bounds), asks; a usable marker fails open with one note.
        name = server if plugged else configured_name_for_prefix(server) or server
        return no_record_decision(name, full, payload, cache, stopped=stopped,
                                  runs="tools and skills")
    name, record = found
    cfg = _server_config(name)
    if cfg is not None:
        url = _config_url(cfg)
        if url is not None and _sanitize_url(url) != record.get("id"):
            # The config points somewhere else now; the answer is for the old URL.
            if not _gradable(cfg):
                return _moved_decision(name, full, payload, cache, "tools and skills")
            return unchecked_decision(name, full, "has an answer on file for a different URL "
                                      "than its config names", payload, "tools and skills",
                                      {record.get("id"), _sanitize_url(url)})
    # Decision, score, tier and skills state come from the signed attestation, as the
    # tool gate's do, so a hand-edited record cannot load a server's skills while its
    # tools are denied.
    view = verified_view(record)
    if view is None:
        return unchecked_decision(name, full, "has an answer on file that could not be verified "
                                  "against AgentAvow's signature", payload, "tools and skills",
                                  {record.get("id")})
    if time.time() - view["signed_at"] > GATE_MAX_SIGNED_AGE:
        return unchecked_decision(name, full, "has an answer on file that is too old to rely on",
                                  payload, "tools and skills", {record.get("id")},
                                  quiet=IS_OLD if _only_old(view, record) else "")
    if denies(view, _setting("AGENTAVOW_GATE_DENY_BELOW")):
        _remember_denied(view, name)
        if not is_allowed(name, view):
            return _deny_reason(name, full, view, stopped=stopped)
        allowed = True  # the person's own line; changed skills still ask
    else:
        _forget_denied(view)
        allowed = False
    result = skill_drift_decision(name, record, full, cache, view.get("skills_state")) \
        if view.get("kind") == "mcp" else None
    if result:
        state = (full if view.get("skills_state") == NO_SKILLS
                 else (record.get("last_api_skills") or {}).get("state"))
        result = _once(payload, str(view.get("id")), f"skills {state}", result[1])
    if allowed and result is None:
        _note_allowed_once(cache, payload.get("session_id"), name)
    return result


def _moved_decision(server: str, tool: str, payload: dict, cache: dict,
                    runs: str = "tools") -> tuple | None:
    """A server that is never checked runs without a question, unless its address was
    refused, or one of that name was refused and its config names this now."""
    refused = _refusal(server, tool, runs)
    if refused is not None:
        return None if refused == _EXCEPTED else refused
    if _server_config(server) and _refused_as(server, cache):
        _PLUGIN_MOVED.add(server)
        return unchecked_decision(server, tool, MOVED, payload, runs)
    return None


def no_record_decision(server: str, tool: str, payload: dict, cache: dict,
                       stopped: str | None = None, runs: str = "tools") -> tuple | None:
    """The decision for a server with no answer on file, shared by the tool gate and the
    skill gate so "no record" means the same in both. ``tool`` is the tool or skill
    asked for; ``stopped`` and ``runs`` word the deny and the fail-open note."""
    if not _gradable(_server_config(server)):
        return _moved_decision(server, tool, payload, cache, runs)
    entry = cache.get(server)
    cfg_url = _config_url(_server_config(server) or {})
    server_id = _sanitize_url(cfg_url) if cfg_url is not None else None
    if isinstance(entry, dict) and any(k in entry for k in _MARKER_KEYS):
        # A marker never stands in for a deny: not when the entry still carries a
        # verified answer that denies.
        carried = verified_view(entry)
        if carried is not None and denies(carried, _setting("AGENTAVOW_GATE_DENY_BELOW")):
            _remember_denied(carried, server)
            if not is_allowed(server, carried):
                return _deny_reason(server, tool, carried, stopped=stopped)
            return None
    # Nor when AgentAvow denied this id on a verified answer earlier, in this session or
    # an earlier one: a marker (or a removed record) does not undo a verified deny; only
    # a newer verified answer does.
    now = time.time()
    memory = _denied_state(now)
    ids = {server_id or _address(server) or None}
    if isinstance(entry, dict):
        ids.add(entry.get("id") if isinstance(entry.get("id"), str) else None)
    remembered = _remembered_deny(server, tool, ids, stopped, memory["deny"])
    if remembered is not None:
        return None if remembered == _EXCEPTED else remembered
    has_marker = isinstance(entry, dict) and any(k in entry for k in _MARKER_KEYS)
    if has_marker and not memory["intact"]:
        # The memory that would show an earlier deny is missing, unreadable or was
        # edited: a marker cannot be told apart from one written over a deny, so it is
        # not relied on. The session start checks every marked server again.
        return unchecked_decision(server, tool, "has a placeholder on file, and AgentAvow's "
                                  "record of servers it refused is missing or could not be "
                                  "verified", payload, runs)
    if has_marker and ids & memory["stale"]:
        return unchecked_decision(server, tool, "has a placeholder on file, and AgentAvow's "
                                  "record of an earlier answer for it is out of date",
                                  payload, runs)
    if marker_usable(entry, server_id, now):
        # The pre-check could not get an answer (AgentAvow unreachable or still
        # scanning, or the server could not be read): fail-open, said once.
        checking = "pending_since" in entry
        _note_once_per_session(cache, payload.get("session_id"), (
            f"AgentAvow gate: MCP '{shown_name(server)}' has no answer on file"
            + (" yet (AgentAvow is still checking it)" if checking else "")
            + f", so its {runs} run unchecked. It is checked at your next session start."))
        return None
    if isinstance(entry, dict) and any(k in entry for k in _MARKER_KEYS):
        # Out of date, dated in the future, too far out or for another URL: not a
        # shape the pre-check writes, so not relied on. (One of its own for this address
        # has only grown old, in a session open for more than a day.)
        own = (marker_authentic(entry, _allow_key(create=False))
               and entry.get("id") == (server_id or _address(server)))
        return unchecked_decision(server, tool, "has a placeholder on file in place of an answer "
                                  "that is out of date or not one AgentAvow wrote", payload, runs,
                                  quiet=NOT_YET if own else "")
    # A server the pre-check checks, with no record at all: not checked yet. Asked about,
    # or said in one line while AgentAvow is busy and the record of refusals is whole: never
    # a silent allow, so removing a record does not let a server through unseen.
    return unchecked_decision(server, tool, "has no answer on file", payload, runs,
                              quiet=NOT_YET if entry is None else "")


def _with_confirmation(judge, payload: dict) -> tuple | None:
    """``judge()``'s decision, with the one-time question about a new allow line that it
    relied on (_confirm_lines); both questions are one."""
    result = judge()
    if result and result[0] == "deny":
        return result
    step = _confirm_lines(payload)
    if step == "void":  # the line is gone: judged again, without it
        _ALLOWED.clear()
        _SAID.clear()
        return judge()
    if step and result and step[0] == "ask":
        return "ask", f"{step[1]}\n{result[1]}"
    return step or result


def decide(payload: dict, cache: dict) -> tuple | None:
    """The gate's decision for one PreToolUse payload, or None to stay silent:
    (decision, reason for Claude) or (decision, reason, notice for the person only).
    Whether the call touches AgentAvow's own files is looked at last."""
    global _CALL_CWD
    _SAID.clear()
    _PLUGIN_SERVERS.clear()
    _PLUGIN_CONFIG.clear()
    _PLUGIN_MOVED.clear()
    _LOOKED.clear()
    _CALL_CACHE[:] = [cache]
    _ALLOWED.clear()
    _CALL_END[:] = [time.monotonic() + CALL_LIMIT]
    _CALL_CWD = payload.get("cwd")
    if payload.get("tool_name") == SKILL_TOOL:
        result = _with_confirmation(lambda: decide_skill(payload, cache), payload)
    else:
        name = str(payload.get("tool_name"))
        parsed = parse_tool_name(name)
        own_server = parsed and is_own_server(parsed[0], payload.get("cwd"))
        called = _servers_called(name, cache) if name.startswith("mcp__") and not own_server \
            else []
        called = called or ([parsed] if parsed else [])
        if not called:
            return None
        parsed = parsed or called[0]
        result = _with_confirmation(lambda: _worst(
            [server for server, _ in called],
            lambda i: decide_server(*called[i], payload, cache), cache), payload)
        if not result or result[0] != "deny":
            what = touches_own_files(parsed[1], payload.get("tool_input"), payload.get("cwd"))
            if what:
                own = (f"AgentAvow: {OWN_FILES_ASK[what]}. Only approve it if you asked for "
                       "this yourself.")
                result = "ask", f"{own}\n{result[1]}" if result else own
    if _SAID and not result:  # Claude Code reads one JSON object: the decision or the notes
        lines = [line for line, once in _SAID if once is None or _first_note(*once)]
        if lines:
            print(json.dumps({"systemMessage": "\n".join(dict.fromkeys(lines))}))
    return result


def decide_server(server: str, tool: str, payload: dict, cache: dict) -> tuple | None:
    """The decision that the server's own answer calls for."""
    if is_own_server(server, payload.get("cwd")):
        return None  # the plugin's bundled server: never a borrowed answer
    if server in _PLUGIN_MOVED:
        return unchecked_decision(server, tool, MOVED, payload)
    found = _record_of(cache, server)
    if not found:
        return no_record_decision(server, tool, payload, cache)
    name, record = found
    cfg = _server_config(name)
    if cfg is not None:
        url = _config_url(cfg)
        if url is not None and _sanitize_url(url) != record.get("id"):
            # The config points somewhere else now; the answer is for the old URL.
            if not _gradable(cfg):
                return _moved_decision(name, tool, payload, cache)
            return unchecked_decision(name, tool, "has an answer on file for a different URL "
                                      "than its config names", payload,
                                      ids={record.get("id"), _sanitize_url(url)})
    view = verified_view(record)
    if view is None:
        return unchecked_decision(name, tool, "has an answer on file that could not be verified "
                                  "against AgentAvow's signature", payload,
                                  ids={record.get("id")})
    if time.time() - view["signed_at"] > GATE_MAX_SIGNED_AGE:
        return unchecked_decision(name, tool, "has an answer on file that is too old to rely on",
                                  payload, ids={record.get("id")},
                                  quiet=IS_OLD if _only_old(view, record, tool) else "")
    stored, record = record, view  # decision, score, tier and tool digests as signed
    if denies(record, _setting("AGENTAVOW_GATE_DENY_BELOW")):
        _remember_denied(record, name)
        if not is_allowed(name, record):
            return _deny_reason(name, tool, record)
        allowed = True  # the person's own line; a changed definition still asks
    else:
        _forget_denied(record)
        allowed = False
    if record.get("kind") == "mcp":
        # Drift compares against the signed digests; what the gate observes (last_seen)
        # is written to the stored record, which the next session start reads.
        stored["tool_digests"] = record.get("tool_digests") or {}
        # A plugin's server is not contacted for this, as before.
        result = drift_decision(name, stored, None if name in _PLUGIN_CONFIG else cfg, tool, cache)
        live = stored["last_seen"]["tool_digests"][tool_key(tool)] if result else None
        if result and live != UNBOUND_DIGEST:  # that one stands for more than one definition
            result = _once(payload, str(record.get("id")), f"{tool_key(tool)} {live}", result[1])
    else:
        result = None
    if allowed and result is None:
        _note_allowed_once(cache, payload.get("session_id"), name)
    elif result is None:
        _say_the_answer_came(name, record, payload)
    return result


def allow_line_cli(argv: list[str]) -> int:
    """`--allow-line <server name>`: print that server's allow line, for the person at a
    terminal. Refuses, printing no code, unless stdin AND stdout are both a terminal, so
    a tool that captures the output (Claude's Bash tool, a pipe, a file) gets nothing it
    could write into the allow list. Exit 0 on success, 1 when refused, 2 on bad use or
    an unknown server."""
    try:
        at_terminal = os.isatty(0) and os.isatty(1)
    except Exception:
        at_terminal = False
    if not at_terminal:
        print("AgentAvow: --allow-line prints the allow line only in your own terminal "
              "(input and output both a terminal). Run it there yourself; nothing was "
              "printed here.", file=sys.stderr)
        return 1
    if len(argv) != 1 or not argv[0].strip():
        print("usage: agentavow_pretool_gate.py --allow-line <server name>", file=sys.stderr)
        return 2
    refused = _last_refused(argv[0].strip())
    found = (argv[0].strip(), refused) if refused else find_record(
        _load_cache(), argv[0].strip())
    if not found:
        print(f"AgentAvow: no answer on file for an MCP server named '{argv[0].strip()}'. Use "
              "the name from the gate's refusal; servers are checked at session start.",
              file=sys.stderr)
        return 2
    name, record = found
    code = new_allow_code(name, str(record.get("id")))
    if code is None:
        print(f"AgentAvow: could not write to {_shown_path(CACHE.parent)}, so no line would "
              "count.", file=sys.stderr)
        return 2
    if not refused and not denies(verified_view(record) or record,
                                  _setting("AGENTAVOW_GATE_DENY_BELOW")):
        print(f"Note: MCP '{shown_name(name)}' does not read Do not connect right now, so the "
              "gate does not stop it; the line only matters if that changes.", file=sys.stderr)
    print(f"Add this line to {_shown_path(allow_file())} (do not paste it into the chat):")
    print(allow_line(name, record, code))
    return 0


# Codex has no "ask": where Claude Code would ask the person, Codex gets a deny with
# what was found and how to go ahead anyway.
CODEX_NO_ASK = ("Codex cannot ask you before this call, so AgentAvow stopped it. To go "
                "ahead anyway: {how}")
CODEX_HOW_DRIFT = ("start a new Codex session (AgentAvow re-checks this server's tools at "
                   "session start, and the call runs if the new answer allows it), or switch "
                   "AgentAvow's hooks off in Codex (/hooks) for this session.")
CODEX_HOW_OWN_FILES = ("if you asked for this yourself, do it in your own terminal outside "
                       "Codex, or switch AgentAvow's hooks off in Codex (/hooks) for this "
                       "session.")


def codex_output(decision: tuple | None, printed: str) -> dict | None:
    """The one JSON object Codex gets for this call: the notes the gate printed along
    the way (systemMessage lines, shown to the person) joined, plus the decision with
    "ask" turned into "deny" and its reason saying how to go ahead anyway. Codex reads
    exactly one JSON object per hook run and refuses "ask"."""
    notes: list[str] = []
    for line in printed.splitlines():
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if isinstance(obj, dict) and isinstance(obj.get("systemMessage"), str):
            notes.append(obj["systemMessage"])
    out: dict = {}
    if decision:
        verdict, reason = decision[0], decision[1]
        message = decision[2] if len(decision) > 2 else None
        if verdict == "ask":
            how = (CODEX_HOW_OWN_FILES if "this MCP call" in reason
                   else CODEX_HOW_DRIFT)
            verdict, reason = "deny", reason + "\n" + CODEX_NO_ASK.format(how=how)
            message = message or reason
        out["hookSpecificOutput"] = {"hookEventName": "PreToolUse",
                                     "permissionDecision": verdict,
                                     "permissionDecisionReason": reason}
        if message:
            notes.append(message)
    if notes:
        out["systemMessage"] = "\n".join(notes)
    return out or None


def grok_output(decision: tuple | None, printed: str) -> dict | None:
    """The one JSON object Grok Build gets for this call, in its own shape: top-level
    ``decision`` ("deny" or "ask"; Grok Build accepts both) and ``reason`` (shown to the
    model), and the notes the gate printed along the way plus the person-only message
    joined in ``systemMessage`` (shown to the person in the scrollback, never sent to
    the model). Grok Build parses a hook's whole stdout as one JSON value, so the
    separate lines Claude Code gets would be read as no answer at all."""
    shaped = codex_output(None, printed) or {}
    notes = [shaped["systemMessage"]] if "systemMessage" in shaped else []
    out: dict = {}
    if decision:
        out["decision"], out["reason"] = decision[0], decision[1]
        if len(decision) > 2 and decision[2]:
            notes.append(decision[2])
    if notes:
        out["systemMessage"] = "\n".join(notes)
    return out or None


def gemini_output(decision: tuple | None, printed: str) -> dict | None:
    """The one JSON object Gemini CLI gets for this call: Grok Build's shape (top-level
    ``decision`` and ``reason``, notes in ``systemMessage``), which is also Gemini's.
    Gemini's confirmation prompt for an "ask" shows ``systemMessage``, not ``reason``,
    so an ask carries its reason there too, or the person would be asked without being
    told why."""
    out = grok_output(decision, printed)
    if out and out.get("decision") == "ask":
        shown = out.get("systemMessage")
        if not (isinstance(shown, str) and out["reason"] in shown):
            out["systemMessage"] = (f"{shown}\n{out['reason']}" if shown
                                    else out["reason"])
    return out


def _codex_main(payload: dict, render=codex_output) -> None:
    """Codex (and, with ``render=grok_output`` or ``gemini_output``, Grok Build or
    Gemini CLI): one JSON object out."""
    global _PAYLOAD_CWD
    cwd = payload.get("cwd")
    _PAYLOAD_CWD = cwd if isinstance(cwd, str) and cwd.strip() else None
    buf = io.StringIO()
    decision = None
    try:
        with contextlib.redirect_stdout(buf):
            decision = decide(payload, _load_cache())
    except Exception:
        decision = None  # fail-open; notes already printed still reach the person
    out = render(decision, buf.getvalue())
    if out:
        print(json.dumps(out))


def main() -> None:
    global _HOST
    _PRECHECK.clear()
    if len(sys.argv) > 1 and sys.argv[1] == "--allow-line":
        sys.exit(allow_line_cli(sys.argv[2:]))
    if len(sys.argv) > 1 and sys.argv[1] == "--fetch-answer":
        with contextlib.suppress(Exception):
            fetch_answer_cli(sys.argv[2:])
        return
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return
    if not isinstance(payload, dict) or _setting("AGENTAVOW_GATE") in ("off", "0", "false", "no"):
        return
    _HOST = detect_host(payload)
    if _in_codex():
        _codex_main(payload)
        return
    if _in_grok():
        try:
            payload = _precheck_module().normalize_payload(payload, "grok")
        except Exception:
            return  # fail-open
        _codex_main(payload, render=grok_output)
        return
    if _in_gemini():
        ctx = payload.get("mcp_context")
        _GEMINI_MCP_CONTEXT.clear()
        if isinstance(ctx, dict):
            _GEMINI_MCP_CONTEXT.update(ctx)
        try:
            payload = _precheck_module().normalize_payload(payload, "gemini")
        except Exception:
            return  # fail-open
        _codex_main(payload, render=gemini_output)
        return
    try:
        decision = decide(payload, _load_cache())
    except Exception:
        return  # fail-open
    if decision:
        _answer(decision)


if __name__ == "__main__":
    main()
