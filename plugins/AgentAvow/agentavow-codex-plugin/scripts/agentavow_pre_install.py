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

Since 0.1.94 it also looks up a package that a command starts without installing it (npx,
npm exec, pnpm dlx, yarn dlx, bunx, uvx, uv tool run, pipx run): see "packages started
without installing them" below.

After those checks, a command that plainly reads the key behind the allow list's codes, or
changes a file in AgentAvow's own folders (~/.cache/agentavow, ~/.config/agentavow) in one
of the common ways, asks the person first, and so does an edit of a file there
(agentavow_shell_guard.py). Nothing else about a command ever asks, however hard it is to
read. An allow line without the person's code allows nothing.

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
command runs. ``gemini extensions install`` is not read here: an extension's MCP servers are
checked at the next session start, which reads the enabled extensions. Gemini CLI can
ask (its prompt shows ``systemMessage``, which carries the answer), so the answers are
Claude Code's, in the same shape as Grok's.
"""
from __future__ import annotations

import contextlib
import itertools
import json
import os
import pathlib
import re
import shlex
import shutil
import sys
import threading
import time
import urllib.error

__version__ = "0.1.95"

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
_GEMINI_MCP_ADD_LOOSE = re.compile(r"gemini[^\s;&|]{0,200}\s+(?:--\s+)?mcp\s+add(?![\w\-])")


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
    """The command without its comments and shell redirections, operator and target both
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
        if c == "#" and (i == 0 or command[i - 1] in " \t\n;|&("):  # a comment
            end = command.find("\n", i)
            i = n if end < 0 else end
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
    "uv-add": {"-e", "--editable", "--workspace"},  # switches for uv add
    "poetry": {"-e", "--editable", "--optional"},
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
    "timeout": frozenset({"-k", "--kill-after", "-s", "--signal"}),
    "gtimeout": frozenset({"-k", "--kill-after", "-s", "--signal"}),
    "xargs": frozenset({"-n", "-P", "-I", "-L", "-d", "-a", "-s", "-E", "-J", "-R", "-S",
                        "--max-args", "--max-procs", "--max-lines", "--delimiter", "--arg-file",
                        "--max-chars"}),
    "corepack": frozenset(),
}


def _unwrap(argv: list[str]) -> tuple[list[str], list[str]]:
    """(the ``VAR=value`` settings, the command itself) for ``argv`` with any leading
    settings and wrapper commands (sudo, env, nice, timeout 60, xargs ...: _WRAPPERS) and their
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
        i += name in ("timeout", "gtimeout")  # how long
        if name == "corepack" and i < n:  # corepack pnpm@9 dlx x
            return settings, [argv[i].partition("@")[0], *argv[i + 1:]]
    return settings, argv[i:]


def _after_verb(tool: str, argv: list[str], verbs: set[str]) -> list[str] | None:
    """The other words of ``argv`` when its verb is one of ``verbs``, the options before the
    verb included (npm -g i x, npm --prefix web i x); None when the verb is another."""
    k = 1
    while k < len(argv) and argv[k].startswith("-"):
        value = argv[k] in _FLAGS_BY_INSTALLER[tool]
        if not value and argv[k].startswith("--") and "=" not in argv[k]:
            value = _precheck()._takes_value(argv[k], ())
            if value is None:  # an option we don't know: a verb after it is the verb
                value = argv[k + 1:k + 2] != [] and argv[k + 1] not in verbs and (
                    argv[k + 2:k + 3] != [] and argv[k + 2] in verbs)
        k += 2 if value else 1
    return argv[1:k] + argv[k + 1:] if argv[k:k + 1] and argv[k] in verbs else None


def _installer(argv: list[str]) -> tuple[str, str, list[str]] | None:
    """(registry, installer, the args after the install verb) when ``argv`` installs
    packages. ``installer`` picks the flags that take a value (_FLAGS_BY_INSTALLER)."""
    argv = _unwrap(argv)[1]
    if len(argv) < 2:
        return None
    tool = argv[0].rsplit("/", 1)[-1]
    if tool.startswith("python") and argv[1:3] == ["-m", "pip"]:
        tool, argv = "pip", argv[2:]
    tool = "pip" if tool == "pip3" else tool
    if tool in _JS_VERBS or tool == "pip":
        args = _after_verb(tool, argv, _JS_VERBS.get(tool, {"install"}))
        return None if args is None else ("pypi" if tool == "pip" else "npm", tool, args)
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
    # An address or a path; http-server and gitignore are packages.
    if not low or low.startswith((".", "/", "~", "git@")) or ":" in low.split("@")[0] or \
            low.endswith((".tgz", ".tar.gz")):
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


# ── what a shell command runs, and what in it is only text (0.1.89) ──────────────
#
# A README or a commit message written with a here-document names installs and runs none.
# A here-document counts as text only when a program that treats its input as text reads
# it, nothing outside that list gets it through a pipe, a $(...) or a <(...), and the file
# it writes isn't run in the same command. Anything else is read as commands, as before.
_SHELLS = frozenset({"sh", "bash", "zsh", "dash", "ksh", "ash", "fish"})
# Programs that run what they are given.
_RUNNERS = _SHELLS | {"source", ".", "eval", "busybox", "ssh", "su", "sudo", "doas", "docker",
                      "docker-compose", "podman", "kubectl", "xargs", "timeout", "watch",
                      "$SHELL", "${SHELL}"}
# Programs that get a text as an argument and don't print it again.
_SENDERS = frozenset({"git", "gh", "glab", "curl", "wget", "jq", "psql", "mysql", "sqlite3"})
_READERS = _SENDERS | {
    "cat", "tee", "yq", "grep", "egrep", "fgrep", "rg", "sed", "gsed", "awk", "gawk", "read",
    "mapfile", "readarray", "node", "deno", "ruby", "perl", "php", "wc", "head", "tail", "sort",
    "uniq", "tr", "cut", "column", "paste", "nl", "fold", "fmt", "less", "more", "bat", "diff",
    "patch", "pbcopy", "xclip", "base64", "md5", "md5sum", "shasum", "sha256sum", "echo",
    "printf", "true", ":", "pandoc", "glow", "prettier"}
# Programs a written file is often given to that don't run it.
_FILERS = frozenset({
    "cp", "mv", "ln", "rm", "ls", "stat", "file", "touch", "mkdir", "cd", "test", "[", "[[",
    "open", "code", "vi", "vim", "nvim", "nano", "npx", "bunx", "npm", "pnpm", "yarn", "eslint",
 "markdownlint", "ruff", "black", "pytest", "zip", "tar", "gzip", "scp", "rsync",
    "aws", "chmod", "chown", "export", "sleep", "du", "tree", "shellcheck", "shfmt"})
_SETS = frozenset({"export", "local", "declare", "readonly", "typeset"})
_OPENS = {"{": "}", "if": "fi", "while": "done", "until": "done", "for": "done",
          "select": "done", "case": "esac"}
_LEADS = frozenset({"then", "do", "else", "elif", "!"})
_PACKAGE_RUNNERS = frozenset({"npx", "bunx", "npm", "pnpm", "yarn"})
_MAKEFILES = {"make": ("makefile", "gnumakefile"), "gmake": ("makefile", "gnumakefile"),
              "just": ("justfile", ".justfile")}
_ADDS = re.compile(r"\bmcp\s+add")
_TOKEN = re.compile(
    r"\\(?:\r?\n|.)|\$'(?:[^'\\]|\\.)*'?|'[^']*'?|\$?\(\(|\$\(|[<>]\(|\(\)|<<<|<<-?|&>>?|"
    r"[<>]{1,2}[&|]?|\|\||&&|\|&|;;|[\"`()|&;#\n]|[ \t\r]+|[^\\$'\"`()|&;#\n <>\t\r]+|.",
    re.DOTALL)
_IN_QUOTES = re.compile(r"(?:[^\\\"`$]|\\[^\\\"`$\n])+|\\.|\"|`|\$\(\(|\$\(|.", re.DOTALL)
_MARKER = re.compile(r"[ \t]*((?:'[^'\n]*'|\"[^\"\n]*\"|\\.|[^\s;&|<>()'\"\\`])+)")
MAX_DOCUMENTS = 200
MAX_TOKENS = 400_000
RUN_TEXT_LIMIT = 2.0  # seconds for one command, all that is read inside it included


class _Command:
    """One simple command, or a group ( ... ), { ...; } or if / for / while with what
    follows it. ``how`` it feeds ``parent``: "sub" $(...), "in" <(...), "out" >(...),
    "group", "list" for an array, or ""."""

    def __init__(self, parent=None, how: str = "", quoted: bool = False):
        self.parent, self.how, self.quoted = parent, how, quoted
        self.words: list[str] = []
        self.writes: list[str] = []
        self.reads: list[str] = []
        self.quotes: list[tuple[int, int]] = []
        self.pipe: _Command | None = None
        self.group = self.outs = self.fed = False
        self.name = ""  # of the function this group defines

    def program(self) -> str:
        argv = _unwrap(self.words)[1]
        name = argv[0].rsplit("/", 1)[-1] if argv else ""
        if name in ("npx", "bunx"):  # npx prettier@3 is prettier
            what = next((a for a in argv[1:] if a[:1] != "-"), "").split("@")[0]
            return what if what in _READERS else name
        return name

    def given(self) -> list[str]:
        """The words that can name a file this runs or reads. For a shell: its script (the
        first argument that is not an option), a start-up file, and with -c everything."""
        argv = _unwrap(self.words)[1]
        if not argv or argv[0].rsplit("/", 1)[-1] not in _SHELLS | {"source", "."}:
            return self.words + self.reads
        out, args = [], iter(argv[1:])
        for a in args:
            if re.fullmatch(r"-\w*c\w*", a):
                return argv[1:] + self.reads
            if a in ("--rcfile", "--init-file"):
                out.append(next(args, ""))
            elif re.fullmatch(r"[-+]\w*[oO]", a):  # -o pipefail
                next(args, None)
            elif a[:1] not in ("-", "+"):
                out.append(a)
                break
        return out + self.reads

    def kind(self) -> str:
        """"text" (reads its input as text), "run", "set" (X=... only) or "other"."""
        name = self.program()
        if self.group or not self.words:
            return "other"
        if name in _SETS or not name and all(_ENV_ASSIGN.match(w) for w in self.words):
            return "set"
        if name == "gh":  # gh codespace ssh, gh -R a/b cs ssh
            sub = [w for w in _unwrap(self.words)[1][1:] if w[:1] != "-"][:3]
            if any(a in ("codespace", "cs") and b == "ssh" for a, b in zip(sub, sub[1:])):
                return "run"
        if name in _READERS or name.startswith("python"):
            return "text"
        return "run" if name in _RUNNERS or not name else "other"


class _ShellText:
    """A shell command read once from left to right: its simple commands, its
    here-documents, and the places that are comments or quoted. Raises on a command too
    long to read this way, and TimeoutError when it is not done at ``end``."""

    def __init__(self, text: str, end: float):
        self.text, self.end = text, end
        self.closed = True  # no )) was looked for in vain yet
        self.commands: list[_Command] = []
        self.documents: list[tuple[_Command, int, int]] = []  # whose, and its text
        self.cuts: list[tuple[int, int]] = []  # comments, <<EOF and here-document texts
        self.subs: list[tuple[int, int]] = []  # $(...) inside double quotes
        self.looked = 0
        self.names: dict[str, list[str]] | None = None
        self._read()

    def _tick(self) -> None:
        if time.monotonic() > self.end:
            raise TimeoutError

    def _arithmetic(self, pos: int) -> int:
        """Where the $(( )) opened before ``pos`` ends, or -1."""
        end = self.text.find("))", pos) if self.closed else -1
        self.closed = end >= 0
        return end + 2 if end >= 0 else -1

    def _new(self, parent=None, how: str = "", quoted: bool = False) -> _Command:
        self.commands.append(_Command(parent, how, quoted))
        return self.commands[-1]

    def _read(self) -> None:
        text, n, pos, tokens = self.text, len(self.text), 0, 0
        self.frames: list[tuple] = []  # (what opened it, command, word, into, start)
        self.cmd, self.word, self.into = self._new(), None, ""
        pending: list[tuple[_Command, str, bool]] = []
        while pos < n:
            tokens += 1
            self._tick()
            if tokens > MAX_TOKENS:
                raise ValueError("too long")
            top = self.frames[-1][0] if self.frames else ""
            m = (_IN_QUOTES if top == '"' else _TOKEN).match(text, pos)
            t, start, pos = m.group(), pos, m.end()
            if top == '"':
                if t == '"':
                    self.cmd.quotes.append((self.frames.pop()[4], pos))
                elif t == "$(" or t == "`":
                    self._open(t, "sub", start, True)
                elif t == "$((":
                    pos = max(pos, self._arithmetic(pos))
                else:
                    self.word += t[1:] if t[0] == "\\" and t[1:] in ('"', "\\", "$", "`") else (
                        "" if t == "\\\n" else t)
            elif t[0] == "\\" and t[-1] == "\n":  # the command goes on on the next line
                self.cuts.append((start, pos))
            elif t[0] == "\\":
                self.word = (self.word or "") + t[1:]
            elif t[0] == "'" or t[:2] == "$'":
                body = t[t.index("'") + 1:]
                self.word = (self.word or "") + (body[:-1] if body[-1:] == "'" else body)
                self.cmd.quotes.append((start, pos))
            elif t == '"':
                self.word = self.word or ""
                self.frames.append((t, self.cmd, None, "", start))
            elif t in ("$((", "((") and (t[0] == "$" or self._empty()):
                end = self._arithmetic(pos)
                if end >= 0:
                    self.word, pos = (self.word or "") + "0", end
            elif t == "`" and top == "`":
                self._close(start)
            elif t in ("$(", "`", "<(", ">("):
                self.cmd.outs = self.cmd.outs or t == ">("
                self._open(t, {"<(": "in", ">(": "out"}.get(t, "sub"), start, self.cmd.quoted)
            elif t == "()":  # f() { ...; }
                self.cmd.name = self.word or "".join(self.cmd.words[-1:])
                self.cmd.words, self.word = [], None
            elif t[0] == "(":
                how = "group" if self._empty() else "list"
                self.cmd.group = self.cmd.group or how == "group"
                for _ in t:
                    self._open("(", how, start, self.cmd.quoted)
            elif t == ")":
                self._word()
                if top == "case":
                    self._end(";")  # a pattern
                else:
                    while self.frames and self.frames[-1][0] in _OPENS:
                        self.cmd = self.frames.pop()[1]
                    if self.frames and self.frames[-1][0] != "`":
                        self._close(start)
            elif t in ("<<", "<<-"):
                if (self.word or "").isdigit():
                    self.word = None
                self._word()
                mark = _MARKER.match(text, pos)
                if mark:
                    pos = mark.end()
                    self.cuts.append((start, pos))
                    name = re.sub(r"'([^']*)'|\"([^\"]*)\"|\\(.)", r"\1\2\3", mark.group(1))
                    pending.append((self.cmd, name, t == "<<-"))
                    self.cmd.fed = True
            elif t[0] in "<>" or t[:2] == "&>":
                if (self.word or "").isdigit():
                    self.word = None
                self._word()
                self.into = ">" if ">" in t else "<"
            elif t == "#" and self.word is None:
                end = text.find("\n", pos)
                pos = end if end >= 0 else n
                self.cuts.append((start, pos))
            elif t == "\n":
                self._end(t)
                if pending:
                    begin = pos
                    for cmd, name, tabs in pending:
                        line = re.compile(("^\t*" if tabs else "^") + re.escape(name)
                                          + r"\r?(?:\n|\Z)", re.MULTILINE).search(text, pos)
                        self.documents.append((cmd, pos, line.start() if line else n))
                        pos = line.end() if line else n
                    if len(self.documents) > MAX_DOCUMENTS:
                        raise ValueError("too many")
                    self.cuts.append((begin, pos))
                    pending = []
            elif t in ("&&", "||", ";", ";;", "&", "|", "|&"):
                self._end(t)
            elif t.isspace():
                self._word()
            else:
                self.word = (self.word or "") + t
        self._end(";")

    def _empty(self) -> bool:
        return self.word is None and not self.cmd.words and not self.cmd.group

    def _open(self, what: str, how: str, start: int, quoted: bool) -> None:
        self.frames.append((what, self.cmd, self.word, self.into, start))
        self.cmd, self.word, self.into = self._new(self.cmd, how, quoted), None, ""

    def _close(self, end: int) -> None:
        self._end(";")
        what, self.cmd, word, self.into, start = self.frames.pop()
        inner = self.frames and self.frames[-1][0] == '"'
        if inner and not self.cmd.quoted:  # the outermost: what is in it is read with it
            self.subs.append((start + len(what), end))
        self.word = None if what == "(" and self.cmd.group else (word or "") + "$()"

    def _word(self) -> None:
        w, self.word, cmd = self.word, None, self.cmd
        if w is None:
            return
        if self.into:
            (cmd.writes if self.into == ">" else cmd.reads).append(w)
            self.into = ""
        elif not cmd.words and not cmd.group and w in _OPENS:
            cmd.group = True
            self._open(w, "group", 0, cmd.quoted)
        elif not cmd.words and self.frames and w == _OPENS.get(self.frames[-1][0]):
            self.cmd = self.frames.pop()[1]
        elif cmd.words or w not in _LEADS:
            cmd.words.append(w)

    def _end(self, sep: str) -> None:
        self._word()
        cmd = self.cmd
        if sep in ("|", "|&"):
            self.cmd = cmd.pipe = self._new(cmd.parent, cmd.how, cmd.quoted)
        elif cmd.words or cmd.group or cmd.writes or cmd.reads or cmd.fed:
            self.cmd = self._new(cmd.parent, cmd.how, cmd.quoted)

    # ── where a here-document goes ──

    def is_text(self, cmd: _Command) -> bool:
        """Whether a here-document that belongs to ``cmd`` is only text."""
        self.seen: set[str] = set()
        kind = cmd.kind()
        if kind == "text":
            kind = self._goes(cmd)
        # Inside double quotes the text was never read as commands: only a program that
        # is known to run it makes it so.
        return kind == "text" or kind == "other" and cmd.quoted

    def _goes(self, cmd: _Command) -> str:
        """Where what ``cmd`` prints or writes ends up: "text", "run" or "other"."""
        while True:
            if cmd.outs:
                return "other"
            if any(self._used(name, cmd) for name in self._written(cmd)):
                return "run"
            if cmd.pipe is not None:
                cmd = cmd.pipe
                if cmd.kind() != "text":
                    return "run" if cmd.kind() == "run" else "other"
                continue
            up, how = cmd.parent, cmd.how
            if up is None:
                return "text"
            if how == "group":
                if up.name and self._used(up.name, cmd, function=True):
                    return "run"
                cmd = up
                continue
            kind = up.kind()
            if kind == "set":
                names = [w.split("=", 1)[0] for w in up.words if "$()" in w and "=" in w]
                return "run" if any(self._used("$" + v, up) for v in names) else "text"
            if kind != "text":
                return "run" if kind == "run" else "other"
            if how == "sub" and up.program() in _SENDERS:
                return "text"
            cmd = up

    def _written(self, cmd: _Command) -> list[str]:
        """The files, and for ``read`` the variables, that ``cmd`` writes."""
        argv, name = _unwrap(cmd.words)[1][1:], cmd.program()
        out = [w for w in cmd.writes if not w.startswith("/dev/") and not w.isdigit()]
        if name == "tee":
            out += [a for a in argv if a[:1] != "-"]
        elif name in ("read", "mapfile", "readarray"):
            out += ["$" + a for a in argv if a.isidentifier()]
        elif name in ("cp", "mv", "ln"):
            out += argv[-1:]
        return out

    def _used(self, name: str, origin: _Command, function: bool = False) -> bool:
        """Whether a command runs the file, variable or function ``name``: a program that
        is not known to only read or move it is given it, or it is the program."""
        name = re.sub(r"\$\{(\w+)\}", r"$\1", name).rstrip("/").rsplit("/", 1)[-1]
        if not name or name in self.seen:
            return False
        self.seen.add(name)
        self.looked += len(self.commands)
        if self.looked > MAX_TOKENS:
            raise ValueError("too long")
        # The same file under a plain NAME=value, and by its own name.
        if not function and any(self._used(other, origin) for other in self._aliases(name)):
            return True
        whole = re.compile(r"(?<![\w.$-])" + re.escape(name) + r"(?![\w.-])")
        for c in self.commands:
            self._tick()
            if c is origin or not c.words:
                continue
            program = c.program()
            if function:
                if program == name and self._goes(c) != "text":
                    return True
                continue
            if name.lower() in _MAKEFILES.get(program, ()):
                return True
            words = c.given()
            given = " ".join(words)
            if program in _SHELLS or program in ("source", "."):
                first = next((w for w in words if w[:1] not in ("-", "+")), "")
                if name[0] != "$" and ("*" in first or first[:1] == "$"):
                    return True  # sh "$f", bash *.sh
            if name not in given and "${" not in given:
                continue
            if not whole.search(re.sub(r"\$\{(\w+)\}", r"$\1", given)):
                continue
            if program in _SHELLS and _unwrap(c.words)[1][1:2] == ["-n"]:
                continue  # only checks it
            filer = program in _FILERS and not (  # npm exec -- bash s.sh
                program in _PACKAGE_RUNNERS and _SHELLS & set(c.words))
            if c.kind() not in ("text", "set") and not filer or self._goes(c) != "text":
                return True
        return False

    def _aliases(self, name: str) -> list[str]:
        """The names a plain NAME=value makes for ``name`` (a file, or "$NAME")."""
        if self.names is None:
            self.names = {}
            for c in self.commands:
                for w in c.words if c.kind() == "set" else ():
                    var, _, value = w.partition("=")
                    value = value.rstrip("/").rsplit("/", 1)[-1]
                    if value and "$" not in value:
                        self.names.setdefault("$" + var, []).append(value)
                        self.names.setdefault(value, []).append("$" + var)
        return self.names.get(name, [])

    # ── the result ──

    def pieces(self) -> list[str]:
        """The command without its comments, its here-documents and quoted text about
        adding a server; then, each by itself, the here-documents that are commands and
        what ``bash -c '...'`` or ``eval '...'`` runs."""
        text, cuts, more = self.text, [(a, b, "") for a, b in self.cuts], []
        for cmd, start, end in self.documents:
            body = text[start:end]
            if _names_any(body, _WATCHED) and not self.is_text(cmd):
                more.append(body)
        for c in self.commands:
            self._tick()
            kind, argv = c.kind(), _unwrap(c.words)[1]
            shell = next((i for i, w in enumerate(argv) if w.rsplit("/", 1)[-1] in _SHELLS), -1)
            code = ""
            if argv[:1] == ["eval"]:
                code = " ".join(argv[1:])
            elif shell == 0 or shell > 0 and argv[0] == "timeout":
                k = next((i for i in range(shell + 1, len(argv)) if argv[i][:1] != "-"), 0)
                code = argv[k] if k and re.fullmatch(r"-\w*c", argv[k - 1]) else ""
            more.append(code)
            for a, b in c.quotes:
                if kind in ("text", "set", "run") and _ADDS.search(text, a, b):
                    cuts.append((a, b, "''"))
                    if kind == "run" and not code:
                        more.append(text[a + 1:b - 1])
        more += [text[a:b] for a, b in self.subs if _ADDS.search(text, a, b)]
        out, pos = [], 0
        for a, b, put in sorted(cuts, key=lambda cut: (cut[0], -cut[1])):
            if a >= pos:
                out += [text[pos:a], put]
                pos = b
        return ["".join([*out, text[pos:]]), *more]


_RUN_TEXT: dict[str, str] = {}  # the last command and what _run_text made of it


def _run_text(command: str) -> str:
    """``command`` as what it runs: what is only text in it is left out (_ShellText), and
    here-documents and ``-c`` strings that are commands are put after it. Worked out once
    per command. One that can't be read this way, or not in RUN_TEXT_LIMIT, is given back
    as it is."""
    if command not in _RUN_TEXT:
        try:
            out = _runs(command, 0, time.monotonic() + RUN_TEXT_LIMIT)
        except TimeoutError:
            out = command
        _RUN_TEXT.clear()
        _RUN_TEXT.update({command: out, out: out})
    return _RUN_TEXT[command]


def _runs(command: str, depth: int, end: float) -> str:
    if depth > 3 or not _names_any(command, _WATCHED):
        return command
    try:
        first, *more = _ShellText(command, end).pieces()
    except TimeoutError:
        raise
    except Exception:
        return command
    return "\n".join([first, *(_runs(r, depth + 1, end) for r in dict.fromkeys(more)
                               if _names_any(r, _WATCHED))])


def _segments(command: str) -> list[str]:
    """The simple commands of ``command``, without redirections and the ) that ends a
    ( ... ) around them."""
    out = []
    for seg in _split_segments(_strip_redirections(command)):
        seg = seg.strip()
        out.append(seg if "(" in seg[seg.rfind(" ") + 1:] else seg.rstrip(")"))
    return out


_INSTALL_TOOLS = ("npm", "yarn", "bun", "pip", "python", "uv", "poetry")
_WATCHED = (*_INSTALL_TOOLS, "mcp", "vite", "npx")


def _names_any(text: str, names: tuple[str, ...]) -> bool:
    """Whether the text holds one of the names, quotes and backslashes aside. A quick look,
    so a long command with nothing to check in it is not split into words."""
    plain = text.replace("'", "").replace('"', "").replace("\\", "")
    return any(n in plain for n in names)


MAX_SEGMENT = 100_000  # characters of one simple command that are split into words
MAX_SPLIT = 300_000  # ... and of all of them together
# What can stand before a program: ( { then do ..., and settings (X=...).
_BEFORE = re.compile(r"(?:[\s(]+|(?:if|elif|then|else|while|until|do|!|\{)(?=\s))*")
_SETTINGS = re.compile(r"(?:[A-Za-z_]\w*=(?:'[^']*'|\"(?:[^\"\\]|\\.)*\"|[^\s'\"])*\s+)*",
                       re.DOTALL)


def _starts_install(seg: str) -> bool:
    """Whether a command too long to split is an install, by its first 40 words: settings
    and wrappers (sudo -u bob, env A=1) with their options, the tool, its options, the
    verb."""
    words = re.finditer(r"\S+", seg[_SETTINGS.match(seg).end():])
    head = " ".join(m.group()[:200] for m in itertools.islice(words, 40))
    try:
        argv = shlex.split(head)
    except ValueError:  # cut inside a quoted text
        argv = re.sub(r"[\"'\\]", "", head).split()
    return _installer(argv) is not None


def _simple_commands(command: str):
    """The words of each simple command that names an install tool: also those in (...) and
    after then / do / else. None stands for an install too long to split."""
    total = 0
    for seg in _segments(_run_text(command)):
        if not _names_any(seg, _INSTALL_TOOLS):
            continue
        seg = seg[_BEFORE.match(seg).end():]
        if len(seg) > MAX_SEGMENT or total + len(seg) > MAX_SPLIT:
            if _starts_install(seg):
                yield None
            continue
        total += len(seg)
        try:
            yield shlex.split(seg)
        except ValueError:
            continue


def _parse_installs(command: str, pc) -> list[dict]:
    """Every package a shell command installs, in order: {registry, pkg, spec, version
    (the exact pin or None), other_index}; {too_long} for an install too long to read.
    One entry per (registry, name, exact pin), so
    ``npm i foo@1.0.0 foo@1.0.15`` checks both releases. Packages past the first PKG_CAP
    names carry ``over_cap`` (not checked, and said so). A bare ``npm install``
    (lockfile), a requirements file, local paths, git URLs and tarballs are not registry
    packages and are skipped."""
    out: list[dict] = []
    seen: set[tuple[str, str, str | None]] = set()
    names: list[tuple[str, str]] = []
    over: set[tuple[str, str]] = set()
    for argv in _simple_commands(command or ""):
        if argv is None:
            return [{"too_long": True, "over_cap": True}]
        hit = _installer(argv)
        if not hit:
            continue
        registry, installer, args = hit
        other = _other_index(argv, args, installer)
        value_flags = _FLAGS_BY_INSTALLER[installer]
        switches = _SWITCHES.get(installer, set())
        skip_next: bool | None = False
        for a in args:
            value_next, skip_next = skip_next, False
            if value_next or (value_next is None and pc._reads_as_value(a)):
                continue
            if a == "--":
                continue
            if a.startswith("-"):
                skip_next = a not in switches and pc._takes_value(a, value_flags)
                continue
            parsed = _npm_spec(a) if registry == "npm" else _pypi_spec(a, pc)
            if not parsed or not pc._published(registry, *parsed):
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
    if any(p.get("too_long") for p in pkgs):
        return [f"❔ {TOO_LONG}: this command installs packages and is over "
                f"{MAX_SEGMENT // 1000} KB, so AgentAvow did not check them."], True, 0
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


# ── packages started without installing them (0.1.94) ─────────────────────────────
#
# npx, npm exec, pnpm dlx, yarn dlx, bunx, uvx, uv tool run and pipx run download a package
# and run it at once. Such a package is looked up before the command runs, read by the same
# rules as an install. Do not connect asks. Review before you connect is one line, once per
# package and session. Safe to connect says nothing. Anything else (no answer yet, slow, busy,
# offline, not found, a command that can't be read for certain) never holds the command up and
# never asks; at most one line a session says that something runs unchecked.
RUN_TIME = 1.5  # seconds for all lookups of one command; the rest goes on in the background
RUN_READ = 0.5  # seconds to read a command for them
RUN_CAP = 5  # packages asked about per command; answers on file count for all of them
RUN_RETRY = 10 * 60  # seconds before a package without an answer is asked about again
RUN_BACKGROUND = 180  # seconds one background check may take
RUN_KEY = "dep:run:"  # cache keys of these answers, by exact release
_RUN_VERBS = {"npm": {"exec", "x"}, "pnpm": {"dlx"}, "yarn": {"dlx"}, "bun": {"x"}}
# "dlx": pnpm dlx and yarn dlx, which never use what the project has installed.
_RUN_FROM = {"npm": ("-p", "--package"), "dlx": ("-p", "--package"), "uv": ("--from",),
             "pipx": ("--spec",)}
_RUN_WITH = {"uv": ("--with", "-w"), "pipx": ("--with",)}  # packages beside the one that runs
_RUN_SHORT = {"npm": {"-y", "-q", "-v", "-h"}, "dlx": {"-y", "-q", "-v", "-h"}, "uv": {"-q", "-v", "-n", "-U", "-h", "-V"},
              "pipx": {"-q", "-v", "-h"}}
# Another place than the public registry, or a command inside an option.
_RUN_ELSEWHERE = _OTHER_INDEX_FLAGS | {"-c", "--call", "--userconfig", "--globalconfig",
                                       "--config-file", "--shell", "--with-editable", "--path",
                                       "--pip-args", "--location"}
_RUN_ELSEWHERE_ENV = _OTHER_INDEX_ENV | {"bun_config_registry", "yarn_npm_registry_server",
                                         "yarn_registry", "uv_config_file", "pip_config_file"}
_RUN_FOLDER = {"-C", "--chdir", "--prefix", "--dir", "--cwd", "--directory", "--project"}
_PUBLIC_REGISTRY = re.compile(
    r"https?://(?:registry\.(?:npmjs\.org|yarnpkg\.com)|(?:www\.)?pypi\.org)(?:[/:\"'\s]|$)")
_CONFIG_BYTES = 200_000
_LOCK_BYTES = 20_000_000


def _runner(argv: list[str]) -> tuple[str, list[str]] | None:
    """("npm", "dlx", "uv" or "pipx", the words after npx / npm exec / uvx ...) when ``argv`` starts
    a package without installing it."""
    argv = _unwrap(argv)[1]
    if len(argv) < 2:
        return None
    tool = re.sub(r"\.(?:cmd|exe)$", "", argv[0].rsplit("/", 1)[-1])
    if tool in ("npx", "bunx", "pnpx"):
        return "dlx" if tool == "pnpx" else "npm", argv[1:]
    if tool == "uvx":
        return "uv", argv[1:]
    if tool in _RUN_VERBS:
        args = _after_verb(tool, argv, _RUN_VERBS[tool])
        return None if args is None else (
            "dlx" if tool in ("pnpm", "yarn") else "npm", args)
    if tool == "uv" and argv[1:3] == ["tool", "run"]:
        return "uv", argv[3:]
    return ("pipx", argv[2:]) if tool == "pipx" and argv[1] == "run" else None


def _run_words(kind: str, args: list[str], pc) -> tuple[list[str], int]:
    """(packages, how many of ``args`` are the runner's own: the rest is the tool's.)

    The packages a runner is given, as written: its first word, or each one an option
    names (npx -p A -p B tool), and those that come with it (uvx --with A tool). Empty when that can't be told for certain: an option we
    don't know may take the next word as its value, and a value is never looked up."""
    named: list[str] = []
    beside: list[str] = []
    i = 0
    while i < len(args):
        a = args[i]
        i += 1
        if a == "--":
            continue
        if not a.startswith("-"):
            return (named or [a]) + beside, i
        option, eq, value = a.partition("=")
        if kind == "uv" and re.match(r"-w[^=]", a):  # -wNAME
            option, eq, value = "-w", "=", a[2:]
        if option in _RUN_ELSEWHERE or option.startswith("--@"):
            return [], i
        if option in _RUN_FROM[kind]:
            if not eq:
                value = args[i] if i < len(args) else ""
                i += 1
            named.append(value)
        elif option in _RUN_WITH.get(kind, ()):
            if not eq:
                value = args[i] if i < len(args) else ""
                i += 1
            beside += re.split(r",(?![^\[]*\])", value)
        elif option in pc._RUNNER_VALUE_FLAGS:
            if not eq:
                if args[i:i + 1] == [] or args[i].startswith("-"):
                    return [], i
                i += 1
        elif not (_RUN_SHORT[kind].issuperset("-" + c for c in option[1:])  # -yq
                  if not option.startswith("--")
                  else pc._takes_value(option, ()) is False):
            return [], i
    return named + beside, i


def _may_run(command: str) -> bool:
    """A quick look, so that a command with nothing to look up costs nothing."""
    return _names_any(command, ("npx", "bunx", "uvx", "pipx", "dlx")) or (
        _names_any(command, ("npm", "bun", "uv"))
        and _names_any(command, ("exec", " x ", "tool")))


def _goes_to(folder: str, here: pathlib.Path) -> pathlib.Path | None:
    """The folder a command names, from ``here``; None when that can't be told."""
    folder = re.sub(r"\$(?:(HOME|PWD)\b|\{(HOME|PWD)\})", lambda m: str(
        here if "PWD" in m.group() else pathlib.Path.home()), folder)
    if folder == "-" or re.search(r"[$`*?]", folder):
        return None
    return here / os.path.expanduser(folder)


def _parse_runs(command: str, cwd: object, pc) -> list[dict]:
    """Every package a shell command starts without installing it, that AgentAvow may be
    asked about: {registry, pkg, version, sure}. Not one that is installed already, and none
    that a setting or a config file says comes from another registry. Not ``sure``: it runs in
    a folder that can't be told (cd "$DIR"), so it may be installed there."""
    try:  # also what stands in $( ), and each command by itself
        commands = _ShellText(_run_text(command), time.monotonic() + RUN_READ).commands
    except Exception:
        return []  # too long to read
    if any(_other_place(f"{name}={value}") for name, value in os.environ.items()):
        return []
    out: dict[tuple, dict] = {}
    here = pathlib.Path(cwd) if isinstance(cwd, str) and cwd else pathlib.Path.cwd()
    folders = [here]  # the session's folder, and those the command goes to
    known = True  # whether the folder a command runs in can be told
    for argv in (c.words for c in commands if c.words):
        settings, rest = _unwrap(argv)
        hit = _runner(argv)
        if rest[:1] in (["cd"], ["pushd"], ["popd"]):
            to = [w for w in rest[1:] if w not in ("--", "-P", "-L")] or ["~"]
            goes = _goes_to(to[0], here) if rest[0] != "popd" else None
            # From a folder that can't be told, only a whole path leads to a known one.
            known = goes is not None and (known or os.path.isabs(os.path.expanduser(
                to[0].replace("${HOME}", "~").replace("$HOME", "~"))))
            if goes is not None:
                here = goes
                folders.append(here)
            continue
        lasts = not rest or rest[0] == "export"  # it holds for every command after it
        if any(map(_other_place, argv if lasts else settings)):
            if lasts:
                break
            continue
        if not hit:
            continue
        at, sure = here, known
        words, own = _run_words(*hit, pc)
        if rest[0].rsplit("/", 1)[-1] == "npm":  # npm exec reads its options up to a "--"
            own = max(own, [*hit[1], "--"].index("--"))
        own_words = argv[:len(argv) - len(rest)] + hit[1][:own]
        for a, b in zip(own_words, [*own_words[1:], ""]):
            if a.split("=")[0] in _RUN_FOLDER:
                goes = _goes_to((a + "=" + b).split("=")[1], at)
                at, sure = goes or at, sure and goes is not None
                folders.append(at)
        for word in words:
            registry = "npm" if hit[0] in ("npm", "dlx") else "pypi"
            spec = _npm_spec(word) if registry == "npm" else _pypi_spec(word, pc)
            if not spec or not pc._published(registry, *spec):
                continue
            if not sure and spec[0].startswith("@"):
                continue  # a scope can have a registry of its own, set in that folder
            one = {"registry": registry, "pkg": spec[0],
                   "version": pc._exact_version(registry, spec[1])}
            if not _already_here(one, spec[1], hit[0], at) and not _from_elsewhere(one, folders):
                kept = out.setdefault(tuple(one.values()), {**one, "sure": sure})
                kept["sure"] = kept["sure"] or sure
    return list(out.values())


def _other_place(setting: str) -> bool:
    """Whether this NAME=value names a registry other than the public one."""
    name, _, value = setting.partition("=")
    name = name.lower()
    return (name in _RUN_ELSEWHERE_ENV or name.startswith("npm_config_@")
            ) and bool(value) and not _PUBLIC_REGISTRY.match(value)


def _text_of(path: pathlib.Path, limit: int = _CONFIG_BYTES) -> str:
    try:
        if not path.is_file():
            return ""
        with path.open("rb") as fh:
            return fh.read(limit).decode("utf-8", "replace")
    except (OSError, ValueError):
        return ""


def _up(folders: list[pathlib.Path]) -> list[pathlib.Path]:
    """These folders and the ones above them, as npx and uv look for a project."""
    out: list[pathlib.Path] = []
    for folder in folders:
        with contextlib.suppress(OSError, RuntimeError):
            folder = folder.resolve()
            out += [p for p in (folder, *folder.parents)[:12] if p not in out]
    return out


def _version_in(package_json: pathlib.Path) -> str | None:
    with contextlib.suppress(ValueError):
        data = json.loads(_text_of(package_json) or "null")
        if isinstance(data, dict):
            return str(data.get("version") or "")
    return None


def _in_range(spec: str, installed: str) -> bool:
    """Whether the installed npm release is one a plain range allows: 3, 3.x, ^3.1 or ~3.1.
    Any other range or a tag: no."""
    m = re.fullmatch(r"([~^]?)(\d+)(?:\.(\d+|[xX*]))?(?:\.(\d+|[xX*]))?", spec.strip())
    if m is None or not re.fullmatch(r"\d+\.\d+\.\d+", installed):
        return False
    have = [int(n) for n in installed.split(".")]
    want = [int(n) for n in itertools.takewhile(lambda n: n and n.isdigit(), m.groups()[1:])]
    same = len(want)
    if m[1] == "~":
        same = min(same, 2)
    elif m[1]:
        same = next((i + 1 for i, n in enumerate(want) if n), same)
    return have[:same] == want[:same] and have >= want


def _named_in(package_json: pathlib.Path) -> set[str]:
    """The packages a package.json depends on, and the commands the project itself brings."""
    with contextlib.suppress(ValueError):
        data = json.loads(_text_of(package_json) or "null")
        if isinstance(data, dict):
            own = data.get("bin")
            if isinstance(own, str):
                own = {str(data.get("name") or "").rsplit("/", 1)[-1]: own}
            lists = [own, *(data.get(k) for k in ("dependencies", "devDependencies",
                                                  "optionalDependencies", "peerDependencies"))]
            return {name for names in lists if isinstance(names, dict) for name in names}
    return set()


def _already_here(p: dict, spec: str, kind: str, at: pathlib.Path) -> bool:
    """Whether the command, started in the folder ``at``, uses a package that is there
    already. pnpm dlx, yarn dlx and pipx run download it whatever the project has. uvx uses
    only what uv installed as a tool. npx and bunx use the project's, or a tool installed
    beside npx. A release the installed one doesn't match is downloaded, and so is a tag."""
    pkg = p["pkg"]
    word = pkg.rsplit("/", 1)[-1]
    if kind == "uv":
        data = pathlib.Path(os.environ.get("XDG_DATA_HOME") or
                            pathlib.Path.home() / ".local" / "share")
        tools = pathlib.Path(os.environ.get("UV_TOOL_DIR") or data / "uv" / "tools")
        return not spec and (tools / re.sub(r"[-_.]+", "-", pkg).lower()).is_dir()
    if kind != "npm":
        return False
    quoted = json.dumps(pkg)
    for d in _up([at]):
        installed = _version_in(d / "node_modules" / pkg / "package.json")
        if installed is not None:
            return not spec or p["version"] == installed or _in_range(spec, installed)
        if spec:
            continue
        if pkg == word and (d / "node_modules" / ".bin" / word).exists():
            return True
        # Not installed yet: what the project says it will install, and the commands a locked
        # package brings ("bin": {"tsc": ...}).
        if pkg in _named_in(d / "package.json") or any(
                quoted + ":" in text or f'/{pkg}": ' in text
                for text in (_text_of(d / "package-lock.json", _LOCK_BYTES),
                             _text_of(d / "bun.lock", _LOCK_BYTES))) or \
                re.search(rf"^\s*[\"']?/?{re.escape(pkg)}[@:/]",
                          _text_of(d / "yarn.lock", _LOCK_BYTES)
                          + _text_of(d / "pnpm-lock.yaml", _LOCK_BYTES), re.M):
            return True
    npx = shutil.which("npx") if not spec and pkg == word else None
    return npx is not None and os.path.exists(os.path.join(os.path.dirname(npx), word))


def _from_elsewhere(p: dict, folders: list[pathlib.Path]) -> bool:
    """Whether a config file names another registry for this package: then its name may be a
    private one, and the public package of that name is another."""
    home = pathlib.Path.home()
    places = [*_up(folders), home]
    if p["registry"] == "npm":
        scope = p["pkg"].split("/", 1)[0].lstrip("@") if p["pkg"].startswith("@") else ""
        npx = shutil.which("npx")
        files = [d / f for d in places for f in (".npmrc", ".yarnrc", ".yarnrc.yml",
                                                 "bunfig.toml")]
        files += [pathlib.Path(v) for k, v in os.environ.items()
                  if k.lower() in ("npm_config_userconfig", "npm_config_globalconfig")]
        files += [pathlib.Path(npx).parents[1] / "etc" / "npmrc"] if npx else []
        said = re.compile(r"\s*[\"']?(?:npmRegistryServer|registry)\b" + (
            rf"|\s*[\"']?@?{re.escape(scope)}(?:[\"']|:registry[\"']?)?\s*[:=\s]"
            if scope else ""))  # for every package, or for this scope
        return any(said.match(ln) and not _PUBLIC_REGISTRY.search(ln)
                   for path in files for ln in _text_of(path).splitlines())
    config = [d / "uv.toml" for d in places] + [d / "pyproject.toml" for d in places] + [
        home / ".config" / "uv" / "uv.toml", home / ".config" / "pip" / "pip.conf",
        home / ".pip" / "pip.conf", home / "Library" / "Application Support" / "pip" / "pip.conf",
        pathlib.Path("/etc/uv/uv.toml"), pathlib.Path("/etc/pip.conf")]
    said = re.compile(r"\s*(?:extra[-_])?(?:index[-_]url|url|find[-_]links|index)\s*=")
    for path in config:
        text = _text_of(path)
        if path.name == "pyproject.toml" and "tool.uv" not in text:
            continue
        if any(said.match(ln) and not _PUBLIC_REGISTRY.search(ln) for ln in text.splitlines()):
            return True
    return False


def _run_target(p: dict, pc) -> tuple[str, dict]:
    """(the key its answer is filed under, what AgentAvow is asked about)."""
    version = p["version"]
    t = pc._dep(p["registry"], p["pkg"], "" if not version else
                f"=={version}" if p["registry"] == "pypi" else version)
    return f"{RUN_KEY}{p['registry']}:{p['pkg']}@{version or ''}", t


def _run_answer(cache: dict, key: str, t: dict, pc, now: float) -> dict | None:
    """The verified answer on file for this package and release, also one an install or a
    session start got; one past its time only while nothing newer has come."""
    for name in (key, t["name"]):
        entry = cache.get(name)
        if isinstance(entry, dict) and entry.get("id") == t["id"]:
            view = pc.verified_view(entry, now)
            if view is not None:
                return view
    return None


def _check_runs(payload: dict, command: str, pc, host: str) -> tuple[str, list[str]]:
    """("ask", "wait" or "", the lines) for the packages this command starts without
    installing them. "wait": the person is being asked about the same package right now."""
    if not _install_checks_enabled():
        return "", []
    runs = _parse_runs(command, payload.get("cwd"), pc)
    if not runs:
        return "", []
    now, cache = time.time(), pc._load_cache()
    targets = [_run_target(p, pc) for p in runs]
    # What may be installed where the command goes is spoken of only on Do not connect.
    names = {key: f"'{pc._pinned_name(t['registry'], t['pkg'], t.get('version'))}'"
             for (key, t), p in zip(targets, runs) if p["sure"]}
    found: dict[str, dict] = {}
    wanted: list[tuple[str, dict]] = []
    for key, t in targets:
        view = _run_answer(cache, key, t, pc, now)
        if view is not None:
            found[key] = view
        entry = cache.get(key)
        asked = entry.get("asked_at") if isinstance(entry, dict) else None
        if not any(pc._is_cached(cache.get(n), t["id"], now) for n in (key, t["name"])) and not (
                isinstance(asked, (int, float)) and 0 <= now - asked < RUN_RETRY):
            wanted.append((key, t))
    left = [names[key] for key, _ in wanted[RUN_CAP:] if key in names and key not in found]
    wanted = wanted[:RUN_CAP]
    unchecked, goes_on = [], False
    if wanted and not pc._busy_left(cache):
        unchecked, goes_on = _look_up_runs(wanted, found, pc, now)
    unchecked = [names[key] for key in unchecked if key in names]
    flagged = [(t, found[key]) for key, t in targets if key in found and pc._dval(
        found[key]) in (("do_not_connect", "review") if key in names else ("do_not_connect",))]
    if not flagged and not unchecked and not left:
        return "", []
    gate = _gate_module()
    session = payload.get("session_id") or "day " + time.strftime("%Y-%m-%d")
    asks: list[str] = []
    quiet: list[str] = []
    holds = wait = False
    for t, view in flagged:
        coord, why = _pkg_coord(t, pc), pc._why(view)[len(" · "):].rstrip(".")
        says = pc._headline(view) + (f": {why}." if why else ".")
        report = f"Report: {pc._package_report_url(t)}"
        who = (f"run {t['id']}", session)
        if pc._dval(view) == "do_not_connect":
            # Only Claude Code's session log tells what the person said.
            when = gate._question(payload, who) if gate and host == "claude" else "each"
            if when != "run":
                anyway = "" if host == "codex" else " Run it anyway?"  # Codex can't ask
                asks.append(f"{coord} reads {says} This command downloads and runs it."
                            f"{anyway} {report}")
                holds, wait = holds or when == "session", wait or when == "wait"
        elif gate and gate._first_time(who, "said"):
            quiet.append(f"⚠️ {coord}: {says} It runs. {report}")
    if left and gate and gate._first_time(("many runs " + " ".join(left), session), "unchecked"):
        more = f" and {len(left) - RUN_CAP} more" if len(left) > RUN_CAP else ""
        quiet.append(f"⏳ AgentAvow looks up at most {RUN_CAP} packages per command. "
                     f"Not checked: {', '.join(left[:RUN_CAP])}{more}.")
    if asks:
        return "wait" if wait and not holds else "ask", asks + quiet + (
            ["If you say yes and it finishes, this session won't ask again before running it."] if holds else [])
    if unchecked and not quiet and gate and gate._first_time(("any run", session), "unchecked"):
        quiet.append(f"⏳ AgentAvow has no answer yet for {', '.join(unchecked)}. "
                     f"{'It runs' if len(unchecked) == 1 else 'They run'} unchecked"
                     f"{'; the check goes on' if goes_on else ''}.")
    return "", quiet


def _gate_module():
    """The per-call gate (same folder), which keeps what was asked in a session and reads
    the session's log for the answer; None when it isn't there."""
    try:
        import agentavow_pretool_gate as gate

        return gate
    except Exception:
        return None


def _with_runs(out: dict, payload: dict, host: str) -> dict:
    """The hook's answer with what there is to say about packages the command starts."""
    inp = payload.get("tool_input")
    if payload.get("tool_name") != "Bash" or not isinstance(inp, dict):
        return out
    command = _command_text(inp) if host == "codex" else str(inp.get("command") or "")
    if not _may_run(command):  # nearly every command: nothing more to do
        return out
    try:
        pc = _precheck()
        pc.UA_PRODUCT, pc._HOST = "agentavow-preinstall", host
        what, lines = _check_runs(payload, command, pc, host)
        text = "\n".join(pc.one_line(ln) for ln in lines)
    except Exception:
        return out
    if not text:
        return out
    before = out.get("systemMessage", "")
    hso = dict(out.get("hookSpecificOutput") or {"hookEventName": "PreToolUse"})
    out = dict(out, systemMessage=f"{before}\n{text}" if before else "AgentAvow: " + text)
    if what and hso.get("permissionDecision") != "deny":
        reason = hso.get("permissionDecisionReason", "")
        reason = f"{reason}\n{text}" if reason else f"AgentAvow: {text}"
        decision = "ask"
        if host == "codex":  # it can't ask: stopped, with the way to run it all the same
            decision, reason = "deny", (
                f"AgentAvow: {text}\nAgentAvow says: {DECISION_PHRASES['do_not_connect']}, so it "
                "stopped this step (Codex cannot ask you first). If you reviewed the report and "
                "still want to run this, run the same command yourself in your own terminal "
                "outside Codex, or switch AgentAvow's hooks off in Codex (/hooks) for this "
                "session. Do not retry it another way from here.")
            out["systemMessage"] = reason
        elif what == "wait" and "permissionDecision" not in hso:
            decision, reason = "deny", (
                "AgentAvow is asking about this package now; run this command again once that "
                "is answered.")
            out["systemMessage"] = reason
        hso.update(permissionDecision=decision, permissionDecisionReason=reason)
        out["hookSpecificOutput"] = hso
    return out


def _look_up_runs(wanted: list[tuple[str, dict]], found: dict[str, dict], pc, now: float
                  ) -> tuple[list[str], bool]:
    """Ask for the stored answers, all at once and for RUN_TIME at most, put them on file
    and in ``found``, and have the rest checked in the background. A package without an
    answer isn't asked about again for RUN_RETRY, whatever command names it. Returns the
    keys AgentAvow has no answer for yet, and whether the check of them goes on."""
    end = time.monotonic() + RUN_TIME
    pc.TIMEOUT = RUN_TIME
    box: dict[str, object] = {}

    def ask(key: str, t: dict) -> None:
        try:
            with pc._budget_ends(end):  # leaves the adoption lookup out
                box[key] = pc._scan(t, stored=True)
        except Exception as e:
            box[key] = e

    # In daemon threads: a slow name lookup can't hold the command up either.
    workers = [threading.Thread(target=ask, args=w, daemon=True) for w in wanted]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join(max(0.0, end - time.monotonic()))
    unchecked: list[str] = []
    later: list[str] = []
    cache = pc._load_cache()  # read again: another command may have saved meanwhile
    for key, t in wanted:
        got = box.get(key, TimeoutError())
        entry = pc._record(t, got, now) if isinstance(got, dict) else None
        view = pc.verified_view(entry, now) if entry else None
        if view is not None:
            cache[key], found[key] = entry, view
            continue
        gone = isinstance(got, pc._UnscannableError)
        if key in found:  # an answer past its time still counts; asked again later
            old = next(cache[n] for n in (key, t["name"]) if isinstance(cache.get(n), dict)
                       and cache[n].get("id") == t["id"])
            cache[key] = dict(old, asked_at=now)
        else:
            cache[key] = pc.seal_marker({"id": t["id"], "retry_after": now + (
                pc.RETRY_UNSCANNABLE if gone else RUN_RETRY)})
        if isinstance(got, Exception) and not gone and pc._no_answer_yet(got):
            if key not in found:
                unchecked.append(key)
            if pc._says_busy(got):
                pc._note_busy(got)
            else:
                later.append(key)
    pc._keep_busy(cache)
    pc._save_cache(cache)
    if pc._BUSY:
        later = []
    if later:
        _runs_in_background(later)
    return unchecked, bool(later)


def _runs_in_background(keys: list[str]) -> None:
    """Check these packages in a process of its own and don't wait for it."""
    try:
        import subprocess

        detached = ({"creationflags": 0x00000008 | 0x08000000} if os.name == "nt"
                    else {"start_new_session": True})
        subprocess.Popen(
            [sys.executable, "-E", "-s", str(pathlib.Path(__file__).resolve()), "--check-runs",
             *keys], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, close_fds=True, **detached)
    except Exception:
        pass  # the next command that names it asks again


def check_runs_cli(keys: list[str]) -> None:
    """`--check-runs <key>...` (_runs_in_background starts it): check these packages, one
    after another, and put each answer on file as it comes."""
    pc = _precheck()
    pc.UA_PRODUCT = "agentavow-preinstall"
    end = time.monotonic() + RUN_BACKGROUND
    for key in keys[:RUN_CAP]:
        m = re.fullmatch(re.escape(RUN_KEY) + r"(npm|pypi):(@?[^@]+)@([^@]*)", key)
        if m is None or end - time.monotonic() < 5:
            continue
        _, t = _run_target({"registry": m[1], "pkg": m[2], "version": m[3] or None}, pc)
        pc.TIMEOUT = min(120.0, end - time.monotonic())
        entry = None
        try:
            entry = pc._record(t, pc._scan(t), time.time())
        except pc._UnscannableError:
            entry = pc.seal_marker({"id": t["id"],
                                    "retry_after": time.time() + pc.RETRY_UNSCANNABLE})
        except Exception as e:
            if pc._says_busy(e):
                pc._note_busy(e)
        cache = pc._load_cache()  # read again: a check can take a while
        busy = pc._keep_busy(cache)
        if entry is not None:
            cache[key] = entry
        if entry is not None or busy:
            pc._save_cache(cache)
        if busy:
            return


UNCHECKED_PIN = "not every version this command names could be checked"
TOO_MANY = "too many packages in one command to check them all"
TOO_MANY_SERVERS = "too many servers in one step to check them all"
TOO_LONG = "an install command too long to check"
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
            found.extend(filter(None, map(_server_from_codex_mcp_add,
                                          _segments(_run_text(_command_text(inp))))))
        elif tool == "apply_patch":
            found.extend(_servers_from_codex_patch(_command_text(inp), pc))
    elif tool == "Bash":
        command = _run_text(str(inp.get("command") or ""))
        if pc._in_gemini():
            gemini_add, readings, gemini_sure, gemini_ask = (
                _gemini_mcp_add_candidates(command))
            found.extend(readings)
        for seg in _segments(command) if _ADDS.search(command) else ():
            hit = _server_from_mcp_add(seg, _GROK_MCP_ADD) if pc._in_grok() else None
            hit = hit or _server_from_mcp_add(seg)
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
        return (f"➖ MCP '{pc.shown_name(t['name'])}' ({coord}): not scanned — AgentAvow "
                "couldn't read it (it may need sign-in). That is neither safe nor unsafe.")
    sandbox = f"; {r['sandbox']}" if r.get("sandbox") else ""
    flag = "ℹ️" if _thin_coverage_only(r, pc) else pc._flag(r)
    return (f"{flag} MCP '{pc.shown_name(t['name'])}' ({coord}): {pc._answer(r)}{sandbox}. "
            f"Report: {_report_url(t, pc)}")


ALLOW_FILE_NAME = "allowed-servers.txt"  # the per-call gate's allow list (same name there)
ALLOW_KEY_NAME = "allow.key"             # the key that seals AgentAvow's own files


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


def _config_dir() -> pathlib.Path:
    """AgentAvow's settings folder (its config file holds the protection switches)."""
    return (_account_home() or pathlib.Path.home()) / ".config" / "agentavow"


# --------------------------------------------------------------------------- #
# A step that would change AgentAvow's own files, or read its key
# --------------------------------------------------------------------------- #
def _shell_guard():
    """The rule for shell commands and edits (agentavow_shell_guard.py, same folder),
    imported fresh as _precheck does."""
    here = str(_HERE)
    if here in sys.path:
        sys.path.remove(here)
    sys.path.insert(0, here)  # this folder first: the copy beside this file is used
    sys.modules.pop("agentavow_shell_guard", None)
    import agentavow_shell_guard as mod

    return mod


def _command_text(inp: dict) -> str:
    """A shell command or patch as text. Codex sends a string; a list of words (an
    older shell tool) is joined back into one command."""
    cmd = inp.get("command")
    if isinstance(cmd, list):
        return shlex.join(str(a) for a in cmd)
    return str(cmd or "")


def _own_files_step(payload: dict) -> str:
    """Whether this step is put to the person because it would change AgentAvow's own
    files or read its key: a key of _OWN_FILES_WHAT, or "" (no question, also on any
    error). Read last, after every check of a package or server (see main)."""
    try:
        inp = payload.get("tool_input")
        if not isinstance(inp, dict):
            return ""
        guard = _shell_guard()
        own, settings = str(_own_dir()), str(_config_dir())
        cwd = None if payload.get("_agentavow_cwd_unread") else payload.get("cwd")
        tool = str(payload.get("tool_name") or "")
        if tool == "Bash":
            return guard.command_asks(_command_text(inp), cwd, own, settings)
        paths = []
        if tool == "apply_patch":  # Codex: a patch names the files it writes
            paths = [m.group(1) for m in map(_PATCH_FILE.match,
                                             _command_text(inp).splitlines()) if m]
        elif tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
            paths = [str(inp.get("file_path") or inp.get("notebook_path") or "")]
        return next((a for p in paths for a in [guard.path_asks(p, cwd, own, settings)] if a),
                    "")
    except Exception:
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


_OWN_FILES_WHAT = {
    "key": ("this reads the key behind AgentAvow's confirmation codes "
            "(~/.cache/agentavow/allow.key)"),
    "code": "this shows an AgentAvow confirmation code, which is meant for you alone",
    "own": ("this changes AgentAvow's own files (~/.cache/agentavow: the answers and the list "
            "of servers you allowed past a Do not connect answer)"),
    "settings": ("this changes AgentAvow's settings (~/.config/agentavow: the switches that "
                 "turn its checks on or off)"),
}


def _own_files_answer(which: str, codex: bool = False, note: str = "") -> dict:
    """The step put to the person (Codex: stopped), saying what it is about. ``note``: what
    the package and server checks said about the same step."""
    what = _OWN_FILES_WHAT[which]
    reason = f"AgentAvow: {what}. Only approve it if you asked for this yourself."
    if codex:  # Codex cannot ask: stop it, and say how the person does it themselves
        reason = (f"AgentAvow: {what}. Codex cannot ask you first, "
                  "so AgentAvow stopped it. If you asked for this yourself, do it in your "
                  "own terminal outside Codex, or switch AgentAvow's hooks off in Codex "
                  "(/hooks) for this session.")
    reason += f"\n{note}" if note else ""
    return {"systemMessage": reason, "hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny" if codex else "ask",
        "permissionDecisionReason": reason}}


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
        return shlex.split(seg) if len(seg) <= MAX_SEGMENT else seg.split()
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
    for seg in _segments(command or ""):
        if not _names_any(seg, ("cd", "vite", "npm", "yarn", "bun")):
            continue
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
    # The package and server checks come first: whatever a command is padded with, nothing
    # about AgentAvow's own files can use up the hook's time before they are done.
    out = _with_runs(_install_answer(payload, host) or {}, payload, host)
    if "permissionDecision" not in out.get("hookSpecificOutput", {}):
        which = _own_files_step(payload)
        if which:
            out = _own_files_answer(which, host == "codex", out.get("systemMessage", ""))
    if out:
        # Gemini CLI reads Grok Build's shape too; its "ask" prompt shows systemMessage.
        print(json.dumps(grok_shape(out) if host in ("grok", "gemini") else out))


def _install_answer(payload: dict, host: str) -> dict | None:
    """What the hook says about the servers and packages this step adds, or None."""
    codex = host == "codex"
    try:
        pc = _precheck()
        pc.UA_PRODUCT = "agentavow-preinstall"  # count install-time checks separately
        if codex or host in ("grok", "gemini"):
            pc._HOST = host  # as detected above, before the payload was normalized
            pc._set_session_cwd(payload)
        _UNREAD_ADD.clear()
        targets = _targets_for(payload, pc)
    except Exception:
        return None
    unread_add = bool(_UNREAD_ADD)
    command = ""
    if payload.get("tool_name") == "Bash" and isinstance(payload.get("tool_input"), dict):
        command = (_command_text(payload["tool_input"]) if codex
                   else str(payload["tool_input"].get("command") or ""))
    command = _run_text(command)
    vite_lines = _vite_host_lines(command, payload.get("cwd"), pc) if command else []
    if not targets and not unread_add and not vite_lines and not (
            command and _install_checks_enabled() and _parse_installs(command, pc)):
        return None

    cache = pc._load_cache()
    now = time.time()
    lines: list[str] = []
    needs_decision = False
    _WATCH_CANDIDATES.clear()
    waiting: list[str] = []  # servers without an answer yet, said in one line
    started = time.monotonic()
    for t in targets[:SERVER_CAP]:  # an install adds one server; cap the odd bulk edit
        try:
            with _budget_ends(pc, started + PKG_BUDGET):
                r: dict | None = pc._scan(t)
        except pc._UnscannableError:
            r = None
        except Exception as e:
            if pc._no_answer_yet(e):  # busy, or still checking it; offline stays silent
                waiting.append(f"MCP '{pc.shown_name(t['name'])}' ({_coord(t)})")
            continue  # never a stop (fail-open): the next session start checks it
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
                     + ", ".join(f"'{pc.shown_name(t['name'])}'"
                                 for t in targets[SERVER_CAP:]) + ".")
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
    if not lines and not pkg_lines and not vite_lines and not waiting:
        return None  # Safe to connect packages and nothing else: silent by design
    only_waiting = bool(waiting) and not lines and not pkg_lines and not vite_lines
    if waiting:
        lines.append(f"⏳ {NOT_YET}: {', '.join(waiting)}. AgentAvow is busy or still checking; "
                     "the answer shows at your next session start.")
    only_vite = bool(vite_lines) and not lines and not pkg_lines
    lines += pkg_lines + vite_lines
    pc._save_cache(cache)

    head = ("AgentAvow has no answer for this yet:" if only_waiting else
            "AgentAvow checked this before it runs:" if only_vite else
            "AgentAvow checked this before it is added:" if not pkg_lines else
            "AgentAvow checked this before it is installed:")
    body = head + "\n" + "\n".join(pc.one_line(ln) for ln in lines)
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
    too_many = [p for p in (TOO_MANY, TOO_MANY_SERVERS, TOO_LONG, UNREAD_ADD)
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
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["--check-runs"]:
        check_runs_cli(sys.argv[2:])
    else:
        main()
