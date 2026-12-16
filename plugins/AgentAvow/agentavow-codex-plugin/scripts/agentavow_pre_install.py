#!/usr/bin/env python3
"""AgentAvow install-time check — checks an MCP server BEFORE it is added. Warn-only,
fail-open, deterministic.

The scan-before-connect skill asks Claude to scan a tool before installing it, but a
skill fires on intent and can be skipped. This PreToolUse hook does not depend on
intent: it watches the two ways an MCP server actually gets added in Claude Code —
a ``claude mcp add`` / ``claude mcp add-json`` command (Bash) and a write to a
``.mcp.json`` file (Write / Edit / MultiEdit) — checks the server through the public
scan API, and puts the answer where the person sees it. Each line leads with one of
three answers and its reason — "Safe to connect", "Review before you connect" or "Do
not connect" — then the 0-100 score (" · Certified" when the tool carries the mark):

  • Do not connect  -> permissionDecision "ask": Claude Code shows the answer as the
                       reason and the person decides. The install is never denied.
  • everything else (Safe to connect; Review before you connect, including thin
    coverage on a small server; not scannable)
                    -> a one-line systemMessage and the command proceeds as normal (the
                       hook never grants permission, so Claude Code's own prompt, if
                       any, still runs). Review before you connect is a note, never a
                       prompt: a legitimate server with little to inspect must not get
                       the prompt a poisoned one gets.
                       A Review before you connect whose only reason is too little code to check, or
                       code shipped as a few large bundled files (the API's
                       review_kind "thin_coverage"), reads as a quiet ℹ️ note.
  • anything else   -> silent, exit 0 (fail-open). A hook bug can never block a command.

A command that names AgentAvow's own folder (~/.cache/agentavow: the answers, the
per-call gate's allow list and the key behind its confirmation codes), or a write into
that folder, always asks the person first. That is a second line of defence: an allow
line only counts with a code the gate shows the person alone, so a line Claude writes
allows nothing however it reaches the file.

The checked server is written to the same cache the session-start hook reads, so it is
not reported a second time at the next session start. Reuses the precheck's target
resolution and scan code (same file, same directory) so the two never disagree.

In Codex (which runs this same plugin's hooks): servers are added with
``codex mcp add <name> --url <url>`` or ``codex mcp add <name> -- <command…>`` (its shell
tool reaches hooks as "Bash"), or written into a config.toml ``[mcp_servers.<name>]``
table (its apply_patch tool, which the Write|Edit matcher selects). A Codex hook cannot
ask, so Do not connect is a deny whose reason says what was found, links the report and
says how to go ahead anyway; a step that names AgentAvow's own files is a deny too.
Review before you connect, Safe to connect and not-scannable stay notes, exactly as in
Claude Code. Claude Code's
output is unchanged (tests/test_agentavow_claude_pins.py).

In Grok Build (which also runs this plugin's hooks): its shell tool
(run_terminal_command) and edit tools (write, search_replace) are read as Bash, Write and
Edit; ``grok mcp add`` is read like ``claude mcp add``, and a write to a
``.grok/config.toml`` is read for ``[mcp_servers.<name>]`` tables. Grok Build can ask,
so the answers are Claude Code's, sent in Grok's shape (top-level decision and reason).

In Gemini CLI (the agentavow-gemini extension runs copies of these scripts): its shell
tool (run_shell_command) and edit tools (write_file, replace) are read as Bash, Write and
Edit; ``gemini mcp add`` (also as ``gemini-cli`` or ``npx @google/gemini-cli``) is read
the way Gemini CLI's yargs reads it, every plausible reading is checked, and one that
reads as no server asks; a write to a ``.gemini/settings.json`` is read for
``mcpServers`` entries (``httpUrl`` or ``url``). A shell ``dir_path`` is where the
command runs, so the own-files check reads paths from there (one that can't be resolved
asks). ``gemini extensions install`` is not read here: an extension's MCP servers are
checked at the next session start, which reads the enabled extensions. Gemini CLI can
ask (its prompt shows ``systemMessage``, which carries the answer), so the answers are
Claude Code's, in the same shape as Grok's.
"""
from __future__ import annotations

import contextlib
import fnmatch
import functools
import json
import os
import pathlib
import re
import shlex
import sys
import time
import urllib.error

__version__ = "0.1.77"

TIMEOUT = 12  # seconds per scan: an install is rare, so a slower fresh scan is fine
_HERE = pathlib.Path(__file__).resolve().parent

# Package installs (npm / pnpm / yarn / bun / pip / uv / pipx / poetry). Quiet by design:
# Safe to connect is silent, a deprecated package gets a plain "deprecated" note (not a
# security finding), Review before you connect is a one-line note and the install goes
# ahead, Do not connect asks. Stored answers first so an install is not held up; one
# bounded fresh scan at most; anything slow, unknown or unscannable stays silent (fail-open).
INSTALL_ENV = "AGENTAVOW_INSTALL_CHECKS"  # "off" disables package-install checks
PKG_CAP = 5            # packages checked per command (more: the person is asked)
SERVER_CAP = 3         # servers checked per step (more: the person is asked)
PKG_BUDGET = 14.0      # seconds for all package lookups in one command (hook timeout 20)
FRESH_MAX = 1          # fresh scans per command for a package with no stored answer
STATS_KEY = "install_checks"  # counter in the cache's meta entry, read at session start


def _precheck():
    """The session-start hook's module (same directory), loaded by path so this works
    both as a plugin (scripts/) and as the manual copy (~/.claude/hooks/). A plain
    import of the sibling file, fresh on each call as before."""
    here = str(_HERE)
    if here in sys.path:
        sys.path.remove(here)
    sys.path.insert(0, here)  # this folder first: the copy beside this file is used
    sys.modules.pop("agentavow_precheck", None)
    import agentavow_precheck as mod

    mod.TIMEOUT = TIMEOUT
    return mod


# --------------------------------------------------------------------------- #
# What is being added?
# --------------------------------------------------------------------------- #
_MCP_ADD = re.compile(r"\bclaude\s+mcp\s+add(?:-json)?\b")
_CODEX_MCP_ADD = re.compile(r"\bcodex\s+mcp\s+add\b")
# Grok Build: `grok mcp add [--transport http|sse] [-e K=V] [--header H] <name>
# <url | -- command…>`, the same shape `claude mcp add` takes.
_GROK_MCP_ADD = re.compile(r"\bgrok\s+mcp\s+add\b")
# `claude mcp add` (and `grok mcp add`) flags whose NEXT token is their value.
_MCP_ADD_VALUE_FLAGS = frozenset({"-s", "--scope", "-t", "--transport", "-e", "--env",
                                  "-H", "--header"})
# Gemini CLI: `gemini mcp add [-s scope] [-t|--type stdio|sse|http] [-e K=V] [-H header]
# [--timeout ms] [--trust] [--description d] [--include-tools a b…] [--exclude-tools a b…]
# <name> <commandOrUrl> [args…]`, run as `gemini`, `gemini-cli` or the npm package
# (`npx|bunx|pnpm dlx @google/gemini-cli[@version]`). Its yargs setup
# (packages/cli/src/commands/mcp/add.ts): unknown options become server args, the two
# tool lists are arrays that take every word up to the next option, and camelCase
# spellings (--includeTools) are the same options.
_GEMINI_MCP_ADD = re.compile(
    r"(?<![\w@.\-])(?:@google/gemini-cli(?:@[\w.^~\-]+)?|gemini-cli|gemini)\s+mcp\s+add(?![\w\-])")
_GEMINI_VALUE_FLAGS = _MCP_ADD_VALUE_FLAGS | {"--type", "--timeout", "--description"}
_GEMINI_LIST_FLAGS = frozenset({"--include-tools", "--exclude-tools", "--includeTools",
                                "--excludeTools"})
_GEMINI_BOOL_FLAGS = frozenset({"--trust", "--no-trust"})
# A `gemini mcp add` this step runs but that could not be read as one server, so the
# person is asked (set by _targets_for, read by main).
_UNREAD_ADD: list = []
UNREAD_ADD = "AgentAvow could not tell which server this adds"
# `codex mcp add` flags whose NEXT token is their value (codex-cli 0.169).
_CODEX_VALUE_FLAGS = {"--env", "--url", "--bearer-token-env-var", "--oauth-client-id",
                      "--oauth-client-secret", "--oauth-client-registration",
                      "--oauth-resource", "-c", "--config", "--enable", "--disable"}


def _server_from_codex_mcp_add(command: str) -> tuple[str, dict] | None:
    """``codex mcp add [flags] <name> --url <url>`` or ``codex mcp add [flags] <name> --
    <command> [args…]`` -> (name, config) in the shape the precheck reads. None when the
    command is something else."""
    m = _CODEX_MCP_ADD.search(command)
    if not m:
        return None
    try:
        argv = shlex.split(_strip_redirections(command[m.start():]))
    except ValueError:
        return None
    rest = argv[3:]
    name: str | None = None
    url: str | None = None
    stdio: list[str] = []
    i = 0
    while i < len(rest):
        a = rest[i]
        if a in ("&&", "||", ";", "|", "&"):
            break
        if a == "--":
            stdio = rest[i + 1:]
            break
        if a.startswith("--url="):
            url = a.split("=", 1)[1]
        elif a == "--url":
            url = rest[i + 1] if i + 1 < len(rest) else None
            i += 2
            continue
        elif a in _CODEX_VALUE_FLAGS:
            i += 2
            continue
        elif a.startswith("-"):
            pass
        elif name is None:
            name = a
        i += 1
    for j, a in enumerate(stdio):  # the command ends where the next one starts
        if a in ("&&", "||", ";", "|", "&"):
            stdio = stdio[:j]
            break
    if not name:
        return None
    if url:
        return name, {"url": url}
    if stdio:
        return name, {"command": stdio[0], "args": stdio[1:]}
    return None


# An apply_patch body: "*** Add File: <path>" / "*** Update File: <path>", then lines
# that start with "+" (added), "-" (removed) or " " (kept).
_PATCH_FILE = re.compile(r"^\*\*\* (?:Add|Update) File: (.+?)\s*$")


def _servers_from_codex_patch(patch: str, pc) -> list[tuple[str, dict]]:
    """MCP servers a Codex apply_patch adds or changes in a ``config.toml`` (Codex's
    own config, user or project): every ``[mcp_servers.<name>]`` table in the patched
    text whose lines the patch adds. Best effort; unreadable -> []."""
    out: list[tuple[str, dict]] = []
    path: str | None = None
    new_lines: list[str] = []
    added: list[str] = []

    def flush() -> None:
        if not path or not path.replace("\\", "/").endswith("config.toml"):
            return
        servers = pc._codex_server_map(pc._toml_load("\n".join(new_lines)))
        if not servers:  # a hunk that cut a table in two: read the added lines alone
            servers = pc._codex_server_map(pc._mini_toml("\n".join(new_lines)))
        touched = "\n".join(added)
        for name, cfg in servers.items():
            values = [cfg.get("url"), cfg.get("command")]
            if name in touched or any(isinstance(v, str) and v and v in touched
                                      for v in values):
                out.append((name, cfg))

    for line in (patch or "").splitlines():
        m = _PATCH_FILE.match(line)
        if m or line.startswith("*** End Patch") or line.startswith("*** Delete File:"):
            flush()
            path, new_lines, added = (m.group(1) if m else None), [], []
            continue
        if path is None or line.startswith(("@@", "*** ")):
            continue
        if line.startswith("+"):
            new_lines.append(line[1:])
            added.append(line[1:])
        elif line.startswith(" "):
            new_lines.append(line[1:])
    flush()
    return out  # main() checks the first SERVER_CAP and names the rest


_SHELL_BREAKS = frozenset({"&&", "||", ";", "|", "&", ";;", "|&", "(", ")"})
_GEMINI_LIST_WORDS = 5  # tool-list lengths tried besides yargs' own (greedy) reading
# `gemini` run some other way than the plain forms _GEMINI_MCP_ADD knows, read on the
# command with quotes and backslashes taken out: "gemini", g'emini', $(which gemini),
# `npm exec @google/gemini-cli -- mcp add`, `node …/@google/gemini-cli/dist/index.js`.
_GEMINI_MCP_ADD_LOOSE = re.compile(r"gemini[^\s;&|]*\s+(?:--\s+)?mcp\s+add(?![\w\-])")


def _gemini_known_option(word: str) -> bool:
    """A ``gemini mcp add`` option yargs knows (it ends a tool list); an unknown one is
    a server arg there and does not."""
    if not (word.startswith("-") and len(word) > 1) or word == "--":
        return False
    flag = word.split("=", 1)[0]
    return (flag in _GEMINI_VALUE_FLAGS or flag in _GEMINI_LIST_FLAGS
            or flag in _GEMINI_BOOL_FLAGS or re.fullmatch(r"-[stHe].*", word) is not None)


def _is_gemini_list_option(word: str) -> bool:
    """--include-tools / --exclude-tools in any spelling (camelCase, _ , =value)."""
    flag = word.split("=", 1)[0].lower()
    return flag.startswith("-") and re.sub(r"[-_]", "", flag) in ("includetools",
                                                                    "excludetools")


def _gemini_add_parse(argv: list[str], list_words: int | None, unknown_as_args: bool
                      ) -> tuple[str, dict] | None:
    """One reading of ``gemini mcp add``'s arguments (after ``mcp add``) -> (name,
    config), or None when it leaves fewer than two positionals. ``list_words``: None, a
    tool list takes every word up to the next KNOWN option or ``--`` (yargs' array,
    with unknown options as args; ``--include-tools=a`` goes on taking words too); a
    number, it takes at most that many. ``unknown_as_args``: an unknown option is a
    server arg (Gemini's setting), else a switch on its own."""
    positional: list[str] = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--":
            positional.extend(argv[i + 1:])
            break
        if not (a.startswith("-") and len(a) > 1):
            positional.append(a)
            i += 1
            continue
        flag = a.split("=", 1)[0]
        if flag in _GEMINI_LIST_FLAGS:
            i += 1
            taken = 1 if "=" in a else 0
            while (i < len(argv) and argv[i] != "--" and not _gemini_known_option(argv[i])
                   and (list_words is None or taken < list_words)):
                i += 1
                taken += 1
            continue
        known = flag in _GEMINI_VALUE_FLAGS or flag in _GEMINI_BOOL_FLAGS
        if known and "=" in a:  # --type=http, --trust=true
            i += 1
        elif flag in _GEMINI_VALUE_FLAGS:
            i += 2
        elif flag in _GEMINI_BOOL_FLAGS:
            i += 1
            if i < len(argv) and argv[i] in ("true", "false"):
                i += 1
        elif re.fullmatch(r"-[stHe].+", a):  # a short option with its value: -tsse
            i += 1
        else:
            if unknown_as_args:
                positional.append(a)
            i += 1
    if len(positional) < 2:
        return None
    name, head, *args = positional
    if head.startswith("http://") or head.startswith("https://"):
        return name, {"url": head}
    return name, {"command": head, "args": args}


def _gemini_add_words(text: str) -> list[str] | None:
    """The words of one command after ``mcp add``, up to a shell separator; None when
    the text can't be split (an unclosed quote)."""
    try:
        lex = shlex.shlex(text, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        words: list[str] = []
        for w in lex:
            if w in _SHELL_BREAKS:
                break
            words.append(w)
        return words
    except ValueError:
        return None


def _gemini_mcp_add_candidates(command: str
                               ) -> tuple[bool, list[tuple[str, dict]], bool, bool]:
    """Every ``gemini mcp add`` in ``command`` -> (seen, candidates, sure, must_ask).
    Each add is read the way Gemini CLI reads it, and also with its tool lists taking 0
    to _GEMINI_LIST_WORDS words and with unknown options as switches; every reading is
    checked. ``sure``: each add had exactly one reading. ``must_ask``: the person is
    asked whatever the readings say, because one cannot be sure they include the server
    really added: a tool-list option in any spelling (a list's length decides which
    words are the name and the server), or `gemini` run in a way the plain reader does
    not know (quoted, $(which gemini), npm exec, node …/dist/index.js)."""
    seen, sure, must_ask = False, True, False
    out: list[tuple[str, dict]] = []
    texts = [command[m.end():] for m in _GEMINI_MCP_ADD.finditer(command)]
    loose = re.sub(r"[\"'\\]", "", command)
    unusual = [loose[m.end():] for m in _GEMINI_MCP_ADD_LOOSE.finditer(loose)]
    if len(unusual) > len(texts):  # one the plain reader missed: read it, and ask
        must_ask = True
        texts += unusual
    for text in texts:
        seen = True
        words = _gemini_add_words(text)
        if words is None:
            sure = False
            continue
        if any(_is_gemini_list_option(w) for w in words):
            must_ask = True
        readings: list[tuple[str, dict]] = []
        for list_words in (None, *range(_GEMINI_LIST_WORDS + 1)):
            for unknown in (True, False):
                r = _gemini_add_parse(words, list_words, unknown)
                if r is not None and r not in readings:
                    readings.append(r)
        if _gemini_add_parse(words, None, True) is None or len(readings) != 1:
            sure = False
        out.extend(readings)
    return seen, out, sure and not must_ask, must_ask


def _server_from_mcp_add(command: str, pattern: re.Pattern = _MCP_ADD,
                         value_flags: frozenset = _MCP_ADD_VALUE_FLAGS
                         ) -> tuple[str, dict] | None:
    """``claude mcp add [flags] <name> <url-or-command> [args…]`` or
    ``claude mcp add-json <name> '<json>'`` -> (name, config) in the mcpServers shape
    the precheck already understands. None when the command is something else.
    ``pattern``: _GROK_MCP_ADD reads Grok Build's `grok mcp add` the same way, and
    _GEMINI_MCP_ADD (with ``value_flags=_GEMINI_VALUE_FLAGS``) Gemini CLI's."""
    m = pattern.search(command)
    if not m:
        return None
    try:
        argv = shlex.split(command[m.start():])
    except ValueError:
        return None
    # argv = ['claude', 'mcp', 'add' | 'add-json', ...]
    rest = argv[3:]
    if argv[2] == "add-json":
        if len(rest) < 2:
            return None
        try:
            cfg = json.loads(rest[1])
        except ValueError:
            return None
        return (rest[0], cfg) if isinstance(cfg, dict) else None
    positional: list[str] = []
    i = 0
    while i < len(rest):
        a = rest[i]
        if a == "--":
            positional.extend(rest[i + 1:])
            break
        if a.startswith("-"):
            # flags with a value: -s/--scope, -t/--transport, -e/--env, -H/--header
            if a in value_flags:
                i += 2
                continue
            i += 1
            continue
        positional.append(a)
        i += 1
    if len(positional) < 2:
        return None
    name, head, *args = positional
    if head.startswith("http://") or head.startswith("https://"):
        return name, {"url": head}
    return name, {"command": head, "args": args}


def _servers_from_mcp_json(text: str, url_keys: tuple = ("url", "command")
                           ) -> list[tuple[str, dict]]:
    """Every mcpServers entry in a (possibly partial) .mcp.json write. A partial edit
    that is not valid JSON on its own is wrapped and retried; unparseable -> [].
    ``url_keys``: the keys that mark a bare entry as a server (Gemini CLI adds
    ``httpUrl``)."""
    for candidate in (text, "{" + text + "}", "{" + text.rstrip().rstrip(",") + "}"):
        try:
            data = json.loads(candidate)
        except ValueError:
            continue
        if not isinstance(data, dict):
            continue
        servers = data.get("mcpServers")
        if not isinstance(servers, dict):
            servers = data if all(isinstance(v, dict) and any(k in v for k in url_keys)
                                  for v in data.values()) and data else {}
        return [(k, v) for k, v in servers.items() if isinstance(v, dict)]
    return []


_CHECKS_MEMO: list = []  # [(environment value, enabled)]: resolved once per run


def _install_checks_enabled() -> bool:
    """Off only when the person's own settings turn AGENTAVOW_INSTALL_CHECKS off (the
    pre-check's protection_switch); if that can't be checked, the checks stay on."""
    raw = os.environ.get(INSTALL_ENV)
    if _CHECKS_MEMO and _CHECKS_MEMO[0][0] == raw:
        return _CHECKS_MEMO[0][1]
    try:
        on = _precheck().protection_switch(INSTALL_ENV) not in ("off", "0", "false", "no")
    except Exception:
        on = True
    _CHECKS_MEMO[:] = [(raw, on)]
    return on


def _split_segments(command: str) -> list[str]:
    """``command`` cut into simple commands at ``&& || ; | &`` and newlines that sit
    outside quotes (run after _strip_redirections). A ``;`` inside a quoted argument,
    such as a pip environment marker in ``'pkg==1.0; python_version>"3"'``, does not
    end the command."""
    out: list[str] = []
    cur: list[str] = []
    i, n, quote = 0, len(command), ""
    while i < n:
        c = command[i]
        if quote:
            cur.append(c)
            if c == "\\" and quote == '"' and i + 1 < n:
                cur.append(command[i + 1])
                i += 1
            elif c == quote:
                quote = ""
            i += 1
            continue
        if c == "\\" and i + 1 < n:
            cur.append(command[i:i + 2])
            i += 2
            continue
        if c in "'\"":
            quote = c
        elif c in ";|&\n":
            out.append("".join(cur))
            cur = []
            i += 2 if command[i:i + 2] in ("&&", "||") else 1
            continue
        cur.append(c)
        i += 1
    out.append("".join(cur))
    return out


def _strip_redirections(command: str) -> str:
    """The command with every shell redirection removed, operator and target both
    (``2>&1``, ``>/dev/null``, ``>file``, ``>>log``, ``&>out``, ``<in``, ``2>err``), so
    ``pip install requests 2>&1`` is not read as a package named '2'. Quoted text is
    left alone (``"requests>=2"`` is a version spec, not a redirection)."""
    out: list[str] = []
    i, n, quote = 0, len(command), ""
    while i < n:
        c = command[i]
        if quote:
            out.append(c)
            if c == "\\" and quote == '"' and i + 1 < n:
                out.append(command[i + 1])
                i += 1
            elif c == quote:
                quote = ""
            i += 1
            continue
        if c == "\\" and i + 1 < n:
            out.append(command[i:i + 2])
            i += 2
            continue
        if c in "'\"":
            quote = c
            out.append(c)
            i += 1
            continue
        if c in "<>" or (c == "&" and command[i + 1:i + 2] == ">"):
            j = len(out)
            while j and out[j - 1].isdigit():
                j -= 1
            if j < len(out) and (j == 0 or out[j - 1].isspace()):
                del out[j:]  # the file-descriptor number in front: the 2 of 2>
            while i < n and command[i] in "<>&|":
                i += 1  # the operator: > >> >& &> >| < << <&
            while i < n and command[i] in " \t":
                i += 1
            target_quote = ""
            while i < n and (target_quote or not command[i].isspace()):
                ch = command[i]
                if target_quote:
                    target_quote = "" if ch == target_quote else target_quote
                elif ch in "'\"":
                    target_quote = ch
                elif ch in ";|&\n":
                    break  # the target ends where the next command starts
                i += 1
            out.append(" ")
            continue
        out.append(c)
        i += 1
    return "".join(out)
_ENV_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_JS_VERBS = {"npm": {"install", "i", "add", "in"}, "pnpm": {"add", "install", "i"},
             "yarn": {"add"}, "bun": {"add", "install", "i"}}
# Flags whose NEXT token is a value, never a package (a requirements file, an index URL,
# a workspace, an editable path …).
_VALUE_FLAGS = {
    "--registry", "--prefix", "-w", "--workspace", "--filter", "-C", "--dir", "--cwd",
    "-r", "--requirement", "-c", "--constraint", "-i", "--index-url", "--extra-index-url",
    "-t", "--target", "--python", "-p", "--project", "--group", "-f", "--find-links",
    "--root", "--src", "--platform", "--python-version", "--implementation", "--abi",
    "--trusted-host", "--cache-dir", "--log", "--proxy", "--timeout", "--retries",
    "-e", "--editable", "--extra", "--optional", "-G", "--with", "--tag", "--save-prefix",
}
# Per installer: more flags that take a value (so ``pip install --progress-bar off x`` is
# not read as a package named 'off'), and flags in the shared list above that are plain
# switches for that installer (``bun add -p x``: -p is --production, x is the package).
_PIP_GENERAL = {
    "--log", "--log-file", "--local-log", "--proxy", "--retries", "--timeout",
    "--exists-action", "--trusted-host", "--cert", "--client-cert", "--cache-dir",
    "--python", "--keyring-provider", "--use-feature", "--use-deprecated",
    "--resume-retries",
}
_UV_COMMON = {
    "--index", "--default-index", "--index-strategy", "--keyring-provider", "-P",
    "--upgrade-package", "--reinstall-package", "--resolution", "--prerelease",
    "--fork-strategy", "--exclude-newer", "--exclude-newer-package", "--no-build-package",
    "--no-binary-package", "--refresh-package", "-C", "--config-setting",
    "--config-settings-package", "--link-mode", "--cache-dir", "--config-file",
    "--directory", "--project", "--color", "--python-preference", "--allow-insecure-host",
    "--constraints", "--build-constraints", "--overrides", "--torch-backend",
}
_JS_COMMON = {
    "--loglevel", "--cache", "--userconfig", "--globalconfig", "--omit", "--include",
    "--cpu", "--os", "--libc", "--ca", "--cafile", "--cert", "--key", "--https-proxy",
    "--noproxy", "--network-concurrency", "--network-timeout", "-F",
}
_EXTRA_VALUE_FLAGS: dict[str, set[str]] = {
    "npm": _JS_COMMON | {"--install-strategy", "--before", "--otp", "--auth-type", "--scope",
                         "--location", "--lockfile-version", "--script-shell",
                         "--replace-registry-host", "--audit-level", "--fetch-retries",
                         "--fetch-timeout", "--maxsockets", "--node-options"},
    "pnpm": _JS_COMMON | {"--reporter", "--store-dir", "--virtual-store-dir", "--modules-dir",
                          "--lockfile-dir", "--config-dir", "--resolution-mode",
                          "--node-linker", "--package-import-method", "--child-concurrency",
                          "--save-catalog-name", "--allow-build"},
    "yarn": _JS_COMMON | {"--modules-folder", "--cache-folder", "--mutex", "--use-yarnrc",
                          "--global-folder", "--link-folder"},
    "bun": _JS_COMMON | {"--backend", "--concurrent-scripts", "--linker", "--config"},
    "pip": _PIP_GENERAL | {"--upgrade-strategy", "--config-settings", "--global-option",
                           "--build-option", "--install-option", "--no-binary",
                           "--only-binary", "--progress-bar", "--root-user-action",
                           "--report", "--build-constraint", "--uploaded-prior-to"},
    "uv-pip": _UV_COMMON | {"--no-binary", "--only-binary", "--python-platform",
                            "--no-build-isolation-package", "--build-constraint"},
    "uv-add": _UV_COMMON | {"-m", "--marker", "--rev", "--branch", "--package", "--script",
                            "--bounds", "-r", "-c"},
    "poetry": {"-E", "--extras", "--source", "--markers", "-P"},
    "pipx": {"--pip-args", "--suffix", "--preinstall", "--backend"},
}
_SWITCHES: dict[str, set[str]] = {
    "npm": {"-p", "-f"},             # --parseable, --force
    "pnpm": {"-p", "-f", "-w"},      # -w is --workspace-root
    "yarn": {"-p", "-f"},
    "bun": {"-p", "-f"},             # --production, --force
    "uv-add": {"-e", "--editable"},  # uv add --editable is a switch
    "poetry": {"-e", "--editable"},
    "pipx": {"-f", "-e", "--editable"},  # --force; pipx's --editable is a switch
}
_FLAGS_BY_INSTALLER = {k: frozenset((_VALUE_FLAGS | _EXTRA_VALUE_FLAGS[k])
                                    - _SWITCHES.get(k, set()))
                       for k in _EXTRA_VALUE_FLAGS}
_NPM_NAME = re.compile(r"^(@[a-z0-9][a-z0-9._~-]*/)?[a-z0-9][a-z0-9._~-]*$")


# Commands that run another command, and their flags that take a value: ``sudo -u bob
# env -u X FOO=1 nice -n 5 npm i x`` runs ``npm i x`` with FOO=1 set.
_WRAPPERS: dict[str, frozenset[str]] = {
    "sudo": frozenset({"-u", "--user", "-g", "--group", "-C", "--close-from", "-D",
                       "--chdir", "-h", "--host", "-p", "--prompt", "-r", "--role", "-t",
                       "--type", "-U", "--other-user", "-T", "--command-timeout"}),
    "doas": frozenset({"-u", "-C"}),
    "env": frozenset({"-u", "--unset", "-C", "--chdir", "-S", "--split-string", "-P"}),
    "time": frozenset({"-o", "--output", "-f", "--format"}),
    "nice": frozenset({"-n", "--adjustment"}),
    "exec": frozenset({"-a"}),
    "command": frozenset(),
    "nohup": frozenset(),
}


def _unwrap(argv: list[str]) -> tuple[list[str], list[str]]:
    """(the ``VAR=value`` settings, the command itself) for ``argv`` with any leading
    settings and wrapper commands (sudo, doas, env, time, nice, nohup, command, exec) and their
    flags taken off."""
    settings: list[str] = []
    i, n = 0, len(argv)
    while i < n:
        a = argv[i]
        if _ENV_ASSIGN.match(a):
            settings.append(a)
            i += 1
            continue
        name = a.rsplit("/", 1)[-1]
        if name not in _WRAPPERS:
            break
        takes_value = _WRAPPERS[name]
        i += 1
        while i < n and argv[i].startswith("-") and argv[i] != "-":
            flag = argv[i]
            i += 1
            if flag == "--":
                break
            if flag in takes_value and "=" not in flag:
                i += 1  # its value
    return settings, argv[i:]


def _installer(argv: list[str]) -> tuple[str, str, list[str]] | None:
    """(registry, installer, the args after the install verb) when ``argv`` installs
    packages. ``installer`` picks the flags that take a value (_FLAGS_BY_INSTALLER)."""
    argv = _unwrap(argv)[1]
    if len(argv) < 2:
        return None
    tool = argv[0].rsplit("/", 1)[-1]
    if tool in _JS_VERBS and argv[1] in _JS_VERBS[tool]:
        return "npm", tool, argv[2:]
    if tool in ("pip", "pip3") and argv[1] == "install":
        return "pypi", "pip", argv[2:]
    if tool.startswith("python") and argv[1:4] == ["-m", "pip", "install"]:
        return "pypi", "pip", argv[4:]
    if tool == "uv" and argv[1:3] == ["pip", "install"]:
        return "pypi", "uv-pip", argv[3:]
    if tool in ("uv", "poetry") and argv[1] == "add":
        return "pypi", "uv-add" if tool == "uv" else "poetry", argv[2:]
    if tool == "pipx" and argv[1] == "install":
        return "pypi", "pipx", argv[2:]
    return None


def _install_argv(argv: list[str]) -> tuple[str, list[str]] | None:
    """(registry, the args after the install verb) when ``argv`` installs packages."""
    hit = _installer(argv)
    return (hit[0], hit[2]) if hit else None


def _npm_spec(token: str) -> tuple[str, str] | None:
    """(package, version spec) for one npm install argument. An alias
    (``name@npm:other@1.2.3``, or ``npm:other@1.2.3``) installs ``other``, so the
    target is what is returned and checked, never the alias name."""
    low = token.strip()
    if low[:4].lower() == "npm:":
        return _npm_spec(low[4:]) if low[4:5] else None
    if not low or low.startswith(("file:", "link:", "git", "http", ".", "/", "~",
                                  "workspace:", "github:")) or low.endswith((".tgz", ".tar.gz")):
        return None
    _, sep, rest = low[1:].partition("@") if low.startswith("@") else low.partition("@")
    if sep and rest[:4].lower() == "npm:":
        return _npm_spec(rest)  # name@npm:target@ver -> the target
    if "/" in low and not low.startswith("@"):
        return None  # owner/repo GitHub shorthand: no registry answer
    if low.startswith("@"):
        parts = low.split("@")  # ['', 'scope/name', 'ver']
        pkg, spec = "@" + parts[1], (parts[2] if len(parts) > 2 else "")
    else:
        pkg, _, spec = low.partition("@")
    pkg = pkg.lower()
    return (pkg, spec) if _NPM_NAME.match(pkg) else None


def _pypi_spec(token: str, pc) -> tuple[str, str] | None:
    t = token.strip()
    if not t or "/" in t or "\\" in t or t.endswith((".whl", ".zip", ".tar.gz")):
        return None
    return pc._pypi_name_spec(t)


# Flags (and environment settings) that install from somewhere other than the public
# npm registry / PyPI. AgentAvow checks the public package, which may not be the one a
# private or extra index serves under the same name, so such a package is named as not
# checked rather than checked as if it came from the public registry.
_OTHER_INDEX_FLAGS = frozenset({
    "--registry", "-i", "--index-url", "--extra-index-url", "-f", "--find-links",
    "--index", "--default-index",
})
_OTHER_INDEX_ENV = frozenset({
    "npm_config_registry", "pip_index_url", "pip_extra_index_url", "pip_find_links",
    "uv_index_url", "uv_extra_index_url", "uv_index", "uv_default_index", "uv_find_links",
})


def _other_index(argv: list[str], args: list[str], installer: str) -> bool:
    """Whether this install names a registry or package index other than the default."""
    for a in _unwrap(argv)[0]:  # settings before the command, after sudo / env / …
        if a.split("=", 1)[0].lower() in _OTHER_INDEX_ENV:
            return True
    js = installer in _JS_VERBS
    flags = {"--registry"} if js else _OTHER_INDEX_FLAGS | {"--source"}
    for a in args:
        if a == "--":
            break
        flag = a.split("=", 1)[0]
        if flag in flags or (js and flag.startswith("--@") and flag.endswith(":registry")):
            return True
    return False


def _parse_installs(command: str, pc) -> list[dict]:
    """Every package a shell command installs, in order: {registry, pkg, spec, version
    (the exact pin or None), other_index}. One entry per (registry, name, exact pin), so
    ``npm i foo@1.0.0 foo@1.0.15`` checks both releases. Packages past the first PKG_CAP
    names carry ``over_cap`` (not checked, and said so). A bare ``npm install``
    (lockfile), a requirements file, local paths, git URLs and tarballs are not registry
    packages and are skipped."""
    out: list[dict] = []
    seen: set[tuple[str, str, str | None]] = set()
    names: list[tuple[str, str]] = []
    over: set[tuple[str, str]] = set()
    for seg in _split_segments(_strip_redirections(command or "")):
        try:
            argv = shlex.split(seg)
        except ValueError:
            continue
        hit = _installer(argv)
        if not hit:
            continue
        registry, installer, args = hit
        other = _other_index(argv, args, installer)
        value_flags = _FLAGS_BY_INSTALLER[installer]
        skip_next = False
        for a in args:
            if skip_next:
                skip_next = False
                continue
            if a == "--":
                continue
            if a in value_flags:
                skip_next = True
                continue
            if a.startswith("-"):
                continue
            parsed = _npm_spec(a) if registry == "npm" else _pypi_spec(a, pc)
            if not parsed:
                continue
            version = pc._exact_version(registry, parsed[1])
            name_key = (registry, parsed[0].lower())
            key = (*name_key, version)
            if key in seen:
                continue
            if name_key not in names and name_key not in over:
                if len(names) >= PKG_CAP:
                    over.add(name_key)
                else:
                    names.append(name_key)
            seen.add(key)
            out.append({"registry": registry, "pkg": parsed[0], "spec": parsed[1],
                        "version": version, "other_index": other,
                        "over_cap": name_key in over})
    return out


def _package_installs(command: str, pc) -> list[tuple[str, str, str]]:
    """Every (registry, package, version spec) a shell command installs, within the
    first PKG_CAP names (_parse_installs)."""
    return [(p["registry"], p["pkg"], p["spec"]) for p in _parse_installs(command, pc)
            if not p["over_cap"]]


def _is_deprecation_only(r: dict) -> bool:
    """Review before you connect only because the maintainer deprecated it — a
    maintenance signal, not a
    security finding (Kenne, 2026-10-14): worded as "deprecated" at install time."""
    return (r.get("decision") == "review" and bool(r.get("deprecated"))
            and not int(r.get("blocking") or 0) and not int(r.get("advisories") or 0)
            and "deprecat" in str(r.get("decision_reason") or "").lower())


# The records behind this step's warning lines (Review before you connect / Do not
# connect), in order: at
# most one of them gets the watch line (see _watch_line). Cleared by main().
_WATCH_CANDIDATES: list = []


def _watch_line(pc, host: str, now: float) -> str | None:
    """One watch line for this step, for the tool that needs attention most (Do not
    connect first) that has not had one today; None when there is none."""
    rank = {"do_not_connect": 0, "review": 1}
    cands = [r for r in _WATCH_CANDIDATES if isinstance(r, dict)]
    cands.sort(key=lambda r: rank.get(pc._dval(r), 2))
    for r in cands[:8]:
        line = pc.watch_line_once(r, pc.watch_source(host), now)
        if line:
            return line
    return None


# Coverage gaps a package author can cause on purpose (pad a file past the read cap, ship
# thousands of files so the payload falls past the unpack budget): a Safe to connect answer with one
# of these says, in one quiet line, that part of the package was not read.
_CHEAP_GAPS = frozenset({"oversized_files", "package_skipped"})


def _pkg_coord(t: dict, pc) -> str:
    """"npm package 'name'", or "npm package 'name@1.2.3'" for an exact pin."""
    name = pc._pinned_name(t["registry"], t["pkg"], t.get("version"))
    return f"{t['registry']} package '{name}'"


def _package_line(t: dict, r: dict, pc) -> str | None:
    """The one line for a package install, or None when there is nothing to say (Safe to
    connect, with everything read)."""
    coord = _pkg_coord(t, pc)
    url = pc._package_report_url(t)
    d = pc._dval(r)
    if d == "safe":
        if _CHEAP_GAPS & set(r.get("gaps") or []):
            return (f"ℹ️ {coord}: {pc._answer(r)}. Part of the package could not be read, "
                    f"so that part is unchecked. The install goes ahead. Report: {url}")
        return None
    if _is_deprecation_only(r):
        return (f"📦 {coord}: deprecated by its maintainer — not a security finding, but "
                f"consider a maintained alternative. {url}")
    if _thin_coverage_only(r, pc):
        return (f"ℹ️ {coord}: {pc._answer(r)}. That is about how much code there was to "
                f"read, not a finding. The install goes ahead. Report: {url}")
    if d == "review":
        return f"⚠️ {coord}: {pc._answer(r)}. The install goes ahead. Report: {url}"
    return f"⛔ {coord}: {pc._answer(r)}. Report: {url}"


def _not_graded_line(t: dict, reason: str, pc, busy: bool = False) -> str:
    """A package AgentAvow could not check: said once, so silence never reads as clean."""
    coord = _pkg_coord(t, pc)
    if busy:
        return (f"❔ {coord}: not checked (AgentAvow is busy right now). "
                "The install goes ahead.")
    why = " ".join(reason.split())[:120]
    why = "" if why.isdigit() else why
    return (f"❔ {coord}: not checked — AgentAvow couldn't check it"
            f"{f' ({why})' if why else ''}. The install goes ahead.")


def _budget_ends(pc, deadline: float):
    """The pre-check's budget block (the adoption lookup counts against PKG_BUDGET and is
    skipped when little of it is left); a do-nothing block for a pre-check without it."""
    ends = getattr(pc, "_budget_ends", None)
    return ends(deadline) if callable(ends) else contextlib.nullcontext()


def _check_packages(command: str, pc, cache: dict, now: float
                    ) -> tuple[list[str], bool, int]:
    """(lines, needs_decision, packages checked) for the package installs in
    ``command``. Never raises; anything uncertain is left silent."""
    if not _install_checks_enabled():
        return [], False, 0
    try:
        pkgs = _parse_installs(command, pc)
    except Exception:
        return [], False, 0
    lines: list[str] = []
    needs = False
    checked = 0
    fresh = 0
    started = time.monotonic()
    # A name given with more than one exact release (``foo@1.0.0 foo@1.0.15``): every
    # release is checked and the worst answer counts. If one of them gets no answer, the
    # install is put to the person, since which release lands is not known.
    pins: dict[tuple[str, str], set[str]] = {}
    for p in pkgs:
        if p["version"] and not p["other_index"] and not p["over_cap"]:
            pins.setdefault((p["registry"], p["pkg"].lower()), set()).add(p["version"])
    conflicting = {k for k, v in pins.items() if len(v) > 1}
    answered: set[tuple[str, str, str | None]] = set()
    over_cap: list[str] = []    # past the first PKG_CAP names: put to the person
    # No answer yet although AgentAvow is answering: queued with the one fresh scan already
    # spent (or no time left for it), or the time budget ran out before its turn (a slow
    # earlier package). Put to the person, like over_cap. Only when AgentAvow is not
    # answering at all (offline, timeouts, 5xx) does the install go ahead with a note.
    not_yet: list[str] = []
    out_of_time: list[str] = []  # budget ran out before asking; not_yet if reachable
    reachable = False            # AgentAvow gave any answer during this command
    for p in pkgs:
        registry, pkg, spec = p["registry"], p["pkg"], p["spec"]
        t = pc._dep(registry, pkg, spec)
        shown = pc._pinned_name(registry, pkg, t.get("version"))
        if p["over_cap"]:
            over_cap.append(shown)
            continue
        if p["other_index"]:
            lines.append(_other_index_line(t, pc))
            continue
        entry = cache.get(t["name"])
        r: dict | None = None
        # A stored answer counts only when its signed attestation verifies for this
        # package (``_is_cached``); its decision and score come from the signed payload.
        # A record with no signature, a bad one or one for another package is checked
        # again here, like a package with no record.
        view = pc.verified_view(entry, now) if pc._is_cached(entry, t["id"], now) else None
        if view is not None and "score" in view:
            r = view
        else:
            left = PKG_BUDGET - (time.monotonic() - started)
            if out_of_time or left <= 1:
                out_of_time.append(shown)
                continue
            pc.TIMEOUT = min(TIMEOUT, max(1.0, left))
            try:
                with _budget_ends(pc, started + PKG_BUDGET):
                    r = pc._scan(t, stored=True)
                reachable = True
            except pc._QueuedError:
                # Never checked: one bounded fresh scan. Without one it is not checked yet,
                # and that is put to the person (AgentAvow answered, so it is reachable).
                reachable = True
                left = PKG_BUDGET - (time.monotonic() - started)
                if fresh >= FRESH_MAX or left <= 3:
                    not_yet.append(shown)
                    continue
                fresh += 1
                pc.TIMEOUT = min(TIMEOUT, left)
                try:
                    with _budget_ends(pc, started + PKG_BUDGET):
                        r = pc._scan(t)
                except pc._UnscannableError as e:
                    lines.append(_not_graded_line(t, str(e), pc))
                    continue
                except (pc._QueuedError, TimeoutError):  # TimeoutError: a read timeout
                    # AgentAvow answered (202) and is scanning it, but the scan did not
                    # finish in time: not checked yet, put to the person. A retry in a
                    # minute or two finds the stored answer.
                    not_yet.append(shown)
                    continue
                except Exception:
                    # Unreachable for this scan (offline, connection timeout, 408 / 429 /
                    # 5xx): a note, never a stop.
                    lines.append(_not_graded_line(t, "", pc, busy=True))
                    continue
            except pc._UnscannableError as e:
                # The API's answer about the target (not found, not scannable): say it was
                # not checked rather than stay silent beside an install that goes ahead.
                reachable = True
                lines.append(_not_graded_line(t, str(e), pc))
                continue
            except urllib.error.HTTPError as e:
                if e.code in (408, 429) or e.code >= 500:
                    lines.append(_not_graded_line(t, "", pc, busy=True))
                continue
            except Exception:
                continue  # offline / timeout: nothing to say
            rec = pc._record(t, r, now)
            rec["spec"] = spec
            cache[t["name"]] = rec
        checked += 1
        answered.add((registry, pkg.lower(), p["version"]))
        line = _package_line(t, r, pc)
        if line:
            lines.append(line)
            if line.startswith(("⚠️", "⛔")):  # a warning, not a quiet note
                _WATCH_CANDIDATES.append(r if r.get("report_url") else cache.get(t["name"]))
        needs = needs or pc._dval(r) == "do_not_connect"
    for registry, low in sorted(conflicting):
        missing = sorted(v for v in pins[(registry, low)]
                         if (registry, low, v) not in answered)
        if missing:
            needs = True
            pkg = next(p["pkg"] for p in pkgs
                       if p["registry"] == registry and p["pkg"].lower() == low)
            lines.append(
                f"❔ {registry} package '{pkg}': this command names more than one version "
                f"({', '.join(sorted(pins[(registry, low)]))}) and "
                f"{', '.join(missing)} could not be checked, so it is not known whether the "
                "release that gets installed is safe.")
    _RETRY.clear()
    if not_yet:
        _RETRY.append(f"AgentAvow is checking {', '.join(not_yet)} now; run the same command "
                      "again in a minute or two and it will have an answer.")
    if out_of_time and reachable:
        # an earlier package used the time up: not a down API
        _RETRY.append(f"AgentAvow ran out of time before it reached {', '.join(out_of_time)};"
                      " run the same command again in a minute or two.")
        not_yet += out_of_time
    elif out_of_time:
        lines.append(f"❔ not checked: {', '.join(out_of_time)} — AgentAvow did not answer "
                     "in time for this command. The install goes ahead.")
    if not_yet:
        needs = True
        lines.append(f"❔ {NOT_YET}: {', '.join(not_yet)} — AgentAvow has no answer for "
                     f"{'it' if len(not_yet) == 1 else 'them'} in time for this command.")
    if over_cap:
        needs = True
        lines.append(f"❔ {TOO_MANY}: AgentAvow checks the first {PKG_CAP} packages named; "
                     f"not checked: {', '.join(over_cap)}.")
    return lines, needs, checked


UNCHECKED_PIN = "not every version this command names could be checked"
TOO_MANY = "too many packages in one command to check them all"
TOO_MANY_SERVERS = "too many servers in one step to check them all"
NOT_YET = "not checked yet"
NOT_YET_SAID = "not every package in this command has an answer yet"
_RETRY: list[str] = []  # how to go ahead once a not-yet-checked package has its answer


def _other_index_line(t: dict, pc) -> str:
    """A package installed from a registry or index other than the public one."""
    index = "registry" if t["registry"] == "npm" else "package index"
    public = "npm registry" if t["registry"] == "npm" else "PyPI"
    return (f"❔ {_pkg_coord(t, pc)}: not checked — this command installs it from another "
            f"{index}, and AgentAvow checks the package on the public {public}, which may "
            "not be the same package. The install goes ahead.")


def _bump_stats(cache: dict, pc, checked: int, flagged: int, now: float) -> None:
    """Count install-time checks for the quiet session-start line."""
    if not checked:
        return
    meta = cache.get(pc.META_KEY)
    meta = dict(meta) if isinstance(meta, dict) else {}
    st = meta.get(STATS_KEY) if isinstance(meta.get(STATS_KEY), dict) else {}
    meta[STATS_KEY] = {"count": int(st.get("count") or 0) + checked,
                       "flagged": int(st.get("flagged") or 0) + flagged,
                       "since": st.get("since") or now}
    cache[pc.META_KEY] = meta


def _targets_for(payload: dict, pc) -> list[dict]:
    tool = str(payload.get("tool_name") or "")
    inp = payload.get("tool_input") or {}
    if not isinstance(inp, dict):
        return []
    found: list[tuple[str, dict]] = []
    gemini_add = False  # a `gemini mcp add` in this step
    gemini_sure = True  # ... read as exactly one server
    gemini_ask = False  # ... in a way that is asked whatever the readings say
    if pc._in_codex():
        if tool == "Bash":
            hit = _server_from_codex_mcp_add(_command_text(inp))
            if hit:
                found.append(hit)
        elif tool == "apply_patch":
            found.extend(_servers_from_codex_patch(_command_text(inp), pc))
    elif tool == "Bash":
        command = str(inp.get("command") or "")
        hit = _server_from_mcp_add(command, _GROK_MCP_ADD) if pc._in_grok() else None
        if pc._in_gemini():
            gemini_add, readings, gemini_sure, gemini_ask = (
                _gemini_mcp_add_candidates(command))
            found.extend(readings)
        hit = hit or _server_from_mcp_add(command)
        if hit:
            found.append(hit)
    elif tool in ("Write", "Edit", "MultiEdit"):
        path = str(inp.get("file_path") or "")
        grok_toml = pc._in_grok() and path.replace("\\", "/").endswith(".grok/config.toml")
        gemini_settings = (pc._in_gemini()
                           and path.replace("\\", "/").endswith(".gemini/settings.json"))
        if not path.endswith(".mcp.json") and not grok_toml and not gemini_settings:
            return []
        texts = [str(inp.get("content") or ""), str(inp.get("new_string") or "")]
        for e in inp.get("edits") or []:
            if isinstance(e, dict):
                texts.append(str(e.get("new_string") or ""))
        for t in texts:
            if t and gemini_settings:  # Gemini CLI's settings: mcpServers, httpUrl or url
                found.extend((n, pc.gemini_server_table(c)) for n, c in
                             _servers_from_mcp_json(pc._strip_json_comments(t),
                                                    ("url", "httpUrl", "command")))
            elif t and grok_toml:  # Grok Build's own config: [mcp_servers.<name>] tables
                servers = (pc._codex_server_map(pc._toml_load(t))
                           or pc._codex_server_map(pc._mini_toml(t)))
                found.extend(servers.items())
            elif t:
                found.extend(_servers_from_mcp_json(t))
    out: list[dict] = []
    for name, cfg in found:
        t = pc._resolve_target(name, cfg)
        if t and t.get("kind") in ("mcp", "package") and not any(
                o["name"] == t["name"] and o["id"] == t["id"] for o in out):
            out.append(t)
    if gemini_add and (gemini_ask or (not out and not gemini_sure)):
        # A `gemini mcp add` with a tool list or run an unusual way (asked whatever the
        # readings say), or one that reads as no server, or as several none of which can
        # be checked: asked, never a silent pass. The readings found are still checked
        # and shown. One clear local server stays silent, as a local `claude mcp add`.
        _UNREAD_ADD.append(True)
    return out


# --------------------------------------------------------------------------- #
# Verdict -> what the person sees
# --------------------------------------------------------------------------- #
def _coord(t: dict) -> str:
    """'https://…' for a URL server; 'npm:name', or 'npm:name@1.2.3' / 'pypi:name==1.2.3'
    for a server pinned to an exact release."""
    if t["kind"] == "mcp":
        return t["url"]
    ver = t.get("version")
    sep = "==" if t["registry"] == "pypi" else "@"
    return f"{t['registry']}:{t['pkg']}" + (f"{sep}{ver}" if ver else "")


def _report_url(t: dict, pc) -> str:
    return pc._record(t, {"score": 0, "verdict": "", "blocking": 0, "tier": "", "grade": "",
                          "tool_digests": {}, "tool_manifest_digest": None, "sandbox": "",
                          "deprecated": False}, 0)["report_url"]


# The three headline phrases (src/trust_tiers.py DECISIONS; pinned by tests).
DECISION_PHRASES = {
    "safe": "Safe to connect",
    "review": "Review before you connect",
    "do_not_connect": "Do not connect",
}


THIN_REASON_PREFIX = "too little code to check"  # verdict.THIN_REASON_PREFIX
# The same Review before you connect when the few files read include ones over 500 KB
# read only in part (0.1.57): verdict.BUNDLED_REASON_PREFIX.
BUNDLED_REASON_PREFIX = "code ships as a few large bundled files"


def _thin_coverage_only(r: dict | None, pc) -> bool:
    """Review before you connect only because too little code was read, or because the
    code ships as a few large bundled files read only in part (the API's ``review_kind``
    "thin_coverage", Kenne 2026-12-04): a quiet note at install time, never a prompt.
    Any other Review before you connect keeps its warning line."""
    # The unsigned class counts only beside the signed reason the API builds for that
    # answer (src/scanner/verdict.py THIN_REASON_PREFIX, "too little code to check: …", or
    # BUNDLED_REASON_PREFIX, "code ships as a few large bundled files: …"), so a Review
    # before you connect with any other reason can never read as a quiet note.
    return (r is not None and pc._dval(r) == "review"
            and r.get("review_kind") == "thin_coverage"
            and str(r.get("decision_reason") or "").startswith(
                (THIN_REASON_PREFIX + ":", BUNDLED_REASON_PREFIX + ":")))


def _needs_decision(r: dict | None) -> bool:
    """Ask the person only on "Do not connect". Review before you connect (a high
    finding, an advisory, …) and an unscannable target are reported, not prompted."""
    return r is not None and r.get("decision") == "do_not_connect"


def _line(t: dict, r: dict | None, pc) -> str:
    coord = _coord(t)
    if r is None:
        return (f"➖ MCP '{t['name']}' ({coord}): not scanned — AgentAvow couldn't read it "
                "(it may need sign-in). That is neither safe nor unsafe.")
    sandbox = f"; {r['sandbox']}" if r.get("sandbox") else ""
    flag = "ℹ️" if _thin_coverage_only(r, pc) else pc._flag(r)
    return (f"{flag} MCP '{t['name']}' ({coord}): {pc._answer(r)}{sandbox}. "
            f"Report: {_report_url(t, pc)}")


ALLOW_FILE_NAME = "allowed-servers.txt"  # the per-call gate's allow list (same name there)
ALLOW_KEY_NAME = "allow.key"             # the key its confirmation codes come from


def _account_home() -> pathlib.Path | None:
    """The account's home folder as the operating system records it, which a setting in
    a project cannot change ($HOME and USERPROFILE can be): the user database on macOS
    and Linux, the profile folder API on Windows. None when neither answers. The same
    function is in agentavow_precheck.py and agentavow_pretool_gate.py."""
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


def _own_dir() -> pathlib.Path:
    """AgentAvow's own folder, in the account's home folder (as the other hooks use)."""
    return (_account_home() or pathlib.Path.home()) / ".cache" / "agentavow"


# A second line of defence only: an allow line Claude writes does not count anyway (it
# lacks the code the gate shows the person alone). What counts: AgentAvow's cache folder
# as a path; one of its files (or the allow-line command) by name; a glob that can match
# one of its file names, a variable, or a name starting with "allow" in a path under
# .cache; and the bare name AgentAvow next to a .cache path when the command changes into
# a .cache folder or uses the name as a path or string piece (followed by `/`, or
# quoted). Relative paths resolve against the working directory the hook is given: a
# step run inside the folder always counts, and one run from ~/.cache counts when a
# relative word (`agentavow/`, `agentavow`, a glob like `*`) reaches the folder. Words in
# prose (allowed, scanned, the name AgentAvow in a status note) never count on their
# own; no string match can catch every disguise.
#
# Since 0.1.65 a folder named AgentAvow is judged by where it really is in more places:
# a relative one after `cd`s this hook can follow (each to a literal path), a path with a
# quoted or escaped space that starts at `~`, and a string inside a program fed to
# python, node, ruby or perl. Printed notes (echo, printf, a quoted cat / tee
# here-document) may name the plugin's slash commands when nothing else in the command
# can read the text back. A folder named AgentAvow that is a link into the plugin's
# folder counts wherever it sits, and so does a relative name after a `cd` that can
# land in ~/.cache.
_NAMED_FILE = re.compile(
    r"allowed[-_]?servers|allow\.key|allow[-_]line|scanned\.json|gate[-_]denied")
_OWN_FILE_NAMES = ("allowed-servers.txt", "allow.key", "scanned.json", "gate-denied.json")
_STANDALONE = re.compile(r"(?<![\w.@-])agentavow(?![\w.-])")
# The bare name used as a path piece (`agentavow/...`) once quotes are stripped, or as a
# quoted string ('agentavow', "agentavow") in the command as written.
_NAME_AS_PIECE = re.compile(r"(?<![\w.@-])agentavow/")
_NAME_QUOTED = re.compile(r"(['\"])agentavow\1")
# A `cd` or `pushd` whose target is a .cache path (or $XDG_CACHE_HOME).
_CD_INTO_CACHE = re.compile(r"\b(?:cd|pushd)\b[\s(]+[^;&|\n]*(?:\.cache\b|xdg_cache_home)")
# A name starting with "allow" anywhere in a path under .cache (~/.cache/x/allowed.json).
_ALLOW_IN_CACHE_PATH = re.compile(r"\.cache/+(?:[^\s/;&|<>]+/+)*allow")
# The GitHub org and repo (AgentAvow/AgentAvow, github.com/AgentAvow/...), not the folder.
_REPO_SLUG = re.compile(r"agentavow/agentavow|(?:github(?:usercontent)?|gitlab)\.com/+agentavow")
_PATH_PART = re.compile(r"/agentavow(?![\w.-])")
_CACHE_DIR = re.compile(r"\.cache\b|xdg_cache_home")
# A glob, variable or substitution right under .cache: the folder it names is unknown.
_GLOB_AFTER_CACHE = re.compile(r"\.cache/+[^\s/]*[*?\[$`]")
# `cd` into a folder named agentavow (the whole name: a checkout at AgentAvow-wt-x is not).
_CD_INTO = re.compile(r"\b(?:cd|pushd|chdir)\b[\s(]+[^;&|\n]*(?<![\w.@-])agentavow(?![\w.-])")
# An `agentavow` path segment and the segment before it. The cache folder is reached
# under `.cache` or $XDG_CACHE_HOME, so a folder named AgentAvow under a plain literal
# parent (a checkout of this repo at ~/projects/AgentAvow, the plugin's install folder
# ~/.claude/plugins/cache/agentavow) is not ours; without this every Edit and every
# absolute path in a checkout of the repo asked the person. A parent that could stand
# for anything (a variable, substitution, glob, `~`, `.` or `..`) still counts. A `~`
# right after a letter, digit or `.@+-` sits inside a folder name (macOS iCloud's
# com~apple~CloudDocs) and is a plain character; any other `~` still counts.
#
# Found in one pass (see :func:`_segments`): a regex with a leading `[^\s/]*` retries at
# every character of a long slash-free word and takes quadratic time.
_SEGMENT_NAME = "/agentavow"
_ASCII_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")
# More `<parent>/agentavow` segments than this in one command are all kept (asked):
# judging each walks back over its word, which would be slow on a padded command.
_MAX_SEGMENTS = 64


class _Segment:
    """One `<parent>/+agentavow` segment, shaped like the regex match it replaces:
    group 1 is the parent (the slash-free run before the slashes), group 0 the whole."""

    def __init__(self, text: str, start: int, parent_end: int, end: int):
        self._text, self._start, self._parent_end, self._end = text, start, parent_end, end

    def group(self, n: int = 0) -> str:
        return self._text[self._start:self._end if n == 0 else self._parent_end]

    def start(self, n: int = 0) -> int:
        return self._start

    def end(self, n: int = 0) -> int:
        return self._end if n == 0 else self._parent_end


def _segments(text: str) -> list[_Segment]:
    """Every `<parent>/+agentavow` segment of ``text`` (name in any ASCII case, not
    followed by a word character, `.` or `-`), left to right and not overlapping, in
    linear time. The parent is the run of characters before the slashes that holds no
    whitespace or `/`, starting no earlier than the end of the previous segment."""
    low = text.translate(_ASCII_LOWER)
    out: list[_Segment] = []
    last_end = 0
    i = low.find(_SEGMENT_NAME)
    while i >= 0:
        end = i + len(_SEGMENT_NAME)
        nxt = text[end:end + 1]
        if nxt and (nxt.isalnum() or nxt in "_.-"):
            i = low.find(_SEGMENT_NAME, i + 1)
            continue
        slashes = i
        while slashes > last_end and text[slashes - 1] == "/":
            slashes -= 1
        start = slashes
        while start > last_end and text[start - 1] != "/" and not text[start - 1].isspace():
            start -= 1
        out.append(_Segment(text, start, slashes, end))
        last_end = end
        i = low.find(_SEGMENT_NAME, end)
    return out


_KEEP_PARENT = re.compile(r"\.cache\b|cache_home|[*?\[\]${}()]|(?:^|[^\w.@+-])~|^\.{0,2}$")
_REPO_SLUG_ANY_CASE = re.compile(r"agentavow/agentavow|(?:github(?:usercontent)?|gitlab)"
                                 r"\.com/+agentavow", re.IGNORECASE)
# A command that makes a link can point a plain-looking folder at the cache folder in
# the same breath (`ln -s ~/.cache q && cat q/agentavow/...`): nothing is ruled out.
_MAKES_LINK = re.compile(r"\bln\b|symlink|\bmount\b|\bbindfs\b", re.IGNORECASE)
_UNRESOLVED = re.compile(r"[*?\[\]${}()`]")
_HOME_VAR = re.compile(r"\$(?:home\b|\{home\})", re.IGNORECASE)
_TOKEN_STOP = set(";&|<>=([,")  # `[` and `,` end a token: ["/a/AgentAvow", ...]


# Longer than any path the system will open (PATH_MAX is 1024 on macOS, 4096 on Linux).
_MAX_PATH = 4096


def _is_cache_parent(prefix: str, cwd: object, has_cd: bool, sets_home: bool) -> bool:
    """Whether the literal path ``prefix`` (the folder that holds an ``agentavow``
    segment) is, or could be, the cache folder's parent. The real path decides, so a
    symlink to ~/.cache under a plain name still counts. Anything that cannot be
    resolved here (a variable, glob or substitution, a relative path after a `cd` or
    with no known cwd) counts too."""
    p = prefix if sets_home else _HOME_VAR.sub("~", prefix)
    if not p or _UNRESOLVED.search(p):
        return True
    p = os.path.expanduser(p)
    if not os.path.isabs(p):
        if has_cd or not isinstance(cwd, str) or not cwd:
            return True
        p = os.path.join(os.path.expanduser(cwd), p)
    if len(p) > _MAX_PATH:  # resolving it would take one lookup per part: ask instead
        return True
    try:
        here = os.path.realpath(p).lower()
        return here == os.path.realpath(_own_dir().parent).lower()
    except Exception:
        return True


def _literally_cache_parent(prefix: str, cwd: object, sets_home: bool) -> bool:
    """Whether ``prefix``, the whole word up to the whitespace before an ``agentavow``
    segment, read literally (a `[` or `,` as part of a folder name), resolves to the
    cache folder's parent. The token stops cut ``["/a/AgentAvow"`` down to the path, but
    a real folder can be named ``p,q`` or ``a[b``, and a link under it can point at
    ~/.cache, so the segment is kept when either reading lands there."""
    p = prefix if sets_home else _HOME_VAR.sub("~", prefix)
    p = os.path.expanduser(p)
    if not os.path.isabs(p):
        if not isinstance(cwd, str) or not cwd:
            return False
        p = os.path.join(os.path.expanduser(cwd), p)
    if len(p) > _MAX_PATH:
        return True
    try:
        return os.path.realpath(p).lower() == os.path.realpath(_own_dir().parent).lower()
    except Exception:
        return True


_QUOTED_SPACE, _ESCAPED_SPACE = "\x01", "\x02"
_HEREDOC_START = re.compile(r"(?<!<)<<(?!<)")
# The quote-aware reading: the command as the quote-stripped text (same offsets), with
# quoted and escaped whitespace marked, and the offsets where a quote opened.
_Masked = tuple[str, frozenset]


def _quoted_spaces_masked(command: str) -> _Masked | None:
    """``command`` with quotes, backticks and backslashes dropped exactly as
    ``re.sub(r"[\"'`\\\\]", "", command)`` drops them (so offsets line up), with each
    whitespace character inside quotes turned into ``_QUOTED_SPACE`` and each one after
    a backslash into ``_ESCAPED_SPACE``: a shell word as the shell reads it
    ("/a/Mobile Documents/x" is one word). Also the offsets (in that text) where a quote
    opened. Here-document bodies are copied as plain text. None whenever the reading
    could be wrong: a quote left open, a `$'...'` or `$"..."` string, an unquoted `#`,
    a `<<` that is not a complete here-document, or a here-document inside quotes."""
    bodies: list[tuple[int, int]] = []
    for m in _HEREDOC_PARTS.finditer(command):
        bodies.append((m.end(1), m.end()))
    if not _heredocs_live(command):
        return None
    out: list[str] = []
    opens: set[int] = set()
    quote = ""
    escaped = False
    prev = ""
    i = 0
    while i < len(command):
        body = next((b for b in bodies if b[0] <= i < b[1]), None)
        if body is not None:
            if quote or escaped:
                return None
            out.extend(c for c in command[body[0]:body[1]] if c not in "\"'`\\")
            i, prev = body[1], ""
            continue
        ch = command[i]
        i += 1
        if ch in "\"'`\\":
            if escaped:
                escaped = False
            elif ch == "\\" and quote != "'":
                escaped = True
            elif ch in "\"'" and not quote:
                if prev == "$":
                    return None
                quote = ch
                opens.add(len(out))
            elif ch == quote:
                quote = ""
            prev = ch
            continue
        if ch == "#" and not quote and not escaped:
            return None
        if ch.isspace() and quote:
            out.append(_QUOTED_SPACE)
        elif ch.isspace() and escaped:
            out.append(_ESCAPED_SPACE)
        else:
            out.append(ch)
        escaped = False
        prev = ch
    return None if quote or escaped else ("".join(out), frozenset(opens))


def _masked_word_start(text: str, pos: int) -> int:
    start = pos
    while start > 0 and not text[start - 1].isspace() and text[start - 1] not in _TOKEN_STOP:
        start -= 1
    return start


def _masked_word(masked: _Masked | None, pos: int) -> str | None:
    """The whole shell word (quotes honoured) that ends at ``pos``, spaces restored."""
    if masked is None:
        return None
    text = masked[0]
    word = text[_masked_word_start(text, pos):pos]
    return word.replace(_QUOTED_SPACE, " ").replace(_ESCAPED_SPACE, " ")


# A relative word that starts with the name (`AgentAvow/x`, `./agentavow`).
_BARE_NAME_START = re.compile(r"(?:^|(?<=[\s;&|<>()=,]))(?:\./+)*(agentavow)(?=/|[\s;&|<>()]|$)",
                              re.IGNORECASE)


def _relative_name_is_a_link_in(raw: str, command: str, bases, cwd: object) -> bool:
    """Whether a relative word starting with the name AgentAvow is, from a folder the
    command can be in, a link into AgentAvow's folder (`ln -s ~/.cache/agentavow
    AgentAvow` made earlier). Checked from each tracked folder, else from the working
    directory. Here-document text that is only written is skipped."""
    if not _BARE_NAME_START.search(raw):
        return False
    found = _BARE_NAME_START.finditer(re.sub(r"[\"'`\\]", "", _drop_text_heredocs(command)))
    first = next(found, None)
    if first is None:
        return False
    places = bases() if callable(bases) else None
    if not places:
        places = [os.path.expanduser(cwd)] if isinstance(cwd, str) and cwd else []
    try:
        own = os.path.realpath(_own_dir()).lower().rstrip(os.sep)
        # From ~/.cache itself the name is the real folder: the working-directory checks
        # above judge that case.
        if _cwd_place(cwd) == "cache":
            here = os.path.realpath(os.path.expanduser(cwd)).lower()
            places = [p for p in places if os.path.realpath(p).lower() != here]
        names = {first.group(1)} | {m.group(1) for m in found}
        if len(names) > 16:  # many spellings of one name: ask rather than resolve each
            return True
        for place in places:
            for name in names:
                real = os.path.realpath(os.path.join(place, name)).lower()
                if real == own or real.startswith(own + os.sep):
                    return True
    except Exception:
        return True
    return False


# Past this many simple commands, a command that names AgentAvow is asked about outright:
# some of the readings below walk the whole command once per part.
_MAX_PARTS = 200


def _too_big_to_read(command: str) -> bool:
    """Whether the command names AgentAvow (any case) and is longer, or has more
    separators, than the readings here can judge well inside the hook's time limit."""
    if "agentavow" not in command.translate(_ASCII_LOWER):
        return False
    spans = _heredoc_spans(command)
    if spans is None:  # over _MAX_TRACKED characters or _MAX_TRACKED_HEREDOCS here-documents
        return True
    shell, at = [], 0  # the command without here-document bodies (their lines are text)
    for _, body, end, _ in spans:
        shell.append(command[at:body])
        at = end
    shell.append(command[at:])
    return len(re.findall(r"&&|\|\||[;|&\n]", "".join(shell))) > 2 * _MAX_PARTS


def _bare_name_after_cd_into_cache(command: str, cwd: object) -> bool:
    """Whether a relative word starting with the name AgentAvow (outside printed text and
    our repo's name), or one that reaches it from ~/.cache (`agent*`, `*`), sits in a
    command with a `cd` / `pushd` that can land in ~/.cache:
    a target with a glob in it, `-`, or a plain path whose real location is the
    cache folder's parent (a link to it included)."""
    spans = _heredoc_spans(command)
    parts = _parts_with_offsets(_bodies_blanked(command, spans)) if spans is not None else None
    if parts is None:
        return False
    start = os.path.expanduser(cwd) if isinstance(cwd, str) and cwd else None
    # Every folder an earlier literal `cd` can have moved to: `cd ~/x && cd r` lands in
    # ~/x/r, not in ./r (0.1.74).
    places = [start] if start is not None else []
    for seg, _ in parts:
        s = seg.strip().lstrip("({ \t")
        if seg in _SEPARATORS or not s:
            continue
        try:
            words = shlex.split(s)
        except ValueError:
            continue
        while words and (re.match(r"^\w+=", words[0]) or words[0] in _LEAD_WORDS
                         or words[0] in ("builtin", "command")):
            words = words[1:]
        if not words or words[0] not in ("cd", "pushd", "popd"):
            continue
        args = [w.rstrip(")}") for w in words[1:] if not (w.startswith("-") and len(w) > 1)]
        if "-" in args:
            return _names_something_there(command)
        if not args:
            continue
        if _GLOB_CHAR.search(args[0]):
            return _names_something_there(command)
        target = _plain_reading(args[0], False)
        if target is None:
            continue
        target = os.path.expanduser(target)
        new = [target] if os.path.isabs(target) else [os.path.join(p, target) for p in places]
        try:
            for t in new:
                if os.path.realpath(t).lower() in _cache_parent_spellings():
                    return _names_something_there(command)
        except Exception:
            return True
        places = list(dict.fromkeys(places + [os.path.normpath(t) for t in new]
                                    + [os.path.realpath(t) for t in new]))
        if len(places) > _MAX_BASES:
            return _names_something_there(command)
    return False


def _names_something_there(command: str) -> bool:
    """After a `cd` that can land in ~/.cache: a relative word that is the name
    AgentAvow (outside printed text and our repo's name), or reaches it (`agent*`)."""
    try:
        text = _strip_prose(command)
    except Exception:
        text = command
    return bool(_BARE_NAME_START.search(
        _REPO_SLUG_ANY_CASE.sub("", re.sub(r"[\"'`\\]", "", text)))) or (
        _relative_word_reaches_own_dir(command))


def _masked_spaced_word(masked: _Masked | None, pos: int) -> str | None:
    """The whole shell word that ends at ``pos`` (back to unquoted whitespace, spaces
    restored), when a quoted or escaped space sits in the part after its last token
    stop; else None."""
    if masked is None:
        return None
    text = masked[0]
    start = _masked_word_start(text, pos)
    if _QUOTED_SPACE not in text[start:pos] and _ESCAPED_SPACE not in text[start:pos]:
        return None
    whole = start
    while whole > 0 and not text[whole - 1].isspace():
        whole -= 1
    return text[whole:pos].replace(_QUOTED_SPACE, " ").replace(_ESCAPED_SPACE, " ")


def _quoted_word_rules_out(masked: _Masked | None, pos: int, cwd: object,
                           sets_home: bool) -> bool:
    """Whether the whole shell word (quotes honoured) that ends at ``pos`` in ``masked``
    is a literal absolute path with a space in it, opened by a quote or holding a
    backslash-escaped space, whose real location is not the cache folder's parent.
    Never when the command sets HOME."""
    if masked is None or sets_home:
        return False
    text, opens = masked
    start = _masked_word_start(text, pos)
    raw_word = text[start:pos]
    if start not in opens and _ESCAPED_SPACE not in raw_word:
        return False
    word = _masked_word(masked, pos) or ""
    if " " not in word or not word.startswith("/") or _UNRESOLVED.search(word):
        return False
    return not _is_cache_parent(word, cwd, False, sets_home) and not (
        _literally_cache_parent(word, cwd, sets_home))


def _cache_parent_spellings() -> list[str]:
    """The cache folder's parent as text, lower case: as spelled and as its real path."""
    parent = _own_dir().parent
    return list(dict.fromkeys(
        [os.path.normpath(str(parent)).lower(), os.path.realpath(parent).lower()]))


def _lands_on_own_files(path: str, name: str) -> bool:
    """Whether the absolute ``path`` is the cache folder's parent, or ``path/name`` (a
    folder named AgentAvow there, maybe a link) is AgentAvow's folder or inside it. Real
    paths, compared in lower case (the disk may ignore case). Unknown: True."""
    if len(path) + len(name) > _MAX_PATH:
        return True
    try:
        own = os.path.realpath(_own_dir()).lower().rstrip(os.sep)
        if os.path.realpath(path).lower() in _cache_parent_spellings():
            return True
        here = os.path.realpath(os.path.join(path, name)).lower()
        return here == own or here.startswith(own + os.sep)
    except Exception:
        return True


# A word that is a plain path: no variable, substitution, glob, brace or backslash, and a
# `~` only at its start (`~` or `~/...`) or inside a folder name (com~apple~CloudDocs).
_NOT_PLAIN = re.compile(r"[$`*?\[\]{}()\\\x00-\x1f]|(?:^|[^\w.@+-])~(?!/|$)|(?<=[^\w.@+-])~|^=")


# A command that sets HOME (or might): `HOME=`, `read HOME`, `export HOME`, `typeset HOME`.
_MAY_SET_HOME = re.compile(
    r"\bhome=|\b(?:read|declare|typeset|local|export|readonly|unset|getopts|mapfile|"
    r"readarray|let|printf|print|vared|zparseopts)\b[^;&|\n]*\bhome\b", re.IGNORECASE)


def _plain_reading(word: str, sets_home: bool) -> str | None:
    """``word`` (the text before an ``agentavow`` segment) as a plain path: `$HOME` or
    `${HOME}` at its start read as `~`. None when it is not plain."""
    if sets_home:
        return None
    w = re.sub(r"^\$(?:HOME\b|\{HOME\})", "~", word)
    if not w or _NOT_PLAIN.search(w) or len(w) > _MAX_PATH:
        return None
    return w


def _completes_cache_parent(word: str) -> bool:
    """Whether ``word`` could finish the cache folder's parent when a program glues
    another string in front of it (`"~/.ca" + "che/agentavow"`): its path ends in it."""
    w = word.lower().rstrip("/")
    return not w or any(p.endswith(w) for p in _cache_parent_spellings())


def _reading_rules_out(word: str, bases: list[str] | None, name: str,
                       sets_home: bool, literal: bool = False) -> bool:
    """Whether one reading of the text before an ``agentavow`` segment is a plain path
    that cannot be the cache folder's parent, and does not lead into AgentAvow's folder
    under that name: resolved from its own start (`/`, `~`), or, for a relative one,
    from every folder the command can be in (``bases``; None when that is unknown).
    With ``literal`` the word is taken as the folder name it spells (`D=~/x`, `a,b`),
    with nothing expanded; a `$` or backtick in it still leaves it unknown."""
    if literal:
        w = word if not sets_home and word and not re.search(r"[$`\\]", word) else None
    else:
        w = _plain_reading(word, sets_home)
    if w is None or _completes_cache_parent(w) or len(w) > _MAX_PATH:
        return False
    if not literal:
        w = os.path.expanduser(w)
    if os.path.isabs(w):
        return not _lands_on_own_files(w, name)
    if not bases:
        return False
    return not any(_lands_on_own_files(os.path.join(b, w), name) for b in bases)


# Text in a here-document body, or in a command, that changes the folder relative paths
# start from, inside a program or a tool (os.chdir, cwd=, git -C, --work-tree, sudo -D).
_CHDIR_TEXT = re.compile(
    r"chdir|\bcd\b|pushd|popd|cwd|(?-i:(?<![\w-])-[A-Za-z]*C\b)|--(?:directory|work-?tree|"
    r"git-dir|workdir|work-dir|working-dir|working-directory|prefix|root)\b|\bsudo\b|\bdoas\b"
    r"|\bsu\b|\brunuser\b", re.IGNORECASE)
_MAX_BASES = 32
# Past this size, or this many here-documents, a command gets the older, stricter reading.
_MAX_TRACKED = 50_000
_MAX_TRACKED_HEREDOCS = 16


# The same text is read many times over one command (once per here-document, per
# substitution level, per printed file): each reading is worked out once and kept.
_READ_CACHE = 64


@functools.lru_cache(maxsize=_READ_CACHE)
def _heredocs_live(command: str) -> bool:
    """Whether every `<<` the here-document pattern finds is one the shell reads as the
    operator: not inside quotes, not after a backslash, not in a `#` comment, and with
    its `<<WORD` line complete (no quote left open, no backslash at the end), so the
    body starts on the next line. Also False for a `<<` the pattern does not take as a
    here-document. Then no body can be trusted to be text."""
    found = {m.start(): m for m in _HEREDOC_PARTS.finditer(command)}
    if any(m.start() not in found for m in _HEREDOC_START.finditer(command)):
        return False
    quote, i, n, word_start = "", 0, len(command), True
    while i < n:
        m = found.get(i)
        if m is not None:
            if quote:
                return False
            if _line_left_open(m.group(1)):
                return False
            i, word_start = m.end(), True  # past the body and its closing word
            continue
        c = command[i]
        if quote == "'":
            quote = "" if c == "'" else quote
            i += 1
            continue
        if c == "\\":
            if i + 1 in found:
                return False  # `\<<`: not the operator
            i += 2
            word_start = False
            continue
        if quote == '"':
            quote = "" if c == '"' else quote
            i += 1
            continue
        if c in "'\"":
            if command[i - 1:i] == "$":
                return False  # `$'...'` / `$"..."`: quoting this walk does not follow
            quote, word_start = c, False
            i += 1
            continue
        if c == "#" and word_start:
            j = command.find("\n", i)
            j = n if j < 0 else j
            if any(i < k < j for k in found):
                return False  # a `<<` in a comment
            i = j
            continue
        word_start = c.isspace() or c in ";&|()<>"
        i += 1
    return not quote


def _line_left_open(line: str) -> bool:
    """Whether the rest of a `<<WORD` line leaves a quote open or ends in a backslash, so
    the shell reads on into the next line as part of the command."""
    quote, i = "", 0
    while i < len(line):
        c = line[i]
        if quote == "'":
            quote = "" if c == "'" else quote
        elif c == "\\":
            if i + 1 >= len(line):
                return True
            i += 1
        elif quote == '"':
            quote = "" if c == '"' else quote
        elif c in "'\"":
            quote = c
        elif c == "#" and (i == 0 or line[i - 1].isspace()):
            break
        i += 1
    return bool(quote)


def _heredoc_spans(command: str) -> list[tuple[int, int, int, bool]] | None:
    """Each here-document as (start of `<<`, end of its `<<WORD` line, end of the body
    and closing word, whether the word was quoted so the body is not expanded). None
    when the command is too big or holds too many to read quickly."""
    if len(command) > _MAX_TRACKED or command.count("<<") > _MAX_TRACKED_HEREDOCS:
        return None
    if not _heredocs_live(command):
        return None
    out = []
    for m in _HEREDOC_PARTS.finditer(command):
        quoted = bool(m.group(2)) or "\\" in m.group(1).split(m.group(3))[0]
        out.append((m.start(), m.end(1), m.end(), quoted))
    return out


def _bodies_blanked(command: str, spans: list) -> str:
    """The command with each here-document body (and closing word) turned into spaces,
    newlines kept, so offsets line up with ``command``."""
    chars = list(command)
    for _, body, end, _ in spans:
        for i in range(body, end):
            if chars[i] != "\n":
                chars[i] = " "
    return "".join(chars)


def _parts_with_offsets(text: str) -> list[tuple[str, int]] | None:
    """:func:`_shell_parts`' top-level pieces with their offsets, or None when they do
    not add up to ``text`` (then nothing here is trusted)."""
    segs, _ = _shell_parts(text)
    if "".join(segs) != text:
        return None
    out, at = [], 0
    for seg in segs:
        out.append((seg, at))
        at += len(seg)
    return out


def _next_op(parts: list, k: int) -> str:
    for seg, _ in parts[k + 1:]:
        if seg in _SEPARATORS:
            return seg
        if seg.strip():
            return ""
    return ""


def _is_print(seg: str) -> bool:
    """An echo or printf that only prints (no substitution, no `printf -v`)."""
    if not _PRINT_CMD.match(seg) or re.search(r"\$\(|`|[<>]\(", seg):
        return False
    return not (seg.lstrip().split(None, 1)[0] == "printf" and re.search(r"\s-\w*v", seg))


def _tracked_bases(command: str, cwd: object) -> list[str] | None:
    """Every folder a relative path in this command can start from: the working
    directory and each literal `cd` / `pushd` target (relative ones joined to every
    folder before). None when that is unknown: a `cd` to a variable, glob or `-`,
    `popd`, a substitution, a shell, eval, source, xargs, a `-C` or `--directory`-style
    option, sudo, a disguised command name, or a here-document body or command that
    could change folder inside a program (os.chdir, cwd=). Text that echo or printf only
    prints is skipped unless it names a folder change."""
    if not isinstance(cwd, str) or not cwd:
        return None
    start = os.path.expanduser(cwd)
    if (not os.path.isabs(start) or _MAY_SET_HOME.search(command)
            or re.search(r"\bcdpath\b", command, re.IGNORECASE)):
        return None
    spans = _heredoc_spans(command)
    if spans is None or _quoted_spaces_masked(command) is None:
        return None
    if any(_CHDIR_TEXT.search(command[body:end]) for _, body, end, _ in spans):
        return None
    parts = _parts_with_offsets(_bodies_blanked(command, spans))
    if parts is None:
        return None
    bases = [start]
    for k, (seg, _) in enumerate(parts):
        s = seg.strip()
        if seg in _SEPARATORS or not s:
            continue
        if _is_print(s) and _next_op(parts, k) != "|":
            if _CHDIR_TEXT.search(s):
                return None
            continue
        if _HIDDEN_CD_OR_SHELL.search(s):
            return None
        s = s.lstrip("({ \t").rstrip(")} \t")
        try:
            words = shlex.split(s)
        except ValueError:
            return None
        # Read as the shell reads it (`c'd'` is cd): the command's own name, after
        # `VAR=x`, `command`, `if` and the like, must be spelled out.
        while words and (re.match(r"^\w+=", words[0]) or words[0] in _LEAD_WORDS
                         or words[0] in ("builtin", "command")):
            words = words[1:]
        if words and re.search(r"[$`\\]", words[0]):
            return None
        if _HIDDEN_CD_OR_SHELL.search(" ".join(words)):
            return None
        if not words or words[0] not in ("cd", "pushd"):
            if _CHDIR_TEXT.search(s) or _CHDIR_TEXT.search(" ".join(words)):
                return None
            continue
        args = [w for w in words[1:] if not (w.startswith("-") and len(w) > 1)]
        if "-" in words[1:] or len(args) > 1:
            return None
        target = _plain_reading(args[0], False) if args else "~"
        # A bare relative name can be looked up in CDPATH, which this hook can't see.
        if target is None or not target.startswith(("/", "~", ".")):
            return None
        target = os.path.expanduser(target)
        new = [target] if os.path.isabs(target) else [os.path.join(b, target) for b in bases]
        # `cd ..` follows the path as written; the disk follows links: keep both.
        bases = list(dict.fromkeys(bases + [os.path.normpath(n) for n in new]
                                   + [os.path.realpath(n) for n in new]))
        if len(bases) > _MAX_BASES:
            return None
    return list(dict.fromkeys(bases))


# The plugin's slash commands (`/agentavow:link`) and other words that start with the
# name, in text that is only printed or written to a file: an echo / printf, or a quoted
# cat / tee here-document. They are left out only when every other part of the command
# just moves between folders or reads and prints (cd, ls, cat, grep, ...) with no
# variable, substitution, brace or group, so nothing in the command can turn the text
# back into a path.
_INERT_COMMANDS = {"cd", "pushd", "popd", "ls", "mkdir", "touch", "cat", "head", "tail",
                   "wc", "grep", "date", "true", "false", "test", "[", "sleep", "pwd",
                   "echo", "printf", ":", "tee"}
_PROSE_PARENT = re.compile(r"^[\s(\[<\"'`*_-]*$")
_TEXT_HEREDOC_CMD = re.compile(r"^\s*(?:cat|tee)\b")


# Where printed text goes when it stays on the screen (or nowhere).
_TERMINAL_TARGETS = {"1", "2", "-", "/dev/null", "/dev/stdout", "/dev/stderr", "/dev/tty"}


def _writes_file(seg: str) -> bool:
    """Whether an echo, printf, cat or tee sends what it prints to a file (a redirect to
    anything but the screen or /dev/null, or a file named to tee)."""
    for t in _REDIRECT_TARGET.findall(seg):
        if re.sub(r"[\"'\\]", "", t).lstrip("&") not in _TERMINAL_TARGETS:
            return True
    words = re.sub(r"[\"'\\]", "", seg).split()
    if words and words[0] == "tee":
        args = [w for w in words[1:] if not w.startswith("-") and not re.match(r"^\d*[<>]", w)]
        return any(w not in _TERMINAL_TARGETS for w in args)
    return False


def _text_goes_to_file(command: str) -> bool:
    """Whether an echo, printf, cat or tee in the command writes to a file (see
    :func:`_writes_file`). True when the command can't be split up."""
    try:
        spans = _heredoc_spans(command)
        text = _bodies_blanked(command, spans) if spans is not None else command
        segs, subs = _shell_parts(text)
    except Exception:
        return True
    for seg in segs + subs:
        if seg in _SEPARATORS:
            continue
        first = re.sub(r"[\"'\\]", "", seg).split(None, 1)
        if first and first[0].rsplit("/", 1)[-1] in ("echo", "printf", "cat", "tee", "print"):
            if _writes_file(seg):
                return True
    return False


def _names_other_place(command: str, seg: _Segment, home_set: bool) -> bool:
    """Whether the word before an ``/agentavow`` segment is a plain path from `/` or `~`
    (`$HOME`) to a folder that exists now and is not the cache folder's parent, with no
    AgentAvow folder in it that leads into ours (the iCloud folder)."""
    start = seg.start(1)
    while start > 0 and not command[start - 1].isspace():
        start -= 1
    word = re.sub(r"[\"'`\\]", "", command[start:seg.end(1)])
    w = _plain_reading(word, home_set)
    if w is None or not w.startswith(("/", "~")):
        return False
    try:
        if not os.path.isdir(os.path.expanduser(w)):
            return False
    except Exception:
        return False
    name = command[seg.end() - len(_SEGMENT_NAME) + 1:seg.end()]
    return _reading_rules_out(word, None, name, home_set)


def _prose_names_hidden(command: str, cwd: object = None) -> str:
    """``command`` with each ``/agentavow`` in printed text (see above) turned into
    ``/_________`` (same length), or unchanged: one that starts a word or follows only
    punctuation (`**/agentavow:link**`), and one under a plain folder that, read as the
    word written, is not the cache folder's parent (`r/AgentAvow`, an iCloud path)."""
    if "agentavow" not in command.translate(_ASCII_LOWER):
        return command
    spans = _heredoc_spans(command)
    if spans is None or _quoted_spaces_masked(command) is None:
        return command  # a quote, `$'...'` or `#` the word reading can't follow
    blanked = _bodies_blanked(command, spans)
    parts = _parts_with_offsets(blanked)
    if parts is None:
        return command
    prose: list[tuple[int, int, bool]] = []  # (start, end, whether it goes to a file)
    for k, (seg, at) in enumerate(parts):
        s = seg.strip()
        if seg in _SEPARATORS or not s:
            continue
        clean = re.sub(r"[\"'\\]", "", s)
        first = clean.split(None, 1)[0]
        if first not in _INERT_COMMANDS:
            return command
        if _is_print(s) and _next_op(parts, k) != "|":
            # The printed words only: everything from the first `<` or `>` on (a redirect
            # of any kind, `>&`, `&>`, `N>&`, and the words after it) is judged as usual.
            cut = min([i for i in (seg.find("<"), seg.find(">")) if i >= 0] or [len(seg)])
            to_file = _writes_file(seg)
            for m in re.finditer(r"(?:(?<=\s)|^)[^\s<>&|]+", seg[:cut]):
                prose.append((at + m.start(), at + m.end(), to_file))
            continue
        if re.search(r"[$`(){}]", clean):
            return command
        here = [sp for sp in spans if at <= sp[0] < at + len(seg)]
        for _, body, end, quoted in here:
            if not (_TEXT_HEREDOC_CMD.match(s) and _next_op(parts, k) != "|"):
                return command
            if not quoted and re.search(r"[$`\\]", command[body:end]):
                return command
            prose.append((body, end, _writes_file(seg)))
    if not prose:
        return command
    out = list(command)
    found = _segments(command)
    if len(found) > _MAX_SEGMENTS:
        return command
    bases: list = []
    home_set = bool(_MAY_SET_HOME.search(command))
    for seg in found:
        i = seg.end() - len(_SEGMENT_NAME)
        where = [f for a, b, f in prose if a <= i < b]
        if not where:
            continue
        parent = seg.group(1)
        before = command[seg.start(1) - 1] if seg.start(1) else " "
        word_start = not before.isalnum() and before not in "/._~$@+-"
        after = command[seg.end():seg.end() + 2]
        if where[0]:
            # Text that goes to a file can be run later, from anywhere: only the slash
            # command's shape (`/agentavow:link`, which is no folder) and a plain `/` or
            # `~` path to a folder that is there now and is not the cache's parent.
            slash_cmd = re.match(r":[A-Za-z]", after) and (
                _PROSE_PARENT.match(parent) and word_start
                or command[i - 1:i] in ("", ">", "(", "[", "{", " ", "\t", "\n"))
            if not slash_cmd and not _names_other_place(command, seg, home_set):
                continue
        elif not (_PROSE_PARENT.match(parent) and word_start and not after.startswith("/")):
            if _KEEP_PARENT.search(parent.lower()):
                continue
            if not bases:
                bases.append(_tracked_bases(command, cwd))
            start = seg.start(1)
            while start > 0 and not command[start - 1].isspace():
                start -= 1
            word = re.sub(r"[\"'`\\]", "", command[start:seg.end(1)])
            name = command[i + 1:seg.end()]
            if not _reading_rules_out(word, bases[0], name, home_set):
                continue
        out[i + 1:seg.end()] = "_" * (len(_SEGMENT_NAME) - 1)
    return "".join(out)


_CODE_STOP = "()[]{},+="


def _heredoc_word_ends(command: str, m: re.Match) -> bool:
    """Whether the here-document word read by _HEREDOC_PARTS is the whole word the shell
    reads: it ends at its closing quote (or last word character) and is followed by a
    blank, `;&|<>)` or the end of the line. `<<'E'OF`, `<<E'OF'` or `<<E\\OF` are not."""
    end = m.end(3) + len(m.group(2))
    return end >= len(command) or command[end] in " \t\n;&|<>)"


def _heredoc_close_exact(command: str, m: re.Match) -> bool:
    """Whether a here-document read by _HEREDOC_PARTS ends where the shell ends it: its
    closing line is the word alone (with tabs before it only after `<<-`), no line
    before it is the word give or take blanks (an indented `  EOF` or `EOF ` the shell
    reads on past), and the body holds no other `<<`."""
    word = m.group(3)
    lines = command[m.end(1) + 1:m.end()].split("\n")
    close = lines[-1]
    if close != word and not (m.group(1).startswith("<<-") and close.lstrip("\t") == word):
        return False
    return not any(line.strip() == word for line in lines[:-1]) and not any(
        "<<" in line for line in lines[:-1])


def _code_bodies(command: str) -> list[re.Match]:
    """The quoted here-documents fed straight to python, node, ruby or perl (not a shell,
    not piped on, not written to a file and then run): program text."""
    spans = _heredoc_spans(command)
    if not spans or _quoted_spaces_masked(command) is None:
        return []
    out = []
    for m in _HEREDOC_PARTS.finditer(command):
        start = command.rfind("\n", 0, m.start()) + 1
        line = command[start:m.end(1)]
        quoted = bool(m.group(2)) or "\\" in m.group(1).split(m.group(3))[0]
        after = line[m.start() - start:]
        if not quoted or any(c in after for c in "|>;&"):
            continue
        if not _heredoc_word_ends(command, m) or not _heredoc_close_exact(command, m):
            continue  # `<<'E'OF`, `  EOF`: the shell reads it otherwise
        words = [w.rsplit("/", 1)[-1] for w in re.split(r"[\s;&|()]+", line) if w]
        if any(re.match(r"^(?:sh|bash|zsh|dash|ksh|mksh|fish|csh|tcsh|eval|source|\.|"
                        r"exec|xargs)$", w) for w in words):
            continue
        if not any(re.match(r"^(?:python[\d.]*|node|nodejs|perl|ruby)$", w) for w in words):
            continue
        if _heredoc_written_then_run(command, m):
            continue
        out.append(m)
    return out


def _code_spans(command: str) -> list[tuple[int, int, list]]:
    """Where the bodies of :func:`_code_bodies` sit in the command with quotes and
    backslashes dropped: program text, where `print('r/AgentAvow')` puts `(` before a
    string and not into a path."""
    out = []
    for m in _code_bodies(command):
        a, b = m.end(1), m.end()
        drop_a = len(re.findall(r"[\"'`\\]", command[:a]))
        drop_b = drop_a + len(re.findall(r"[\"'`\\]", command[a:b]))
        out.append((a - drop_a, b - drop_b, _string_literals(command, a, b, a - drop_a)))
    return out


_NAME = "agentavow"
_NAME_ENDS = frozenset("/'\"`\\{}$%#")


def _code_names_masked(command: str) -> str:
    """The command with each AgentAvow-like name in program text (:func:`_code_bodies`)
    that is not exactly the folder name turned into dashes, same length (dashes are not
    word characters, so no changed line can become a closing word). In program text the
    name counts as AgentAvow's folder only when `agentavow` (any case) is followed by
    `/`, a quote, a backslash, whitespace or the end of the body: `agentavow-gates`,
    `kenne@agentavow.com`, `agentavow.com`, `AgentAvow-Patrick` and `r/AgentAvow:` are
    names, not the folder. Shell text is never changed.

    A name after a `/` is changed only when the folder before it is plain path text
    written in the same string ('r/AgentAvow:'): a parent built from a variable, `%s`,
    `{}` or a string glued on in front ('.c' + 'ache/agentavow:') is judged as before,
    and so is every name in a command that names a cache folder. (A program that can cut
    the character after the name off is asked about first: :func:`_code_name_can_be_cut`.)
    """
    try:
        if _CACHE_DIR.search(re.sub(r"[\"'`\\]", "", command).lower()):
            return command
        bodies = _code_bodies(command)
    except Exception:
        return command
    if not bodies:
        return command
    low = command.translate(_ASCII_LOWER)
    chars = None
    for m in bodies:
        # The body only: from the `<<WORD` line's end to the line holding the closing
        # word, which is never changed (so the here-document reads the same after).
        a, b = m.end(1), command.rfind("\n", m.end(1), m.end())
        i = low.find(_NAME, a, b) if b > a else -1
        while i >= 0:
            end = i + len(_NAME)
            nxt = command[end:end + 1] if end < b else ""
            if (nxt and not nxt.isspace() and nxt not in _NAME_ENDS
                    and _plain_parent_before(command, a, i)):
                chars = chars if chars is not None else list(command)
                chars[i:end] = "-" * len(_NAME)
            i = low.find(_NAME, end, b)
    return command if chars is None else "".join(chars)


_PLAIN_PATH_CHAR = re.compile(r"[\w.~-]")


def _plain_parent_before(command: str, a: int, i: int) -> bool:
    """For the name at ``i`` in a body starting at ``a``: True when no `/` comes right
    before it, or when the path before it is plain text in one word: only letters,
    digits, `_.~-` and `/`, no `.` or `..` folder, starting right after whitespace or
    an opening quote, and (after a quote) with a first folder that could not finish the
    cache folder's parent if another string were glued in front of it."""
    if i <= a or command[i - 1] != "/":
        return True  # a bare name (`AgentAvow:`), not a path segment
    start = i
    while start > a and i - start < _MAX_PATH and (
            command[start - 1] == "/" or _PLAIN_PATH_CHAR.match(command[start - 1])):
        start -= 1
    if start > a and command[start - 1] not in "'\"` \t\n":
        return False  # glued to a variable, `%s`, `{}`, `)` or `+`: built, not written
    parts = command[start:i].split("/")
    folders = [p for p in parts if p]
    if not folders or any(not p.strip(".") for p in folders):
        return False  # `/agentavow`, `./agentavow`, `x/../agentavow`
    if parts[0] == "":
        return True  # an absolute path, written out whole
    return not (command[start - 1:start] in ("'", '"', "`")
                and _completes_cache_parent(parts[0]))


_WORD_CHAR = re.compile(r"\w")
# String surgery in program text (python, node, ruby, perl): a slice, or a call that
# cuts, swaps, splits or decodes characters. Any of these anywhere in a program can turn
# 'r/agentavow:' into a path into AgentAvow's folder.
_STRING_SURGERY = re.compile(
    r"\[\s*[-+\w.]*\s*:"                                   # a slice: [:-1], [1:], [::-1]
    r"|\[\s*-?\w+\s*\.\."                                  # a ruby range: [0..-2]
    r"|\.\s*(?:[lr]?strip|remove(?:suffix|prefix)|delete_(?:suffix|prefix)|delete|squeeze"
    r"|replace(?:All)?|chop|chomp|slice|substr(?:ing)?|g?sub|tr(?:_s)?|translate"
    r"|r?split(?:lines|ext)?|r?partition|trim(?:End|Start|Left|Right)?|with_(?:suffix|name)"
    r"|unquote|unescape)\b"
    r"|(?<![\w$.])(?:substr|chop|chomp|g?sub|translate|split|unquote|unescape"
    r"|decodeURI(?:Component)?|fromCharCode|fromhex)\s*[($;]"
    r"|(?<![\w$.])cho(?:m)?p\s+[$@]"                        # perl: chop $p
    r"|=~|!~|(?<![\w$.])re\s*\.")
# Program text that can change folder, make, move or copy a link, or run a shell,
# directly or through a name built at run time (getattr(os, 'ch' + 'dir')).
_CODE_MOVES = re.compile(
    r"\b(?:f?chdir|symlink(?:Sync|_to)?|hardlink_to|linkSync|ln_sf?|getattr|setattr"
    r"|attrgetter|methodcaller|__getattribute__|__import__|importlib|instance_eval"
    r"|public_send|Reflect|popen\d?|execSync|FileUtils|qx|CORE)\b"
    r"|\b(?:eval|exec|system|send|link|Function|vars|globals|copytree|renames?"
    r"|renameSync|cpSync|move|mv|cp_r)\s*\(|\bos\s*\.\s*replace\b|\.\s*method\s*\("
    r"|\bcwd\s*[=:]|%x[({\[]|&\s*\{|__dict__|\[\s*\[|\[\s*['\"`]\w*['\"`]\s*\+")
# Running a command (a list of words, no shell) moves nothing by itself: it counts as
# a move only beside a folder change, a shell or a link, copy or move program.
_CODE_RUNS = re.compile(
    r"\b(?:subprocess|child_process|spawn(?:Sync)?|execFile(?:Sync)?|exec[lv]\w*|Open3)\b")
_RUN_MOVES = re.compile(
    r"\b(?:cd|pushd)\b|(?<![\w-])-C\b|--(?:directory|cwd)\b|shell\s*=\s*True"
    r"|['\"`](?:(?:ba|z|da|k)?sh|ln|mv|cp|rsync|tar|unzip|ditto|install|env|xargs)['\"`]")
# A folder change to a plain written folder: `os.chdir('web')`.
_LITERAL_CHDIR = re.compile(
    r"\b(?:(?:os|process|Dir)\s*\.\s*)?chdir\s*\(\s*(['\"])([\w./-]+)\1\s*\)")


def _leads_in(path: str) -> bool:
    """Whether ``path`` (absolute) is the cache folder's parent, AgentAvow's folder or a
    folder inside it, or holds an `agentavow` entry that is AgentAvow's folder (a link).
    True when it can't be told."""
    try:
        real = os.path.realpath(path).lower()
        own = os.path.realpath(_own_dir()).lower().rstrip(os.sep)
        if real == os.path.realpath(_own_dir().parent).lower():
            return True
        if real == own or real.startswith(own + os.sep):
            return True
        return os.path.realpath(os.path.join(path, _NAME)).lower() == own
    except Exception:
        return True


def _parent_written(body: str, i: int) -> str | None:
    """The plain path text right before the name at ``i`` (after a `/`), or None for a
    web address (https://agentavow.com)."""
    start = i
    while start > 0 and i - start < _MAX_PATH and (
            body[start - 1] == "/" or _PLAIN_PATH_CHAR.match(body[start - 1])):
        start -= 1
    if body[start - 1:start] == ":" and body.startswith("//", start):
        return None
    return body[start:i]


def _parent_may_lead_in(body: str, i: int, bases: list[str] | None) -> bool:
    """For a name at ``i`` right after a `/`: whether its parent is the cache folder's
    parent now (a link), judged from each folder in ``bases`` for a relative parent
    (None: not known, so it may be). A relative parent that is not there now can only
    become a link through a program that makes one, which :func:`_code_moves_then_names`
    asks about."""
    written = _parent_written(body, i)
    if written is None:
        return False
    if written.startswith("~"):
        if written != "~/" and not written.startswith("~/"):
            return False  # ~user, or a folder named ~ (never expanded in a string)
        return _leads_in(os.path.expanduser(written.rstrip("/") or "~"))
    if written.startswith("/"):
        return _leads_in(written.rstrip("/") or "/")
    if bases is None:
        return True
    rel = written.rstrip("/")
    return any(os.path.lexists(os.path.join(b, rel)) and _leads_in(os.path.join(b, rel))
               for b in bases)


def _shell_bases(command: str, cwd: object) -> list[str] | None:
    """:func:`_tracked_bases` for the shell around the program text: every folder a
    program fed a here-document (:func:`_code_bodies`) can start in, the bodies left
    out (a folder change inside one is judged by :func:`_code_moves_then_names`)."""
    chars = list(command)
    for m in _code_bodies(command):
        a, b = m.end(1), command.rfind("\n", m.end(1), m.end())
        for k in range(a, b):
            if chars[k] != "\n":
                chars[k] = " "
    return _tracked_bases("".join(chars), cwd)


def _name_glued(body: str, end: int) -> bool:
    """`agentavow-gates`, `agentavow.com`, `'agentavow-'`, r'agentavow-\\w+': a `-` or
    `.` after the name, then the string's end (a quote) or a word character within the
    next two characters. A name, not the folder."""
    after = body[end + 1:end + 3]
    return body[end:end + 1] in ("-", ".") and (
        after[:1] in ("", "'", '"', "`") or bool(_WORD_CHAR.search(after)))


def _code_name_can_be_cut(command: str, cwd: object = None) -> bool:
    """Whether program text (:func:`_code_bodies`) holds `agentavow` followed by a
    character a program can cut off or decode into a `/` ('r/agentavow:'[:-1],
    'r/agentavow-key'.replace('-', '/'), 'r/agentavow\\x2fkey'), where the result
    could be AgentAvow's folder:

    - after a parent that is the cache folder's parent now (:func:`_parent_may_lead_in`;
      a relative parent judged from every folder the command can be in), followed by a
      non-word character that does not glue it to a longer name; when where the
      command runs is not known, only by a backslash, or by any non-word character in a
      program that does string surgery (:data:`_STRING_SURGERY`);
    - at the start of a string ('agentavow:'[:-1]), followed by a non-word character
      that does not glue it to a longer name (:func:`_name_glued`), when the program
      does string surgery.

    A name going on in a word (`agentavow_pre_install`, `agentavow-trust`), a program
    with no string surgery, a parent that is not the cache folder's parent and a name in
    the middle of a string (`npm i agentavow-gates`, `kenne@agentavow.com`) are not
    asked about here."""
    known: list = []

    def bases() -> list[str] | None:
        if not known:
            known.append(_shell_bases(command, cwd))
        return known[0]
    for m in _code_bodies(command):
        a, b = m.end(1), command.rfind("\n", m.end(1), m.end())
        if b <= a:
            continue
        body = command[a:b]
        surgery = bool(_STRING_SURGERY.search(body))
        low = body.translate(_ASCII_LOWER)
        i = low.find(_NAME)
        while i >= 0:
            end = i + len(_NAME)
            nxt = body[end:end + 1]
            if nxt and not _WORD_CHAR.match(nxt) and nxt not in "/'\"`":
                prev = body[i - 1:i]
                if prev == "/" and _parent_may_lead_in(body, i, bases()):
                    # A parent that is a link there now (not just maybe): any cut.
                    sure = bases() is not None or (
                        _parent_written(body, i) or "").startswith(("/", "~"))
                    if surgery or nxt == "\\" or (sure and not _name_glued(body, end)):
                        return True
                if surgery and prev and prev in "'\"`" and not _name_glued(body, end):
                    return True
            i = low.find(_NAME, end)
    return False


def _chdir_stays_out(target: str, bases: list[str] | None) -> bool:
    """Whether `chdir('<target>')`, from every folder in ``bases`` (None: not known),
    lands anywhere but the cache folder's parent, AgentAvow's folder or a folder holding
    a link to it. A folder not there now is not one of those: the program could only
    make it one with a call that counts as a move by itself."""
    if bases is None or target.startswith("~") or ".." in target.split("/"):
        return False
    paths = [target] if target.startswith("/") else [os.path.join(b, target) for b in bases]
    try:
        return not any(_leads_in(p) for p in paths)
    except Exception:
        return False


def _code_moves(body: str, bases, surgery: bool) -> bool:
    """Whether a program can change folder, make, move or copy a link, or run a shell
    (:data:`_CODE_MOVES`; a command run as a list of words only beside
    :data:`_RUN_MOVES`). A `chdir` to a plain written folder that leads nowhere near
    AgentAvow's folder (:func:`_chdir_stays_out`; ``bases`` is a callable giving the
    folders the command can be in) does not count, in a program with no string
    surgery."""
    if not surgery and _LITERAL_CHDIR.search(body):
        where = bases()
        body = _LITERAL_CHDIR.sub(
            lambda m: " " if _chdir_stays_out(m.group(2), where) else m.group(0), body)
    if _CODE_MOVES.search(body):
        return True
    return bool(_CODE_RUNS.search(body) and _RUN_MOVES.search(body))


def _code_moves_then_names(command: str, cwd: object = None) -> bool:
    """Whether program text (:func:`_code_bodies`) that can change folder, make a link or
    run a shell (:func:`_code_moves`, the name of the call hidden or not) also names
    AgentAvow's folder in a way a relative path could reach: the name followed by
    anything but a word character or a `-` / `.` that glues it to a longer name
    (:func:`_name_glued`), or any `agentavow` at all when the program also does string
    surgery. Where such a program ends up is not known, so a bare name there is asked
    about. The repo slug (AgentAvow/AgentAvow) is not a name
    here. Without string surgery, emails and web addresses (`@agentavow`,
    `://agentavow`, `.agentavow`) and names going on in a word (`agentavow_x`,
    `agentavow-gates`) are not."""
    known: list = []

    def bases() -> list[str] | None:
        # Where the program starts: the shell's own folder changes.
        if not known:
            known.append(_shell_bases(command, cwd))
        return known[0]
    for m in _code_bodies(command):
        a, b = m.end(1), command.rfind("\n", m.end(1), m.end())
        if b <= a:
            continue
        body = _REPO_SLUG_ANY_CASE.sub(" ", command[a:b])
        surgery = bool(_STRING_SURGERY.search(body))
        if not _code_moves(body, bases, surgery):
            continue
        low = body.translate(_ASCII_LOWER)
        i = low.find(_NAME)
        while i >= 0:
            end = i + len(_NAME)
            if surgery:
                return True
            prev = body[i - 1:i]
            nxt = body[end:end + 1]
            if (not (prev and (_WORD_CHAR.match(prev) or prev in "@.-"))
                    and (not nxt or not _WORD_CHAR.match(nxt))
                    and not _name_glued(body, end)
                    and not body[max(0, i - 3):i] == "://"):
                return True
            i = low.find(_NAME, end)
    return False


def _string_literals(command: str, a: int, b: int, raw_at: int) -> list[tuple[int, int]]:
    """The string literals ('...', "...", `...`) in ``command[a:b]``, as spans of their
    text in the quote-stripped command (whose offset for ``a`` is ``raw_at``). A
    backslash inside one escapes the next character."""
    out, quote, start, r, i = [], "", 0, raw_at, a
    while i < b:
        c = command[i]
        if c == "\\":  # the backslash is dropped; the character after it is kept
            if i + 1 < b and command[i + 1] not in "\"'`\\":
                r += 1
            i += 2
            continue
        if c in "\"'`":
            if not quote:
                quote, start = c, r
            elif c == quote:
                out.append((start, r))
                quote = ""
            i += 1
            continue
        r += 1
        i += 1
    return out


def _other_agentavow_dirs(text: str, cwd: object = None, masked: _Masked | None = None,
                          plain_cd: bool = False, bases: object = None,
                          code: list | None = None) -> str:
    """``text`` with each ``<parent>/agentavow`` segment blanked out when that parent is
    a plain folder whose real path is not the cache folder's parent (a checkout of this
    repo at ~/projects/AgentAvow, the plugin's install folder), so it counts neither as
    a path into AgentAvow's folder nor as a standalone name. Case is kept so the real
    path can be resolved. ``masked``, when given, is ``text`` as
    :func:`_quoted_spaces_masked` reads it (same length): a quoted absolute path with a
    space in it ("/x/Mobile Documents/AgentAvow") is then judged as one word.

    ``bases``, when given, is a callable giving :func:`_tracked_bases` for the command
    (each folder it can be in, or None): a segment the older reading keeps is still
    blanked when every reading of its parent is a plain path that, from where it starts,
    is not the cache folder's parent and does not lead into AgentAvow's folder. A segment
    whose folder named AgentAvow is itself a link into AgentAvow's folder is kept."""
    if masked is not None and len(masked[0]) != len(text):
        masked = None
    code = code if masked is not None and code else []
    if _MAKES_LINK.search(text):
        return text
    has_cd = bool(_CD_WORD.search(text.lower()))
    sets_home = bool(re.search(r"\bhome=", text, re.IGNORECASE))
    may_set_home = sets_home or bool(_MAY_SET_HOME.search(text))
    known: list = []

    def where_from() -> list[str] | None:
        if not known:
            known.append(bases() if callable(bases) else None)
        return known[0]

    def ruled_out(readings: list[tuple[str, bool]], name: str) -> bool:
        if masked is None or not callable(bases):
            return False
        return all(_reading_rules_out(r, where_from(), name, may_set_home, literal)
                   for r, literal in readings)

    def links_in(readings: list[tuple[str, bool]], name: str) -> bool:
        """A reading that is a plain path whose `name` folder is a link into ours."""
        places = (where_from() if callable(bases) else None) or (
            [os.path.expanduser(cwd)] if isinstance(cwd, str) and cwd and not has_cd else [])
        for r, literal in readings:
            w = r if literal and not re.search(r"[$`\\]", r) else _plain_reading(r, sets_home)
            if w is None:
                continue
            w = os.path.expanduser(w)
            for p in ([w] if os.path.isabs(w) else [os.path.join(b, w) for b in places]):
                try:
                    real = os.path.realpath(os.path.join(p, name)).lower()
                    own = os.path.realpath(_own_dir()).lower().rstrip(os.sep)
                except Exception:
                    return True
                if real == own or real.startswith(own + os.sep):
                    return True
        return False
    # Where a relative path lands after a `cd` is known only for one literal `cd`, and
    # only when the word reading can be trusted (a quoted path is not cut in pieces).
    cd_dir = None
    if has_cd and plain_cd and masked is not None and isinstance(cwd, str) and cwd:
        cd_dir = _single_literal_cd_target(text)

    def could_be_cache_parent(p: str) -> bool:
        if cd_dir is not None:  # judged from where it starts and from where the `cd` goes
            return (_is_cache_parent(p, cwd, False, sets_home)
                    or _is_cache_parent(p, cd_dir, False, sets_home))
        return _is_cache_parent(p, cwd, has_cd, sets_home)

    def blank(m: _Segment) -> str:
        parent = m.group(1)
        # The last piece of the parent could finish the cache folder's name when a
        # program glues strings together (`.cach` + `e/agentavow`).
        if _completes_cache_parent(parent[max(parent.rfind(c) for c in _CODE_STOP) + 1:]):
            return m.group(0)
        lits = next((lt for a, b, lt in code if a <= m.start() < b), None)
        in_code = lits is not None
        if in_code:
            # Program text: the parent counts as a folder only when it and the name sit
            # in one string literal ('r/AgentAvow'), as one plain run of path text.
            # A variable, `)`, `%s`, `{}` or a pathlib `/` outside the quotes: asked.
            lit = next(((a, b) for a, b in lits if a < m.end(1) and m.end() <= b), None)
            if lit is None:
                return m.group(0)
            piece = text[max(lit[0], m.start()):m.end(1)]
            piece = piece[max(piece.rfind(" "), piece.rfind("\t")) + 1:]
            if not piece or piece != parent and not parent.endswith(piece) or re.search(
                    r"[%{}$#()\[\],+=\\:;<>|&*?!@`]", piece):
                return m.group(0)
            # A program can change folder or make a link first under a name the text
            # doesn't show (getattr(os, 'ch' + 'dir')): a relative parent is asked about.
            # Only a `/` or `~` path to a folder that is there now is judged on disk.
            if not (piece == "~" or piece.startswith(("/", "~/"))):
                return m.group(0)
            try:
                if not os.path.isdir(os.path.expanduser(piece)):
                    return m.group(0)
            except Exception:
                return m.group(0)
            parent = piece
        if _KEEP_PARENT.search(parent.lower()) and not (
                # `./AgentAvow`, `../AgentAvow`: judged from every folder the command can
                # be in, when this hook can follow each `cd` (0.1.74)
                not in_code and parent in (".", "..") and masked is not None
                and callable(bases) and where_from()):
            return m.group(0)
        start = m.start(1)
        while start > 0 and not text[start - 1].isspace() and text[start - 1] not in _TOKEN_STOP:
            start -= 1
        if in_code:
            start = max(start, m.end(1) - len(parent))
        prefix = text[start:m.end(1)]
        qword = _masked_word(masked, m.end(1))
        whole = m.start(1)
        while whole > 0 and not text[whole - 1].isspace():
            whole -= 1
        name = m.group(0)[len(m.group(0)) - len(_SEGMENT_NAME) + 1:]
        readings = [(prefix, False), (text[whole:m.end(1)], True)] + (
            [(qword, False)] if qword is not None else [])
        spaced = _masked_spaced_word(masked, m.end(1))
        if spaced is not None:  # one shell word with a quoted or escaped space in it
            readings = [(qword or "", False)] + ([(spaced, True)] if spaced != qword else [])
        if masked is not None:  # a quoted `~` at the start is a folder named ~, not home
            opens = masked[1]
            readings = [("./" + r if r.startswith("~") and (
                _masked_word_start(masked[0], m.end(1)) in opens
                or (spaced is not None and m.end(1) - len(r) in opens)) else r, lit)
                for r, lit in readings]
        kept = could_be_cache_parent(prefix) or (
            qword is not None and qword != prefix and could_be_cache_parent(qword))
        if (kept and not _quoted_word_rules_out(masked, m.end(1), cwd, sets_home)
                and not ruled_out(readings, name)):
            return m.group(0)
        if (whole < start and _literally_cache_parent(text[whole:m.end(1)], cwd, sets_home)
                and not ruled_out(readings, name)):
            return m.group(0)
        if links_in(readings, name):
            return m.group(0)
        return parent + "/_"
    found = _segments(text)
    if len(found) > _MAX_SEGMENTS:
        return text
    pieces, at = [], 0
    for seg in found:
        pieces.append(text[at:seg.start()])
        pieces.append(blank(seg))
        at = seg.end()
    pieces.append(text[at:])
    return "".join(pieces)


_CD_WORD = re.compile(r"\b(?:cd|pushd|chdir)\b")
_CD_LITERAL = re.compile(r"\b(?:cd|pushd)[ \t]+([^\s;&|<>()]+)", re.IGNORECASE)


# Other ways a command can change folder or run a shell the plain text does not show.
_HIDDEN_CD_OR_SHELL = re.compile(
    r"(?<![\w-])-[A-Za-z]*C|--(?:directory|chdir|cwd|working-directory)\b"
    r"|\b(?:eval|source|exec|sh|bash|zsh|dash|ksh|mksh|fish|csh|tcsh|xargs|osascript)\b"
    r"|-execdir\b|-ok(?:dir)?\b|(?:^|[\s;&|(])\.[ \t]|\$[({]|`")
_CD_TARGET_RAW = re.compile(r"\b(?:cd|pushd)[ \t]+([^\s;&|<>()]+)[ \t]*(.?)")
# Words after which the next word is still in command position.
_LEAD_WORDS = {"sudo", "doas", "exec", "command", "builtin", "nohup", "time", "env", "nice",
               "timeout", "stdbuf", "if", "then", "else", "elif", "do", "while", "until",
               "!", "{", "(", "&&", "||"}
# A command word the plain text can't name: a variable, a quote or a backslash in it.
_DISGUISED_WORD = re.compile(r"[\\\"']|\$[A-Za-z_{(\d@*#?!$-]")


def _command_word_disguised(command: str) -> bool:
    """Whether any simple command's own name (the word in command position, after
    `VAR=x`, `sudo`, `env`, `if` and the like) holds a variable, a quote or a backslash:
    the command it runs (a `cd`, a shell) is then unknown. Here-document bodies are
    skipped: one fed to a shell already fails the gate by the shell's name."""
    segs, subs = _shell_parts(_bodies_dropped(command))
    for seg in segs + subs:
        if seg in _SEPARATORS:
            continue
        for word in seg.replace("(", " ( ").replace("{", " { ").split():
            if re.match(r"^\w+=", word) or word in ("(", "{"):
                continue
            if _DISGUISED_WORD.search(word):
                return True
            if word in _LEAD_WORDS or word.startswith("-") or word[:1].isdigit():
                continue
            break
    return False


def _plain_single_cd(command: str) -> bool:
    """Whether ``command`` (as written) changes folder exactly once, with `cd` or
    `pushd` and one plain target (no quote or backslash in it, no second argument),
    and has no other way to change folder or run a hidden shell: a `-C` option, eval,
    source or `.`, a shell, xargs, find -exec, osascript, `$(`, `${`, a backtick, or a
    command name holding a variable, a quote or a backslash."""
    if len(_CD_WORD.findall(command.lower())) != 1 or _HIDDEN_CD_OR_SHELL.search(command):
        return False
    if _command_word_disguised(command):
        return False
    m = _CD_TARGET_RAW.search(command)
    if not m or re.search(r"[\"'\\]", m.group(1)):
        return False
    return m.group(2) in ("", ";", "&", "|", ")", "\n")


def _single_literal_cd_target(text: str) -> str | None:
    """The folder a command changes into, when it has exactly one `cd` or `pushd` (no
    `chdir`) and its target is a literal absolute path: no variable, glob, `~`, flag or
    substitution. None otherwise: where a relative path lands is then unknown."""
    if len(_CD_WORD.findall(text.lower())) != 1:
        return None
    m = _CD_LITERAL.search(text)
    if not m:
        return None
    target = m.group(1)
    if not target.startswith("/") or _UNRESOLVED.search(target) or "~" in target:
        return None
    return target
# A here-document body (text fed to a command, not paths it opens), and a shell word.
_HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)(\w+)\1[^\n]*\n.*?\n[ \t]*\2[ \t]*(?=\n|$)", re.S)
_SHELL_WORD = re.compile(r"[^\s;&|<>()=,]+")


def _cwd_place(cwd: object) -> str:
    """Where the step runs: "own" inside AgentAvow's folder, "cache" in the folder that
    holds it (~/.cache), "" anywhere else or unknown. Real paths, so a link counts."""
    if not isinstance(cwd, str) or not cwd:
        return ""
    try:
        here = os.path.realpath(os.path.expanduser(cwd)).lower()
        own = os.path.realpath(_own_dir()).lower()
        if here == own or here.startswith(own.rstrip(os.sep) + os.sep):
            return "own"
        if here == os.path.realpath(_own_dir().parent).lower():
            return "cache"
    except Exception:
        return ""
    return ""


def _relative_word_reaches_own_dir(command: str) -> bool:
    """Run from ~/.cache: whether a relative word in the command (``agentavow``,
    ``agentavow/x``, ``./agentavow``, or a glob such as ``agent*/`` or ``*``) resolves to
    AgentAvow's folder. Here-document bodies are text, not paths, and are skipped."""
    body = re.sub(r"[\"'`\\]", "", _drop_text_heredocs(command)).lower()
    for m in _SHELL_WORD.finditer(body):
        word = m.group(0)
        while word.startswith("./"):
            word = word[2:]
        if word[:1] in ("/", "~", "$", "-"):
            continue
        head = word.split("/", 1)[0]
        if head and fnmatch.fnmatchcase("agentavow", head):
            return True
    return False


def _cd_cannot_reach_own_dir(s: str, cwd: object) -> bool:
    """A command with a single `cd` into a bare relative `agentavow`, run from a folder
    that is not the cache folder, cannot land in AgentAvow's folder (a checkout named
    AgentAvow, entered from its parent). Unknown cwd, or a second `cd` that could move
    first: not ruled out."""
    if not isinstance(cwd, str) or not cwd or len(_CD_WORD.findall(s)) != 1:
        return False
    try:
        here = os.path.realpath(os.path.expanduser(cwd))
        return here != os.path.realpath(_own_dir().parent)
    except Exception:
        return False


def _masked_without_slugs(command: str) -> _Masked | None:
    """:func:`_quoted_spaces_masked`, lined up with the text :func:`_shell_names_own_files`
    hands to :func:`_other_agentavow_dirs`. None when the command holds a repo slug: that
    text has the slug cut out, so the offsets would not line up."""
    if _REPO_SLUG_ANY_CASE.search(re.sub(r"[\"'`\\]", "", command)):
        return None
    return _quoted_spaces_masked(command)


# Making a link to, or a copy of, the cache folder or the folder that holds it: once a
# link exists under a plain name, a later step can reach the folder by a path that never
# spells it. So any command that links, copies, moves or archives, and names either
# folder (any spelling: ~, $HOME, ${HOME}, the absolute path, a glob, a brace list),
# asks the person.
_LINK_OR_COPY = re.compile(
    r"(?<![\w.-])(?:ln|cp|gcp|mv|install|rsync|ditto|tar|gtar|bsdtar|zip|7z|7za|cpio|pax|"
    r"mount|bindfs|rclone|scp|unison)(?![\w.-])|symlink|hardlink|copytree|copyfile|copy2",
    re.IGNORECASE)
_MAKES_LINK_ONLY = re.compile(
    r"(?<![\w.-])(?:ln|mount|bindfs)(?![\w.-])|symlink|\blink\b", re.IGNORECASE)
_DIR_CHANGE = re.compile(
    r"\b(?:cd|pushd|chdir)\b|(?<![\w-])-[A-Za-z]*C|--(?:directory|chdir|cwd|working-directory)\b")
_LINK_WORD_SPLIT = re.compile(r"[\s;&|<>()=]+")
_MAX_BRACE = 64


def _brace_expanded(word: str) -> list[str] | None:
    """``word`` with its `{a,b}` lists expanded as a shell would; None past
    ``_MAX_BRACE`` words (too many to judge one by one)."""
    out, todo = [], [word]
    while todo:
        w = todo.pop()
        m = re.search(r"\{([^{}]*,[^{}]*)\}", w)
        if not m:
            out.append(w)
        else:
            todo.extend(w[:m.start()] + alt + w[m.end():] for alt in m.group(1).split(","))
        if len(out) + len(todo) > _MAX_BRACE:
            return None
    return out


def _part_matches(pat: str, name: str) -> bool:
    """One path part against one glob part; a leading dot is matched only by a dot."""
    if name.startswith(".") and not pat.startswith("."):
        return False
    return fnmatch.fnmatchcase(name, pat)


def _path_hits(path: str, target: str, under: bool) -> bool:
    """Whether the absolute, normalised ``path`` (it may be a glob) is ``target``, or
    with ``under``, is ``target`` or somewhere inside it. Both lower case."""
    if not _GLOB_CHAR.search(path):
        return path == target or (under and path.startswith(target.rstrip("/") + "/"))
    if "**" in path:
        return fnmatch.fnmatchcase(target, path) or (
            under and fnmatch.fnmatchcase(target + "/x", path))
    pc = [c for c in path.split("/") if c]
    tc = [c for c in target.split("/") if c]
    if len(pc) < len(tc) or (not under and len(pc) != len(tc)):
        return False
    return all(_part_matches(p, t) for p, t in zip(pc, tc))


def _links_or_copies_cache(command: str, cwd: object) -> bool:
    """Whether a command that makes a link or a copy (`ln`, `cp`, `rsync`, `ditto`, `mv`,
    `tar`, `zip`, ...) names AgentAvow's cache folder or the folder that holds it
    (~/.cache), in any spelling, or runs inside either. When the command also changes
    folder, any word inside ~/.cache counts: a relative `..` after it could reach the
    folder. A word built from another variable cannot be judged and does not count."""
    if not _LINK_OR_COPY.search(command):
        return False
    try:
        text = _strip_prose(command)  # what echo prints and text here-documents hold
    except Exception:
        text = command
    if not _LINK_OR_COPY.search(text):
        return False
    raw = re.sub(r"[\"'`\\]", "", text)
    sets_home = bool(re.search(r"\bhome=", raw, re.IGNORECASE))
    moves = bool(_DIR_CHANGE.search(raw))
    try:
        parent, own = _own_dir().parent, _own_dir()
        targets = {os.path.normpath(str(parent)).lower(), os.path.realpath(parent).lower(),
                   os.path.normpath(str(own)).lower(), os.path.realpath(own).lower()}
        parents = {os.path.normpath(str(parent)).lower(), os.path.realpath(parent).lower()}
        # A link (not a copy) to any folder above it, `/` and home included, reaches it
        # too through a path that never names it.
        ancestors: set[str] = set()
        if _MAKES_LINK_ONLY.search(raw):
            for base in (os.path.normpath(str(own)), os.path.realpath(own)):
                ancestors.update(str(a).lower() for a in pathlib.PurePosixPath(base).parents)
        if moves and isinstance(cwd, str) and cwd:  # where a relative word lands is unknown
            here = os.path.realpath(os.path.expanduser(cwd)).lower()
            if any(_path_hits(here, p, True) for p in parents):
                return True
    except Exception:
        return True
    # Split at commas too (`os.symlink(a,b)`), and also not (a brace list `{a,b}`).
    words = dict.fromkeys(_LINK_WORD_SPLIT.split(raw) + re.split(r"[\s;&|<>()=,]+", raw))
    for word in words:
        if not word:
            continue
        if "xdg_cache_home" in word.lower():
            return True
        if _HOME_VAR.search(word):
            if sets_home:
                return True
            word = _HOME_VAR.sub("~", word)
        if "$" in word:
            continue
        expanded = _brace_expanded(word)
        if expanded is None:
            return True
        for w in expanded:
            if w.startswith("~"):
                w = os.path.expanduser(w)
            if not os.path.isabs(w):
                rel = os.path.normpath(w).lower()
                last = rel.rsplit("/", 1)[-1]
                if moves or not isinstance(cwd, str) or not cwd:
                    if (_part_matches(last, ".cache") or rel.endswith(".cache/agentavow")
                            or (last == "agentavow" and "cache" in rel)):
                        return True
                    continue
                w = os.path.join(os.path.expanduser(cwd), w)
            p = os.path.normpath(w).lower()
            try:  # no real path is this long: compare it as written
                real = p if _GLOB_CHAR.search(p) or len(p) > _MAX_PATH else (
                    os.path.realpath(w).lower())
            except Exception:
                return True
            for cand in {p, real}:
                if any(_path_hits(cand, t, False) for t in targets | ancestors):
                    return True
                if moves and any(_path_hits(cand, t, True) for t in parents):
                    return True
    return False


# ── Out of reach (0.1.70): nothing in the command can get to ~/.cache ──────────────
# The readings below key on the name AgentAvow, so a note, a page, a PR body or a
# worktree folder that only mentions the name was asked about too. Reaching
# ~/.cache/agentavow takes a way to the folder that holds it (~/.cache): that name in
# some spelling, a glob, a link to it (or to a folder above it) that already exists
# where the command looks, a step run from there or above it, a folder change, or text
# that the shell or a program builds, decodes or runs. A command with none of those
# cannot land in the folder, whatever else it names, and is let through before the name
# readings run. Each sign below hands the command on to those readings unchanged, so
# this check only ever takes an ask away from a command that cannot reach the folder.

# ".cache" and $XDG_CACHE_HOME anywhere; a piece of the name (as '.c'+'ache' leaves, or
# $PIP_CACHE_DIR) anywhere but program text, where the home folder is checked instead.
_REACH_CACHE = re.compile(r"\.cache|xdg")
_REACH_TEXT = re.compile(r"cach|ache")
# A shell variable other than HOME: $X, ${X...}, $1, $@, $?, $$, ${#X}, ${!X}.
_REACH_VAR = re.compile(r"\$(?!(?:HOME|\{HOME\})(?![\w\[:#%/^,@-]))(?:\{|[A-Za-z_0-9@*#?$!-])")
# Escapes and ANSI-C quotes that spell a character another way: `\x63`, `\143`, `$'..'`.
_REACH_ESCAPE = re.compile(
    r"\\(?:[xX][0-9a-fA-F]|[uU][0-9a-fA-F{]|N\{|[0-7]|c[A-Za-z@])|\$['\"]")
# Program or shell text that decodes, reverses or rebuilds text, runs code it builds,
# makes or moves a link, unpacks an archive (which can hold a link), or sets HOME.
_REACH_CODE = re.compile(
    r"chr\b|fromcharcode|codepoint|b64|base64|base32|decode|fromhex|unhexlify|hexlify|"
    r"codecs|rot_?13|\[::-|revers|\brev\b|\btac\b|translate|maketrans|pack\(|unpack|"
    r"\bxxd\b|\bod\b|uudecode|zlib|gzip|gunzip|bz2|lzma|marshal|pickle|%c|"
    r"\beval\b|eval\(|\bexec\b|exec\(|exec_|execfile|execsync|execl|execv|compile\(|"
    r"__import__|importlib|getattr|setattr|globals\(|locals\(|__builtins__|"
    r"subprocess|system\(|popen|spawn|child_process|open3|shell\s*=|"
    r"\bln\b|symlink|link\(|linksync|hardlink|\bmount\b|bindfs|\bmv\b|rename\(|renamesync|"
    r"os\.replace|shutil|copytree|copyfile|\btar\b|tarfile|zipfile|unzip|extract|"
    r"\b7za?\b|cpio|\bpax\b|ditto|rsync|chdir|popd|"
    r"\b(?:home|cdpath|pwd|oldpwd|zdotdir)\s*=|\bcd\s+-(?:\s|$|[;&|)])")
# Shell that builds or runs text: a substitution, a parameter operator, a shell run on a
# script or a pipe, eval / source / `.`, xargs, find -exec, osascript. (Checked on the
# shell text only: here-documents that are only text and echo words are left out.)
_REACH_SHELL_PARTS = (
    r"\$\(|<\(|>\(|\$\{[^}]*[^\w}]|\$\{\w+\}\w|\$\w+[^\w\s/\"'`;&|<>()=,]"
    r"|(?<![\w./-])(?:sh|bash|zsh|dash|ksh|mksh|fish|csh|tcsh|osascript|source|xargs|"
    r"eval|exec|envsubst|alias)(?![\w.-])"
    r"|(?:^|[;&|(\s])\.\s+\S|-exec(?:dir)?\b|-ok(?:dir)?\b"
    r"|\|\s*(?:\S*/)?(?:python[\d.]*|node|nodejs|perl|ruby|php|deno|bun|lua|tclsh|awk|"
    r"gawk)\b")
_REACH_SHELL = re.compile(r"`|" + _REACH_SHELL_PARTS)
# The same for printed text and here-document bodies, where a backtick is often only
# markdown: there a backtick pair counts when what it holds runs a command that prints.
_REACH_SHELL_TEXT = re.compile(_REACH_SHELL_PARTS)
_REACH_PRINTS = (
    r"(?:\S*/)?(?:echo|printf|print|sed|tr|awk|gawk|rev|cut|paste|base64|xxd|od|perl|"
    r"python[\d.]*|ruby|node|cat|head|tail|dirname|basename|realpath|readlink|pwd|ls|find|"
    r"printenv|env|id|whoami|getent|eval|expr|jq|git|tac|sort|uniq|grep|xargs|sh|bash|zsh)"
    r"(?:\s|$)")
_REACH_TICK_RUNS = re.compile(
    r"\s*" + _REACH_PRINTS + r"|.*(?:[|;&]\s*" + _REACH_PRINTS + r"|\$\(|\$\{)")
# An interpreter given its program on the command line or in a file (`python3 -c`,
# `node x.js`): then the whole command counts as program text.
_REACH_RUNS_CODE = re.compile(
    r"(?<![\w.-])(?:python[\d.]*|node|nodejs|perl|ruby|php|deno|bun|lua|tclsh|osascript)"
    r"(?:\s+-(?!m\b)[^\s-][^\s]*)*\s+(?![-<|;&>]|m\s)\S|<<<")
# Program text that asks for the home folder (or the folder a step runs in), lists
# folders, or reads text handed to it from outside.
_REACH_HOME = re.compile(
    r"homedir|home\(|\.home\b|expanduser|expand_path|environ|getenv|process\.env|env\[|"
    r"\$env\{|env\.get\(|userprofile|getpw|getuser|getlogin|whoami|logname|\$user\b|"
    r"cwd\(|\bpwd\b|abspath|realpath|resolve\(|absolute\(|__file__|__dir|dirname\(|"
    r"\.parent\b|listdir|scandir|iterdir|walk\(|glob|readdir|opendir|chdir|proc/self|"
    r"sys\.path")
# A home folder or a climb out of the working folder written out (`~`, `..`, /Users/x,
# $HOME, a `cd`): it only leads to ~/.cache when the text also cuts or joins strings.
_REACH_HOME_WORD = re.compile(
    r"~(?:[/a-z_'\"\s]|$)|(?:^|[/'\"\s(,=])\.\.(?:$|[/'\"\s),])|(?<![\w-])home(?![\w.-])|"
    r"\bcd\b|pushd|pardir|(?:/users|/home|/root|/var/root)(?:[/'\"\s]|$)")
# Program text that reads what the shell hands it (arguments, standard input).
_REACH_READS_SHELL = re.compile(r"argv|stdin|input\(|readline|\$\d|\$@|@argv|\$argv")
_REACH_JOINS = re.compile(
    r"['\"]\s*\+\s*['\"\w(]|[\w)\]'\"]\s*\+\s*['\"]|\.join\(|\.replace\(|\.format\(|"
    r"['\"]\s*%\s*[(\w'\"]|\bf['\"][^'\"\n]*\{|\[\s*-?\d*\s*:\s*-?\d*\s*\]|\.sub\(|"
    r"\.[lr]?strip\(|\.r?split\(|partition\(|removeprefix|removesuffix|\.slice\(|substr|"
    r"concat\(|\bchop\b|\bchomp\b|\|\s*(?:tr|sed|awk|gawk|cut|rev)\b|\$\{|\$\(|"
    r"['\"]\.['\"$\w]|['\"]\s+\.\s+['\"$]|[\w)]\s+\.\s+['\"]|\.=|\+=|['\"][ \t]*['\"]|"
    r"substitute\(|template\(|#\{|<<\s*['\"]|[\w)\]]\s*/\s*['\"]|\)\s*/\s*['\"\w]|"
    r"\w\s+/\s+['\"(]")
_REACH_SPLIT = re.compile(r"[\s'\"`(),;+=\[\]{}<>|&]+")
_REACH_MAX_WORDS = 3000
_REACH_MAX_DIRS = 64
_REACH_MAX_ENTRIES = 20_000


def _reach_places() -> tuple[set[str], set[str]] | None:
    """(the cache folder ~/.cache, every folder above AgentAvow's folder), each spelled
    as written and as its real path, lower case. None when they cannot be worked out."""
    try:
        own = _own_dir()
        cache = {os.path.normpath(str(own.parent)).lower(),
                 os.path.realpath(own.parent).lower()}
        above: set[str] = set()
        for base in (os.path.normpath(str(own)), os.path.realpath(own)):
            above.update(str(a).lower() for a in pathlib.PurePosixPath(base).parents)
        return cache, above
    except Exception:
        return None


def _reach_hits(path: str, cache: set[str], above: set[str]) -> bool:
    """Whether ``path`` (lower case) is ~/.cache, inside it, or a folder above it."""
    return path in above or any(path == c or path.startswith(c.rstrip("/") + "/")
                                for c in cache)


def _reach_value(word: str) -> str | None:
    """A shell word with `~` and `$HOME` put in. None when it holds any other variable
    (the shell can set one in many ways this hook does not follow, and its environment
    is not the hook's), a `$HOME` glued to other text in one path part, or a `~` form
    other than `~` or `~user`. (A command that sets HOME never gets here.)"""
    home = str(pathlib.Path.home())
    out_parts = []
    for part in word.split("/"):
        if "$" in part:
            if not re.fullmatch(r"\$(?:HOME|\{HOME\})", part):
                return None
            part = home
        out_parts.append(part)
    out = "/".join(out_parts)
    if out.startswith("~"):
        out = os.path.expanduser(out)
        if out.startswith("~"):
            return None
    return out


def _single_quoted_dropped(text: str) -> str | None:
    """Shell text without its single-quoted strings (the shell reads nothing in them:
    no substitution, no variable). Quotes inside double quotes and after a backslash
    are kept as text. None when a quote is left open."""
    out, i, n, dq = [], 0, len(text), False
    while i < n:
        c = text[i]
        if c == "\\" and i + 1 < n and text[i + 1] != "\n":
            out.append(text[i:i + 2])
            i += 2
            continue
        if c == '"':
            dq = not dq
        elif c == "'" and not dq:
            if i and text[i - 1] == "$":  # $'...': spelled characters, read elsewhere
                return None
            j = text.find("'", i + 1)
            if j < 0:
                return None
            out.append("''")
            i = j + 1
            continue
        out.append(c)
        i += 1
    return None if dq else "".join(out)


def _gaps(spans: set[tuple[int, int]], n: int) -> list[tuple[int, int]]:
    """The stretches of 0..n that none of ``spans`` covers."""
    out, at = [], 0
    for a, b in sorted(spans):
        if a > at:
            out.append((at, a))
        at = max(at, b)
    if at < n:
        out.append((at, n))
    return out


def _reach_prefixes(path: str):
    """``path`` and each folder above it in the path as written: a/b/c, a/b, a."""
    path = path.rstrip("/") or path
    while path and path not in ("/", "."):
        yield path
        if "/" not in path:
            return
        path = path.rsplit("/", 1)[0] or "/"


# A python program that only edits text: the modules it may import, the calls that open
# or name a file, and the calls it may not make at all.
_PY_SAFE_MODULES = {
    "re", "json", "sys", "pathlib", "collections", "textwrap", "datetime", "time", "math",
    "itertools", "functools", "html", "difflib", "csv", "hashlib", "typing", "dataclasses",
    "pprint", "unicodedata", "statistics", "random", "uuid", "copy", "enum", "fractions",
    "decimal", "__future__"}
_PY_PATH_TYPES = {"Path", "PurePath", "PosixPath", "PurePosixPath", "WindowsPath",
                  "PureWindowsPath"}
# Path methods and attributes that give another path, list a folder or move a file.
_PY_PATH_BUILDS = {
    "joinpath", "with_name", "with_stem", "with_suffix", "with_segments", "relative_to",
    "parent", "parents", "resolve", "absolute", "expanduser", "readlink", "iterdir", "glob",
    "rglob", "walk", "cwd", "home", "anchor", "rename", "symlink_to", "hardlink_to",
    "link_to", "samefile"}
# What a program may do with a Path it holds.
_PY_PATH_READS = {
    "read_text", "write_text", "read_bytes", "write_bytes", "open", "exists", "is_file",
    "is_dir", "is_symlink", "unlink", "touch", "mkdir", "rmdir", "stat", "lstat", "chmod",
    "name", "stem", "suffix", "suffixes", "as_posix", "replace"}
_PY_BANNED_NAMES = {
    "eval", "exec", "compile", "getattr", "setattr", "delattr", "globals", "locals", "vars",
    "__import__", "__builtins__", "breakpoint", "input", "type", "object", "super"}
_PY_SYS_OK = {"argv", "stdin", "stdout", "stderr", "exit"}
_PY_BUILTINS = {
    "print", "len", "str", "int", "float", "bool", "list", "dict", "set", "tuple",
    "frozenset", "sorted", "enumerate", "range", "min", "max", "sum", "any", "all",
    "isinstance", "repr", "zip", "map", "filter", "abs", "round", "iter", "next", "open",
    "ord", "hex", "divmod", "hash", "callable", "bytes", "bytearray", "slice", "format",
    "exit", "quit", "True", "False", "None", "Exception", "ValueError", "KeyError",
    "IndexError", "TypeError", "RuntimeError", "AssertionError", "SystemExit",
    "StopIteration", "FileNotFoundError", "NotImplementedError", "staticmethod",
    "property", "issubclass"} | _PY_PATH_TYPES
_PY_MAX_NODES = 20_000


def _py_body_paths_literal(source: str, bases: list[str], cache: set[str],
                           above: set[str]) -> bool:
    """Whether a python program can only open, write or name files at paths written out
    whole in it: a string, a name bound only to strings, `Path('...')`, or an argument
    the shell hands it (shell words are judged on their own). Then however it cuts or
    joins its strings, it only changes text, never which file it opens. Any module but
    a few text ones (so no `os`, `shutil`, `subprocess`), a dynamic call, a path built
    from parts, a path method that gives another path, `Path.replace` to a built name,
    or a path call passed around as a value: False."""
    import ast
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False
    nodes = list(ast.walk(tree))
    if len(nodes) > _PY_MAX_NODES:
        return False
    called = {id(n.func) for n in nodes if isinstance(n, ast.Call)}
    binds: dict[str, list] = {}  # name -> values bound to it (None: bound some other way)

    def bind(target, value=None) -> None:
        for n in ast.walk(target):
            if isinstance(n, ast.Name):
                binds.setdefault(n.id, []).append(value if n is target else None)
    for node in nodes:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = ([a.name for a in node.names] if isinstance(node, ast.Import)
                    else [node.module or ""])
            if (isinstance(node, ast.ImportFrom) and node.level) or any(
                    m.split(".")[0] not in _PY_SAFE_MODULES for m in mods):
                return False
            if isinstance(node, ast.ImportFrom) and any(  # Path under another name, or *
                    a.name == "*" or (a.asname and a.asname != a.name) for a in node.names):
                return False
            for a in node.names:
                binds.setdefault((a.asname or a.name).split(".")[0], []).append(None)
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            return False
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                bind(t, node.value)
        elif isinstance(node, ast.AnnAssign):
            bind(node.target, node.value)
        elif isinstance(node, (ast.AugAssign, ast.NamedExpr, ast.For, ast.AsyncFor,
                               ast.comprehension)):
            bind(node.target)
        elif isinstance(node, ast.withitem) and node.optional_vars is not None:
            bind(node.optional_vars)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            binds.setdefault(node.name, []).append(None)
        elif isinstance(node, ast.arg):
            binds.setdefault(node.arg, []).append(None)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            binds.setdefault(node.name, []).append(None)
        elif type(node).__name__ in ("MatchAs", "MatchStar", "MatchMapping"):
            name = getattr(node, "name", None) or getattr(node, "rest", None)
            if name:
                binds.setdefault(name, []).append(None)

    def makes_path(e) -> bool:
        f = getattr(e, "func", None)
        return isinstance(e, ast.Call) and (
            (isinstance(f, ast.Name) and f.id in _PY_PATH_TYPES)
            or (isinstance(f, ast.Attribute) and f.attr in _PY_PATH_TYPES))

    def literal(e, depth: int = 0) -> str | None:
        """The path ``e`` stands for when written out whole; "" for a shell argument."""
        if depth > 20:
            return None
        if isinstance(e, ast.Constant) and isinstance(e.value, str):
            return e.value
        if (isinstance(e, ast.Subscript) and isinstance(e.value, ast.Attribute)
                and isinstance(e.value.value, ast.Name) and e.value.value.id == "sys"
                and e.value.attr == "argv" and isinstance(e.slice, ast.Constant)):
            return ""
        if makes_path(e) and len(e.args) == 1 and not e.keywords:
            return literal(e.args[0], depth + 1)
        if isinstance(e, ast.Name):
            values = binds.get(e.id)
            if not values or any(v is None for v in values):
                return None
            found = [literal(v, depth + 1) for v in values]
            return None if any(f is None for f in found) else found[0]
        return None

    def path_ok(e) -> bool:
        p = literal(e)
        return p is not None and (
            not p or not _names_folder_that_may_be_cache(p, bases, cache, above))
    # A name bound to a Path anywhere is a path name: every binding must be whole, and a
    # Path (made, or held by a name) is only ever bound to a name, read through one of
    # the methods below, or opened. Nothing else can hand it on.
    path_names = {name for name, values in binds.items()
                  if any(v is not None and makes_path(v) for v in values)}
    for name in path_names:
        if not path_ok(ast.Name(id=name)):
            return False
    parent = {id(c): n for n in nodes for c in ast.iter_child_nodes(n)}
    for node in nodes:
        is_path = makes_path(node) or (isinstance(node, ast.Name) and node.id in path_names
                                       and isinstance(node.ctx, ast.Load))
        if not is_path:
            continue
        up = parent.get(id(node))
        if isinstance(up, ast.Assign) and up.value is node and all(
                isinstance(t, ast.Name) for t in up.targets):
            continue
        if (isinstance(up, ast.Call) and up.args and up.args[0] is node
                and isinstance(up.func, ast.Name) and up.func.id == "open"):
            continue
        if isinstance(up, ast.Attribute) and up.value is node and up.attr in _PY_PATH_READS:
            if up.attr in ("replace", "open") and not (
                    isinstance(parent.get(id(up)), ast.Call) and parent[id(up)].func is up):
                return False
            continue
        return False
    for node in nodes:
        if isinstance(node, ast.Name):
            if node.id in _PY_BANNED_NAMES:
                return False
            if (isinstance(node.ctx, ast.Load) and node.id not in binds
                    and node.id not in _PY_BUILTINS):
                return False  # a name from nowhere: the program is not all here
            if node.id in _PY_PATH_TYPES | {"open"} and id(node) not in called:
                return False  # `f = open`, `map(Path, xs)`: a path call passed around
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("_") or node.attr in _PY_PATH_BUILDS:
                return False
            if node.attr in _PY_PATH_TYPES and id(node) not in called:
                return False
            if (isinstance(node.value, ast.Name) and node.value.id == "sys"
                    and node.attr not in _PY_SYS_OK):
                return False
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            return False  # Path / 'part': a path built from parts
        elif isinstance(node, ast.Starred):
            return False
        elif isinstance(node, ast.Call):
            f = node.func
            if makes_path(node) or (isinstance(f, ast.Name) and f.id == "open"):
                if not node.args or not path_ok(node.args[0]) or (
                        makes_path(node) and (len(node.args) != 1 or node.keywords)):
                    return False
                if any(k.arg in ("file", "opener") for k in node.keywords):
                    return False
            elif isinstance(f, ast.Attribute) and f.attr == "replace":
                recv = f.value  # Path.replace moves the file: its target must be whole
                if makes_path(recv) or (isinstance(recv, ast.Name) and recv.id in path_names):
                    if not all(path_ok(a) for a in node.args) or node.keywords:
                        return False
    return True


def _python_code_bodies(command: str) -> list[str]:
    """The program text of each quoted here-document fed straight to python."""
    out = []
    for m in _code_bodies(command):
        start = command.rfind("\n", 0, m.start()) + 1
        head = re.split(r"[;&|]", command[start:m.start()])[-1]
        words = [w.rsplit("/", 1)[-1] for w in head.split()]
        if any(re.match(r"^python[\d.]*$", w) for w in words) and not any(
                w in ("node", "nodejs", "perl", "ruby") for w in words):
            body = command[m.end(1) + 1:m.end()]
            out.append(body.rsplit("\n", 1)[0] if "\n" in body else "")
    return out


def _names_folder_that_may_be_cache(value: str, bases: list[str], cache: set[str],
                                    above: set[str]) -> bool:
    """Whether a path has a part named agentavow, or a glob that matches it, under a
    folder that is ~/.cache, the home folder or one above it, or that does not exist
    yet (and so could become a link to ~/.cache before the path is used)."""
    parts = value.split("/")
    for i, part in enumerate(parts):
        if part.lower() != "agentavow" and not (
                _GLOB_CHAR.search(part) and fnmatch.fnmatchcase("agentavow", part.lower())):
            continue
        parent = "/".join(parts[:i]) or ("/" if value.startswith("/") else "")
        if _GLOB_CHAR.search(parent):
            return True
        for b in ([parent] if os.path.isabs(parent) else
                  [os.path.join(base, parent) if parent else base for base in bases]):
            # ~/.cache itself, or the home folder or a folder above it (where a folder
            # named agentavow sits right beside the real one): asked, as before.
            if not os.path.isdir(b) or _reach_hits(os.path.realpath(b).lower(), cache, above):
                return True
    return False


def _names_home(text: str) -> bool:
    """Whether text (lower case) writes out the home folder or a climb from the working
    folder: `~`, `..`, $HOME, a `cd`, /Users/..., the home folder's path or user name."""
    home = os.path.realpath(pathlib.Path.home()).lower()
    user = os.path.basename(home)
    return bool(_REACH_HOME_WORD.search(text) or _HOME_VAR.search(text) or home in text
                or os.path.normpath(str(pathlib.Path.home())).lower() in text
                or (len(user) >= 3 and re.search(
                    r"(?<![\w-])" + re.escape(user) + r"(?![\w-])", text)))


def _code_may_build_a_way(code: str, shell_text: str) -> bool:
    """Whether program text (lower case) holds the name AgentAvow or the home folder,
    itself or through what the shell hands it (arguments, standard input)."""
    shell = shell_text.lower()
    from_shell = bool(_REACH_READS_SHELL.search(code))
    return ("agentavow" in code or _names_home(code)
            or (from_shell and ("agentavow" in shell or _names_home(shell))))


def _out_of_reach(command: str, cwd: object) -> bool:
    """Whether nothing in the command can lead to ~/.cache, so it cannot read or change
    AgentAvow's folder whatever names it holds. False (not proven) at the first sign of a
    way there, and whenever the command cannot be read in full."""
    if not isinstance(cwd, str) or not cwd or not os.path.isabs(os.path.expanduser(cwd)):
        return False
    places = _reach_places()
    if places is None:
        return False
    cache, above = places
    here = os.path.realpath(os.path.expanduser(cwd)).lower()
    if _reach_hits(here, cache, above):  # run from ~/.cache, inside it, or above it
        return False
    flat = re.sub(r"[\"'`\\]", "", command).lower()
    if (_REACH_CACHE.search(flat) or _REACH_ESCAPE.search(command)
            or _REACH_CODE.search(command.lower())):
        return False
    if _too_big_to_read(command) or _nesting_depth(command) > _MAX_NESTING:
        return False
    spans = _heredoc_spans(command)
    if spans is None or not _heredocs_live(command):
        return False
    # Here-documents must be read exactly as the shell reads them, or not trusted at all:
    # one at most, its word whole, its closing line the word alone, no line before it
    # that is the word give or take blanks, no `<<` inside it.
    docs = list(_HEREDOC_PARTS.finditer(command))
    if len(docs) > 1 or command.count("<<") > len(docs) + command.count("<<<") or not all(
            _heredoc_word_ends(command, m) and _heredoc_close_exact(command, m)
            for m in docs):
        return False
    # The shell's own words: here-document bodies are judged below, as text that may be
    # run later or as program text, and so is what echo and printf print.
    no_body = _bodies_dropped(command)
    shell_text = _strip_prose(no_body)
    unquoted = _single_quoted_dropped(shell_text)
    if (unquoted is None or _REACH_SHELL.search(unquoted)
            or _MAY_SET_HOME.search(shell_text)):
        return False
    if _links_or_copies_cache(command, cwd):
        return False
    # Text that is printed or held in a here-document can be written to a file and run
    # by a later step: it may not build a shell word either.
    printed = " ".join(seg for seg in _shell_parts(no_body)[0] if _PRINT_CMD.match(seg))
    bodies = " ".join(command[body:end] for _, body, end, _ in spans)
    for text in (printed, bodies):
        if _REACH_SHELL_TEXT.search(text) or any(
                _REACH_TICK_RUNS.match(t) for t in re.findall(r"`([^`]*)`", text)):
            return False
    # ".cache" in pieces ('.c' + 'ache'), anywhere but a program fed straight to an
    # interpreter (where finding the home folder is checked instead, below).
    # (only the body: the `<<WORD` line and the rest of it are the shell's)
    code_bodies = {(m.end(1) + 1, m.end()) for m in _code_bodies(command)}
    rest = "".join(command[a:b] for a, b in _gaps(code_bodies, len(command)))
    if _REACH_TEXT.search(re.sub(r"[\"'`\\]", "", rest).lower()):
        return False
    # Any variable other than HOME, in the shell's words or in text a later step may
    # run: the shell can set one in many ways (an assignment, read, printf -v, getopts,
    # for, export, +=, a cd for $OLDPWD), and its environment is not the hook's, so its
    # value is unknown. Such a command is judged by the readings below, as before.
    if _REACH_VAR.search(rest):
        return False
    # Program text: every here-document body and printed text, or the whole command
    # when an interpreter takes its program from the command line or a file. It must not
    # be able to find the home folder (or climb from where it runs).
    bases = _tracked_bases(command, cwd)
    if not bases:  # a folder change this hook cannot follow
        return False
    for b in bases:
        if _reach_hits(os.path.realpath(b).lower(), cache, above):
            return False
    runs_code = bool(_REACH_RUNS_CODE.search(no_body))
    code = (command if runs_code else bodies + " " + printed).lower()
    if _REACH_HOME.search(code):
        return False
    if "agentavow" in code and _REACH_TEXT.search(re.sub(r"[\"'`\\]", "", code)):
        return False  # ".c" + "ache" + "/agentavow": both names in program text
    if _REACH_JOINS.search(code) and _code_may_build_a_way(code, shell_text):
        # A program that cuts or joins strings and holds the name or the home folder
        # (or reads them from the shell) could build a path to ~/.cache, or put the name
        # after a link to it planted anywhere earlier. That is ruled out only for python
        # that opens files at whole paths alone; anything else is judged as before.
        py = _python_code_bodies(command)
        other = (bodies + " " + printed).lower()
        for body in py:
            other = other.replace(body.lower(), " ", 1)
        if runs_code or (_REACH_JOINS.search(other) and _code_may_build_a_way(other,
                                                                              shell_text)):
            return False
        if not all(_py_body_paths_literal(body, bases, cache, above) for body in py):
            return False
    # A glob part that could match .cache, the folder or one of its files.
    for word in _REACH_SPLIT.split(flat):
        for part in word.split("/"):
            if not _GLOB_CHAR.search(part):
                continue
            if len(part) > _MAX_NAME:
                return False
            try:
                if any(fnmatch.fnmatchcase(t, part)
                       for t in (".cache", "cache", "agentavow") + _OWN_FILE_NAMES):
                    return False
            except re.error:
                return False
    # Shell words: a path part named agentavow counts unless the folder before it
    # exists now and is not ~/.cache (a folder that does not exist yet could be made a
    # link to it first).
    try:
        lex = shlex.shlex(_bodies_dropped(shell_text), posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        lex.commenters = ""
        shell_words = list(lex)
    except ValueError:
        return False
    paths: list[str] = []
    for w in shell_words:
        m = re.match(r"^(\w+)=(.*)$", w, re.S)
        if m:  # NAME=value: the value is a word too
            w = m.group(2)
        if w.startswith("-"):  # an option's value: --file=x, -o/x
            w = w.split("=", 1)[1] if "=" in w else re.sub(r"^-+[A-Za-z]+", "", w)
            if "/" not in w and "$" not in w and "~" not in w:
                continue
        w = w.replace("\\", "")
        if not w.strip(";&|<>()"):
            continue
        alts = _brace_expanded(w)
        if alts is None:
            return False
        for alt in alts:
            value = _reach_value(alt)
            if value is None:
                return False
            url = re.match(r"^([A-Za-z][\w+.-]*):(//.*)$", value)
            if url and url.group(1).lower() == "file":
                value = "/" + url.group(2).lstrip("/")
            elif url and not any(os.path.lexists(os.path.join(b, url.group(1) + ":"))
                                 for b in bases):
                continue  # https://... is an address, not a folder here
            paths.append(value)
            if _names_folder_that_may_be_cache(value, bases, cache, above):
                return False
    # Links: a link to ~/.cache, into it or to a folder above it, met on the way along
    # any word in the command (shell or program text), or sitting in a folder the
    # command starts from or names.
    words = dict.fromkeys(paths + [w for w in _REACH_SPLIT.split(command) if w])
    if len(words) > _REACH_MAX_WORDS:
        return False
    dirs = dict.fromkeys(os.path.realpath(b) for b in bases)
    for w in words:
        if w.startswith("-"):
            w = re.sub(r"^-+[A-Za-z]+", "", w)
        w = w.replace("\\", "")
        if "$" in w or w.startswith("~"):
            w = _reach_value(w) or ""
        if not w or len(w) > _MAX_PATH:
            continue
        deepest = None
        for p in _reach_prefixes(w):
            for full in ([p] if os.path.isabs(p) else [os.path.join(b, p) for b in bases]):
                try:
                    if os.path.islink(full):
                        if _reach_hits(os.path.realpath(full).lower(), cache, above):
                            return False
                    if deepest is None and os.path.isdir(full):
                        deepest = full
                except (OSError, ValueError):
                    return False
        if deepest is not None:
            dirs[os.path.realpath(deepest)] = None
    if len(dirs) > _REACH_MAX_DIRS:
        return False
    seen = 0
    for d in dirs:
        try:
            with os.scandir(d) as it:
                for entry in it:
                    seen += 1
                    if seen > _REACH_MAX_ENTRIES:
                        return False
                    if entry.is_symlink() and _reach_hits(
                            os.path.realpath(entry.path).lower(), cache, above):
                        return False
        except OSError:
            continue
    return True


def _may_name_own_files(command: object) -> bool:
    """The fail-safe reading: whether the command, quotes and backslashes dropped,
    mentions the name, a cache folder or a glob that could stand for either."""
    raw = re.sub(r"[\"'`\\]", "", str(command)).lower()
    return bool(re.search(r"agent|avow|cache|[*?\[]", raw))


# `$(` nested deeper than this is asked about at once: each level is read again, and a
# command nested thousands deep would push the hook toward its timeout (a timed-out
# hook does not ask).
_MAX_NESTING = 64


def _nesting_depth(command: str) -> int:
    """How deep `$(` / `(` nest inside a substitution, counted without regard to quotes
    (so it can only count more than the shell sees)."""
    depth = deepest = 0
    i, n = 0, len(command)
    while i < n:
        c = command[i]
        if c == "$" and command.startswith("$(", i):
            depth += 1
            deepest = max(deepest, depth)
            i += 2
            continue
        if depth and c == "(":
            depth += 1
            deepest = max(deepest, depth)
        elif depth and c == ")":
            depth -= 1
        i += 1
    return deepest


def _shell_names_own_files(command: str, cwd: object = None) -> bool:
    """:func:`_read_shell_command`, failing safe: a command whose `$(` nests deeper than
    _MAX_NESTING is asked about at once, and if reading the command breaks it is asked
    about whenever it mentions the name, a cache folder or a glob that could stand for
    either. A command with brace lists (`.ca{c,}he`, `agent{av,}ow`, `{a..z}`) is read
    a second time with them expanded, as the shell expands them; either reading asks."""
    try:
        if _nesting_depth(str(command)) > _MAX_NESTING:
            return True
        if _read_shell_command(command, cwd):
            return True
        expanded = _braces_expanded_text(str(command))
        if expanded is _BRACES_TOO_MANY:
            return _may_name_own_files(command)
        return expanded is not None and _read_shell_command(expanded, cwd)
    except Exception:
        return _may_name_own_files(command)


# Brace expansion: a `{a,b}` list or a `{x..y[..step]}` range (not `${...}`), innermost
# first. Past _MAX_BRACE_TEXT words, or a text this much longer than the command, the
# command is judged by the fail-safe reading instead.
_BRACE_LIST = re.compile(r"(?<!\$)\{([^{}]*)\}")
_BRACE_RANGE = re.compile(r"^(-?\d+|[A-Za-z])\.\.(-?\d+|[A-Za-z])(?:\.\.(-?\d+))?$")
# Words are found first (one linear pass), then the ones holding a `{` not after `$`.
_BRACE_WORD = re.compile(r"[^\s;&|<>()]+")
_BRACE_OPEN = re.compile(r"(?<!\$)\{")
_MAX_BRACE_TEXT = 256
_BRACES_TOO_MANY = "\x00braces\x00"


def _brace_alternatives(body: str) -> list[str] | None:
    """The words one `{...}` stands for: its comma-separated parts, or a range's
    members. None when it is neither (the shell leaves it as written)."""
    if "," in body:
        return body.split(",")
    m = _BRACE_RANGE.match(body)
    if not m:
        return None
    a, b, step = m.group(1), m.group(2), abs(int(m.group(3) or 1)) or 1
    if a.lstrip("-").isdigit() != b.lstrip("-").isdigit():
        return None
    lo, hi = (int(a), int(b)) if a.lstrip("-").isdigit() else (ord(a), ord(b))
    if abs(hi - lo) // step > _MAX_BRACE_TEXT:
        return [""] * (_MAX_BRACE_TEXT + 1)
    seq = range(lo, hi + 1, step) if lo <= hi else range(lo, hi - 1, -step)
    return [str(v) if a.lstrip("-").isdigit() else chr(v) for v in seq]


def _brace_words(word: str) -> list[str] | None:
    """``word`` with every brace list and range expanded, as the shell expands it. None
    past _MAX_BRACE_TEXT words."""
    out, todo = [], [word]
    while todo:
        w = todo.pop()
        for m in _BRACE_LIST.finditer(w):
            alts = _brace_alternatives(m.group(1))
            if alts is not None:
                todo.extend(w[:m.start()] + alt + w[m.end():] for alt in alts)
                break
        else:
            out.append(w)
        if len(out) + len(todo) > _MAX_BRACE_TEXT:
            return None
    return out


_QUOTED_BRACE = str.maketrans({"{": "\x01", "}": "\x02", ",": "\x03"})
_BRACE_BACK = str.maketrans({"\x01": "{", "\x02": "}", "\x03": ","})


_CODE_INTERPRETER = re.compile(r"(?<![\w.-])(?:python[\d.]*|node|nodejs|perl|ruby)(?![\w.-])")


def _brace_shadow(command: str, top: bool = True) -> str:
    """``command`` (same length) as brace expansion sees it: a `{`, `}` or `,` inside
    quotes or after a backslash stands for itself (turned into a placeholder), and the
    quote characters are marked \\x04 to be dropped later. A here-document body is read
    the same way on its own (it may be shell text run later), except one fed to a
    program (python, node, perl, ruby), which is left as written."""
    bodies: list[tuple[int, int, bool]] = []
    if top and "<<" in command and len(command) <= _MAX_TRACKED and _heredocs_live(command):
        for m in _HEREDOC_PARTS.finditer(command):
            line = command[command.rfind("\n", 0, m.start()) + 1:m.end(1)]
            bodies.append((m.end(1), m.end(), bool(_CODE_INTERPRETER.search(line))))
    out = list(command)
    quote, i, n = "", 0, len(command)
    while i < n:
        body = next(((e, code) for b, e, code in bodies if b <= i < e), None)
        if body is not None and not quote:
            end, code = body
            out[i:end] = (command[i:end].translate(_QUOTED_BRACE) if code
                          else _brace_shadow(command[i:end], False))
            i = end
            continue
        c = command[i]
        if quote == "'":
            if c == "'":
                quote, out[i] = "", "\x04"
            else:
                out[i] = c.translate(_QUOTED_BRACE)
        elif c == "\\" and i + 1 < n:
            out[i] = "\x04"
            out[i + 1] = command[i + 1].translate(_QUOTED_BRACE)
            i += 2
            continue
        elif quote == '"':
            if c == '"':
                quote, out[i] = "", "\x04"
            else:
                out[i] = c.translate(_QUOTED_BRACE)
        elif c in "'\"":
            quote, out[i] = c, "\x04"
        i += 1
    return "".join(out)


def _braces_expanded_text(command: str) -> str | None:
    """``command`` with each word that holds an unquoted brace list or range replaced by
    the words it expands to, quotes in that word dropped. None when nothing expands;
    _BRACES_TOO_MANY when a word expands to too many words to read."""
    if "{" not in command:
        return None
    shadow = _brace_shadow(command)
    changed = False
    out, at, size = [], 0, 0
    for m in _BRACE_WORD.finditer(shadow):
        if not _BRACE_OPEN.search(m.group(0)):
            continue
        token = m.group(0).replace("\x04", "")
        if len(token) > _MAX_PATH:
            return _BRACES_TOO_MANY
        words = _brace_words(token)
        if words is None:
            return _BRACES_TOO_MANY
        if words == [token]:
            continue
        changed = True
        out.append(command[at:m.start()])
        out.append(" ".join(w.translate(_BRACE_BACK) for w in words))
        size += len(out[-1]) + len(out[-2])
        at = m.end()
        if size > 4 * len(command) + 10_000:
            return _BRACES_TOO_MANY
    if not changed:
        return None
    out.append(command[at:])
    return "".join(out)


# Notes (0.1.74): a quoted here-document (`cat >> notes.md <<'EOF'`) whose text is only
# written to a notes file is data, not an access, so a note that mentions the cache
# path doesn't ask. Narrowly: the delimiter quoted and read exactly as the shell reads
# it, the here-document fed to `cat` or `tee` and nowhere else, every target a plain
# literal path with a notes suffix, not a dotfile, resolving (links followed) outside
# ~/.cache and the apps' config folders, and no part of the command able to read the text
# back as code or move the note first (no variable, substitution, shell, interpreter,
# runner, link, copy or move; the other parts are still judged as usual). Text
# written there can be run by a later step, so a step that runs, sources, copies or
# feeds a notes file to an interpreter is judged on that file's text
# (:func:`_runs_note_naming_own_files`).
_NOTE_SUFFIXES = (".md", ".markdown", ".txt", ".rst", ".adoc", ".org", ".csv", ".tsv",
                  ".html", ".htm")
# A notes suffix at the end of a word; the word is then walked back to its start (at
# most _MAX_PATH characters), so a long word costs linear time.
_NOTE_END = re.compile(r"\.(?:md|markdown|txt|rst|adoc|org|csv|tsv|html?)(?![\w.-])",
                       re.IGNORECASE)
_NOTE_STOP = set(" \t\n\r\"'`;&|<>()=,")
_PROTECTED_HOME_DIRS = (".cache", ".claude", ".codex", ".config", ".gemini", ".grok")
# Tools that run a file's text, or hand it to something that will.
_NOTE_RUNNERS = re.compile(
    r"(?<![\w.-])(?:eval|exec|xargs|source|make|gmake|crontab|at|batch|osascript|php|lua|"
    r"tclsh|expect|Rscript|julia|deno|bun|tsx|ts-node|swift|go|nohup|script|watch)"
    r"(?![\w.-])")
_MAX_NOTE_BYTES = 64 * 1024
_MAX_NOTES = 16
_NOTE_DEPTH = [0]


def _note_words(command: str) -> list[str] | None:
    """Every word in ``command`` that ends in a notes suffix (inside quotes too). None
    past _MAX_NOTES * 4 of them, or a word longer than _MAX_PATH: too many to read."""
    out: list[str] = []
    for m in _NOTE_END.finditer(command):
        start = m.start()
        while start > 0 and command[start - 1] not in _NOTE_STOP:
            start -= 1
            if m.start() - start > _MAX_PATH:
                return None
        if start < m.start():
            out.append(command[start:m.end()])
        if len(out) > 4 * _MAX_NOTES:
            return None
    return out


def _protected_roots() -> list[str]:
    """Real paths of the folders a note may not be written into: AgentAvow's folder,
    ~/.cache and the apps' config folders, in the account's home and in $HOME."""
    roots = [os.path.realpath(_own_dir()), os.path.realpath(_own_dir().parent)]
    for home in {str(_account_home() or pathlib.Path.home()), str(pathlib.Path.home())}:
        roots += [os.path.realpath(os.path.join(home, d)) for d in _PROTECTED_HOME_DIRS]
    return list(dict.fromkeys(roots))


def _note_target_ok(word: str, bases: list[str] | None) -> bool:
    """Whether a here-document's write target is a plain notes file outside the
    protected folders, from every folder the command can be in."""
    w = _plain_reading(_norm_path(word), False)
    if (w is None or not w.lower().endswith(_NOTE_SUFFIXES)
            or os.path.basename(w).startswith(".")):
        return False
    w = os.path.expanduser(w)
    if w.startswith("~"):
        return False
    if os.path.isabs(w):
        places = [w]
    elif bases:
        places = [os.path.join(b, w) for b in bases]
    else:
        return False
    roots = _protected_roots()
    for p in places:
        real = os.path.realpath(p)
        if len(real) > _MAX_PATH or any(
                real == r or real.startswith(r.rstrip(os.sep) + os.sep) for r in roots):
            return False
    return True


# A path-like word with a glob in it (`~/.c?che/*/key`), in a note's text.
_NOTE_BODY_GLOB = re.compile(r"[^\s]*[/~][^\s]*[*?\[]|[*?\[][^\s]*/")


def _note_body_may_name_own_files(body: str, bases: list[str] | None,
                                  cwd: object) -> bool:
    """Whether a note's text could name AgentAvow's files: the name, one of its file
    names, a .cache or XDG cache folder (also in pieces, `cach` / `ache`), a brace
    spelling of any of them, a path that resolves into ~/.cache through a link, a glob
    in a path, or a variable or substitution (run later, the shell fills it in). Such
    a body is never treated as text: the command is read as before (fail-safe)."""
    try:
        flat = re.sub(r"[\"'`\\]", "", body).lower()
        if (_REACH_CACHE.search(flat) or _REACH_TEXT.search(flat)
                or re.search(r"[$`]", body) or _NOTE_BODY_GLOB.search(body)):
            return True
        places = list(bases or []) or (
            [os.path.expanduser(cwd)] if isinstance(cwd, str) and cwd else [None])
        return any(_own_files_named(body, p) for p in places)
    except Exception:
        return True


def _note_bodies_blanked(command: str, cwd: object) -> str:
    """``command`` with the body of each here-document that is only a note (see above)
    turned into blanks (newlines and the closing line kept); unchanged when any part of
    the command doesn't fit."""
    if "<<" not in command:
        return command
    try:
        spans = _heredoc_spans(command)
        if not spans or _quoted_spaces_masked(command) is None:
            return command
        docs = list(_HEREDOC_PARTS.finditer(command))
        if len(docs) != len(spans) or command.count("<<") != len(docs) or not all(
                _heredoc_word_ends(command, m) and _heredoc_close_exact(command, m)
                for m in docs):
            return command
        parts = _parts_with_offsets(_bodies_blanked(command, spans))
        if parts is None:
            return command
        bases = _tracked_bases(command, cwd)
        blank: list[tuple[int, int]] = []
        for k, (seg, at) in enumerate(parts):
            s = seg.strip()
            if seg in _SEPARATORS or not s:
                continue
            clean = re.sub(r"[\"'\\]", "", s)
            unquoted = re.sub(r"'[^']*'|\"[^\"]*\"", "", s)
            words = _command_words(s)
            first = words[0] if words else ""
            # The rest of the command may do anything but read text back as code: no
            # variable or substitution, no shell, interpreter or runner word anywhere,
            # nothing run by its path, no group, no link, copy or move that could put
            # the note somewhere else first (its parts are judged as usual).
            if (re.search(r"[$`]", s) or re.search(r"[(){}]", unquoted)
                    or _runs_interpreter(s) or first in _SOURCE_WORDS or "/" in first
                    or _LINK_OR_COPY.search(clean) or _MAKES_LINK.search(clean)
                    or _NOTE_RUNNERS.search(clean) or any(
                        _INTERPRETER.match(w.rsplit("/", 1)[-1]) for w in clean.split())):
                return command
            for m in docs:
                if not at <= m.start() < at + len(seg):
                    continue
                quoted = bool(m.group(2)) or "\\" in m.group(1).split(m.group(3))[0]
                if not quoted or not _TEXT_HEREDOC_CMD.match(s) or _next_op(parts, k) in (
                        "|", "&"):
                    return command
                targets = _written_paths(seg)
                if not targets or not all(_note_target_ok(t, bases) for t in targets):
                    return command
                close = command.rfind("\n", m.end(1), m.end()) + 1
                if _note_body_may_name_own_files(command[m.end(1) + 1:close], bases, cwd):
                    return command  # read as before: a later step may use it as a script
                blank.append((m.end(1) + 1, close))
        if not blank:
            return command
        out = list(command)
        for a, b in blank:
            for i in range(a, b):
                if out[i] != "\n":
                    out[i] = " "
        return "".join(out)
    except Exception:
        return command


# A script's name: a script suffix, no suffix at all, or a dotfile.
_SCRIPT_NAME = re.compile(r"(?:\.(?:sh|bash|zsh|ksh|fish|py|pyw|js|mjs|cjs|ts|rb|pl|php|lua|"
                          r"command|tool|ps1|bat|cmd)|^[^.]*|^\..*)$", re.IGNORECASE)
_CODE_FLAGS = {"-c", "-e", "-E", "-m", "-r", "--eval", "--command"}


def _is_note(word: str) -> bool:
    return _norm_path(word).lower().endswith(_NOTE_SUFFIXES)


def _note_as_program(text: str, places: list[str]) -> bool:
    """Whether shell text runs a notes file as a program (`bash notes.md`, `sh <
    notes.md`, `cat notes.md | sh`, `source notes.md`, `./notes.md`), hands one to a
    program's own text (`python3 -c "...open('notes.md')..."`), or copies or writes
    one into a script's name (`cp notes.md s.sh`, `cat notes.md > run`). No legitimate
    step does that, and a later step can still rewrite the note, so whatever the file
    holds now doesn't matter."""
    segs, subs = _shell_parts(text)
    prev_reads, prev_op = False, ""
    for seg in segs + subs:
        if seg in _SEPARATORS:
            prev_op = seg
            continue
        clean = re.sub(r"[\"'\\]", "", seg)
        words = _command_words(seg)
        if not words:
            prev_reads, prev_op = False, ""
            continue
        first, has_note = words[0], bool(_NOTE_END.search(clean))
        name = first.rsplit("/", 1)[-1]
        if _is_note(first):
            return True
        if _INTERPRETER.match(name) or first in _SOURCE_WORDS:
            args = words[1:]
            if has_note and any(a in _CODE_FLAGS for a in args):
                return True
            prog = next((a for a in args if not a.startswith("-")), None)
            if (prog is not None and _is_note(prog)) or any(
                    _is_note(f) for f in _STDIN_FROM.findall(clean)):
                return True
            if prev_op == "|" and prev_reads:
                return True
        if name in _COPY_TOOLS:
            srcs, dst = _copy_args(words)
            if dst and any(_is_note(s) for s in srcs):
                d = _norm_path(dst)
                into_dir = d.endswith("/") or any(
                    os.path.isdir(os.path.join(p, os.path.expanduser(d))) for p in places
                ) or os.path.isdir(os.path.expanduser(d))
                if not into_dir and not _is_note(d) and _SCRIPT_NAME.search(
                        d.rstrip("/").rsplit("/", 1)[-1]):
                    return True
        if has_note:
            for t in _WRITE_TARGET.findall(seg):
                t = _norm_path(t)
                if (t and not t.startswith(("&", "/dev/")) and not _is_note(t)
                        and _SCRIPT_NAME.search(t.rsplit("/", 1)[-1])):
                    return True
        prev_reads, prev_op = has_note, ""
    return False


# Tools that only show, search, list or send a file's text: a notes file given to one of
# them is not read as a script or a configuration.
_NOTE_VIEWERS = {"cat", "head", "tail", "less", "more", "grep", "egrep", "fgrep", "rg",
                 "wc", "sort", "uniq", "diff", "cmp", "ls", "stat", "file", "md5",
                 "md5sum", "shasum", "sha256sum", "git", "gh", "open", "code", "echo",
                 "printf", "touch", "mkdir", "rm", "cut"}
# Tools that read a file given to them as commands or settings, whatever the option.
_NOTE_READERS = {"sqlite3", "sqlite", "ed", "ex", "vim", "vi", "nvim", "view", "patch",
                 "jq", "gpg", "gpg2", "gdb", "lldb", "R", "psql", "mysql", "bc", "dc",
                 "m4", "curl", "wget", "ssh", "scp", "sftp", "sed", "gsed"}


# A sed script that only prints, deletes or quits at line-number addresses (`1,50p`,
# `5q`, `1p;3p`, `=`): nothing in it runs, reads or writes a file.
_SED_PRINT_CMD = r"(?:\d+(?:,\d+)?)?[pdq=]"
_SED_PRINT_SCRIPT = re.compile(rf"^{_SED_PRINT_CMD}(?:;{_SED_PRINT_CMD})*$")
# Options that change nothing but how sed reads and prints (no -i, -f, -z, --file ...).
_SED_PRINT_FLAGS = {"-n", "-E", "-r", "-u", "-s", "-nE", "-En", "-nr", "-rn", "--quiet",
                    "--silent", "--posix", "--regexp-extended", "--unbuffered",
                    "--separate"}


def _sed_only_prints(seg: str) -> bool:
    """Whether one simple command is a sed that only prints lines of its files by line
    number (`sed -n 1,50p notes.md`): its notes file is then data, not a script. Any
    other option, a variable, a substitution or a script with anything else in it is
    not (sed's `e`, `w`, `r`, `s///e` and `-f` stay read as before)."""
    if re.search(r"[$`]", seg):
        return False
    words = _command_words(seg)
    if not words or words[0].rsplit("/", 1)[-1] not in ("sed", "gsed"):
        return False
    script, i, args = False, 0, words[1:]
    while i < len(args):
        a = args[i]
        if a == "-e":
            if i + 1 >= len(args) or not _SED_PRINT_SCRIPT.match(args[i + 1]):
                return False
            script, i = True, i + 2
            continue
        if a.startswith("-"):
            if a not in _SED_PRINT_FLAGS:
                return False
        elif not script:
            if not _SED_PRINT_SCRIPT.match(a):
                return False
            script = True
        i += 1
    return script


def _note_fed_as_config(seg: str) -> bool:
    """Whether one simple command hands a notes file to a program that may read it as
    commands or settings: on standard input (`ed x < n.txt`), as an option's value
    (`sed -f n.md`, `curl -K n.txt`, `--config=n.txt`, `vim -S n.md`), or anywhere in a
    tool that reads such files (`sqlite3 db '.read n.txt'`). Viewers never count, nor
    a sed that only prints lines by number (`sed -n 1,50p n.md`)."""
    words = _command_words(seg)
    if not words:
        return False
    name = words[0].rsplit("/", 1)[-1]
    if name in _NOTE_VIEWERS or _sed_only_prints(seg):
        return False
    clean = re.sub(r"[\"'\\]", "", seg)
    if any(_is_note(f) for f in _STDIN_FROM.findall(clean)):
        return True
    if name in _NOTE_READERS and _NOTE_END.search(clean):
        return True
    for i, w in enumerate(words[1:], 1):
        if w.startswith("-") and "=" in w and _is_note(w.split("=", 1)[1]):
            return True
        if _is_note(w) and words[i - 1].startswith("-"):
            return True
    return False


def _runs_note_naming_own_files(command: str, cwd: object) -> bool:
    """Whether the command runs, sources, copies, links or feeds to an interpreter a
    notes file (or writes what it reads from one into another kind of file), and that
    file's text, read as a command, would be asked about. A note written by an earlier
    step is then a script."""
    if _NOTE_DEPTH[0] or not _NOTE_END.search(command):
        return False
    text = _bodies_dropped(command)
    segs, subs = _shell_parts(text)
    uses = bool(_HEREDOC_PARTS.search(command)) and any(
        _heredoc_feeds_interpreter(command, m) for m in _HEREDOC_PARTS.finditer(command))
    for seg in segs + subs:
        if uses:
            break
        if seg in _SEPARATORS or not seg.strip():
            continue
        words = _command_words(seg)
        first = words[0] if words else ""
        uses = bool(
            _runs_interpreter(seg) or first in _SOURCE_WORDS or "/" in first
            or first.lower().endswith(_NOTE_SUFFIXES) or _NOTE_RUNNERS.search(seg)
            or first in ("awk", "gawk", "mawk", "nawk")
            or (first in ("sed", "gsed") and re.search(r"[/;\s{}'\"][ewW](?:[\s;}'\"]|$)",
                                                       seg))
            or _LINK_OR_COPY.search(seg) or _note_fed_as_config(seg)
            or any(not _norm_path(t).startswith(("&", "/dev/"))
                   and not _norm_path(t).lower().endswith(_NOTE_SUFFIXES)
                   for t in _WRITE_TARGET.findall(seg)))
    if not uses:
        return False
    places = _tracked_bases(command, cwd) or (
        [os.path.expanduser(cwd)] if isinstance(cwd, str) and cwd else [])
    if _note_as_program(text, places):
        return True  # whatever the file holds now: it may be written again first
    seen = 0
    words = _note_words(command)
    if words is None:  # too many, or too long, to read: asked
        return True
    for word in dict.fromkeys(words):
        w = os.path.expanduser(_TMPDIR_WORD.sub("/tmp", word))
        if len(w) > _MAX_PATH:
            continue
        for p in ([w] if os.path.isabs(w) else [os.path.join(b, w) for b in places]):
            try:
                if not os.path.isfile(p):
                    continue
                seen += 1
                if seen > _MAX_NOTES:
                    return True
                with open(p, "rb") as f:
                    data = f.read(_MAX_NOTE_BYTES + 1)
            except OSError:
                continue
            note = data.decode("utf-8", "replace")
            if len(data) > _MAX_NOTE_BYTES:
                if re.search(r"agent|avow|cache", re.sub(r"[\"'`\\]", "", note).lower()):
                    return True
                continue
            _NOTE_DEPTH[0] += 1
            try:  # run from where the command is, or from the note's own folder
                for at in dict.fromkeys(places[:1] + [os.path.dirname(p)]):
                    if _shell_names_own_files(note, at):
                        return True
            finally:
                _NOTE_DEPTH[0] -= 1
    return False


# `find` names files by pattern, not by path: `find ~ -name agentavow -delete` never
# spells the folder. A find counts when it can walk into AgentAvow's folder (a start at
# it, inside it or above it, one this hook can't resolve, or -L), acts on what it finds
# (-delete, -exec and the like, output piped on, used by a substitution or written to a
# file), and its name tests can all match the folder, ~/.cache or a file in the folder.
_FIND_ACTS = re.compile(r"^-(?:delete|exec|execdir|ok|okdir|fprint\w*|fls)$")
_FIND_TESTS = {"-name": ("name", False), "-iname": ("name", True),
               "-path": ("path", False), "-ipath": ("path", True),
               "-wholename": ("path", False), "-iwholename": ("path", True),
               "-regex": ("regex", False), "-iregex": ("regex", True)}
_FIND_EITHER = {"!", "-not", "-o", "-or", ","}
_FIND_LEAD = {"-H", "-L", "-P", "-E", "-X", "-d", "-s", "-x"}
_FIND_LEAD_WORDS = {"sudo", "doas", "env", "command", "builtin", "exec", "nohup", "time",
                    "nice", "timeout", "stdbuf", "xargs"}
_MAX_FIND_CANDIDATES = 256
_FIND_UNREAD = "\x00find"


def _find_commands(command: str) -> list[tuple[str, bool]]:
    """Each simple command in ``command`` and in its substitutions and here-document
    bodies, with whether its output is used (piped on, or inside a substitution)."""
    out: list[tuple[str, bool]] = []
    texts = [(_bodies_dropped(command), False)]
    if _heredocs_live(command):
        texts += [(m.group(0)[len(m.group(1)):], False)
                  for m in _HEREDOC_PARTS.finditer(command)]
    seen = 0
    while texts:
        text, used = texts.pop()
        seen += 1
        if seen > _MAX_PARTS:
            out.append((_FIND_UNREAD, True))  # too many to read: asked
            break
        segs, subs = _shell_parts(text)
        for k, seg in enumerate(segs):
            if seg in _SEPARATORS:
                continue
            nxt = next((s for s in segs[k + 1:] if s.strip()), "")
            out.append((seg, used or nxt == "|"))
        texts += [(sub, True) for sub in subs]
    return out


def _find_regex_matches(pattern: str, path: str, icase: bool) -> bool:
    """A find -regex test on one path, read both as written and with emacs-style
    `\\(`, `\\|`, `\\{` swapped for their plain forms. A pattern Python can't read
    counts as a match."""
    # A pattern that could backtrack for long (a repeated group, many repeats) is never
    # run: it counts as a match, so a slow pattern can't run the hook out of time.
    if (len(pattern) > 200 or re.search(r"\\?\)\s*[*+?{]", pattern)
            or len(re.findall(r"[*+?]|\{\d*,?\d*\}", pattern)) > 3):
        return True
    swapped = re.sub(r"\\([(){}|])|([(){}|])",
                     lambda m: m.group(1) or "\\" + m.group(2), pattern)
    for p in (pattern, swapped):
        try:
            if re.fullmatch(p, path, re.IGNORECASE if icase else 0):
                return True
        except re.error:
            return True
    return False


def _find_reaches_own_files(command: str, cwd: object) -> bool:
    """Whether a `find` in the command can act on AgentAvow's folder or its files (see
    above). Unknown: True."""
    if not re.search(r"(?<![\w.-])g?find(?![\w.-])", command):
        return False
    own = _own_dir()
    own_real = os.path.realpath(own)
    cache_real = os.path.realpath(own.parent)
    files = list(_OWN_FILE_NAMES)
    try:
        files += sorted(os.listdir(own_real))[:_MAX_FIND_CANDIDATES]
    except OSError:
        pass
    targets = [cache_real, own_real] + [os.path.join(own_real, f) for f in files]
    bases = None
    for seg, used in _find_commands(command):
        if seg == _FIND_UNREAD:
            return True
        if "find" not in seg:
            continue
        try:
            words = shlex.split(seg.strip().lstrip("({").rstrip(")}"))
        except ValueError:
            return True
        while words and (re.match(r"^\w+=", words[0]) or words[0] in _FIND_LEAD_WORDS
                         or (words[0].startswith("-") and len(words) > 1)):
            words = words[1:]
        if not words or words[0].rsplit("/", 1)[-1] not in ("find", "gfind"):
            continue
        acts = used or any(_FIND_ACTS.match(w) for w in words) or any(
            not _norm_path(t).startswith(("&", "/dev/")) for t in _WRITE_TARGET.findall(seg))
        if not acts:
            continue
        k, follow, starts = 1, False, []
        while k < len(words) and (words[k] in _FIND_LEAD or re.match(r"^-O\d*$", words[k])
                                  or words[k] in ("-D", "-f")):
            if words[k] == "-L":
                follow = True
            if words[k] in ("-D", "-f") and k + 1 < len(words):
                if words[k] == "-f":
                    starts.append(words[k + 1])
                k += 1
            k += 1
        while k < len(words) and not words[k].startswith("-") and words[k] not in "(!)":
            starts.append(words[k])
            k += 1
        expr = words[k:]
        follow = follow or "-follow" in expr
        reach: list[tuple[str, str] | None] = []  # (start as written, its real path)
        for s in starts or ["."]:
            if follow or re.search(r"[$`*?\[]", s):
                reach.append(None)
                continue
            p = os.path.expanduser(s)
            places = [p] if os.path.isabs(p) else None
            if places is None:
                if bases is None:
                    bases = _tracked_bases(command, cwd) or []
                if not bases:
                    reach.append(None)
                    continue
                places = [os.path.join(b, p) for b in bases]
            for place in places:
                real = os.path.realpath(place)
                if (real == own_real or own_real.startswith(real.rstrip(os.sep) + os.sep)
                        or real.startswith(own_real + os.sep)):
                    reach.append((p.rstrip("/") or "/", real))
        if not reach:
            continue
        if any(w in _FIND_EITHER for w in expr):
            return True
        tests = [(_FIND_TESTS[w][0], _FIND_TESTS[w][1], expr[i + 1])
                 for i, w in enumerate(expr) if w in _FIND_TESTS and i + 1 < len(expr)]
        if not tests:
            return True
        if None in reach and any(kind != "name" for kind, _, _ in tests):
            return True
        for target in targets:
            spelled = [target]
            for r in reach:
                if r is None:
                    continue
                start, real = r
                if target == real:
                    spelled.append(start)
                elif target.startswith(real.rstrip(os.sep) + os.sep):
                    rel = os.path.relpath(target, real)
                    spelled.append(("" if start == "/" else start) + "/" + rel)
            ok = True
            for kind, icase, value in tests:
                if kind == "name":
                    name = os.path.basename(target)
                    hit = fnmatch.fnmatchcase(name.lower() if icase else name,
                                              value.lower() if icase else value)
                elif kind == "path":
                    hit = any(fnmatch.fnmatchcase(p.lower() if icase else p,
                                                  value.lower() if icase else value)
                              for p in spelled)
                else:
                    hit = any(_find_regex_matches(value, p, icase) for p in spelled)
                if not hit:
                    ok = False
                    break
            if ok:
                return True
    return False


def _read_shell_command(command: str, cwd: object = None) -> bool:
    """Whether a shell command names AgentAvow's cache folder as a path or one of its
    files by name, in any of the spellings a person or a script would use: ~ / $HOME /
    ${HOME} / expanduser / XDG_CACHE_HOME, quotes or backslashes inside a word, `cd`
    into the folder, a glob over ~/.cache. Our own repo and package names
    (AgentAvow/AgentAvow, agentavow-trust, agentavow_precheck) do not count, and
    neither does a folder named AgentAvow anywhere but the cache folder: the test is
    where a folder sits (its parent, or the working directory for a relative `cd`),
    never what a checkout or worktree is called."""
    command = _note_bodies_blanked(command, cwd)
    raw = re.sub(r"[\"'`\\]", "", command)
    if _NAMED_FILE.search(raw.lower()):
        return True
    if _find_reaches_own_files(command, cwd) or _runs_note_naming_own_files(command, cwd):
        return True
    try:
        if _out_of_reach(command, cwd):  # no way to ~/.cache: the name alone never asks
            return False
    except Exception:
        pass  # not proven out of reach: read on as before
    if _code_moves_then_names(command, cwd) or _code_name_can_be_cut(command, cwd):
        return True
    command = _code_names_masked(command)
    raw = re.sub(r"[\"'`\\]", "", command)
    if _too_big_to_read(command):  # the name in a command too long to read in time
        return True
    if _cwd_place(cwd) == "" and isinstance(cwd, str) and cwd:
        command = _prose_names_hidden(command, cwd)
        raw = re.sub(r"[\"'`\\]", "", command)
    s = raw.lower()
    if _NAMED_FILE.search(s):
        return True
    place = _cwd_place(cwd)
    if place == "own":  # every relative path, and the implied one (tar -x, `> f`), is ours
        return True
    if place == "cache" and _relative_word_reaches_own_dir(command):
        return True
    if _links_or_copies_cache(command, cwd):
        return True
    plain_cd = _plain_single_cd(command)
    known: list = []

    def bases() -> list[str] | None:
        if not known:
            known.append(_tracked_bases(command, cwd))
        return known[0]
    # Text written to a file is read again when the file runs, with its quotes as code:
    # then a quoted word is not judged as one folder name (the 0.1.64 reading).
    t = _other_agentavow_dirs(_REPO_SLUG_ANY_CASE.sub("", raw), cwd,
                              _masked_without_slugs(command), plain_cd,
                              None if _text_goes_to_file(command) else bases,
                              _code_spans(command)).lower()
    if _PATH_PART.search(t):  # .../agentavow as a folder, however the rest is spelled
        return True
    if _relative_name_is_a_link_in(raw, command, bases, cwd):
        return True
    if _bare_name_after_cd_into_cache(command, cwd):
        return True
    if _CACHE_DIR.search(s):
        if _GLOB_AFTER_CACHE.search(s) or _ALLOW_IN_CACHE_PATH.search(s):
            return True
        if _glob_matches_own_file(s):
            return True
        if (_STANDALONE.search(t) and _CD_INTO_CACHE.search(s)) or _name_as_piece(command, t):
            return True
    if _name_as_piece(command, t) and re.search(r"\b(?:allow|scanned)", s):
        return True  # 'agentavow/'+'scanned'+'.json': a relative path built in code
    if bool(_CD_INTO.search(t)) and not _cd_cannot_reach_own_dir(s, cwd):
        return True
    # Fallback under the narrower checks: a .cache path and the bare name AgentAvow in
    # one command ask (`tar -C ~/.cache ... agentavow`, `~/.cache/{agentavow,pip}`,
    # `find ~/.cache -name agentavow`), unless the name is only prose: a here-document
    # body, or what echo / printf print.
    if _CACHE_DIR.search(s):
        stripped = _strip_prose(command)
        prose_free = re.sub(r"[\"'`\\]", "", stripped)
        u = _other_agentavow_dirs(_REPO_SLUG_ANY_CASE.sub("", prose_free), cwd,
                                  _masked_without_slugs(stripped), plain_cd, bases).lower()
        if _STANDALONE.search(u):
            return True
    return False


_PRINT_CMD = re.compile(r"^\s*(?:builtin\s+|command\s+)?(?:echo|printf)\b")
# An output redirect and its target: `>`, `>>`, `>|`, `>&`, `&>`, `&>>`, `<>`, with an fd
# number before it or not. (`2>&1` gives the target `1`; keeping it is harmless.)
_REDIRECT_TARGET = re.compile(r"(?:&|\d*)(?:<>|>>?)[|&]?\s*(\S+)")


# A here-document in parts: the `<<WORD` and the rest of its line, then the body. It
# ends at a line that is the word alone, as the shell reads it (tabs before it only
# after `<<-`; that is checked where it matters, see _heredoc_close_exact).
_HEREDOC_PARTS = re.compile(
    r"(<<-?[ \t]*\\?(['\"]?)(\w+)\2[^\n]*)\n(?:.*?\n)??\t*\3(?=\n|$)", re.S)
# Shells and interpreters: a here-document fed to one is a script, not text.
_INTERPRETER = re.compile(r"^(?:sh|bash|zsh|dash|ksh|mksh|fish|python[\d.]*|node|nodejs|"
                          r"perl|ruby)$")
_PREFIX_WORDS = {"sudo", "exec", "command", "builtin", "nohup", "time", "env", "xargs"}


def _runs_interpreter(cmd: str) -> bool:
    """Whether one simple command runs a shell or interpreter (`bash -s`, `env python3`,
    `/bin/sh`, `FOO=1 sudo zsh`)."""
    for word in re.sub(r"[\"'\\]", "", cmd).replace("(", " ").replace("{", " ").split():
        if word.startswith("-") or re.match(r"^\w+=", word):
            continue
        name = word.rsplit("/", 1)[-1]
        if name in _PREFIX_WORDS:
            continue
        return bool(_INTERPRETER.match(name))
    return False


def _heredoc_feeds_interpreter(command: str, m: re.Match) -> bool:
    """Whether the pipeline that holds this here-document runs a shell or interpreter:
    `bash <<EOF`, `python3 - <<'EOF'`, `cat <<EOF | sh`."""
    start = command.rfind("\n", 0, m.start()) + 1
    line = command[start:m.end(1)]
    at = m.start() - start
    pos = 0
    for part in re.split(r"(;|&&|\|\||(?<![|<>])&(?![&>]))", line):
        if pos <= at <= pos + len(part):
            return any(_runs_interpreter(c) for c in part.split("|"))
        pos += len(part)
    return False


_WRITE_TARGET = re.compile(r"(?<![<>])\d*>>?\|?[ \t]*([^\s<>|;&()]+)")
_SOURCE_WORDS = {"source", "."}


def _norm_path(word: str) -> str:
    """A path word compared loosely: quotes and backslashes gone, leading `./` dropped,
    and a `)` that closes a subshell (`(... > s.sh)`) dropped."""
    word = _unclosed_dropped(re.sub(r"[\"'\\]", "", word))
    while word.startswith("./"):
        word = word[2:]
    return word


def _written_paths(part: str) -> set[str]:
    """The files one pipeline writes: its `>` / `>>` redirect targets (not `>&2` or
    /dev/...), and the file arguments of a `tee` in it."""
    out = set()
    for m in _WRITE_TARGET.finditer(part):
        target = _norm_path(m.group(1))
        if target and not target.startswith(("&", "/dev/")):
            out.add(target)
    for cmd in part.split("|"):
        words = [w for w in re.sub(r"[\"'\\]", "", cmd).split()
                 if not re.match(r"^\w+=", w)]
        while words and words[0] in _PREFIX_WORDS:
            words = words[1:]
        if words and words[0].rsplit("/", 1)[-1] == "tee":
            out.update(_norm_path(w) for w in words[1:]
                       if not w.startswith("-") and "<" not in w and ">" not in w)
    return {p for p in out if p}


# One file named two ways in one command: `$TMPDIR/f` is `/tmp/f` when the command sets
# TMPDIR to /tmp, or sets nothing and TMPDIR is unset (or /tmp) here; a relative name
# after `cd <literal>` is that folder's file.
_TMPDIR_WORD = re.compile(r"^\$(?:TMPDIR\b|\{TMPDIR\})")
_TMPDIR_SET = re.compile(r"(?:^|[\s;&|(])(?:export[ \t]+)?TMPDIR=(\S*)")
# A stdin redirect from a file (`< f`, `0<f`), not `<<`, `<<<`, `<(` or `<&`.
_STDIN_FROM = re.compile(r"(?<![<\d])\d?<(?![<(&>])[ \t]*([^\s<>|;&()]+)")
_SEPARATORS = {";", "&&", "||", "|", "&", "\n"}


def _tmpdir_is_tmp(command: str) -> bool:
    """Whether `$TMPDIR` in this command means /tmp."""
    sets = [_norm_path(v).rstrip("/") for v in _TMPDIR_SET.findall(command)]
    if sets:
        return all(v == "/tmp" for v in sets)
    env = os.environ.get("TMPDIR", "")
    return not env or env.rstrip("/") == "/tmp"


def _where(word: str, cwd: str | None, tmp: bool) -> str:
    """A path word as one spelling: `$TMPDIR` as /tmp (when it is), a relative name joined
    to the folder of a preceding `cd`, `//` and `/./` folded."""
    w = _norm_path(word)
    if tmp:
        w = _TMPDIR_WORD.sub("/tmp", w)
    if cwd and w and not w.startswith(("/", "~", "$")):
        w = cwd.rstrip("/") + "/" + w
    w = re.sub(r"/(?:\./)+", "/", w)
    return _fold_dots(re.sub(r"/{2,}", "/", w))


def _fold_dots(w: str) -> str:
    """`a/b/../c` as `a/c`, and `/..` as `/`. A `..` that steps out of what the word
    names (a leading `..`, or one after `~` or `$VAR`) stays as it is.

    Known limit: `..` is folded as text, not through symlinks. When `b` is a symlink,
    the shell's `a/b/../c` may be another file than `a/c`. That is rare in a written-
    then-run command, so this check accepts the gap."""
    if ".." not in w.split("/"):
        return w
    out: list[str] = []
    for part in w.split("/"):
        if part == "..":
            if out and out[-1] not in ("", "..", "~") and not out[-1].startswith("$"):
                out.pop()
                continue
            if out == [""]:
                continue  # `/..` is `/`
        out.append(part)
    folded = "/".join(out)
    return folded or ("/" if w.startswith("/") else ".")


def _cwd_after(seg: str, cwd: str | None) -> str | None:
    """The folder after one simple command: a `cd` / `pushd` to a literal path moves it;
    a `cd` this check can't follow (`cd "$D"`, `cd -`) makes it unknown (None)."""
    words = re.sub(r"[\"'\\]", "", seg).split()
    if not words or words[0] not in ("cd", "pushd"):
        return cwd
    if "-" in words[1:]:
        return None
    args = [w for w in words[1:] if not w.startswith("-")]
    if not args:
        return "~" if words[0] == "cd" else cwd
    if re.search(r"[$`*?\[]", args[0]):
        return None
    return _where(args[0], cwd, False)


def _cwd_step(seg: str, cwd: str | None, stack: list) -> str | None:
    """`_cwd_after` with subshells: a `cd` inside `( ... )` moves the folder only until
    the `)`. `stack` holds the folder at each open `(` and is updated in place.

    The `(` / `)` counting assumes a `$( ... )` never spans segments. A `$(` in one
    segment and its `)` after a later `&&` would pop the stack early. That is safe today
    only because `_shell_parts` keeps each `$( ... )` whole, inside one segment. Keep it
    that way, or count `$(` here, if `_shell_parts` changes."""
    s = seg.strip()
    while s.startswith("(") and not s.startswith("(("):
        stack.append(cwd)
        s = s[1:].lstrip()
    closes = max(0, s.count(")") - s.count("("))
    if closes:
        s = s.rstrip()
        k = 0
        while k < closes and s.endswith(")"):
            s, k = s[:-1].rstrip(), k + 1
        closes = k
    cwd = _cwd_after(s, cwd)
    for _ in range(closes):
        if stack:
            cwd = stack.pop()
    return cwd


def _cwd_of(text: str) -> str | None:
    """The folder that the `cd`s in this shell text end in (None: where it started)."""
    segs, _ = _shell_parts(text)
    cwd, stack = None, []
    for seg in segs:
        cwd = _cwd_step(seg, cwd, stack)
    return cwd


def _same_file(written: set[str], run: set[str]) -> bool:
    """Whether a written path and a run path can be one file. A relative name seen where
    the command started (no `cd` yet) matches any path that ends in it."""
    if written & run:
        return True
    for a in written:
        for b in run:
            if (not a.startswith(("/", "~", "$")) and b.endswith("/" + a)) or (
                    not b.startswith(("/", "~", "$")) and a.endswith("/" + b)):
                return True
    return False


def _unclosed_dropped(word: str) -> str:
    """A word without the `)` that ends a subshell (`sh s.sh)` runs `s.sh`)."""
    while word.endswith(")") and word.count(")") > word.count("("):
        word = word[:-1]
    return word


def _command_words(seg: str) -> list[str]:
    """One simple command's words: quotes, stdin redirects, `VAR=x` and leading
    `sudo` / `env` / `exec [-a NAME]` and the like gone."""
    clean = _STDIN_FROM.sub(" ", re.sub(r"[\"'\\]", "", seg))
    words = re.sub(r"(?<!\$)[({]", " ", clean).split()
    words = [_unclosed_dropped(w) for w in words if not re.match(r"^\w+=", w)]
    words = [w for w in words if w]
    while words and (words[0] in _PREFIX_WORDS or words[0].startswith("-")):
        if words[0] == "exec" and len(words) > 2 and words[1] == "-a":
            words = words[3:]
            continue
        if words[0] == "xargs":
            at = next((i for i, w in enumerate(words[1:], 1)
                       if _INTERPRETER.match(w.rsplit("/", 1)[-1])), None)
            if at is not None:
                return words[at:]
        words = words[1:]
    return words


def _paths_run(text: str, tmp: bool | None = None) -> set[str]:
    """The files a command runs: what a shell, an interpreter, `source` or `.` is given
    (`sh f`, `env X=1 python3 f`, `sh < f`, `echo f | xargs sh`), and a file run by its
    path (`./f`, `exec f`). Each as one spelling (see `_where`)."""
    tmp = _tmpdir_is_tmp(text) if tmp is None else tmp
    segs, _ = _shell_parts(text)
    out = set()
    cwd, prev, prev_op, stack = None, "", "", []
    for seg in segs:
        if seg in _SEPARATORS:
            prev_op = seg
            continue
        words = _command_words(seg)
        if words:
            name = words[0].rsplit("/", 1)[-1]
            if _INTERPRETER.match(name) or words[0] in _SOURCE_WORDS:
                args = [w for w in words[1:] if not w.startswith("-")]
                args += [m.group(1) for m in _STDIN_FROM.finditer(
                    re.sub(r"[\"'\\]", "", seg))]
                if prev_op == "|" and re.search(r"\bxargs\b", seg):
                    args += [w for w in _command_words(prev)[1:] if not w.startswith("-")]
                out.update(_where(w, cwd, tmp) for w in args)
            else:
                out.add(_where(words[0], cwd, tmp))
        cwd = _cwd_step(seg, cwd, stack)
        prev, prev_op = seg, ""
    return {p for p in out if p}


_COPY_TOOLS = ("cp", "mv", "install", "ln")
# Options of those tools that take the next word as their value.
_COPY_VALUE_OPTS = {"-m", "-o", "-g", "-S", "--mode", "--owner", "--group", "--suffix"}
_COPY_VALUE_LETTERS = set("mogS")


def _copy_args(words: list[str]) -> tuple[list[str], str | None]:
    """The source words and the destination of one cp / mv / install / ln, with
    `-t DIR` / `--target-directory=DIR` and option values (`install -m 755`) handled."""
    args, dst, skip = [], None, False
    it = iter(words[1:])
    for w in it:
        if skip:
            skip = False
            continue
        if w in ("-t", "--target-directory"):
            dst = next(it, None)
            dst = dst + "/" if dst else None
        elif w.startswith("--target-directory="):
            dst = w.split("=", 1)[1] + "/"
        elif w in _COPY_VALUE_OPTS:
            skip = True
        elif re.match(r"^-[A-Za-z]", w):
            # A short-flag cluster (`-vt DIR`, `-Dm 755`, `-t/opt`), read as getopt reads
            # it: the first letter that takes a value takes the rest of the word, or the
            # next word when nothing follows it. `t` is the target folder.
            for i, ch in enumerate(w[1:], 1):
                if ch == "t" or ch in _COPY_VALUE_LETTERS:
                    val = w[i + 1:] or next(it, None)
                    if ch == "t":
                        dst = val + "/" if val else None
                    break
        elif not w.startswith("-"):
            args.append(w)
    if dst is None:
        if len(args) < 2:
            return [], None
        dst = args.pop()
    return args, dst


# More copy commands than this in one command is not a real install step. The written
# file is then treated as run (it gets checked), never let through unfollowed.
_MAX_COPY_EDGES = 256


def _tails(path: str) -> list[str]:
    """Every part of a path after one of its `/` (`/tmp/a/b` gives `tmp/a/b`, `a/b`,
    `b`): the relative names that can stand for it where the command started."""
    return [path[i + 1:] for i, c in enumerate(path) if c == "/" and path[i + 1:]]


def _copied_to(text: str, written: set[str], tmp: bool) -> set[str] | None:
    """Where `cp`, `mv`, `install` or `ln` in the command put a written file, through any
    number of hops in any order (`cp f g && ln -s g h` gives g and h): `cp f g` gives g,
    `cp f dir/` gives dir/ and dir/f. None when the command has more copies than a real
    install step would (`_MAX_COPY_EDGES`): the caller then treats the file as run.

    One pass collects every copy as an edge (source -> destinations, each resolved
    against the `cd` in force); a worklist then follows the edges from the written files,
    each edge once. Matching uses the same rule as `_same_file` (a relative name matches
    any path that ends in it) through dictionary lookups, so the cost stays linear in the
    number of copies whatever order they are written in."""
    segs, _ = _shell_parts(text)
    edges: list[tuple[str, set[str]]] = []
    cwd, stack = None, []
    for seg in segs:
        words = _command_words(seg) if seg not in _SEPARATORS else []
        if words and words[0].rsplit("/", 1)[-1] in _COPY_TOOLS:
            srcs, dst_word = _copy_args(words)
            if dst_word:
                dst = _where(dst_word, cwd, tmp)
                for src in srcs:
                    edges.append((_where(src, cwd, tmp), {
                        dst, dst.rstrip("/") + "/" + _norm_path(src).rsplit("/", 1)[-1]}))
                    if len(edges) > _MAX_COPY_EDGES:
                        return None
        cwd = _cwd_step(seg, cwd, stack)
    if not edges:
        return set()
    exact: dict[str, list[int]] = {}   # absolute-or-relative source path -> edges
    rel: dict[str, list[int]] = {}     # relative source -> edges (matches paths ending in it)
    tails: dict[str, list[int]] = {}   # every tail of a source -> edges (a relative known
    for i, (src, _) in enumerate(edges):   # path matches sources ending in it)
        exact.setdefault(src, []).append(i)
        if not src.startswith(("/", "~", "$")):
            rel.setdefault(src, []).append(i)
        for t in _tails(src):
            tails.setdefault(t, []).append(i)
    used: set[int] = set()
    known, out = set(written), set()
    work = list(written)
    while work:
        path = work.pop()
        hits = list(exact.get(path, ()))
        for t in _tails(path):
            hits += rel.get(t, ())
        if not path.startswith(("/", "~", "$")):
            hits += tails.get(path, ())
        for i in hits:
            if i in used:
                continue
            used.add(i)
            for dst in edges[i][1]:
                out.add(dst)
                if dst not in known:
                    known.add(dst)
                    work.append(dst)
    return out


def _runs_written(written: set[str], command: str) -> bool:
    """Whether the command runs one of these written files (each already in `_where`
    form), directly or after `cp` / `mv` / `install` / `ln` hops."""
    if not written:
        return False
    text = _bodies_dropped(command)
    tmp = _tmpdir_is_tmp(text)
    copied = _copied_to(text, written, tmp)
    if copied is None:  # padded with more copies than an install step has: check it
        return True
    return _same_file(written | copied, _paths_run(text, tmp))


def _bodies_dropped(command: str) -> str:
    """The command with every here-document body removed (the `<<WORD` lines stay). When
    a `<<` is not one the shell reads as the operator, nothing is removed."""
    if not _heredocs_live(command):
        return command
    return _HEREDOC_PARTS.sub(lambda m: m.group(1) + " ", command)


def _heredoc_written_then_run(command: str, m: re.Match) -> bool:
    """Whether the pipeline that holds this here-document writes a file (`cat > f`,
    `cat <<EOF >> f`, `tee f`) that another part of the same command runs (`sh f`,
    `source f`, `./f`, `sh < f`, `xargs sh`, after `cp f g` / `mv f g`, or by another
    spelling of the path): the body is then a script, not text."""
    start = command.rfind("\n", 0, m.start()) + 1
    line = command[start:m.end(1)]
    at = m.start() - start
    pos = 0
    for part in re.split(r"(;|&&|\|\||(?<![|<>])&(?![&>]))", line):
        if pos <= at <= pos + len(part):
            cwd = _cwd_of(_bodies_dropped(command[:start + pos]))
            tmp = _tmpdir_is_tmp(_bodies_dropped(command))
            return _runs_written({_where(p, cwd, tmp) for p in _written_paths(part)},
                                 command)
        pos += len(part)
    return False


def _drop_text_heredocs(command: str) -> str:
    """The command without the bodies of here-documents that are only text (fed to `cat`,
    `tee` and the like). A body fed to a shell or an interpreter, or written to a file
    that the same command then runs, is a script and stays; the `<<WORD` line, with its
    redirects and pipes, always stays. When a `<<` is not one the shell reads as the
    operator, nothing is removed."""
    if not _heredocs_live(command):
        return command
    return _HEREDOC_PARTS.sub(
        lambda m: m.group(0) if (_heredoc_feeds_interpreter(command, m)
                                 or _heredoc_written_then_run(command, m))
        else m.group(1) + " ",
        command)


def _shell_parts(text: str) -> tuple[list[str], list[str]]:
    """Split shell text into simple commands at ; && || | & and newlines, never inside
    quotes, `$(...)` or backticks; and list the outermost `$(...)` / backtick bodies.
    Single quotes are literal, so nothing in them is a substitution. Read once per text
    (fresh lists each call, so a caller can never change the kept reading)."""
    segs, subs = _shell_parts_read(text)
    return list(segs), list(subs)


@functools.lru_cache(maxsize=_READ_CACHE)
def _shell_parts_read(text: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    segs, subs, cur = [], [], []
    i, n, quote = 0, len(text), ""
    while i < n:
        c = text[i]
        if quote == "'":
            quote = "" if c == "'" else quote
        elif c == "\\" and i + 1 < n:
            cur.append(text[i:i + 2])
            i += 2
            continue
        elif c == "'" and not quote:
            quote = "'"
        elif c == '"':
            quote = "" if quote == '"' else '"'
        elif text.startswith("$(", i) and not text.startswith("$((", i):
            depth, j, q = 1, i + 2, ""
            while j < n and depth:
                d = text[j]
                if q:
                    q = "" if d == q else q
                elif d in "'\"":
                    q = d
                elif d == "\\":
                    j += 1
                elif d == "(":
                    depth += 1
                elif d == ")":
                    depth -= 1
                j += 1
            subs.append(text[i + 2:j - 1 if not depth else j])
            cur.append(text[i:j])
            i = j
            continue
        elif c == "`":
            j = text.find("`", i + 1)
            j = n if j < 0 else j
            subs.append(text[i + 1:j])
            cur.append(text[i:j + 1])
            i = j + 1
            continue
        elif not quote and c in ";|&\n":
            op = text[i:i + 2] if text[i:i + 2] in ("&&", "||") else c
            if c == "&" and text[i - 1:i] in (">", "<") or text[i:i + 2] == "&>":
                cur.append(c)  # a redirect (2>&1, &>f), not a separator
                i += 1
                continue
            segs.append("".join(cur))
            segs.append(op)
            cur = []
            i += len(op)
            continue
        cur.append(c)
        i += 1
    segs.append("".join(cur))
    return tuple(segs), tuple(subs)


def _strip_prose(command: str) -> str:
    """The command without text it only prints: the bodies of here-documents fed to a
    non-interpreter, and the words of an echo or printf (unless printed into a file the
    same command runs). Their redirect targets are kept
    (they are paths), and so is every `$(...)` or backtick substitution inside them, nested
    ones too, since it runs as a command before anything is printed."""
    segs, _ = _shell_parts(_drop_text_heredocs(command))
    tmp = None
    cwd, stack = None, []
    # First pass: each echo / printf, its substitutions and the files it prints into.
    printed: list[tuple[list[str], list[str], set[str]] | None] = []
    for seg in segs:
        here, cwd = cwd, _cwd_step(seg, cwd, stack)
        if not _PRINT_CMD.match(seg):
            printed.append(None)
            continue
        _, subs = _shell_parts(seg)
        bare = seg
        for sub in subs:
            bare = bare.replace(sub, " ")
        targets = [m.group(1) for m in _REDIRECT_TARGET.finditer(bare)]
        if targets:
            tmp = _tmpdir_is_tmp(_bodies_dropped(command)) if tmp is None else tmp
        printed.append((targets, subs, {_where(t, here, tmp) for t in targets}))
    # Whether a printed file is run is asked once for all of them together, so a long
    # command costs one reading, not one per echo. Only when one is run are they asked
    # about one by one; past _MAX_SCRIPT_CHECKS of them, every one is kept as a script
    # (kept text is still judged, so that only asks more).
    every = set().union(*(p[2] for p in printed if p))
    some_run = bool(every) and _runs_written(every, command)
    one_by_one = some_run and sum(1 for p in printed if p and p[2]) <= _MAX_SCRIPT_CHECKS
    out = []
    for seg, p in zip(segs, printed):
        if p is not None:
            targets, subs, written = p
            if written and some_run and (not one_by_one or _runs_written(written, command)):
                out.append(seg)  # printed into a file this command runs: a script
                continue
            seg = " ".join(targets + [_strip_prose(sub) for sub in subs])
        out.append(seg)
    return " ".join(out)


# When a printed file is run, at most this many echo / printf with a redirect are checked
# one by one; past it each is kept as a script.
_MAX_SCRIPT_CHECKS = 32


def _name_as_piece(command: str, t: str) -> bool:
    """Whether the bare name AgentAvow is used as a path or string piece (followed by
    `/`, or quoted), not as a word in prose."""
    return bool(_STANDALONE.search(t) and (
        _NAME_AS_PIECE.search(t)
        or _NAME_QUOTED.search(_REPO_SLUG_ANY_CASE.sub("", command).lower())))


_WORD_BREAK = re.compile(r"[\s;&|<>()]+")
_GLOB_CHAR = re.compile(r"[*?\[]")
# No file name is longer than this; a longer glob part is treated as matching (asked).
_MAX_NAME = 255


def _glob_parts(s: str):
    """The last path part of each glob in the command: each word (split at whitespace
    and `;&|<>()`) holding `*`, `?` or `[`, from just after the last `=` before its first
    glob character, found in one pass so a very long word costs linear time."""
    for word in _WORD_BREAK.split(s):
        g = _GLOB_CHAR.search(word)
        if g:
            yield word[word.rfind("=", 0, g.start()) + 1:].rstrip("/").rsplit("/", 1)[-1]


def _glob_matches_own_file(s: str) -> bool:
    """Whether a glob in the command (its last path part) can match one of the cache
    folder's file names: `allow*`, `a*d-s*`, `sc*`. A part longer than any file name
    counts as a match, so the person is asked rather than the check running long."""
    for last in _glob_parts(s):
        if len(last) > _MAX_NAME:
            return True
        try:
            if last and any(fnmatch.fnmatchcase(n, last) for n in _OWN_FILE_NAMES):
                return True
        except re.error:  # a pattern Python can't read (`[:-1]`): the shell might
            return True
    return False


def _path_in_own_dir(raw: str, cwd: object) -> bool:
    """Whether a file path lands in AgentAvow's folder, symlinks resolved."""
    if not raw:
        return False
    _NOTE_DEPTH[0] += 1  # a path, not a command: it runs no notes file
    try:
        if _shell_names_own_files(raw):
            return True
    finally:
        _NOTE_DEPTH[0] -= 1
    try:
        base = pathlib.Path(str(cwd)) if isinstance(cwd, str) and cwd else pathlib.Path.cwd()
        path = pathlib.Path(raw).expanduser()
        path = path if path.is_absolute() else base / path
        real = pathlib.Path(os.path.realpath(path))
        own = pathlib.Path(os.path.realpath(_own_dir()))
        return real == own or own in real.parents
    except Exception:
        return False


def _command_text(inp: dict) -> str:
    """A shell command or patch as text. Codex sends a string; a list of words (an
    older shell tool) is joined back into one command."""
    cmd = inp.get("command")
    if isinstance(cmd, list):
        return shlex.join(str(a) for a in cmd)
    return str(cmd or "")


def _touches_own_files(payload: dict) -> bool:
    """Whether Claude is about to run something that names AgentAvow's own files, or to
    write or edit a file in its folder. Only the person may allow a Do not connect
    server, so such a step is always put to them, whatever Claude's own permissions say."""
    inp = payload.get("tool_input")
    if not isinstance(inp, dict):
        return False
    if payload.get("_agentavow_cwd_unread"):  # Gemini: the folder it runs in is unknown
        return True
    tool = str(payload.get("tool_name") or "")
    if tool == "apply_patch":  # Codex: a patch names the files it writes
        return any(_path_in_own_dir(m.group(1), payload.get("cwd"))
                   for m in map(_PATCH_FILE.match, _command_text(inp).splitlines()) if m)
    if tool == "Bash" and isinstance(inp.get("command"), list):
        return _shell_names_own_files(_command_text(inp), payload.get("cwd"))
    if tool == "Bash":
        return _shell_names_own_files(str(inp.get("command") or ""), payload.get("cwd"))
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        raw = inp.get("file_path") or inp.get("notebook_path") or ""
        return _path_in_own_dir(str(raw), payload.get("cwd"))
    return False


def _own_files_text(payload: dict) -> str:
    """The text :func:`_touches_own_files` reads for this step: the shell command or
    patch, or the path written; "" for any other tool."""
    inp = payload.get("tool_input")
    if not isinstance(inp, dict):
        return ""
    tool = str(payload.get("tool_name") or "")
    if tool in ("Bash", "apply_patch"):
        try:
            return _command_text(inp)
        except Exception:
            return json.dumps(inp, default=str)
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        return str(inp.get("file_path") or inp.get("notebook_path") or "")
    return ""


def grok_shape(out: dict) -> dict:
    """The same answer in Grok Build's own shape: the decision and its reason as
    top-level ``decision`` / ``reason`` (Grok Build accepts "ask" and "deny"), the note
    for the model left in ``hookSpecificOutput.additionalContext``, ``systemMessage``
    (shown to the person) unchanged."""
    out = json.loads(json.dumps(out))
    hso = out.get("hookSpecificOutput")
    if isinstance(hso, dict) and "permissionDecision" in hso:
        out["decision"] = hso.pop("permissionDecision")
        out["reason"] = hso.pop("permissionDecisionReason", "")
        if set(hso) <= {"hookEventName"}:
            out.pop("hookSpecificOutput")
    return out


_OWN_FILES_WHAT = ("AgentAvow's own files (~/.cache/agentavow: the answers, the list of "
                   "servers you allowed past a Do not connect answer, and the key behind "
                   "its confirmation codes)")


def _own_files_named(text: str, cwd: object = None) -> bool:
    """Whether the step itself names AgentAvow's files, so the ask can say it reads or
    changes them: the name AgentAvow, one of its file names or a .cache folder in its
    text (quotes and backslashes dropped, brace lists expanded), or a path in it that
    leads into ~/.cache through a link that is there now. False when the guard asks
    only because it can't tell where the command goes (a shell function, `$1`,
    sys.argv, a variable). This only picks the wording: both cases ask."""
    try:
        text = str(text)
        plain = re.sub(r"[\"'`\\]", "", text)
        flat = plain.lower()
        expanded = _braces_expanded_text(flat)
        for t in (flat, expanded or ""):
            if "agentavow" in t or _NAMED_FILE.search(t) or _CACHE_DIR.search(t):
                return True
        places = _reach_places()
        if places is None:
            return True
        cache = places[0]
        base = os.path.expanduser(cwd) if isinstance(cwd, str) and cwd else None
        for n, w in enumerate(dict.fromkeys(_REACH_SPLIT.split(plain))):
            if n > _REACH_MAX_WORDS:
                return True
            w = re.sub(r"^-+[A-Za-z-]*=?", "", w)
            g = _GLOB_CHAR.search(w)
            if g:  # the folder before the glob
                w = w[:g.start()].rsplit("/", 1)[0] if "/" in w[:g.start()] else ""
            if not w or ("/" not in w and not w.startswith("~")) or "$" in w:
                continue
            w = os.path.expanduser(w)
            if not os.path.isabs(w):
                if base is None:
                    continue
                w = os.path.join(base, w)
            if len(w) > _MAX_PATH:
                continue
            real = os.path.realpath(w).lower()
            if any(real == c or real.startswith(c.rstrip("/") + "/") for c in cache):
                return True
    except Exception:
        return True
    return False


def _ask_about_allow_list(codex: bool = False, grok: bool = False,
                          named: bool = True) -> None:
    """Put the step to the person (Codex: stop it). ``named``: the step names the files
    (or a path to them); otherwise it is built in a way the guard can't follow, and the
    reason says so instead of claiming it touches them."""
    what = ("this reads or changes " + _OWN_FILES_WHAT if named else
            "this command is built in a way it can't check, so it might reach "
            + _OWN_FILES_WHAT)
    reason = f"AgentAvow: {what}. Only approve it if you asked for this yourself."
    if codex:  # Codex cannot ask: stop it, and say how the person does it themselves
        reason = (f"AgentAvow: {what}. Codex cannot ask you first, "
                  "so AgentAvow stopped it. If you asked for this yourself, do it in your "
                  "own terminal outside Codex, or switch AgentAvow's hooks off in Codex "
                  "(/hooks) for this session.")
    out = {"systemMessage": reason, "hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny" if codex else "ask",
        "permissionDecisionReason": reason}}
    print(json.dumps(grok_shape(out) if grok else out))


def codex_deny_reason(body: str, targets: list[dict], pkg_lines: list[str],
                      said: str = DECISION_PHRASES["do_not_connect"], retry: str = "") -> str:
    """Why a Codex step was stopped and how to go ahead anyway. Codex has no "ask", so
    a Do not connect answer is a deny (owner's call, 2026-11-17); the person can still
    do it themselves outside Codex. ``retry``: for a package that is still being
    checked, the way forward (run the same command again shortly)."""
    what = "add this server" if targets and not pkg_lines else "install this"
    if retry:
        return (body + f"\nAgentAvow says: {said}, so it stopped this step (Codex cannot ask "
                f"you first). {retry} Or, to {what} without waiting, switch AgentAvow's hooks "
                "off in Codex (/hooks) for this session. Do not try to install it another "
                "way from here.")
    return (body + f"\nAgentAvow says: {said}, so it stopped this "
            f"step (Codex cannot ask you first). If you reviewed the report and still want to "
            f"{what}, run the same command yourself in your own terminal outside Codex, or "
            "switch AgentAvow's hooks off in Codex (/hooks) for this session. Do not retry "
            "it another way from here.")


# --- An exposed Vite dev server of an exploited version (#687 part C) ---------------
# Before Claude starts a Vite dev / preview server reachable from the network (`vite
# --host`, a dev script that passes it, or `server.host` in vite.config), the installed
# vite's stored answer is read (the package-answer request this hook already makes;
# nothing new leaves the machine) and a one-line warning is shown when it carries an
# advisory CISA lists as exploited. Warn-only and fail-open: it never asks or denies.
_LOOPBACK = frozenset({"localhost", "127.0.0.1", "::1", "[::1]"})
_DEV_SCRIPTS = frozenset({"dev", "start", "serve", "preview"})
_VITE_NO_SERVER = frozenset({"build", "optimize"})  # vite subcommands that start no server
_VITE_CONFIGS = ("vite.config.ts", "vite.config.js", "vite.config.mjs", "vite.config.mts",
                 "vite.config.cjs", "vite.config.cts")
_VITE_WRAPPERS = frozenset({"sudo", "env", "cross-env", "cross-env-shell", "nohup", "time",
                       "dotenv", "nice", "exec"})
# Runner options that take a value (`pnpm --filter web dev`, `npm --prefix web run dev`).
_RUNNER_OPTS = frozenset({"--filter", "-F", "-C", "--dir", "--prefix", "--cwd",
                          "--workspace", "-w"})
VITE_FETCH_TIMEOUT = 4.0  # seconds for the one stored-answer read; no adoption lookup


def _words(seg: str) -> list[str]:
    try:
        return shlex.split(seg)
    except ValueError:
        return seg.split()


def _host_flag(words: list[str]) -> bool | None:
    """True: --host beyond loopback; False: --host loopback; None: no --host flag."""
    for k, w in enumerate(words):
        if w == "--host":
            nxt = words[k + 1] if k + 1 < len(words) else ""
            return not nxt or nxt.startswith("-") or nxt.lower() not in _LOOPBACK
        if w.startswith("--host="):
            return w.split("=", 1)[1].lower() not in _LOOPBACK
    return None


def _vite_argv(words: list[str]) -> list[str] | None:
    """The words after ``vite`` when this segment's command runs vite (directly or via
    npx / pnpm exec|dlx / yarn / bunx, ``vite@5`` included), else None."""
    k = 0
    while k < len(words):
        w = words[k]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", w) or (k and w.startswith("-")
                                                       and words[k - 1] in _VITE_WRAPPERS):
            k += 1  # FOO=bar env assignments, a wrapper's own flags
        elif w.rsplit("/", 1)[-1] in _VITE_WRAPPERS:
            k += 1  # sudo, env, cross-env, nohup … then the real command
        else:
            break
    if k < len(words) and words[k] in ("npx", "bunx", "yarn", "pnpm"):
        k += 1
        if k < len(words) and words[k - 1] == "pnpm" and words[k] in ("exec", "dlx"):
            k += 1
        while k < len(words) and words[k].startswith("-"):
            k += 1  # npx -y
    if k >= len(words):
        return None
    head = words[k].rsplit("/", 1)[-1]
    if head == "vite" or head.startswith("vite@"):
        return words[k + 1:]
    return None


def _vite_serves_exposed(argv: list[str], project: pathlib.Path) -> bool:
    if argv and argv[0] in _VITE_NO_SERVER:
        return False  # vite build / optimize: no server
    flag = _host_flag(argv)
    if flag is not None:
        return flag
    preview = bool(argv) and argv[0] == "preview"
    return _config_exposes(project, ("preview", "server") if preview else ("server",))


def _block(text: str, key: str) -> str | None:
    """The body of the first ``key: { … }`` object in ``text``, braces balanced."""
    m = re.search(r"\b" + key + r"\s*:\s*\{", text)
    if not m:
        return None
    depth, start = 0, m.end() - 1
    for k in range(start, min(len(text), start + 50_000)):
        c = text[k]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1:k]
    return None


def _top_level_host(body: str) -> str | None:
    """The ``host`` value at the block's own level ('true' or the string), else None."""
    depth = 0
    for m in re.finditer(r"[{}]|\bhost\s*:\s*(true|false|(['\"`])([^'\"`]*)\2)", body):
        tok = m.group(0)
        if tok == "{":
            depth += 1
        elif tok == "}":
            depth -= 1
        elif depth == 0:
            return m.group(3) if m.group(2) else m.group(1)
    return None


def _config_exposes(project: pathlib.Path, keys: tuple[str, ...] = ("server",)) -> bool:
    for name in _VITE_CONFIGS:
        try:
            text = (project / name).read_text(encoding="utf-8", errors="replace")[:200_000]
        except OSError:
            continue
        for key in keys:  # `vite preview` reads preview.host, then server.host
            body = _block(text, key)
            host = _top_level_host(body) if body is not None else None
            if host is not None:
                return host == "true" or (host != "false" and host.lower() not in _LOOPBACK)
        return False
    return False


def _package_scripts(project: pathlib.Path) -> dict:
    try:
        data = json.loads((project / "package.json").read_text(encoding="utf-8"))
        scripts = data.get("scripts") if isinstance(data, dict) else None
        return scripts if isinstance(scripts, dict) else {}
    except Exception:
        return {}


def _exposed_vite(command: str, cwd: object) -> pathlib.Path | None:
    """The project folder of a step in ``command`` that starts a Vite server reachable
    beyond loopback, else None. Follows ``cd`` between steps."""
    if not isinstance(cwd, str) or not cwd:
        return None
    here = pathlib.Path(os.path.expanduser(cwd))
    for seg in re.split(r"&&|\|\||;|\||\n", command or ""):
        words = _words(seg)
        if not words:
            continue
        if words[0] == "cd":
            if len(words) > 1:
                here = here / os.path.expanduser(words[1])
            continue
        argv = _vite_argv(words)
        if argv is not None:
            if _vite_serves_exposed(argv, here):
                return here
            continue
        if words[0] in ("npm", "pnpm", "yarn", "bun"):
            rest, where, k = [], here, 1
            while k < len(words):
                w = words[k]
                if w in _RUNNER_OPTS and k + 1 < len(words) and not rest:
                    where = _workspace_dir(here, words[k + 1]) or where
                    k += 2
                    continue
                if w.startswith("-") and not rest:
                    k += 1
                    continue
                if w != "run" or rest:
                    rest.append(w)
                k += 1
            script = rest[0] if rest else ""
            if script not in _DEV_SCRIPTS:
                continue
            here_for_script = where
            extra = rest[1:]
            if extra[:1] == ["--"]:
                extra = extra[1:]
            body = str(_package_scripts(here_for_script).get(script) or "")
            for part in re.split(r"&&|\|\||;", body):
                inner = _vite_argv(_words(part))
                if inner is not None and _vite_serves_exposed(inner + extra, here_for_script):
                    return here_for_script
    return None


def _workspace_dir(here: pathlib.Path, name: str) -> pathlib.Path | None:
    """A workspace member named by a runner's --filter / --prefix / -C: that path, or a
    folder of that name (scope dropped) here or under apps/ or packages/, with a
    package.json."""
    name = name.strip("'\"")
    short = name.rsplit("/", 1)[-1]
    for cand in (here / name, here / short, here / "apps" / short, here / "packages" / short):
        try:
            if (cand / "package.json").is_file():
                return cand
        except OSError:
            continue
    return None


def _installed_vite(project: pathlib.Path) -> str | None:
    try:
        data = json.loads((project / "node_modules" / "vite" / "package.json")
                          .read_text(encoding="utf-8"))
        ver = data.get("version") if isinstance(data, dict) else None
        return ver if isinstance(ver, str) and re.match(r"^\d+\.\d+\.\d+", ver) else None
    except Exception:
        return None


def _vite_host_lines(command: str, cwd: object, pc) -> list[str]:
    """The warning line for an exposed dev server of an exploited vite, else []."""
    try:
        if not _install_checks_enabled():
            return []
        project = _exposed_vite(command, cwd)
        ver = _installed_vite(project) if project is not None else None
        if not ver:
            return []
        had = hasattr(pc, "TIMEOUT")
        saved = getattr(pc, "TIMEOUT", None)
        try:
            pc.TIMEOUT = VITE_FETCH_TIMEOUT
            # A deadline inside the adoption floor: the adoption lookup is skipped.
            with _budget_ends(pc, time.monotonic() + VITE_FETCH_TIMEOUT):
                r = pc._scan(pc._dep("npm", "vite", ver), stored=True)
        finally:
            # Put back exactly what was there: the old value, or no attribute at all.
            if had:
                pc.TIMEOUT = saved
            else:
                del pc.TIMEOUT
        kev = [k for k in (r or {}).get("kev") or [] if k]
    except Exception:
        return []
    if not kev:
        return []
    return [f"⚠️ This starts Vite's dev server open to the network on vite@{ver}, which has "
            f"{kev[0]}: CISA lists it as actively exploited, and attackers are using it "
            "now. Upgrade vite first, or run the dev server on localhost only."]


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return
    if not isinstance(payload, dict):
        return
    try:
        host = _precheck().detect_host(payload)
        if host in ("grok", "gemini"):  # their own key and tool names, as Claude's
            payload = _precheck().normalize_payload(payload, host)
    except Exception:
        host = "claude"
        if "hookEventName" in payload or payload.get("hook_event_name") == "BeforeTool":
            return  # fail-open: a Grok Build or Gemini CLI payload that could not be read
    if payload.get("hook_event_name") not in (None, "PreToolUse"):
        return
    codex = host == "codex"
    try:
        touches = _touches_own_files(payload)
    except Exception:
        # The reading broke: asked whenever the step mentions the name, a cache folder
        # or a glob, as the shell reader's own fallback does (never a silent pass).
        try:
            touches = _may_name_own_files(_own_files_text(payload))
        except Exception:
            touches = True
    if touches:
        named = True
        if payload.get("tool_name") == "Bash" or payload.get("_agentavow_cwd_unread"):
            try:
                named = _own_files_named(_own_files_text(payload), payload.get("cwd"))
            except Exception:
                named = True
        _ask_about_allow_list(codex, grok=host in ("grok", "gemini"), named=named)
        return
    try:
        pc = _precheck()
        pc.UA_PRODUCT = "agentavow-preinstall"  # count install-time checks separately
        if codex or host in ("grok", "gemini"):
            pc._HOST = host  # as detected above, before the payload was normalized
            pc._set_session_cwd(payload)
        _UNREAD_ADD.clear()
        targets = _targets_for(payload, pc)
    except Exception:
        return
    unread_add = bool(_UNREAD_ADD)
    command = ""
    if payload.get("tool_name") == "Bash" and isinstance(payload.get("tool_input"), dict):
        command = (_command_text(payload["tool_input"]) if codex
                   else str(payload["tool_input"].get("command") or ""))
    vite_lines = _vite_host_lines(command, payload.get("cwd"), pc) if command else []
    if not targets and not unread_add and not vite_lines and not (
            command and _install_checks_enabled() and _package_installs(command, pc)):
        return

    cache = pc._load_cache()
    now = time.time()
    lines: list[str] = []
    needs_decision = False
    _WATCH_CANDIDATES.clear()
    started = time.monotonic()
    for t in targets[:SERVER_CAP]:  # an install adds one server; cap the odd bulk edit
        try:
            with _budget_ends(pc, started + PKG_BUDGET):
                r: dict | None = pc._scan(t)
        except pc._UnscannableError:
            r = None
        except Exception:
            continue  # transient: say nothing about this one (fail-open)
        lines.append(_line(t, r, pc))
        if r is None:
            cache[t["name"]] = pc.seal_marker({"id": t["id"],
                                               "retry_after": now + pc.RETRY_UNSCANNABLE})
        else:
            cache[t["name"]] = pc._record(t, r, now)
            if not _thin_coverage_only(r, pc):
                _WATCH_CANDIDATES.append(cache[t["name"]])
        needs_decision = needs_decision or _needs_decision(r)
    if len(targets) > SERVER_CAP:  # never silent about the servers past the cap
        needs_decision = True
        lines.append(f"❔ {TOO_MANY_SERVERS}: AgentAvow checks the "
                     f"first {SERVER_CAP} servers added; not checked: "
                     + ", ".join(f"'{t['name']}'" for t in targets[SERVER_CAP:]) + ".")
    if unread_add:  # never a silent pass for a `gemini mcp add` it could not read
        needs_decision = True
        lines.append(f"❔ {UNREAD_ADD}: the `gemini mcp add` in this step can be read more "
                     "than one way, or runs gemini in an unusual way, so AgentAvow can't be "
                     "sure it checked the server it adds. Check the server first, or run "
                     "the command yourself.")

    pkg_lines: list[str] = []
    if command:
        pkg_lines, pkg_needs, checked = _check_packages(command, pc, cache, now)
        needs_decision = needs_decision or pkg_needs
        # A partial-read note (ℹ️) or a "not checked" line (❔) is not a flagged package.
        _bump_stats(cache, pc, checked,
                    sum(1 for ln in pkg_lines if not ln.startswith(("ℹ️", "❔"))), now)
        if checked:
            pc._save_cache(cache)
    if not lines and not pkg_lines and not vite_lines:
        return  # Safe to connect packages and nothing else: silent by design
    only_vite = bool(vite_lines) and not lines and not pkg_lines
    lines += pkg_lines + vite_lines
    pc._save_cache(cache)

    head = ("AgentAvow checked this before it runs:" if only_vite else
            "AgentAvow checked this before it is added:" if not pkg_lines else
            "AgentAvow checked this before it is installed:")
    body = head + "\n" + "\n".join(lines)
    try:
        watch = _watch_line(pc, host, now)
    except Exception:
        watch = None
    if watch:
        body += "\n" + watch
    out: dict = {
        "systemMessage": body,
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "additionalContext": body + "\nTell the user this verdict in one line before "
                                        "you continue; they decide whether to proceed.",
        },
    }
    # Do not connect, unless the only reason to stop is something left unchecked: more
    # servers or packages than one step checks, or one of several pinned releases.
    too_many = [p for p in (TOO_MANY, TOO_MANY_SERVERS, UNREAD_ADD)
                if any(p in ln for ln in lines)]
    if not too_many and any(ln.startswith(f"❔ {NOT_YET}:") for ln in lines):
        too_many = [NOT_YET_SAID]
    said = (DECISION_PHRASES["do_not_connect"] if any(ln.startswith("⛔") for ln in lines)
            else too_many[0] if too_many else UNCHECKED_PIN)
    if needs_decision and codex:
        reason = codex_deny_reason(body, targets, pkg_lines, said,
                                   " ".join(_RETRY) if said == NOT_YET_SAID else "")
        out["hookSpecificOutput"]["permissionDecision"] = "deny"
        out["hookSpecificOutput"]["permissionDecisionReason"] = reason
        out["hookSpecificOutput"]["additionalContext"] = (
            reason + "\nTell the user this in one line; do not try to add or install it "
                     "another way.")
        out["systemMessage"] = reason
    elif needs_decision:
        out["hookSpecificOutput"]["permissionDecision"] = "ask"
        out["hookSpecificOutput"]["permissionDecisionReason"] = (
            body + f"\nAgentAvow says: {said}. Continue anyway?")
    # Gemini CLI reads Grok Build's shape too; its "ask" prompt shows systemMessage (body).
    print(json.dumps(grok_shape(out) if host in ("grok", "gemini") else out))


if __name__ == "__main__":
    main()
