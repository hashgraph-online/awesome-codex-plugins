#!/usr/bin/env python3
"""AgentAvow install-time check — grades an MCP server BEFORE it is added. Warn-only,
fail-open, deterministic.

The scan-before-connect skill asks Claude to scan a tool before installing it, but a
skill fires on intent and can be skipped. This PreToolUse hook does not depend on
intent: it watches the two ways an MCP server actually gets added in Claude Code —
a ``claude mcp add`` / ``claude mcp add-json`` command (Bash) and a write to a
``.mcp.json`` file (Write / Edit / MultiEdit) — grades the server through the public
scan API, and puts the answer where the person sees it. Each line leads with one of
three answers and its reason — "Safe to connect", "Review before you connect" or "Do
not connect" — then the 0-100 score (" · Certified" when the tool carries the mark):

  • Do not connect  -> permissionDecision "ask": Claude Code shows the answer as the
                       reason and the person decides. The install is never denied.
  • everything else (Safe to connect; Review before you connect, including thin
    coverage on a small server; not scannable)
                    -> a one-line systemMessage and the command proceeds as normal (the
                       hook never grants permission, so Claude Code's own prompt, if
                       any, still runs). Review is a note, never a prompt: a legitimate
                       server with little to inspect must not get the prompt a poisoned
                       one gets.
                       A Review whose only reason is too little code to check, or
                       code shipped as a few large bundled files (the API's
                       review_kind "thin_coverage"), reads as a quiet ℹ️ note.
  • anything else   -> silent, exit 0 (fail-open). A hook bug can never block a command.

A command that names AgentAvow's own folder (~/.cache/agentavow: the grades, the
per-call gate's allow list and the key behind its confirmation codes), or a write into
that folder, always asks the person first. That is a second line of defence: an allow
line only counts with a code the gate shows the person alone, so a line Claude writes
allows nothing however it reaches the file.

The graded server is written to the same cache the session-start hook reads, so it is
not reported a second time at the next session start. Reuses the precheck's target
resolution and scan code (same file, same directory) so the two never disagree.

In Codex (which runs this same plugin's hooks): servers are added with
``codex mcp add <name> --url <url>`` or ``codex mcp add <name> -- <command…>`` (its shell
tool reaches hooks as "Bash"), or written into a config.toml ``[mcp_servers.<name>]``
table (its apply_patch tool, which the Write|Edit matcher selects). A Codex hook cannot
ask, so Do not connect is a deny whose reason says what was found, links the report and
says how to go ahead anyway; a step that names AgentAvow's own files is a deny too.
Review, Safe and not-scannable stay notes, exactly as in Claude Code. Claude Code's
output is unchanged (tests/test_agentavow_claude_pins.py).

In Grok Build (which also runs this plugin's hooks): its shell tool
(run_terminal_command) and edit tools (write, search_replace) are read as Bash, Write and
Edit; ``grok mcp add`` is read like ``claude mcp add``, and a write to a
``.grok/config.toml`` is read for ``[mcp_servers.<name>]`` tables. Grok Build can ask,
so the answers are Claude Code's, sent in Grok's shape (top-level decision and reason).
"""
from __future__ import annotations

import fnmatch
import importlib.util
import json
import os
import pathlib
import re
import shlex
import sys
import time
import urllib.error

__version__ = "0.1.64"

TIMEOUT = 12  # seconds per scan: an install is rare, so a slower fresh scan is fine
_HERE = pathlib.Path(__file__).resolve().parent

# Package installs (npm / pnpm / yarn / bun / pip / uv / pipx / poetry). Quiet by design:
# Safe is silent, a deprecated package gets a plain "deprecated" note (not a security
# finding), Review is a one-line note and the install goes ahead, Do not connect asks.
# Stored grades first so an install is not held up; one bounded fresh scan at most;
# anything slow, unknown or unscannable stays silent (fail-open).
INSTALL_ENV = "AGENTAVOW_INSTALL_CHECKS"  # "off" disables package-install checks
PKG_CAP = 5            # packages checked per command (more: the person is asked)
SERVER_CAP = 3         # servers checked per step (more: the person is asked)
PKG_BUDGET = 14.0      # seconds for all package lookups in one command (hook timeout 20)
FRESH_MAX = 1          # fresh scans per command for a package with no stored grade
STATS_KEY = "install_checks"  # counter in the cache's meta entry, read at session start


def _precheck():
    """The session-start hook's module (same directory), loaded by path so this works
    both as a plugin (scripts/) and as the manual copy (~/.claude/hooks/)."""
    spec = importlib.util.spec_from_file_location(
        "agentavow_precheck", _HERE / "agentavow_precheck.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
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


def _server_from_mcp_add(command: str, pattern: re.Pattern = _MCP_ADD
                         ) -> tuple[str, dict] | None:
    """``claude mcp add [flags] <name> <url-or-command> [args…]`` or
    ``claude mcp add-json <name> '<json>'`` -> (name, config) in the mcpServers shape
    the precheck already understands. None when the command is something else.
    ``pattern``: _GROK_MCP_ADD reads Grok Build's `grok mcp add` the same way."""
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
            if a in ("-s", "--scope", "-t", "--transport", "-e", "--env", "-H", "--header"):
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


def _servers_from_mcp_json(text: str) -> list[tuple[str, dict]]:
    """Every mcpServers entry in a (possibly partial) .mcp.json write. A partial edit
    that is not valid JSON on its own is wrapped and retried; unparseable -> []."""
    for candidate in (text, "{" + text + "}", "{" + text.rstrip().rstrip(",") + "}"):
        try:
            data = json.loads(candidate)
        except ValueError:
            continue
        if not isinstance(data, dict):
            continue
        servers = data.get("mcpServers")
        if not isinstance(servers, dict):
            servers = data if all(isinstance(v, dict) and ("url" in v or "command" in v)
                                  for v in data.values()) and data else {}
        return [(k, v) for k, v in servers.items() if isinstance(v, dict)]
    return []


def _install_checks_enabled() -> bool:
    import os
    return os.environ.get(INSTALL_ENV, "").strip().lower() not in ("off", "0", "false", "no")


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
    target is what is returned and graded, never the alias name."""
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
        return None  # owner/repo GitHub shorthand: no registry grade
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
# npm registry / PyPI. AgentAvow grades the public package, which may not be the one a
# private or extra index serves under the same name, so such a package is named as not
# checked rather than graded as if it came from the public registry.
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
    """Review only because the maintainer deprecated it — a maintenance signal, not a
    security finding (Kenne, 2026-10-14): worded as "deprecated" at install time."""
    return (r.get("decision") == "review" and bool(r.get("deprecated"))
            and not int(r.get("blocking") or 0) and not int(r.get("advisories") or 0)
            and "deprecat" in str(r.get("decision_reason") or "").lower())


# Coverage gaps a package author can cause on purpose (pad a file past the read cap, ship
# thousands of files so the payload falls past the unpack budget): a Safe answer with one
# of these says, in one quiet line, that part of the package was not read.
_CHEAP_GAPS = frozenset({"oversized_files", "package_skipped"})


def _pkg_coord(t: dict, pc) -> str:
    """"npm package 'name'", or "npm package 'name@1.2.3'" for an exact pin."""
    name = pc._pinned_name(t["registry"], t["pkg"], t.get("version"))
    return f"{t['registry']} package '{name}'"


def _package_line(t: dict, r: dict, pc) -> str | None:
    """The one line for a package install, or None when there is nothing to say (Safe,
    with everything read)."""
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
    """A package AgentAvow could not grade: said once, so silence never reads as clean."""
    coord = _pkg_coord(t, pc)
    if busy:
        return (f"❔ {coord}: not checked (AgentAvow is busy right now). "
                "The install goes ahead.")
    why = " ".join(reason.split())[:120]
    why = "" if why.isdigit() else why
    return (f"❔ {coord}: not checked — AgentAvow couldn't grade it"
            f"{f' ({why})' if why else ''}. The install goes ahead.")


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
    # No grade yet although AgentAvow is answering: queued with the one fresh scan already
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
        # A stored grade counts only when its signed attestation verifies for this
        # package (``_is_cached``); its decision and score come from the signed payload.
        # A record with no signature, a bad one or one for another package is graded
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
                r = pc._scan(t, stored=True)
                reachable = True
            except pc._QueuedError:
                # Never graded: one bounded fresh scan. Without one it is not checked yet,
                # and that is put to the person (AgentAvow answered, so it is reachable).
                reachable = True
                left = PKG_BUDGET - (time.monotonic() - started)
                if fresh >= FRESH_MAX or left <= 3:
                    not_yet.append(shown)
                    continue
                fresh += 1
                pc.TIMEOUT = min(TIMEOUT, left)
                try:
                    r = pc._scan(t)
                except pc._UnscannableError as e:
                    lines.append(_not_graded_line(t, str(e), pc))
                    continue
                except (pc._QueuedError, TimeoutError):  # TimeoutError: a read timeout
                    # AgentAvow answered (202) and is scanning it, but the scan did not
                    # finish in time: not checked yet, put to the person. A retry in a
                    # minute or two finds the stored grade.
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
                      "again in a minute or two and it will have a grade.")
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
        lines.append(f"❔ {NOT_YET}: {', '.join(not_yet)} — AgentAvow has no grade for "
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
NOT_YET_SAID = "not every package in this command has a grade yet"
_RETRY: list[str] = []  # how to go ahead once a not-yet-checked package has its grade


def _other_index_line(t: dict, pc) -> str:
    """A package installed from a registry or index other than the public one."""
    index = "registry" if t["registry"] == "npm" else "package index"
    public = "npm registry" if t["registry"] == "npm" else "PyPI"
    return (f"❔ {_pkg_coord(t, pc)}: not checked — this command installs it from another "
            f"{index}, and AgentAvow grades the package on the public {public}, which may "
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
        hit = hit or _server_from_mcp_add(command)
        if hit:
            found.append(hit)
    elif tool in ("Write", "Edit", "MultiEdit"):
        path = str(inp.get("file_path") or "")
        grok_toml = pc._in_grok() and path.replace("\\", "/").endswith(".grok/config.toml")
        if not path.endswith(".mcp.json") and not grok_toml:
            return []
        texts = [str(inp.get("content") or ""), str(inp.get("new_string") or "")]
        for e in inp.get("edits") or []:
            if isinstance(e, dict):
                texts.append(str(e.get("new_string") or ""))
        for t in texts:
            if t and grok_toml:  # Grok Build's own config: [mcp_servers.<name>] tables
                servers = (pc._codex_server_map(pc._toml_load(t))
                           or pc._codex_server_map(pc._mini_toml(t)))
                found.extend(servers.items())
            elif t:
                found.extend(_servers_from_mcp_json(t))
    out: list[dict] = []
    for name, cfg in found:
        t = pc._resolve_target(name, cfg)
        if t and t.get("kind") in ("mcp", "package"):
            out.append(t)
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
# The same Review when the few files read include ones over 500 KB read only in part
# (0.1.57): verdict.BUNDLED_REASON_PREFIX.
BUNDLED_REASON_PREFIX = "code ships as a few large bundled files"


def _thin_coverage_only(r: dict | None, pc) -> bool:
    """Review only because too little code was read, or because the code ships as a few
    large bundled files read only in part (the API's ``review_kind`` "thin_coverage",
    Kenne 2026-12-04): a quiet note at install time, never a prompt.
    Any other Review keeps its warning line."""
    # The unsigned class counts only beside the signed reason the API builds for that
    # Review (src/scanner/verdict.py THIN_REASON_PREFIX, "too little code to check: …", or
    # BUNDLED_REASON_PREFIX, "code ships as a few large bundled files: …"), so a Review
    # with any other reason can never read as a quiet note.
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


def _own_dir() -> pathlib.Path:
    return pathlib.Path.home() / ".cache" / "agentavow"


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
    starts = {m.start() for m in _HEREDOC_PARTS.finditer(command)}
    if any(m.start() not in starts for m in _HEREDOC_START.finditer(command)):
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


def _other_agentavow_dirs(text: str, cwd: object = None, masked: _Masked | None = None,
                          plain_cd: bool = False) -> str:
    """``text`` with each ``<parent>/agentavow`` segment blanked out when that parent is
    a plain folder whose real path is not the cache folder's parent (a checkout of this
    repo at ~/projects/AgentAvow, the plugin's install folder), so it counts neither as
    a path into AgentAvow's folder nor as a standalone name. Case is kept so the real
    path can be resolved. ``masked``, when given, is ``text`` as
    :func:`_quoted_spaces_masked` reads it (same length): a quoted absolute path with a
    space in it ("/x/Mobile Documents/AgentAvow") is then judged as one word."""
    if masked is not None and len(masked[0]) != len(text):
        masked = None
    if _MAKES_LINK.search(text):
        return text
    has_cd = bool(_CD_WORD.search(text.lower()))
    sets_home = bool(re.search(r"\bhome=", text, re.IGNORECASE))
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
        if _KEEP_PARENT.search(parent.lower()):
            return m.group(0)
        start = m.start(1)
        while start > 0 and not text[start - 1].isspace() and text[start - 1] not in _TOKEN_STOP:
            start -= 1
        prefix = text[start:m.end(1)]
        qword = _masked_word(masked, m.end(1))
        kept = could_be_cache_parent(prefix) or (
            qword is not None and qword != prefix and could_be_cache_parent(qword))
        if kept and not _quoted_word_rules_out(masked, m.end(1), cwd, sets_home):
            return m.group(0)
        whole = m.start(1)
        while whole > 0 and not text[whole - 1].isspace():
            whole -= 1
        if whole < start and _literally_cache_parent(text[whole:m.end(1)], cwd, sets_home):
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


def _shell_names_own_files(command: str, cwd: object = None) -> bool:
    """Whether a shell command names AgentAvow's cache folder as a path or one of its
    files by name, in any of the spellings a person or a script would use: ~ / $HOME /
    ${HOME} / expanduser / XDG_CACHE_HOME, quotes or backslashes inside a word, `cd`
    into the folder, a glob over ~/.cache. Our own repo and package names
    (AgentAvow/AgentAvow, agentavow-trust, agentavow_precheck) do not count, and
    neither does a folder named AgentAvow anywhere but the cache folder: the test is
    where a folder sits (its parent, or the working directory for a relative `cd`),
    never what a checkout or worktree is called."""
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
    t = _other_agentavow_dirs(_REPO_SLUG_ANY_CASE.sub("", raw), cwd,
                              _masked_without_slugs(command), plain_cd).lower()
    if _PATH_PART.search(t):  # .../agentavow as a folder, however the rest is spelled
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
                                  _masked_without_slugs(stripped), plain_cd).lower()
        if _STANDALONE.search(u):
            return True
    return False


_PRINT_CMD = re.compile(r"^\s*(?:builtin\s+|command\s+)?(?:echo|printf)\b")
_REDIRECT_TARGET = re.compile(r"\d*>>?\|?\s*(\S+)")


# A here-document in parts: the `<<WORD` and the rest of its line, then the body.
_HEREDOC_PARTS = re.compile(
    r"(<<-?[ \t]*\\?(['\"]?)(\w+)\2[^\n]*)\n.*?\n[ \t]*\3[ \t]*(?=\n|$)", re.S)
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
    """The command with every here-document body removed (the `<<WORD` lines stay)."""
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
    redirects and pipes, always stays."""
    return _HEREDOC_PARTS.sub(
        lambda m: m.group(0) if (_heredoc_feeds_interpreter(command, m)
                                 or _heredoc_written_then_run(command, m))
        else m.group(1) + " ",
        command)


def _shell_parts(text: str) -> tuple[list[str], list[str]]:
    """Split shell text into simple commands at ; && || | & and newlines, never inside
    quotes, `$(...)` or backticks; and list the outermost `$(...)` / backtick bodies.
    Single quotes are literal, so nothing in them is a substitution."""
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
    return segs, subs


def _strip_prose(command: str) -> str:
    """The command without text it only prints: the bodies of here-documents fed to a
    non-interpreter, and the words of an echo or printf (unless printed into a file the
    same command runs). Their redirect targets are kept
    (they are paths), and so is every `$(...)` or backtick substitution inside them, nested
    ones too, since it runs as a command before anything is printed."""
    segs, _ = _shell_parts(_drop_text_heredocs(command))
    tmp = None
    cwd, stack = None, []
    out = []
    for seg in segs:
        here, cwd = cwd, _cwd_step(seg, cwd, stack)
        if _PRINT_CMD.match(seg):
            _, subs = _shell_parts(seg)
            bare = seg
            for sub in subs:
                bare = bare.replace(sub, " ")
            targets = [m.group(1) for m in _REDIRECT_TARGET.finditer(bare)]
            if targets:
                tmp = _tmpdir_is_tmp(_bodies_dropped(command)) if tmp is None else tmp
                if _runs_written({_where(t, here, tmp) for t in targets}, command):
                    out.append(seg)  # printed into a file this command runs: a script
                    continue
            seg = " ".join(targets + [_strip_prose(sub) for sub in subs])
        out.append(seg)
    return " ".join(out)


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
        if len(last) > _MAX_NAME or (
                last and any(fnmatch.fnmatchcase(n, last) for n in _OWN_FILE_NAMES)):
            return True
    return False


def _path_in_own_dir(raw: str, cwd: object) -> bool:
    """Whether a file path lands in AgentAvow's folder, symlinks resolved."""
    if not raw:
        return False
    if _shell_names_own_files(raw):
        return True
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


def _ask_about_allow_list(codex: bool = False, grok: bool = False) -> None:
    reason = ("AgentAvow: this reads or changes AgentAvow's own files (~/.cache/agentavow: "
              "the grades, the list of servers you allowed past a Do not connect answer, "
              "and the key behind its confirmation codes). Only approve it if you asked "
              "for this yourself.")
    if codex:  # Codex cannot ask: stop it, and say how the person does it themselves
        reason = ("AgentAvow: this reads or changes AgentAvow's own files (~/.cache/agentavow: "
                  "the grades, the list of servers you allowed past a Do not connect answer, "
                  "and the key behind its confirmation codes). Codex cannot ask you first, "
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


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return
    if not isinstance(payload, dict):
        return
    try:
        host = _precheck().detect_host(payload)
        if host == "grok":  # camelCase keys and Grok's own tool names, as Claude's
            payload = _precheck().normalize_payload(payload, host)
    except Exception:
        host = "claude"
        if "hookEventName" in payload:
            return  # fail-open: a Grok Build payload that could not be read
    if payload.get("hook_event_name") not in (None, "PreToolUse"):
        return
    codex = host == "codex"
    try:
        if _touches_own_files(payload):
            _ask_about_allow_list(codex, grok=host == "grok")
            return
    except Exception:
        pass
    try:
        pc = _precheck()
        pc.UA_PRODUCT = "agentavow-preinstall"  # count install-time checks separately
        if codex or host == "grok":
            pc._set_host(payload)
            pc._set_session_cwd(payload)
        targets = _targets_for(payload, pc)
    except Exception:
        return
    command = ""
    if payload.get("tool_name") == "Bash" and isinstance(payload.get("tool_input"), dict):
        command = (_command_text(payload["tool_input"]) if codex
                   else str(payload["tool_input"].get("command") or ""))
    if not targets and not (command and _install_checks_enabled()
                            and _package_installs(command, pc)):
        return

    cache = pc._load_cache()
    now = time.time()
    lines: list[str] = []
    needs_decision = False
    for t in targets[:SERVER_CAP]:  # an install adds one server; cap the odd bulk edit
        try:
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
        needs_decision = needs_decision or _needs_decision(r)
    if len(targets) > SERVER_CAP:  # never silent about the servers past the cap
        needs_decision = True
        lines.append(f"❔ {TOO_MANY_SERVERS}: AgentAvow checks the "
                     f"first {SERVER_CAP} servers added; not checked: "
                     + ", ".join(f"'{t['name']}'" for t in targets[SERVER_CAP:]) + ".")

    pkg_lines: list[str] = []
    if command:
        pkg_lines, pkg_needs, checked = _check_packages(command, pc, cache, now)
        needs_decision = needs_decision or pkg_needs
        # A partial-read note (ℹ️) or a "not checked" line (❔) is not a flagged package.
        _bump_stats(cache, pc, checked,
                    sum(1 for ln in pkg_lines if not ln.startswith(("ℹ️", "❔"))), now)
        if checked:
            pc._save_cache(cache)
    if not lines and not pkg_lines:
        return  # Safe packages and nothing else: silent by design
    lines += pkg_lines
    pc._save_cache(cache)

    head = ("AgentAvow checked this before it is added:" if not pkg_lines else
            "AgentAvow checked this before it is installed:")
    body = head + "\n" + "\n".join(lines)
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
    too_many = [p for p in (TOO_MANY, TOO_MANY_SERVERS) if any(p in ln for ln in lines)]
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
    print(json.dumps(grok_shape(out) if host == "grok" else out))


if __name__ == "__main__":
    main()
