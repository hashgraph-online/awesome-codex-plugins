#!/usr/bin/env python3
"""Standup engine, one day: commits + Claude Code token usage for a work unit.

A "work unit" is resolved from (in priority order) explicit flags, a named unit
in units.json, then sensible defaults (current worktree + current branch + today).

Token usage is read from Claude Code session transcripts under
~/.claude/projects/<slug>/**/*.jsonl. Every usage-bearing entry carries `cwd`,
`gitBranch`, `timestamp`, `model`, and `usage`, so attribution is exact:
filter by worktree path (cwd) and/or branch (gitBranch), bucketed by local date.

Commits come from `git log` in the worktree. Token attribution is by
worktree+branch (NOT by commit), so it also counts exploration that produced no
commit, which is what an honest standup wants.

Cost is an ESTIMATE from an editable price table (pricing.json) and is labelled
as such — never quote it as billed cost.
"""

from __future__ import annotations

import argparse
import contextlib
import bisect
import collections
import datetime as dt
import glob
import functools
import itertools
import json
import marshal
import multiprocessing
import os
import hashlib
import shutil
import re
import sqlite3
import subprocess
import sys
import tempfile
import zlib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

try:
    import fcntl
except ImportError:  # Windows: no lock, the rename still keeps each file whole.
    fcntl = None

HOME = os.path.expanduser("~")
# Claude Code's own folder; CLAUDE_CONFIG_DIR moves it.
CLAUDE_DIR = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(HOME, ".claude")
PROJECTS_DIR = os.path.join(CLAUDE_DIR, "projects")
CLAUDE_HISTORY = os.path.join(CLAUDE_DIR, "history.jsonl")
CODEX_DIR = os.path.join(HOME, ".codex")
# Grok CLI (xAI): a folder per session, with its messages and per-turn tokens.
GROK_DIR = os.path.join(HOME, ".grok")
GROK_SESSIONS_DIR = os.path.join(GROK_DIR, "sessions")
# Agents read by read_other_agents(), with tokens: real ones where the agent
# records them, estimated from text length where it does not (Cursor's editor).
GEMINI_DIR = os.path.join(HOME, ".gemini")
OPENCODE_DB = os.path.join(HOME, ".local", "share", "opencode", "opencode.db")
CURSOR_DB = os.path.join(HOME, "Library", "Application Support", "Cursor", "User",
                         "globalStorage", "state.vscdb")
CURSOR_DB_LINUX = os.path.join(HOME, ".config", "Cursor", "User", "globalStorage", "state.vscdb")
# Agent orchestrators (T3 Code, Superconductor and super.engineering, Conductor)
# check worktrees out OUTSIDE the repo tree, so Claude/Codex/Grok run there record an
# external cwd shaped like <root>/<repo>/<slug>[/subdir]. normalize_cwd() maps those
# back to the real repo, so worktree-based agent work is attributed to the repo it
# belongs to. A worktree from any other tool is found by its .git file while it
# still exists; these roots also catch the ones already deleted. Extend via
# config.json {"worktree_roots": [...], "oneshot_roots": [...]}.
WORKTREE_ROOTS_DEFAULT = [
    os.path.join(HOME, ".t3", "worktrees"),               # T3 Code
    os.path.join(HOME, ".superconductor", "worktrees"),   # Superconductor, super.engineering
    os.path.join(HOME, "conductor", "workspaces"),        # Conductor.app
    os.path.join(HOME, ".codex", "worktrees"),            # Codex app
    os.path.join(HOME, ".cursor", "worktrees"),           # Cursor agents
    os.path.join(HOME, ".windsurf", "worktrees"),         # Windsurf
    os.path.join(HOME, ".claude-squad", "worktrees"),     # Claude Squad
    os.path.join(HOME, ".superset", "worktrees"),         # Superset
    os.path.join(HOME, "emdash", "worktrees"),            # Emdash
    os.path.join(HOME, "emdash-worktrees"),
    os.path.join(HOME, ".local", "share", "uzi", "worktrees"),  # uzi
    os.path.join(HOME, ".mux", "src"),                    # Mux
    os.path.join(HOME, "jean"),                           # Jean
    os.path.join(tempfile.gettempdir(), "vibe-kanban", "worktrees"),  # Vibe Kanban (macOS)
    "/var/tmp/vibe-kanban/worktrees",                     # Vibe Kanban (Linux)
]
# Tools that keep worktrees inside or beside the repo (Claude Code's .claude/worktrees,
# Gemini's .gemini/worktrees, Hermes and Agent Deck's .worktrees, Crystal's worktrees/)
# need no root: the path already starts with the repo. Nimbalyst's sibling
# <project>_worktrees/<name> is mapped back to <project> in normalize_cwd().
# Throwaway runs that aren't a repo checkout; attributed to the dev root.
ONESHOT_ROOTS_DEFAULT = [
    os.path.join(HOME, ".superconductor", "one-shot"),    # /<name>/... (no repo)
]
# Mutable copies; resolve_unit() may override them from config.json.
WORKTREE_ROOTS = list(WORKTREE_ROOTS_DEFAULT)
ONESHOT_ROOTS = list(ONESHOT_ROOTS_DEFAULT)
# Claude Cowork (local agent mode) persists each VM's Claude Code transcript to
# the host under these roots, in the standard transcript format.
COWORK_ROOTS = (
    os.path.join(HOME, "Library", "Application Support", "Claude", "local-agent-mode-sessions"),
    os.path.join(HOME, "Library", "Application Support", "Claude", "claude-code-sessions"),
)
SKILL_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_DIR = os.path.join(CLAUDE_DIR, "standup")

# How an agent signs work it did away from this machine's session logs (cloud
# agents, bots, another computer). "authors": text in a commit's author or
# Co-authored-by line ("Name <email>"). "branches": the branch prefix its pull
# requests use. "logins": its GitHub account. Add your own in config.json
# {"agents": {"Hermes": {"authors": ["hermes@my.vps"], "branches": ["hermes/"]}}}.
AGENT_IDS_DEFAULT = {
    "Claude": {"authors": ["noreply@anthropic.com"], "branches": ["claude/"],
               "logins": ["claude"]},
    "Cursor": {"authors": ["cursoragent@cursor.com"], "branches": ["cursor/"],
               "logins": ["cursor"]},
    "Codex": {"authors": ["codex@openai.com"], "branches": ["codex/"],
              "logins": ["chatgpt-codex-connector"]},
    "Copilot": {"authors": ["Copilot@users.noreply.github.com", "copilot-swe-agent"],
                "branches": ["copilot/"], "logins": ["Copilot", "copilot-swe-agent"]},
    "Jules": {"authors": ["google-labs-jules"], "branches": [],
              "logins": ["google-labs-jules"]},
    "Devin": {"authors": ["devin-ai-integration"], "branches": ["devin/"],
              "logins": ["devin-ai-integration"]},
}
AGENT_IDS = dict(AGENT_IDS_DEFAULT)  # resolve_unit() adds config.json "agents"


def agent_named(text: str) -> str | None:
    """The agent whose author text appears in `text` ("Name <email>"), if any."""
    low = (text or "").lower()
    for name, ids in AGENT_IDS.items():
        if any(a.lower() in low for a in ids.get("authors") or []):
            return name
    return None

# Where real repos live, so an orchestrator worktree <repo> can be resolved to a
# real checkout AND so an aggregate can auto-discover repos (incl. brand-new ones).
# Default: whichever common code folders exist. Set it explicitly in config.json
# {"dev_roots": [...], "personal": [...]}.
_DEV_ROOT_CANDIDATES = ("development", "dev", "code", "projects", "src", "repos",
                        "Developer", "workspace")
DEV_ROOTS_DEFAULT = ([p for p in (os.path.join(HOME, n) for n in _DEV_ROOT_CANDIDATES)
                      if os.path.isdir(p)]
                     or [os.path.join(HOME, "development")])
# Personal projects (repo names): kept OUT of work totals and shown as a separate
# line, but still fully reported when explicitly targeted (--unit / --path).
# None by default; list them in config.json's "personal".
PERSONAL_DEFAULT: list = []

# USD per 1M tokens: each vendor's API list price, standard tier, read on
# PRICES_AS_OF from the vendor's own pricing page. One row per MODEL, because
# prices differ inside a family (Opus 5.5 is $4 in, Opus 5 is $5).
#
# Anthropic: cache writes bill at 1.25x input (5 minutes) and 2x (1 hour);
# cache reads at 0.1x unless the model lists its own rate.
# Google, OpenAI, xAI and Cursor charge nothing extra to write the cache
# (OpenAI's 30-minute and 12-hour cache writes on GPT-6 and 5.6 are left out).
# Long-prompt surcharges (Gemini 3.1 Pro and Grok 4.7 above 200k tokens, GPT
# above 272k, Haiku 5.5 above 100k) are left out: the agents' logs do not say
# how long each prompt was, so those rows can run low.
#
# A model released after this table is priced as its family's nearest row
# (gpt-6.4-astra as gpt-6.3-astra, opus-5-6 as opus-5-5), and the report names
# the row it used. Only a model from a family with no row at all is UNPRICED,
# until the user adds one to pricing.json, e.g.
# {"kimi": {"input": 0.6, "output": 3, "read": 0.1}}. A pricing.json key
# prices every model id that starts with it.
PRICES_AS_OF = "2026-12-17"


def _claude(inp: float, out: float, read: float | None = None) -> dict:
    return {"input": inp, "output": out, "cw5m": inp * 1.25, "cw1h": inp * 2.0,
            "read": inp * 0.1 if read is None else read}


def _rate(inp: float, out: float, read: float) -> dict:
    return {"input": inp, "output": out, "cw5m": inp, "cw1h": inp, "read": read}


DEFAULT_PRICING = {
    # Anthropic: platform.claude.com/docs/en/about-claude/pricing. Opus 4.1,
    # Opus 4, Sonnet 4.5 and Sonnet 4 are retired; theirs are the last list prices.
    "fable-5-2": _claude(8, 40, 0.20), "mythos-5-2": _claude(8, 40, 0.20),
    "fable-5-1": _claude(10, 50, 0.25), "mythos-5-1": _claude(10, 50, 0.25),
    "fable-5": _claude(10, 50), "mythos-5": _claude(10, 50),
    "opus-5-5": _claude(4, 20, 0.20),
    "opus-5": _claude(5, 25), "opus-4-8": _claude(5, 25), "opus-4-7": _claude(5, 25),
    "opus-4-6": _claude(5, 25), "opus-4-5": _claude(5, 25),
    "opus-4-1": _claude(15, 75), "opus-4": _claude(15, 75),
    "sonnet-5-5": _claude(2, 10, 0.10),
    "sonnet-5": _claude(2, 10), "sonnet-4-6": _claude(3, 15),
    "sonnet-4-5": _claude(3, 15), "sonnet-4": _claude(3, 15),
    "haiku-5-5": _claude(0.10, 0.50), "haiku-4-5": _claude(1, 5),
    # OpenAI (Codex): developers.openai.com/api/docs/pricing. The pro models
    # have no cached rate, so a cache read bills as input.
    "gpt-6.3-astra": _rate(8, 40, 0.40), "gpt-6.2-astra": _rate(8, 40, 0.40),
    "gpt-6-astra": _rate(10, 50, 1.00),
    "gpt-6.2-sol": _rate(2, 10, 0.10), "gpt-6.1-sol": _rate(2, 10, 0.10),
    "gpt-6-sol": _rate(2, 10, 0.20), "gpt-6.1-terra": _rate(1, 5, 0.05),
    "gpt-6-luna": _rate(0.10, 0.50, 0.01),
    "gpt-5.6-sol": _rate(5, 30, 0.50), "gpt-5.6-terra": _rate(2, 12, 0.20),
    "gpt-5.6-luna": _rate(0.20, 1.20, 0.02),
    "gpt-5.5": _rate(5, 30, 0.50), "gpt-5.5-pro": _rate(30, 180, 30),
    "gpt-5.4": _rate(2.50, 15, 0.25), "gpt-5.4-pro": _rate(30, 180, 30),
    "gpt-5.4-mini": _rate(0.75, 4.50, 0.075), "gpt-5.4-nano": _rate(0.20, 1.25, 0.02),
    "gpt-5.3-codex": _rate(1.75, 14, 0.175),
    "gpt-5.2": _rate(1.75, 14, 0.175), "gpt-5.2-pro": _rate(21, 168, 21),
    "gpt-5.1": _rate(1.25, 10, 0.125),
    "gpt-4.1": _rate(2, 8, 0.50), "gpt-4.1-mini": _rate(0.40, 1.60, 0.10),
    "gpt-4o": _rate(2.50, 10, 1.25), "gpt-4o-mini": _rate(0.15, 0.60, 0.075),
    # Google (Gemini CLI, Antigravity): aistudio.google.com/docs/pricing.
    # Thinking tokens bill as output. 4 Argon, 3 Pro Preview, 2.5 Pro and 2.5
    # Flash are off the page; theirs are the last list prices. 3.8 and 3.6
    # Flash double on 1 January 2027, and Gemini 4 starts charging 1.25x input
    # to write the cache on 12 January 2027.
    "gemini-4-carbon": _rate(4, 20, 0.20), "gemini-4-argon": _rate(4, 20, 0.20),
    "gemini-4-neon": _rate(3, 15, 0.15), "gemini-4-hydrogen": _rate(1.5, 7.5, 0.075),
    "gemini-3.8-flash": _rate(0.75, 3.75, 0.075), "gemini-3.6-flash": _rate(0.75, 3.75, 0.075),
    "gemini-3.5-flash-lite": _rate(0.30, 2.50, 0.03),
    "gemini-3.1-pro-preview": _rate(2, 12, 0.20), "gemini-3-pro-preview": _rate(2, 12, 0.20),
    "gemini-3.1-flash-lite": _rate(0.25, 1.50, 0.025),
    "gemini-3-flash-preview": _rate(0.50, 3, 0.05),
    "gemini-2.5-pro": _rate(1.25, 10, 0.125), "gemini-2.5-flash": _rate(0.30, 2.50, 0.03),
    "gemini-2.5-flash-lite": _rate(0.10, 0.40, 0.01),
    # xAI (Grok, and Grok models in Cursor): docs.grok.com/docs/models. The
    # fast and 500k rows are off the page; theirs are the last list prices.
    "grok-4.7": _rate(2, 6, 0.50), "grok-4.6": _rate(2, 6, 0.50), "grok-4.5": _rate(2, 6, 0.30),
    "grok-4.3": _rate(1.25, 2.50, 0.20),
    "grok-4.20-0309-reasoning": _rate(1.25, 2.50, 0.20),
    "grok-4.20-0309-non-reasoning": _rate(1.25, 2.50, 0.20),
    "grok-4.20-multi-agent-0309": _rate(1.25, 2.50, 0.20),
    "grok-4.7-500k": _rate(4, 12, 1.00),
    "grok-4.7-fast": _rate(4, 12, 1.00), "grok-4.6-fast": _rate(4, 12, 1.00),
    "grok-4.7-500k-fast": _rate(6, 18, 1.50), "grok-4.5-fast": _rate(4, 18, 1.00),
    # Cursor: docs.grok.com/build/agents-window/models-and-pricing. Auto in
    # Cost mode bills as Cursor's own model, so it is priced as Composer 2.5.
    "composer-2.5": _rate(0.50, 2.50, 0.20), "composer-2.5-fast": _rate(3, 15, 0.50),
    "cursor-auto": _rate(0.50, 2.50, 0.20),
}


# ----------------------------- resolution ---------------------------------- #


def run_git(path: str, *args: str) -> str:
    try:
        out = subprocess.run(
            ["git", "-C", path, *args],
            capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL, timeout=120,
        )
        return out.stdout.strip()
    except Exception:
        return ""


def pmap(fn, items) -> list:
    """fn over items, results in order, up to eight at a time. For git: each call
    waits on its own process, so threads run them side by side."""
    items = list(items)
    if len(items) < 2:
        return [fn(i) for i in items]
    with ThreadPoolExecutor(max_workers=min(8, len(items))) as pool:
        return list(pool.map(fn, items))


def _n(d, key: str):
    """A token count from another app's record: a number, or 0 when it is missing, null or not a number."""
    v = d.get(key) if isinstance(d, dict) else None
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else 0


def load_json(path: str) -> dict:
    """Lenient: for other apps' files, where a bad file just means no data."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            data = json.load(fh)
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def load_user_json(path: str) -> dict:
    """Strict: for the user's own config. A typo must stop the run, because a
    config that silently reads as empty folds personal or client work into the
    work totals."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except ValueError as exc:
        sys.exit(f"{path} is not valid JSON: {exc}. Fix that line, or move the file away to run without it.")
    except OSError as exc:
        sys.exit(f"Cannot read {path}: {exc}")
    if not isinstance(data, dict):
        sys.exit(f"{path} must hold a JSON object ({{...}}), not a {type(data).__name__}.")
    return data


def load_pricing(override: str | None) -> dict:
    pricing = {k: dict(v) for k, v in DEFAULT_PRICING.items()}
    candidates = [
        override,
        os.path.join(CONFIG_DIR, "pricing.json"),
        os.path.join(SKILL_DIR, "pricing.json"),
    ]
    for c in candidates:
        if c and os.path.isfile(c):
            for model, rates in load_user_json(c).items():
                if not isinstance(rates, dict) or model.startswith("_"):
                    continue
                merged = {**pricing.get(model, {}), **rates}
                if "input" not in merged or "output" not in merged:
                    sys.exit(f"{c}: \"{model}\" needs at least \"input\" and \"output\" (USD per 1M tokens).")
                merged.setdefault("read", merged["input"] * 0.1)
                merged.setdefault("cw5m", merged["input"])
                merged.setdefault("cw1h", merged["input"])
                pricing[model] = merged
            break
    return pricing


def load_units() -> dict:
    for c in (os.path.join(CONFIG_DIR, "units.json"),
              os.path.join(SKILL_DIR, "units.json")):
        if os.path.isfile(c):
            return load_user_json(c)
    return {}


def load_config() -> dict:
    """Optional ~/.claude/standup/config.json: {dev_roots:[...], personal:[...]}."""
    for c in (os.path.join(CONFIG_DIR, "config.json"),
              os.path.join(SKILL_DIR, "config.json")):
        if os.path.isfile(c):
            return load_user_json(c)
    return {}


_REPO_DIR_CACHE: dict = {}
_BELOW: dict = {}


def _folders_below(root: str, depth: int) -> dict:
    """{name: [paths]} of the folders exactly `depth` levels under the ones in
    `root`, as glob("root/*/…/name") finds them, walked once for every name."""
    if (root, depth) not in _BELOW:
        level = [root]
        for d in range(depth + 1):
            found: dict = {}
            below = []
            for folder in level:
                try:
                    entries = list(os.scandir(folder))
                except OSError:
                    continue
                for e in entries:
                    try:
                        if e.is_dir():
                            found.setdefault(e.name, []).append(e.path)
                            if not e.name.startswith(".") and e.name != "node_modules":
                                below.append(e.path)
                    except OSError:
                        continue
            if d:
                _BELOW.setdefault((root, d), found)
            level = below
    return _BELOW.get((root, depth), {})


def resolve_repo_dir(repo: str, dev_roots: list) -> str | None:
    """Real checkout path for a worktree's <repo> name, cached.

    Prefers ``<dev_root>/<repo>`` (the usual case); if the repo lives nested
    under a dev root (e.g. clients/acme/api) it is found by a
    bounded search, preferring a .git-bearing dir. Falls back to
    ``<dev_root>/<repo>`` so worktree usage still groups by repo name even when
    the checkout can't be located.
    """
    key = (repo, tuple(dev_roots))
    if key in _REPO_DIR_CACHE:
        return _REPO_DIR_CACHE[key]
    result = None
    for root in dev_roots:
        cand = os.path.join(root, repo)
        if os.path.isdir(cand):
            result = cand
            break
    if result is None:
        for root in dev_roots:
            for depth in (1, 2, 3):
                hits = [h for h in _folders_below(root, depth).get(repo, ()) if os.path.isdir(h)]
                git_hits = [h for h in hits if os.path.exists(os.path.join(h, ".git"))]
                pick = git_hits or hits
                if pick:
                    result = sorted(pick)[0]
                    break
            if result:
                break
    if result is None and dev_roots:
        result = os.path.join(dev_roots[0], repo)
    _REPO_DIR_CACHE[key] = result
    return result


_MAIN_CHECKOUT_CACHE: dict = {}


def main_checkout(path: str) -> str | None:
    """The main checkout a linked git worktree belongs to, or None.

    A linked worktree holds a ``.git`` FILE reading ``gitdir: <repo>/.git/worktrees/<name>``.
    That works for a worktree made by any tool, wherever it lives, as long as it
    still exists on disk.
    """
    if path in _MAIN_CHECKOUT_CACHE:
        return _MAIN_CHECKOUT_CACHE[path]
    result, cur = None, path
    while cur and cur != os.path.dirname(cur):
        dot_git = os.path.join(cur, ".git")
        if os.path.isdir(dot_git):
            break
        if os.path.isfile(dot_git):
            try:
                with open(dot_git) as f:
                    line = f.readline().strip()
            except OSError:
                break
            if line.startswith("gitdir:"):
                gitdir = os.path.normpath(os.path.join(cur, line[len("gitdir:"):].strip()))
                marker = os.sep + os.path.join(".git", "worktrees") + os.sep
                if marker in gitdir:
                    result = gitdir.split(marker, 1)[0]
            break
        cur = os.path.dirname(cur)
    _MAIN_CHECKOUT_CACHE[path] = result
    return result


# Claude Code keeps a scratchpad per project at /tmp/claude-<uid>/<encoded project
# path>/…, where the project path has "/" and "." turned into "-". Subagents and
# background tasks often run there.
_SCRATCH_RE = re.compile(r"^(?:/private)?/tmp/claude-\d+/([^/]+)")
_ENCODED_CACHE: dict = {}


def _encoded_dirs(dev_roots: list) -> dict:
    """Encoded path -> real path, for every repo and orchestrator worktree we know."""
    key = (tuple(dev_roots), tuple(WORKTREE_ROOTS))
    if key not in _ENCODED_CACHE:
        found = {}
        for root in list(dev_roots) + list(WORKTREE_ROOTS):
            found[re.sub(r"[/.]", "-", root)] = root
            try:
                names = os.listdir(root)
            except OSError:
                continue
            for name in names:
                full = os.path.join(root, name)
                found[re.sub(r"[/.]", "-", full)] = full
                if root in WORKTREE_ROOTS:
                    try:
                        for slug in os.listdir(full):
                            found[re.sub(r"[/.]", "-", os.path.join(full, slug))] = os.path.join(full, slug)
                    except OSError:
                        pass
        _ENCODED_CACHE[key] = found
    return _ENCODED_CACHE[key]


_CWD_CACHE: dict = {}


def normalize_cwd(cwd: str | None, dev_roots: list) -> str | None:
    """_normalize_cwd, worked out once per folder: readers call it on every line."""
    key = (cwd, tuple(dev_roots))
    if key not in _CWD_CACHE:
        _CWD_CACHE[key] = _normalize_cwd(cwd, dev_roots)
    return _CWD_CACHE[key]


def _normalize_cwd(cwd: str | None, dev_roots: list) -> str | None:
    """Map a recorded cwd to the real repo path it belongs to.

    Claude/Codex/Grok launched by an orchestrator (T3 Code, Superconductor,
    Conductor) run in worktrees checked out *outside* the repo tree
    (``<worktree_root>/<repo>/<slug>/…``), so their logged cwd would otherwise
    never match a repo scan. We collapse such a cwd to the real ``<repo>``
    checkout. A worktree under no known root is traced through its ``.git`` file.
    A Claude Code scratchpad folder is decoded back to its project. ``one-shot``
    runs aren't tied to a repo, so they attribute to the first dev root — counted
    in a dev-wide aggregate, owned by no single repo. In-repo worktrees
    (``<repo>/.worktrees/…``) already sit under the repo, so prefix matching
    catches them without remapping. Everything else is unchanged.
    """
    if not cwd:
        return cwd
    p = cwd.rstrip("/")
    for base in ONESHOT_ROOTS:
        if p == base or p.startswith(base + "/"):
            return dev_roots[0] if dev_roots else p
    for base in WORKTREE_ROOTS:
        if p.startswith(base + "/"):
            # While the worktree exists its .git file names the repo exactly.
            main = main_checkout(p)
            if main:
                return main
            # Once deleted, guess from its folder names: <root>/<repo>/<slug> for most
            # tools, <root>/<id>/<repo> for some, and a trailing -<hash> on others.
            parts = [re.sub(r"-[0-9a-f]{6,}$", "", x) for x in p[len(base) + 1:].split("/")[:2] if x]
            for name in parts:
                found = resolve_repo_dir(name, dev_roots)
                if found and os.path.isdir(found):
                    return found
            if parts:
                return resolve_repo_dir(parts[0], dev_roots) or p
    m = _SCRATCH_RE.match(p)
    if m:
        known = _encoded_dirs(dev_roots)
        enc = m.group(1)
        # The longest known path whose encoding is the folder name, or its start.
        hits = [k for k in known if enc == k or enc.startswith(k + "-")]
        if hits:
            return normalize_cwd(known[max(hits, key=len)], dev_roots)
        return p
    if not any(p == r or p.startswith(r.rstrip("/") + "/") for r in dev_roots):
        main = main_checkout(p)
        if main:
            return main
    # Nimbalyst: <project>_worktrees/<name> beside <project>.
    m = re.match(r"^(.*)/([^/]+)_worktrees(?:/|$)", p)
    if m and os.path.isdir(os.path.join(m.group(1), m.group(2))):
        return os.path.join(m.group(1), m.group(2))
    return p


def is_personal(norm_cwd: str | None, personal: list, dev_roots: list) -> bool:
    """True if a (normalized) cwd belongs to a personal project."""
    if not norm_cwd:
        return False
    p = norm_cwd.rstrip("/")
    for name in personal:
        for root in dev_roots:
            repo = os.path.join(root, name).rstrip("/")
            if p == repo or p.startswith(repo + "/"):
                return True
        # Fallback for sources that record the real path directly (Grok/Codex): the folder itself,
        # or a folder inside it, but only where that folder is a repository, so a name that is also
        # the home folder's ("radu") or a subfolder's ("src/api") claims nothing.
        if p.endswith("/" + name):
            return True
        at = p.find("/" + name + "/")
        while at != -1:
            if _is_repo(p[:at + 1 + len(name)]):
                return True
            at = p.find("/" + name + "/", at + 1)
    return False


@functools.lru_cache(maxsize=None)
def _is_repo(path: str) -> bool:
    return os.path.exists(os.path.join(path, ".git"))


def parse_day(value: str, flag: str) -> dt.date:
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        sys.exit(f"{flag} {value!r} is not a date. Write it as YYYY-MM-DD, e.g. {dt.date.today()}.")


def local_date_bounds(since: str | None, until: str | None, days: int | None):
    today = dt.date.today()
    if days is not None:
        start = today - dt.timedelta(days=max(0, days - 1))
        end = today
    else:
        start = parse_day(since, "--since") if since else today
        end = parse_day(until, "--until") if until else today
    if start > end:
        sys.exit(f"--since {start} is after --until {end}. Swap them.")
    return start, end


def resolve_unit(args) -> dict:
    """Returns {path, branch, author, all_branches, all_authors, dev_roots,
    personal, unit_is_personal}."""
    unit = {}
    if args.unit:
        units = load_units()
        if args.unit not in units:
            names = [u for u in units if not u.startswith("_")]  # "_comment" is a note, not a unit
            sys.exit(f"Unknown unit '{args.unit}'. Defined: {', '.join(names) or '(none)'}. "
                     f"To see the setup run: python3 {os.path.join(SKILL_DIR, 'standup.py')} --check "
                     "(add --init to create a 'work' unit).")
        unit = units[args.unit]

    path = os.path.abspath(os.path.expanduser(
        args.path or unit.get("path") or os.getcwd()))
    if not os.path.isdir(path):
        sys.exit(f"No folder at {path}. Check the path" + (f" of unit '{args.unit}'." if args.unit and not args.path else "."))

    all_branches = args.all_branches or unit.get("all_branches", False)
    branch = None
    if not all_branches:
        branch = args.branch or unit.get("branch") or run_git(path, "symbolic-ref", "--short", "-q", "HEAD") or None

    all_authors = args.all_authors or unit.get("all_authors", False)
    author = None
    if not all_authors:
        author = args.author or unit.get("author") or run_git(path, "config", "user.email") or None

    cfg = load_config()
    # Agent apps often commit under their own identity (T3 Code, a bot account).
    # config.json "authors" lists the other names or emails that are also you.
    authors = []
    if author:
        authors = [author] + ([] if args.author else
                              [a for a in (cfg.get("authors") or []) if a and a != author])
    dev_roots = [os.path.abspath(os.path.expanduser(r))
                 for r in (cfg.get("dev_roots") or DEV_ROOTS_DEFAULT)]
    personal = cfg.get("personal") or PERSONAL_DEFAULT
    # Optional named groups of repos, e.g. {"consulting": ["acme-site"], "side": ["blog"]}.
    # Each group gets its own section in the report; repos in no group are "work".
    groups = {str(name): list(repos) for name, repos in (cfg.get("groups") or {}).items()
              if isinstance(repos, list) and repos}
    # Let config replace the orchestrator worktree roots (T3 Code, Superconductor, Conductor).
    global WORKTREE_ROOTS, ONESHOT_ROOTS
    for name, ids in (cfg.get("agents") or {}).items():
        if isinstance(ids, dict):
            AGENT_IDS[str(name)] = {k: [str(v) for v in ids.get(k) or []]
                                    for k in ("authors", "branches", "logins")}
    if cfg.get("worktree_roots"):
        WORKTREE_ROOTS = [os.path.abspath(os.path.expanduser(r)) for r in cfg["worktree_roots"]]
    if cfg.get("oneshot_roots"):
        ONESHOT_ROOTS = [os.path.abspath(os.path.expanduser(r)) for r in cfg["oneshot_roots"]]
    # When the unit itself targets a personal project, report it in full (do not
    # split it out) — the exclusion only applies to broader work reviews.
    unit_is_personal = is_personal(normalize_cwd(path, dev_roots), personal, dev_roots)

    return {"path": path, "branch": branch, "author": ", ".join(authors) or None,
            "authors": authors,
            "all_branches": all_branches, "all_authors": all_authors,
            "dev_roots": dev_roots, "personal": personal, "groups": groups,
            "unit_is_personal": unit_is_personal, "github": cfg.get("github") is True}


# ------------------------------- commits ----------------------------------- #


def is_git_repo(path: str) -> bool:
    return os.path.exists(os.path.join(path, ".git"))


def discover_repos(root: str, max_depth: int = 3) -> list[str]:
    """Top-level git repos at/under ``root`` (self if it is one).

    Descends at most ``max_depth`` levels, stops at the first .git it finds on a
    branch (so nested worktrees under a repo aren't double-counted), and skips
    heavy/irrelevant dirs. Superconductor worktrees are intentionally excluded —
    their commits already reach the real repo via ``git log --all``.
    """
    if is_git_repo(root):
        return [root]
    skip = {"node_modules", ".git", "dist", "build", ".next", ".venv",
            "venv", "__pycache__", ".superconductor", ".conductor", ".worktrees"}
    repos: list[str] = []
    root = root.rstrip("/")
    base_depth = root.count(os.sep)
    for cur, dirs, _files in os.walk(root):
        if cur.count(os.sep) - base_depth >= max_depth:
            dirs[:] = []
            continue
        if is_git_repo(cur) and cur != root:
            repos.append(cur)
            dirs[:] = []  # don't descend into a repo
            continue
        dirs[:] = [d for d in dirs if d not in skip and not d.startswith(".")]
    return sorted(repos)


def _log_repo(repo: str, unit: dict, start: dt.date, end: dt.date) -> list[dict]:
    fmt = "%h%x1f%ad%x1f%an%x1f%ae%x1f%s%x1f%(trailers:key=Co-authored-by,valueonly,separator=%x1e)"
    # "Every branch" means local and remote branches. Not --all: that also walks
    # refs/stash and tool-private refs (agent checkpoints), which are not commits
    # anyone made.
    rev_args = ["--branches", "--remotes"] if unit["all_branches"] else \
        ["--end-of-options", unit["branch"] if unit["branch"] else "HEAD"]
    # git's --since/--until test the COMMITTER date, which a rebase, amend or
    # cherry-pick resets. The day a commit belongs to is the day it was written
    # (author date), so ask git for everything committed since the window opened
    # (a commit is never committed before it is written) and filter by author
    # date below.
    # format-local: every commit in this machine's timezone, the same clock the
    # token timestamps are read in. Options first; the rev goes last, after
    # --end-of-options, so a branch name can never be read as a git option.
    cmd = [
        "log",
        f"--since={start.isoformat()} 00:00:00",
        f"--pretty=format:{fmt}", "--date=format-local:%Y-%m-%d %H:%M",
    ]
    # Your commits, and commits an agent made on its own (git ORs the --author
    # patterns). An agent's commit in a repo other people commit to may be
    # theirs, so collect_commits() keeps those only in repos that are yours alone.
    who = list(unit.get("authors") or [])
    if who:
        who += [a for ids in AGENT_IDS.values() for a in ids.get("authors") or []]
    # Plain text, any case: "claude[bot]" is a name, not a pattern, and an email's case means nothing.
    if who:
        cmd += ["--fixed-strings", "--regexp-ignore-case"] + [f"--author={a}" for a in who]
    cmd += rev_args
    tag = os.path.basename(repo.rstrip("/"))
    commits = []
    for line in run_git(repo, *cmd).splitlines():
        if not line.strip():
            continue
        h, d, a, e, s, co = (line.split("\x1f") + [""] * 6)[:6]
        if not start.isoformat() <= d[:10] <= end.isoformat():
            continue
        c = {"hash": h, "date": d, "author": a, "subject": hide_secrets(s), "repo": tag}
        # Which agent made it ("by_agent": it is the author) or helped (a co-author).
        by = agent_named(f"{a} <{e}>")
        helped = by or next(filter(None, (agent_named(x) for x in co.split("\x1e"))), None)
        if helped:
            c["agent"] = helped
        if by:
            c["by_agent"] = True
        commits.append(c)
    return commits


def _shared_repo(repo: str, unit: dict, start: dt.date) -> bool:
    """True when someone other than you and your agents committed here in the
    90 days before `start`, so an agent's commit could be theirs."""
    since = (start - dt.timedelta(days=90)).isoformat()
    mine = [a.lower() for a in unit.get("authors") or []]
    for line in run_git(repo, "log", "--branches", "--remotes", f"--since={since}",
                        "--pretty=format:%an <%ae>").splitlines():
        low = line.lower()
        if not line or any(m in low for m in mine) or agent_named(line) or "[bot]" in low:
            continue
        return True
    return False


def dedupe_commits(commits: list[dict]) -> list[dict]:
    """Drop commits seen more than once (same SHA + subject), keeping the first.

    Sibling worktrees/clones of one repo share object history, so ``git log
    --all`` in each surfaces the same commit; a SHA is globally unique, so this
    collapses those duplicates without merging genuinely distinct commits.
    """
    seen: set = set()
    out: list[dict] = []
    for c in commits:
        key = (c.get("hash"), c.get("subject"))
        if key in seen:
            continue
        seen.add(key)
        out.append(c)
    return out


def collect_commits(unit: dict, start: dt.date, end: dt.date) -> tuple[list, list]:
    """(work_commits, personal_commits) across the unit's repo(s).

    A bare container path (e.g. ~/development) fans out to every child git repo
    so brand-new repos are picked up automatically; a repo path logs just itself.
    Duplicate SHAs from sibling worktrees/clones are collapsed.
    """
    repos = discover_repos(unit["path"])
    work: list[dict] = []
    personal: list[dict] = []
    logs = pmap(lambda repo: _log_repo(repo, unit, start, end), repos)
    for repo, commits in zip(repos, logs):
        if unit.get("authors") and any(c.get("by_agent") for c in commits) \
                and _shared_repo(repo, unit, start):
            commits = [c for c in commits if not c.get("by_agent")]
        if (not unit["unit_is_personal"]
                and is_personal(normalize_cwd(repo, unit["dev_roots"]),
                                unit["personal"], unit["dev_roots"])):
            personal.extend(commits)
        else:
            if unit.get("groups"):
                group = group_of(normalize_cwd(repo, unit["dev_roots"]), unit) or "work"
                commits = [{**c, "group": group} for c in commits]
            work.extend(commits)
    return dedupe_commits(work), dedupe_commits(personal)


# ------------------------- cloud agents, via GitHub ------------------------- #

# Off unless config.json says {"github": true}. Cloud agents (Codex, Claude on
# the web, Cursor's background agents, Copilot, Jules, a bot on a server) leave
# no session on this machine; their pull requests are how their work shows.
# One request through the user's own `gh`, carrying only the window's first day.
_PRS_QUERY = """query($q: String!, $after: String) {
  search(query: $q, type: ISSUE, first: 100, after: $after) {
    pageInfo { hasNextPage endCursor }
    nodes { ... on PullRequest {
      number title url state createdAt mergedAt headRefName
      author { login }
      repository { name nameWithOwner }
    } }
  }
}"""


def agent_of_pr(branch: str, login: str) -> str | None:
    for name, ids in AGENT_IDS.items():
        if any(branch.startswith(b) for b in ids.get("branches") or []):
            return name
        if any(login.lower().startswith(x.lower()) for x in ids.get("logins") or []):
            return name
    return None


def _github_slugs(path: str) -> set:
    """owner/name of each GitHub remote of the repo at `path`."""
    slugs = set()
    for url in run_git(path, "remote", "-v").split():
        m = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?$", url)
        if m:
            slugs.add(m.group(1).lower())
    return slugs


def collect_agent_prs(unit: dict, start: dt.date, end: dt.date) -> tuple[list, str | None]:
    """(pull requests an agent opened, error). Those that involve you, opened or
    merged in the window. A unit that is one repo keeps that repo's only."""
    gh = shutil.which("gh")
    if not gh:
        return [], "the GitHub CLI (gh) is not installed"
    only = _github_slugs(unit["path"]) if is_git_repo(unit["path"]) else None
    q = f"is:pr involves:@me updated:>={start.isoformat()}"
    prs, after = [], None
    for _ in range(10):
        cmd = [gh, "api", "graphql", "-f", f"query={_PRS_QUERY}", "-f", f"q={q}"]
        if after:
            cmd += ["-f", f"after={after}"]
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        except Exception as exc:
            return prs, str(exc)
        if out.returncode != 0:
            return prs, (out.stderr.strip().splitlines() or ["gh failed"])[-1]
        try:
            page = json.loads(out.stdout)["data"]["search"]
        except Exception:
            return prs, "gh returned something that is not a search result"
        for n in page.get("nodes") or []:
            if not n:
                continue
            slug = (n.get("repository") or {}).get("nameWithOwner", "")
            if only is not None and slug.lower() not in only:
                continue
            agent = agent_of_pr(n.get("headRefName") or "", (n.get("author") or {}).get("login") or "")
            opened = parse_local_date(n.get("createdAt"))
            merged = parse_local_date(n.get("mergedAt"))
            if not agent or not any(d and start <= d <= end for d in (opened, merged)):
                continue
            row = {"repo": slug, "number": n["number"], "title": n["title"], "url": n["url"],
                   "agent": agent, "state": n["state"].lower(), "opened": opened.isoformat(),
                   "merged": merged.isoformat() if merged else None}
            name = (n.get("repository") or {}).get("name", "")
            if not unit["unit_is_personal"] and name in unit["personal"]:
                row["personal"] = True
            prs.append(row)
        info = page.get("pageInfo") or {}
        if not info.get("hasNextPage"):
            break
        after = info.get("endCursor")
    prs.sort(key=lambda p: p.get("merged") or p["opened"])
    return prs, None


# ------------------------------ hour by hour ------------------------------- #

HOUR_GAP = 3  # minutes: events closer than this in one session count as continuous work


def _local_time(ts) -> dt.datetime | None:
    """A log timestamp (ISO text or epoch milliseconds) as naive local time."""
    try:
        if isinstance(ts, (int, float)):
            return dt.datetime.fromtimestamp(ts / 1000)
        return dt.datetime.fromisoformat(str(ts).replace("Z", "+00:00")).astimezone().replace(tzinfo=None)
    except (ValueError, OverflowError, OSError):
        return None


def collect_hours(unit: dict, start: dt.date, end: dt.date, commits: list, turns: list = (),
                  codex: bool = True, cowork: bool = True) -> dict:
    """The report's hour-by-hour map, for the report view. One cell per local
    date, hour and project:
      asks     the user's messages to an agent
      agent    agent-minutes: minutes an agent was working, summed over
               sessions, so three agents busy for the same 20 minutes give 60
      agents   those minutes per agent, {"Claude Code": 40, "Cursor": 20}
      out      output tokens the agents wrote (estimated for Cursor's editor)
      commits  the user's commits
    Read from Claude Code (with subagents), Codex, Cowork and the other
    agents' turns (read_other_agents). Personal projects are left out, as in
    the totals."""
    cells: dict = {}

    def cell(t: dt.datetime, proj: str) -> dict:
        return cells.setdefault((t.date().isoformat(), t.hour, proj),
                                {"asks": 0, "agent": 0, "out": 0, "commits": 0, "agents": {}})

    def wanted(ncwd):
        return bool(ncwd) and path_matches(ncwd, unit["path"]) \
            and not is_personal(ncwd, unit["personal"], unit["dev_roots"])

    def project(ncwd) -> str | None:
        repo = repo_of(ncwd, unit["dev_roots"]) or ncwd or ""
        return os.path.basename(repo.rstrip("/")) or None

    def busy(stamps: list, proj: str, agent: str) -> None:
        minutes = set()
        stamps.sort()
        for a, b in zip(stamps, stamps[1:] + [None]):
            m = a.replace(second=0, microsecond=0)
            minutes.add(m)
            if b and (b - a).total_seconds() <= HOUR_GAP * 60:
                last = b.replace(second=0, microsecond=0)
                while m < last:
                    m += dt.timedelta(minutes=1)
                    minutes.add(m)
        for m in minutes:
            if start <= m.date() <= end:
                c = cell(m, proj)
                c["agent"] += 1
                c["agents"][agent] = c["agents"].get(agent, 0) + 1

    # Claude Code and its subagents; Cowork runs the same transcripts in a VM,
    # placed by the folders the session was given.
    seen_ask, seen_reply = set(), set()

    def claude_file(path: str, agent: str, place: str | None = None) -> None:
        stamps, proj = [], None
        for o in read_log(path, claude_lines):
            if "title" in o:
                continue
            t = _local_time(o.get("timestamp"))
            if not t or not (start - dt.timedelta(days=1) <= t.date() <= end):
                continue
            ncwd = place or normalize_cwd(o.get("cwd"), unit["dev_roots"])
            if not wanted(ncwd):
                continue
            proj = project(ncwd)
            if not proj:
                continue
            if o.get("tool"):
                stamps.append(t)
            elif o.get("ask"):
                ask = o["ask"]
                key = (o.get("timestamp"), ask)
                if not is_standup_ask(ask) and key not in seen_ask and start <= t.date() <= end:
                    seen_ask.add(key)
                    cell(t, proj)["asks"] += 1
            elif o.get("type") == "assistant":
                stamps.append(t)
                key = (o.get("id"), o.get("requestId"))
                if key != (None, None) and key not in seen_reply and start <= t.date() <= end:
                    seen_reply.add(key)
                    cell(t, proj)["out"] += (o.get("usage") or {}).get("output_tokens") or 0
        if stamps and proj:
            busy(stamps, proj, agent)

    for path in claude_transcripts():
        if changed_since(path, start):
            claude_file(path, "Claude Code")
    folder_cache: dict = {}
    for root in COWORK_ROOTS if cowork else ():
        for path in files_like(root, "**", ".claude", "projects", "**", "*.jsonl"):
            if not changed_since(path, start):
                continue
            folders = [f for f in cowork_session_folders(path, folder_cache) if f]
            place = next((normalize_cwd(f, unit["dev_roots"]) for f in folders
                          if folders_match([f], unit["path"])), None)
            if place:
                claude_file(path, "Cowork", place)

    # Codex rollouts: asks, token deltas and event times.
    for path in codex_rollouts() if codex else ():
        if not changed_since(path, start):
            continue
        stamps, proj, ncwd, last_ask = [], None, None, None
        for o in read_log(path, codex_lines):
            if o.get("cwd"):
                ncwd = normalize_cwd(o["cwd"], unit["dev_roots"])
            if not wanted(ncwd):
                continue
            proj = project(ncwd)
            t = _local_time(o.get("timestamp"))
            if not t or not proj:
                continue
            kind, ask = o.get("kind"), o.get("ask")
            # Newer versions write a prompt as an item, older ones as an event, some as both.
            if ask and ask != last_ask and not is_standup_ask(ask) and start <= t.date() <= end:
                cell(t, proj)["asks"] += 1
            last_ask = ask or last_ask
            if kind == "user_message":
                continue
            if kind == "token_count":
                last = o.get("last") or {}
                if start <= t.date() <= end:
                    cell(t, proj)["out"] += last.get("output_tokens") or 0
                stamps.append(t)
            elif o.get("type") in ("response_item", "event_msg"):
                stamps.append(t)
        if stamps and proj:
            busy(stamps, proj, "Codex")

    # Every other agent, from the turns read_other_agents() already read.
    by_session: dict = {}
    for t in turns:
        if wanted(t["ncwd"]):
            by_session.setdefault((t["agent"], t["session"], t["ncwd"]), []).append(t)
    for (agent, _session, ncwd), rows in by_session.items():
        proj = project(ncwd)
        if not proj:
            continue
        for t in rows:
            if not start <= t["t"].date() <= end:
                continue
            if t["kind"] == "ask":
                cell(t["t"], proj)["asks"] += 1
            elif t["kind"] == "reply":
                cell(t["t"], proj)["out"] += t["usage"]["output"]
        busy([t["t"] for t in rows], proj, agent)

    # Commits, at the minute they landed (git already gives local time).
    for c in commits:
        try:
            t = dt.datetime.strptime(c.get("date", "")[:16], "%Y-%m-%d %H:%M")
        except ValueError:
            continue
        cell(t, c.get("repo") or "?")["commits"] += 1

    return {"cells": [{"date": d, "hour": h, "project": p, **v}
                      for (d, h, p), v in sorted(cells.items())]}


def add_agent_prs(report: dict, unit: dict, start: dt.date, end: dt.date) -> None:
    """Adds "agent_prs" (and "agent_prs_error") when GitHub is turned on."""
    if not unit.get("github"):
        return
    report["agent_prs"], error = collect_agent_prs(unit, start, end)
    if error:
        report["agent_prs_error"] = error


# -------------------------------- tokens ----------------------------------- #


@functools.lru_cache(maxsize=None)
def model_bucket(model: str | None) -> str:
    """The row a model's tokens go in: its own id, tidied.

    "claude-opus-5-5-20260401" -> "opus-5-5"; "gpt-6-astra" stays as it is.
    Rows are per model, not per family, so each can carry its own price.
    """
    m = (model or "").lower().strip()
    if "synthetic" in m or not m:
        return "synthetic"
    m = m.split("@")[0].split("[")[0]
    m = re.sub(r"^(us\.|eu\.|global\.)?anthropic[./]", "", m)
    m = re.sub(r"^claude-", "", m)
    m = re.sub(r"-(20\d{6}|latest)$", "", m)
    return m[:32] or "synthetic"


# What agents add to a model id that does not change its price: a provider
# ("google/"), a thinking level ("-high", "-tiered-high") or Grok Build's "-build".
MODEL_TAGS = re.compile(r"^[a-z0-9-]+/|(-tiered)?-(minimal|low|medium|high|xhigh|max)$|-build$")


VERSION_PART = re.compile(r"^\d+(\.\d+)*$")


def _family(model: str) -> tuple:
    """(the name without its version, the version as numbers): opus-5-5 is
    (("opus",), (5, 5)), gpt-6.2-astra is (("gpt", "astra"), (6, 2))."""
    name, version = [], []
    for part in model.split("-"):
        if VERSION_PART.match(part):
            version += [int(n) for n in part.split(".")]
        else:
            name.append(part)
    return tuple(name), tuple(version)


def price_key(bucket: str, pricing: dict) -> str | None:
    """The pricing row for a model: its exact key, else the same model without its
    tags, else the longest key the user added that it starts with, else the nearest
    version of the same family (the newest one older than it, or the oldest one
    newer), for a model released after the table. None for an unknown family."""
    base, prev = bucket, None
    while base != prev:
        prev, base = base, MODEL_TAGS.sub("", base)
    for key in (bucket, base):
        if key in pricing:
            return key
    # Only rows the user added match by prefix; a built-in row prices its own model and no other.
    keys = [k for k in pricing if k not in DEFAULT_PRICING and bucket.startswith(k)]
    if keys:
        return max(keys, key=len)
    name, version = _family(base)
    if not version:
        return None
    pad = lambda v: v + (0,) * (8 - len(v))
    kin = [(pad(v), k) for k in pricing for n, v in [_family(k)] if n == name and v]
    older = [x for x in kin if x[0] <= pad(version)]
    if older:
        return max(older)[1]
    return min(kin)[1] if kin else None


def price_for(bucket: str, pricing: dict) -> dict | None:
    key = price_key(bucket, pricing)
    return pricing[key] if key else None


def parse_local_date(ts: str | None):
    if not ts:
        return None
    try:
        d = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return d.astimezone().date()
    except Exception:
        return None


def path_matches(cwd: str | None, target: str) -> bool:
    if not cwd:
        return False
    target = target.rstrip("/")
    return cwd == target or cwd.startswith(target + "/")


def empty_bucket() -> dict:
    return {"input": 0, "cw5m": 0, "cw1h": 0, "cw_other": 0, "read": 0, "output": 0, "calls": 0}


USAGE_KEYS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")


def slim_usage(usage) -> dict:
    """The part of a usage object add_usage reads."""
    if not isinstance(usage, dict):
        return {}
    out = {k: usage.get(k) for k in USAGE_KEYS}
    cc = usage.get("cache_creation")
    if isinstance(cc, dict):
        out["cache_creation"] = {k: cc.get(k) for k in ("ephemeral_5m_input_tokens", "ephemeral_1h_input_tokens")}
    return out


def add_usage(by_model: dict, bucket: str, usage: dict) -> None:
    """Accumulate one Claude `usage` object into by_model[bucket] (in place).

    Shared by every collector that reads the standard Claude transcript format
    (Claude Code transcripts and Cowork's persisted VM transcripts) so the token
    arithmetic lives in exactly one place.
    """
    b = by_model.setdefault(bucket, empty_bucket())
    cc = (usage.get("cache_creation") if isinstance(usage, dict) else None) or {}
    cw5m = _n(cc, "ephemeral_5m_input_tokens")
    cw1h = _n(cc, "ephemeral_1h_input_tokens")
    cc_total = _n(usage, "cache_creation_input_tokens")
    b["input"] += _n(usage, "input_tokens")
    b["cw5m"] += cw5m
    b["cw1h"] += cw1h
    b["cw_other"] += max(0, cc_total - cw5m - cw1h)
    b["read"] += _n(usage, "cache_read_input_tokens")
    b["output"] += _n(usage, "output_tokens")
    b["calls"] += 1


# Token buckets for config.json "groups", filled by sink_for() across every
# collector: {group name: by_model dict}. Empty when no groups are configured.
GROUP_SINKS: dict = {}


def group_of(ncwd: str | None, unit: dict) -> str | None:
    """The configured group a (normalized) cwd belongs to, or None."""
    for name, repos in (unit.get("groups") or {}).items():
        if is_personal(ncwd, repos, unit["dev_roots"]):  # same repo-name matcher
            return name
    return None


def sink_for(work: dict, personal: dict, ncwd: str | None, unit: dict) -> dict:
    """Pick the by_model dict for a (normalized) cwd: personal, a named group, or work."""
    if (not unit["unit_is_personal"]
            and is_personal(ncwd, unit["personal"], unit["dev_roots"])):
        return personal
    group = group_of(ncwd, unit)
    if group:
        return GROUP_SINKS.setdefault(group, {})
    return work


def collect_tokens(unit: dict, start: dt.date, end: dt.date) -> tuple[dict, dict]:
    work: dict[str, dict] = {}
    personal: dict[str, dict] = {}
    # Claude Code writes one line per content block, so one API reply appears on
    # several lines with the same message id and the same usage, and a resumed or
    # forked session copies earlier lines into a new file. Count each reply once:
    # keep the line with the most output (earlier lines of a streamed reply can
    # carry a partial count).
    seen: dict = {}
    files = claude_transcripts()
    for f in files:
        if not changed_since(f, start):
            continue
        for o in read_log(f, claude_lines):
            usage = o.get("usage")
            if not usage:
                continue
            d = parse_local_date(o.get("timestamp"))
            if d is None or d < start or d > end:
                continue
            ncwd = normalize_cwd(o.get("cwd"), unit["dev_roots"])
            if not path_matches(ncwd, unit["path"]):
                continue
            if unit["branch"] and o.get("gitBranch") != unit["branch"]:
                continue

            key = (o.get("id"), o.get("requestId"))
            if key == (None, None):
                key = (f, len(seen))
            held = seen.get(key)
            if held and _n(held[2], "output_tokens") >= _n(usage, "output_tokens"):
                continue
            seen[key] = (ncwd, model_bucket(o.get("model")), usage)
    ACTIVITY.clear()
    for ncwd, bucket, usage in seen.values():
        add_usage(sink_for(work, personal, ncwd, unit), bucket, usage)
        repo = repo_of(ncwd, unit["dev_roots"])
        if repo:
            ACTIVITY[repo] = ACTIVITY.get(repo, 0) + 1
    return work, personal


# Claude Code turns per repo folder in the last collect_tokens() window.
ACTIVITY: dict = {}


_REPO_ROOT_CACHE: dict = {}


def repo_of(ncwd: str | None, dev_roots: list) -> str | None:
    """The git repo a session ran in: the nearest folder with a .git, looking up
    from the session's folder and stopping at the dev root. A session outside any
    repo is filed under the first folder below the dev root."""
    if not ncwd:
        return None
    for root in dev_roots:
        root = root.rstrip("/")
        if not ncwd.startswith(root + "/"):
            continue
        if ncwd in _REPO_ROOT_CACHE:
            return _REPO_ROOT_CACHE[ncwd]
        found = None
        folder = ncwd
        while folder != root and folder.startswith(root + "/"):
            if os.path.exists(os.path.join(folder, ".git")):
                found = folder
                break
            folder = os.path.dirname(folder)
        found = found or os.path.join(root, ncwd[len(root) + 1:].split("/")[0])
        _REPO_ROOT_CACHE[ncwd] = found
        return found
    return None


# Files a build, a package manager or a type checker writes on its own. They say
# nothing about the work, so they never count as a change.
_GENERATED_DIRS = {"dist", ".astro", ".next", "node_modules", "__pycache__"}
_LOCKFILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock", "bun.lockb",
              "Cargo.lock", "poetry.lock", "uv.lock", "Gemfile.lock", "composer.lock"}
# One `git status --porcelain -z` entry: two status letters, a space, the path.
# run_git strips the output, which can eat the first entry's leading space.
_PORCELAIN = re.compile(r"^([ MTADRCU?!]{1,2}) (.+)$", re.S)


def is_generated(path: str) -> bool:
    parts = path.rstrip("/").split("/")
    name = parts[-1]
    return (any(p in _GENERATED_DIRS for p in parts[:-1])
            or name in _LOCKFILES or name.endswith(".tsbuildinfo"))


def worktree_changes(repo: str, start: dt.date, end: dt.date) -> tuple[list, int]:
    """(uncommitted paths, how many of them were last written in the window).

    Generated files are left out of both. A deleted file has no time, so it is
    listed but never counted as written in the window."""
    # --no-optional-locks: look, never refresh the repo's index.
    out = run_git(repo, "--no-optional-locks", "status", "--porcelain", "-z",
                  "--untracked-files=all")
    lo = dt.datetime.combine(start, dt.time.min).timestamp()
    hi = dt.datetime.combine(end + dt.timedelta(days=1), dt.time.min).timestamp()
    changed: list = []
    touched = 0
    entries = iter(out.split("\0"))
    for entry in entries:
        m = _PORCELAIN.match(entry)
        if not m:
            continue
        xy, path = m.groups()
        if "R" in xy or "C" in xy:
            next(entries, None)  # a rename or copy is followed by its old path
        if is_generated(path):
            continue
        changed.append(path)
        try:
            if lo <= os.path.getmtime(os.path.join(repo, path)) < hi:
                touched += 1
        except OSError:
            pass
    return changed, touched


CHANGES: dict = {}  # (repo, start, end): repo_changes(), asked once


def repo_changes(repo: str, start: dt.date, end: dt.date) -> tuple[str, list, int]:
    if (repo, start, end) not in CHANGES:
        CHANGES[(repo, start, end)] = _repo_changes(repo, start, end)
    return CHANGES[(repo, start, end)]


def _repo_changes(repo: str, start: dt.date, end: dt.date) -> tuple[str, list, int]:
    """(main folder, changed, touched): worktree_changes() summed over the repo's
    main folder and every worktree linked to it. Agent apps (T3 Code, Conductor)
    often work in a worktree outside the code folder, and that is where the
    day's uncommitted work sits."""
    changed: list = []
    touched = 0
    folders = [line[len("worktree "):] for line in
               run_git(repo, "worktree", "list", "--porcelain").splitlines()
               if line.startswith("worktree ")] or [repo]
    for folder in folders:
        if not os.path.isdir(folder):
            continue  # a worktree that was deleted without `git worktree remove`
        c, t = worktree_changes(folder, start, end)
        changed += [p for p in c if p not in changed]
        touched += t
    return folders[0], changed, touched


def summarize_activity(unit: dict, commits: list, personal_commits: list,
                       start: dt.date, end: dt.date) -> list[dict]:
    """Projects worked on in the window, next to what git shows.

    A day's work is not always a commit: a project can have a hundred agent turns
    and only uncommitted files, or commits made under another identity. Those
    would be missing from a commits-only report, so each one is listed with the
    reason. Each row carries the same `personal` flag and `group` name the rest
    of the report uses, so it can be kept in its own section.

    Two sources. Projects with Claude Code sessions come first, busiest first:
    only Claude Code records where a session ran in enough detail for this.
    Then every repo in the unit with uncommitted files written in the window, in
    its own folder or a linked worktree (`source: "worktree"`, `turns: 0`), so a day with no commits and no readable
    sessions still shows the work. A file's time is a proxy: it says the file
    changed, not why.
    """
    counted: dict = {}
    for c in list(commits) + list(personal_commits):
        counted[c.get("repo")] = counted.get(c.get("repo"), 0) + 1
    found = sorted(ACTIVITY.items(), key=lambda kv: -kv[1])
    names = {os.path.basename(repo) for repo in ACTIVITY}
    for repo in discover_repos(unit["path"]):
        if os.path.basename(repo) not in names:
            found.append((repo, 0))
    # git status in each repo and its worktrees is most of the time here; run them side by side.
    need = [repo for repo, turns in found if not turns or is_git_repo(repo)]
    changes = dict(zip(need, pmap(lambda repo: repo_changes(repo, start, end), need)))
    rows = []
    for repo, turns in found:
        if not turns:
            main, changed, touched = changes[repo]
            if os.path.basename(main) in names:
                continue  # a linked worktree of a repo already listed
            names.add(os.path.basename(main))
            if not touched:
                continue
            repo = main
        elif is_git_repo(repo):
            _, changed, _ = changes[repo]
        name = os.path.basename(repo)
        row = {"repo": name, "turns": turns, "commits": counted.get(name, 0)}
        if not turns:
            row.update(source="worktree", touched_in_window=touched)
        if not unit["unit_is_personal"] and is_personal(repo, unit["personal"], unit["dev_roots"]):
            row["personal"] = True
        group = group_of(repo, unit)
        if group:
            row["group"] = group
        if not is_git_repo(repo):
            row["not_a_git_repo"] = True
        else:
            row["uncommitted_files"] = len(changed)
            # A sample of what changed, so work with no commit can still be described.
            row["changed"] = changed[:15]
            if not row["commits"] and not unit["all_authors"]:
                others: dict = {}
                log = run_git(repo, "log", "--branches", "--remotes",
                              f"--since={start.isoformat()} 00:00:00",
                              "--pretty=format:%ae%x1f%ad", "--date=format-local:%Y-%m-%d")
                for line in log.splitlines():
                    email, _, day = line.partition("\x1f")
                    if start.isoformat() <= day <= end.isoformat():
                        others[email] = others.get(email, 0) + 1
                if others:
                    row["commits_by_other_authors"] = others
        rows.append(row)
    return rows


def render_activity(lines: list, report: dict) -> None:
    rows = [r for r in report.get("activity") or [] if not r["commits"]]
    if not rows:
        return
    lines.append("\nWORKED ON, NOT IN THE COMMITS ABOVE")
    for r in rows:
        if r.get("not_a_git_repo"):
            why = "not a git repo"
        elif r.get("commits_by_other_authors"):
            why = "commits by " + ", ".join(f"{k} ({v})" for k, v in r["commits_by_other_authors"].items()) \
                + f", {r.get('uncommitted_files', 0)} uncommitted files"
        else:
            why = f"{r.get('uncommitted_files', 0)} uncommitted files, no commits"
        tag = "(personal) " if r.get("personal") else f"({r['group']}) " if r.get("group") else ""
        source = f"{r['turns']:>5} Claude Code turns" if r["turns"] else \
            f"{r.get('touched_in_window', 0):>5} files edited     "
        lines.append(f"  {tag + r['repo']:<28} {source}   {why}")


# ------------------------ what the sessions were about ---------------------- #

# Commit subjects say what shipped. What was asked in each agent session, and the
# agent's last answer to it, say what was worked on: research, decisions, dead
# ends, work not committed yet. Read from every agent that keeps the text on disk,
# then trimmed so one report stays a readable size.
WORKED_ON_BUDGET = 100_000  # characters of session text in one report (~25K tokens)
# Tried in order until the window fits: (ask chars, reply chars, asks per session).
WORKED_ON_LADDER = ((300, 500, 16), (220, 320, 10), (160, 200, 6), (120, 0, 4), (100, 0, 2))

_DROPPED_BLOCKS = re.compile(
    r"<(system-reminder|local-command-stdout|local-command-caveat|command-message)\b[^>]*>.*?</\1>", re.S)
_PASTED = re.compile(r"<pasted_content\b[^>]*>.*?</pasted_content>|\[Pasted text #\d+[^\]]*\]", re.S)
_IMAGE = re.compile(r"\[Image[^\]]*\]|\[Attached image[^\]]*\]")
_USER_REQUEST_INNER = re.compile(r"<user_request>(.*?)</user_request>", re.S)
_AG_WRAPPER = re.compile(
    r"<(external_mcp_app_[^>]+|t3_code_instructions|ADDITIONAL_METADATA|runtime_info|t3_context|CONTEXT_SUMMARY)\b[^>]*>.*?</\1>",
    re.S,
)
_COMMAND = re.compile(r"<command-name>\s*(.*?)\s*</command-name>", re.S)
_COMMAND_ARGS = re.compile(r"<command-args>(.*?)</command-args>", re.S)
# Claude Code's own commands change the session, not the work.
_SETTINGS_COMMANDS = {"model", "clear", "compact", "config", "resume", "mcp", "plugin", "login",
                      "logout", "effort", "fast", "permissions", "status", "cost", "context", "usage"}


def _unwrap_agent_prompt(text) -> str | None:
    """Strip Antigravity / T3 ACP XML framing around a person's prompt."""
    if not isinstance(text, str):
        return None
    inner = _USER_REQUEST_INNER.search(text)
    if inner:
        text = inner.group(1)
    else:
        text = _AG_WRAPPER.sub(" ", text)
        text = text.replace("<USER_REQUEST>", " ").replace("</USER_REQUEST>", " ")
    trimmed = text.strip()
    if trimmed.startswith(("Update on pull request #", "[Notice] All your subagents", "Task id \"")):
        return None
    return trimmed


# Keys and tokens people paste into a prompt: they never leave this script.
_SECRET = re.compile(
    r"AIza[\w-]{30,}|\bsk-[\w-]{16,}|\bgithub_pat_\w{20,}|\bgh[pousr]_\w{20,}|\bglpat-[\w-]{16,}|\bnpm_\w{20,}"
    r"|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\bxox[abeprs]-[\w-]{10,}|\b[rsp]k_(?:live|test)_\w{10,}|\bwhsec_\w{16,}"
    r"|\beyJ[\w-]{10,}\.[\w-]{10,}(?:\.[\w-]+)?|-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)"
    r"|(?<=://)[^\s/:@]+:[^\s/@]+(?=@)", re.S)
# "password: hunter2", "API_KEY=abc123def": the name stays, a value with a digit in it goes.
_SECRET_VALUE = re.compile(
    r"(?i)((?:api[ _-]?key|secret|token|passw(?:or)?d|passphrase|parola)[\"']?\s*(?:is\s+|to\s+|[:=]\s*)[\"']?)"
    r"(?=[^\s\"']*\d)[^\s\"',;]{6,}")


# Text a secret above has to contain: a text with none of it is left as it is, unsearched.
_SECRET_HINTS = ("AIza", "sk-", "github_pat_", "glpat-", "npm_", "AKIA", "ASIA", "xox", "k_live_", "k_test_",
                 "whsec_", "eyJ", "-----BEGIN", "://")
_SECRET_NAMES = ("key", "secret", "token", "passw", "passphrase", "parola")


def hide_secrets(text: str) -> str:
    if any(h in text for h in _SECRET_HINTS) or ("gh" in text and "_" in text):
        text = _SECRET.sub("[secret]", text)
    low = text.casefold()
    if any(w in low for w in _SECRET_NAMES):
        text = _SECRET_VALUE.sub(r"\1[secret]", text)
    return text


def clean_ask(text) -> str | None:
    """A person's prompt on one line, or None when it is not one: a tool result,
    a command's output, an injected notice, a one-word reply such as "ok"."""
    if not isinstance(text, str):
        return None
    command = _COMMAND.search(text)
    if command:
        if command.group(1).lstrip("/") in _SETTINGS_COMMANDS:
            return None
        args = _COMMAND_ARGS.search(text)
        text = command.group(1) + " " + (args.group(1) if args else "")
    text = _IMAGE.sub(" ", _PASTED.sub(" [pasted] ", _DROPPED_BLOCKS.sub(" ", text)))
    text = " ".join(hide_secrets(text).split())
    if text.startswith("/"):
        head = text.lstrip("/").split(" ", 1)[0].lower()
        if head in _SETTINGS_COMMANDS or " " not in text:
            return None
    if (len(text.split()) < 2 or text.startswith(("<", "[Request interrupted", "Caveat:", "# AGENTS.md",
                                                   "Context handoff (", "Delegated task node:",
                                                   "Update on pull request #"))):
        return None
    return text


def one_line(text) -> str:
    return " ".join(hide_secrets(text).split()) if isinstance(text, str) else ""


def shorten(text: str, n: int) -> str:
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def local_stamp(ts) -> str | None:
    """'YYYY-MM-DD HH:MM' in local time, from an ISO timestamp or epoch milliseconds."""
    try:
        if isinstance(ts, (int, float)):
            d = dt.datetime.fromtimestamp(ts / 1000)
        else:
            d = dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()
        return d.strftime("%Y-%m-%d %H:%M")
    except Exception:
        return None


def in_window(stamp: str | None, start: dt.date, end: dt.date) -> bool:
    return bool(stamp) and start.isoformat() <= stamp[:10] <= end.isoformat()


def is_standup_ask(ask: str) -> bool:
    """A request for this report is not work to report."""
    return ask.lstrip("/").split(" ")[0].split(":")[-1] == "standup"


def new_session(agent: str, ncwd: str | None = None) -> dict:
    return {"agent": agent, "ncwd": ncwd, "title": None, "turns": []}


def read_claude_session(path: str, unit: dict, start: dt.date, end: dt.date,
                        seen: set, agent: str = "Claude Code", place: str | None = None) -> dict:
    """The asks and replies of one Claude Code transcript. `place` is the folder a
    Cowork session mounted; Claude Code's own lines carry their folder and branch.
    `seen` holds prompt ids already read, because a resumed or forked session
    copies earlier lines into a new file."""
    session = new_session(agent, place)
    titles: dict = {}
    turn = None
    for o in read_log(path, claude_lines):
        if "title" in o:
            titles[o["type"]] = o["title"]
        elif o.get("ask"):
            ask, turn = o["ask"], None
            stamp = local_stamp(o.get("timestamp"))
            if not in_window(stamp, start, end):
                continue
            ncwd = place
            if place is None:
                ncwd = normalize_cwd(o.get("cwd"), unit["dev_roots"])
                if not path_matches(ncwd, unit["path"]):
                    continue
                if unit["branch"] and o.get("gitBranch") != unit["branch"]:
                    continue
            # Not the line's uuid: a forked session copies the line under a new one.
            key = (o.get("timestamp"), ask)
            if key in seen:
                continue
            seen.add(key)
            turn = {"at": stamp, "ask": ask, "reply": ""}
            session["ncwd"] = session["ncwd"] or ncwd
            # `claude -p` from a script or an orchestrator, not a person at a prompt.
            session["scripted"] = str(o.get("entrypoint") or "").startswith("sdk-")
            session["turns"].append(turn)
        elif turn is not None and not o.get("aside"):
            if o.get("reply"):
                turn["reply"] = o["reply"]
                add_said(turn, o.get("said"))
            if o.get("standup"):
                turn["standup"] = True
    session["title"] = titles.get("custom-title") or titles.get("ai-title") or titles.get("summary")
    return session


_TRANSCRIPTS: list = []


_FOUND: dict = {}


def files_like(*parts: str) -> list:
    """glob(**) over one folder, searched once per run: several readers walk the same ones."""
    pattern = os.path.join(*parts)
    if pattern not in _FOUND:
        _FOUND[pattern] = glob.glob(pattern, recursive=True)
    return list(_FOUND[pattern])


def claude_transcripts() -> list:
    """Every Claude Code transcript file, found once per run: three readers need them."""
    if not _TRANSCRIPTS:
        _TRANSCRIPTS.extend(glob.glob(os.path.join(PROJECTS_DIR, "**", "*.jsonl"), recursive=True))
    return list(_TRANSCRIPTS)


# ------------------------------- the logs ---------------------------------- #
# Claude Code, Cowork and Codex keep gigabytes of logs, and a year reads them
# all. Each log is read once, cut down to what the collectors use, and kept in
# CACHE_DB until the log changes. The prompts and replies in it have their
# secrets hidden, and a log that is deleted takes its copy with it.

CACHE_DB = os.path.join(CONFIG_DIR, "cache.sqlite")
# New processes start from nothing, never as a copy of this one and its threads.
SPAWN = multiprocessing.get_context("spawn")
_CACHE: list = []  # the open database, or None when it can't be used
_ENGINE: list = []  # what the cache was written by: this file and this Python
_READ: dict = {}  # (path, reader): ((size, mtime), what it read), for the other collectors in this run


def slim_claude(o: dict) -> dict | None:
    """What the collectors use of one line of a Claude Code transcript: a title, a
    person's prompt ("ask"), a tool's result ("tool"), or an agent's reply."""
    kind = o.get("type")
    if kind in ("custom-title", "ai-title", "summary"):
        return {"type": kind, "title": o.get("customTitle") or o.get("aiTitle") or o.get("summary")}
    msg = o.get("message")
    if not isinstance(msg, dict):
        return None
    content = msg.get("content")
    # A compaction summary repeats earlier prompts; they were read where they happened.
    aside = bool(o.get("isSidechain") or o.get("isMeta") or o.get("isCompactSummary"))
    out = {"type": kind, "timestamp": o.get("timestamp"), "cwd": o.get("cwd"), "gitBranch": o.get("gitBranch")}
    usage = msg.get("usage")
    if usage and isinstance(usage, dict):
        out.update(id=msg.get("id"), requestId=o.get("requestId"), model=msg.get("model"), usage=slim_usage(usage))
    if kind == "user" and not aside:
        if isinstance(content, list):
            if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
                return {**out, "tool": True}
            content = " ".join(b.get("text", "") for b in content
                               if isinstance(b, dict) and b.get("type") == "text")
        ask = clean_ask(content)
        if ask:
            return {**out, "ask": ask, "entrypoint": o.get("entrypoint")}
    elif kind == "assistant":
        out.update(id=msg.get("id"), requestId=o.get("requestId"))
        if aside:
            return {**out, "aside": True}
        for b in content if isinstance(content, list) else ():
            if not isinstance(b, dict):
                continue
            if b.get("type") == "text" and one_line(b.get("text")):
                out["reply"] = one_line(b.get("text"))
                note_said(out, b.get("text"))
            elif b.get("type") == "tool_use" and b.get("name") == "Skill" \
                    and is_standup_ask(str((b.get("input") or {}).get("skill", ""))):
                out["standup"] = True
        return out
    return out if "usage" in out else None


def slim_codex(o: dict) -> dict | None:
    """What the collectors use of one line of a Codex rollout. Older versions write
    `user_message` and `agent_message` events, newer ones `item_completed` items."""
    p = o.get("payload")
    if not isinstance(p, dict):
        return None
    kind, sub = o.get("type"), p.get("type")
    out = {"type": kind, "timestamp": o.get("timestamp"), "kind": sub, "cwd": p.get("cwd")}
    if kind in ("session_meta", "turn_context"):
        out["model"] = p.get("model")
    if kind == "session_meta":
        # `codex exec` (a script, another agent), a scheduled automation, or a thread an agent started.
        out["scripted"] = (p.get("source") == "exec" or isinstance(p.get("source"), dict)
                           or p.get("thread_source") in ("automation", "subagent", "agent_created_thread"))
    if kind != "event_msg":
        return out
    ask = reply = None
    if sub == "token_count":
        info = p.get("info") or {}
        out.update(last=info.get("last_token_usage"), total=info.get("total_token_usage"))
    elif sub == "user_message":
        ask = p.get("message")
    elif sub == "agent_message":
        reply = p.get("message")
    elif sub == "item_completed":
        item = p.get("item") or {}
        text = " ".join(c.get("text", "") for c in item.get("content") or []
                        if isinstance(c, dict) and c.get("type") in ("text", "Text"))
        if item.get("type") == "UserMessage":
            ask = text
        elif item.get("type") == "AgentMessage":
            reply = text
    if ask is not None:
        out["ask"] = clean_ask(ask)
    elif one_line(reply):
        out.update(reply=one_line(reply), said=said_in(reply))
    return out


def codex_rollouts(every: bool = False) -> list:
    """Every Codex rollout: those still open (.jsonl), and the finished ones Codex
    compresses (.jsonl.zst) where they can be opened, or all of them with `every`."""
    files = [f for root in ("sessions", "archived_sessions")
             for f in files_like(CODEX_DIR, root, "**", "rollout-*.jsonl*")]
    open_ = {f for f in files if f.endswith(".jsonl")}
    shut = [f for f in files if f.endswith(".jsonl.zst") and f[:-4] not in open_]
    return sorted(open_) + (shut if every or can_unzip() else [])


def can_unzip() -> bool:
    return _unzipper() is not None


def _zstd():
    try:
        from compression import zstd  # Python 3.14 and later
        return zstd
    except ImportError:
        return None


# Where a Python 3.14 or later may be when Standup runs on an older one: it opens .zst on its own.
_NEWER_PYTHONS = ("/opt/homebrew/bin/python3.*", "/usr/local/bin/python3.*", "/usr/bin/python3.*",
                  "/Library/Frameworks/Python.framework/Versions/3.*/bin/python3",
                  "~/.local/bin/python3.*", "~/.local/share/uv/python/cpython-3.*/bin/python3",
                  "~/.pyenv/versions/3.*/bin/python3", "~/AppData/Local/Programs/Python/Python3*/python.exe")
_UNZIP_PY = "import sys,shutil,compression.zstd as z\nwith z.open(sys.argv[1],'rb') as f: shutil.copyfileobj(f,sys.stdout.buffer,1<<20)"


def _newer_python():
    """A Python on this computer that can open .zst, newest first, or None."""
    def minor(path):
        m = re.search(r"3\.(\d+)|Python3(\d\d)", path)
        return int(m.group(1) or m.group(2)) if m else 0
    found = {f for g in _NEWER_PYTHONS for f in glob.glob(os.path.expanduser(g)) if minor(f) >= 14}
    found |= {f for n in range(14, 40) for f in [shutil.which(f"python3.{n}")] if f}
    here = os.path.realpath(sys.executable)
    for py in [*sorted(found, key=minor, reverse=True), shutil.which("python3"), shutil.which("python")]:
        if py and os.path.realpath(py) != here and os.access(py, os.X_OK):
            try:
                if subprocess.run([py, "-I", "-c", "import compression.zstd"], capture_output=True, timeout=10).returncode == 0:
                    return py
            except (OSError, subprocess.SubprocessError):
                pass
    return None


@functools.lru_cache(maxsize=None)
def _unzipper():
    """How this computer opens a .zst: this Python, the zstd command, or a newer Python. None: it can't."""
    if _zstd():
        return ("here", None)
    if shutil.which("zstd"):
        return ("zstd", shutil.which("zstd"))
    py = _newer_python()
    return ("python", py) if py else None


def _install_unzip() -> str:
    """One way to let Standup open Codex's compressed sessions on this computer: a command, or a page."""
    if sys.platform == "win32":
        return "winget install Python.Python.3.14" if shutil.which("winget") else "https://www.python.org/downloads/windows/"
    tools = (("brew", "brew install zstd"),) if sys.platform == "darwin" else (
        ("apt-get", "sudo apt-get install -y zstd"), ("dnf", "sudo dnf install -y zstd"), ("pacman", "sudo pacman -S --noconfirm zstd"))
    for tool, command in (*tools, ("uv", "uv python install 3.14")):
        if shutil.which(tool):
            return command
    return "https://www.python.org/downloads/macos/" if sys.platform == "darwin" else "https://www.python.org/downloads/"


def codex_unread():
    """What Standup leaves out because it can't open Codex's compressed sessions, and how to fix it."""
    if not os.path.isdir(CODEX_DIR) or can_unzip():
        return None
    shut = [f for f in codex_rollouts(every=True) if f.endswith(".zst")]
    if not shut:
        return None
    return {"left_out": f"{len(shut):,} finished Codex session{'s' if len(shut) != 1 else ''}: Codex compresses them, "
                        "and nothing on this computer can open them.",
            "install": _install_unzip()}


@contextlib.contextmanager
def _open_log(path: str):
    """A log's bytes, decompressed when it is a .zst."""
    if not path.endswith(".zst"):
        with open(path, "rb") as fh:
            yield fh
        return
    kind, tool = _unzipper() or ("zstd", "zstd")
    if kind == "here":
        with _zstd().open(path, "rb") as fh:
            yield fh
        return
    command = [tool, "-dcq", path] if kind == "zstd" else [tool, "-I", "-c", _UNZIP_PY, path]
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL) as unzip:
        yield unzip.stdout


def claude_lines(path: str, part=None) -> tuple:
    return _lines(path, slim_claude, part)


def codex_lines(path: str, part=None) -> tuple:
    return _lines(path, slim_codex, part)


def grok_lines(path: str, part=None) -> tuple:
    return _lines(path, slim_grok, part)


def history_lines(path: str, part=None) -> tuple:
    return _lines(path, slim_history, part)


# A log an agent is still writing grows at the end, so only what was added is read:
# readers of whole lines keep where they stopped and the first bytes of the log.
HEAD = 4096


def _lines(path: str, slim, part=None) -> tuple:
    """(rows from every whole line, the bytes they span, the log's first bytes, rows
    from a last line with no newline yet). `part` is a former result to go on from."""
    rows, at = (list(part[0]), part[1]) if part else ([], 0)
    head = part[2] if part else b""
    tail = []
    whole = path.endswith(".zst")  # a compressed log is finished: it never grows
    try:
        with _open_log(path) as fh:
            if not whole:
                head = head or fh.read(HEAD)
                fh.seek(at)
            for raw in fh:
                line = raw.decode("utf-8", "replace")
                kept = None
                if not line.startswith(API_RECORD):
                    try:
                        o = json.loads(line)
                    except ValueError:
                        o = None
                    kept = slim(o) if isinstance(o, dict) else None
                    if kept:
                        kept = {k: v for k, v in kept.items() if v is not None or k == "title"}
                if not raw.endswith(b"\n"):
                    tail = [kept] if kept else []
                    break
                at += len(raw)
                if kept:
                    rows.append(kept)
    except OSError:
        pass
    return rows, at, head, tail


def _goes_on(path: str, part) -> bool:
    """Whether a log only grew since `part` was read from it."""
    if path.endswith(".zst"):
        return False
    try:
        with open(path, "rb") as fh:
            if fh.read(len(part[2])) != part[2]:
                return False
            if part[1]:
                fh.seek(part[1] - 1)
                return fh.read(1) == b"\n"
            return True
    except OSError:
        return False


def slim_grok(o: dict) -> dict | None:
    """What the collectors use of one line of a Grok CLI updates.jsonl."""
    ts = o.get("timestamp")
    if not isinstance(ts, (int, float)):
        return None
    update = ((o.get("params") or {}).get("update")) or {}
    kind = update.get("sessionUpdate")
    out = {"ts": ts, "kind": kind}
    if kind in ("user_message_chunk", "agent_message_chunk"):
        content = update.get("content")
        text = content.get("text", "") if isinstance(content, dict) else (content if isinstance(content, str) else "")
        out["text"] = hide_secrets(text) if isinstance(text, str) else ""
    elif kind == "turn_completed":
        u = update.get("usage") or {}
        out["usage"] = {name: {k: m.get(k) for k in ("cachedReadTokens", "inputTokens", "cacheCreationTokens",
                                                     "outputTokens", "modelCalls")}
                        for name, m in (u.get("modelUsage") or {None: u}).items()}
    return out


def slim_history(o: dict) -> dict | None:
    """A prompt in Claude Code's history.jsonl, when it is one."""
    ts = o.get("timestamp")
    disp = o.get("display")
    if not isinstance(ts, (int, float)) or not isinstance(disp, str) or disp.lstrip().startswith("/"):
        return None
    ask = clean_ask(disp)
    if ask is None or is_standup_ask(ask):
        return None
    return {"timestamp": ts, "ask": ask, "project": o.get("project"), "sessionId": o.get("sessionId")}


def open_cache():
    """The database of logs read, or None when it can't be opened or written, as in
    a sandbox. Emptied when this file changes, and rid of logs that are gone."""
    if _CACHE:
        return _CACHE[0]
    db = None
    try:
        with open(os.path.abspath(__file__), "rb") as fh:
            engine = hashlib.sha256(fh.read() + sys.version.encode()).hexdigest()
        _ENGINE.append(engine)
        os.makedirs(CONFIG_DIR, exist_ok=True)
        os.close(os.open(CACHE_DB, os.O_CREAT | os.O_RDWR, 0o600))
        db = sqlite3.connect(CACHE_DB, timeout=10, isolation_level=None)
        db.execute("PRAGMA synchronous=OFF")
        db.execute("PRAGMA secure_delete=ON")
        db.execute("DROP TABLE IF EXISTS logs")
        db.execute("CREATE TABLE IF NOT EXISTS reads (path TEXT, reader TEXT, engine TEXT, size INT, mtime INT, "
                   "data BLOB, PRIMARY KEY (path, reader))")
        db.execute("DELETE FROM reads WHERE engine != ?", (engine,))
        gone = [(p,) for (p,) in db.execute("SELECT DISTINCT path FROM reads").fetchall() if not os.path.exists(p)]
        db.executemany("DELETE FROM reads WHERE path = ?", gone)
    except (OSError, sqlite3.Error) as e:
        # A damaged file is thrown away, for the next run to start again.
        if isinstance(e, sqlite3.DatabaseError) and not isinstance(e, sqlite3.OperationalError):
            with contextlib.suppress(OSError):
                os.unlink(CACHE_DB)
        db = None
    _CACHE.append(db)
    return db


def _pack(value) -> bytes:
    return zlib.compress(marshal.dumps(value), 1)


def _read_packed(path: str, reader: str) -> bytes:
    """For a worker process: one log read and packed."""
    return _pack(globals()[reader](path))


def read_log(path: str, reader) -> list:
    """What `reader` takes from one log, from the cache when the log has not changed
    since. Each reader is a function of the path that returns plain data."""
    return read_logs([path], reader)[0]


def read_logs(paths: list, reader) -> list:
    """read_log() over many logs. Those not in the cache are read on every core
    when there are enough of them to be worth starting the processes."""
    name = reader.__name__
    lines = name.endswith("_lines")
    stats = []
    for path in paths:
        try:
            st = os.stat(path)
            stats.append((path, st.st_size, st.st_mtime_ns))
        except OSError:
            stats.append((path, -1, -1))
    found, before = {}, {}
    missing = []
    for key in stats:
        held = _READ.get((key[0], name))
        if key[1] < 0:
            found[key] = ([], 0, b"", []) if lines else []
        elif held and held[0] == key[1:]:
            found[key] = held[1]
        else:
            missing.append(key)
    db = open_cache()
    if db and missing:
        try:
            rows = {}
            for i in range(0, len(missing), 500):
                part = missing[i:i + 500]
                rows.update((p, (s, m, d)) for p, s, m, d in db.execute(
                    f"SELECT path, size, mtime, data FROM reads WHERE reader = ? AND path IN ({','.join('?' * len(part))})",
                    (name, *(k[0] for k in part))))
            for key in missing:
                if key[0] not in rows:
                    continue
                size, mtime, data = rows[key[0]]
                value = marshal.loads(zlib.decompress(data))
                if (size, mtime) == key[1:]:
                    found[key] = value
                elif lines and size <= key[1]:
                    before[key] = value
        except (sqlite3.Error, zlib.error, ValueError, EOFError, TypeError):
            pass
    unread = [k for k in missing if k not in found]
    unread.sort(key=lambda k: -k[1])
    grew = [k for k in unread if k in before and _goes_on(k[0], before[k])]
    new = [k for k in unread if k not in grew]
    packed = iter(())
    pool = None
    if len(new) > 4 and sum(k[1] for k in new) > 32_000_000:
        try:
            pool = ProcessPoolExecutor(max_workers=min(len(new), os.cpu_count() or 2), mp_context=SPAWN)
            packed = zip(new, pool.map(_read_packed, [k[0] for k in new], [name] * len(new)))
        except Exception:  # no processes here (a sandbox): one at a time
            pool = None
    if pool is None:
        packed = ((k, _pack(reader(k[0]))) for k in new)
    grown = ((k, _pack(reader(k[0], before[k]))) for k in grew)
    try:
        # Kept as each one is read: a run stopped halfway still leaves its work.
        for key, data in itertools.chain(grown, packed):
            found[key] = marshal.loads(zlib.decompress(data))
            if db:
                with contextlib.suppress(sqlite3.Error):
                    db.execute("INSERT OR REPLACE INTO reads VALUES (?, ?, ?, ?, ?, ?)",
                               (key[0], name, _ENGINE[-1], key[1], key[2], data))
    finally:
        if pool:
            pool.shutdown()
    for key in stats:
        _READ[(key[0], name)] = (key[1:], found[key])
    return [found[key][0] + found[key][3] if lines else found[key] for key in stats]


# Claude Code's API request records (`{"type":"api-request…`) are a third of a
# recent transcript's bytes and never hold a message, so they are skipped unread.
# Only a line that starts with this text is skipped, so nothing else can be.
API_RECORD = '{"type":"api-request'


def changed_since(path: str, start: dt.date) -> bool:
    """A file last written before the window holds nothing in it."""
    try:
        return dt.date.fromtimestamp(os.path.getmtime(path)) >= start
    except OSError:
        return False


def _claude_history_sessions(unit: dict, start: dt.date, end: dt.date,
                             surviving_sids: set, seen_asks: set) -> list:
    """Backfill Claude Code prompts from ~/.claude/history.jsonl for sessions whose
    .jsonl transcript was pruned by Claude Code's cleanupPeriodDays retention.

    Skipped when filtering to one branch (history.jsonl does not record gitBranch).
    Deduplicated by sessionId against surviving transcripts, and by (minute, ask)
    against every already-read turn so nothing is counted twice."""
    if unit.get("branch") or not os.path.isfile(CLAUDE_HISTORY):
        return []
    grouped: dict = {}
    no_sid_last: dict = {}  # ncwd -> (last_epoch, session)
    no_sid_sessions: list = []
    for o in read_log(CLAUDE_HISTORY, history_lines):
        ts = o["timestamp"]
        stamp = local_stamp(ts)
        if not in_window(stamp, start, end):
            continue
        ask = o["ask"]
        ncwd = normalize_cwd(o.get("project"), unit["dev_roots"])
        if not path_matches(ncwd, unit["path"]):
            continue
        sid = o.get("sessionId")
        if sid and sid in surviving_sids:
            continue
        key = (stamp, ask)
        if key in seen_asks:
            continue
        seen_asks.add(key)
        turn = {"at": stamp, "ask": ask, "reply": ""}
        if sid:
            session = grouped.get(sid)
            if session is None:
                session = grouped[sid] = new_session("Claude Code", ncwd)
                session["history_only"] = True
            session["turns"].append(turn)
        else:
            epoch = ts / 1000.0
            prev = no_sid_last.get(ncwd)
            if prev is None or epoch - prev[0] > 45 * 60:
                session = new_session("Claude Code", ncwd)
                session["history_only"] = True
                no_sid_sessions.append(session)
            else:
                session = prev[1]
            no_sid_last[ncwd] = (epoch, session)
            session["turns"].append(turn)
    return list(grouped.values()) + no_sid_sessions


def claude_code_sessions(unit: dict, start: dt.date, end: dt.date) -> list:
    seen: set = set()
    files = claude_transcripts()
    top = [f for f in files if "/subagents/" not in f]
    surviving_sids = {os.path.splitext(os.path.basename(f))[0] for f in top}
    sessions = [read_claude_session(f, unit, start, end, seen)
                for f in top if changed_since(f, start)]
    seen_asks = {(t["at"], t["ask"]) for s in sessions for t in s["turns"]}
    sessions.extend(_claude_history_sessions(unit, start, end, surviving_sids, seen_asks))
    return sessions


def cowork_sessions(unit: dict, start: dt.date, end: dt.date) -> list:
    seen: set = set()
    cache: dict = {}
    out = []
    for root in COWORK_ROOTS:
        for f in files_like(root, "**", ".claude", "projects", "**", "*.jsonl"):
            if "/subagents/" in f or not changed_since(f, start):
                continue
            folders = cowork_session_folders(f, cache)
            if not folders_match(folders, unit["path"]):
                continue
            place = next((normalize_cwd(ff, unit["dev_roots"]) for ff in folders
                          if ff and folders_match([ff], unit["path"])), unit["path"])
            out.append(read_claude_session(f, unit, start, end, seen, "Cowork", place))
    return out


def codex_sessions(unit: dict, start: dt.date, end: dt.date) -> list:
    """Asks and replies from Codex rollouts. Older versions write `user_message`
    and `agent_message` events, newer ones `item_completed` items; both are read."""
    out = []
    for f in codex_rollouts():
        if not changed_since(f, start):
            continue
        session = new_session("Codex")
        cwd = None
        turn = None
        for o in read_log(f, codex_lines):
            if o.get("type") in ("session_meta", "turn_context"):
                cwd = o.get("cwd") or cwd
                if o.get("type") == "session_meta":
                    session["scripted"] = bool(o.get("scripted"))
                continue
            if o.get("ask"):
                ask = o["ask"]
                if turn is not None and turn["ask"] == ask:
                    continue  # the same prompt, written by both event kinds
                if not session["turns"] and ask.startswith("Automation: ") and " Automation ID: " in ask:
                    session["scripted"] = True  # an automation, from before Codex marked them
                turn = None
                stamp = local_stamp(o.get("timestamp"))
                ncwd = normalize_cwd(cwd, unit["dev_roots"])
                if not in_window(stamp, start, end) or not path_matches(ncwd, unit["path"]):
                    continue
                turn = {"at": stamp, "ask": ask, "reply": ""}
                session["ncwd"] = session["ncwd"] or ncwd
                session["turns"].append(turn)
            elif turn is not None and o.get("reply"):
                if o["reply"] != turn["reply"]:  # not the same message, written by both event kinds
                    add_said(turn, o.get("said"))
                turn["reply"] = o["reply"]
        out.append(session)
    return out


def opencode_sessions(unit: dict, start: dt.date, end: dt.date) -> list:
    """Asks and replies from opencode's SQLite store: each message's text parts."""
    db = _ro_db(OPENCODE_DB)
    if db is None:
        return []
    since_ms = int(dt.datetime.combine(start, dt.time()).timestamp() * 1000)
    try:
        places = {sid: (directory, title) for sid, directory, title in
                  db.execute("select id, directory, title from session")}
        rows = db.execute(
            "select p.session_id, p.message_id, p.time_created, m.data, p.data from part p "
            "join message m on m.id = p.message_id where p.time_created >= ? "
            "order by p.time_created", (since_ms,)).fetchall()
    except Exception:
        return []
    finally:
        db.close()
    sessions: dict = {}
    turns: dict = {}
    for sid, mid, created, mdata, pdata in rows:
        try:
            role = json.loads(mdata).get("role")
            part = json.loads(pdata)
        except Exception:
            continue
        if part.get("type") != "text" or part.get("synthetic"):
            continue
        directory, title = places.get(sid, (None, None))
        ncwd = normalize_cwd(directory, unit["dev_roots"])
        stamp = local_stamp(created)
        if not in_window(stamp, start, end) or not path_matches(ncwd, unit["path"]):
            continue
        session = sessions.setdefault(sid, new_session("opencode", ncwd))
        session["title"] = title
        if role == "user":
            turn = turns.get(mid)
            if turn is None:
                turn = turns[mid] = {"at": stamp, "ask": "", "reply": "", "raw": ""}
                session["turns"].append(turn)
            turn["raw"] += " " + (part.get("text") or "")
            turn["ask"] = clean_ask(turn["raw"]) or ""
        elif role == "assistant" and session["turns"] and one_line(part.get("text")):
            session["turns"][-1]["reply"] = one_line(part.get("text"))
            note_said(session["turns"][-1], part.get("text"))
    for session in sessions.values():
        session["turns"] = [{k: v for k, v in t.items() if k != "raw"} for t in session["turns"] if t["ask"]]
    return list(sessions.values())


def _is_delegated_start(starts: dict, agent: str, t0: dt.datetime | None) -> bool:
    if t0 is None:
        return False
    times = starts.get(T3_PROVIDERS.get(agent), [])
    if not times:
        return False
    i = bisect.bisect_left(times, t0.timestamp() - DELEGATION_WINDOW)
    return i < len(times) and times[i] <= t0.timestamp() + DELEGATION_WINDOW


def antigravity_sessions(unit: dict, start: dt.date, end: dt.date) -> list:
    """Asks and replies from Antigravity transcript.jsonl files, skipping T3-delegated
    subagent runs so only a person's own prompts are counted."""
    starts = delegation_starts()
    index: dict = {}
    newest: dict = {}
    for store in antigravity_stores():
        for cid, place in _antigravity_index(store).items():
            if place[0] or cid not in index:
                index[cid] = place
        for f in files_like(store, "brain", "*", ".system_generated", "logs", "transcript.jsonl"):
            if not changed_since(f, start):
                continue
            cid = f.split(os.sep)[-4]
            try:
                size = os.path.getsize(f)
            except OSError:
                continue
            if size > newest.get(cid, (0, ""))[0]:
                newest[cid] = (size, f)
    named = _project_pattern(unit)
    out = []
    for cid, (_size, f) in newest.items():
        folders, parent = index.get(cid, ([], None))
        folders = folders + (index.get(parent, ([], None))[0] if parent else [])
        cwd = next((p for p in folders if any(path_matches(p, r) for r in unit["dev_roots"])), None)
        if not cwd and named:
            try:
                with open(f, encoding="utf-8", errors="replace") as fh:
                    cwd = _most_named(named, [fh.read()])
            except OSError:
                pass
        cwd = cwd or (folders[0] if folders else None)
        ncwd = normalize_cwd(cwd, unit["dev_roots"])
        if not path_matches(ncwd, unit["path"]):
            continue
        session = new_session("Antigravity", ncwd)
        first_t = None
        turn = None
        for o in _jsonl(f):
            t = _local_time(o.get("created_at"))
            if not t:
                continue
            if first_t is None or t < first_t:
                first_t = t
            kind = o.get("type")
            if kind == "USER_INPUT" and o.get("source") == "USER_EXPLICIT":
                raw = _unwrap_agent_prompt(o.get("content"))
                ask = clean_ask(raw)
                if ask is None:
                    continue
                turn = None
                stamp = t.strftime("%Y-%m-%d %H:%M")
                if not in_window(stamp, start, end):
                    continue
                turn = {"at": stamp, "ask": ask, "reply": ""}
                session["turns"].append(turn)
            elif kind == "PLANNER_RESPONSE" and turn is not None:
                text = o.get("content")
                if one_line(text):
                    turn["reply"] = one_line(text)
                    note_said(turn, text)
        if session["turns"] and not _is_delegated_start(starts, "Antigravity", first_t):
            out.append(session)
    return out


def grok_sessions(unit: dict, start: dt.date, end: dt.date) -> list:
    """Asks and replies from Grok CLI updates.jsonl sessions, skipping T3-delegated runs."""
    starts = delegation_starts()
    out = []
    for f in files_like(GROK_SESSIONS_DIR, "*", "*", "updates.jsonl"):
        if not changed_since(f, start):
            continue
        info = load_json(os.path.join(os.path.dirname(f), "summary.json"))
        cwd = (info.get("info") or {}).get("cwd")
        ncwd = normalize_cwd(cwd, unit["dev_roots"])
        if not path_matches(ncwd, unit["path"]):
            continue
        session = new_session("Grok", ncwd)
        first_t = None
        last_ask_t = None
        raw_turns: list = []
        for o in read_log(f, grok_lines):
            t = _local_time(o["ts"] * 1000)
            if not t:
                continue
            if first_t is None or t < first_t:
                first_t = t
            kind, text = o.get("kind"), o.get("text", "")
            if kind == "user_message_chunk":
                if not raw_turns or last_ask_t is None or (t - last_ask_t).total_seconds() > 2:
                    raw_turns.append({"at": t.strftime("%Y-%m-%d %H:%M"), "raw_ask": text, "raw_reply": ""})
                else:
                    raw_turns[-1]["raw_ask"] += text
                last_ask_t = t
            elif kind == "agent_message_chunk" and raw_turns and text:
                raw_turns[-1]["raw_reply"] += text
        if _is_delegated_start(starts, "Grok", first_t):
            continue
        for rt in raw_turns:
            if not in_window(rt["at"], start, end):
                continue
            ask = clean_ask(rt["raw_ask"])
            if ask is None:
                continue
            turn = {"at": rt["at"], "ask": ask, "reply": one_line(rt["raw_reply"])}
            if rt["raw_reply"]:
                note_said(turn, rt["raw_reply"])
            session["turns"].append(turn)
        if session["turns"]:
            out.append(session)
    return out


def gemini_sessions(unit: dict, start: dt.date, end: dt.date) -> list:
    """Asks and replies from Gemini CLI chats under ~/.gemini/tmp/<project>/chats/."""
    dirs = gemini_project_dirs(unit["dev_roots"])
    out = []
    for f in files_like(GEMINI_DIR, "tmp", "*", "chats", "session-*.json*"):
        if not changed_since(f, start):
            continue
        cwd = dirs.get(os.path.basename(os.path.dirname(os.path.dirname(f))))
        ncwd = normalize_cwd(cwd, unit["dev_roots"])
        if not path_matches(ncwd, unit["path"]):
            continue
        if f.endswith(".jsonl"):
            messages = [o for o in _jsonl(f) if isinstance(o, dict) and o.get("type")]
        else:
            messages = (load_json(f) or {}).get("messages") or []
        session = new_session("Gemini CLI", ncwd)
        turn = None
        for m in messages:
            t = _local_time(m.get("timestamp"))
            if not t:
                continue
            content = m.get("content")
            if isinstance(content, list):
                content = " ".join(c.get("text", "") for c in content if isinstance(c, dict))
            if m.get("type") == "user":
                ask = clean_ask(content)
                if ask is None:
                    continue
                turn = None
                stamp = t.strftime("%Y-%m-%d %H:%M")
                if not in_window(stamp, start, end):
                    continue
                turn = {"at": stamp, "ask": ask, "reply": ""}
                session["turns"].append(turn)
            elif m.get("type") == "gemini" and turn is not None and one_line(content):
                turn["reply"] = one_line(content)
                note_said(turn, content)
        if session["turns"]:
            out.append(session)
    return out


def cursor_sessions(unit: dict, start: dt.date, end: dt.date) -> list:
    """Asks and replies from Cursor's editor SQLite store (state.vscdb)."""
    db = _ro_db(CURSOR_DB) or _ro_db(CURSOR_DB_LINUX)
    if db is None:
        return []
    bubbles = "select key, value from cursorDiskKV where key >= 'bubbleId:' and key < 'bubbleId;'"
    oldest = (dt.datetime.combine(start - dt.timedelta(days=2), dt.time())).strftime("%Y-%m-%d")
    try:
        folders = {}
        for cid, value in db.execute("select composerId, value from composerHeaders"):
            try:
                uri = (json.loads(value or "{}").get("workspaceIdentifier") or {}).get("uri") or {}
            except ValueError:
                uri = {}
            folders[cid] = uri.get("fsPath") or uri.get("path")
        try:
            rows = db.execute(bubbles + " and json_extract(value, '$.createdAt') >= ?", (oldest,)).fetchall()
        except sqlite3.Error:
            rows = db.execute(bubbles).fetchall()
        chats: dict = {}
        for key, value in rows:
            chats.setdefault(key.split(":")[1], []).append(value)
    except sqlite3.Error:
        return []
    finally:
        db.close()
    named = _project_pattern(unit)
    out = []
    for cid, values in chats.items():
        cwd = folders.get(cid) or _most_named(named, values)
        ncwd = normalize_cwd(cwd, unit["dev_roots"])
        if not path_matches(ncwd, unit["path"]):
            continue
        parsed = []
        for value in values:
            try:
                b = json.loads(value)
            except ValueError:
                continue
            t = _local_time(b.get("createdAt"))
            if t:
                parsed.append((t, b))
        parsed.sort(key=lambda pair: pair[0])
        session = new_session("Cursor", ncwd)
        turn = None
        for t, b in parsed:
            text = b.get("text")
            if b.get("type") == 1:
                ask = clean_ask(text)
                if ask is None:
                    continue
                turn = None
                stamp = t.strftime("%Y-%m-%d %H:%M")
                if not in_window(stamp, start, end):
                    continue
                turn = {"at": stamp, "ask": ask, "reply": ""}
                session["turns"].append(turn)
            elif turn is not None and one_line(text):
                turn["reply"] = one_line(text)
                note_said(turn, text)
        if session["turns"]:
            out.append(session)
    return out


_T3_AGENT_MAP = {
    "claudeAgent": ("claude", "Claude Code"),
    "codex": ("codex", "Codex"),
    "cursor": ("cursor", "Cursor"),
    "antigravity": ("antigravity", "Antigravity"),
    "grok": ("grok", "Grok"),
}


def t3_sessions(unit: dict, start: dt.date, end: dt.date, agents: set, seen_keys: set) -> list:
    """Backfill human prompts from T3 Code's SQLite store (statev2.sqlite) that were not
    already captured by a native agent reader (e.g. Cursor SDK runs whose index.db keeps no
    prompt text, or older pruned Claude/Codex transcripts).

    Only human-authored messages (`createdBy = 'user'`) on non-subagent threads are kept,
    deduplicated against `seen_keys` within ±1 minute on `(agent, minute, ask_key)`."""
    if unit.get("branch"):
        return []
    db = _ro_db(T3_STATE)
    if db is None:
        return []
    try:
        subagent_threads = {
            r[0] for r in db.execute(
                "select distinct child_thread_id from orchestration_v2_projection_subagents "
                "where child_thread_id is not null"
            )
        }
        rows = db.execute(
            "select m.thread_id, t.default_provider, t.title, p.workspace_root, "
            "m.role, m.created_at, m.payload_json "
            "from orchestration_v2_projection_messages m "
            "join orchestration_v2_projection_threads t on t.thread_id = m.thread_id "
            "left join projection_projects p on p.project_id = t.project_id "
            "where m.role in ('user', 'assistant') "
            "order by m.thread_id, m.created_at"
        ).fetchall()
    except Exception:
        return []
    finally:
        db.close()

    by_thread: dict = {}
    for tid, provider, title, workspace_root, role, created_at, payload_json in rows:
        if tid in subagent_threads:
            continue
        mapped = _T3_AGENT_MAP.get(provider)
        if not mapped or mapped[0] not in agents:
            continue
        agent_name = mapped[1]
        ncwd = normalize_cwd(workspace_root, unit["dev_roots"])
        if not path_matches(ncwd, unit["path"]):
            continue
        t = _local_time(created_at)
        if not t:
            continue
        try:
            payload = json.loads(payload_json) if payload_json else {}
        except ValueError:
            continue
        if not isinstance(payload, dict):
            continue
        text = payload.get("text")
        if role == "user":
            if payload.get("createdBy") != "user":
                continue
            ask = clean_ask(text)
            if ask is None or is_standup_ask(ask):
                continue
            stamp = t.strftime("%Y-%m-%d %H:%M")
            if not in_window(stamp, start, end):
                continue
            ask_key = ask[:80].lower()
            # Deduplicate within ±1 minute against native agent transcripts.
            dup = False
            for delta in (0, -60, 60):
                probe = (t + dt.timedelta(seconds=delta)).strftime("%Y-%m-%d %H:%M")
                if (agent_name, probe, ask_key) in seen_keys:
                    dup = True
                    break
            if dup:
                continue
            seen_keys.add((agent_name, stamp, ask_key))
            session = by_thread.get(tid)
            if session is None:
                session = by_thread[tid] = new_session(agent_name, ncwd)
                session["title"] = title
                if agent_name != "Cursor":  # its run keeps the tokens; for the others the log is gone
                    session["history_only"] = True
            session["turns"].append({"at": stamp, "ask": ask, "reply": ""})
        elif role == "assistant" and tid in by_thread and by_thread[tid]["turns"] and one_line(text):
            last_turn = by_thread[tid]["turns"][-1]
            if not last_turn["reply"]:
                last_turn["reply"] = one_line(text)
                note_said(last_turn, text)
    return list(by_thread.values())


def fit_session(row: dict, ask_n: int, reply_n: int, keep: int) -> dict:
    """A session trimmed to `keep` asks (its first and its last ones) and to the
    given lengths."""
    turns = row["turns"]
    if len(turns) > keep:
        turns = turns[: keep - keep // 2] + turns[len(turns) - keep // 2:]
    fitted = {**row, "turns": []}
    for t in turns:
        out = {"at": t["at"], "ask": shorten(t["ask"], ask_n)}
        if reply_n and t["reply"]:
            out["reply"] = shorten(t["reply"], reply_n)
        fitted["turns"].append(out)
    if len(row["turns"]) > len(turns):
        fitted["more_asks"] = len(row["turns"]) - len(turns)
    return fitted


def text_size(rows: list) -> int:
    """What the rows add to the report, keys and all."""
    return len(json.dumps(rows, ensure_ascii=False))


def merge_scripted(rows: list) -> list:
    """One row per repo, agent and day for scripted runs, which come in dozens or
    hundreds (a review fanned out, a batch of images). `sessions` says how many
    runs it stands for; the first asks of the first three say what they were for."""
    merged: dict = {}
    out = []
    for row in rows:
        if not row.get("scripted"):
            out.append(row)
            continue
        key = (row["repo"], row["agent"], row["days"][0], row.get("personal"), row.get("group"))
        held = merged.get(key)
        if held is None:
            held = merged[key] = {**row, "title": None, "sessions": 0, "turns": []}
            out.append(held)
        held["sessions"] += 1
        if len(held["turns"]) < 3:
            held["turns"].append(row["turns"][0])
    return out


# How a person talks to their agents, counted over every ask before any trimming.
POLITE_RE = re.compile(
    r"\b(please|pls|plz|thank|thanks|thx|cheers|appreciate|great job|nice work|awesome|perfect)\b",
    re.IGNORECASE)
NO_RE = re.compile(
    r"\b(no|nope|don't|dont|stop|wrong|fix|revert|undo|actually|wait|never|broken|still not|why did)\b",
    re.IGNORECASE)
# A longer ask is a brief or a paste, where "no" and "fix" turn up by accident.
# Tone is counted only in the asks a person types in one go.
TYPED_WORDS = 60
_PUNCTUATION = re.compile(r"[^\w\s']")


# What agents say back, counted in every message an agent wrote to the person:
# (key, the phrase as a poster prints it, what counts as saying it). English only.
SAYS = (
    ("absolutely_right", "You're absolutely right", r"\byou(?:'| a)re absolutely (?:right|correct)"),
    # Not "you're absolutely right": that has the line above to itself.
    ("youre_right", "You're right", r"\byou(?:'| a)re (?:right|correct)\b"),
    ("good_catch", "Good catch", r"\b(?:good|great|nice) catch\b"),
    ("sorry", "I apologize", r"\b(?:i apologi[sz]e|my apologies|apologies for|sorry (?:about|for) that|i'm sorry)\b"),
    ("great_question", "Great question", r"\b(?:great|good|excellent) question\b"),
    ("perfect", "Perfect!", r"\bperfect[!.]"),
    ("see_the_issue", "I see the issue", r"\b(?:i (?:can )?see|i found|found) the (?:issue|problem|bug)\b"),
    ("should_work", "Should work now", r"\bshould (?:now )?(?:work|be (?:fixed|working|resolved))(?: now)?\b"),
    ("different_approach", "Let me try a different approach", r"\b(?:a|another) different approach\b|\banother approach\b"),
    ("let_me", "Let me", r"\blet me\b"),
    ("production_ready", "Production-ready", r"\bproduction[- ]ready\b"),
    ("comprehensive", "Comprehensive", r"\bcomprehensive\b"),
    ("tests_pass", "All tests pass", r"\ball (?:the )?(?:\d+ )?tests (?:pass|are passing|passed|now pass)\b"),
    ("pre_existing", "Pre-existing", r"\bpre-?existing\b|\bunrelated to (?:my|our|the|this|these) changes?\b"),
    ("simple_fix", "Simple fix", r"\b(?:simple|quick|easy|straightforward) fix\b"),
    ("push_back", "You're right to push back", r"\bright to (?:push back|question|call (?:that|this) out)\b"),
)
# An agent owning up to getting something wrong, counted the same way. First
# person only, so "you should have" and "the test was wrong" are not counted.
# "sorry" is the SAYS line above; it is listed here to be part of the total.
ADMITS = (
    ("sorry", "I apologize", None),
    ("didnt_check", "I didn't check",
     r"\bi (?:didn't|did not|hadn't|had not|never) (?:actually )?(?:run|ran|test|tested|verify|verified|check|checked|read|open|opened|confirm|confirmed)\b"),
    ("i_missed", "I missed that",
     r"\bi (?:completely |totally |also |clearly |had |simply |just )?(?:missed|overlooked|forgot|neglected|failed to|skipped)\b"),
    ("i_should_have", "I should have", r"\bi (?:should(?: not|n't)? have|should've)\b"),
    ("my_mistake", "My mistake",
     r"\b(?:my (?:mistake|bad|error|fault|oversight)|that(?:'s| was| is) (?:on me|my (?:mistake|fault|error|bad|oversight))|(?:mistake|error|oversight) on my (?:part|end))\b"),
    ("i_was_wrong", "I was wrong",
     r"\bi (?:was|am|'m) (?:wrong|mistaken|incorrect)\b|\bi (?:got|had) (?:that|this|it) wrong\b"
     r"|\bi made (?:a|an|the|that|this) (?:mistake|error)\b|\bi (?:messed|screwed) (?:that |this |it )?up\b"),
    ("that_was_wrong", "That was wrong",
     r"\bthat (?:was|is|'s) (?:wrong|incorrect|a mistake|an error|inaccurate|sloppy|careless)\b"
     r"|\b(?:earlier|previous|prior|last|first) (?:claim|statement|answer|message|diagnosis|fix|report|summary|explanation) was (?:wrong|incorrect|inaccurate|premature|misleading)\b"
     r"|\b(?:i need to correct|let me correct|i stand corrected|i retract|i take that back)\b"),
    ("i_assumed", "I assumed",
     r"\bi (?:wrongly |incorrectly |had |just )?assumed\b|\b(?:bad|wrong|incorrect) assumption\b"
     r"|\bi (?:had |completely |totally )?(?:misread|misunderstood|misinterpreted|misdiagnosed|misjudged|misstated|misspoke|misremembered|misidentified|conflated)\b"),
    ("made_up", "I made that up",
     r"\bi (?:hallucinated|fabricated|made (?:that|this|it|them) up|invented|guessed)\b|\b(?:doesn't|does not|didn't|did not) actually exist\b"),
    ("overdid", "I went too far",
     r"\bi (?:over-?complicated|over-?engineered|over-?reached|over-?stepped|over-?corrected|over-?did|over-?stated|over-?claimed|over-?sold"
     r"|went too far|jumped the gun|got ahead of myself|got carried away)\b"),
    ("i_broke", "I broke it",
     r"\bi (?:broke|introduced (?:a|an|the|this|that) (?:bug|regression|error|issue|problem)|caused (?:a|an|the|this|that) (?:bug|regression|error|issue|problem|failure))\b"
     r"|\bmy (?:change|changes|edit|edits|fix|commit|refactor) (?:broke|caused|introduced)\b|\bcaused by my\b"
     r"|\bi (?:had |have |'ve )?(?:accidentally|mistakenly|inadvertently|incorrectly|wrongly|erroneously|prematurely)\b"),
    ("fair", "Fair point", r"\b(?:fair (?:point|criticism|enough)|you caught (?:me|that)|guilty as charged)\b"),
)
_SAYS = [(key, re.compile(pattern, re.IGNORECASE)) for key, _, pattern in SAYS + ADMITS if pattern]
_OPENING = re.compile(r"[^.!?:;,\n]{1,60}")


def said_in(text) -> dict | None:
    """One agent message, counted: the stock phrases in it, and its opening
    words when they are five or fewer. Only the counts are kept."""
    if not isinstance(text, str) or not text.strip():
        return None
    text = text.replace("’", "'")
    said: dict = {"messages": 1, "hits": {}, "opens": {}}
    for key, pattern in _SAYS:
        n = len(pattern.findall(text))
        if n:
            said["hits"][key] = n
    opening = _OPENING.match(text.lstrip("#*_>-`~ \t\n"))
    words = _PUNCTUATION.sub("", opening.group(0).lower()).split() if opening else []
    if 1 <= len(words) <= 5:
        said["opens"][" ".join(words)] = 1
    return said


def add_said(turn: dict, said: dict | None) -> None:
    """Add a message's counts, from said_in(), to its turn."""
    if not said:
        return
    held = turn.setdefault("said", {"messages": 0, "hits": {}, "opens": {}})
    held["messages"] += said["messages"]
    for part in ("hits", "opens"):
        for key, n in said[part].items():
            held[part][key] = held[part].get(key, 0) + n


def note_said(turn: dict, text) -> None:
    add_said(turn, said_in(text))


def count_replies(rows: list) -> dict:
    """What the agents said back, from the same rows count_asks() reads.

    `phrases` are all the SAYS, most said first, each with its count and the
    agents that said it. `openers` are the opening words of a message that
    opened more than one. `should_work` is the turns where an agent said the
    work should work now, and how many of them were followed by a typed ask
    that matches NO_RE. `admits` are the ADMITS: their total, the turns
    with at least one, each kind and each agent's share."""
    rows = [r for r in rows if not r.get("personal") and not r.get("scripted")]
    hits: dict = {}
    who: dict = {}
    opens: dict = {}
    messages = claimed = then_no = owned = 0
    owning = {key for key, _, _ in ADMITS}
    for r in rows:
        for i, t in enumerate(r["turns"]):
            said = t.get("said")
            if not said:
                continue
            messages += said["messages"]
            for key, n in said["hits"].items():
                hits[key] = hits.get(key, 0) + n
                who.setdefault(key, {})
                who[key][r["agent"]] = who[key].get(r["agent"], 0) + n
            for key, n in said["opens"].items():
                opens[key] = opens.get(key, 0) + n
            if owning.intersection(said["hits"]):
                owned += 1
            if said["hits"].get("should_work"):
                claimed += 1
                after = r["turns"][i + 1]["ask"] if i + 1 < len(r["turns"]) else ""
                if after and len(after.split()) <= TYPED_WORDS and NO_RE.search(after):
                    then_no += 1
    def ranked(counts: dict) -> list:
        return [{"name": a, "count": n} for a, n in sorted(counts.items(), key=lambda x: (-x[1], x[0])) if n > 0]

    def tally(table: tuple) -> list:
        out = [{"key": key, "say": say, "count": hits.get(key, 0), "by_agent": ranked(who.get(key, {}))} for key, say, _ in table]
        return sorted(out, key=lambda p: -p["count"])

    kinds = tally(ADMITS)
    owners: dict = {}
    for kind in kinds:
        for a in kind["by_agent"]:
            owners[a["name"]] = owners.get(a["name"], 0) + a["count"]
    openers = sorted(((n, say) for say, n in opens.items() if n > 1), key=lambda x: (-x[0], x[1]))
    return {"messages": messages, "phrases": tally(SAYS),
            "openers": [{"say": say, "count": n} for n, say in openers[:8]],
            "should_work": {"said": claimed, "then_no": then_no},
            "admits": {"total": sum(k["count"] for k in kinds), "turns": owned, "kinds": kinds, "by_agent": ranked(owners)}}


def count_asks(rows: list) -> dict:
    """How the person talked to their agents, from every ask in the work rows.
    Personal rows are left out, and so are scripted runs: a script's prompt is
    not the person talking.

    `polite`, `no`, `questions`, `shouted`, `exclaimed` and `repeats` are
    counted in the `typed` asks, the ones of TYPED_WORDS words or fewer.
    `shouted` asks have four letters or more and no lower case. `repeats` are
    asks of up to four words said more than once. `sizes` is the asks in each
    conversation, largest first. `longest` is the conversation with the most asks."""
    rows = [r for r in rows if not r.get("personal") and not r.get("scripted")]
    turns = [t for r in rows for t in r["turns"]]
    lengths = sorted(len(t["ask"].split()) for t in turns)
    typed = [t["ask"] for t in turns if len(t["ask"].split()) <= TYPED_WORDS]
    hours = [0] * 24
    days: dict = {}
    for t in turns:
        hours[int(t["at"][11:13])] += 1
        days[t["at"][:10]] = days.get(t["at"][:10], 0) + 1
    said: dict = {}
    for ask in typed:
        if len(ask.split()) <= 4:
            key = _PUNCTUATION.sub("", ask.lower()).strip()
            said[key] = said.get(key, 0) + 1
    repeats = sorted(((n, ask) for ask, n in said.items() if n > 1 and ask), key=lambda x: (-x[0], x[1]))
    by_agent: dict = {}
    by_repo: dict = {}
    logged = claude_logged = claude_pruned = 0
    logs: dict = {}
    for r in rows:
        n = len(r["turns"])
        by_agent[r["agent"]] = by_agent.get(r["agent"], 0) + n
        by_repo[r["repo"]] = by_repo.get(r["repo"], 0) + n
        held = logs.setdefault(r["agent"], {"logged": 0, "unlogged": 0})
        held["unlogged" if r.get("history_only") else "logged"] += n
        if r.get("history_only"):
            if r["agent"] == "Claude Code":
                claude_pruned += n
        else:
            logged += n
            if r["agent"] == "Claude Code":
                claude_logged += n
    ranked = lambda counts: [{"name": k, "asks": v} for k, v in sorted(counts.items(), key=lambda x: (-x[1], x[0]))]
    out = {"total": len(turns),
           "logged": logged,
           "claude_logged": claude_logged,
           "claude_pruned": claude_pruned,
           # Each agent's prompts with a log of their tokens, and those whose log is gone.
           "logs": logs,
           "conversations": len(rows),
           "typed": len(typed),
           "typed_words": TYPED_WORDS,
           "polite": sum(1 for a in typed if POLITE_RE.search(a)),
           "no": sum(1 for a in typed if NO_RE.search(a)),
           "questions": sum(1 for a in typed if a.rstrip().endswith("?")),
           "shouted": sum(1 for a in typed if a == a.upper() and sum(c.isalpha() for c in a) >= 4),
           "exclaimed": sum(1 for a in typed if a.rstrip().endswith("!")),
           "by_agent": ranked(by_agent),
           "by_repo": ranked(by_repo),
           "repos": len(by_repo),
           "sizes": sorted((len(r["turns"]) for r in rows), reverse=True),
           "median_words": lengths[len(lengths) // 2] if lengths else 0,
           "hours": hours,
           "days": dict(sorted(days.items())),
           "repeats": [{"ask": ask, "count": n} for n, ask in repeats[:6]]}
    if rows:
        longest = max(rows, key=lambda r: len(r["turns"]))
        per_day: dict = {}
        for t in longest["turns"]:
            per_day[t["at"][:10]] = per_day.get(t["at"][:10], 0) + 1
        out["longest"] = {"asks": len(longest["turns"]), "repo": longest["repo"], "agent": longest["agent"],
                          "title": longest["title"], "days": dict(sorted(per_day.items()))}
    return out


def collect_worked_on(unit: dict, start: dt.date, end: dt.date, agents: set) -> tuple:
    """Every agent session in the window that had a person's ask, oldest first,
    trimmed to WORKED_ON_BUDGET. Returns (rows, trimmed, count_asks() of the
    untrimmed rows, with count_replies() under "replies" and the work rows
    themselves under "rows", which standup_wrapped.py takes out)."""
    readers = (("claude", claude_code_sessions), ("cowork", cowork_sessions),
               ("codex", codex_sessions), ("opencode", opencode_sessions),
               ("antigravity", antigravity_sessions), ("grok", grok_sessions),
               ("gemini", gemini_sessions), ("cursor", cursor_sessions))
    raw_sessions = []
    for name, read in readers:
        if name not in agents:
            continue
        raw_sessions.extend(read(unit, start, end))
    seen_keys = {
        (s["agent"], t["at"], t["ask"][:80].lower())
        for s in raw_sessions for t in s["turns"]
    }
    raw_sessions.extend(t3_sessions(unit, start, end, agents, seen_keys))
    rows = []
    for s in raw_sessions:
        turns = [t for t in s["turns"] if not t.get("standup") and not is_standup_ask(t["ask"])]
        if not turns:
            continue
        if s.get("scripted"):
            # A script can start dozens of these; its first ask says what they were for.
            turns = turns[:1]
        repo = repo_of(s["ncwd"], unit["dev_roots"]) or s["ncwd"] or ""
        row = {"repo": os.path.basename(repo.rstrip("/")) or "(no folder)", "agent": s["agent"],
               "title": one_line(s["title"]) or None,
               "days": sorted({t["at"][:10] for t in turns}), "turns": turns}
        if s.get("scripted"):
            row["scripted"] = True
        if s.get("history_only"):
            row["history_only"] = True
        if not unit["unit_is_personal"] and is_personal(s["ncwd"], unit["personal"], unit["dev_roots"]):
            row["personal"] = True
        group = group_of(s["ncwd"], unit)
        if group:
            row["group"] = group
        rows.append(row)
    rows.sort(key=lambda r: r["turns"][0]["at"])
    asks = count_asks(rows)
    asks["replies"] = count_replies(rows)
    asks["rows"] = [r for r in rows if not r.get("personal") and not r.get("scripted")]
    for r in rows:
        r.pop("history_only", None)
    rows = merge_scripted(rows)
    for rung, (ask_n, reply_n, keep) in enumerate(WORKED_ON_LADDER):
        fitted = [fit_session(r, ask_n, reply_n, keep) for r in rows]
        if text_size(fitted) <= WORKED_ON_BUDGET:
            break
    return fitted, rung > 0, asks


def _elsewhere(job: str, args, start: dt.date, end: dt.date):
    unit = resolve_unit(args)
    if job == "worked_on":
        return collect_worked_on(unit, start, end, worked_on_agents(args))
    repos = discover_repos(unit["path"])  # "git": the commits, and what is not committed yet
    return collect_commits(unit, start, end), dict(zip(repos, pmap(lambda r: repo_changes(r, start, end), repos)))


def meanwhile(job: str, args, start: dt.date, end: dt.date):
    """_elsewhere(job) in another process, so it runs while this one reads the logs:
    a future of its result, or None where no process can start."""
    try:
        pool = ProcessPoolExecutor(1, mp_context=SPAWN)
        future = pool.submit(_elsewhere, job, args, start, end)
        pool.shutdown(wait=False)
        return future
    except Exception:
        return None


def worked_on_agents(args) -> set:
    skip = parse_skip(args.skip)
    agents = {"claude"}
    if not args.no_codex:
        agents.add("codex")
    if not args.no_cowork:
        agents.add("cowork")
    if not args.no_grok:
        agents.add("grok")
    for name in ("opencode", "gemini", "cursor", "antigravity"):
        if name not in skip:
            agents.add(name)
    return agents


def render_worked_on(lines: list, report: dict) -> None:
    rows = report.get("worked_on") or []
    if not rows:
        return
    lines.append(f"\nWORKED ON IN AGENT SESSIONS ({len(rows)})")
    for r in rows:
        tag = "(personal) " if r.get("personal") else f"({r['group']}) " if r.get("group") else ""
        asks = len(r["turns"]) + r.get("more_asks", 0)
        about = r["title"] or r["turns"][0]["ask"]
        lines.append(f"  {r['turns'][0]['at']}  {tag}[{r['repo']}] {r['agent']}, {asks} ask(s): {shorten(about, 90)}")


def collect_codex_tokens(unit: dict, start: dt.date, end: dt.date) -> dict:
    """Codex CLI rollouts -> same by_model shape as collect_tokens (folded in).

    Codex writes JSONL rollouts under ~/.codex/{sessions,archived_sessions}.
    Unlike Claude transcripts, cwd is recorded once per session/turn (not per
    line) and token usage arrives as per-turn deltas in an `event_msg` whose
    payload.type == "token_count" (info.last_token_usage). Summed deltas equal
    the session's cumulative total.

    Caveats baked into the attribution:
    - No git branch is recorded, so codex usage matches by **worktree (cwd) +
      day only**; unit["branch"] is intentionally ignored for this slice. For a
      worktree that is a dedicated branch checkout (the usual case) path and
      branch coincide anyway.
    - OpenAI has no cache-write tier, so cw5m/cw1h stay 0; cached_input_tokens
      maps to `read`, and fresh input is input_tokens - cached_input_tokens.
    - Superconductor runs Codex in an external worktree, so the recorded cwd is
      remapped to the real repo via normalize_cwd() before matching.
    """
    work: dict[str, dict] = {}
    personal: dict[str, dict] = {}
    for f in codex_rollouts():
        if not changed_since(f, start):
            continue
        cwd: str | None = None
        model: str | None = None
        seen_totals: set = set()
        for o in read_log(f, codex_lines):
            if o.get("type") in ("session_meta", "turn_context"):
                cwd = o.get("cwd") or cwd
                model = o.get("model") or model
                continue
            if o.get("type") != "event_msg" or o.get("kind") != "token_count":
                continue
            d = parse_local_date(o.get("timestamp"))
            if d is None or d < start or d > end:
                continue
            ncwd = normalize_cwd(cwd, unit["dev_roots"])
            if not path_matches(ncwd, unit["path"]):
                continue

            last = o.get("last") or {}
            # Codex sometimes repeats an event with an unchanged running total.
            running = json.dumps(o.get("total"), sort_keys=True)
            if o.get("total") and running in seen_totals:
                continue
            seen_totals.add(running)
            inp = _n(last, "input_tokens")
            cached = _n(last, "cached_input_tokens")
            b = sink_for(work, personal, ncwd, unit).setdefault(
                model_bucket(model or "gpt"), empty_bucket())
            b["input"] += max(0, inp - cached)
            b["read"] += cached
            b["output"] += _n(last, "output_tokens")
            b["calls"] += 1
    return work, personal


def merge_by_model(a: dict, b: dict) -> dict:
    """Immutably combine two by_model dicts into a fresh one (no mutation)."""
    out = {name: dict(bucket) for name, bucket in a.items()}
    for name, bucket in b.items():
        base = out.get(name, empty_bucket())
        out[name] = {k: base.get(k, 0) + bucket.get(k, 0)
                     for k in dict.fromkeys([*base, *bucket])}
    return out


def merge_split(a: tuple, b: tuple) -> tuple:
    """Combine two (work, personal) by_model splits into one fresh split."""
    return (merge_by_model(a[0], b[0]), merge_by_model(a[1], b[1]))


def cowork_session_folders(transcript_path: str, cache: dict) -> list:
    """Map a Cowork transcript to its session's userSelectedFolders (host repos).

    Transcript lives at .../local_<id>/.claude/projects/<slug>/<file>.jsonl; the
    session metadata is the sibling file '<.../local_<id>>.json'. Cached per
    session dir so the metadata is read once even when a session has many
    transcripts (main + subagents).
    """
    parts = transcript_path.split(os.sep)
    sess_dir = None
    for i in range(len(parts) - 1, -1, -1):
        if parts[i].startswith("local_"):
            sess_dir = os.sep.join(parts[: i + 1])
            break
    if not sess_dir:
        return []
    if sess_dir in cache:
        return cache[sess_dir]
    meta_path = sess_dir + ".json"
    folders = read_log(meta_path, session_folders)
    cache[sess_dir] = folders
    return folders


def session_folders(meta_path: str) -> list:
    """The folders a Cowork session was given, from its metadata (a large file)."""
    return load_json(meta_path).get("userSelectedFolders") or [] if os.path.isfile(meta_path) else []


def folders_match(folders: list, target: str) -> bool:
    """True if any selected folder is the target, under it, or contains it."""
    target = target.rstrip("/")
    for f in folders:
        f = (f or "").rstrip("/")
        if f and (path_matches(f, target) or path_matches(target, f)):
            return True
    return False


def collect_cowork_tokens(unit: dict, start: dt.date, end: dt.date) -> dict:
    """Claude Cowork (local agent mode) usage, folded into the same by_model shape.

    Cowork runs Claude Code in a VM and persists that VM's transcript to the host
    in the *standard* transcript format, so usage parses exactly like Claude Code.
    The transcript cwd/gitBranch are VM-internal, so attribution comes from the
    session metadata's `userSelectedFolders` (the host repos mounted into the
    session): a session is counted in full for any unit whose path it touches.
    A session spanning several repos cannot be split per-repo, so its tokens
    attribute as a whole — exact at the dev-wide aggregate, possibly overlapping
    only if you separately sum narrow per-repo units.
    """
    work: dict[str, dict] = {}
    personal: dict[str, dict] = {}
    # Same one-line-per-content-block format as Claude Code, so the same rule:
    # one reply is counted once, from the line with the most output.
    seen: dict = {}
    folder_cache: dict[str, list] = {}
    files: list[str] = []
    for root in COWORK_ROOTS:
        files.extend(glob.glob(
            os.path.join(root, "**", ".claude", "projects", "**", "*.jsonl"),
            recursive=True))

    for f in files:
        if not changed_since(f, start):
            continue
        folders = cowork_session_folders(f, folder_cache)
        if not folders_match(folders, unit["path"]):
            continue
        # A session counts as personal only if every mounted folder is personal.
        sink = personal if (
            not unit["unit_is_personal"] and folders
            and all(is_personal(normalize_cwd(ff, unit["dev_roots"]),
                                unit["personal"], unit["dev_roots"])
                    for ff in folders if ff)
        ) else work
        for o in read_log(f, claude_lines):
            usage = o.get("usage")
            if not usage:
                continue
            d = parse_local_date(o.get("timestamp"))
            if d is None or d < start or d > end:
                continue
            key = (o.get("id"), o.get("requestId"))
            if key == (None, None):
                key = (f, len(seen))
            held = seen.get(key)
            if held and _n(held[2], "output_tokens") >= _n(usage, "output_tokens"):
                continue
            seen[key] = (sink, model_bucket(o.get("model")), usage)
    for sink, bucket, usage in seen.values():
        add_usage(sink, bucket, usage)
    return work, personal


# ----------------------------- other agents -------------------------------- #


def _ro_db(path: str):
    """Read-only SQLite connection, or None. Never writes to an agent's database.

    With no -wal file beside it the database file holds everything, and
    `immutable` opens it without creating side files; read-only mode on such a
    file can fail and leave an empty -wal behind. An app that has the database
    open has its -wal there, and read-only mode reads that too."""
    if not os.path.isfile(path):
        return None
    flags = "mode=ro" if os.path.exists(path + "-wal") else "immutable=1"
    try:
        db = sqlite3.connect("file:" + path + "?" + flags, uri=True, timeout=2)
        db.execute("select 1 from sqlite_master limit 1").fetchall()
        return db
    except Exception:
        return None


def _file_uri_path(uri) -> str | None:
    if isinstance(uri, str) and uri.startswith("file://"):
        return uri[len("file://"):]
    return None


# Every agent beyond Claude Code, Codex and Cowork. Each reader returns turns in
# one shape, so the token totals and the hour map read every agent alike:
#   {"agent": "Cursor", "session": key, "t": naive local datetime, "cwd": folder,
#    "kind": "ask" | "reply" | "step", "model": id, "usage": {...}, "est": bool}
# "ask" is the user's message; "reply" a model call with its tokens in `usage`
# (input = fresh, read = cache reads, cw5m = cache writes, output, calls);
# "step" any other moment the agent was working, for the busy minutes.
# Where an app keeps no token counts, a reply's output is estimated from the
# length of what it wrote, EST_CHARS characters to a token, and marked est.

EST_CHARS = 4


def _turn(agent: str, session, t, cwd, kind: str, model=None, usage=None, est=False) -> dict:
    return {"agent": agent, "session": session, "t": t, "cwd": cwd, "kind": kind,
            "model": model, "usage": usage, "est": est}


def _usage(fresh=0, read=0, write=0, output=0, calls=1) -> dict:
    return {"input": max(0, fresh or 0), "read": read or 0, "cw5m": write or 0,
            "output": output or 0, "calls": calls or 1}


def _work_minutes(agent: str, session, cwd, t0, t1) -> list:
    """A step each minute from t0 to t1: an agent run with only a start and an
    end time was working for all of it. Capped at a day."""
    out = []
    if t0 and t1:
        t = t0 + dt.timedelta(minutes=1)
        while t < min(t1, t0 + dt.timedelta(days=1)):
            out.append(_turn(agent, session, t, cwd, "step"))
            t += dt.timedelta(minutes=1)
    return out


def _jsonl(path: str):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    yield json.loads(line)
                except ValueError:
                    continue
    except OSError:
        return


# Antigravity keeps a store per surface: the app, its CLI and IDE, and one per
# T3 Code install that runs it.
ANTIGRAVITY_STORES = (os.path.join(GEMINI_DIR, "antigravity"),
                      os.path.join(GEMINI_DIR, "antigravity-cli"),
                      os.path.join(GEMINI_DIR, "antigravity-ide"),
                      os.path.join(HOME, ".t3", "userdata", "providers", "antigravity", "*",
                                   "antigravity-acp"))


def antigravity_stores() -> list:
    return [s for pattern in ANTIGRAVITY_STORES for s in glob.glob(pattern) if os.path.isdir(s)]


def _antigravity_index(store: str) -> dict:
    """conversation id -> (folders, parent id), from a store's summary index."""
    db = _ro_db(os.path.join(store, "conversation_summaries.db"))
    if db is None:
        return {}
    try:
        rows = db.execute("select conversation_id, workspace_uris, parent_conversation_id "
                          "from conversation_summaries").fetchall()
    except Exception:
        return {}
    finally:
        db.close()
    out = {}
    for cid, uris, parent in rows:
        try:
            folders = [p for p in (_file_uri_path(u) for u in json.loads(uris or "[]")) if p]
        except (ValueError, TypeError):
            folders = []
        out[cid] = (folders, parent)
    return out


def antigravity_turns(unit: dict, since: dt.date) -> list:
    """Antigravity (Gemini) conversations, from each one's transcript: the
    user's messages, every model call with its model and tokens, and each step.
    The folder comes from the summary index, else the parent conversation's,
    else the project the conversation's own file paths name most."""
    index: dict = {}
    newest: dict = {}
    for store in antigravity_stores():
        for cid, place in _antigravity_index(store).items():
            if place[0] or cid not in index:
                index[cid] = place
        for f in glob.glob(os.path.join(store, "brain", "*", ".system_generated", "logs",
                                        "transcript.jsonl")):
            if not changed_since(f, since):
                continue
            cid = f.split(os.sep)[-4]
            size = os.path.getsize(f)
            # The same conversation can sit in two stores; the longer copy wins.
            if size > newest.get(cid, (0, ""))[0]:
                newest[cid] = (size, f)
    named = _project_pattern(unit)
    out = []
    for cid, (_size, f) in newest.items():
        folders, parent = index.get(cid, ([], None))
        folders = folders + (index.get(parent, ([], None))[0] if parent else [])
        # A folder in a code folder wins; a launcher's own folder (an
        # orchestrator's hooks) only when the transcript names no project.
        cwd = next((p for p in folders if any(path_matches(p, r) for r in unit["dev_roots"])), None)
        if not cwd and named:
            try:
                with open(f, encoding="utf-8", errors="replace") as fh:
                    cwd = _most_named(named, [fh.read()])
            except OSError:
                pass
        cwd = cwd or (folders[0] if folders else None)
        model = None
        for o in _jsonl(f):
            t = _local_time(o.get("created_at"))
            if not t:
                continue
            kind = o.get("type")
            model = o.get("model") or model
            if kind == "USER_INPUT" and o.get("source") == "USER_EXPLICIT":
                out.append(_turn("Antigravity", cid, t, cwd, "ask"))
            elif kind in ("PLANNER_RESPONSE", "CHECKPOINT") and (
                    o.get("output_tokens") or o.get("input_tokens")):
                out.append(_turn("Antigravity", cid, t, cwd, "reply", model or "gemini",
                                 _usage(o.get("input_tokens"), o.get("cache_read_tokens"),
                                        0, o.get("output_tokens"))))
            else:
                out.append(_turn("Antigravity", cid, t, cwd, "step"))
    return out


CURSOR_SDK_STORES = os.path.join(HOME, ".cursor", "projects", "*", "sdk-agent-store", "*", "index.db")


def _cursor_tier(params: str | None) -> str:
    """The suffix for a run Cursor bills above its model's base rate: Fast
    mode, or Grok's 500k context."""
    try:
        opts = {o.get("id"): o.get("value") for o in json.loads(params or "[]")}
    except (ValueError, AttributeError):
        return ""
    return ("-500k" if opts.get("context") == "500k" else "") + ("-fast" if opts.get("fast") == "true" else "")


def cursor_turns(unit: dict, since: dt.date) -> list:
    """Cursor, from both places it keeps agent work.

    Agent runs (Cursor's own agent CLI and SDK, which T3 Code and others drive)
    keep a run per prompt in ~/.cursor/projects/*/sdk-agent-store, with its
    folder, model, start, end and real token counts.

    The editor keeps its chats in state.vscdb with every message's time but
    zero token counts, so a reply's output is estimated from what it wrote:
    its text, its thinking and the arguments of its tool calls (the edits)."""
    out = []
    for f in glob.glob(CURSOR_SDK_STORES):
        if not (changed_since(f, since) or changed_since(f + "-wal", since)):
            continue
        db = _ro_db(f)
        if db is None:
            continue
        try:
            folders = dict(db.execute("select agent_id, workspace_ref from agents"))
            runs = db.execute("select agent_id, model, model_params_json, usage_json, created_at, "
                              "started_at, finished_at, updated_at from runs").fetchall()
        except Exception:
            runs = []
        finally:
            db.close()
        for agent_id, model, params, usage, created, started, finished, updated in runs:
            t0 = _local_time(started or created)
            t1 = _local_time(finished or updated) or t0
            if not t0 or t0.date() < since - dt.timedelta(days=1):
                continue
            cwd = folders.get(agent_id)
            out.append(_turn("Cursor", agent_id, t0, cwd, "ask"))
            out.extend(_work_minutes("Cursor", agent_id, cwd, t0, t1))
            try:
                u = json.loads(usage or "{}") or {}
            except ValueError:
                u = {}
            if u:
                read = u.get("cacheReadTokens") or 0
                # "default" is Cursor's Auto: Cursor picks the model and does not say which.
                model = "cursor-auto" if model in (None, "", "default") else model
                model += _cursor_tier(params)
                out.append(_turn("Cursor", agent_id, t1, cwd, "reply", model,
                                 _usage((u.get("inputTokens") or 0) - read, read,
                                        u.get("cacheWriteTokens"), u.get("outputTokens"))))
    out.extend(_cursor_editor_turns(unit, since))
    return out


def _cursor_editor_turns(unit: dict, since: dt.date) -> list:
    db = _ro_db(CURSOR_DB) or _ro_db(CURSOR_DB_LINUX)
    if db is None:
        return []
    # Messages are keyed bubbleId:<chat>:<message>, and ';' sorts right after ':'.
    bubbles = "select key, value from cursorDiskKV where key >= 'bubbleId:' and key < 'bubbleId;'"
    oldest = (dt.datetime.combine(since - dt.timedelta(days=2), dt.time())).strftime("%Y-%m-%d")
    try:
        folders = {}
        for cid, value in db.execute("select composerId, value from composerHeaders"):
            try:
                uri = (json.loads(value or "{}").get("workspaceIdentifier") or {}).get("uri") or {}
            except ValueError:
                uri = {}
            folders[cid] = uri.get("fsPath") or uri.get("path")
        try:
            rows = db.execute(bubbles + " and json_extract(value, '$.createdAt') >= ?", (oldest,)).fetchall()
        except sqlite3.Error:
            rows = db.execute(bubbles).fetchall()
        chats: dict = {}
        for key, value in rows:
            chats.setdefault(key.split(":")[1], []).append(value)
        models = {}
        for cid in chats:
            row = db.execute("select value from cursorDiskKV where key = ?", ("composerData:" + cid,)).fetchone()
            try:
                models[cid] = ((json.loads(row[0]) if row else {}).get("modelConfig") or {}).get("modelName")
            except (ValueError, AttributeError, TypeError):
                models[cid] = None
    except sqlite3.Error:
        return []
    finally:
        db.close()
    named = _project_pattern(unit)
    out = []
    for cid, values in chats.items():
        # A chat opened with no folder is placed by the project its messages name most.
        cwd = folders.get(cid) or _most_named(named, values)
        model = models.get(cid) or "cursor"
        model = "cursor-auto" if model == "default" else model
        for value in values:
            try:
                b = json.loads(value)
            except ValueError:
                continue
            t = _local_time(b.get("createdAt"))
            if not t:
                continue
            if b.get("type") == 1:
                out.append(_turn("Cursor", cid, t, cwd, "ask"))
                continue
            tool = b.get("toolFormerData") or {}
            chars = len(b.get("text") or "") + len(str(tool.get("rawArgs") or tool.get("params") or "")) \
                + sum(len(str(x)) for x in b.get("allThinkingBlocks") or [])
            if chars:
                out.append(_turn("Cursor", cid, t, cwd, "reply", model,
                                 _usage(output=-(-chars // EST_CHARS)), est=True))
            else:
                out.append(_turn("Cursor", cid, t, cwd, "step"))
    return out


def _project_pattern(unit: dict):
    """Matches a project folder under any code folder: <dev root>/<name>."""
    roots = "|".join(re.escape(r.rstrip("/")) for r in unit["dev_roots"])
    return re.compile(r"(?:%s)/[\w.-]+" % roots) if roots else None


def _most_named(pattern, texts) -> str | None:
    """The project folder the texts name in at least half of their mentions of
    any project, or None when no project stands out."""
    if not pattern:
        return None
    found = collections.Counter(m.rstrip(".") for text in texts for m in pattern.findall(text))
    if not found:
        return None
    top, n = found.most_common(1)[0]
    return top if n >= 2 and n * 2 >= sum(found.values()) else None


def grok_turns(unit: dict, since: dt.date) -> list:
    """Grok CLI sessions, each in ~/.grok/sessions/<folder>/<id>/: summary.json
    names its folder and model, updates.jsonl has a line for every message and
    tool call, and each finished turn carries its tokens per model. Grok counts
    cache reads inside input, so fresh input is input minus cache reads."""
    out = []
    for f in glob.glob(os.path.join(GROK_SESSIONS_DIR, "*", "*", "updates.jsonl")):
        if not changed_since(f, since):
            continue
        info = load_json(os.path.join(os.path.dirname(f), "summary.json"))
        sid = os.path.basename(os.path.dirname(f))
        cwd, model = (info.get("info") or {}).get("cwd"), info.get("current_model_id")
        last_ask = None
        for o in read_log(f, grok_lines):
            t = _local_time(o["ts"] * 1000)
            if not t:  # a time it can't read (milliseconds, say): no turn, rather than no report
                continue
            kind = o.get("kind")
            if kind == "user_message_chunk":
                # One message can arrive as several chunks a moment apart.
                if not last_ask or (t - last_ask).total_seconds() > 2:
                    out.append(_turn("Grok", sid, t, cwd, "ask"))
                last_ask = t
            elif kind == "turn_completed":
                for name, m in o["usage"].items():
                    read = m.get("cachedReadTokens") or 0
                    out.append(_turn("Grok", sid, t, cwd, "reply", name or model or "grok",
                                     _usage((m.get("inputTokens") or 0) - read, read,
                                            m.get("cacheCreationTokens"), m.get("outputTokens"),
                                            m.get("modelCalls"))))
            else:
                out.append(_turn("Grok", sid, t, cwd, "step"))
    return out


def gemini_project_dirs(dev_roots: list) -> dict:
    """Map each ~/.gemini/tmp/<dir> name to the project path it belongs to.

    Gemini CLI names the folder after the project (projects.json: path -> name,
    and a .project_root file inside) or, in older versions, after sha256(path).
    Old hashed folders are not in projects.json, so the home folder, the dev
    roots and every repo under them are hashed as candidates too.
    """
    out: dict = {}
    projects = (load_json(os.path.join(GEMINI_DIR, "projects.json")) or {}).get("projects") or {}
    for path, name in projects.items():
        out[name] = path
    for marker in glob.glob(os.path.join(GEMINI_DIR, "tmp", "*", ".project_root")):
        try:
            with open(marker, encoding="utf-8") as f:
                out.setdefault(os.path.basename(os.path.dirname(marker)), f.read().strip())
        except OSError:
            pass
    candidates = [HOME, *projects]
    for root in dev_roots:
        candidates.append(root)
        candidates.extend(discover_repos(root))
    for path in candidates:
        out.setdefault(hashlib.sha256(path.encode()).hexdigest(), path)
    return out


def gemini_turns(unit: dict, since: dt.date) -> list:
    """Gemini CLI chats in ~/.gemini/tmp/<project>/chats/, as one JSON file per
    session (older) or one message a line (newer). Each model reply carries its
    model and tokens; `cached` is part of `input`, `thoughts` bill as output."""
    dirs = gemini_project_dirs(unit["dev_roots"])
    out = []
    for f in glob.glob(os.path.join(GEMINI_DIR, "tmp", "*", "chats", "session-*.json*")):
        if not changed_since(f, since):
            continue
        cwd = dirs.get(os.path.basename(os.path.dirname(os.path.dirname(f))))
        if f.endswith(".jsonl"):
            messages = [o for o in _jsonl(f) if isinstance(o, dict) and o.get("type")]
        else:
            messages = (load_json(f) or {}).get("messages") or []
        for m in messages:
            t = _local_time(m.get("timestamp"))
            if not t:
                continue
            tokens = m.get("tokens")
            if m.get("type") == "user":
                out.append(_turn("Gemini CLI", f, t, cwd, "ask"))
            elif m.get("type") == "gemini" and isinstance(tokens, dict):
                cached = _n(tokens, "cached")
                out.append(_turn("Gemini CLI", f, t, cwd, "reply", m.get("model") or "gemini",
                                 _usage(_n(tokens, "input") - cached, cached, 0,
                                        _n(tokens, "output") + _n(tokens, "thoughts"))))
            else:
                out.append(_turn("Gemini CLI", f, t, cwd, "step"))
    return out


def opencode_turns(unit: dict, since: dt.date) -> list:
    """opencode's SQLite store: every message with its session, folder, times,
    and for the agent's replies the model and tokens."""
    db = _ro_db(OPENCODE_DB)
    if db is None:
        return []
    try:
        places = dict(db.execute("select id, directory from session"))
        rows = db.execute("select session_id, data from message").fetchall()
    except Exception:
        return []
    finally:
        db.close()
    out = []
    for sid, data in rows:
        try:
            o = json.loads(data)
        except ValueError:
            continue
        times = o.get("time") or {}
        t = _local_time(times.get("created"))
        if not t or t.date() < since - dt.timedelta(days=1):
            continue
        cwd = (o.get("path") or {}).get("cwd") or places.get(sid)
        tokens = o.get("tokens")
        if o.get("role") == "user":
            out.append(_turn("opencode", sid, t, cwd, "ask"))
        elif o.get("role") == "assistant" and isinstance(tokens, dict):
            cache = tokens.get("cache") or {}
            out.append(_turn("opencode", sid, t, cwd, "reply", o.get("modelID") or "unknown-model",
                             _usage(_n(tokens, "input"), _n(cache, "read"), _n(cache, "write"),
                                    _n(tokens, "output") + _n(tokens, "reasoning"))))
            done = _local_time(times.get("completed"))
            if done:
                out.append(_turn("opencode", sid, done, cwd, "step"))
    return out


# --skip key -> (name, reader). Grok is left out with --no-grok instead.
OTHER_AGENTS = {
    "grok": ("Grok", grok_turns),
    "gemini": ("Gemini CLI", gemini_turns),
    "opencode": ("opencode", opencode_turns),
    "cursor": ("Cursor", cursor_turns),
    "antigravity": ("Antigravity", antigravity_turns),
}

# Orchestrators that hand work to another agent. T3 Code records each task it
# delegates (provider, start time); the agent then logs the task's prompt as if
# the user typed it.
T3_STATE = os.path.join(HOME, ".t3", "userdata", "statev2.sqlite")
T3_PROVIDERS = {"Cursor": "cursor", "Antigravity": "antigravity", "Grok": "grok"}
DELEGATION_WINDOW = 60  # seconds between T3 starting a task and the agent's session starting


_DELEGATION_CACHE: dict = {}


def delegation_starts() -> dict:
    """T3 provider -> sorted start times (epoch seconds) of tasks an agent delegated."""
    if T3_STATE in _DELEGATION_CACHE:
        return _DELEGATION_CACHE[T3_STATE]
    db = _ro_db(T3_STATE)
    if db is None:
        _DELEGATION_CACHE[T3_STATE] = {}
        return {}
    try:
        rows = db.execute("select provider, started_at from orchestration_v2_projection_subagents").fetchall()
    except Exception:
        _DELEGATION_CACHE[T3_STATE] = {}
        return {}
    finally:
        db.close()
    out: dict = {}
    for provider, started in rows:
        t = _local_time(started)
        if t:
            out.setdefault(provider, []).append(t.timestamp())
    result = {k: sorted(v) for k, v in out.items()}
    _DELEGATION_CACHE[T3_STATE] = result
    return result


def mark_delegated(turns: list) -> None:
    """An agent's prompts are not the user's asks: a session that began when T3
    delegated a task to that agent keeps its minutes and tokens, but its asks
    become steps."""
    starts = delegation_starts()
    first: dict = {}
    for t in turns:
        key = (t["agent"], t["session"])
        if key not in first or t["t"] < first[key]:
            first[key] = t["t"]
    delegated = set()
    for (agent, session), t0 in first.items():
        times = starts.get(T3_PROVIDERS.get(agent), [])
        i = bisect.bisect_left(times, t0.timestamp() - DELEGATION_WINDOW)
        if i < len(times) and times[i] <= t0.timestamp() + DELEGATION_WINDOW:
            delegated.add((agent, session))
    for t in turns:
        if t["kind"] == "ask" and (t["agent"], t["session"]) in delegated:
            t["kind"] = "step"


def parse_skip(value: str | None) -> set:
    return {v.strip().lower() for v in (value or "").split(",") if v.strip()}


def read_other_agents(unit: dict, start: dt.date, end: dt.date, skip: set) -> list:
    """Turns from every other agent that ran in the unit's folders, from the
    day before the window (work runs across midnight) to its end. Each turn
    gains `ncwd`, its normalized folder."""
    out = []
    folders: dict = {}
    for key, (_name, reader) in OTHER_AGENTS.items():
        if key in skip:
            continue
        for t in reader(unit, start):
            if not start - dt.timedelta(days=1) <= t["t"].date() <= end:
                continue
            if t["cwd"] not in folders:
                folders[t["cwd"]] = normalize_cwd(t["cwd"], unit["dev_roots"])
            ncwd = folders[t["cwd"]]
            if path_matches(ncwd, unit["path"]):
                t["ncwd"] = ncwd
                out.append(t)
    mark_delegated(out)
    return out


def collect_other_agents(unit: dict, start: dt.date, end: dt.date, turns: list) -> tuple:
    """Token totals and session counts from the other agents' turns.

    Returns ((work, personal) token split, sessions, contributed, estimated, by_agent):
    `sessions` counts each agent's sessions and asks in the window,
    `contributed` names the agents that put tokens in, `estimated` those
    whose tokens were estimated from text length, and `by_agent` each one's
    work tokens by model."""
    by_agent: dict = {}
    work: dict = {}
    personal: dict = {}
    sessions: dict = {}
    contributed: list = []
    estimated: list = []
    for t in turns:
        if not start <= t["t"].date() <= end:
            continue
        key = next(k for k, (name, _r) in OTHER_AGENTS.items() if name == t["agent"])
        s = sessions.setdefault(key, {"sessions": set(), "asks": 0})
        s["sessions"].add(t["session"])
        if t["kind"] == "ask":
            s["asks"] += 1
        if t["kind"] != "reply":
            continue
        u = t["usage"]
        sink = sink_for(work, personal, t["ncwd"], unit)
        b = sink.setdefault(model_bucket(t["model"]), empty_bucket())
        mine = by_agent.setdefault(t["agent"], {}).setdefault(model_bucket(t["model"]), empty_bucket()) \
            if sink is work else {}
        for k in ("input", "read", "cw5m", "output", "calls"):
            b[k] += u[k]
            if mine:
                mine[k] += u[k]
        if t["est"]:
            b["est"] = b.get("est", 0) + u["output"]
            if t["agent"] not in estimated:
                estimated.append(t["agent"])
        if t["agent"] not in contributed:
            contributed.append(t["agent"])
    sessions = {k: {"sessions": len(v["sessions"]), "asks": v["asks"]} for k, v in sessions.items()}
    return (work, personal), sessions, contributed, estimated, by_agent



def read_all_logs(start: dt.date, args) -> None:
    """Every log the collectors go through, read at once (on every core) or from the cache."""
    fresh = lambda files: [f for f in files if changed_since(f, start)]
    read_logs(fresh(claude_transcripts()), claude_lines)
    if not args.no_cowork:
        read_logs(fresh(f for root in COWORK_ROOTS for f in files_like(root, "**", ".claude", "projects", "**", "*.jsonl")),
                  claude_lines)
    if not args.no_codex:
        read_logs(fresh(codex_rollouts()), codex_lines)
    if not args.no_grok and "grok" not in parse_skip(args.skip):
        read_logs(fresh(glob.glob(os.path.join(GROK_SESSIONS_DIR, "*", "*", "updates.jsonl"))), grok_lines)


def collect_agents(unit: dict, start: dt.date, end: dt.date, args) -> dict:
    """Every agent's tokens for the window, as one (work, personal) split, and
    the other agents' turns for the hour map. The --no-* and --skip flags
    leave agents out."""
    read_all_logs(start, args)
    claude_split = collect_tokens(unit, start, end)
    split = claude_split
    by_agent = {"Claude Code": claude_split[0]}
    contributed = []
    for wanted, label, collect in ((not args.no_codex, "Codex", collect_codex_tokens),
                                   (not args.no_cowork, "Cowork", collect_cowork_tokens)):
        if not wanted:
            continue
        found = collect(unit, start, end)
        if has_tokens(found):
            contributed.append(label)
        by_agent[label] = found[0]
        split = merge_split(split, found)
    skip = parse_skip(args.skip) | ({"grok"} if args.no_grok else set())
    turns = read_other_agents(unit, start, end, skip)
    other_split, sessions, more, estimated, others = collect_other_agents(unit, start, end, turns)
    by_agent.update(others)
    return {"split": merge_split(split, other_split), "claude_work_bm": claude_split[0], "by_agent": by_agent,
            "contributed": contributed + more, "estimated": estimated, "sessions": sessions,
            "turns": turns, "includes_other": [k for k in OTHER_AGENTS if k != "grok" and k not in skip]}


def cost_of(bucket_name: str, b: dict, pricing: dict) -> float | None:
    """Estimated USD for a row, or None when the model has no price."""
    if bucket_name == "synthetic":
        return 0.0
    r = price_for(bucket_name, pricing)
    if r is None:
        return None
    return (
        b["input"] * r["input"]
        + (b["cw5m"]) * r["cw5m"]
        + (b["cw1h"]) * r["cw1h"]
        + (b["cw_other"]) * r["cw5m"]
        + b["read"] * r["read"]
        + b["output"] * r["output"]
    ) / 1_000_000.0


def summarize_tokens(by_model: dict, pricing: dict) -> dict:
    totals = empty_bucket()
    models = {}
    unpriced: dict = {}
    total_cost = 0.0
    for name, b in by_model.items():
        for k in totals:
            totals[k] += b[k]
        c = cost_of(name, b, pricing)
        if c is None:
            unpriced[name] = b["input"] + b["cw5m"] + b["cw1h"] + b["cw_other"] + b["read"] + b["output"]
            models[name] = {**b, "cost_usd": None}
            continue
        total_cost += c
        models[name] = {**b, "cost_usd": round(c, 2)}
        key = price_key(name, pricing)
        if _family(key)[1] != _family(MODEL_TAGS.sub("", name))[1]:
            models[name]["priced_as"] = key  # a newer model, at its family's nearest price
    fresh_input = totals["input"] + totals["cw5m"] + totals["cw1h"] + totals["cw_other"]
    cache_read = totals["read"]
    # Output estimated from text length, for apps that keep no token counts.
    estimated = sum(b.get("est", 0) for b in by_model.values())
    grand = fresh_input + cache_read + totals["output"]
    return {
        "by_model": models,
        "totals": {
            "calls": totals["calls"],
            "fresh_input": fresh_input,
            "cache_read": cache_read,
            "output": totals["output"],
            "grand_total": grand,
            "estimated_output": estimated,
        },
        "cost_usd_estimate": round(total_cost, 2),
        # Models with no price row: their tokens are in the totals, their cost is not.
        "unpriced": unpriced,
        "prices_as_of": PRICES_AS_OF,
    }


def summarize_groups(unit: dict, work_bm: dict, commits: list, pricing: dict) -> tuple:
    """(headline tokens, by_group). Headline = ungrouped work + every named group.

    by_group is None unless config.json names groups; otherwise it maps "work"
    (repos in no group) and each group to its commit count and token summary.
    Cowork sessions are not split by group and stay under "work".
    """
    if not unit.get("groups"):
        return summarize_tokens(work_bm, pricing), None
    total = work_bm
    by_group = {"work": {"commits": 0, "tokens": summarize_tokens(work_bm, pricing)}}
    for name in unit["groups"]:
        bm = GROUP_SINKS.get(name, {})
        total = merge_by_model(total, bm)
        by_group[name] = {"commits": 0, "tokens": summarize_tokens(bm, pricing)}
    for c in commits:
        by_group.setdefault(c.get("group", "work"), {"commits": 0, "tokens": summarize_tokens({}, pricing)})
        by_group[c.get("group", "work")]["commits"] += 1
    return summarize_tokens(total, pricing), by_group


# ------------------------------- rendering --------------------------------- #


def human(n: int) -> str:
    if n >= 1_000_000_000:
        return f"{n/1e9:.2f}B"
    if n >= 1_000_000:
        return f"{n/1e6:.2f}M"
    if n >= 1_000:
        return f"{n/1e3:.1f}K"
    return str(n)


def has_tokens(split: tuple) -> bool:
    """True when a collector's (work, personal) pair holds any usage at all."""
    return any(b.get("calls") for part in split for b in part.values())


def sources_note(report: dict) -> str:
    # Only sources that put tokens in THIS report are named. One that was read
    # and found nothing is left out, so the header never claims data it lacks.
    extra = list(report.get("contributed") or [])
    # Worktree normalization always runs (incl. for Claude Code), so orchestrator
    # worktree usage is folded into every report regardless of the Codex/Grok flags.
    return ("incl. subagents + workflows" + "".join(" + " + e for e in extra)
            + " (incl. orchestrator worktrees)")


def render_commit(c: dict) -> str:
    repo = f"[{c['repo']}] " if c.get("repo") else ""
    if c.get("group"):
        repo = f"({c['group']}) {repo}"
    by = f"  [by {c['agent']}]" if c.get("by_agent") else ""
    return f"  {c['date']}  {c['hash']}  {repo}{c['subject']}{by}"


def commits_header(commits: list) -> str:
    """The commits heading, e.g. COMMITS (24, 3 by an agent, 18 with one)."""
    by = sum(1 for c in commits if c.get("by_agent"))
    helped = sum(1 for c in commits if c.get("agent") and not c.get("by_agent"))
    extra = "".join(f", {n} {what}" for n, what in ((by, "by an agent"), (helped, "with one")) if n)
    return f"COMMITS ({len(commits)}{extra})"


def render_agent_prs(lines: list, report: dict) -> None:
    if "agent_prs" not in report:
        return
    prs = report["agent_prs"]
    lines.append(f"\nPULL REQUESTS BY AGENTS, from GitHub ({len(prs)})")
    if report.get("agent_prs_error"):
        lines.append(f"  could not read GitHub: {report['agent_prs_error']}")
    for p in prs:
        when = p.get("merged") or p["opened"]
        tag = "(personal) " if p.get("personal") else ""
        lines.append(f"  {when}  {p['agent']:<8} {p['state']:<6} {tag}{p['repo']}#{p['number']}  {p['title']}")
    if not prs and not report.get("agent_prs_error"):
        lines.append("  (none in window)")


def render_token_block(lines: list, tk: dict, header: str, note: str) -> None:
    t = tk["totals"]
    lines.append(f"\n{header} ({human(t['calls'])} model turns {note})")
    lines.append(f"  output (generated): {human(t['output'])}"
                 + (f" (~{human(t['estimated_output'])} estimated from text length)"
                    if t.get("estimated_output") else ""))
    lines.append(f"  fresh input:        {human(t['fresh_input'])}")
    lines.append(f"  cache reads:        {human(t['cache_read'])}")
    lines.append(f"  grand total:        {human(t['grand_total'])}")
    lines.append("\n  per model:")
    for name, b in sorted(tk["by_model"].items(), key=lambda kv: -kv[1]["output"]):
        fi = b["input"] + b["cw5m"] + b["cw1h"] + b["cw_other"]
        cost = "unpriced" if b["cost_usd"] is None else f"${b['cost_usd']:.2f}"
        if b.get("priced_as"):
            cost += f" (at {b['priced_as']} prices)"
        lines.append(
            f"    {name:18} out={human(b['output']):>8}  "
            f"in={human(fi):>8}  read={human(b['read']):>8}  {cost}"
        )
    lines.append(f"\n  est. cost: ${tk['cost_usd_estimate']:.2f}  "
                 f"(ESTIMATE at API list prices of {tk.get('prices_as_of', PRICES_AS_OF)}, not billed cost)")
    if tk.get("unpriced"):
        lines.append("  not in that figure: " + ", ".join(
            f"{name} ({human(n)} tokens)" for name, n in tk["unpriced"].items())
            + ". Add their rates to pricing.json to price them.")


def render_groups(lines: list, report: dict) -> None:
    by_group = report.get("by_group")
    if not by_group:
        return
    lines.append("\nBY GROUP")
    for name, g in by_group.items():
        t = g["tokens"]
        lines.append(f"  {name:14} {g['commits']:>4} commits   out={human(t['totals']['output']):>8}"
                     f"   ${t['cost_usd_estimate']:.2f}")


def render_sessions(lines: list, report: dict) -> None:
    sessions = report.get("sessions") or {}
    if not sessions:
        return
    lines.append("\nOTHER AGENTS")
    for key, info in sessions.items():
        lines.append(f"  {OTHER_AGENTS[key][0]:12} {info['sessions']} session(s), {info['asks']} ask(s)")


def render_personal(lines: list, report: dict) -> None:
    pc = report.get("personal_commits") or []
    pt = report.get("personal_tokens")
    if not pc and not pt:
        return
    lines.append("\n" + "-" * 64)
    lines.append("PERSONAL PROJECTS — kept separate, NOT in the work totals above")
    lines.append(f"\n  commits ({len(pc)})")
    for c in pc:
        lines.append("  " + render_commit(c).lstrip())
    if pt:
        render_token_block(lines, pt, "  personal tokens", sources_note(report))


def render_text(report: dict) -> str:
    u, w = report["unit"], report["window"]
    lines = []
    lines.append("=" * 64)
    lines.append("STANDUP")
    scope = f"branch={u['branch'] or '(all)'}  author={u['author'] or '(all)'}"
    lines.append(f"  worktree: {u['path']}")
    lines.append(f"  {scope}")
    lines.append(f"  window:   {w['start']} -> {w['end']}")
    lines.append("=" * 64)

    commits = report["commits"]
    lines.append("\n" + commits_header(commits))
    for c in commits:
        lines.append(render_commit(c))
    if not commits:
        lines.append("  (none in window)")

    render_agent_prs(lines, report)
    render_token_block(lines, report["tokens"], "TOKENS", sources_note(report))
    render_activity(lines, report)
    render_worked_on(lines, report)
    render_groups(lines, report)
    render_sessions(lines, report)
    render_personal(lines, report)
    lines.append("=" * 64)
    if report.get("unread"):
        lines += ["", f"Left out: {report['unread']['left_out']} To read them: {report['unread']['install']}"]
    return "\n".join(lines)


# ------------------------------ first run ---------------------------------- #


def _newest(paths: list) -> str | None:
    """ISO date of the most recently changed file among `paths`, if any exist."""
    stamps = [os.path.getmtime(p) for p in paths if os.path.exists(p)]
    return dt.date.fromtimestamp(max(stamps)).isoformat() if stamps else None


def detect_agents() -> list[dict]:
    """Which agents have left data on this machine, and how fresh it is."""
    def files(*pattern):
        return glob.glob(os.path.join(*pattern), recursive=True)
    rows = [
        ("Claude Code", "tokens", files(PROJECTS_DIR, "**", "*.jsonl")),
        ("Codex", "tokens", files(CODEX_DIR, "sessions", "**", "*.jsonl*")
            + files(CODEX_DIR, "archived_sessions", "**", "*.jsonl*")),
        ("Grok", "tokens", files(GROK_SESSIONS_DIR, "*", "*", "updates.jsonl")),
        ("Cowork", "tokens", [f for root in COWORK_ROOTS for f in files(root, "**", "*.jsonl")]),
        ("Gemini CLI", "tokens", files(GEMINI_DIR, "tmp", "*", "chats", "session-*.json*")),
        ("opencode", "tokens", [OPENCODE_DB]),
        # The editor keeps no token counts, so its replies are estimated.
        ("Cursor", "tokens", files(CURSOR_SDK_STORES) + [CURSOR_DB, CURSOR_DB_LINUX]),
        ("Antigravity", "tokens", [f for store in antigravity_stores() for f in files(
            store, "brain", "*", ".system_generated", "logs", "transcript.jsonl")]),
    ]
    return [{"agent": name, "reads": reads, "last_data": _newest(paths)}
            for name, reads, paths in rows]


def check_setup() -> dict:
    """Everything a first run needs to know, without writing anything."""
    cfg = load_config()
    dev_roots = [os.path.abspath(os.path.expanduser(r))
                 for r in (cfg.get("dev_roots") or DEV_ROOTS_DEFAULT)]
    roots = [{"path": r, "exists": os.path.isdir(r),
              "repos": len(discover_repos(r)) if os.path.isdir(r) else 0} for r in dev_roots]
    files = {n: os.path.isfile(os.path.join(CONFIG_DIR, n))
             for n in ("config.json", "units.json", "style.md")}
    email = run_git(HOME, "config", "--global", "user.email") or None
    cutoff = (dt.date.today() - dt.timedelta(days=30)).isoformat()
    agents = detect_agents()
    problems = []
    if not shutil.which("git"):
        problems.append("git is not installed, so no commits can be read.")
    if not email:
        problems.append("git has no global user.email, so commits cannot be filtered to yours. "
                        "Set it with: git config --global user.email you@example.com")
    if not any(r["repos"] for r in roots):
        problems.append("No git repos found under " + ", ".join(dev_roots) +
                        '. Put your code folder in config.json as "dev_roots".')
    if not any(a["last_data"] for a in agents):
        problems.append("No agent data found. Reports will list commits with no tokens or cost.")
    unread = codex_unread()
    if unread:
        problems.append(f"Left out: {unread['left_out']} To read them: {unread['install']}")
    for a in agents:
        if a["last_data"] and a["last_data"] < cutoff:
            a["stale"] = True
    return {"config_dir": CONFIG_DIR, "github": cfg.get("github") is True, "files": files, "dev_roots": roots,
            "author": email, "units": sorted(k for k in load_units() if not k.startswith("_")),
            "voice": cfg.get("voice"), "agents": agents, "problems": problems,
            "ready": all(files[n] for n in ("config.json", "units.json")) and not problems}


def render_check(c: dict) -> str:
    lines = ["STANDUP SETUP CHECK", f"  config folder: {c['config_dir']}"]
    for name, there in c["files"].items():
        lines.append(f"    {name:<12} {'found' if there else 'missing'}")
    lines.append(f"  your commits:  {c['author'] or '(no git user.email)'}")
    lines.append("  code folders:")
    for r in c["dev_roots"]:
        lines.append(f"    {r['path']}  " + (f"{r['repos']} repos" if r["exists"] else "does not exist"))
    lines.append(f"  units:         {', '.join(c['units']) or '(none)'}")
    lines.append("  github:        " + ("on: lists agents' pull requests" if c.get("github")
                                     else 'off. "github": true in config.json lists agents\' pull requests'))
    lines.append("  agents:")
    for a in c["agents"]:
        state = (f"last data {a['last_data']}" + (" (over 30 days old)" if a.get("stale") else "")
                 if a["last_data"] else "no data on this machine")
        lines.append(f"    {a['agent']:<12} {a['reads']:<14} {state}")
    for problem in c["problems"]:
        lines.append(f"  PROBLEM: {problem}")
    lines.append("  " + ("Ready." if c["ready"] else "Not set up yet. Run with --init to write the missing files."))
    return "\n".join(lines)


def init_setup() -> list[str]:
    """Write the missing config files. Never overwrites one that exists."""
    os.makedirs(CONFIG_DIR, exist_ok=True)
    roots = [r for r in DEV_ROOTS_DEFAULT if os.path.isdir(r)]
    tilde = lambda p: "~" + p[len(HOME):] if p.startswith(HOME) else p
    wrote = []

    def write(name: str, text: str) -> None:
        path = os.path.join(CONFIG_DIR, name)
        if os.path.exists(path):
            return
        with open(path, "w") as fh:
            fh.write(text)
        wrote.append(path)

    write("config.json", json.dumps(
        {"dev_roots": [tilde(r) for r in roots], "groups": {}, "personal": []}, indent=2) + "\n")
    if roots:
        write("units.json", json.dumps(
            {"work": {"path": tilde(roots[0]), "all_branches": True}}, indent=2) + "\n")
    write("style.md", STYLE_STARTER)
    return wrote


# --------------------------- your style and setup ---------------------------- #
# The built-in style (style.example.md next to this file) always applies.
# ~/.claude/standup/style.md holds only what the user adds or changes, and wins
# where the two differ, so a plugin update reaches everyone and no copy goes stale.
# The setup answers (where the update is posted, who reads it, the voice, which
# projects are personal) live in config.json.

LEARNED = "## Learned from feedback"
STYLE_STARTER = ("# My Standup style\n\n"
                 "What you write here changes the built-in style; where the two differ, this file wins.\n\n"
                 + LEARNED + "\n")
PASTE_APPS = ["slack", "teams", "gchat", "email", "whatsapp", "discord", "plain"]
AUDIENCES = ["team", "boss", "me"]


def style_path() -> str:
    return os.path.join(CONFIG_DIR, "style.md")


def read_file(path: str) -> str | None:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def base_style() -> str:
    return read_file(os.path.join(SKILL_DIR, "style.example.md")) or ""


def learned_lines(text: str | None) -> list:
    """The saved preferences: the "- " lines under ## Learned from feedback."""
    _, sep, section = (text or "").partition(LEARNED)
    out = []
    for line in section.split("\n")[1:] if sep else []:
        if line.startswith("#"):
            break
        if line.startswith("- "):
            out.append(line[2:].strip())
    return out


@contextlib.contextmanager
def user_files_lock():
    """Hold while reading and rewriting a file in CONFIG_DIR, so two agents saving
    at once cannot lose each other's change."""
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(os.path.join(CONFIG_DIR, ".lock"), "a") as fh:
        if fcntl:
            fcntl.flock(fh, fcntl.LOCK_EX)
        yield


def write_whole(path: str, text: str) -> None:
    """Write the whole file or leave the old one: a temp file beside it, then a rename.
    A symlinked file is written where the link points."""
    path = os.path.realpath(path)
    folder = os.path.dirname(path)
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix="." + os.path.basename(path) + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        if os.path.exists(path):
            shutil.copymode(path, tmp)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def remember(add: str = "", replaces: str = "", forget: str = "") -> tuple:
    """Edit only the learned-feedback section of style.md: add one dated line,
    or remove lines. Creates the section, or the file, when missing."""
    add, replaces, forget = (add or "").strip(), (replaces or "").strip(), (forget or "").strip()
    if not (add or forget):
        return False, "Give `add` (a preference) or `forget` (text of a line to remove)."
    if "\n" in add or len(add) > 300:
        return False, "One preference per call: a single line, under 300 characters."
    with user_files_lock():
        path = style_path()
        text = read_file(path) or STYLE_STARTER
        head, sep, section = text.partition(LEARNED)
        lines = section.split("\n")[1:] if sep else []
        # The section runs to the next heading; anything after it is kept as it was.
        end = next((i for i, l in enumerate(lines) if l.startswith("#")), len(lines))
        learned, rest = lines[:end], lines[end:]
        # Each of forget and replaces removes one line at most: a loose match is refused, not guessed.
        drop = set()
        for t in (replaces, forget):
            hits = [i for i, l in enumerate(learned) if t and l.startswith("- ") and t.lower() in l.lower()]
            if len(hits) > 1:
                return False, f"{len(hits)} learned lines contain {t!r}; give more of the one to remove:\n" + \
                    "\n".join(learned[i] for i in hits)
            drop.update(hits)
        if forget and not drop:
            return False, f"No learned line contains {forget!r}."
        removed = len(drop)
        kept = [l for i, l in enumerate(learned) if i not in drop and l.strip()]
        if add:
            kept.append(f"- {dt.date.today().isoformat()}: {add}")
        body = head.rstrip("\n") + "\n\n" + LEARNED + "\n\n" + "\n".join(kept) + "\n"
        if rest:
            body += "\n" + "\n".join(rest).strip("\n") + "\n"
        write_whole(path, body)
    done = []
    if add:
        done.append(f"Saved: {add}")
    if removed:
        done.append(f"Removed {removed} line{'s' if removed != 1 else ''}.")
    return True, " ".join(done) + f" ({path})"


def setup_state() -> dict:
    cfg = load_config()
    return {"done": cfg.get("setup_done") is True, "paste_app": cfg.get("paste_app"),
            "audience": cfg.get("audience"), "voice": cfg.get("voice"),
            "personal": list(cfg.get("personal") or [])}


def save_setup(answers: dict) -> tuple:
    """Save the setup answers to config.json (merged, nothing else touched) and
    project names as learned lines in style.md. Marks setup as done."""
    if not isinstance(answers, dict):
        return False, "The answers must be an object."
    app, audience, voice = answers.get("paste_app"), answers.get("audience"), answers.get("voice")
    if app is not None and app not in PASTE_APPS:
        return False, "paste_app is one of " + ", ".join(PASTE_APPS) + "."
    if audience is not None and audience not in AUDIENCES:
        return False, "audience is one of " + ", ".join(AUDIENCES) + "."
    if voice is not None and not (isinstance(voice, str) and re.fullmatch(r"[a-z0-9-]{1,40}", voice)):
        return False, "voice is a voice's file name, like plain, pirate or one-liner."
    lists = {k: answers.get(k) or [] for k in ("personal_add", "personal_remove")}
    names = answers.get("names") or {}
    if not all(isinstance(v, list) and all(isinstance(x, str) and 0 < len(x) <= 80 for x in v) for v in lists.values()):
        return False, "personal_add and personal_remove are lists of project names."
    if not (isinstance(names, dict) and all(isinstance(k, str) and isinstance(v, str) and 0 < len(k) <= 80
                                            and 0 < len(v) <= 60 and "\n" not in v for k, v in names.items())):
        return False, "names maps a project to the name to call it, each under 60 characters."
    with user_files_lock():
        path = os.path.join(CONFIG_DIR, "config.json")
        cfg = load_user_json(path) if os.path.isfile(path) else {}
        if not cfg and not os.path.isfile(path):
            roots = [r for r in DEV_ROOTS_DEFAULT if os.path.isdir(r)]
            cfg = {"dev_roots": ["~" + r[len(HOME):] if r.startswith(HOME) else r for r in roots], "groups": {}, "personal": []}
        said = []
        if app:
            cfg["paste_app"] = app
            said.append("you post to " + {"gchat": "Google Chat", "plain": "plain text"}.get(app, app.capitalize() if app != "whatsapp" else "WhatsApp"))
        if audience:
            cfg["audience"] = audience
            said.append({"team": "your team reads it", "boss": "your boss reads it", "me": "it is for you"}[audience])
        if voice:
            cfg["voice"] = voice
            said.append(f"{voice} voice")
        personal = [p for p in (cfg.get("personal") or []) if p not in lists["personal_remove"]]
        personal += [p for p in lists["personal_add"] if p not in personal]
        if lists["personal_add"] or lists["personal_remove"]:
            cfg["personal"] = personal
            said.append("personal: " + (", ".join(personal) or "none"))
        cfg["setup_done"] = True
        write_whole(path, json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    for repo, name in names.items():
        if name.strip() and name.strip() != repo:
            ok, why = remember(add=f"Call {repo} \u201c{name.strip()}\u201d in updates.", replaces=f"Call {repo} \u201c")
            said.append(f"{repo} is called {name.strip()}" if ok else f"{repo} not renamed: {why}")
    return True, "Saved: " + ("; ".join(said) if said else "setup done") + "."


# The rules of the built-in style that can be checked by reading the text.
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
_MON = "|".join(MONTHS)
_DAY_RX = re.compile(r"(?:\b(" + "|".join(WEEKDAYS) + r"),?\s+)?\b(" + _MON + r")\s+(\d{1,2})(?:st|nd|rd|th)?\b(?:,?\s+(\d{4}))?", re.I)
_MONTH_RX = re.compile(r"\b(" + _MON + r")\s+(\d{4})\b", re.I)
STATUS_MARKS = ("✅", "🚧", "⛔", "🔁")


def lint_update(text: str, start: str, end: str) -> list:
    """What the written update gets wrong against the built-in style, one line
    each, for the agent to fix before anyone sees it. Empty when it is fine."""
    lo, hi = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    lines = [l for l in (text or "").strip().split("\n")]
    out = []
    short = lambda l: (l.strip()[:60] + "…") if len(l.strip()) > 60 else l.strip()
    title = next((l for l in lines if l.strip()), "")
    days = list(_DAY_RX.finditer(title))
    for m in days:
        wd, mon, day, year = m.group(1), MONTHS.index(m.group(2).capitalize()) + 1, int(m.group(3)), m.group(4)
        years = [int(year)] if year else sorted({lo.year, hi.year})
        dates = []
        for y in years:
            try:
                dates.append(dt.date(y, mon, day))
            except ValueError:
                pass
        if not dates:
            out.append(f"The title's date does not exist: {short(m.group(0))}")
            continue
        d = next((x for x in dates if lo <= x <= hi), dates[0])
        if not lo <= d <= hi:
            out.append(f"The title says {d.isoformat()}, outside the report ({start} to {end}).")
        elif wd and wd.capitalize() != WEEKDAYS[d.weekday()]:
            out.append(f"The title says {wd.capitalize()}, but {d.isoformat()} is a {WEEKDAYS[d.weekday()]}.")
    if not days:
        for m in _MONTH_RX.finditer(title):
            year = int(m.group(2))
            if not year:
                out.append(f"The title's date does not exist: {short(m.group(0))}")
                continue
            first = dt.date(year, MONTHS.index(m.group(1).capitalize()) + 1, 1)
            if not (first.year, first.month) in {(lo.year, lo.month), (hi.year, hi.month)}:
                out.append(f"The title says {m.group(0)}, outside the report ({start} to {end}).")
    items = 0
    for l in lines:
        if "\u2014" in l:
            out.append(f"No em dashes: {short(l)}")
        if "->" in l:
            out.append(f"Use → (not ->): {short(l)}")
        if l.lstrip().startswith("#") or "**" in l or re.search(r"\[[^\]]+\]\(https?://", l):
            out.append(f"No markup (#, **, [link](url)): {short(l)}")
        if re.match(r"\s*[-*]\s+\S", l):
            out.append(f"Start items with •, not - or *: {short(l)}")
        if l.lstrip().startswith("•"):
            items += 1
            if not any(s in l for s in STATUS_MARKS) or "→" not in l:
                out.append(f"Every item needs a status mark (✅ 🚧 ⛔ 🔁) and →: {short(l)}")
    if items > 8:
        out.append(f"{items} items; the style asks for at most eight.")
    return out


# --------------------------------- main ------------------------------------ #


def main() -> None:
    p = argparse.ArgumentParser(description="Standup: commits + token usage for a work unit.")
    p.add_argument("--unit", help="named work unit from units.json")
    p.add_argument("--path", help="worktree path (default: cwd)")
    p.add_argument("--branch", help="git branch (default: current)")
    p.add_argument("--author", help="commit/author filter email (default: git config user.email)")
    p.add_argument("--since", help="start date YYYY-MM-DD (default: today)")
    p.add_argument("--until", help="end date YYYY-MM-DD (default: today)")
    p.add_argument("--days", type=int, help="last N days inclusive (overrides since/until)")
    p.add_argument("--all-branches", action="store_true", help="do not filter by branch")
    p.add_argument("--all-authors", action="store_true", help="do not filter commits by author")
    p.add_argument("--no-codex", action="store_true",
                   help="exclude Codex CLI token usage (Claude only)")
    p.add_argument("--no-grok", action="store_true",
                   help="exclude Grok CLI token usage")
    p.add_argument("--no-cowork", action="store_true",
                   help="exclude Claude Cowork (local agent mode) token usage")
    p.add_argument("--skip", metavar="AGENTS",
                   help="comma list of other agents to leave out: "
                        "gemini, opencode, cursor, antigravity")
    p.add_argument("--pricing", help="path to a pricing.json override")
    p.add_argument("--json", action="store_true", help="emit JSON instead of text")
    p.add_argument("--check", action="store_true",
                   help="first run: show config, code folders and which agents have data; writes nothing")
    p.add_argument("--init", action="store_true",
                   help="first run: write the missing config files, then show --check")
    p.add_argument("--lint", action="store_true",
                   help="check an update (read from stdin) against the style for the dates given; exit 1 if it breaks a rule")
    p.add_argument("--setup", metavar="JSON",
                   help='save setup answers: {"paste_app","audience","voice","personal_add","personal_remove","names"}')
    args = p.parse_args()

    if args.lint:
        start, end = local_date_bounds(args.since, args.until, args.days)
        problems = lint_update(sys.stdin.read(), start.isoformat(), end.isoformat())
        print("\n".join(problems) if problems else "ok")
        sys.exit(1 if problems else 0)
    if args.setup is not None:
        try:
            ok, said = save_setup(json.loads(args.setup))
        except ValueError:
            ok, said = False, "--setup takes JSON."
        print(said)
        sys.exit(0 if ok else 1)

    if args.check or args.init:
        wrote = init_setup() if args.init else []
        check = check_setup()
        if args.json:
            print(json.dumps({**check, "wrote": wrote}, indent=2))
        else:
            for path in wrote:
                print(f"wrote {path}")
            print(render_check(check))
        return

    unit = resolve_unit(args)
    start, end = local_date_bounds(args.since, args.until, args.days)
    pricing = load_pricing(args.pricing)

    commits, personal_commits = collect_commits(unit, start, end)
    agents = collect_agents(unit, start, end, args)
    work_bm, personal_bm = agents["split"]
    tokens, by_group = summarize_groups(unit, work_bm, commits, pricing)
    personal_tokens = summarize_tokens(personal_bm, pricing) if personal_bm else None

    report = {
        "unit": unit,
        "window": {"start": start.isoformat(), "end": end.isoformat()},
        "commits": commits,
        "personal_commits": personal_commits,
        "tokens": tokens,
        "personal_tokens": personal_tokens,
        "includes_codex": not args.no_codex,
        "includes_grok": not args.no_grok,
        "includes_cowork": not args.no_cowork,
        "includes_other": agents["includes_other"],
        # Sources that actually put tokens in this report (the includes_* flags
        # only say which were looked at), and those whose tokens are estimated.
        "contributed": agents["contributed"],
        "estimated": agents["estimated"],
        "sessions": agents["sessions"],
        "activity": summarize_activity(unit, commits, personal_commits, start, end),
    }
    report["worked_on"], report["worked_on_trimmed"], _ = collect_worked_on(
        unit, start, end, worked_on_agents(args))
    add_agent_prs(report, unit, start, end)
    if by_group:
        report["by_group"] = by_group
    unread = None if args.no_codex else codex_unread()
    if unread:
        report["unread"] = unread

    if args.json:
        report["hours"] = collect_hours(unit, start, end, commits, agents["turns"],
                                        not args.no_codex, not args.no_cowork)
        print(json.dumps(report, indent=2))
    else:
        print(render_text(report))


if __name__ == "__main__":
    main()
