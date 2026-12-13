#!/usr/bin/env python3
"""Standup as a local MCP server, for agents that run in a sandbox (Claude Cowork).

A sandboxed agent cannot read the user's agent sessions: Claude's own folders
are never shared into Cowork. This server is started by the Claude app on the
user's computer, runs standup.py there as the user, and hands back the same
report the script prints. The agent in the sandbox writes the update from it.

Six tools, and one more only the Wrapped view calls:
  standup_check    -> `standup.py --check`, plus where the server is running
  standup_report   -> `standup.py --json` (a day or a range) or
                      `standup_week.py --json` (a week or a month), plus the
                      user's style.md, default voice and own voices, which a
                      sandbox can't read
  standup_view     -> the report cards in the browser on this computer, with
                      the written update, for apps that can't show them
  standup_wrapped  -> the year as posters, played in the chat by apps that show
                      MCP Apps; elsewhere (or with open) written to
                      ~/.claude/standup/wrapped/ and opened in the browser here
  standup_remember -> add or remove one line under "## Learned from feedback"
                      in style.md
  standup_setup    -> save the first-run answers (where the update is posted,
                      who reads it, the voice, which projects are personal) to
                      config.json
  standup_wrapped_pictures -> the posters' pictures, for the Wrapped view only

What writes: standup_remember, standup_setup, check's init, the Wrapped page,
and clients.jsonl, the last 20 apps that connected (name, version, capability
names), so a host that claims the view and doesn't show it can be named.

Two prompts, so a host can offer Standup in a menu: `standup` (period, unit
and voice, each with completions) and `setup`.

Two interactive views (MCP Apps), put together when a host asks for them.
`ui://standup/report.html`, from app/: hosts that render MCP Apps show
standup_report's result as report cards (a poster, the update, an hour-by-hour
map and a receipt), and its nav asks this server for other periods.
`ui://standup/wrapped.html`, from wrapped/: standup_wrapped's year as posters
played like stories. The page carries the template, fonts and GSAP (about 1 MB);
its pictures (about 5 MB) it asks for from standup_wrapped_pictures in batches,
so no message is large and none of it reaches the model.

Only a host that says at initialize that it shows MCP Apps gets the view's
data: the whole report as structuredContent, and a line telling the agent to
send the written update back for the view. Other hosts get the report as text,
without the hour-by-hour map, which only the view draws. (Claude Code gives its
agent structuredContent in place of the text, so sending it to a host with no
view would only cost the agent tokens.) The update call reuses the report it
follows instead of reading everything again, and answers the agent in a line.

An app that says it shows the view may still not show it: the Claude app
passes this server on to a claude.ai chat, which doesn't. So the server never
tells the agent the cards or posters are on screen; standup_view, or
standup_wrapped with open, opens them here instead. For agents with a shell on
this computer and no tools, `standup_mcp.py --view` does the same (see cards();
`--view wrapped`: the posters), and `--export FILE` writes the cards as one
static page.

MCP over stdio: one JSON-RPC message per line. Python 3.9, no packages, no
network. It runs the scripts as they are, so the report is the same one a
terminal agent gets. Only the flags listed in FLAGS reach them: nothing that
writes a file outside ~/.claude/standup. The browser opens only from
standup_view and standup_wrapped, on a page this server wrote.
"""

from __future__ import annotations

import base64
import datetime as dt
import json
import os
import platform
import re
import select
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = {"day": "standup.py", "week": "standup_week.py"}
WRAPPED_SCRIPT = "standup_wrapped.py"

# The flags each script takes here, and whether a flag takes a value (True),
# none (False) or may take one (OPTIONAL). The same flags SKILL.md and week.md
# document; --wrapped, --open and --pricing are left out because they write or
# read files by path.
OPTIONAL = None
_SHARED = {"--unit": True, "--path": True, "--branch": True, "--author": True,
           "--since": True, "--until": True, "--all-branches": False,
           "--all-authors": False, "--no-codex": False, "--no-grok": False,
           "--no-cowork": False, "--skip": True}
FLAGS = {
    "day": {**_SHARED, "--days": True},
    "week": {**_SHARED, "--week-offset": True, "--month": OPTIONAL},
    "wrapped": _SHARED,
}

PROTOCOL = "2025-06-18"

APP_URI = "ui://standup/report.html"
APP_MIME = "text/html;profile=mcp-app"
APP_DIR = os.path.join(HERE, "app")
APP_FONTS = [  # (file, weight, extra descriptors)
    ("allo.woff2", "300 800", ""),
    ("jetbrains-mono-latin-400-normal.woff2", "400", ""),
    ("jetbrains-mono-latin-700-normal.woff2", "700", ""),
]
WRAPPED_URI = "ui://standup/wrapped.html"
PICTURES_TOOL = "standup_wrapped_pictures"
VOICES = ["plain", "pirate", "genz", "corporate", "oneliner", "observational"]

TOOLS = [
    {
        "name": "standup_check",
        "description": (
            "First run, or when a report looks empty: shows Standup's config, the "
            "code folders it found, which agents have data on this computer, and "
            "problems to fix. Set init to write the missing config files first. "
            "Runs on the user's computer, not in the sandbox."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "init": {"type": "boolean",
                         "description": "Write the missing config files in ~/.claude/standup, then check."},
            },
            "additionalProperties": False,
        },
        # init only adds missing files, so running it twice changes nothing.
        "annotations": {"title": "Standup check", "readOnlyHint": False, "destructiveHint": False,
                        "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "standup_report",
        "description": (
            "The data behind a standup update, read on the user's computer: commits, "
            "uncommitted work, what each agent session was about, tokens and "
            "estimated cost. Returns the report JSON that `standup.py --json` "
            "prints. period 'day' covers today, or --since/--until/--days; period "
            "'week' covers the current week, --week-offset, --month or "
            "--since/--until. Pass the same flags the standup skill documents in "
            "args, and always one of --unit <name> or --path <folder>, e.g. "
            "[\"--unit\", \"work\"]: there is no current folder here. A path is a "
            "path on the user's computer (~ works); a Cowork path under "
            "/sessions/.../mnt/ is mapped back when the match is unambiguous. "
            "In a week or month report, by_day holds each day's commit count; "
            "the commits themselves, with their dates, are in commits. "
            "settings holds style_base (the built-in style) and style (the user's "
            "style.md, which wins where they differ), their setup answers and "
            "default voice, and the text of their own voices. Once the update is "
            "written, call again with the same period and args and set update to "
            "the texts by voice (plain, pirate, genz, corporate, one-liner, "
            "observational): the server checks them against the style and says "
            "what to fix, and hosts that show the report view show them."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "period": {"type": "string", "enum": ["day", "week"],
                           "description": "'day' runs standup.py, 'week' runs standup_week.py. Default 'day'."},
                "args": {"type": "array", "items": {"type": "string"},
                         "description": "Flags for the script, as separate items."},
                "update": {"type": "object", "additionalProperties": {"type": "string"},
                           "description": "The written update by voice, for the report view, e.g. "
                                          "{\"plain\": \"...\", \"pirate\": \"...\"}."},
            },
            "additionalProperties": False,
        },
        # Hosts that render MCP Apps show the result in the report view. The
        # flat key is the spec's older form, kept for hosts that still read it.
        "_meta": {"ui": {"resourceUri": APP_URI}, "ui/resourceUri": APP_URI},
        # Read-only, so hosts can run it (and the view's period switches) without asking.
        "annotations": {"title": "Standup report", "readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "standup_view",
        "description": (
            "Open the report cards in the browser on the user's computer, with the written "
            "update in them. Same period and args as standup_report, and update by voice. "
            "Use it when the user doesn't see the cards in the chat, or when this chat "
            "reaches the user's computer through another app (a claude.ai chat linked to the "
            "Claude app), where the chat can't show them. It checks the update like "
            "standup_report and reuses its report. Returns the link."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "period": {"type": "string", "enum": ["day", "week"], "description": "As standup_report. Default 'day'."},
                "args": {"type": "array", "items": {"type": "string"}, "description": "As standup_report."},
                "update": {"type": "object", "additionalProperties": {"type": "string"},
                           "description": "The written update by voice, e.g. {\"plain\": \"...\"}."},
            },
            "additionalProperties": False,
        },
        "annotations": {"title": "Open Standup cards", "readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "standup_remember",
        "description": (
            "Save how the user wants their updates written, for every later update: adds a "
            "dated line under '## Learned from feedback' in their style.md, or removes the "
            "line matching `forget`. Use it when the user corrects an update in a way that "
            "should hold next time, or says 'forget that'. One preference per call, in the "
            "user's terms. Never the content of the work, anything pasted, or a secret."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "add": {"type": "string", "description": "The preference, one line, e.g. 'Codex image runs are one line.'"},
                "replaces": {"type": "string", "description": "Text of an older line this one changes; that line is removed."},
                "forget": {"type": "string", "description": "Remove the one learned line containing this text. Several matches are refused and listed."},
            },
            "additionalProperties": False,
        },
        "annotations": {"title": "Remember a preference", "readOnlyHint": False,
                        "destructiveHint": True, "openWorldHint": False},
    },
    {
        "name": "standup_setup",
        "description": (
            "Save the user's first-run answers, for every later update: where they post "
            "it (sets the report view's copy key), who reads it (team or boss: no token "
            "or cost numbers; me: numbers welcome), their default voice, which projects "
            "are personal, and what to call a project. Only what the user chose; give "
            "only the answers they gave."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "paste_app": {"type": "string", "enum": ["slack", "teams", "gchat", "email", "whatsapp", "discord", "plain"]},
                "audience": {"type": "string", "enum": ["team", "boss", "me"]},
                "voice": {"type": "string", "description": "plain, pirate, genz, corporate, one-liner, observational, or one of theirs"},
                "personal_add": {"type": "array", "items": {"type": "string"}, "description": "Projects (repo names) to keep out of the work totals."},
                "personal_remove": {"type": "array", "items": {"type": "string"}},
                "names": {"type": "object", "additionalProperties": {"type": "string"},
                          "description": "A repo name to what the update calls it, e.g. {\"standup-site\": \"Standup\"}."},
            },
            "additionalProperties": False,
        },
        "annotations": {"title": "Save Standup setup", "readOnlyHint": False,
                        "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    },
]

TOOLS += [
    {
        "name": "standup_wrapped",
        "description": (
            "Standup Wrapped: the user's year with their coding agents as posters, read on "
            "their computer. Use it when they say \"standup wrapped\", \"my wrapped\", "
            "\"wrapped 2026\" or \"print my year\", ask for a wrapped of their year, or ask what "
            "they worked on this year or in a year (\"what did I work on in 2026\"). Covers 1 January to today; args takes "
            "--since/--until for another window and --unit or --path for another scope (by "
            "default the work unit, else every repo in their code folders). Apps that show "
            "MCP Apps may play the posters in the chat like stories; elsewhere the posters are "
            "written to one HTML page on their computer and opened in their browser there. If "
            "the user says they don't see the posters, or this chat reaches their computer "
            "through another app (a claude.ai chat linked to the Claude app), call it with open "
            "set to true. A full year can take a few minutes: while it says it is still reading, "
            "call it again. Call standup_year first: it gives the projects, their parts and the months "
            "the words the posters show. Say what it found in a line; no update to write."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "args": {"type": "array", "items": {"type": "string"},
                         "description": "Flags for standup_wrapped.py, as separate items, e.g. [\"--since\", \"2026-03-01\"]."},
                "open": {"type": "boolean", "description": "Write the posters to one page and open it in the browser on the user's computer, instead of the chat. Default false where the app shows MCP Apps, else true."},
            },
            "additionalProperties": False,
        },
        "_meta": {"ui": {"resourceUri": WRAPPED_URI}, "ui/resourceUri": WRAPPED_URI},
        "annotations": {"title": "Standup Wrapped", "readOnlyHint": False, "destructiveHint": False,
                        "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "standup_year",
        "description": (
            "What the user worked on over the year, in the words the Wrapped posters show: by project, by company and by kind of "
            "work, month by month. Use it when they prepare a yearly or performance review, and "
            "before standup_wrapped. Asked what they worked on this year or in a year, or for a "
            "wrapped of it, they want the posters: name the work here before you answer, then "
            "call standup_wrapped. Folders are not "
            "projects: it lists the ones with no name yet, with what each says about itself. Name "
            "them in words a manager would know, and call again with save. The names are kept for "
            "every later year and every poster; save again to correct one. Covers 1 January to "
            "today; args as standup_wrapped. A full year can take a few minutes: while it says it is "
            "still reading, call it again. How conversations began is there as evidence: never quote it."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "args": {"type": "array", "items": {"type": "string"}, "description": "As standup_wrapped."},
                "save": {
                    "type": "object",
                    "description": "Names to keep. Only what you give changes; null removes one.",
                    "properties": {
                        "projects": {"type": "object", "description": (
                            "Folder to what it is: {\"acme-shop-frontend\": {\"name\": \"Online shop\", \"company\": \"Acme\", "
                            "\"initiative\": \"Checkout relaunch\", \"type\": \"Product\"}}. Folders of one product share a name. "
                            "company: who it was for, \"Own projects\" when it is the user's own, left out when unknown. "
                            "type: the kind of work, at most seven across the year.")},
                        "topics": {"type": "object", "additionalProperties": {"type": ["string", "null"]},
                                   "description": "A topic to plain words for it, or \"\" to leave it out. These also name the parts of a project that fills whole months: {\"auth\": \"Sign-in\", \"login\": \"Sign-in\"}."},
                        "months": {"type": "object", "description": (
                            "The things worth telling a manager, three to eight a month: {\"2026-03\": [{\"date\": \"2026-03-12\", "
                            "\"project\": \"Online shop\", \"text\": \"New checkout, live in three countries\"}]}. Plain words, at most 90 "
                            "characters, only what the evidence shows. Add \"part\": \"Sign-in\" to a line of a project shown by its parts.")},
                        "hidden": {"type": "object", "additionalProperties": {"enum": [True, None]}, "description": (
                            "Names to black out, when the user says so (\"redact Acme\", \"don't show the client\"): {\"Acme\": true}. A band covers "
                            "them everywhere on the posters, inside sentences too, and the page does not hold them. null shows one again. "
                            "Only the words given are covered: for a client, give its projects' names too. Then call standup_wrapped again.")},
                    },
                    "additionalProperties": False,
                },
            },
            "additionalProperties": False,
        },
        "annotations": {"title": "Your year of work", "readOnlyHint": False, "destructiveHint": False,
                        "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": PICTURES_TOOL,
        "description": "For the Wrapped view only: the posters' pictures. With no names, each picture's size.",
        "inputSchema": {
            "type": "object",
            "properties": {"names": {"type": "array", "items": {"type": "string"}}},
            "additionalProperties": False,
        },
        # Only the view calls it; the model never sees it.
        "_meta": {"ui": {"visibility": ["app"]}},
        "annotations": {"title": "Wrapped pictures", "readOnlyHint": True, "openWorldHint": False},
    },
]

PERIODS = ["today", "yesterday", "this week", "last week", "this month", "last month"]

PROMPTS = [
    {
        "name": "standup",
        "title": "Standup update",
        "description": "Write the standup update: what you and your agents did, with tokens and cost.",
        "arguments": [
            {"name": "period", "description": "today (default), yesterday, this week, last week, "
                                              "this month, last month, or any dates"},
            {"name": "unit", "description": "Which unit from units.json. Default: work, when it exists"},
            {"name": "voice", "description": "pirate, genz, corporate, one-liner, observational, "
                                             "or one of yours. Default: plain"},
        ],
    },
    {
        "name": "setup",
        "title": "Set up Standup",
        "description": "Check what Standup can read on this computer and create the missing settings.",
    },
]


# What the host said at initialize: whether it shows MCP Apps.
CLIENT = {"ui": False}
UI_EXTENSION = "io.modelcontextprotocol/ui"

# The last few reports, so the update call that follows one, and the view asking
# for the report it was just sent, don't read everything again:
# {(period, args, today): (time, report)}. The update call reuses a report for 15
# minutes; any other call for a minute, so a new request still gets fresh data.
REPORTS: dict = {}
REUSE_SECONDS = {"update": 15 * 60, "other": 60}
KEEP_REPORTS = 4


def shows_view(params: dict) -> bool:
    """True when an initialize request says the host renders MCP Apps."""
    caps = (params or {}).get("capabilities") or {}
    return any(isinstance(group, dict) and UI_EXTENSION in group
               for group in (caps.get("extensions"), caps.get("experimental")))


KEEP_CLIENTS = 20


def log_client(params: dict) -> None:
    """Adds the app that connected to ~/.claude/standup/clients.jsonl, keeping the last
    KEEP_CLIENTS: its name and version, and the names of the capabilities it sent. Never
    stops the server."""
    params = params or {}
    info = params.get("clientInfo") or {}
    caps = params.get("capabilities") or {}
    line = json.dumps({
        "at": dt.datetime.now().isoformat(timespec="seconds"),
        "name": info.get("name"), "version": info.get("version"),
        "protocol": params.get("protocolVersion"),
        "capabilities": sorted(caps) if isinstance(caps, dict) else [],
        "extensions": sorted(k for g in ("extensions", "experimental")
                             if isinstance(caps.get(g), dict) for k in caps[g]),
        "view": shows_view(params)}, ensure_ascii=False)
    try:
        path = os.path.join(engine().CONFIG_DIR, "clients.jsonl")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        lines = (read_text(path) or "").splitlines()[-(KEEP_CLIENTS - 1):]
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join([*lines, line]) + "\n")
    except (Exception, SystemExit):  # a broken config stops the engine; not the handshake
        pass


def check_args(period: str, args: list) -> str | None:
    """An error message, or None when every flag is allowed."""
    allowed = FLAGS[period]
    i = 0
    while i < len(args):
        flag = args[i]
        if not isinstance(flag, str) or flag not in allowed:
            return f"{flag!r} is not a flag standup_report takes for period {period!r}. " \
                   f"Allowed: {', '.join(sorted(allowed))}."
        has_value = i + 1 < len(args) and isinstance(args[i + 1], str)
        if allowed[flag] is True:
            if not has_value:
                return f"{flag} needs a value."
            i += 1
        elif allowed[flag] is OPTIONAL and has_value and not args[i + 1].startswith("--"):
            i += 1
        i += 1
    return None


# Cowork shows a folder the user added at /sessions/<id>/mnt/<folder name>/...
_SANDBOX_PATH = re.compile(r"^/sessions/[^/]+/mnt/([^/]+)(/.*)?$")


def engine():
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import standup
    return standup


def wrapped_engine():
    engine()
    import standup_wrapped
    return standup_wrapped


def code_roots() -> list:
    s = engine()
    roots = s.load_config().get("dev_roots") or s.DEV_ROOTS_DEFAULT
    return [os.path.abspath(os.path.expanduser(r)) for r in roots]


def host_path(value: str) -> tuple[str | None, str]:
    """(the folder on this computer, a note) for a --path value. A sandbox path
    is mapped back when exactly one code folder, or one folder in the home
    folder, has the mounted folder's name."""
    path = os.path.expanduser(value)
    if os.path.isdir(path):
        return path, ""
    m = _SANDBOX_PATH.match(value)
    if m:
        name, rest = m.group(1), (m.group(2) or "").lstrip("/")
        found = {r for r in code_roots() if os.path.basename(r) == name}
        if os.path.isdir(os.path.join(os.path.expanduser("~"), name)):
            found.add(os.path.join(os.path.expanduser("~"), name))
        hits = [os.path.join(r, rest) for r in found if os.path.isdir(os.path.join(r, rest))]
        if len(hits) == 1:
            return hits[0], f"Read {value} as {hits[0]} on the user's computer."
    return None, (f"{value} is not a folder on the user's computer. Sandbox paths don't exist "
                  f"here: give the folder's path on the computer (~ works), or a unit.")


def scope_args(args: list) -> tuple[list | None, str]:
    """args with --path made a folder on this computer, or (None, why not).

    A report with no --unit and no --path would read the server's own current
    folder, which is nothing the user picked, so one of the two is required."""
    if "--path" in args:
        i = args.index("--path") + 1
        path, note = host_path(args[i])
        if path is None:
            return None, note
        return args[:i] + [path] + args[i + 1:], note
    if "--unit" in args:
        return args, ""
    units = ", ".join(sorted(u for u in engine().load_units() if not u.startswith("_"))) or "none set up yet"
    return None, ("Name what to report on: --unit <name> (units: " + units + ") or --path "
                  "<folder on the user's computer>. There is no current folder here.")


def read_text(path: str) -> str | None:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def settings() -> dict:
    """What the skill reads from ~/.claude/standup before writing, for an agent
    that can't reach that folder: style.md, the default voice, the user's voices."""
    s = engine()
    own = {}
    folder = os.path.join(s.CONFIG_DIR, "voices")
    if os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            if name.endswith(".md"):
                text = read_text(os.path.join(folder, name))
                if text:
                    own[name[:-3]] = text[:8000]
    style = read_text(s.style_path())
    return {"style_base": s.base_style(), "style": style, "learned": s.learned_lines(style),
            "setup": s.setup_state(), "voice": s.load_config().get("voice"), "own_voices": own}


def remember(add: str, replaces: str, forget: str) -> tuple:
    return engine().remember(add, replaces, forget)


def compact_report(report: dict) -> dict:
    """The report with nothing said twice. `by_day` repeats every commit under
    its day (a quarter of a month's report); here it holds the count, and each
    commit still carries its date. The indented form was a quarter whitespace."""
    by_day = report.get("by_day")
    if isinstance(by_day, dict):
        report["by_day"] = {day: len(c) if isinstance(c, list) else c for day, c in by_day.items()}
    report["settings"] = settings()
    return report


RUN_TIMEOUT = 600  # seconds; a year of history on a big machine takes well under this
# The Claude app gives a tool call 60 seconds, then starts this server again, and the reading with
# it. So over stdio a call that isn't done by then says so, the reading goes on, and the same call
# made again picks it up. None: wait for it (the browser, a terminal).
PATIENCE = None
PATIENCE_STDIO = 40
JOBS: dict = {}  # {(script, *args): (process, its output, its errors, when it began)}
JOB_KEPT = 15 * 60  # seconds a reading nobody came back for is still worth handing over


class StillReading(Exception):
    """A script that is still running when the call has to answer."""


def run(script: str, args: list) -> tuple[bool, str]:
    key = (script, *args)
    if key in JOBS and time.time() - JOBS[key][3] > JOB_KEPT:
        JOBS.pop(key)[0].kill()
    if key not in JOBS:
        out, err = tempfile.TemporaryFile("w+"), tempfile.TemporaryFile("w+")
        JOBS[key] = (subprocess.Popen([sys.executable, os.path.join(HERE, script), *args],
                                      stdout=out, stderr=err, stdin=subprocess.DEVNULL), out, err, time.time())
    proc, out, err, began = JOBS[key]
    try:
        proc.wait(RUN_TIMEOUT if PATIENCE is None else PATIENCE)
    except subprocess.TimeoutExpired:
        if PATIENCE is not None and time.time() - began < RUN_TIMEOUT:
            raise StillReading from None
        JOBS.pop(key)
        proc.kill()
        return False, f"{script} was stopped after {RUN_TIMEOUT // 60} minutes. Try a shorter period."
    JOBS.pop(key)
    with out, err:
        out.seek(0)
        err.seek(0)
        if proc.returncode != 0:
            return False, (err.read() or out.read()).strip() or f"{script} exited {proc.returncode}"
        return True, out.read()


def host_line() -> str:
    # Says where the server runs: macOS here means the reading happens on the
    # user's Mac, which is the point of this server.
    return f"Standup server running on {platform.system()} {platform.release()}, " \
           f"home {os.path.expanduser('~')}, Python {platform.python_version()}."


def plugin_version() -> str:
    try:
        with open(os.path.join(HERE, "..", "..", "plugin.json"), encoding="utf-8") as f:
            return json.load(f).get("version") or "0"
    except (OSError, ValueError):
        return "0"


def voice_texts(update) -> dict:
    """The update's texts keyed the way the view names voices ("one-liner" is "oneliner")."""
    if not isinstance(update, dict):
        return {}
    out = {}
    for key, text in update.items():
        voice = re.sub(r"[^a-z]", "", str(key).lower())
        if voice in VOICES and isinstance(text, str) and text.strip():
            out[voice] = text.strip()
    return out


SEE_VIEW = ("If the user says they don't see the cards, call standup_view with the same "
            "period, args and update.")


def call_tool(name: str, arguments: dict, ui: bool | None = None) -> tuple:
    """(ok, the text the agent reads, structuredContent or None, _meta or None).

    ui says whether the caller shows the view; the host's answer at initialize
    when not given. The update call's structuredContent is only the update: the
    report the view shows goes in _meta, which the spec keeps out of the agent's
    context, so the agent isn't sent the report twice."""
    ui = CLIENT["ui"] if ui is None else ui
    if name == "standup_check":
        ok, out = run(SCRIPTS["day"], ["--init"] if arguments.get("init") else ["--check"])
        return ok, host_line() + "\n\n" + out, None, None
    if name == "standup_view":
        ok, text = open_cards(arguments)
        return ok, text, None, None
    if name == "standup_report":
        period = arguments.get("period") or "day"
        if period not in SCRIPTS:
            return False, "period must be 'day' or 'week'.", None, None
        args = arguments.get("args") or []
        if not isinstance(args, list):
            return False, "args must be a list of strings.", None, None
        args = [a for a in args if a != "--json"]  # the report is always JSON
        problem = check_args(period, args)
        if problem:
            return False, problem, None, None
        args, note = scope_args(args)
        if args is None:
            return False, note, None, None
        is_update = "update" in arguments
        updates = voice_texts(arguments.get("update"))
        if is_update and not isinstance(arguments.get("update"), dict):
            return False, "update is the written update by voice, e.g. {\"plain\": \"...\"}.", None, None
        if is_update and ui and not updates:
            return True, ("The view shows only these voices: " + ", ".join(VOICES).replace("oneliner", "one-liner") + ". Send the update under "
                          "one of them (an own voice as plain) to show it."), None, None
        key = (period, tuple(args), dt.date.today().isoformat())
        held = REPORTS.get(key)
        if held and time.time() - held[0] < REUSE_SECONDS["update" if is_update else "other"]:
            report = held[1]
        else:
            ok, out = run(SCRIPTS[period], [*args, "--json"])
            if not ok:
                return False, out, None, None
            try:
                report = compact_report(json.loads(out))
            except ValueError:
                return True, out, None, None
            REPORTS.pop(key, None)
            REPORTS[key] = (time.time(), report)
            while len(REPORTS) > KEEP_REPORTS:
                REPORTS.pop(next(iter(REPORTS)))
        if is_update:
            w = report.get("window") or {}
            problems = [f"{voice}: {p}" for voice, t in arguments["update"].items() if isinstance(t, str)
                        for p in engine().lint_update(t, w.get("start"), w.get("end"))] if w.get("start") else []
            if problems:
                return True, ("Not shown yet: the update breaks the style. Fix these, then call again "
                              "with the same period and args:\n- " + "\n- ".join(problems[:20])), None, None
            if not ui:
                return True, ("Checked: the update follows the style. To show it as cards, call "
                              "standup_view with the same period, args and update."), None, None
        if updates:
            text = (f"Checked, and sent to the report view in {len(updates)} "
                    f"voice{'s' if len(updates) != 1 else ''}. {SEE_VIEW}")
            return True, (note + "\n" + text) if note else text, {"updates": updates}, \
                {"standup/report": {**report, "updates": updates}}
        # The agent reads the report without the hour-by-hour map; the view gets all of it.
        text = json.dumps({k: v for k, v in report.items() if k != "hours"}, separators=(",", ":"), ensure_ascii=False)
        if not ui:
            return True, (note + "\n" + text) if note else text, None, None
        ask = ("This app may show the report view as cards; some apps that say so don't. Once the "
               "update is written, call standup_report again with the same period and args, and "
               "update set to the texts by voice. Never tell the user the cards are on screen. "
               + SEE_VIEW)
        note = (note + "\n" if note else "") + ask
        # Some hosts (Claude Code among them) give the agent structuredContent and not the text.
        return True, note + "\n" + text, {**report, "note": note}, None
    if name == "standup_wrapped":
        return call_wrapped(arguments, ui)
    if name == "standup_year":
        return call_year(arguments)
    if name == PICTURES_TOOL:
        return call_pictures(arguments)
    if name == "standup_remember":
        ok, text = remember(arguments.get("add"), arguments.get("replaces"), arguments.get("forget"))
        return ok, text, None, None
    if name == "standup_setup":
        ok, text = engine().save_setup(arguments)
        return ok, text, None, None
    return False, f"Unknown tool {name!r}.", None, None


WRAPPED: dict = {}  # {(args, today): (time, data)}: a year takes a while to read
ASKED: set = set()  # what this run has asked the agent for, once each: "names", "months"
KEEP_YEAR = 60 * 60  # seconds: naming a year's folders takes the agent a while too


def read_year(arguments: dict) -> tuple:
    """(standup_wrapped.py's numbers for the args, a note) for standup_wrapped and standup_year,
    which share one reading; (None, why not) when there are none."""
    args = arguments.get("args") or []
    if not isinstance(args, list):
        return None, "args must be a list of strings."
    args = [a for a in args if a not in ("--json", "--no-open")]
    problem = check_args("wrapped", args)
    if problem:
        return None, problem.replace("standup_report takes for period 'wrapped'", "this tool takes")
    note = ""
    if "--path" in args:  # with no unit or path the script picks one; a path is mapped like the report's
        args, note = scope_args(args)
        if args is None:
            return None, note
    key = (tuple(args), dt.date.today().isoformat())
    held = WRAPPED.get(key)
    if held and time.time() - held[0] < KEEP_YEAR:
        return held[1], note
    ok, out = run(WRAPPED_SCRIPT, [*args, "--json"])
    if not ok:
        return None, out
    try:
        data = json.loads(out)
    except ValueError:
        return None, out.strip()[:2000]
    WRAPPED.clear()
    WRAPPED[key] = (time.time(), data)
    return data, note


def still_missing() -> str:
    """After a save: what the year last read still has no words for."""
    import standup_year
    if not WRAPPED:
        return "The posters and the year's text use it from now on."
    (_, data), = WRAPPED.values()
    saved, book = standup_year.load_names(), data["ledger"]
    folders = [f for f, v in book["folders"].items() if f not in saved["projects"] and sum(len(m["days"]) for m in v["months"].values()) > 2]
    months = [m for m in book["months"] if m not in saved["months"]]
    left = ([f"{len(folders)} folders to name ({', '.join(folders[:12])}{'…' if len(folders) > 12 else ''})"] if folders else []) + ([f"months to write: {', '.join(months)}"] if months else [])
    return f"Still missing: {'; '.join(left)}. Save those too, from what standup_year gave you, then go on with what the user asked for." if left else "Every folder and month has its words: go on with what the user asked for."


def left_out(data: dict) -> str:
    """What the year leaves out because this computer can't open some logs, and the fix to offer."""
    u = data.get("unread")
    return (f" Left out: {u['left_out']} To read them: {u['install']}. Offer that to the user in one line; "
            "run it only if they agree, then call this tool again.") if u else ""


def call_year(arguments: dict) -> tuple:
    """standup_year: saves the names given, or returns the year as text and what still needs a name."""
    wrapped_engine()
    import standup_year
    if arguments.get("save") is not None:
        ok, text = standup_year.save_names(arguments["save"])
        return ok, text + (" " + still_missing() if ok else ""), None, None
    data, note = read_year(arguments)
    if data is None:
        return False, note, None, None
    text = standup_year.for_agent(data["ledger"], data["start"], data["end"]) + left_out(data)
    return True, (note + "\n" + text) if note else text, None, None


def call_wrapped(arguments: dict, ui: bool) -> tuple:
    """standup_wrapped: the year's numbers for the view, or (open, or no view) the
    posters as one page in ~/.claude/standup/wrapped/, opened in the browser here."""
    data, note = read_year(arguments)
    if data is None:
        return False, note, None, None
    asks = data.get("asks") or {}
    if not asks.get("total"):
        return False, (f"No prompts to the user's agents from {data.get('start')} to {data.get('end')}, so there "
                       f"are no posters. Try a longer window (--since)."), None, None
    w = wrapped_engine()
    need = w.standup_year.unnamed(data["ledger"])
    if need == "names" and need not in ASKED:
        ASKED.add(need)  # once: the next call prints the posters as they are
        return False, ("Not printed yet. More than half the posters say what the user worked on, and they would show "
                       "folder names and commit messages. Call standup_year, then call it again with save to give the "
                       "names, the parts and the months it asks for. Then call standup_wrapped again, even if some are "
                       "missing."), None, None
    line = (f"Standup Wrapped, {data['start']} to {data['end']}: {asks['total']:,} prompts in "
            f"{asks.get('conversations', 0):,} conversations, {data.get('commits_total', 0):,} commits, "
            f"{(data.get('tokens') or {}).get('total_human', '0')} tokens.") + left_out(data)
    if need and "months" not in ASKED:
        # Printed all the same: an agent that is refused here may stop, and leave the user with nothing.
        ASKED.add("months")
        line += (" The month posters show commit messages, as most months have no lines yet. Make them better now: "
                 "standup_year with save, three to eight lines a month said plainly from the dated lines it gave you, "
                 "then call this tool once more.")
    if note:
        line = note + "\n" + line
    if ui and not arguments.get("open"):
        return True, (line + " This app may play the posters in the chat; some apps that say so don't. "
                      "Never tell the user they're on screen. If they say they don't see them, call "
                      "standup_wrapped again with the same args and open set to true."), w.view(data), None
    dest = w.write(w.page(data), f"standup-wrapped-{data['start']}-to-{data['end']}.html")
    line += f" The posters are in one page on the user's computer: {dest}."
    if arguments.get("open", True):
        import pathlib
        line += " Opened in the browser." if open_browser(pathlib.Path(dest).as_uri()) else \
            " No browser opened here; give the user that path."
    return True, line, None, None


def call_pictures(arguments: dict) -> tuple:
    """No names: each picture's size in bytes and the cutouts' sizes. Names: those pictures as data URLs."""
    w = wrapped_engine()
    names = arguments.get("names")
    if names is None:
        index = {k: os.path.getsize(p) for k, p in w.picture_files().items()}
        return True, f"{len(index)} pictures to fetch.", {"pictures": index, "sizes": w.cutout_sizes()}, None
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        return False, "names must be a list of picture names.", None, None
    found = {n: url for n in names[:200] for url in [w.picture_url(n)] if url}
    return True, f"{len(found)} of {len(names)} pictures.", {"pictures": found}, None


def units() -> list:
    return sorted(u for u in engine().load_units() if not u.startswith("_"))


def voices() -> list:
    """The built-in voices and the user's own, by file name."""
    names = {"plain"}
    for folder in (os.path.join(HERE, "voices"), os.path.join(engine().CONFIG_DIR, "voices")):
        try:
            names.update(f[:-3] for f in os.listdir(folder) if f.endswith(".md"))
        except OSError:
            pass
    return sorted(names)


def get_prompt(name: str, arguments: dict) -> dict | None:
    if name == "setup":
        text = ("Set up Standup: run the setup check, then ask me the setup questions "
                "(where I post the update, who reads it, my voice, which projects are personal) "
                "and save my answers.")
    elif name == "standup":
        period = (arguments.get("period") or "today").strip().replace("-", " ")
        unit = (arguments.get("unit") or "").strip()
        if not unit and "work" in units():
            unit = "work"
        voice = (arguments.get("voice") or "").strip()
        text = f"Write my standup update for {period}"
        if unit:
            text += f" for the {unit} unit"
        if voice and voice != "plain":
            text += f", in {voice} voice"
        text += "."
    else:
        return None
    return {"description": next(p["title"] for p in PROMPTS if p["name"] == name),
            "messages": [{"role": "user", "content": {"type": "text", "text": text}}]}


def complete(ref: dict, argument: dict) -> list:
    """Suggestions for a prompt argument, best matches first."""
    if ref.get("type") != "ref/prompt" or ref.get("name") != "standup":
        return []
    options = {"period": lambda: PERIODS, "unit": units, "voice": voices}.get(argument.get("name"))
    if options is None:
        return []
    typed = (argument.get("value") or "").lower()
    found = options()
    starts = [o for o in found if o.lower().startswith(typed)]
    return starts + [o for o in found if typed in o.lower() and o not in starts]


def app_html() -> str:
    """The view as one file: app/index.html with its fonts, styles and scripts put in."""
    def read(name: str) -> str:
        with open(os.path.join(APP_DIR, name), encoding="utf-8") as f:
            return f.read()

    faces = []
    for name, weight, extra in APP_FONTS:
        family = "JetBrains Mono" if name.startswith("jetbrains") else "Allo"
        with open(os.path.join(APP_DIR, "fonts", name), "rb") as f:
            data = base64.b64encode(f.read()).decode("ascii")
        faces.append(f"@font-face{{font-family:'{family}';font-style:normal;font-display:block;"
                     f"font-weight:{weight};src:url(data:font/woff2;base64,{data}) format('woff2');{extra}}}")
    slots = {"/*FONTS*/": "\n".join(faces), "/*CSS*/": read("view.css"), "/*GSAP*/": read("gsap.min.js"),
             "/*JS*/": read("voices.js") + "\n" + read("view.js") + "\n" + read("bridge.js")}
    html = read("index.html")
    for slot, text in slots.items():
        html = html.replace(slot, text.replace("</script", "<\\/script"), 1)
    return html


def read_resource(uri: str) -> dict | None:
    if uri == APP_URI:
        html = app_html()
    elif uri == WRAPPED_URI:
        html = wrapped_engine().app_page()
    else:
        return None
    return {"contents": [{"uri": uri, "mimeType": APP_MIME, "text": html}]}


def handle(msg: dict) -> dict | None:
    """One message in, its reply out (None for a notification or a response). Nothing a client
    sends, and no broken config file, may stop the server: every failure becomes an error reply."""
    if "id" not in msg or "method" not in msg:
        return None  # a notification (notifications/initialized), or a response to nothing we asked
    try:
        return _handle(msg)
    except SystemExit as exc:  # the engine stops on a broken config file; say why instead
        return {"jsonrpc": "2.0", "id": msg.get("id"), "error": {"code": -32603, "message": str(exc.code or "Stopped.")}}
    except Exception as exc:
        return {"jsonrpc": "2.0", "id": msg.get("id"), "error": {"code": -32602, "message": f"{type(exc).__name__}: {exc}"}}


def tool_result(params: dict, ui: bool | None = None) -> dict:
    """A tools/call result. Nothing in a tool may stop the server: a failure is the text."""
    try:
        ok, text, view, meta = call_tool(params.get("name"), params.get("arguments") or {}, ui)
    except StillReading:  # not a failure: the agent, or the view, calls again
        ok, view, meta = True, None, {WAIT: True}
        text = ("Still reading: a long history takes a few minutes. Nothing is wrong and nothing is lost. "
                f"Call {params.get('name')} again now with the same arguments, until it answers.")
    except SystemExit as exc:  # a broken config file: the agent reads why
        ok, text, view, meta = False, str(exc.code or "Stopped."), None, None
    except Exception as exc:  # report it to the agent, keep the server up
        ok, text, view, meta = False, f"{type(exc).__name__}: {exc}", None, None
    result = {"content": [{"type": "text", "text": text}], "isError": not ok}
    if view is not None:
        result["structuredContent"] = view
    if meta is not None:
        result["_meta"] = meta
    return result


def _handle(msg: dict) -> dict | None:
    method, mid = msg.get("method"), msg.get("id")
    if method == "initialize":
        CLIENT["ui"] = shows_view(msg.get("params"))
        log_client(msg.get("params"))
        asked = (msg.get("params") or {}).get("protocolVersion")
        result = {"protocolVersion": asked or PROTOCOL,
                  "capabilities": {"tools": {"listChanged": True}, "prompts": {}, "resources": {}, "completions": {},
                                   "extensions": {"io.modelcontextprotocol/ui": {"mimeTypes": [APP_MIME]}}},
                  "serverInfo": {"name": "standup", "title": "Standup", "version": plugin_version()}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        # The pictures tool is the Wrapped view's; a host with no views has no use for it.
        result = {"tools": [t for t in TOOLS if CLIENT["ui"] or t["name"] != PICTURES_TOOL]}
    elif method == "prompts/list":
        result = {"prompts": PROMPTS}
    elif method == "prompts/get":
        params = msg.get("params") or {}
        result = get_prompt(params.get("name"), params.get("arguments") or {})
        if result is None:
            return {"jsonrpc": "2.0", "id": mid,
                    "error": {"code": -32602, "message": f"Unknown prompt: {params.get('name')}"}}
    elif method == "completion/complete":
        params = msg.get("params") or {}
        values = complete(params.get("ref") or {}, params.get("argument") or {})
        result = {"completion": {"values": values[:100], "total": len(values), "hasMore": len(values) > 100}}
    elif method == "resources/list":
        result = {"resources": [{"uri": APP_URI, "name": "report", "title": "Standup report",
                                 "description": "The interactive view for standup_report.",
                                 "mimeType": APP_MIME},
                                {"uri": WRAPPED_URI, "name": "wrapped", "title": "Standup Wrapped",
                                 "description": "The posters for standup_wrapped, played like stories.",
                                 "mimeType": APP_MIME}]}
    elif method == "resources/read":
        result = read_resource((msg.get("params") or {}).get("uri"))
        if result is None:
            return {"jsonrpc": "2.0", "id": mid,
                    "error": {"code": -32002, "message": "Resource not found"}}
    elif method == "tools/call":
        result = tool_result(msg.get("params") or {})
    else:
        return {"jsonrpc": "2.0", "id": mid,
                "error": {"code": -32601, "message": f"Method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


WAIT = "standup/wait"  # in a result's _meta: no answer yet, call again
VIEW_IDLE_SECONDS = 30 * 60


def open_browser(url: str) -> bool:
    """webbrowser.open, with anything a launcher prints kept off stdout, which
    carries this server's messages. False when there is no browser here."""
    import webbrowser
    sys.stdout.flush()
    saved = os.dup(1)
    os.dup2(2, 1)
    try:
        return webbrowser.open(url)
    except Exception:
        return False
    finally:
        os.dup2(saved, 1)
        os.close(saved)


def first_report(arguments: dict, tool: str = "standup_report") -> tuple:
    """(the tool result the view opens on, None) or (None, why not): the report,
    with the update checked like the update call, or Wrapped's year."""
    first = tool_result({"name": tool, "arguments": arguments}, ui=True)
    if (first.get("_meta") or {}).get(WAIT):
        raise StillReading
    if first.get("isError") or "structuredContent" not in first:
        return None, first["content"][0]["text"]
    return first, ""


def page(arguments: dict, first: dict, static: bool = False, wide: bool = False) -> str:
    """app/local.html with the report in it. Static: the view is in the page too, and it
    asks no server for anything, so the file opens from disk or in a sandboxed frame."""
    start = {"input": {k: v for k, v in arguments.items() if k != "update"}, "result": first}
    if static:
        start["static"] = True
    if wide:  # Wrapped: the frame takes the whole window
        start["wide"] = True
    # Each goes inside a <script>: no character in it may close the tag or start markup.
    safe = {ord("<"): "\\u003c", ord(">"): "\\u003e", ord("&"): "\\u0026", 0x2028: "\\u2028", 0x2029: "\\u2029"}
    with open(os.path.join(APP_DIR, "local.html"), encoding="utf-8") as f:
        html = f.read().replace("/*START*/null", json.dumps(start, ensure_ascii=False).translate(safe), 1)
    if static:
        html = html.replace("/*APP*/null", json.dumps(app_html(), ensure_ascii=False).translate(safe), 1)
    return html


def cards(arguments: dict, tool: str = "standup_report") -> tuple:
    """(url, server) for the report cards (or, for standup_wrapped, the posters) on
    127.0.0.1, or (None, why not).

    The cards are served under a random path, so other pages can't reach them, once
    serve() runs. The view's tool calls run here as from an app that shows it."""
    import http.server
    import secrets

    ASKED.update(("names", "months"))  # the user's own browser asks: show the posters as they are
    first, problem = first_report(arguments, tool)
    if first is None:
        return None, problem
    wrapped = tool == "standup_wrapped"
    html = page(arguments, first, wide=wrapped).encode("utf-8")
    app = (wrapped_engine().app_page() if wrapped else app_html()).encode("utf-8")
    token = secrets.token_urlsafe(18)
    busy = threading.Lock()

    class Handler(http.server.BaseHTTPRequestHandler):
        def send(self, code: int, body: bytes = b"", kind: str = "text/plain; charset=utf-8") -> None:
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def route(self) -> str | None:
            prefix = f"/{token}/"
            return self.path[len(prefix):] if self.path.startswith(prefix) else None

        def do_GET(self) -> None:
            self.server.last = time.time()
            path = self.route()
            if path == "":
                self.send(200, html, "text/html; charset=utf-8")
            elif path == "app":
                self.send(200, app, "text/html; charset=utf-8")
            elif path == "ping":
                self.send(204)
            else:
                self.send(404, b"Not found")

        def do_POST(self) -> None:
            self.server.last = time.time()
            if self.route() != "rpc":
                return self.send(404, b"Not found")
            try:
                size = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                size = -1
            if not 0 < size <= 1_000_000:
                return self.send(413 if size > 0 else 400, b"Bad length")
            try:
                params = json.loads(self.rfile.read(size))
            except ValueError:
                return self.send(400, b"Bad JSON")
            if not isinstance(params, dict):
                return self.send(400, b"Bad call")
            with busy:  # one tool call at a time, as over stdio
                result = tool_result(params, ui=True)
            self.send(200, json.dumps(result).encode("utf-8"), "application/json")

        def log_message(self, *args) -> None:
            pass

    # Threads, so a browser's idle spare connection can't hold up the page.
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.timeout = 60
    server.last = time.time()
    return f"http://127.0.0.1:{server.server_address[1]}/{token}/", server


def serve(server) -> None:
    """Answers until VIEW_IDLE_SECONDS pass with no request."""
    try:
        while time.time() - server.last < VIEW_IDLE_SECONDS:
            server.handle_request()
    finally:
        server.server_close()


def detach(server) -> bool:
    """Serves from a child that outlives its parent and holds none of its pipes, so
    neither an agent's shell nor this server waits on it. True in the parent; the child
    never returns. False where there is no fork (Windows)."""
    if not hasattr(os, "fork"):
        return False
    sys.stdout.flush()
    if os.fork() > 0:
        server.server_close()  # the child holds the socket now
        return True
    try:
        global PATIENCE
        PATIENCE = None  # a browser waits
        os.setsid()
        null = os.open(os.devnull, os.O_RDWR)
        for fd in (0, 1, 2):
            os.dup2(null, fd)
        serve(server)
    finally:
        os._exit(0)


def open_cards(arguments: dict) -> tuple:
    """standup_view: (ok, text). The cards open in the browser on this computer."""
    url, server = cards({k: arguments[k] for k in ("period", "args", "update") if k in arguments})
    if url is None:
        return False, server
    if not detach(server):  # no fork: serve from this process while it runs
        threading.Thread(target=serve, args=(server,), daemon=True).start()
    if open_browser(url):
        return True, f"Opened the cards in the user's browser: {url}"
    return True, f"No browser opened on the user's computer. The cards are at {url}"


def view_arguments(argv: list) -> tuple:
    """(the tool's arguments, None) from `[day|week|wrapped] [args] [--updates FILE|-]`,
    or (None, why not). Period 'wrapped' is standup_wrapped's."""
    argv = list(argv)
    arguments = {"period": argv.pop(0) if argv and argv[0] in (*SCRIPTS, "wrapped") else "day"}
    if "--updates" in argv:
        i = argv.index("--updates")
        source = argv[i + 1] if i + 1 < len(argv) else "-"
        del argv[i:i + 2]
        try:
            text = sys.stdin.read() if source == "-" else open(os.path.expanduser(source), encoding="utf-8").read()
            arguments["update"] = json.loads(text)
        except (OSError, ValueError) as exc:
            return None, f"--updates: {exc}"
    arguments["args"] = argv
    return arguments, None


def view(argv: list) -> int:
    """Open the report cards, or Wrapped's posters, in the browser, for agents that
    can't show them.

    standup_mcp.py --view [day|week] [report args] [--updates FILE|-]
    standup_mcp.py --view wrapped [wrapped args]

    --updates is the written update as JSON by voice ({"plain": "..."}), from a file or
    stdin; it is checked like the update call, and the problems printed in place of the view.
    The command returns at once; the cards are served by a child that stops after 30
    minutes unused."""
    arguments, problem = view_arguments(argv)
    if arguments is None:
        print(problem, file=sys.stderr)
        return 2
    tool = "standup_report"
    if arguments["period"] == "wrapped":
        tool = "standup_wrapped"
        arguments = {"args": arguments["args"]}
    url, server = cards(arguments, tool)
    if url is None:
        print(server, file=sys.stderr)
        return 1
    name = "Wrapped" if tool == "standup_wrapped" else "cards"
    if detach(server):
        open_browser(url)
        print(f"Standup {name}: {url}")
        return 0
    open_browser(url)
    print(f"Standup {name}: {url} (Ctrl+C to stop)")
    serve(server)
    return 0


def export(argv: list) -> int:
    """Write the report cards as one static HTML file, for a host that can show a page
    but can't reach this computer (a published artifact, an attachment).

    standup_mcp.py --export FILE [day|week] [report args] [--updates FILE|-]

    The report and update are inside it, with the view, its fonts and scripts. It asks no
    server for anything: other periods and setup become prompts to copy."""
    if not argv or argv[0].startswith("--") or argv[0] in SCRIPTS:
        print("--export needs the file to write first: --export FILE [day|week] [args]", file=sys.stderr)
        return 2
    dest = os.path.abspath(os.path.expanduser(argv[0]))
    arguments, problem = view_arguments(argv[1:])
    if arguments is None or arguments["period"] == "wrapped":
        print(problem or "--export writes the cards; Wrapped's page comes from standup_wrapped.py.", file=sys.stderr)
        return 2
    first, problem = first_report(arguments)
    if first is None:
        print(problem, file=sys.stderr)
        return 1
    with open(dest, "w", encoding="utf-8") as f:
        f.write(page(arguments, first, static=True))
    print(dest)
    return 0


IDLE_SECONDS = 20
RELOADED = "STANDUP_MCP_RELOADED"  # in the environment: what the host said, kept over a reload


def messages():
    """The lines on stdin. While there are none, looks every IDLE_SECONDS for a new version."""
    if sys.platform == "win32":  # select takes only sockets there
        yield from sys.stdin
        return
    held, seen = b"", plugin_version()
    running = seen
    while True:
        if not held and not select.select([0], [], [], IDLE_SECONDS)[0]:
            now = plugin_version()
            # Twice the same, so the app is done copying the files.
            if now not in ("0", running) and now == seen and not any(j[0].poll() is None for j in JOBS.values()):
                reload()
            seen = now
            continue
        more = os.read(0, 65536)
        if not more:
            yield held.decode("utf-8", "replace")
            return
        *lines, held = (held + more).split(b"\n")
        for line in lines:
            yield line.decode("utf-8", "replace")


def reload() -> None:
    """The Claude app updates the plugin's files under a server that is running, and gives the agent
    the new skill with the old tools. So the server starts again in place, on the same pipes."""
    sys.stdout.flush()
    os.environ[RELOADED] = json.dumps(CLIENT)
    os.execv(sys.executable, [sys.executable, os.path.abspath(__file__)])


def send(msg: dict) -> None:
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def main() -> None:
    global PATIENCE
    if sys.argv[1:2] == ["--view"]:
        sys.exit(view(sys.argv[2:]))
    if sys.argv[1:2] == ["--export"]:
        sys.exit(export(sys.argv[2:]))
    PATIENCE = PATIENCE_STDIO
    if RELOADED in os.environ:
        CLIENT.update(json.loads(os.environ.pop(RELOADED)))
        send({"jsonrpc": "2.0", "method": "notifications/tools/list_changed"})
    for line in messages():
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            reply = {"jsonrpc": "2.0", "id": None,
                     "error": {"code": -32700, "message": "Parse error"}}
        else:
            reply = handle(msg) if isinstance(msg, dict) else None
        if reply is not None:
            send(reply)
    for job in JOBS.values():
        job[0].kill()


if __name__ == "__main__":
    main()
