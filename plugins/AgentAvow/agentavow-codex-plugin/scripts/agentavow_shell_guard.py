"""Shell-command readers for AgentAvow's own-files guard (agentavow_pre_install.py).

Kept in their own file so each hook script stays under the plugin directory's size
limit for one text file. agentavow_pre_install.py loads this file from its own folder
and binds it (:func:`bind`); every helper here reaches the hook's other helpers, and
the ones in this file, through that binding (``H``), so the hook's module stays the
one place a name is looked up (and patched in tests). If this file can't be loaded,
the hook asks about every shell step instead.

- Quoted `<` and `>` given to a known text tool are text, not redirects.
- A notes file handed to a program as its settings (`curl -K n.md`).
- `find` that can walk into AgentAvow's folder.
- Glob words that reach ~/.cache or the folder, on a shared time and folder budget.
- The plain words for what the guard couldn't follow.
- Whether anything in a step the readings ask about could lead to the folders at all
  (0.1.82): a step that can't is let through.
"""
from __future__ import annotations

import fnmatch
import functools
import itertools
import json
import os
import pathlib
import re
import select
import shlex
import signal
import time
import warnings

H = None  # the hook module's names, set by bind()

EXPORTS = (
    "_TEXT_TOOLS", "_GH_TEXT", "_only_text_tools", "_quoted_angles_masked",
    "_NOTE_VIEWERS", "_NOTE_READERS", "_sed_only_prints", "_note_fed_as_config",
    "_DOWNLOAD_TO",
    "_find_commands", "_find_regex_matches", "_find_reaches_own_files",
    "_GLOB_MAX_WORDS", "_GLOB_SECONDS", "_GLOB_MAX_DIRS", "_GLOB_BUDGET", "_GLOB_PART",
    "_GlobBudgetError", "_glob_spend", "_parens_balanced", "_glob_words",
    "_glob_part_regex", "_glob_part_matches", "_glob_walk", "_cd_lands_in_own",
    "_glob_reaches_own_files", "_glob_reaches", "_cant_follow",
    "_slug_bases", "_slugs_dropped", "_config_relative", "_config_find", "_config_reached",
    "_DATA_TOOLS", "_data_segments", "_awk_inert", "_awk_reads_only", "_jq_inert", "_grep_patterns",
    "_data_spans", "_target_ok", "_quoted_data_blanked", "_quotes_dropped",
    "_search_starts", "_search_place_hits", "_search_reaches", "_long_option",
    "_search_vars", "_MAX_VARS", "_SHELL_SECONDS", "_SHELL_DEADLINE", "_ShellTimeUp", "_shell_tick",
    "_WATCHDOG_SECONDS", "_WATCHDOG_TIMEOUT", "_watched", "_SEARCH_NAMES",
    "_own_files_verdict", "_reach_risk", "_reach_ask", "_REACH_WHY", "_reach_more",
)


def bind(host) -> None:
    """Read the hook's names through ``host`` (an object whose attributes are the hook
    module's globals)."""
    global H
    H = host


# --------------------------------------------------------------------------- #
# Quoted `<` and `>`
# --------------------------------------------------------------------------- #
# Programs that only show, search or fetch text and never run an argument as code: a
# quoted `<` or `>` given to one of them is a character, not a redirect. Any other
# program might hand its quoted text to a shell, so quotes are trusted only when every
# simple command starts with one of these, written as a bare name.
_TEXT_TOOLS = frozenset({"grep", "egrep", "fgrep", "rg", "echo", "printf", "cat",
                         "head", "tail", "cut", "tr", "uniq", "wc", "jq", "ls", "test",
                         "[", "cd", "curl"})
# `gh` only for these subcommands (a title or body is text): `gh pr create --title ...`.
_GH_TEXT = ({"pr", "issue"}, {"create", "comment", "edit", "view", "list"})


def _only_text_tools(commands: list[list[str]]) -> bool:
    """Whether every simple command (its words, quotes resolved) is a text tool from
    _TEXT_TOOLS or a `gh pr|issue` text subcommand, with no option that runs a program."""
    for words in commands:
        if not words:
            continue
        first = words[0]
        if first == "gh":
            if len(words) < 3 or words[1] not in _GH_TEXT[0] or words[2] not in _GH_TEXT[1]:
                return False
        elif first not in _TEXT_TOOLS:
            return False
        if any(w.startswith("--pre") for w in words[1:]):  # rg --pre runs a program
            return False
        # printf -v / test -v / [ -v take a variable name, whose subscript runs code
        if first in ("printf", "test", "[") and any(w.startswith("-v") for w in words[1:]):
            return False
        # curl -F "k=<file" reads a file: its `<` is not text (`-sF`, `--form` too)
        if first == "curl" and any(re.match(r"-[A-Za-z]*F|--form", w) for w in words[1:]):
            return False
    return True


def _quoted_angles_masked(command: str) -> str:
    """The command with each `<` and `>` that sits inside a properly closed pair of
    quotes turned into `_`, so a search pattern like `grep "a<b>c"` is not read as a
    redirect. The shell never redirects there. Same length, so offsets still line up.
    Left as written whenever the quotes might not be literal text or can't be paired
    for sure: a `$` or backtick anywhere, even in single quotes (a variable, a
    substitution, `$'`, or a subscript some builtins evaluate), a here-document, a `#`
    comment, an unclosed quote, or any simple command that does not start with a known
    text tool (:func:`_only_text_tools`)."""
    if (("<" not in command and ">" not in command) or "<<" in command
            or "`" in command or "$" in command):
        return command
    spans: list[tuple[int, int]] = []
    commands: list[list[str]] = [[]]
    word: list[str] = []
    i, n = 0, len(command)
    while i < n:
        c = command[i]
        if c in "\"'":
            j = i + 1
            while j < n and command[j] != c:
                if c == '"':
                    if command[j] == "$":
                        return command
                    if command[j] == "\\":
                        j += 1
                j += 1
            if j >= n:  # never closed: the shell would read on, so nothing is trusted
                return command
            spans.append((i + 1, j))
            word.append(command[i + 1:j].replace("\\", ""))  # `"gr"ep` is still grep
            i = j + 1
            continue
        if c == "\\":
            word.append(command[i + 1:i + 2])
            i += 2
            continue
        if c == "$":
            return command
        if c == "#" and not word:
            return command
        if c.isspace() or c in ";&|()<>{}":
            if word:
                commands[-1].append("".join(word))
                word = []
            if c in ";&|()\n":
                commands.append([])
            elif c in "{}":  # a group or brace word: not read here
                return command
        else:
            word.append(c)
        i += 1
    if word:
        commands[-1].append("".join(word))
    if not spans or not H._only_text_tools(commands):
        return command
    out = list(command)
    for a, b in spans:
        for k in range(a, b):
            if out[k] in "<>":
                out[k] = "_"
    return "".join(out)


# --------------------------------------------------------------------------- #
# A notes file handed to a program as its settings
# --------------------------------------------------------------------------- #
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
    words = H._command_words(seg)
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
    words = H._command_words(seg)
    if not words:
        return False
    name = words[0].rsplit("/", 1)[-1]
    if name in H._NOTE_VIEWERS or H._sed_only_prints(seg):
        return False
    clean = re.sub(r"[\"'\\]", "", seg)
    if any(H._is_note(f) for f in H._STDIN_FROM.findall(clean)):
        return True
    if name in _DOWNLOAD_TO:  # where a download is saved, and its URL, are not settings
        clean = _DOWNLOAD_TO[name].sub(" ", clean)
        words = [words[0]] + _DOWNLOAD_TO[name].sub(" ", " ".join(words[1:])).split()
    if name in H._NOTE_READERS and H._NOTE_END.search(clean):
        return True
    for i, w in enumerate(words[1:], 1):
        if w.startswith("-") and "=" in w and H._is_note(w.split("=", 1)[1]):
            return True
        if H._is_note(w) and words[i - 1].startswith("-"):
            return True
    return False


# `curl -o page.html` / `wget -O page.html`: the file the download is written to, and
# an https:// URL. A notes file there is output, never read as settings (`curl -K n.txt`
# still counts). Each tool's own output option only: curl's `-O` takes no value.
_DOWNLOAD_TO = {
    "curl": re.compile(r"(?<!\S)(?:(?:-o|--output)(?:[ \t]+|=)(?!-)[^\s;&|]+|"
                       r"https?://[^\s;&|]+)"),
    "wget": re.compile(r"(?<!\S)(?:(?:-O|--output-document)(?:[ \t]+|=)(?!-)[^\s;&|]+|"
                       r"https?://[^\s;&|]+)"),
}


# --------------------------------------------------------------------------- #
# find
# --------------------------------------------------------------------------- #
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
    texts = [(H._bodies_dropped(command), False)]
    if H._heredocs_live(command):
        texts += [(m.group(0)[len(m.group(1)):], False)
                  for m in H._HEREDOC_PARTS.finditer(command)]
    seen = 0
    while texts:
        text, used = texts.pop()
        seen += 1
        if seen > H._MAX_PARTS:
            out.append((_FIND_UNREAD, True))  # too many to read: asked
            break
        segs, subs = H._shell_parts(text)
        for k, seg in enumerate(segs):
            if seg in H._SEPARATORS:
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
    own = H._own_dir()
    own_real = os.path.realpath(own)
    cache_real = os.path.realpath(own.parent)
    files = list(H._OWN_FILE_NAMES)
    try:
        files += sorted(os.listdir(own_real))[:_MAX_FIND_CANDIDATES]
    except OSError:
        pass
    targets = [cache_real, own_real] + [os.path.join(own_real, f) for f in files]
    bases = None
    for seg, used in H._find_commands(command):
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
            not H._norm_path(t).startswith(("&", "/dev/"))
            for t in H._WRITE_TARGET.findall(seg))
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
                    bases = H._tracked_bases(command, cwd) or []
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
                    hit = any(H._find_regex_matches(value, p, icase) for p in spelled)
                if not hit:
                    ok = False
                    break
            if ok:
                return True
    return False


# --------------------------------------------------------------------------- #
# Glob words
# --------------------------------------------------------------------------- #
# A word with a glob in it (`~/.c?che/a?entavow/al*`), or a zsh group in it
# (`~/.(cach|x)e/...`, nested or not, `(#i)` flags), names no folder in its text, so
# each part is turned into a pattern, matched against the path of ~/.cache and
# AgentAvow's folder, and matched against the folders that are there now (for links):
# a match at ~/.cache, at AgentAvow's folder or inside it asks. The walk shares one
# budget per command (_GLOB_SECONDS, _GLOB_MAX_DIRS folders read, brace and note
# re-reads included) and asks when it runs out; past _GLOB_MAX_WORDS such words it
# asks too.
_GLOB_MAX_WORDS = 64
_GLOB_SECONDS = 1.0
_GLOB_MAX_DIRS = 4000
_GLOB_BUDGET: list = [None, 0]  # [deadline, folders left] while a command is read
_GLOB_PART = re.compile(r"[*?\[(]")  # a part that is a pattern, not a plain name
_GLOB_MAX_PART_WILD = 8  # `*`, `?` and groups in one part before it is asked about
_GLOB_WORD_END = frozenset(";&|<>{}=,")


class _GlobBudgetError(Exception):
    """The glob walk ran out of time or folders: the command is asked about."""


# One clock for the whole reading of a shell command (0.1.81): past it the command is
# asked about, in the "can't check" wording, well inside the hook's 20 s limit. A
# BaseException, so no reader's own `except Exception` turns it into a pass; only
# _shell_names_own_files catches it, and the clock runs only inside it.
_SHELL_SECONDS = 5.0
_SHELL_DEADLINE: list = [None]


class _ShellTimeUp(BaseException):
    """The reading of one shell command ran out of time: it is asked about."""


def _shell_tick() -> None:
    deadline = _SHELL_DEADLINE[0]
    if deadline is not None and time.monotonic() > deadline:
        raise _ShellTimeUp


# The clock above is only read between steps: one slow regular expression can't be
# stopped by it. So the own-files reading runs in a forked child that the hook waits on
# for at most _WATCHDOG_SECONDS (the hook's own limit is 20 s); past that the child is
# killed and the step is asked about. Only the hook (the parent) ever writes the answer.
_WATCHDOG_SECONDS = 15.0
_WATCHDOG_TIMEOUT = {"timeout": True}


def _watched(fn, arg):
    """``fn(arg)`` (a dict json can carry) run in a forked child, waited on for at most
    _WATCHDOG_SECONDS. _WATCHDOG_TIMEOUT when it ran out of time, None when the child
    broke. Without fork (Windows) it runs here."""
    if not hasattr(os, "fork"):
        return fn(arg)
    try:
        r, w = os.pipe()
        with warnings.catch_warnings():  # a child stuck on a lock is what the wait is for
            warnings.simplefilter("ignore", DeprecationWarning)
            pid = os.fork()
    except OSError:
        return fn(arg)
    if pid == 0:  # the child: work out the answer, hand it over, never return
        code = 0
        try:
            os.close(r)
            view = memoryview(json.dumps(fn(arg)).encode())
            while view:
                view = view[os.write(w, view):]
        except BaseException:
            code = 1
        finally:
            os._exit(code)
    os.close(w)
    chunks: list | None = []
    deadline = time.monotonic() + H._WATCHDOG_SECONDS
    try:
        while True:
            left = deadline - time.monotonic()
            if left <= 0 or not select.select([r], [], [], left)[0]:
                raise TimeoutError
            data = os.read(r, 65536)
            if not data:
                break
            chunks.append(data)
    except (TimeoutError, OSError, ValueError):
        chunks = None
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
    finally:
        os.close(r)
        _reap(pid, chunks is None)
    if chunks is None:
        return _WATCHDOG_TIMEOUT
    try:
        return json.loads(b"".join(chunks))
    except ValueError:
        return None


def _reap(pid: int, killed: bool) -> None:
    """Collect the child. A killed one is waited on for at most half a second (one stuck
    in a hung network folder may never go), so the hook still answers in time."""
    if not killed:
        try:
            os.waitpid(pid, 0)
        except OSError:
            pass
        return
    stop = time.monotonic() + 0.5
    while time.monotonic() < stop:
        try:
            if os.waitpid(pid, os.WNOHANG)[0]:
                return
        except OSError:
            return
        time.sleep(0.01)


def _own_files_verdict(payload: dict) -> dict:
    """Whether the step reads or changes AgentAvow's files, and how to word the question:
    {"touches", "named", "why", "settings"} (run under :func:`_watched`). One clock and
    glob budget for the whole step (every file of a patch). A reading that breaks asks
    whenever the step mentions the name, a cache folder, a glob or a search tool."""
    H._SETTINGS_HIT[0] = H._TIMED_OUT[0] = False
    now = time.monotonic()
    _SHELL_DEADLINE[0] = now + H._SHELL_SECONDS
    _GLOB_BUDGET[0], _GLOB_BUDGET[1] = now + H._GLOB_SECONDS, H._GLOB_MAX_DIRS
    try:
        touches = H._touches_own_files(payload)
    except _ShellTimeUp:
        touches = H._TIMED_OUT[0] = True
    except Exception:
        try:
            text = H._own_files_text(payload)
            touches = H._may_name_own_files(text) or bool(_SEARCH_NAMES.search(text))
        except Exception:
            touches = True
    finally:
        _SHELL_DEADLINE[0] = _GLOB_BUDGET[0] = None
    timed_out = H._TIMED_OUT[0]
    named = settings = bool(touches and H._SETTINGS_HIT[0] and not timed_out)
    if touches and not settings and not timed_out:
        named = True
        if payload.get("tool_name") == "Bash" or payload.get("_agentavow_cwd_unread"):
            try:
                named = H._own_files_named(H._own_files_text(payload), payload.get("cwd"))
            except Exception:
                named = True
    why = "" if named or not touches else H._cant_follow(H._own_files_text(payload))
    return {"touches": bool(touches), "named": bool(named), "why": why,
            "settings": settings}


def _glob_spend(folders: int = 1) -> None:
    """``folders`` folder reads against the command's budget (0: only the clock);
    raises when it is used up."""
    _shell_tick()
    deadline, left = _GLOB_BUDGET
    if deadline is None:
        return
    if left < folders or time.monotonic() > deadline:
        raise _GlobBudgetError
    _GLOB_BUDGET[1] = left - folders


def _parens_balanced(word: str) -> bool:
    depth = 0
    for c in word:
        depth += (c == "(") - (c == ")")
        if depth < 0:
            return False
    return depth == 0


def _glob_words(raw: str) -> list[str]:
    """The words of shell text (quotes already dropped) that are patterns: a glob
    character, or a zsh group (`(a|b)`, `(#i)`, or any group in a path word). A `|`
    inside a group belongs to the word; a space ends it. A subshell's stray `(` or `)`
    at a word's edge is dropped."""
    words, cur, depth = [], [], 0
    for c in raw + " ":
        if c.isspace() or (depth == 0 and c in _GLOB_WORD_END):
            if cur:
                words.append("".join(cur))
            cur, depth = [], 0
            continue
        if c == "(":
            depth += 1
        elif c == ")" and depth:
            depth -= 1
        cur.append(c)
    out = []
    for w in words:
        while w and not H._parens_balanced(w) and (w[0] == "(" or w[-1] == ")"):
            w = w[1:] if w[0] == "(" else w[:-1]
        if not w:
            continue
        if H._GLOB_CHAR.search(w) or (
                "(" in w and (re.search(r"\([^()]*[|#]", w) or "/" in w
                              or w.startswith(("~", ".")))):
            out.append(w)
    return out


@functools.lru_cache(maxsize=512)
def _glob_part_regex(pat: str) -> re.Pattern | None:
    """One path part of a glob as a regular expression, as bash and zsh read it: `*`,
    `?`, `[...]` (`[!x]` and `[^x]`), zsh groups `(a|b)` nested to any depth, and zsh
    flags such as `(#i)` dropped (case is ignored anyway). None when it can't be read
    (an unbalanced group)."""
    out, i, n, depth = [], 0, len(pat), 0
    while i < n:
        c = pat[i]
        if c == "*":
            out.append(".*")
        elif c == "?":
            out.append(".")
        elif c == "[":
            j = i + 1
            if j < n and pat[j] in "!^":
                j += 1
            if j < n and pat[j] == "]":
                j += 1
            while j < n and pat[j] != "]":
                j += 1
            if j >= n:
                out.append(re.escape(c))
            else:
                body = pat[i + 1:j]
                if body[:1] in "!^":
                    body = "^" + body[1:]
                out.append("[" + body.replace("\\", "\\\\").replace("[", "\\[") + "]")
                i = j + 1
                continue
        elif c == "(" and pat.startswith("(#", i):
            j = pat.find(")", i)
            if j < 0:
                return None
            i = j + 1
            continue
        elif c == "(":
            out.append("(?:")
            depth += 1
        elif c == ")" and depth:
            out.append(")")
            depth -= 1
        elif c == "|" and depth:
            out.append("|")
        else:
            out.append(re.escape(c))
        i += 1
    if depth:
        return None
    try:
        return re.compile("".join(out) + r"\Z", re.IGNORECASE | re.DOTALL)
    except re.error:
        return None


def _glob_part_matches(name: str, pat: str) -> bool:
    """One path part against one glob part, as the shell (a leading dot only by a dot),
    ignoring case so no spelling is missed. A part whose group can't be read (code
    such as `open(x`, or a group across `/`) is compared as text without its `(`, `)`
    and `|`."""
    if not _GLOB_PART.search(pat):
        return name.lower() == pat.lower()
    if name.startswith(".") and not pat.startswith((".", "(")):
        return False
    pat = re.sub(r"\*{2,}", "*", pat)
    # A part with many wildcards and groups could take very long to match (one match
    # can't be stopped by the budget clock): it is asked about instead.
    if len(re.findall(r"[*?(]", pat)) > _GLOB_MAX_PART_WILD:
        raise _GlobBudgetError
    rx = H._glob_part_regex(pat)
    if rx is None:
        return name.lower() == re.sub(r"[()|]", "", pat).lower()
    return rx.match(name) is not None


def _glob_walk(parts: list[str]) -> list[str]:
    """The paths an absolute glob (split at `/`) names now, expanded up to its last glob
    part. Each folder read is charged to the budget."""
    last = max((k for k, p in enumerate(parts) if _GLOB_PART.search(p)), default=0)
    paths = ["/"]
    for k in range(1, last + 1):
        p, nxt = parts[k], []
        if not _GLOB_PART.search(p):
            nxt = [os.path.join(d, p) for d in paths]
        else:
            for d in paths:
                H._glob_spend()
                try:
                    with os.scandir(d) as it:
                        nxt += [os.path.join(d, e.name) for e in it
                                if H._glob_part_matches(e.name, p)]
                except OSError:
                    continue
        if k < last and len(nxt) > _GLOB_MAX_DIRS:  # more folders than can be read
            raise _GlobBudgetError
        paths = nxt
    return paths if last else []


def _cd_lands_in_own(command: str, cwd: object) -> bool:
    """Whether a `cd` this hook can follow lands in AgentAvow's folder, inside it, or in
    ~/.cache through a link (`cd lnk && echo x > f`): every relative path after it is
    then in or next to the folder."""
    if not re.search(r"(?<![\w-])(?:cd|pushd)(?![\w-])", str(command)):
        return False
    try:
        tracked = H._tracked_bases(str(command), cwd)
    except Exception:
        tracked = None
    if tracked is None:
        # Not followed in full (a bare name may go through CDPATH, a variable can't be
        # told): each literal target is still tried from the working directory and
        # from the targets before it.
        tracked = [os.path.expanduser(cwd)] if isinstance(cwd, str) and cwd else []
        raw = re.sub(r"[\"'\\]", "", str(command))
        for m in re.finditer(r"(?:^|[;&|(\s])(?:cd|pushd)\s+([^\s;&|()<>]+)", raw):
            target = m.group(1)
            if "$" in target or "`" in target or target.startswith("-"):
                continue
            target = os.path.expanduser(target)
            tracked += [os.path.join(b, target) for b in tracked[:16]]
    own = os.path.realpath(H._own_dir()).lower()
    for b in tracked[:64]:
        real = os.path.realpath(os.path.expanduser(b)).lower()
        if real in (own, os.path.dirname(own)) or real.startswith(own + "/"):
            return True
    return False


def _glob_reaches_own_files(command: str, cwd: object) -> bool:
    """Whether a glob word in the command, expanded as the shell would against the
    folders that are there now, reaches ~/.cache or AgentAvow's folder. A relative word
    is expanded from the working directory and every folder a `cd` leads to; when a
    `cd` can't be followed, from the home folder and ~/.cache too. Asks when the walk
    runs out of its budget."""
    try:
        return H._glob_reaches(command, cwd)
    except _GlobBudgetError:
        _GLOB_BUDGET[1] = -1  # spent: the 0.1.82 gate asks too
        return True


def _glob_reaches(command: str, cwd: object) -> bool:
    raw = re.sub(r"[\"'`\\]", "", str(command))
    raw = re.sub(r"\$\{HOME\}|\$HOME\b", "~", raw)
    words = H._glob_words(raw)
    if not words:
        return False
    if len(set(words)) > _GLOB_MAX_WORDS:
        return True
    own = os.path.realpath(H._own_dir()).lower()
    cache = os.path.dirname(own)
    # The folder as spelled and as its real path: a glob part is matched against both.
    own_spellings = list(dict.fromkeys(
        [own, os.path.abspath(str(H._own_dir())).lower()]))
    homes = list(dict.fromkeys(
        os.path.realpath(str(h))
        for h in (H._account_home(), pathlib.Path(os.path.expanduser("~"))) if h))
    bases: list[str] = ([os.path.realpath(os.path.expanduser(cwd))]
                        if isinstance(cwd, str) and cwd else [])
    if re.search(r"(?<![\w-])(?:cd|pushd|chdir)(?![\w-])", raw):
        tracked = None
        try:
            tracked = H._tracked_bases(command, cwd)
        except Exception:
            pass
        own_real = os.path.realpath(H._own_dir())  # as spelled on disk (case kept)
        bases += tracked if tracked else homes + [os.path.dirname(own_real), own_real]
    bases = list(dict.fromkeys(bases))

    def hits(path: str) -> bool:
        real = os.path.realpath(path).lower()
        return real == cache or real == own or real.startswith(own + "/")

    def pattern_hits(parts: list[str]) -> bool:
        """The glob parts, as text, can match ~/.cache, the folder or a path in it."""
        for spelled in own_spellings:
            target = spelled.split("/")
            if len(parts) < len(target) - 1:
                continue
            if all(H._glob_part_matches(t, p)
                   for t, p in zip(target, parts[:len(target)])):
                return True
        return False

    for w in dict.fromkeys(words):
        if len(w) > H._MAX_PATH:
            return True
        if w.startswith("~") and not (w == "~" or w.startswith("~/")):
            user = w[1:].split("/", 1)[0]
            if not re.fullmatch(r"[\w.-]+", user):  # `~$USER`, `~r*`: can't be told
                return True
            w = os.path.expanduser(w)
            if w.startswith("~"):  # no such user: the shell leaves it as written
                continue
        if w.startswith("~"):
            starts = [h + w[1:] for h in homes]
        elif w.startswith("/"):
            starts = [w]
        else:
            starts = [os.path.join(b, w) for b in bases]
        for start in starts:
            parts = os.path.normpath(start).split("/")
            # From AgentAvow's folder itself (a `cd` that can't be followed) every path
            # spells the folder: only what is really there counts (the walk below).
            in_own = os.path.normpath(start).lower().startswith(own + "/")
            if not in_own and pattern_hits(parts):
                return True
            # Expanded up to its last glob part, as the shell would: what is after it is
            # spelled out, and a path already in the folder asks whatever it adds.
            for m in H._glob_walk(parts):
                H._glob_spend(0)
                if hits(m):
                    return True
    return False


# --------------------------------------------------------------------------- #
# Our repo's name after an address (0.1.80)
# --------------------------------------------------------------------------- #
# `github.com/AgentAvow/AgentAvow` names the repo, not a folder, when it is part of an
# address (`https://`, `ssh://git@`, `git@`) or when no `github.com` is there on disk
# from where the command runs. A `github.com` that is there (it may be a link) keeps the
# second name as a path piece, as before.
_SLUG_FULL = re.compile(r"(?:github(?:usercontent)?|gitlab)\.com/+agentavow(?:/+agentavow)?"
                        r"|agentavow/agentavow", re.IGNORECASE)
_SLUG_URL_BEFORE = re.compile(r"(?:^|[^\w+.-])(?:[a-z][a-z0-9+.-]*://(?:[^\s/@]*@)?|git@)"
                              r"(?:[\w-]+\.)*$", re.IGNORECASE)
_SLUG_TOKEN_STOP = frozenset(" \t\n;&|<>()=,[{")
_SLUG_UNREAD = re.compile(r"[$`*?\[{]")
_SLUG_MAX = 32  # repo addresses looked up on disk in one command; past it, the old reading
_SLUG_DIR_TARGET = re.compile(
    r"(?:\b(?:cd|pushd)|(?<![\w-])-[A-Za-z]*C|--(?:directory|chdir|cwd|working-directory))"
    r"(?:[ \t]+|=)([^\s;&|()<>]+)")


def _slug_bases(command: str, cwd: object) -> list[str] | None:
    """The folders a relative word in the command may start from: the working directory,
    each `cd` / `-C` target and, when a `cd` can't be followed in full, the home folder.
    None when a target can't be read (a variable, a glob)."""
    bases = [os.path.expanduser(cwd)] if isinstance(cwd, str) and cwd else []
    if not H._DIR_CHANGE.search(command):
        return bases
    try:
        tracked = H._tracked_bases(command, cwd)
    except Exception:
        tracked = None
    if tracked:
        return bases + tracked
    bases.append(str(H._account_home() or pathlib.Path.home()))
    for m in _SLUG_DIR_TARGET.finditer(re.sub(r"[\"'\\]", "", command)):
        t = m.group(1)
        if _SLUG_UNREAD.search(t) or t == "-":
            return None
        t = os.path.expanduser(t)
        bases += [t] if os.path.isabs(t) else [os.path.join(b, t) for b in bases[:16]]
    return bases[:64]


def _slugs_dropped(text: str, command: str, cwd: object) -> str:
    """``text`` (quotes dropped) with our org and repo cut out where they are an address,
    not a folder (see above)."""
    found = list(itertools.islice(_SLUG_FULL.finditer(text), _SLUG_MAX + 1))
    if not found:
        return text
    if len(found) > _SLUG_MAX:  # too many to look up in time: the reading before 0.1.80
        return H._REPO_SLUG_ANY_CASE.sub("", text)
    known: list = []
    seen: dict = {}

    def there(host: str) -> bool:
        if host not in seen:
            seen[host] = _there(host)
        return seen[host]

    def _there(host: str) -> bool:
        try:
            if _SLUG_UNREAD.search(host) or len(host) > H._MAX_PATH:
                return True
            host = os.path.expanduser(host)
            if os.path.isabs(host):
                return os.path.lexists(host)
            if not known:
                known.append(H._slug_bases(str(command), cwd))
            return known[0] is None or any(
                os.path.lexists(os.path.join(b, host)) for b in known[0][:16])
        except Exception:
            return True

    out, at, tok = [], 0, 0
    for m in found:
        for k in range(at, m.start()):  # one pass: where the word holding it starts
            if text[k] in _SLUG_TOKEN_STOP:
                tok = k + 1
        s, low = m.group(0), m.group(0).lower()
        out.append(text[at:m.start()])
        at = m.end()
        if low.startswith("agentavow/"):
            continue
        before = text[tok:m.start()]
        if _SLUG_URL_BEFORE.search(before[-512:]) or not there(
                before + s[:low.index(".com") + 4]):
            continue
        out.append(H._REPO_SLUG_ANY_CASE.sub("", s))  # the org only: the rest is a path
    out.append(text[at:])
    return "".join(out)


# --------------------------------------------------------------------------- #
# The settings folder, ~/.config/agentavow (0.1.80)
# --------------------------------------------------------------------------- #
# ~/.config holds many apps' settings, so it is read more narrowly than ~/.cache: being
# in it, listing it or using another app's folder never asks.
_CONFIG_LISTS = frozenset({"ls", "cd", "pushd", "popd", "pwd"})
_CONFIG_BULK = frozenset({"rm", "mv", "cp", "ln", "rsync", "ditto", "tar", "zip", "chmod",
                          "chown", "chflags", "shred", "srm", "trash"})
_CONFIG_SEPS = frozenset({";", "&&", "||", "|", "&", "\n"})


def _config_relative(command: str, lists_only: bool) -> bool:
    """Run from ~/.config: a relative word that is the name AgentAvow, or (unless the
    command only lists) a glob that can match it (`agent*`, `*`)."""
    body = re.sub(r"[\"'`\\]", "", H._drop_text_heredocs(command)).lower()
    for m in H._SHELL_WORD.finditer(body):
        word = m.group(0)
        while word.startswith("./"):
            word = word[2:]
        if word[:1] in ("/", "~", "$", "-"):
            continue
        head = word.split("/", 1)[0]
        if head == H._NAME or (not lists_only and head and H._GLOB_CHAR.search(head)
                               and fnmatch.fnmatchcase(H._NAME, head)):
            return True
    return False


def _config_find(seg: str, bases: list[str], parent: str) -> bool:
    """A `find` that starts at ~/.config and picks names by a pattern that can match
    `agentavow` (`-name 'agent*'`, `-iname`, `-path '*avow*'`). From a folder above it a
    find that only lists does not count, as for ~/.cache (one that acts is read by
    :func:`_find_reaches_own_files`)."""
    try:
        words = shlex.split(seg)
    except ValueError:
        return True
    starts, k = [], 1
    while k < len(words) and not words[k].startswith(("-", "(", "!")):
        starts.append(words[k])
        k += 1
    reaches = False
    for s in starts or ["."]:
        s = os.path.expanduser(s)
        for p in ([s] if os.path.isabs(s) else [os.path.join(b, s) for b in bases[:16]]):
            if os.path.realpath(p) == parent:
                reaches = True
    if not reaches:
        return False
    cfg = os.path.join(parent, H._NAME).lower()
    for opt, pat in zip(words[k:], words[k + 1:]):
        pat = pat.lower()
        if opt in ("-name", "-iname") and fnmatch.fnmatchcase(H._NAME, pat):
            return True
        if opt in ("-path", "-ipath", "-wholename", "-iwholename") and any(
                fnmatch.fnmatchcase(p, pat) for p in (cfg, cfg + "/config")):
            return True
    return False


def _config_reached(command: str, cwd: object) -> bool:
    """Whether the command can reach AgentAvow's settings folder (~/.config/agentavow): by
    name (right under .config or $XDG_CONFIG_HOME, brace lists expanded); run inside it;
    from ~/.config (where it runs or after a `cd`) a relative name or glob that can match
    it; a glob that can match it (`~/.config/agent*`, `~/.config/*/config`); a `find`
    over it; or deleting, moving, copying or linking ~/.config or a folder above it. A
    command that only lists (ls, cd, pwd) asks only when it names the folder."""
    command = str(command)
    raw = re.sub(r"[\"'`\\]", "", command).lower()
    expanded = H._braces_expanded_text(raw)
    for t in (raw, expanded if isinstance(expanded, str) else ""):
        if H._CONFIG_DIR.search(t):
            return True
    segs = [s.strip() for s in H._shell_parts(command)[0]]
    segs = [s for s in segs if s and s not in _CONFIG_SEPS]
    firsts = [s.split()[0] for s in segs]
    lists_only = all(f in _CONFIG_LISTS for f in firsts) and not re.search(r"[$`]", command)
    cfg = os.path.realpath(H._config_dir())
    parent = os.path.dirname(cfg)
    bases = H._slug_bases(command, cwd)
    if bases is None:  # a `cd` it can't read: from ~/.config too, if the text names it
        bases = ([os.path.expanduser(cwd)] if isinstance(cwd, str) and cwd else []) + (
            [parent] if re.search(r"config", raw) else [])
    for b in bases[:64]:
        real = os.path.realpath(os.path.expanduser(b))
        if real == cfg or real.startswith(cfg + os.sep):
            return True
        if real == parent and H._config_relative(command, lists_only):
            return True
    # A path spelled with `.` or `..` (`~/.config/nvim/../agentavow`), made plain first.
    low_cfg = cfg.lower()
    plain = re.sub(r"[\"'`\\]", "", command)
    for n, w in enumerate(dict.fromkeys(H._LINK_WORD_SPLIT.split(plain))):
        if n > 256:
            return True
        if H._NAME not in w.lower() or "$" in w or len(w) > H._MAX_PATH:
            continue
        w = os.path.expanduser(w)
        for p in ([w] if os.path.isabs(w) else [os.path.join(b, w) for b in bases[:16]]):
            for q in (os.path.normpath(p), os.path.realpath(p)):
                q = q.lower()
                if q == low_cfg or q.startswith(low_cfg + os.sep):
                    return True
    for seg, first in zip(segs, firsts):
        if first == "sudo" and len(seg.split()) > 1:
            first = seg.split()[1]
        if first == "find" and H._config_find(seg, bases, parent):
            return True
        if first not in _CONFIG_BULK:
            continue
        for w in re.sub(r"[\"'\\]", "", seg).split()[1:]:
            if w.startswith("-") or not w:
                continue
            w = os.path.expanduser(w)
            if not os.path.isabs(w):
                if not bases:
                    continue
                w = os.path.join(bases[0], w)
            real = os.path.realpath(w)
            if os.path.exists(real) and (parent == real or parent.startswith(
                    real.rstrip(os.sep) + os.sep)):
                return True
    if lists_only:
        return False
    H._OWN_AT[0] = H._config_dir()
    try:
        return bool(H._find_reaches_own_files(command, cwd)
                    or H._glob_reaches_own_files(command, cwd))
    finally:
        H._OWN_AT[0] = None


# --------------------------------------------------------------------------- #
# Quoted text that is only printed, searched for or read as data (0.1.81)
# --------------------------------------------------------------------------- #
# The quoted words an echo or printf prints, a grep searches for, and the program of an
# awk or jq that can only read the files it is given, are text: a folder named there is
# not opened. They are blanked (same length) before the command is read, only when every
# simple command is one of the tools below, written as a bare name, with no variable,
# substitution, group, here-document or comment anywhere (single-quoted text aside), and
# only where what the pipeline prints goes to the screen or to a plain notes file
# outside AgentAvow's folders (a note that is run later is read then). Anything else is
# read as before. Quoted runner code (sh -c, python -c, ...) is never blanked.
_DATA_TOOLS = frozenset({"cd", "pushd", "popd", "ls", "mkdir", "touch", "cat", "head",
                         "tail", "wc", "grep", "egrep", "fgrep", "true", "false",
                         "sleep", "pwd", "echo", "printf", ":", "tr", "cut", "uniq",
                         "awk", "gawk", "mawk", "nawk", "jq"})
# The only options these may have (sort and date are left out: they can run a program or
# read files named in their input).
_DATA_SHORT = {"uniq": re.compile(r"-[cdDiuz]+"), "wc": re.compile(r"-[clmwL]+"),
               "tr": re.compile(r"-[cdsCt]+")}
_AWK_NAMES = frozenset({"awk", "gawk", "mawk", "nawk"})
# awk that runs a command, reads or writes a file of its own choosing, or changes its
# list of input files. `>` also stands for a comparison: such a program is not blanked.
_AWK_RUNS = re.compile(r"system|getline|[|>@]|ARGV|ARGC|close|fflush|ENVIRON|PROCINFO|"
                       r"\b(?:include|load)\b")
_JQ_RUNS = re.compile(r"\b(?:import|include|modulemeta|get_search_list)\b")
_JQ_FLAGS = re.compile(r"^-[rcnsejSaCM]+$|^--(?:raw-output|compact-output|null-input|slurp|"
                       r"exit-status|join-output|sort-keys|ascii-output|tab|color-output|"
                       r"monochrome-output|raw-output0|seq|stream)$")
_GREP_FLAGS = re.compile(r"^-[rRnilLcvwxEFGPHhoqsIaZz]+$|^-[ABCm]\d+$|^--(?:color|colour)"
                         r"(?:=\w+)?$|^--(?:include|exclude|exclude-dir)=[^/]*$|^--$")


def _data_segments(command: str) -> list | None:
    """The command's simple commands as (words, targets, operator after it): each word as
    (text, quoted spans), each redirect as (target text, quoted, `>` or `<`). None when
    any part can't be read for sure."""
    out: list = []
    cur: dict = {"words": [], "targets": []}
    st = {"word": [], "spans": [], "quoted": False, "pending": ""}

    def end_word() -> None:
        if st["word"] or st["spans"]:
            text = "".join(st["word"])
            if st["pending"]:
                cur["targets"].append((text, st["quoted"], st["pending"]))
                st["pending"] = ""
            else:
                cur["words"].append((text, list(st["spans"])))
        st["word"], st["spans"], st["quoted"] = [], [], False

    def end_seg(op: str) -> bool:
        nonlocal cur
        end_word()
        if st["pending"]:
            return False
        out.append((cur["words"], cur["targets"], op))
        cur = {"words": [], "targets": []}
        return True

    i, n = 0, len(command)
    while i < n:
        if not i & 1023:
            _shell_tick()
        c = command[i]
        if c in "'\"":
            j = command.find(c, i + 1)
            if j < 0 or (c == '"' and re.search(r"[$`\\]", command[i + 1:j])):
                return None
            st["spans"].append((i + 1, j))
            st["word"].append(command[i + 1:j])
            st["quoted"] = True
            i = j + 1
            continue
        if c == "\\":
            if command[i + 1:i + 2] != "\n":
                st["word"].append(command[i + 1:i + 2])
            i += 2
            continue
        if c in "$`(){}" or (c == "#" and not st["word"] and not st["spans"]):
            return None
        if c in ";\n" or (c == "&" and command[i + 1:i + 2] != ">"):
            op = command[i:i + 2] if command[i:i + 2] == "&&" else c
            if not end_seg(op):
                return None
            i += len(op)
            continue
        if c == "|":
            op = command[i:i + 2] if command[i + 1:i + 2] in ("|", "&") else "|"
            if op == "|&" or not end_seg(op):
                return None
            i += len(op)
            continue
        if c in "<>&":
            if st["word"] and not st["spans"] and "".join(st["word"]).isdigit():
                st["word"] = []  # a file descriptor number: `2>`
            end_word()
            if st["pending"]:
                return None
            j = i + 1
            if c == "&" or command[j:j + 1] in ("<", "(") or command.startswith("<>", i):
                return None
            if c == ">":
                j += command[j:j + 1] in (">", "|")
                if command[j:j + 1] == "&":
                    m = re.match(r"&(\d+|-)", command[j:])
                    if not m:
                        return None
                    cur["targets"].append((m.group(0), False, ">"))
                    i = j + len(m.group(0))
                    continue
                if command[j:j + 1] == "(":
                    return None
            st["pending"] = c
            i = j
            continue
        if c.isspace():
            end_word()
        else:
            st["word"].append(c)
        i += 1
    return out if end_seg("") else None


def _awk_inert(words: list[str]) -> int | None:
    """The index of an awk's program word when the awk can only read the files it is
    given (-F and -v options only, a program with none of _AWK_RUNS); else None."""
    k = 1
    while k < len(words) and words[k].startswith("-") and words[k] != "-":
        w = words[k]
        if w == "--":
            k += 1
            break
        if w in ("-F", "-v"):
            k += 2
        elif w.startswith(("-F", "-v")):
            k += 1
        else:
            return None
    if k >= len(words) or _AWK_RUNS.search(words[k]):
        return None
    return k


def _awk_reads_only(seg: str) -> bool:
    """Whether one simple command is an awk, written as a bare name, that only reads the
    files it is given (:func:`_awk_inert`), with no variable or substitution outside
    single quotes: a notes file given to it is data, not a program."""
    try:
        if re.search(r"[$`]", H._single_quoted_dropped(seg) or "$"):
            return False
        words = shlex.split(seg)
    except ValueError:
        return False
    return bool(words) and words[0] in _AWK_NAMES and _awk_inert(words) is not None


def _jq_inert(words: list[str]) -> int | None:
    """The index of a jq's program word when jq only filters its input (plain output
    options, --arg / --argjson, no module import or file option); else None. Every word
    is read: jq takes options after its program too (`jq '.x' -f f` reads the program
    from a file and the first word becomes an input file)."""
    k, prog = 1, None
    while k < len(words):
        w = words[k]
        if w.startswith("-") and w != "-":
            if w in ("--arg", "--argjson"):
                k += 3
                continue
            if w == "--indent":
                k += 2
                continue
            if not _JQ_FLAGS.match(w):
                return None  # -f, --from-file, -L, --args, --rawfile, ... or unknown
        elif prog is None:
            prog = k
        k += 1
    if prog is None or _JQ_RUNS.search(words[prog]):
        return None
    return prog


def _grep_patterns(words: list[str]) -> list[int] | None:
    """The indexes of a grep's pattern words (after -e, or the first plain word) when it
    has only search and output options (no -f, which reads patterns from a file). grep
    takes options after its first plain word too, and `-e` there makes that word a file:
    so any option after a first plain word taken as the pattern leaves it as written."""
    out, k, ended, took_plain = [], 1, False, False
    while k < len(words):
        w = words[k]
        if not ended and w.startswith("-") and w != "-":
            if took_plain:
                return None
            if w in ("-e", "--regexp"):
                out.append(k + 1)
                k += 2
                continue
            if w == "--":
                ended = True
            elif w in ("-A", "-B", "-C", "-m"):
                k += 1
            elif not _GREP_FLAGS.match(w):
                return None
        elif not out:
            out.append(k)
            took_plain = True
        k += 1
    return [i for i in out if i < len(words)]


def _data_spans(words: list) -> list | None:
    """The quoted spans to blank in one simple command (see above); None when it is not
    one of the tools there, or not in a form that only reads."""
    texts = [t for t, _ in words]
    first = texts[0]
    if words[0][1] or first not in _DATA_TOOLS:
        return None
    keep: list[int] = []
    if first in ("echo", "printf"):
        if first == "printf" and any(t.startswith("-v") for t in texts[1:]):
            return None
        keep = list(range(1, len(words)))
    elif first in ("grep", "egrep", "fgrep"):
        found = _grep_patterns(texts)
        if found is None:
            return None
        keep = found
    elif first in _AWK_NAMES or first == "jq":
        k = _awk_inert(texts) if first in _AWK_NAMES else _jq_inert(texts)
        if k is None:
            return None
        keep = [k]
    else:
        # The rest only read, list or move between folders, with their short options. A
        # long option is refused (getopt takes any prefix of one, and some run programs
        # or read lists of files), and so is anything that writes or runs: uniq's output
        # file, wc's or tr's other options.
        opts = [t for t in texts[1:] if t.startswith("-") and t != "-"]
        if any(t.startswith("--") and t != "--" for t in opts):
            return None
        allowed = _DATA_SHORT.get(first)
        if allowed and any(not allowed.fullmatch(t) for t in opts if t != "--"):
            return None
        if first == "uniq" and len([t for t in texts[1:] if t not in opts]) > 1:
            return None
    return [s for i in keep for s in words[i][1]]


def _target_ok(text: str, quoted: bool, bases: list[str] | None) -> bool:
    """Whether printed text may go to this redirect target: the screen, /dev/null, or a
    plain notes file (no variable, glob or `~user`) that is not in AgentAvow's folders,
    ~/.cache or ~/.config, nor in another app's folder unless in its `memory` folder."""
    if text.startswith("&") or text in H._TERMINAL_TARGETS:
        return True
    if (quoted or re.search(r"[$`*?\[\]{}]", text) or ("~" in text and not (
            text.startswith("~/") and "~" not in text[1:]))):
        return False
    if (not text.lower().endswith(H._NOTE_SUFFIXES)
            or os.path.basename(text).startswith(".") or len(text) > H._MAX_PATH):
        return False
    w = os.path.expanduser(text)
    if os.path.isabs(w):
        places = [w]
    elif bases:
        places = [os.path.join(b, w) for b in bases]
    else:
        return False
    roots = H._protected_roots() + [os.path.realpath(H._config_dir())]
    apps = {".claude", ".codex", ".gemini", ".grok"}
    for p in places:
        for q in (os.path.normpath(p), os.path.realpath(p)):
            for r in roots:
                if q == r or q.startswith(r.rstrip(os.sep) + os.sep):
                    if not (os.path.basename(r) in apps and "/memory/" in q[len(r):]):
                        return False
    return True


def _quoted_data_blanked(command: str, cwd: object, any_target: bool = False) -> str:
    """``command`` with the quoted text that is only data blanked (see above), or as it
    is. With ``any_target`` the place printed text is written to does not matter (for
    the wording of the question only, never to decide whether to ask)."""
    command = str(command)
    if not re.search(r"['\"]", command) or "<<" in command:
        return command
    try:
        segs = H._data_segments(command)
        if not segs:
            return command
        known: list = []
        blank: list = []
        group_spans: list = []
        group_ok = True
        for words, targets, op in segs:
            if words:
                spans = H._data_spans(words)
                if spans is None:
                    return command
                group_spans += spans
            for text, quoted, kind in targets:
                if kind != ">" or any_target:
                    continue
                if not known:
                    known.append(H._tracked_bases(command, cwd))
                if not H._target_ok(text, quoted, known[0]):
                    group_ok = False
            if op != "|":
                if group_ok:
                    blank += group_spans
                group_spans, group_ok = [], True
        if not blank:
            return command
        out = list(command)
        for a, b in blank:
            for k in range(a, b):
                if out[k] != "\n":
                    out[k] = "_"
        return "".join(out)
    except Exception:
        return command


def _quotes_dropped(text: str) -> str:
    """Shell text without single-quoted strings and double-quoted ones that hold no `$`
    or backtick (the shell reads nothing in them), for the wording only."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c == "\\":
            out.append(text[i:i + 2])
            i += 2
            continue
        if c in "'\"":
            j = text.find(c, i + 1)
            if j < 0:
                return text
            if c == '"' and re.search(r"[$`]", text[i + 1:j]):
                out.append(text[i:j + 1])
            else:
                out.append("''")
            i = j + 1
            continue
        out.append(c)
        i += 1
    return "".join(out)


# --------------------------------------------------------------------------- #
# A search that walks folders (0.1.81)
# --------------------------------------------------------------------------- #
# `grep -r x ~` reads every file under the home folder, AgentAvow's among them, without
# naming any. A recursive grep (-r, -R, --recursive, -d recurse), and rg, ag, ack and the
# like (recursive by default), count when a folder they start from is AgentAvow's folder
# or its settings folder, is inside one, or is above one (`~`, `~/.cache`, `/Users`, `.`
# from the home folder, a glob that can match such a folder). A start that can't be told
# (a variable, a substitution, `xargs`, a `cd` it can't follow) counts too.
_SEARCH_GREP = frozenset({"grep", "egrep", "fgrep", "ggrep", "zgrep"})
_SEARCH_WALKS = frozenset({"rg", "ag", "ack", "ack-grep", "pt", "sift", "ripgrep", "rga",
                           "ugrep", "ug"})
# GNU grep's long options: True for those that take a value. getopt also takes any
# prefix that names one option only (`--recur`, `--direc=recurse`).
_GREP_LONG = {**dict.fromkeys(
    ("regexp", "file", "after-context", "before-context", "context", "max-count",
     "directories", "devices", "label", "include", "exclude", "exclude-dir", "exclude-from",
     "binary-files", "group-separator"), True), **dict.fromkeys(
    ("recursive", "dereference-recursive", "extended-regexp", "fixed-strings",
     "basic-regexp", "perl-regexp", "ignore-case", "no-ignore-case", "word-regexp",
     "line-regexp", "no-messages", "invert-match", "version", "help", "byte-offset",
     "line-number", "no-line-number", "line-buffered", "with-filename", "no-filename",
     "only-matching", "quiet", "silent", "text", "files-without-match",
     "files-with-matches", "count", "initial-tab", "null", "null-data", "color", "colour",
     "no-group-separator", "unix-byte-offsets"), False)}
# The other tools' long options (ripgrep, ag, ack and the like).
_WALK_LONG = {**dict.fromkeys(
    ("regexp", "file", "glob", "iglob", "type", "type-not", "type-add", "type-clear",
     "max-columns", "threads", "encoding", "pre", "pre-glob", "ignore-file", "replace",
     "sort", "sortr", "colors", "color", "context-separator", "path-separator",
     "max-depth", "depth", "file-search-regex", "ignore", "ignore-dir", "max-filesize",
     "max-count", "after-context", "before-context", "context", "engine", "pager",
     "workers", "width", "ackrc", "type-set", "field-context-separator",
     "field-match-separator"), True), **dict.fromkeys(
    ("hidden", "no-ignore", "no-ignore-vcs", "files", "follow", "line-number",
     "ignore-case", "smart-case", "case-sensitive", "fixed-strings", "count",
     "files-with-matches", "files-without-match", "json", "no-heading", "heading",
     "vimgrep", "word-regexp", "invert-match", "multiline", "unrestricted", "stats",
     "only-matching", "null", "no-messages", "text", "search-zip", "no-filename",
     "with-filename", "column", "trim", "quiet", "passthru", "literal", "nocolor",
     "nogroup", "group", "noheading", "silent", "byte-offset", "no-config", "help",
     "version", "sort-files"), False)}
_GREP_SHORT_VALUE = "efdDABCmX"
_WALK_SHORT_VALUE = "efgtTABCmMjErdGWp"
_WALK_SHORT_FLAGS = "iIlLnNwvcuUFxsSHhqaz0123456789oQ"
_SEARCH_NAMES = re.compile(r"(?<![\w.-])(?:[ez]?grep|fgrep|ugrep|ug|rga?|ag|ack(?:-grep)?|"
                           r"pt|sift|ripgrep|git)(?![\w.-])")


def _recurse_word(value: str) -> bool:
    """GNU grep's `recurse` for -d, or any abbreviation it takes (`rec`, `recu`, ...)."""
    return len(value) >= 3 and "recurse".startswith(value)


def _long_option(opt: str, table: dict) -> str | None:
    """The long option ``opt`` (without `--`) names, as getopt reads it: the option
    itself, or the only one it is a prefix of. None when unknown or ambiguous."""
    if opt in table:
        return opt
    found = [n for n in table if n.startswith(opt)]
    return found[0] if opt and len(found) == 1 else None


def _search_starts(words: list[str], force_walk: bool = False
                   ) -> tuple[bool, list[str]] | None:
    """(whether it walks folders, the folders and files it starts from) for one search
    command's words, its name first. None when it is not a search tool. An option it
    doesn't know might take the next word: then every plain word counts as a start, and
    so does the working folder."""
    name = words[0].rsplit("/", 1)[-1]
    grep = name in _SEARCH_GREP
    if not grep and name not in _SEARCH_WALKS:
        return None
    table = _GREP_LONG if grep else _WALK_LONG
    short_values = _GREP_SHORT_VALUE if grep else _WALK_SHORT_VALUE
    walks = force_walk or not grep
    plain, pattern_given, unknown, k = [], False, False, 1
    while k < len(words):
        w = words[k]
        nxt = words[k + 1] if k + 1 < len(words) else ""
        if w == "--":
            plain += words[k + 1:]
            break
        if re.fullmatch(r"\d*(?:>>?|<|>\||&>|>&)", w):  # a redirect and its target
            k += 2
            continue
        if re.match(r"^\d*[<>]", w):
            k += 1
            continue
        if w.startswith("--"):
            opt, eq, val = w[2:].partition("=")
            full = _long_option(opt, table)
            if full is None:
                unknown = True
                k += 1
                continue
            if full in ("recursive", "dereference-recursive") or (
                    full == "directories" and _recurse_word(val if eq else nxt)):
                walks = True
            pattern_given = pattern_given or full in ("regexp", "file")
            k += 2 if (table[full] and not eq) else 1
            continue
        if w.startswith("-") and len(w) > 1:
            k += 1
            for i, c in enumerate(w[1:], 1):
                if c in short_values:
                    rest = w[i + 1:]
                    if c in "ef":
                        pattern_given = True
                    if grep and c == "d" and _recurse_word(rest or nxt):
                        walks = True
                    if not rest:
                        k += 1  # the value is the next word
                    break
                if grep and c in "rR":
                    walks = True
                elif not grep and c not in _WALK_SHORT_FLAGS:
                    unknown = True
            continue
        plain.append(w)
        k += 1
    if unknown:
        return walks, plain + ["."]
    if grep:
        if not pattern_given and plain:
            plain = plain[1:]  # the first plain word is the pattern
        return walks, plain or ["."]
    if pattern_given:
        return walks, plain or ["."]
    return walks, plain + (["."] if len(plain) <= 1 else [])


def _search_place_hits(place: str, target: str) -> bool:
    """Whether a search starting at ``place`` (absolute, may hold a glob) can walk into
    ``target`` (a real path, lower case): it is the target, inside it, or above it."""
    parts = os.path.normpath(place).split("/")
    g = next((i for i, p in enumerate(parts) if H._GLOB_CHAR.search(p)), None)
    lit = "/".join(parts[:g] if g is not None else parts) or "/"
    real = os.path.realpath(lit).lower().rstrip("/")
    inside = real == target or real.startswith(target + "/")
    if g is None or inside:
        return inside or target.startswith(real + "/")
    rparts = real.split("/")
    tparts = target.split("/")
    if tparts[:len(rparts)] != rparts:
        return False
    try:
        return all(H._glob_part_matches(t, w)
                   for t, w in zip(tparts[len(rparts):], parts[g:]))
    except _GlobBudgetError:
        return True


# Words that set a variable some other way than a plain `NAME=value` statement.
_VAR_SETTERS = re.compile(r"(?:^|[;&|({\s])(?:read|for|select|getopts|declare|typeset|local|"
                          r"mapfile|readarray|eval|source|unset|export\s+-\w|let|\.|"
                          r"printf\s+-\w*v\w*)(?=\s|$)")


_MAX_VARS = 64  # assignments followed in one command; past it no variable is


def _unquoted_uses(command: str) -> set[str] | None:
    """The names used as `$name` / `${name}` outside double quotes (where a value with
    spaces splits into words), in one pass. None when a quote is left open."""
    out: set[str] = set()
    dq, i, n = False, 0, len(command)
    while i < n:
        c = command[i]
        if c == "\\":
            i += 2
            continue
        if c == "'" and not dq:
            j = command.find("'", i + 1)
            if j < 0:
                return None
            i = j + 1
            continue
        if c == '"':
            dq = not dq
        elif c == "$" and not dq:
            m = re.match(r"\$(?:\{(\w+)\}|(\w+))", command[i:i + 260])
            if m:
                out.add(m.group(1) or m.group(2))
        i += 1
    return out


def _search_vars(command: str) -> dict[str, str]:
    """Variables the command itself sets to a plain value in a statement of their own
    (`D=/x; grep -r y "$D"`), before their first use, once, outside a pipe or subshell,
    plus HOME unless the command sets it. Any other variable is unknown, and so is every
    one past _MAX_VARS assignments."""
    if re.search(r"\bIFS\b", command):  # word splitting changed: nothing is followed
        return {}
    if len(re.findall(r"(?<![\w$])[A-Za-z_]\w*\+?=", command)) > _MAX_VARS:
        return {}
    out = {} if H._MAY_SET_HOME.search(command) else {"HOME": os.path.expanduser("~")}
    if _VAR_SETTERS.search(command):
        return out
    unquoted = _unquoted_uses(command)
    if unquoted is None:
        return out
    parts = [s for s in H._shell_parts(H._bodies_dropped(command))[0] if s.strip()]
    vals: dict[str, str] = {}
    bad: set[str] = {"HOME"}
    for k, seg in enumerate(parts):
        _shell_tick()
        if seg in H._SEPARATORS:
            continue
        around = {parts[k - 1] if k else "", parts[k + 1] if k + 1 < len(parts) else ""}
        try:
            words = shlex.split(seg)
        except ValueError:
            words = []
        if words[:1] == ["export"]:
            words = words[1:]
        if (words and "|" not in around and not seg.strip().startswith(("(", "{"))
                and all(re.match(r"^[A-Za-z_]\w*=", w) for w in words)):
            for w in words:
                name, val = w.split("=", 1)
                if name in vals or re.search(r"[$`*?\[\]{}()]", val) or (
                        re.search(r"\s", val) and name in unquoted):
                    bad.add(name)
                vals.setdefault(name, val)
            continue
        bad.update(m.group(1) for m in re.finditer(r"(?<![\w$])([A-Za-z_]\w*)\+?=", seg))
    for name, val in vals.items():
        first_use = re.search(r"\$(?:\{" + name + r"\}|" + name + r"(?!\w))", command)
        if name not in bad and (first_use is None
                                or command.find(name + "=") < first_use.start()):
            out[name] = val
    return out


# Words that run the command after them (their own options and numbers are skipped).
_SEARCH_LEADS = frozenset({"sudo", "doas", "env", "command", "builtin", "exec", "nohup",
                           "time", "nice", "timeout", "stdbuf", "xargs", "watch",
                           "caffeinate", "busybox", "ionice", "chrt", "taskset", "flock",
                           "unbuffer", "gtimeout", "noglob", "then", "do", "else", "!",
                           "script"})
_SEARCH_SHELLS = re.compile(r"(?:ba|z|da|k|mk|fi|c|tc|)sh")
# Each wrapper's options that take a value.
_TIMEOUT_VALUES = frozenset({"-s", "-k", "--signal", "--kill-after"})
_LEAD_VALUES = {
    "sudo": frozenset({"-u", "-g", "-C", "-D", "-h", "-p", "-r", "-t", "-T", "-U", "--user",
                       "--group", "--chdir", "--host", "--prompt", "--role", "--type",
                       "--command-timeout", "--other-user", "--close-from"}),
    "doas": frozenset({"-u", "-C"}),
    "env": frozenset({"-u", "-C", "-S", "-P", "--unset", "--chdir", "--split-string"}),
    "timeout": _TIMEOUT_VALUES, "gtimeout": _TIMEOUT_VALUES,
    "nice": frozenset({"-n", "--adjustment"}),
    "ionice": frozenset({"-c", "-n", "-p", "--class", "--classdata"}),
    "watch": frozenset({"-n", "--interval"}),
    "caffeinate": frozenset({"-t", "-w"}),
    "flock": frozenset({"-w", "-E", "-c", "--timeout", "--conflict-exit-code", "--command"}),
    "script": frozenset({"-c", "-t", "-T", "-I", "-O", "-B", "-E", "-F", "--command",
                         "--timing", "--log-in", "--log-out", "--log-io", "--echo"}),
    "stdbuf": frozenset({"-i", "-o", "-e"}),
    "xargs": frozenset({"-I", "-n", "-P", "-L", "-s", "-d", "-E", "-a"}),
}
# Options that change the folder the command runs in, or hand it a command as text.
_LEAD_CHDIR = {("env", "-C"), ("env", "--chdir"), ("sudo", "-D"), ("sudo", "--chdir")}
_LEAD_CODE = {("env", "-S"), ("env", "--split-string"), ("flock", "-c"),
              ("flock", "--command"), ("script", "-c"), ("script", "--command")}
# Plain words a wrapper takes before the command (a lock file, a log file, a mask).
_LEAD_POSITIONAL = {"flock": 1, "script": 1, "taskset": 1, "chrt": 1}


def _search_unwrapped(words: list[str]) -> tuple[list[str], bool, str | None, bool]:
    """``words`` without the wrappers before the command (`sudo -u root`, `env -C d`,
    `flock /tmp/l`, `script -q /dev/null`, `timeout -s KILL 5`, `VAR=x`), with whether
    xargs was one of them, the command handed over as text (`env -S`, `flock -c`) and
    whether a wrapper changes folder."""
    via_xargs = moved = False
    code: str | None = None
    while words:
        w0 = words[0]
        if re.match(r"^\w+=", w0) or re.fullmatch(r"\d+(?:\.\d+)?[smhd]?|(?:SIG)?[A-Z]+\d*",
                                                   w0):
            words = words[1:]
            continue
        name = w0.rsplit("/", 1)[-1]
        if name not in _SEARCH_LEADS:
            break
        via_xargs = via_xargs or name == "xargs"
        values = _LEAD_VALUES.get(name, frozenset())

        def options(k: int) -> int:
            nonlocal moved, code
            while k < len(words) and words[k].startswith("-") and words[k] != "-":
                w = words[k]
                if w == "--":
                    return k + 1
                opt, eq, val = w.partition("=")
                if not eq and len(w) > 2 and w[1] != "-" and w[:2] in values:
                    opt, eq, val = w[:2], "=", w[2:]  # glued: -uroot
                if opt in values:
                    if not eq:
                        val = words[k + 1] if k + 1 < len(words) else ""
                        k += 1
                    moved = moved or (name, opt) in _LEAD_CHDIR
                    if (name, opt) in _LEAD_CODE:
                        code = val
                k += 1
            return k

        k = options(1)
        k += min(_LEAD_POSITIONAL.get(name, 0), max(len(words) - k - 1, 0))
        k = options(k)
        words = words[k:]
        if code is not None:
            code = " ".join([code] + words)
            words = []
            break
    return words, via_xargs, code, moved


def _search_reaches(command: str, cwd: object, depth: int = 0, force: bool = False) -> str:
    """"own" or "settings" when a search in the command can walk into AgentAvow's
    folder or its settings folder (see above), else ""."""
    command = str(command)
    if not _SEARCH_NAMES.search(command):
        return ""
    if depth > 4:
        return "own"
    force = force or "GREP_OPTIONS" in command  # an old grep reads -r from it
    targets = [("own", os.path.realpath(H._own_dir()).lower()),
               ("settings", os.path.realpath(H._config_dir()).lower())]
    found: set[str] = set()
    known: list = []
    known_vars: list = []

    def inner(code: str) -> str:
        """Code handed to a shell: read the same way; a folder change before it, or a
        relative start in it, can't be followed from here."""
        got = _search_reaches(code, cwd, depth + 1, force)
        if got or not _SEARCH_NAMES.search(code) or not H._DIR_CHANGE.search(command):
            return got
        return "own"

    for seg, _used in H._find_commands(command):
        _shell_tick()
        if seg == _FIND_UNREAD:
            return "own"
        # a subshell's or group's own `(`, `{ ` and `)`, ` }` only: `~/.{a,b}` is a word
        s = re.sub(r"^(?:\(|\{(?=\s))\s*", "", seg.strip())
        s = s.rstrip()  # by hand: a `\s*...$` pattern is slow on long runs of spaces
        if s.endswith(")"):
            s = s.rstrip(")").rstrip()
        elif s.endswith("}") and s[-2:-1] in (" ", "\t", ";"):
            s = s[:-1].rstrip()
        try:
            words = shlex.split(s)
        except ValueError:
            if _SEARCH_NAMES.search(seg):
                return "own"
            continue
        words, via_xargs, code, moved = _search_unwrapped(words)
        if moved and _SEARCH_NAMES.search(" ".join(words) + " " + (code or "")):
            return "own"  # `env -C dir`, `sudo -D dir`: a folder change it can't follow
        if code is not None:
            got = inner(code)
            if got:
                found.add(got)
            continue
        if not words:
            continue
        base = words[0].rsplit("/", 1)[-1]
        if re.search(r"\s", words[0]) or base == "eval":
            # `watch 'grep -r x ~'` (a command as one word), `eval rg key`
            got = inner(" ".join(words[1:] if base == "eval" else words))
            if got:
                found.add(got)
            continue
        if _SEARCH_SHELLS.fullmatch(base):
            k = next((i for i, w in enumerate(words[:-1])
                      if re.fullmatch(r"-[a-z]*c[a-z]*", w)), None)
            rest = [w for w in words[k + 1:] if w != "--"][:1] if k is not None else []
            got = inner(rest[0]) if rest else ""
            if got:
                found.add(got)
            continue
        if base == "git" and "grep" in words:
            at = words.index("grep")
            if "--no-index" not in words[at:]:
                continue
            if any(w in ("-C", "--git-dir", "--work-tree") or w.startswith(
                    ("--git-dir=", "--work-tree=")) for w in words[:at]):
                return "own"
            words = ["rg"] + [w for w in words[at + 1:] if w != "--no-index"]
        read = H._search_starts(words, force)
        if read is None or not read[0]:
            continue
        if via_xargs:  # the folders come from its input
            return "own"
        for start in read[1]:
            if "$" in start:
                if not known_vars:
                    known_vars.append(_search_vars(command))
                start = re.sub(r"\$(?:\{(\w+)\}|(\w+))", lambda m: known_vars[0].get(
                    m.group(1) or m.group(2), "$?"), start)
            if re.search(r"[$`]", start) or (start.startswith("~") and not (
                    start == "~" or start.startswith("~/"))):
                return "own"
            alts = H._brace_expanded(os.path.expanduser(start))
            if alts is None or len(start) > H._MAX_PATH:
                return "own"
            for p in alts:
                _shell_tick()
                if os.path.isabs(p):
                    places = [p]
                else:
                    if not known:
                        known.append(H._tracked_bases(command, cwd))
                    if not known[0]:
                        return "own"
                    places = [os.path.join(b, p) for b in known[0]]
                for place in places:
                    found.update(kind for kind, t in targets
                                 if H._search_place_hits(place, t))
    return "own" if "own" in found else ("settings" if found else "")


# --------------------------------------------------------------------------- #
# What the guard couldn't follow, in plain words
# --------------------------------------------------------------------------- #
# What the guard could not follow, in plain words, for the "can't check" wording. Read in
# this order; the first two found are named.
_INLINE_CODE = (
    (re.compile(r"(?:^|[\s;&|(/])python[\d.]*\s+(?:-\w+\s+)*-c\b|(?:^|[\s;&|(/])python[\d.]*"
                r"\b[^\n|;&]*<<"), "inline Python code"),
    (re.compile(r"(?:^|[\s;&|(/])(?:node|nodejs|deno|bun)\s+(?:-\w+\s+)*(?:-e|-p|--eval)\b"),
     "inline JavaScript code"),
    (re.compile(r"(?:^|[\s;&|(/])perl\s+(?:-\w+\s+)*-[a-zA-Z]*[eE]\b"), "inline Perl code"),
    (re.compile(r"(?:^|[\s;&|(/])ruby\s+(?:-\w+\s+)*-e\b"), "inline Ruby code"),
    (re.compile(r"(?:^|[\s;&|(/])(?:sh|bash|zsh|dash|ksh|fish)\s+(?:-\w+\s+)*-c\b"),
     "a command handed to a shell as text"),
)
_CANT_FOLLOW = (
    (re.compile(r"(?:^|[\s;&|(])eval\b"), "eval"),
    (re.compile(r"\$\(|`"), "command substitution"),
    (re.compile(r"[<>]\("), "process substitution"),
    (re.compile(r"\$(?:\{|[A-Za-z_\d@*#?!-])"), "a variable"),
    (re.compile(r"(?:^|[\s;&|])(?:function\s+\w+|\w[\w-]*\s*\(\s*\))"), "a shell function"),
    (re.compile(r"(?:^|[\s;&|(])find\s"), "a find that may search ~/.cache"),
    (re.compile(r"(?:^|[\s;&|(])(?:(?:[ezgu]?grep|fgrep)\s[^;&|\n]*(?:\s-[A-Za-z]*[rR]|"
                r"--recursive|--dereference-recursive|recurse)|(?:rg|ag|ack|pt|sift)\s)"),
     "a search through folders"),
    (re.compile(r"(?:^|[\s;&|(])(?:cd\s+-(?:\s|$|[;&|])|pushd|popd)"),
     "a folder change it can't follow"),
    (re.compile(r"<<"), "a here-document"),
    (re.compile(r"[<>](?!\()"), "a redirect it can't resolve"),
    (re.compile(r"[*?\[]"), "a wildcard"),
)


def _cant_follow(text: str) -> str:
    """What made the guard unable to follow a command, in plain words ("inline Python
    code", "a variable and command substitution"), or "" when it can't be told. Only
    picks the wording of the question: it never decides whether to ask."""
    try:
        text = str(text)
        if H._nesting_depth(text) > H._MAX_NESTING:
            return "command substitution nested too deep to read"
        # `2>&1` and `> /dev/null` lead nowhere this guard cares about: not named. Nor
        # does quoted text the shell reads nothing in (0.1.81: a `*` or `$` in a quoted
        # pattern or program), or a redirect to a plain path (`> /tmp/out.md`).
        masked = re.sub(r"(?<!\d)\d*[<>]&[\d-]|&?(?<![<>])[<>]+[ \t]*/dev/null\b", " ",
                        H._quotes_dropped(H._quoted_angles_masked(text)))
        masked = re.sub(r"(?<![<>\d])\d*(?:>>?\|?|<(?![<(]))[ \t]*(?:~/|/)?[\w.@%+,:/-]+"
                        r"(?=[\s;&|)]|$)", " ", masked)
        found = [w for p, w in _INLINE_CODE if p.search(text)]
        for p, w in _CANT_FOLLOW:
            if w == "a here-document" and found:
                continue  # the code it feeds is already named
            if p.search(masked) and not (
                    w == "a redirect it can't resolve" and "<<" in masked):
                found.append(w)
        return " and ".join(found[:2])
    except Exception:
        return ""


# --------------------------------------------------------------------------- #
# Ask only when a way to the folders is there (0.1.82)
# --------------------------------------------------------------------------- #
# The readings above ask whenever they can't follow a command in full: a wildcard, a
# pipe into awk, a python edit of a notes file. Most such commands can never reach
# ~/.cache/agentavow or ~/.config/agentavow, and a question on every one of them teaches
# the person to click through. So a step the readings ask about is put to the person
# only when something in it could lead there (:func:`_reach_risk`):
# - a path at, inside or above either folder (the home folder, /Users, /, ~/.cache), as
#   written, through a link, or by a `..` that climbs there; a glob that can match one;
#   a step run from such a folder; a link to one in a folder it starts from;
# - a folder change, variable or substitution whose value can't be told, used as or in
#   a path or as a command (what echo prints, a search pattern, a commit message or an
#   awk program that only reads are not paths);
# - code run from text it can't read: eval, source, a pipe into a shell or interpreter,
#   xargs fed by a list it can't tell, text spelled with escapes;
# - program text (python -c, a here-document fed to node, ...) that names one of its
#   files, asks for the home folder, climbs out of the folder it runs in, walks from /,
#   or decodes or builds code.
# A step it can't read in full, or in time, is still asked about.
_REACH_WHY = [""]  # why the last step was put to the person ("" when it was let through)
# `[user@]host:path`, where host may be this machine (0.1.83).
_REACH_LOCAL_HOST = re.compile(r"^(?:[\w.-]+@)?(\[[0-9a-fA-F:]+\]|[\w.-]+):(?!//)(.*)$", re.S)
# Files other tools run commands from (0.1.83).
_REACH_RUN_CONFIG = re.compile(
    r"(?:^|/)(?:package\.json|(?:GNU)?[Mm]akefile|[\w.-]+\.mk|[Jj]ustfile|\.?npmrc|"
    r"\.yarnrc(?:\.yml)?|Taskfile\.ya?ml|Rakefile|\.envrc|tox\.ini|pyproject\.toml|"
    r"\.gitconfig|\.git/config|\.git/hooks/[^/]+|\.husky/[^/]+|\.pre-commit-config\.yaml|"
    r"tasks\.json|\.(?:bash|zsh)rc|\.z(?:shenv|profile|login)|\.profile|\.bash_profile)$")
# Variables whose value a program runs as shell code (0.1.83).
_REACH_CODE_VARS = frozenset({"EDITOR", "VISUAL", "PAGER", "MANPAGER", "LESSOPEN",
                              "LESSCLOSE", "PROMPT_COMMAND", "GIT_SSH", "GIT_ASKPASS",
                              "SSH_ASKPASS", "SUDO_ASKPASS", "BROWSER", "PS1", "PS4",
                              "MAILCAP", "GIT_EXTERNAL_DIFF", "PROMPT", "FCEDIT",
                              "GIT_PROXY_COMMAND", "CC", "CXX", "CPP", "LD", "AR", "AS",
                              "FC", "F77", "MAKE", "CCACHE_PREFIX", "RUSTC_WRAPPER",
                              "TAR_PROG", "PROMPT_COMMAND"})
_REACH_CODE_FILES = frozenset({"GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT", "GIT_CONFIG",
                               "GIT_CONFIG_SYSTEM", "GIT_CONFIG_GLOBAL", "MAKEFLAGS", "MFLAGS",
                               "GNUMAKEFLAGS", "NODE_OPTIONS", "PERL5OPT", "RUBYOPT",
                               "BASH_ENV", "ENV", "ZDOTDIR", "PYTHONSTARTUP", "LD_PRELOAD",
                               "DYLD_INSERT_LIBRARIES", "SHELL", "MAKESHELL"})
_CODE_VAR_WHY = "a variable that runs code, set to a value it can't tell"


def _reach_code_name(name: str) -> bool:
    """A variable whose value a program runs as code or loads: whatever sets it, the
    value is what counts."""
    return (name in _REACH_CODE_VARS or name in _REACH_CODE_FILES
            or name.endswith(("_EDITOR", "_PAGER", "_COMMAND", "_ASKPASS", "_RSH", "_SSH"))
            or name.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_"))
            or name.lower().startswith("npm_config_"))


# Variables the shell or the environment set to a folder: never plain text (0.1.83).
_REACH_HOME_VARS = frozenset({"HOME", "PWD", "OLDPWD", "CDPATH", "TMPDIR", "ZDOTDIR",
                              "USERPROFILE"})
_REACH_MAX_WORDS = 4000
_REACH_MAX_DEPTH = 6
_REACH_MAX_COMBOS = 16
_REACH_MAX_BASES = 32
_REACH_MAX_SCAN = 20_000
# (`$_`, the last word of the step before, is not one: it can be any path)
_REACH_SAFE_VARS = frozenset({"?", "#", "$", "!", "-", "@", "*", "PIPESTATUS",
                              "pipestatus", "RANDOM", "SECONDS", "LINENO", "EPOCHSECONDS",
                              "EPOCHREALTIME", "status", "BASHPID", "PPID", "UID", "EUID",
                              "COLUMNS", "LINES", "SHLVL", "OSTYPE"})
_REACH_SHELLS = frozenset({"sh", "bash", "zsh", "dash", "ksh", "mksh", "fish", "csh", "tcsh"})
_REACH_LANGS = re.compile(r"^(?:python[\d.]*|pypy3?|node|nodejs|deno|bun|perl|ruby|php|lua|"
                          r"osascript|tclsh|rscript)$", re.IGNORECASE)
# The option that hands each interpreter its program as text.
_REACH_CODE_FLAG = re.compile(r"^(?:-c|-e|-E|-p|-r|--eval|--print|-[a-zA-Z]*[eE])$")
# Words before a command that run it (`if`, `do`, `{`, ...): skipped.
_REACH_LEADS = frozenset({"if", "while", "until", "elif", "{", "(", "!", "then", "do", "else",
                          "time", "exec", "nohup", "command", "builtin", "noglob", "nice",
                          "caffeinate", "sudo", "doas", "env", "timeout", "gtimeout",
                          "stdbuf", "unbuffer"})
# Commands whose words are only text, numbers or names, never a file they open.
_REACH_TEXT_CMDS = frozenset({
    "echo", "printf", "print", "test", "[", "[[", "]]", "]", ":", "true", "false", "exit",
    "return", "sleep", "wait", "kill", "set", "shift", "unset", "let", "seq", "expr",
    "basename", "fi", "done", "esac", "case", "in", "break", "continue", "jot",
    "tput", "}", ")", "read", "mapfile", "readarray", "getopts", "local", "export",
    "declare", "typeset", "readonly", "alias", "unalias", "pbcopy", "say"})
# Of those, the ones that look at a file (`test -f x`): their literal words are paths.
_REACH_TESTS = frozenset({"test", "[", "[["})
# Options whose value is text (a message, a title, a header, a query), per command and
# for every command. `@file` in a curl or gh value is a file, and is checked as one.
_REACH_TEXT_OPTS = {
    "": frozenset({"-m", "--message", "--body", "--title", "--notes", "--subject",
                   "--description", "--jq", "--json", "--template", "--search", "--trailer",
                   "--format", "--pretty", "--grep", "--author", "--since", "--until",
                   "--date", "--header", "--user-agent", "--request"}),
    "curl": frozenset({"-H", "-A", "-X", "-d", "--data", "--data-raw", "--data-binary",
                       "--data-urlencode", "-u", "--user", "-e", "--referer", "-w",
                       "--write-out", "-F", "--form", "--form-string"}),
    "jq": frozenset({"--arg", "--argjson"}),
    "gh": frozenset({"-f", "-F", "--field", "--raw-field", "-q"}),  # key=@file is read
}
# Options whose value is a file or folder (every command's, and per command): never left
# unread where the other words may be.
_REACH_PATH_OPTS = {
    "": frozenset({"--output", "--output-document", "--file", "--input", "--body-file",
                   "--dir", "--directory", "-C", "--git-dir", "--work-tree",
                   "--template-file", "--config", "--upload-file", "--cwd", "--chdir",
                   "--prefix", "--root", "--from-file", "--rawfile", "--slurpfile"}),
    "gh": frozenset({"-D", "-F", "-O"}),
    "git": frozenset({"-F", "-o"}),
    "curl": frozenset({"-o", "-K", "-T"}),
}
# Programs whose plain words are never files they open (keys, ids, names): what xargs
# hands them needn't be told.
_REACH_NOT_FILES = frozenset({"redis-cli", "kill", "echo", "printf", "basename", "gh"})
# gh and git commands whose plain words are numbers, names, revisions or addresses, never
# files: a variable or substitution there can't be told, and needn't be (a path option
# still is read). The other gh / git commands (gist create, add, apply, ...) take files.
_REACH_GH_FILES = frozenset({("gist", "create"), ("gist", "edit"), ("release", "upload"),
                             ("release", "create"), ("repo", "clone"), ("attestation", "verify"),
                             ("ssh-key", "add"), ("gpg-key", "add"), ("secret", "set"),
                             ("extension", "install")})
_REACH_GIT_REVS = frozenset({"fetch", "push", "pull", "merge-base", "rev-parse", "rev-list",
                             "log", "show", "branch", "switch", "merge", "rebase",
                             "cherry-pick", "revert", "reset", "describe", "ls-remote",
                             "remote", "status", "tag", "shortlog", "cherry", "range-diff",
                             "name-rev", "for-each-ref", "show-ref", "symbolic-ref",
                             "update-ref", "ls-tree", "cat-file", "reflog", "commit",
                             "stash"})
# Programs that only read their input: a here-document fed to one is text.
_REACH_HD_TEXT = frozenset({"cat", "tee", "gh", "git", "glab", "jq", "curl", "wc", "head",
                            "tail", "grep", "egrep", "fgrep", "rg", "sort", "uniq", "tr",
                            "cut", "diff", "pbcopy", "column", "less", "more", "fold",
                            "fmt", "nl", "md5", "shasum", "sha256sum", "true", ":"})
_REACH_CODE_EXT = (".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".rb", ".pl", ".php",
                   ".lua", ".sql", ".swift", ".go", ".rs", ".java", ".kt", ".c", ".h")
# Commands whose output can only be names, numbers or the folder they run in, never a
# path read from a file or the network (a substitution of one is not unknown).
_REACH_SAFE_OUT = frozenset({"date", "pwd", "basename", "dirname", "realpath", "grealpath",
                             "mktemp", "which", "uname", "hostname", "whoami", "logname",
                             "id", "nproc", "seq", "expr", "jot", "wc", "ls", "find", "fd",
                             "echo", "printf", "sysctl", "getconf", "tput", "sw_vers",
                             "true", "false", "git", "grep", "egrep", "fgrep", "rg", "brew",
                             "command", "type", "stat", "du", "shasum", "md5", "sha256sum",
                             "uuidgen", "gh"})
# A piece of a longer word that reads as a path: `/x`, `~/x`, `~user`, `../x`.
_REACH_PIECE = re.compile(r"^(?:/[\w.~@%+-]|~[\w.-]*/|~$|\.\./|\.\.$)")
_REACH_SAFE_GIT = frozenset({"rev-parse", "branch", "rev-list", "merge-base", "describe",
                             "symbolic-ref", "hash-object", "ls-files", "status",
                             "worktree", "write-tree", "cherry"})
# grep and rg print the lines they find (file text) unless they only name the files.
_REACH_NAMES_ONLY = re.compile(r"^-[A-Za-z]*[lLc][A-Za-z]*$|^--(?:files|files-with-matches|"
                               r"files-without-match|count)$")
_REACH_FILTERS = frozenset({"head", "tail", "sort", "uniq", "wc", "cut", "grep", "egrep",
                            "fgrep", "rg", "cat", "tr", "column", "tac", "nl", "fold"})
# Programs that print what files hold: their text is read (:meth:`_ReachText.file_text`).
_REACH_READERS = frozenset({"cat", "head", "tail", "sort", "uniq", "cut", "grep", "egrep",
                            "fgrep", "rg", "sed", "gsed", "awk", "gawk", "mawk", "nawk",
                            "jq", "tac", "nl", "column"})
# Text that names a folder or one of its files, or the home folder, in any spelling a
# program could turn into a path.
_REACH_DIRTY = re.compile(r"\.cache\b|\.config\b|allowed-servers|allow\.key|scanned\.json|"
                          r"gate-denied|xdg_c|(?<![\w-])agentavow(?![\w.-])|/users\b|"
                          r"(?:^|[\s'\"=:(])~|\$home|\$\{home")
# Program text: names of its files, ways to the home folder, climbs, decoders.
_RC_NAMES = re.compile(r"\.cache/+agentavow(?![\w.-])|\.config/+agentavow(?![\w.-])|"
                       r"allowed-servers|allow\.key|gate-denied|(?<![\w-])scanned\.json|"
                       r"xdg_(?:cache|config)_home")
# (eval and exec themselves are not listed: what they run is either text checked here,
# or a file's text, which is like running a script.)
_RC_OBF = re.compile(
    r"(?:b64decode|b32decode|b16decode|a85decode|b85decode|decodebytes|fromhex|unhexlify)"
    r"\s*\(\s*b?['\"]|\bchr\s*\(|fromcharcode|fromcodepoint|\[::-1\]|codecs\.decode|"
    r"rot_?13|\bmarshal\.|pickle\.loads|(?:zlib|bz2|lzma|gzip)\.decompress|"
    r"\bnew\s+function\s*\([^)]*\)\s*\(|\bpack\s*\(\s*['\"]")
# Characters spelled as escapes inside strings (`\x2e`, `\056`): `.`, `/`, `~`, letters.
_RC_ESC = re.compile(r"\\(?:x|u00)(?:2[ef]|7e|4[1-9a-f]|5[0-9a]|6[1-9a-f]|7[0-9a])|"
                     r"\\0?(?:5[67]|176|1[0-7][0-7])")
_RC_SHELL_HOME = re.compile(r"\$home\b|\$\{home\}|\$env\{|%userprofile%")
# expanduser on a string literal: the literal is read as a path; on anything else, home.
_RC_EXPAND = re.compile(r"expanduser\s*\(\s*(?:[rbuf]?(['\"])(.*?)\1)?")
# A program that runs shell command lines (where `~` is the home folder).
_RC_RUNS_SHELL = re.compile(r"subprocess|os\.system|os\.popen|shell\s*=|child_process|"
                            r"execsync|spawn|\bsystem\s*\(|`|%x|\bqx")
_RC_QUOTED = re.compile(r"('''|\"\"\"|['\"`])((?:\\.|(?!\1)[^\\])*)\1", re.S)


def _rc_blank(code: str) -> str:
    """Program text with what its strings and whole-line comments hold blanked: the
    words of a message or a notes file being edited are not code."""
    code = re.sub(r"(?m)^[ \t]*(?:#|//).*$", "", code)
    return _RC_QUOTED.sub(lambda m: m.group(1) + " " * len(m.group(2)) + m.group(1), code)
_RC_HOME = re.compile(
    r"expand_path|expandvars|homedir|\bhome\s*\(\s*\)|path\.home|dir\.home|"
    r"\bgetpw|getpass\.getuser|getlogin|userprofile|\bimport\s+pwd\b|\bfrom\s+pwd\b|"
    r"posix\.environ|(?:environ|getenv|process\.env|\benv)\s*(?:\[|\.get\s*\(|\(|\.|\{|:)"
    r"\s*['\"]?(?:home|xdg_\w+|user|logname|userprofile|zdotdir|oldpwd|cdpath)\b|"
    r"environ\s*\[\s*[^'\"\s]|getenv\s*\(\s*[^'\"\s)]|\$home\b|\$\{home\}|\$env\{|"
    r"%userprofile%")
_RC_CLIMB = re.compile(r"\bchdir\b|\bfchdir\b")
# os.pardir: one level up each, from wherever the program starts.
_RC_DOTDOT = re.compile(r"pardir")
# A string that is only the name of a folder on the way (`'.cache'`, `"agentavow"`),
# ready to be joined into a path.
_RC_PIECES = re.compile(r"(['\"])/?(?:\.cache|\.config)/?\1")
# The folder's name as a path piece (`/agentavow`, `agentavow/`), our GitHub org and repos
# (AgentAvow/platform, github.com/AgentAvow) aside: joined with other text, or after a
# part that can't be told (`$T/agentavow`, `~/agentavow`), it may name the folder.
_RC_SLUG = re.compile(r"(?:github(?:usercontent)?\.com|gitlab\.com|repos|orgs|users)/+agentavow\b|"
                      r"\bagentavow/+(?:agentavow|platform|agentavow-[\w-]+|\.github|"
                      r"[\w.-]+\.git)\b", re.IGNORECASE)
_RC_NAME_PIECE = re.compile(r"(?<![\w.-])agentavow/|/agentavow(?![\w.-])", re.IGNORECASE)
_RC_UNKNOWN_PARENT = re.compile(r"(?:(?<![\w.@+-])~|[$`]|\.\.|\x06|\x02)[^/\s'\"]*/+"
                                r"agentavow(?![\w.-])", re.IGNORECASE)
_RC_UP = re.compile(r"\.parent\b|dirname|os\.path\.split\b|\.anchor\b|\.root\b|"
                    r"parent_path|\.parents\s*\[\s*(-?\d+)\s*\]|\.parents\b")
_RC_ABS = re.compile(r"\bcwd\s*\(|getcwd|process\.cwd|\bdir\s*\(\s*\)|"
                     r"(?:abspath|realpath|resolve|absolute|rel2abs)\s*\(\s*(?:['\"]\.?['\"])?\)")
# The program's own file: it sits in a folder the command uses, or one below.
_RC_FILE = re.compile(r"__file__|__dirname|import\.meta|\$0\b")
_RC_ROOT_CALL = re.compile(r"(?:walk|listdir|scandir|glob|chdir|path|open|iterdir|readdir|"
                           r"opendir|join|rglob|readdirsync|globsync|find)\s*\(\s*r?(['\"])/*"
                           r"\1")
_RC_STR = re.compile(r"(['\"`])((?:\\.|(?!\1)[^\\\n])*)\1")
_RC_BARE = re.compile(r"(?<![\w.$/~@-])(~[\w.-]*(?:/[^\s'\"`;,)\]}]*)?|/[\w.@%+-]"
                      r"[^\s'\"`;,)\]}]*)")


class _ReachUnreadError(Exception):
    """A part of the command can't be read: the step is asked about."""


def _reach_mask(text: str, subs: list, quotes: bool = True) -> str:
    """``text`` with each outermost `$(...)`, backtick or `<(...)` / `>(...)` swapped for
    \\x02k\\x02 (its inner text and kind appended to ``subs``), `$((...))` for 0, a `$`
    or backtick that is only a character (in single quotes, after a backslash) for
    \\x01 / \\x03, `#` comments dropped and newlines made `;`. Without ``quotes`` (an
    unquoted here-document body) quotes are plain characters and only substitutions are
    taken out. Raises _ReachUnreadError when a quote or substitution is left open."""
    out: list[str] = []
    i, n, q = 0, len(text), ""
    while i < n:
        if not i & 1023:
            _shell_tick()
        c = text[i]
        if q == "'":
            if c == "'":
                q = ""
            out.append("\x01" if c == "$" else "\x03" if c == "`" else c)
            i += 1
            continue
        if c == "\\" and i + 1 < n:
            d = text[i + 1]
            if d == "\n" and quotes:
                i += 2
                continue
            if quotes and not q and d in "();|&<>":  # `\(` in find: a word, not a group
                out.append(f"'\x05{d}'")  # (\x05 keeps it from reading as an operator)
                i += 2
                continue
            out.append("\x01" if d == "$" else "\x03" if d == "`" else text[i:i + 2])
            i += 2
            continue
        if quotes and c == "'" and not q:
            q = "'"
            out.append(c)
            i += 1
            continue
        if quotes and c == '"':
            q = "" if q == '"' else '"'
            out.append(c)
            i += 1
            continue
        if text.startswith("$((", i):
            j = _reach_close(text, i + 3, 2)
            out.append("0")
            i = j
            continue
        if text.startswith("$(", i) or (quotes and not q and text[i:i + 2] in ("<(", ">(")):
            j = _reach_close(text, i + 2, 1)
            subs.append((text[i + 2:j - 1], '"' if c == "$" and q else c))  # '"': quoted
            out.append(f" \x02{len(subs) - 1}\x02 " if c != "$" else f"\x02{len(subs) - 1}\x02")
            i = j
            continue
        if q == '"' and c == "$" and re.match(r"[\w{?#@*!$-]", text[i + 1:i + 2]):
            out.append("\x06")  # a variable in double quotes: its value is not split
            i += 1
            continue
        if c == "`":
            j = i + 1
            while j < n and text[j] != "`":
                j += 2 if text[j] == "\\" else 1
            if j >= n:
                raise _ReachUnreadError
            subs.append((text[i + 1:j].replace("\\`", "`"), '"' if q else "$"))
            out.append(f"\x02{len(subs) - 1}\x02")
            i = j + 1
            continue
        if quotes and not q and c == "(" and out and out[-1][-1:] not in " \t\n;&|()<>":
            m = re.match(r"\([^\s()]{0,200}\)", text[i:])
            if m:  # a zsh group glued to a word (`.c(a|b)che`): part of the word
                out.append("'\x05" + m.group(0).replace("'", "") + "'")
                i += len(m.group(0))
                continue
        if quotes and not q:
            if c == "#" and (not out or out[-1][-1:] in " \t\n;&|()"):
                j = text.find("\n", i)
                i = n if j < 0 else j
                continue
            if c == "\n":
                out.append(" ; ")
                i += 1
                continue
        out.append(c)
        i += 1
    if q:
        raise _ReachUnreadError
    return "".join(out)


def _reach_close(text: str, j: int, depth: int) -> int:
    """The index just past the `)` that closes a `$(` (or the `))` of a `$((`) whose body
    starts at ``j``, quotes inside it respected. Raises _ReachUnreadError when there is none."""
    n, q = len(text), ""
    while j < n and depth:
        d = text[j]
        if q:
            if d == q:
                q = ""
            elif d == "\\" and q == '"':
                j += 1
        elif d in "'\"":
            q = d
        elif d == "\\":
            j += 1
        elif d == "(":
            depth += 1
        elif d == ")":
            depth -= 1
        j += 1
    if depth:
        raise _ReachUnreadError
    return j


def _reach_tokens(text: str) -> list[str]:
    """The shell words and operators of masked text."""
    lex = shlex.shlex(text, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    lex.commenters = ""
    try:
        return list(lex)
    except ValueError:
        raise _ReachUnreadError from None


def _reach_segments(tokens: list[str]) -> list[dict]:
    """Simple commands: their words, redirect targets, here-string, whether a
    here-document feeds them, and the operator after them."""
    segs: list[dict] = []
    cur: dict = {"words": [], "targets": [], "herestr": None, "heredoc": False, "op": ""}
    k, n = 0, len(tokens)
    while k < n:
        t = tokens[k]
        if t and all(c in ";&|()" for c in t):
            cur["op"] = t
            segs.append(cur)
            cur = {"words": [], "targets": [], "herestr": None, "heredoc": False, "op": ""}
            k += 1
            continue
        if t and all(c in "<>&|" for c in t) and ("<" in t or ">" in t):
            nxt = tokens[k + 1] if k + 1 < n else ""
            if t in ("<<", "<<-"):
                cur["heredoc"] = True
                k += 2
                continue
            if t == "<<<":
                cur["herestr"] = nxt
                k += 2
                continue
            if t.endswith("&") and re.fullmatch(r"\d+|-", nxt or "x"):
                k += 2
                continue
            cur["targets"].append(nxt)
            if t == "<":
                cur.setdefault("inputs", []).append(nxt)
            k += 2
            continue
        cur["words"].append(t)
        k += 1
    segs.append(cur)
    return [s for s in segs if s["words"] or s["targets"] or s["herestr"] is not None
            or "(" in s["op"] or ")" in s["op"]]


def _reach_heredocs(command: str) -> tuple[str, list]:
    """``command`` without its here-document bodies, and each body with its kind
    ("text", "code" or "shell") and whether its word was quoted."""
    if "<<" not in command.replace("<<<", ""):
        return command, []
    docs = _reach_heredoc_scan(command)
    if not docs:
        return command, []
    text, at, out, ends = [], 0, [], []
    for m in docs:
        text += [command[at:m.start()], m.group(1)]
        at = m.end()
        ends.append(sum(len(p) for p in text))
        rest = m.group(0)[len(m.group(1)) + 1:]
        body = rest[:rest.rfind("\n")] if "\n" in rest else ""
        quoted = bool(m.group(2)) or "\\" in m.group(1).split(m.group(3))[0]
        out.append([body, _reach_heredoc_kind(command, m), quoted])
    text.append(command[at:])
    joined = "".join(text)
    # with each, the shell text after it (later bodies left out): what may run its file
    return joined, [tuple(d + [joined[e:]]) for d, e in zip(out, ends)]


def _reach_heredoc_scan(text: str) -> list[re.Match]:
    """The here-documents the shell reads in ``text``: each `<<` (not `<<<`) outside
    quotes and comments (inside a `$(...)` quotes start over), with the body the
    here-document pattern finds there. Raises _ReachUnreadError when one can't be read as the
    shell reads it (no body found, a word or closing line the shell reads otherwise) or
    when the pattern takes a `<<` in quotes for one."""
    found = {m.start(): m for m in H._HEREDOC_PARTS.finditer(text)}
    used: list[re.Match] = []
    stack = [["", 0]]  # per `$(` level: the open quote, `(` depth
    i, n, word_start = 0, len(text), True
    while i < n:
        if not i & 1023:
            _shell_tick()
        q, c = stack[-1][0], text[i]
        if q == "'":
            stack[-1][0] = "" if c == "'" else q
            i += 1
            continue
        if c == "\\":
            i += 2
            word_start = False
            continue
        if text.startswith("$(", i):
            stack.append(["", 0])
            i += 2
            word_start = True
            continue
        if q == '"':
            stack[-1][0] = "" if c == '"' else q
        elif c in "'\"":
            stack[-1][0] = c
        elif c == "#" and word_start:
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        elif c == "(":
            stack[-1][1] += 1
        elif c == ")" and len(stack) > 1:
            if stack[-1][1]:
                stack[-1][1] -= 1
            else:
                stack.pop()
        elif text.startswith("<<<", i):
            i += 3
            continue
        elif text.startswith("<<", i):
            m = found.get(i)
            if m is None or H._line_left_open(m.group(1)) or not H._heredoc_word_ends(text, m):
                raise _ReachUnreadError
            word, lines = m.group(3), text[m.end(1) + 1:m.end()].split("\n")
            if (lines[-1] != word and not (m.group(1).startswith("<<-")
                                           and lines[-1].lstrip("\t") == word)
                    or any(x.strip() == word for x in lines[:-1])):
                raise _ReachUnreadError  # the shell ends it elsewhere
            used.append(m)
            i, word_start = m.end(), True
            continue
        word_start = q == "" and (c.isspace() or c in ";&|()<>")
        i += 1
    if len(used) != len(found):
        raise _ReachUnreadError
    return used


def _reach_first(words: list[str]) -> str:
    """A command's own name (assignments and leading words skipped), lower case."""
    for w in words:
        if re.match(r"^\w+=", w) or w in _REACH_LEADS or w.startswith("-"):
            continue
        return w.rsplit("/", 1)[-1].lower()
    return ""


def _reach_heredoc_kind(command: str, m: re.Match) -> str | list[str]:
    """"shell", "code" or "text" for what reads the body; for `cat` / `tee`, the files
    it is written to (judged where their names can be told: _ReachText.doc_kind)."""
    start = command.rfind("\n", 0, m.start()) + 1
    line = command[start:m.end(1)]
    at = m.start() - start
    pos, part = 0, line
    for p in re.split(r"(;|&&|\|\||(?<![|<>])&(?![&>]))", line):
        if pos <= at <= pos + len(p):
            part = p
            break
        pos += len(p)
    stages = part.split("|")
    names = [_reach_first(re.sub(r"[\"'\\]", "", s).replace("$(", " ").replace("(", " ")
                          .split()) for s in stages]
    if any(x in _REACH_SHELLS for x in names):
        return "shell"
    if any(_REACH_LANGS.match(x or "-") for x in names):
        return "code"
    off, stage = 0, stages[-1]
    for s in stages:
        if off <= at - pos <= off + len(s):
            stage = s
            break
        off += len(s) + 1
    name = _reach_first(re.sub(r"[\"'\\]", "", stage).replace("$(", " ").replace("(", " ")
                        .split())
    if name not in _REACH_HD_TEXT:
        return "code"
    try:  # the files it writes: each word after `>` / `>>` (and tee's own words)
        toks = _reach_tokens(_reach_mask(part, []))
    except _ReachUnreadError:
        return ["$?"]  # can't be told
    targets = [toks[k + 1] for k, t in enumerate(toks[:-1])
               if t in (">", ">>", ">|", "&>", "&>>")]
    if name == "tee":
        i = next((k for k, t in enumerate(toks) if t.rsplit("/", 1)[-1] == "tee"), len(toks))
        for t in toks[i + 1:]:
            if t and all(c in ";&|()<>" for c in t):
                break
            if not t.startswith("-"):
                targets.append(t)
    return [t for t in targets if not t.startswith("&")]


_REACH_NOTES = (".md", ".markdown", ".txt", ".rst", ".adoc", ".org", ".csv", ".tsv", ".html",
                ".htm", ".json", ".svg", ".css", ".xml", ".yaml", ".yml", ".log", ".diff",
                ".patch", ".jsonl", ".mdx")
# The rest of a command runs some file as a script: a shell, source, `.`, eval, exec,
# xargs, or a command word that is a path or a variable.
_REACH_RUNS_A_FILE = re.compile(r"(?:^|[\s;&|(])(?:(?:ba|z|da|k|mk|c|tc)?sh|source|\.|eval|"
                                r"exec|xargs)\s|(?:^|[;&|(\n])\s*[\"']?(?:\./|\$)")


class _Reach:
    """One reading of a command for :func:`_reach_risk`: the folders to keep out of,
    and the shell texts read so far (the command, its substitutions, its code)."""

    def __init__(self, cwd: str):
        own, cfg = H._own_dir(), H._config_dir()
        self.targets = sorted({os.path.normpath(str(p)).lower() for p in (own, cfg)}
                              | {os.path.realpath(p).lower() for p in (own, cfg)})
        self.home = str(H._account_home() or pathlib.Path.home())
        self.user = os.path.basename(self.home.rstrip("/"))
        node = os.uname().nodename.lower() if hasattr(os, "uname") else ""
        self.local_names = {"localhost", "localhost.localdomain", "0.0.0.0", "::1", "[::1]",
                            "127.0.0.1", "ip6-localhost", node, node.split(".")[0],
                            node.split(".")[0] + ".local"} - {"", ".local"}
        self.cwd = cwd
        self.scan: set[str] = set()
        self.words = 0
        self.written: dict[str, str] = {}  # text this command prints or writes into files

    def hits(self, path: str) -> bool:
        """``path`` is one of the folders, inside one, or a folder above one."""
        p = path.lower().rstrip("/")
        return not p or any(p == t or p.startswith(t + "/") or t.startswith(p + "/")
                            for t in self.targets)

    def glob_hits(self, path: str) -> bool:
        parts = os.path.normpath(path).split("/")
        g = next((i for i, x in enumerate(parts) if H._GLOB_CHAR.search(x)
                  or re.search(r"\([^)]*[|#]", x)), len(parts))
        prefix = "/".join(parts[:g]) or "/"
        if not self.hits(prefix):
            self.scan.add(prefix)
        rest = parts[g:]
        for pre in {os.path.normpath(prefix).lower(), os.path.realpath(prefix).lower()}:
            pre = pre.rstrip("/")
            for t in self.targets:
                if pre == t or pre.startswith(t + "/"):
                    return True
                if not pre or t.startswith(pre + "/"):
                    tparts = t[len(pre) + 1:].split("/")
                    try:
                        if self._glob_seq(rest, tparts):
                            return True
                    except _GlobBudgetError:
                        return True
        return False

    @staticmethod
    def _glob_seq(gparts: list[str], tparts: list[str]) -> bool:
        for i, gp in enumerate(gparts):
            if i >= len(tparts) or "**" in gp:
                return True
            if not H._glob_part_matches(tparts[i], gp):
                return False
        return True

    def place(self, v: str, bases: list[str]) -> bool:
        """Whether a path word (its variables put in) can be or lead to a folder."""
        if not v or v in ("-", "--", ".", "&"):
            return False
        if len(v) > H._MAX_PATH:
            return True
        if re.match(r"^[a-z][\w+.-]*://", v, re.IGNORECASE):
            if not v.lower().startswith("file:") or not v.split("://", 1)[1].strip("/"):
                return False  # an address, or `file://` alone (a prefix being built)
            v = "/" + v.split("://", 1)[1].lstrip("/")
        if re.match(r"^[\w.-]+@[\w.-]+:", v):  # host:path (scp, git@): another machine
            return False
        if v.startswith(("~-", "~+")) or re.match(r"~\d", v):  # zsh/bash: OLDPWD, PWD, dirs
            return v.startswith(("~-", "~0", "~1", "~2", "~3", "~4", "~5", "~6", "~7",
                                 "~8", "~9")) or self.place(v[2:].lstrip("/") or ".", bases)
        if v.startswith("~"):
            v = os.path.expanduser(v)
            if v.startswith("~"):  # a user this machine may have but the hook can't see
                return True
        if os.path.basename(v.rstrip("/")).lower() in H._OWN_FILE_NAMES:
            return True
        if "$" in v or "`" in v:  # (text a program or note holds) a part that can be anything
            v = re.sub(r"\$\{[^}]*\}|\$\([^)]*\)|`[^`]*`|\$\w+", "*", v)
        alts = H._brace_expanded(v) if "{" in v else [v]
        if alts is None:
            return True
        for a in alts[:64]:
            globbed = bool(H._GLOB_CHAR.search(a) or re.search(r"\([^)]*[|#]", a))
            for p in ([a] if os.path.isabs(a) else [os.path.join(b, a) for b in bases]):
                _shell_tick()
                if globbed:
                    if self.glob_hits(p):
                        return True
                    continue
                if self.hits(os.path.normpath(p)) or self.hits(os.path.realpath(p)):
                    return True
        return False

    def code(self, code: str, bases: list[str], written: bool = False) -> str:
        """Why program text could reach a folder, or "". ``written``: a program only
        written to a file here, not run: only the paths and names it holds count."""
        low = code.lower()
        bare = _rc_blank(low)
        if _RC_NAMES.search(low) or _RC_PIECES.search(low):
            return "program text that names its files"
        named = _RC_SLUG.sub(" ", low)
        if _RC_NAME_PIECE.search(named) and (_RC_UNKNOWN_PARENT.search(named)
                                             or H._REACH_JOINS.search(named)):
            return "program text that builds a path with its folder's name"
        if re.search(r"symlink|\blink\s*\(|linksync|\bln\s+-|\bmklink\b", bare):
            return "program text that makes a link"
        if written:
            return self.code_paths(code, bases, 0, [])
        if _RC_OBF.search(bare) or _RC_ESC.search(low):
            return "program text that decodes or builds code"
        if _RC_HOME.search(bare) or _RC_SHELL_HOME.search(low):
            return "program text that asks for the home folder"
        for m in _RC_EXPAND.finditer(low):
            lit = m.group(2)
            if lit is None or lit.rstrip("/") == "~" or self.place(lit, bases):
                return "program text that asks for the home folder"
        shell = bool(_RC_RUNS_SHELL.search(bare))
        if _RC_CLIMB.search(bare):
            return "program text that climbs out of its folder"
        if _RC_ROOT_CALL.search(low):
            return "program text that walks from /"
        ups = len(_RC_DOTDOT.findall(low))
        dots = ups
        for m in _RC_UP.finditer(bare):
            k = m.group(1)
            ups += 1 if k is None else (int(k) + 1 if int(k) >= 0 else 64)
        starts: list[str] = []
        own_file = bool(_RC_FILE.search(bare))
        if dots or ups and (re.search(r"\bcwd\s*\(|getcwd|process\.cwd|\bdir\s*\(\s*\)", bare)
                            or _RC_ABS.search(bare) and not own_file):
            starts += bases
        if ups and own_file:
            starts += [os.path.join(b, "x") for b in bases]
        return self.code_paths(code, bases, ups, starts, shell)

    def code_paths(self, code: str, bases: list[str], ups: int, starts: list[str],
                   shell: bool = False) -> str:
        """The paths program text spells out (strings, bare `/x` and `~/x` words): at,
        inside or above a folder, or a folder above which ``ups`` climbs lead there."""
        found = [m.group(2) for m in _RC_STR.finditer(code)] + _RC_BARE.findall(code)
        for s in dict.fromkeys(found):
            _shell_tick()
            for tok in dict.fromkeys([s] + s.split()[:64]):
                if len(tok) > H._MAX_PATH or tok.startswith(("//", "/*")):
                    continue  # comments, `//host`
                if tok == "/" or not tok.startswith(("/", "~")) and "/" not in tok:
                    continue
                head = tok.split("/", 1)[0]
                if head.startswith("~") and os.path.expanduser(head) == head:
                    continue  # `~5,042`, `~L1000`: not a home folder
                if tok.rstrip("/") == "~" and not shell:
                    continue  # a bare `~` only means home to a shell or expanduser
                if self.place(tok, bases):
                    return "program text with a path to its folder"
                if ups and tok.startswith("/") and not H._GLOB_CHAR.search(tok):
                    starts.append(tok)
        for s in starts[:64]:
            p = os.path.normpath(os.path.expanduser(s))
            for _ in range(min(ups, 64)):
                p = os.path.dirname(p)
            if self.hits(p):
                return "program text that climbs out of its folder"
        return ""


class _ReachText:
    """One shell text (the command, a substitution, code handed to a shell)."""

    def __init__(self, r: _Reach, text: str, bases: list[str], parent: _ReachText | None,
                 depth: int, docs_done: bool = False):
        if depth > _REACH_MAX_DEPTH:
            raise _ReachUnreadError
        self.r, self.parent, self.depth = r, parent, depth
        self.bases = list(bases)
        self.subs: list = []
        self.sub_out: dict = {}
        self.vars: dict = {}
        self.safe: set[str] = set()
        self.blind = False  # no variable can be followed (too many, or IFS set)
        self.lit: dict[str, list[str]] = {}  # plain-text values each variable is set to
        self.nonlit: set[str] = set()  # variables also set some other way
        self.cond: dict[str, int] = {}  # variables set after `&&`: the chain they hold in
        self.chain = 0  # the chain of the step being read
        self.argv_set = False  # `set -- ...`: the positional words can't be told
        # A substitution's here-documents were taken out with the text it sits in.
        text, self.docs = (text, []) if docs_done else _reach_heredocs(text)
        self.shell_text = text
        self.segs = _reach_segments(_reach_tokens(_reach_mask(text, self.subs)))
        r.words += sum(len(s["words"]) for s in self.segs)
        if r.words > _REACH_MAX_WORDS:
            raise _ReachUnreadError

    # -- variables -----------------------------------------------------------
    def collect(self) -> None:
        """The variables this text sets, as the shell would see them where they are used:
        one set in a subshell, a pipeline, only for one command (`D=x cmd`), or after it
        is first used is not told; past _MAX_VARS assignments, or when IFS is set, none."""
        depth, prev_op, used = 0, "", set()
        count, chain = 0, 0
        for s in self.segs:
            words = s["words"]
            if prev_op not in ("&&", "|", ""):
                chain += 1  # `a && b` is one chain; `;`, `||`, `&` start another
            s["chain"] = chain
            # a subshell, a pipeline, or a step that may be skipped (`a || T=x`)
            inside = depth > 0 or s["op"] == "|" or prev_op in ("|", "||")
            if prev_op == "&&":  # `false && T=x`: set only for the rest of this chain
                for w in words:
                    if re.match(r"^[A-Za-z_]\w*=", w) and w.split("=", 1)[0] not in self.vars:
                        self.cond.setdefault(w.split("=", 1)[0], chain)
            k = 0
            while k < len(words) and words[k] in _REACH_LEADS:  # `do x=1`, `then for ...`
                k += 1
            first = k
            while k < len(words) and re.match(r"^[A-Za-z_]\w*\+?=", words[k]):
                k += 1
            prefix = k < len(words)  # `D=x cmd`: only that command sees it
            for w in words[first:k]:
                name, val = w.split("=", 1)
                count += 1
                self._assign(name.rstrip("+"), val, append=name.endswith("+")
                             or inside or prefix or name.rstrip("+") in used,
                             plus=name.endswith("+"))
            used.update(m.group(1) for w in words for m in re.finditer(
                r"[$\x06]\{?[=~^]?([A-Za-z_]\w*)", w))
            if "(" in s["op"]:
                depth += s["op"].count("(")
            if ")" in s["op"]:
                depth = max(0, depth - s["op"].count(")"))
            prev_op = s["op"]
            if k >= len(words):
                continue
            w0, rest = words[k], words[k + 1:]
            if w0 in ("export", "local", "declare", "typeset", "readonly"):
                for w in rest:
                    if re.match(r"^[A-Za-z_]\w*=", w):
                        name, val = w.split("=", 1)
                        count += 1
                        self._assign(name, val, append=inside or name in used)
                    elif re.fullmatch(r"[A-Za-z_]\w*", w) and w not in self.vars:
                        self.vars[w] = None  # `export T`: its value is the environment's
                        self.nonlit.add(w)
            elif w0 in ("for", "select") and rest:
                if rest[0] in ("(", "(("):
                    continue
                for item in rest[2:] if len(rest) > 1 and rest[1] == "in" else []:
                    self._literal(rest[0], item)
                if w0 == "select" or len(rest) < 2 or rest[1] != "in":
                    self.nonlit.add(rest[0])
                if w0 == "select" or inside:  # chosen at run time
                    self.vars[rest[0]] = None
                elif len(rest) > 1 and rest[1] == "in":
                    if self.vars.get(rest[0], []) is not None:
                        self.vars[rest[0]] = self.vars.get(rest[0], []) + (rest[2:] or [""])
                else:
                    self.safe.add(rest[0])
            elif w0 in ("read", "mapfile", "readarray", "getopts", "vared"):
                skip = False
                for w in rest:
                    if skip:
                        skip = False
                        continue
                    if w in ("-p", "-d", "-n", "-N", "-t", "-u", "-k", "-C", "-c", "-O",
                             "-s"):
                        skip = True
                        continue
                    if re.fullmatch(r"[A-Za-z_]\w*", w):
                        self.vars[w] = None
                        self.nonlit.add(w)
            elif w0 == "printf" and rest[:1] and rest[0].startswith("-v"):
                name = rest[0][2:] or (rest[1] if len(rest) > 1 else "")
                self.vars[name] = None
                self.nonlit.add(name)
            elif w0 == "set" and ("--" in rest or rest and not rest[0].startswith(("-", "+"))):
                self.argv_set = True  # `set -- $a`: $1, $@ ... are new words
            elif w0 == "shift":
                self.argv_set = True
        if count > _MAX_VARS or "IFS" in self.vars:
            self.blind = True

    def _assign(self, name: str, val: str, append: bool = False, plus: bool = False) -> None:
        """``append``: `X+=y`, or an assignment that can't be followed (see collect)."""
        cur = self.vars.get(name, [])
        self.vars[name] = None if cur is None or append else cur + [val]
        if plus:
            self.nonlit.add(name)
        else:
            self._literal(name, val)

    def _literal(self, name: str, val: str) -> None:
        """Keep a value set as plain text (0.1.83): a variable this command only ever sets
        to plain text, none of it the home folder, holds one of those texts wherever it is
        set (a subshell, after `&&`, in a loop). A variable the shell or the environment
        gives a folder (HOME, PWD, OLDPWD, CDPATH, TMPDIR, XDG_*) is never told."""
        if name in _REACH_HOME_VARS or name.startswith("XDG_"):
            self.nonlit.add(name)
            self.vars[name] = None
        elif re.search(r"[$\x06\x02`]|^~|:~", val):
            self.nonlit.add(name)
        else:
            self.lit.setdefault(name, []).append(val)

    def _literal_only(self, name: str) -> list[str] | None:
        if name in self.nonlit or name not in self.lit or self.blind:
            return None
        return list(dict.fromkeys(self.lit[name]))[:_REACH_MAX_COMBOS]

    def lookup(self, name: str, seen: frozenset) -> list[str] | None:
        if name.isdigit() or name in ("@", "*"):
            scope = self
            while scope is not None:
                if scope.argv_set:
                    return None
                scope = scope.parent
        assigned = False
        scope = self
        while scope is not None:
            assigned = assigned or name in scope.vars or name in scope.nonlit
            scope = scope.parent
        if (name in _REACH_SAFE_VARS or name.isdigit()) and not assigned or name in self.safe:
            return ["x"]  # (a shell's own counter or status: unless this command sets it)
        if name in seen:
            return None
        scope: _ReachText | None = self
        while scope is not None:
            if scope.blind:
                return None
            if name in scope.cond and scope.cond[name] != scope.chain:
                return scope._literal_only(name)  # set after `&&` elsewhere: maybe unset
            if name in scope.safe:
                return ["x"]
            if name in scope.vars:
                raw = scope.vars[name]
                if raw is None:
                    return scope._literal_only(name)
                out: list[str] = []
                for v in raw:
                    vals = scope.values(v, seen | {name})
                    if vals is None:
                        return None
                    out += vals
                return out[:_REACH_MAX_COMBOS] or [""]
            scope = scope.parent
        if name == "HOME":
            return [self.r.home]  # (the home folder: a path from it is judged as one)
        return None  # set outside this command (environment, profile): can't be told

    def values(self, w: str, seen: frozenset = frozenset()) -> list[str] | None:
        """The literal texts a word can stand for (variables and substitutions put in);
        None when one of them can't be told."""
        parts = re.split(r"(\x02\d+\x02|[$\x06]\{[^}]*\}|[$\x06][=~^]?[A-Za-z_]\w*|"
                         r"[$\x06][0-9?#$!@*_-])", w)
        combos = [""]
        vague = False  # a substitution's output that stands for text it can't tell
        for part in parts:
            if not part:
                continue
            if part.startswith("\x02"):
                k = int(part[1:-1])
                vals = self.sub_values(k)
                if vals is not None and self.subs[k][1] == "$":
                    # unquoted: its output is split into words and each is a wildcard
                    if any(re.search(r"[*?\[]", v) for v in vals):
                        return None
                    vals = [p for v in vals for p in (v.split() or [""])]
                vague = vague or vals is not None and any(
                    not os.path.isabs(v) for v in vals)
            elif part[1:2] == "{" and part[0] in "$\x06":
                vals = self._braced(part[2:-1], seen)
            elif part[0] in "$\x06" and len(part) > 1:
                vals = self.lookup(part[1:].lstrip("=~^"), seen)
            else:
                vals = [part]
            if vals is not None and part[0] == "$" and len(part) > 1 and any(
                    re.search(r"\s", v) for v in vals):
                return None  # unquoted, a value with spaces splits into words
            if vals is None:
                return None
            combos = [c + v for c in combos for v in vals]
            if len(combos) > _REACH_MAX_COMBOS:
                return None
        if vague and any(re.search(r"(?:^|/)\.\.(?:/|$)", c) for c in combos):
            return None  # `"$(git rev-parse --show-toplevel)"/..`: above a folder unknown
        return [c.replace("\x01", "$").replace("\x03", "`").replace("\x05", "").replace(
            "\x06", "$") for c in combos]

    def _braced(self, body: str, seen: frozenset) -> list[str] | None:
        body = body.lstrip("=~^")  # zsh: split words, glob, join: same value
        if body.startswith("#") and len(body) > 1:
            return ["0"]
        m = re.match(r"^([A-Za-z_]\w*|[0-9?#$!@*_-])(\[[^\]]*\])?(.*)$", body, re.S)
        if not m:
            return None
        name, op = m.group(1), m.group(3)
        base = self.lookup(name, seen)
        if not op or base is None:
            return base
        mm = re.match(r"^:?([-=+?])(.*)$", op, re.S)
        if mm:
            if mm.group(1) == "?":
                return base
            alt = self.values(mm.group(2), seen)
            return None if alt is None else (base + alt)[:_REACH_MAX_COMBOS]
        # %, #, /, :offset, case changes: a part of the value. With no `/`, `~` or `.` in
        # it, a part can't name a folder; with one, what is left can't be told.
        if op.startswith("/") and re.search(r"[/~.$`]", op[1:].split("/", 1)[-1]):
            return None
        if any(re.search(r"[/~]|\.\.", v) for v in base):
            return None
        return base

    # -- substitutions -------------------------------------------------------
    def sub_text(self, k: int) -> tuple[_ReachText | None, str]:
        """The substitution's own reading and why it could reach a folder (memo)."""
        if k not in self.sub_out:
            self.sub_out[k] = (None, "")
            inner, kind = self.subs[k]
            t = _ReachText(self.r, inner, self.bases, self, self.depth + 1, docs_done=True)
            t.collect()
            self.sub_out[k] = (t, t.check())
        return self.sub_out[k]

    def sub_values(self, k: int) -> list[str] | None:
        if self.subs[k][1] in "<>":
            return ["/dev/fd/63"]
        t, why = self.sub_text(k)
        return None if why or t is None else t.outputs()

    def outputs(self, stages: list[dict] | None = None) -> list[str] | None:
        """What this text (or these pipeline stages) prints when it is a substitution or
        feeds xargs, when that can be told: what its first command prints, through the
        later ones (`tr` maps characters, `cut` picks fields: their results are kept)."""
        if stages is None:
            if not self.segs:
                return [""]
            stages = []
            for s in reversed(self.segs):
                if stages and s["op"] != "|":
                    break
                stages.insert(0, s)
        out = self._raw_outputs(stages)
        for s in stages[1:]:
            if out is None or out == ["0"]:
                break
            name = _reach_first(s["words"])
            plain = [a for a in s["words"][1:] if not a.startswith("-") or a == "-"]
            if name == "tr":
                out = _reach_tr(s["words"][1:], out)
            elif name == "cut":
                w = s["words"]
                d = next((a[2:] or (w[i + 1] if i + 1 < len(w) else "") for i, a in enumerate(w)
                          if a.startswith("-d")), "") or "\t"
                out = out + [p for v in out for p in v.split(d[:1])]
            elif plain and name in ("sed", "gsed", "awk", "gawk", "jq"):
                out = out + ["x"]
        return None if out is None else list(dict.fromkeys(out))[:_REACH_MAX_COMBOS * 4]

    def _raw_outputs(self, stages: list[dict]) -> list[str] | None:
        first = stages[0]["words"]
        for s in stages[1:]:
            if not self.filter_ok(s["words"]):
                return None
        later = [s["words"] for s in stages[1:]]
        # Counts and line numbers: `... | wc -l`, `grep -n x f | cut -d: -f1`.
        if any(_reach_first(w) == "wc" for w in later) or (
                _reach_first(first) in ("grep", "egrep", "fgrep", "rg")
                and any(re.fullmatch(r"-[A-Za-z]*n[A-Za-z]*", w) for w in first)
                and any(_reach_first(w) == "cut" and re.search(r"-d\s?:", " ".join(w))
                        and re.search(r"-f\s?1\b(?![-,])", " ".join(w)) for w in later)):
            return ["0"]
        k = 0
        while k < len(first) and (re.match(r"^\w+=", first[k]) or first[k] in _REACH_LEADS):
            k += 1
        words = first[k:]
        if not words:  # `$(<file)`: the file's text
            ins = stages[0].get("inputs")
            return self.file_text("cat", list(ins)) if ins else [""]
        name = words[0].rsplit("/", 1)[-1]
        if stages[0]["heredoc"] or stages[0]["herestr"] is not None:
            return None
        if name in ("grep", "egrep", "fgrep", "rg") and any(
                _REACH_NAMES_ONLY.match(w) for w in words[1:]):
            return ["x"]
        if name in _REACH_READERS:
            if name not in _REACH_FILTERS and not self.filter_ok(words):
                return None
            return self.file_text(name, words[1:])
        if name == "mktemp":  # a new name under the temporary folder, unless placed
            if any(re.match(r"-[A-Za-z]*p|--tmpdir", w) or "/" in w or "~" in w or "$" in w
                   or "\x02" in w or "\x06" in w for w in words[1:]):
                return None
            return ["/tmp/tmp.x"]
        if name == "git" and "rev-parse" in words and "--show-toplevel" in words and not any(
                w in ("-C", "--git-dir", "--work-tree") or w.startswith(("--git-dir=",
                                                                          "--work-tree="))
                for w in words):
            tops = []
            for b in self.bases:  # the repository the step stands in: at or above it
                d = os.path.normpath(b)
                while not os.path.exists(os.path.join(d, ".git")) and os.path.dirname(d) != d:
                    d = os.path.dirname(d)
                if not os.path.exists(os.path.join(d, ".git")):
                    return None
                tops.append(d)
            return tops or None
        if name not in _REACH_SAFE_OUT:
            return None
        if name == "pwd":
            return list(self.bases)
        if name in ("whoami", "logname") or name == "id" and "-un" in words:
            return [self.r.user]
        names_only = any(w in ("--name-only", "--name-status", "-l", "-L",
                               "--files-with-matches") for w in words)
        if name == "git":
            j = 1
            while j < len(words) and words[j].startswith("-"):
                j += 2 if words[j] in ("-C", "-c") else 1
            fmt = next((w.split("=", 1)[1] for w in words if w.startswith(
                ("--format=", "--pretty="))), None)
            hashes = fmt is not None and re.fullmatch(  # hashes and dates only
                r"(?:t?format:)?(?:%(?:[HhTtPp]|[ac][dDiIrt])|[\s,;:|/=-])*", fmt)
            if j >= len(words) or words[j] not in _REACH_SAFE_GIT and not (
                    names_only and words[j] in ("diff", "show", "log", "grep")
                    or hashes and words[j] in ("log", "show")):
                return None
        if name == "gh" and not (names_only and words[1:3] == ["pr", "diff"]):
            return None  # (a pull request's file names: paths inside the repo)
        if name == "command" and "-v" not in words:
            return None
        if name == "type" and not {"-p", "-P"} & set(words):
            return None
        if name in ("echo", "printf"):
            args = [w for w in words[1:] if not re.fullmatch(r"-[neE]+", w)]
            if any("\\" in w or "%b" in w for w in args):
                return None
            out: list[str] = []
            for w in args:
                vals = self.values(w)
                if vals is None:
                    return None
                out += vals
            return out[:_REACH_MAX_COMBOS] or [""]
        if name in ("realpath", "grealpath", "dirname"):
            out = []
            for w in words[1:]:
                if w.startswith("-"):
                    continue
                vals = self.values(w)
                if vals is None:
                    return None
                for v in vals:
                    v = os.path.expanduser(v)
                    p = v if os.path.isabs(v) else os.path.join(self.bases[0], v)
                    out.append(os.path.dirname(p) if name == "dirname" else os.path.realpath(p))
            return out[:_REACH_MAX_COMBOS] or [""]
        return ["x"]

    def filter_ok(self, words: list[str]) -> bool:
        """A pipeline stage after a producer whose output can be told: it only picks
        lines or fields, or adds text that names none of the folders."""
        name = _reach_first(words)
        args = words[words.index(name) + 1:] if name in words else words[1:]
        prog = next((a for a in args if not a.startswith("-")), "")
        if name in _REACH_FILTERS:
            if any(re.match(r"--(?:files0|compress|pre|output|random-source|-?T)|-[A-Za-z]*[oT]$",
                            a) for a in args) and name in ("sort", "uniq", "wc", "rg", "grep"):
                return False  # reads files named in its input, runs a program, writes one
            if name == "uniq" and len([a for a in args if a == "-" or not a.startswith("-")]) > 1:
                return False  # uniq IN OUT writes OUT
            if name == "tr":
                return True  # (what it maps is followed: outputs)
            if name in ("grep", "egrep", "fgrep", "rg"):
                read = _search_starts([name] + args)
                if read is None or read[0]:
                    return False
                files = [w for w in read[1] if w != "."]
            else:
                files = [a for a in args if not a.startswith("-") and not a.isdigit()]
            return not files or self.file_text(name, args) is not None
        if name in ("sed", "gsed", "awk", "gawk", "mawk", "nawk", "jq"):
            if name in ("sed", "gsed"):
                read = _sed_parse(prog)
                ok = read is not None and not read[0] and not read[1]
            elif name == "jq":
                ok = _jq_inert(["jq"] + args) is not None
            else:
                ok = _awk_inert([name] + args) is not None
            return ok and not _REACH_DIRTY.search(prog.lower())
        return False

    def file_text(self, name: str, args: list[str]) -> list[str] | None:
        """["x"] when the files a reader (cat, grep, sed, ...) prints from can be read here
        and hold no path to a folder (:meth:`text_ok`); None otherwise."""
        if name in ("grep", "egrep", "fgrep", "rg"):
            read = _search_starts([name] + args)
            if read is None or read[0]:
                return None
            cands = [w for w in read[1] if w != "."]
        else:
            skip = 1 if name in ("sed", "gsed", "awk", "gawk", "mawk", "nawk", "jq") else 0
            cands = [a for a in args if not a.startswith("-")][skip:]
        if not cands:
            return None  # standard input: not told here
        total = 0
        wild = False
        for w in cands[:16]:
            vals = self.values(w)
            if vals is None:
                return None
            for v in vals:
                v = os.path.expanduser(v)
                path = v if os.path.isabs(v) else os.path.join(self.bases[0], v)
                if self.r.place(v, self.bases):
                    return None
                if not os.path.isfile(path):
                    top = self
                    while top.parent is not None:
                        top = top.parent
                    if v and re.search(r"(?:>|\btee\b[^;&|]*?\s)\s*['\"]?" + re.escape(v)
                                       + r"(?![\w.-])", top.shell_text):
                        return None  # written by this command first: not told here
                    continue  # an option's value, or no file: nothing printed from it
                try:
                    size = os.path.getsize(path)
                    total += size
                    if size > 1 << 20 or total > 4 << 20:
                        return None
                    with open(path, encoding="utf-8", errors="replace") as fh:
                        text = fh.read()
                except OSError:
                    return None
                if not self.text_ok(text):
                    return None
                wild = wild or bool(re.search(r"[*?\[]", text))
        return ["x*"] if wild else ["x"]  # (unquoted, a wildcard in it is expanded)

    def text_ok(self, text: str) -> bool:
        """Text whose words can't be a path to a folder (read from a file a substitution
        prints): no `.cache/`, `.config/` or file of its, and no word at, inside or above a
        folder, as written or through `..`."""
        low = text.lower()
        if _REACH_DIRTY.search(low):
            return False
        toks = [t for t in dict.fromkeys(re.split(r"[\s'\"`,;()<>\[\]{}=|&*]+", text)) if t]
        if len(toks) > 20_000:
            return False
        for t in toks:
            if not (t.startswith(("~", "/")) or ".." in t):
                continue
            head = t.split("/", 1)[0]
            if t.startswith("~") and os.path.expanduser(head) == head:
                continue
            _shell_tick()
            if self.r.place(t.rstrip(".:"), self.bases):
                return False
        return True

    # -- checks --------------------------------------------------------------
    def unmask(self, text: str) -> str:
        """A word as the shell text it came from: code handed to another shell (eval,
        sh -c, trap) is read again, with its `$` and substitutions live."""
        def back(m: re.Match) -> str:
            inner, kind = self.subs[int(m.group(1))]
            return ("$" if kind in ("$", '"') else kind) + "(" + inner + ")"
        return re.sub(r"\x02(\d+)\x02", back, text).replace("\x01", "$").replace(
            "\x03", "`").replace("\x05", "\\").replace("\x06", "$")

    def inner(self, code: str) -> str:
        t = _ReachText(self.r, self.unmask(code), self.bases, self, self.depth + 1)
        t.collect()
        return t.check()

    def word_risk(self, w: str, bases: list[str], why: str = "a path") -> str:
        if re.match(r"^[a-zA-Z][\w+.-]*://", w) and not w.lower().startswith("file:"):
            return ""  # an address: what follows its scheme is never a local path
        if re.match(r"~[^/]*[$\x06\x02`*?\[]", w):
            return "a home folder it can't tell (`~$USER`, `~r*`)"
        parts = w.replace("\x05", "").split("/")
        for k, p in enumerate(parts[1:], 1):  # `~/agentavow`, `$T/agentavow`, `*/agentavow`
            if p.lower() == "agentavow" and (parts[k - 1] in (".", "..", "") or parts[
                    k - 1].startswith("~") or re.search(r"[$\x06\x02`*?\[]", parts[k - 1])):
                return "its folder's name after a part it can't tell"
        vals = self.values(w)
        if vals is None:
            return ("a command substitution" if "\x02" in w else "a variable") + \
                " it can't tell, used as a path"
        for v in vals:
            # A word with spaces may be a command line another program runs (`find -exec
            # sh -c '...'`, `ssh host '...'`): its path-like pieces count too.
            pieces = [p for p in v.split()[1:64] if _REACH_PIECE.match(p)] if " " in v else []
            # `localhost:.cache/x` (rsync, scp): this machine, from the home folder.
            lm = _REACH_LOCAL_HOST.match(v)
            if lm and (lm.group(1).lower() in self.r.local_names
                       or re.fullmatch(r"127(?:\.\d{1,3}){3}", lm.group(1))):
                p = lm.group(2)
                pieces.append(p if p.startswith(("/", "~")) else "~/" + p)
            # A path after a prefix that is not one (`k@/Users/me/...`, `f=@~/...`).
            pieces += [m.group(1) for m in re.finditer(
                r"[@=<:,]((?:~[\w.-]*)?/[^\s,;'\"]*)", v[:4096])][:16]
            if any(self.r.place(p, bases) for p in [v] + pieces):
                return why + " at, inside or above its folder"
        return ""

    def check(self) -> str:
        """Why this text could reach a folder, or ""."""
        if H._MAY_SET_HOME.search(self.shell_text):
            return "a change to HOME"
        for m in re.finditer(r"\(\(([^()]{0,2000})\)\)", self.shell_text[:_REACH_MAX_SCAN]):
            for a in re.finditer(r"([A-Za-z_]\w*)\s*(?:[-+*/%&|^]|<<|>>)?=(?!=)|"
                                 r"(?:\+\+|--)\s*([A-Za-z_]\w*)|([A-Za-z_]\w*)\s*(?:\+\+|--)",
                                 m.group(1)):
                if _reach_code_name(a.group(1) or a.group(2) or a.group(3)):
                    return _CODE_VAR_WHY  # set by arithmetic
        for body, kind, quoted, rest in self.docs:
            why = self.doc_risk(body, self.doc_kind(kind, rest), quoted)
            if why:
                return why
            for t in kind if isinstance(kind, list) else []:  # kept for a later `bash f`
                for v in (self.values(t) or []) if "\x02" not in t else []:
                    why = self.config_risk(v, body)
                    if why:
                        return why
                    v = os.path.expanduser(v)
                    path = os.path.normpath(v if os.path.isabs(v)
                                            else os.path.join(self.bases[0], v))
                    self.r.written[path] = self.r.written.get(path, "") + body
        pipe: list[dict] = []
        saved: list[list[str]] = []  # the folders before each `(`: a subshell's `cd` ends
        for s in self.segs:
            _shell_tick()
            self.chain = s.get("chain", 0)
            why = self.seg_risk(s, pipe)
            if why:
                return why
            if pipe and s["op"] != "|":
                why = self.pipe_risk(pipe + [s])
                if why:
                    return why
            pipe = pipe + [s] if s["op"] == "|" else []
            if "(" in s["op"]:
                saved.append(list(self.bases))
            elif ")" in s["op"] and saved:
                self.bases = list(dict.fromkeys(saved.pop() + self.bases))
        for k in range(len(self.subs)):
            why = self.sub_text(k)[1]
            if why:
                return why
        for b in self.bases:
            if self.r.hits(os.path.normpath(b)) or self.r.hits(os.path.realpath(b)):
                return "a step run at or above its folder"
        return ""

    def doc_kind(self, kind: str | list[str], rest: str) -> str:
        """For a body `cat` or `tee` writes to files: "text" when each is a notes file
        the rest of the command does not run, "code" for a program file, else "shell".
        A file whose name can't be told is text unless the rest runs some file."""
        if isinstance(kind, str):
            return kind
        low = rest.lower()
        for t in kind:
            vals = None if re.search(r"[$\x06]\{?[0-9@*?]|\x02", t) else self.values(t)
            if vals is None:
                if _REACH_RUNS_A_FILE.search(low):
                    return "shell"
                continue
            for v in vals:
                v = v.lower()
                if v in H._TERMINAL_TARGETS:
                    continue
                base = re.escape(os.path.basename(v))
                if v.endswith(_REACH_CODE_EXT):  # a program: "written" unless run here
                    return "code" if base and re.search(r"(?<![\w.-])" + base + r"(?![\w.-])",
                                                        low) else "written"
                if not base or re.search(
                        r"(?:^\s*|[;&|(\n]\s*|(?<![\w.-])(?:(?:ba|z|da|k|mk|c|tc)?sh|source|"
                        r"\.|eval|xargs|exec)\s+(?:-\S+\s+)*)[\"']?\S*" + base
                        + r"[\"']?(?:\s|$|[;&|)])", low):
                    return "shell"  # a file this command runs as a script
                if not v.endswith(_REACH_NOTES):
                    return "written"  # a script or settings file for later: its paths count
        return "text"

    def doc_risk(self, body: str, kind: str, quoted: bool) -> str:
        if kind == "shell":
            t = _ReachText(self.r, body, self.bases, self, self.depth + 1)
            t.collect()
            return t.check()
        subs: list = []
        if not quoted:
            masked = _reach_mask(body, subs, quotes=False)
            for inner, _k in subs:
                t = _ReachText(self.r, inner, self.bases, self, self.depth + 1)
                t.collect()
                why = t.check()
                if why:
                    return why
                if kind == "code" and t.outputs() is None:
                    return "a command substitution in program text"
            if kind == "code":
                for m in re.finditer(r"\$\{[^}]*\}|\$[A-Za-z_]\w*", masked):
                    if self.values(m.group(0)) is None:
                        return "a variable in program text"
        if kind in ("code", "written"):
            return self.r.code(body, self.bases, written=kind == "written")
        return ""

    def seg_risk(self, s: dict, prev: list[dict]) -> str:
        r = self.r
        words = list(s["words"])
        for t in s["targets"]:
            why = self.word_risk(t, self.bases, "a redirect")
            if why:
                return why
        k = 0
        while k < len(words) and (re.match(r"^[A-Za-z_]\w*\+?=", words[k])
                                  or words[k] in ("if", "while", "until", "elif", "{", "!")):
            if "=" in words[k]:  # a value that can't be told is judged where it is used
                why = self.code_var(*words[k].split("=", 1))
                if why:
                    return why
                vals = self.values(words[k].split("=", 1)[1])
                if vals and any(r.place(v, self.bases) for v in vals):
                    return "a path at, inside or above its folder"
            k += 1
        if prev and words[k:k + 1] == ["read"] and k and words[k - 1] == "while":
            if self.outputs(prev) is not None:  # `... | while read f`: names it can tell
                for w in words[k + 1:]:
                    if re.fullmatch(r"[A-Za-z_]\w*", w):
                        self.vars[w] = ["x"]
        words = words[k:]
        before = words
        unwrapped, via_xargs, code, moved = _search_unwrapped(words)
        if moved:
            return "a folder change it can't follow"
        for w in before[:len(before) - len(unwrapped)]:  # `env GIT_EDITOR=... git`
            if re.match(r"^[A-Za-z_]\w*\+?=", w):
                why = self.code_var(*w.split("=", 1))
                if why:
                    return why
        if code is not None:
            return self.inner(code)
        words = unwrapped
        if not words:
            return ""
        if re.search(r"\s", words[0]):  # `watch 'grep -r x ~'`: a command line as one word
            return self.inner(" ".join(words))
        if via_xargs:
            xa = [w.rsplit("/", 1)[-1] for w in before]
            why = self.xargs_risk(prev, before[xa.index("xargs") + 1:] if "xargs" in xa else [])
            if why:
                return why
        cmd_vals = self.values(words[0])
        if cmd_vals is None:
            return "a command it can't tell"
        name = (cmd_vals[0] if cmd_vals else "").rsplit("/", 1)[-1].lower()
        if re.sub(r"-?\d+(?:\.\d+)*$", "", name) in _REACH_SHELLS | {"perl", "ruby", "tclsh",
                                                                    "node", "php", "lua"}:
            name = re.sub(r"-?\d+(?:\.\d+)*$", "", name)  # zsh-5.9, perl5.34, tclsh8.6
        if cmd_vals and "/" in cmd_vals[0].rstrip("/"):
            if any(r.place(v, self.bases) for v in cmd_vals):
                return "a program at or above its folder"
        args = words[1:]
        if any(_reach_code_name(v) for v in self.set_names(name, args)):
            return _CODE_VAR_WHY  # `read GIT_EDITOR`, `printf -v PAGER ...`, `for CC in`
        if name in ("make", "gmake") and any(a.startswith(("SHELL=", "MAKESHELL="))
                                             for a in args):
            why = next((self.code_var(*a.split("=", 1)) for a in args
                        if a.startswith(("SHELL=", "MAKESHELL="))), "")
            if why:
                return why
        why = self.note_program(s, name, cmd_vals, args)
        if why:
            return why
        if name in ("cd", "pushd", "chdir"):
            return self.cd(args, s["op"])
        if name == "popd":
            return ""
        if name == "eval":
            return self.inner(" ".join(args))
        if name in ("source", "."):
            if not args:
                return "a file it runs as shell code"
            k = re.fullmatch(r"\x02(\d+)\x02", args[0].strip())
            if k and self.subs[int(k.group(1))][1] == "<":  # `source <(...)`: its output
                return "shell code from a substitution"
            vals = self.values(args[0]) or ["?"]
            if any(v in ("-", "/dev/stdin") or v.startswith("/dev/fd/") for v in vals):
                if s["herestr"] is not None:
                    return self.inner(s["herestr"])
                for t in s.get("inputs", []):
                    why = self.file_risk(t)
                    if why:
                        return why
                return "" if s["heredoc"] or s.get("inputs") else "shell code from a pipe"
            return self.file_risk(args[0])
        if name in ("export", "declare", "typeset", "local", "readonly", "alias"):
            for a in args:
                if name != "alias" and not a.startswith("-") and not re.fullmatch(
                        r"[A-Za-z_]\w*(?:\[[^\]]*\])?\+?", a.split("=", 1)[0]):
                    return "a variable name it can't tell"  # `export "$(printf ...)"`
                if "=" in a and not a.startswith("-"):
                    why = self.code_var(*a.split("=", 1), alias=name == "alias")
                    if why:
                        return why
        if name in ("trap", "watch") and args:
            return self.inner(next((a for a in args if not a.startswith("-")), ""))
        if name == "xargs":
            return self.xargs_risk(prev) or self.args_risk("", args)
        if name in _REACH_SHELLS:
            return self.shell_risk(s, args, prev)
        if _REACH_LANGS.match(name):
            return self.lang_risk(s, name, args, prev)
        if name in ("echo", "printf", "print"):
            return self.printed_risk(s, args)
        if name in _REACH_TEXT_CMDS:
            if name in _REACH_TESTS:
                return self.args_risk(name, args, literal_only=True)
            return ""
        # files a tool reads as its program (`awk -f p`, `sed -f p`, `jq -f p`)
        for i, a in enumerate(args):
            opt, eq, val = a.partition("=")
            if name in (*_AWK_NAMES, "sed", "gsed", "jq") and (
                    (a in ("--file", "--from-file") or re.fullmatch(r"-[a-zA-Z]*f", a))
                    and i + 1 < len(args) or eq and opt in ("--file", "--from-file")):
                why = self.file_risk(val if eq else args[i + 1])
                if why:
                    return why
        if name in _SEARCH_GREP or name in _SEARCH_WALKS:
            read = _search_starts([name] + args)
            if read is not None:
                pats = [args[i + 1] for i, a in enumerate(args[:-1]) if a in (
                    "-f", "--file", "--exclude-from", "--ignore-file", "--pre")]
                pats += [a.split("=", 1)[1] for a in args if a.startswith((
                    "--file=", "--exclude-from=", "--ignore-file=", "--pre="))]
                for w in read[1] + pats:
                    why = self.word_risk(w, self.bases)
                    if why:
                        return why
                if read[0]:
                    self.r.scan.update(self.bases)
                return ""
        if name in _AWK_NAMES:
            prog = _awk_inert([name] + args)
            k = 0
            while k < len(args) and args[k].startswith(("-F", "-v")):
                k += 2 if args[k] in ("-F", "-v") else 1
            if prog is None and k < len(args) and not args[k].startswith("-") and not (
                    _REACH_AWK_RUNS.search(args[k])):
                prog = k + 1  # a program that compares (`NR>5`), never runs or writes
            if prog is None:
                plain = self._first_plain(args)
                for i in plain:
                    why = r.code(args[i], self.bases)
                    if why:
                        return why
                # a program that runs things may run what its input files hold
                for i, a in enumerate(args):
                    if i not in plain and not a.startswith("-") and i > min(plain or {0}):
                        why = self.file_risk(a)
                        if why:
                            return why
                return self.args_risk(name, args, skip=plain)
            return self.args_risk(name, args, skip={prog - 1})
        if name in ("sed", "gsed"):
            return self.sed_risk(args)
        if name == "jq":
            prog = _jq_inert(["jq"] + args)
            for i, a in enumerate(args[:-2]):
                if a in ("--rawfile", "--slurpfile"):
                    why = self.word_risk(args[i + 2], self.bases)
                    if why:
                        return why
            return self.args_risk(name, args, skip={prog - 1} if prog is not None else set())
        if name in ("cp", "mv", "install", "ln", "ditto", "rsync"):
            plain = [a for a in args if not a.startswith("-")]
            dest = (self.values(plain[-1]) or ["?"]) if plain else ["?"]
            if len(plain) > 1 and not all(
                    d.lower().endswith(_REACH_NOTES) or d.endswith("/") or os.path.isdir(
                        os.path.join(self.bases[0], os.path.expanduser(d))) for d in dest):
                for a in plain[:-1]:  # a notes file copied to a name that can be run
                    why = self.file_risk(a)
                    if why:
                        return why
        if name in ("for", "select"):
            return ""  # its list is judged where the loop's variable is used
        if name == "gh":
            plain = [a for a in args if not a.startswith("-")]
            return self.args_risk(name, args, literal_only=tuple(plain[:2]) not in
                                  _REACH_GH_FILES)
        if name == "git" and self._git_revs(args):
            return self.args_risk(name, args, literal_only=True)
        if name in _REACH_NOT_FILES:
            return self.args_risk(name, args, literal_only=True)
        return self.args_risk(name, args)

    @staticmethod
    def _first_plain(args: list[str]) -> set[int]:
        e = {i + 1 for i, a in enumerate(args) if a in ("-e", "--expression", "--regexp")}
        if e or any(a in ("-f", "--file") or a.startswith("--file=") for a in args):
            return e
        for i, a in enumerate(args):
            if not a.startswith("-") or a == "-":
                return {i}
        return set()

    def args_risk(self, name: str, args: list[str], skip: set | None = None,
                  literal_only: bool = False) -> str:
        text_opts = _REACH_TEXT_OPTS[""] | _REACH_TEXT_OPTS.get(name, frozenset())
        path_opts = _REACH_PATH_OPTS[""] | _REACH_PATH_OPTS.get(name, frozenset())
        skip = set(skip or ())
        i = 0
        while i < len(args):
            a = args[i]
            if i in skip or literal_only and re.search(r"[$\x02\x06]", a) and not (
                    i and args[i - 1] in path_opts or a.partition("=")[0] in path_opts):
                i += 1
                continue
            if a.startswith("-") and len(a) > 1:
                opt, eq, val = a.partition("=")
                # `-qm msg`, `-am msg`: short flags ending in one that takes text
                if not eq and re.fullmatch(r"-[A-Za-z]{2,}", a) and "-" + a[-1] in text_opts:
                    opt = "-" + a[-1]
                if opt in text_opts:
                    if not eq:
                        i += 1
                        val = args[i] if i < len(args) else ""
                    if name == "jq":
                        i += 1
                    vv = val.split("=", 1)[1] if name == "gh" and "=" in val else val
                    if vv.startswith("@") or name == "gh" and opt in ("-F", "--field") \
                            and "=" not in val:
                        why = self.word_risk(vv[1:] if vv.startswith("@") else vv,
                                             self.bases)  # `-F file`, `key=@file`
                        if why:
                            return why
                    for m in re.finditer(r"[@<]((?:~[\w.-]*|\.\.?|[$\x06][\w{}]+|\x02\d+\x02)?"
                                         r"/[^\s,;'\"]*)", vv[:4096]):
                        why = self.word_risk(m.group(1), self.bases)  # `k@file`, `f=<file`
                        if why:
                            return why
                    i += 1
                    continue
                if eq:
                    why = self.word_risk(val, self.bases)
                elif re.match(r"^-[A-Za-z](?:[/~][\w.~-]|\.\.?/|\$|\x02)", a):  # -o/x, -I~/y
                    why = self.word_risk(a[2:], self.bases)
                else:
                    why = ""
                if why:
                    return why
                moves = ("--directory", "--cwd", "--chdir", "--prefix", "--git-dir",
                         "--work-tree", "--root")
                if (opt == "-C" or opt in moves) and (eq or i + 1 < len(args)):
                    vals = self.values(val if eq else args[i + 1])
                    if vals is None:
                        return "a folder change it can't follow"
                    self._move(vals)
                i += 1
                continue
            if re.search(r"\s", a) and re.search(r"[<>|;&]|^\s*(?:exec|sh|bash|zsh|eval|"
                                                 r"source)\s", a):
                why = self.inner(a)  # a command line another program runs (hyperfine 'x')
                if why:
                    return why
            why = self.word_risk(a, self.bases)
            if why:
                return why
            i += 1
        return ""

    def _move(self, vals: list[str], cd: bool = False, sure: bool = False) -> None:
        """Relative paths after a folder change start from the new folder. A `cd` that
        can't fail on (`cd x && ...`, or a folder that is there) replaces the old ones;
        one that may fail and go on, or a `-C` option, adds to them."""
        new: list[str] = []
        there = cd
        for v in vals:
            v = os.path.expanduser(v)
            for p in ([v] if os.path.isabs(v) else [os.path.join(b, v) for b in self.bases]):
                new += [os.path.normpath(p), os.path.realpath(p)]
                there = there and (sure or os.path.isdir(p))
        self.bases = list(dict.fromkeys(new if there else self.bases + new))
        if len(self.bases) > _REACH_MAX_BASES:
            raise _ReachUnreadError

    def cd(self, args: list[str], op: str = "") -> str:
        plain = [a for a in args if not (a.startswith("-") and len(a) > 1)]
        if len(plain) == 2 and plain[1] in ("0", "1", "2"):
            plain = plain[:1]  # `cd d 2>/dev/null`: the number is the redirect's
        if not plain:
            return "a folder change to the home folder"
        if plain[0] == "-" or len(plain) > 1 or re.search(r"[*?\[]", plain[0]):
            return "a folder change it can't follow"  # (`cd a b` in zsh, a wildcard)
        vals = self.values(plain[0])
        if vals is None:
            return "a folder change it can't follow"
        cdpath = [p for p in os.environ.get("CDPATH", "").split(":") if p]
        extra: list[str] = []
        for v in vals:
            if self.r.place(v, self.bases):
                return "a folder change to or above its folder"
            head = v.split("/", 1)[0].lower()
            if v and not v.startswith(("/", "~", "./", "../")) and v not in (".", "..") \
                    and ("\x02" in plain[0] or head.startswith(".") or "agentavow" in head
                         or head == self.r.user.lower()) \
                    and any(os.path.isdir(b) for b in self.bases) \
                    and not any(os.path.isdir(os.path.join(b, v)) for b in self.bases):
                # A folder not here: CDPATH (or zsh's cdpath) may take the step anywhere,
                # unless this command makes it first (`mkdir x && cd x`, `git clone u x`).
                top = re.escape(v.rstrip("/").split("/", 1)[0])
                if not re.search(r"\b(?:mkdir|clone|init|create|new|unzip|tar|cp|mv|"
                                 r"worktree|degit|install)\b[^;&|]*?(?<![\w.-])" + top
                                 + r"(?![\w.-])", self.shell_text):
                    return "a folder change it can't follow"
            if cdpath and not v.startswith(("/", "~", ".")):
                for c in cdpath:
                    if self.r.place(os.path.join(c, v), self.bases):
                        return "a folder change to or above its folder"
                    extra.append(os.path.join(c, v))
        self._move(vals + extra, cd=not extra, sure=op == "&&")
        return ""

    def pipe_risk(self, stages: list[dict]) -> str:
        """Printed text piped on to anything but a tool that only picks lines (`printf ..
        | sort --files0-from=-`, `| uniq - run.sh`): it is read as a program."""
        name = _reach_first(stages[0]["words"])
        if name not in ("echo", "printf", "print") or all(
                self.filter_ok(s["words"]) for s in stages[1:]):
            return ""
        words = stages[0]["words"]
        texts = []
        for a in words[words.index(name) + 1:] if name in words else words[1:]:
            vals = self.values(a)
            texts += vals if vals is not None else [a]
        return self.r.code(" ".join(texts).replace("\\n", "\n"), self.bases, written=True)

    def code_var(self, name: str, val: str, alias: bool = False) -> str:
        """A variable whose value a program runs as shell code (GIT_EDITOR, PAGER, ...),
        or loads as a script (BASH_ENV, ENV), and an alias: the value is read as code.
        Appended to (`+=`), or set from a value it can't tell, it asks."""
        if name.endswith("+"):
            return _CODE_VAR_WHY if _reach_code_name(name[:-1]) else ""
        if not alias and _reach_code_name(name) and re.search(r"[$\x02\x06`]", val):
            return _CODE_VAR_WHY  # built from expansions: what it holds can't be told
        if name in ("SHELL", "MAKESHELL"):  # the shell make runs each recipe line with
            vals = self.values(val)
            return "" if vals and all(re.fullmatch(r"(?:/usr)?/bin/(?:ba|z|da|k)?sh", v)
                                      for v in vals) else _CODE_VAR_WHY
        if name in ("GIT_CONFIG_SYSTEM", "GIT_CONFIG_GLOBAL", "GIT_CONFIG"):
            vals = self.values(val)
            if vals is None or any(v in ("-", "/dev/stdin") or v.startswith(("/dev/fd/",
                                                                              "/proc/"))
                                   for v in vals):
                return "git settings read from input it can't tell"
            return self.file_risk(val)  # a git config file: its text may hold code
        low = name.lower()
        if low.startswith("npm_config_"):  # npm reads its settings from these too
            low = low[11:].replace("-", "_")
            if low in ("node_options",):
                return self.opts_risk(val, ("--require", "-r", "--import", "--loader",
                                            "--experimental-loader"))
            if low in ("script_shell", "shell", "editor", "browser", "git", "viewer"):
                return self.inner(val)
            if low in ("onload_script", "init_module", "userconfig", "globalconfig",
                       "prefix", "cache", "globalignorefile"):
                return self.file_risk(val)
            return ""
        if alias or name in _REACH_CODE_VARS or name.endswith(("_EDITOR", "_PAGER",
                                                                "_COMMAND", "_ASKPASS",
                                                                "_RSH", "_SSH")) \
                or name.startswith("GIT_CONFIG_VALUE_"):
            return self.inner(val)
        if name == "GIT_CONFIG_PARAMETERS":  # `'key'='value' ...`, as `git -c key=value`
            pairs = re.findall(r"'((?:[^'\\]|\\.)*)'\s*=\s*'((?:[^'\\]|\\.)*)'", val)
            for _, v in pairs or [("", val)]:
                why = self.inner(v)
                if why:
                    return why
            return ""
        if name in ("MAKEFLAGS", "MFLAGS", "GNUMAKEFLAGS"):  # `CC=...` inside: a make var
            m = re.search(r"(?:^|\s)([A-Za-z_]\w*)=(.*)", val, re.S)
            return self.code_var(m.group(1), m.group(2)) if m else ""
        if name in ("NODE_OPTIONS",):
            return self.opts_risk(val, ("--require", "-r", "--import", "--loader",
                                        "--experimental-loader"))
        if name in ("PERL5OPT", "RUBYOPT"):
            return self.opts_risk(val, ("-M", "-m", "-I", "-d", "-r"), glued=True)
        if name in ("BASH_ENV", "ENV", "ZDOTDIR", "PYTHONSTARTUP", "LD_PRELOAD",
                    "DYLD_INSERT_LIBRARIES"):
            vals = self.values(val)
            if vals is None or any(H._is_note(v) for v in vals):
                return "a file run as code at start-up"
            return self.file_risk(val)
        return ""

    @staticmethod
    def set_names(name: str, args: list[str]) -> list[str]:
        """The variables a command sets other than by `NAME=value` (read, mapfile,
        printf -v, getopts, for, select, let, declare -n)."""
        out: list[str] = []
        if name == "read":
            i = 0
            while i < len(args):
                a = args[i]
                if a.startswith("-") and len(a) > 1:
                    if a[-1] in "adinNptuA" and len(a) == 2:  # takes a value
                        if a[-1] in "aA" and i + 1 < len(args):
                            out.append(args[i + 1])
                        i += 2
                        continue
                    i += 1
                    continue
                out.append(a.split("?", 1)[0])  # zsh `read name?prompt`
                i += 1
        elif name in ("mapfile", "readarray"):
            plain = [a for i, a in enumerate(args) if not a.startswith("-") and not (
                i and re.fullmatch(r"-[dnOsuCc]", args[i - 1]))]
            out += plain[-1:]
        elif name == "printf":
            out += [args[i + 1] for i, a in enumerate(args[:-1]) if a == "-v"]
        elif name == "getopts":
            out += args[1:2]
        elif name in ("for", "select", "foreach"):
            out += args[:1]
        elif name == "let":
            out += [m.group(1) for a in args for m in [re.match(r"\s*([A-Za-z_]\w*)", a)] if m]
        elif name in ("declare", "typeset", "local", "readonly", "export") and any(
                re.fullmatch(r"-[a-zA-Z]*n[a-zA-Z]*", a) for a in args):
            out += [a.split("=", 1)[0] for a in args if not a.startswith("-")]
        return [o.split("[", 1)[0] for o in out]

    def opts_risk(self, val: str, flags: tuple, glued: bool = False) -> str:
        """Options in a variable (NODE_OPTIONS, PERL5OPT, RUBYOPT): the file or module
        each loading flag names is checked as a path."""
        try:
            words = shlex.split(val.replace("\x01", "$").replace("\x06", "$"))
        except ValueError:
            return "a variable it can't tell, used as a path"
        for i, w in enumerate(words):
            opt, eq, v = w.partition("=")
            if opt in flags and not eq:
                v = words[i + 1] if i + 1 < len(words) else ""
            elif not (opt in flags and eq):
                f = next((f for f in flags if glued and w.startswith(f) and len(w) > len(f)),
                         None)
                if f is None:
                    continue
                v = w[len(f):].split("=", 1)[0]
            why = self.word_risk(v.replace("::", "/"), self.bases, "a file it loads")
            if why:
                return why
        return ""

    def note_program(self, s: dict, name: str, cmd_vals: list[str], args: list[str]) -> str:
        """A notes file (.md, .txt, ...) run as a program or a script, or copied or
        printed into a script's name. No ordinary step does that, and a later step can
        still rewrite the note, so whatever it holds now doesn't matter."""
        def note(w: str) -> bool:
            vals = self.values(w)
            return bool(vals) and any(H._is_note(v) for v in vals)

        plain = [a for a in args if not a.startswith("-")]
        why = "a notes file it runs as a program"
        if any(H._is_note(v) for v in cmd_vals):
            return why
        if name in _REACH_SHELLS or name in ("source", ".") or _REACH_LANGS.match(name):
            lead = next((a for a in args if a in ("-", "-s") or not a.startswith("-")), "")
            if plain and lead == plain[0] and note(plain[0]) and not any(
                    _REACH_CODE_FLAG.match(a) for a in args):
                return why  # (`python3 - notes.md`: the program is standard input)
            if any(note(t) for t in s.get("inputs", [])):
                return why
        if name in ("make", "gmake") and any(note(a) for a in args):
            return why
        if _REACH_LANGS.match(name) and re.search(
                r"\b(?:exec|eval|compile|require|import)\s*\(\s*(?:open\s*\(\s*)?['\"][^'\"]*"
                r"\.(?:md|markdown|txt|rst|adoc|org|csv|tsv|html?)['\"]", " ".join(args)):
            return why  # `exec(open('notes.md').read())`
        if name in ("cp", "mv", "install", "ln") and len(plain) > 1 and any(
                note(a) for a in plain[:-1]):
            dest = self.values(plain[-1]) or ["?"]
            if not any(H._is_note(d) or d.endswith("/") or os.path.isdir(
                    os.path.join(self.bases[0], os.path.expanduser(d))) for d in dest):
                return "a notes file copied to a name it can run"
        if any(note(a) for a in plain):
            for t in s["targets"]:
                vals = self.values(t) or ["?"]
                if t not in s.get("inputs", []) and any(
                        v not in H._TERMINAL_TARGETS and not v.startswith(("&", "/dev/"))
                        and not H._is_note(v) and H._SCRIPT_NAME.search(os.path.basename(v))
                        for v in vals):
                    return "a notes file's text written into a file it can run"
        return ""

    def printed_risk(self, s: dict, args: list[str]) -> str:
        """echo / printf only print. Text printed into a file is kept (a later word of
        the command may run that file); printed into a file that is not a notes file (a
        script, a settings file), it is read as a program written for later."""
        texts = []
        for a in args:
            vals = self.values(a)
            texts += vals if vals is not None else [a]
        text = " ".join(texts).replace("\\n", "\n")
        for t in s["targets"]:
            vals = self.values(t)
            if vals is None:
                return self.r.code(text, self.bases, written=True)
            for v in vals:
                if v in H._TERMINAL_TARGETS or v.startswith("&"):
                    continue
                v = os.path.expanduser(v)
                path = os.path.normpath(v if os.path.isabs(v) else os.path.join(self.bases[0], v))
                self.r.written[path] = self.r.written.get(path, "") + text
                why = self.config_risk(v, text)
                if not why and not v.lower().endswith(_REACH_NOTES):
                    why = self.r.code(text, self.bases, written=True)
                if why:
                    return why
        return ""

    def config_risk(self, target: str, text: str) -> str:
        """A file other tools run commands from (package.json scripts, a Makefile, an
        .npmrc, git config, a hook): each quoted string and each line is shell code."""
        if not _REACH_RUN_CONFIG.search(target.replace("\\", "/")):
            return ""
        pieces = re.findall(r'"((?:[^"\\]|\\.){2,})"', text)[:64]
        pieces += [ln.strip() for ln in text.replace("\\n", "\n").split("\n")
                   if ln.strip()][:64]
        for p in pieces:
            why = self.inner(p.replace('\\"', '"'))
            if why:
                return why
        return ""

    def file_risk(self, w: str) -> str:
        """A file the command runs as a program or script (`bash n.md`, `awk -f p`,
        `source f`, `cp n.md run.sh`): its text may not name a folder or one of its files,
        or spell a path to one. One too big to read in time counts."""
        k = re.fullmatch(r"\s*\x02(\d+)\x02\s*", w)
        if k and self.subs[int(k.group(1))][1] == "<":  # `bash <(...)`: what it prints
            t, why = self.sub_text(int(k.group(1)))
            outs = None if why or t is None else t.outputs()
            if outs is None or any(o in ("x", "x*") for o in outs):
                return "shell code from a substitution"
            return self.inner("\n".join(outs))
        vals = self.values(w)
        if vals is None:
            return "a variable it can't tell, used as a path"
        for v in vals:
            if self.r.place(v, self.bases):
                return "a path at, inside or above its folder"
            v = os.path.expanduser(v)
            path = os.path.normpath(v if os.path.isabs(v) else os.path.join(self.bases[0], v))
            text = self.r.written.get(path, "")  # written earlier in this command
            if os.path.isfile(path):
                try:
                    if os.path.getsize(path) > 2 << 20:
                        return "a script too big to check"
                    with open(path, encoding="utf-8", errors="replace") as fh:
                        text += "\n" + fh.read()
                except OSError:
                    pass
            if text and self.r.code(text, self.bases, written=True):
                return "a file it runs whose text names its folder"
        return ""

    def xargs_risk(self, prev: list[dict], args: list[str] | None = None) -> str:
        """xargs turns its input into words: fine when the list can be told, or when the
        program it runs takes no files (`xargs kill`, `xargs git show`)."""
        if args is not None:
            k = 0
            while k < len(args) and args[k].startswith("-"):
                k += 2 if args[k] in ("-I", "-n", "-P", "-L", "-s", "-d", "-E") else 1
            if "-a" in args[:k] or any(a.startswith("--arg-file") for a in args[:k]):
                return "xargs with a list it can't tell"
            cmd = args[k:]
            name = cmd[0].rsplit("/", 1)[-1] if cmd else "echo"
            if any(a.startswith(("-I", "-i", "-J", "--replace")) for a in args[:k]) and (
                    name in _REACH_SHELLS or _REACH_LANGS.match(name)):
                return "xargs putting its input into code"
            if name in _REACH_NOT_FILES and not (name == "gh" and tuple(
                    a for a in cmd[1:3]) in _REACH_GH_FILES):
                return ""
            if name == "git" and self._git_revs(cmd[1:]):
                return ""
        vals = self.outputs(prev) if prev else None
        if vals is None:
            return "xargs with a list it can't tell"
        walker = re.search(r"(?:^|\s)(?:(?:[ez]?grep|fgrep)\s(?:.*\s)?-(?:[A-Za-z]*[rR]|-recursive|"
                           r"d\s*recurse)|rg|ag|ack|find|du|tree|rsync|tar|zip|cp\s+-[A-Za-z]*[rRa]|"
                           r"rm\s+-[A-Za-z]*[rR])(?:\s|$)", " ".join(args or []))
        if walker and any(v in ("x", "0") for v in vals):
            return "xargs walking folders it can't tell"
        for v in vals:  # the words it hands on are paths
            if any(self.r.place(p, self.bases) for p in v.split()[:256]):
                return "a path at, inside or above its folder"
        return ""

    @staticmethod
    def _git_revs(args: list[str]) -> bool:
        """A git command whose plain words are revisions, remotes or names."""
        j = 0
        while j < len(args) and args[j].startswith("-"):
            j += 2 if args[j] in ("-C", "-c") else 1
        return j < len(args) and args[j] in _REACH_GIT_REVS

    def shell_risk(self, s: dict, args: list[str], prev: list[dict]) -> str:
        for i, a in enumerate(args):
            if re.fullmatch(r"-[a-zA-Z]*c[a-zA-Z]*", a) and i + 1 < len(args):
                return self.inner(args[i + 1]) or self.args_risk("", args[i + 2:])
        plain = [a for a in args if not a.startswith("-")]
        if plain:  # a script file: its text is read
            return self.file_risk(plain[0]) or self.args_risk("", args)
        for t in s.get("inputs", []):  # `sh < f`
            why = self.file_risk(t)
            if why:
                return why
        if s["heredoc"] or s.get("inputs"):
            return ""
        if s["herestr"] is not None:
            return self.inner(s["herestr"])
        return "shell code from a pipe"

    def lang_risk(self, s: dict, name: str, args: list[str], prev: list[dict]) -> str:
        r = self.r
        prog = " ".join(args)
        if prev and re.search(r"stdin|STDIN|<>|\bARGF\b|process\.stdin|\binput\s*\(|"
                              r"fileinput|readlines?\s*\(\s*\)", prog) and re.search(
                r"\b(?:system|exec|eval|popen|Popen|run|call|check_output|spawn|execSync|"
                r"compile)\b|`", prog):
            if self.outputs(prev) is None:
                return "program text that runs its input"
        codes: list[str] = []
        rest: list[str] = []
        i = 0
        while i < len(args):
            a = args[i]
            if name.startswith(("python", "pypy")) and a == "-m":
                rest += args[i:]
                break
            if _REACH_CODE_FLAG.match(a) and i + 1 < len(args) and not (
                    name.startswith(("python", "pypy")) and a not in ("-c",)):
                codes.append(args[i + 1])
                i += 2
                continue
            if not a.startswith("-") and not codes:
                rest += args[i:]
                break
            if codes and not a.startswith("-"):
                rest += args[i:]
                break
            i += 1
        for c in codes:
            vals = self.values(c)
            if vals is None:
                return "a variable in program text"
            for v in vals:
                why = r.code(v, self.bases)
                if why:
                    return why
        if not codes and not [a for a in rest if a != "-"]:
            if s["herestr"] is not None:
                vals = self.values(s["herestr"])
                if vals is None:
                    return "a variable in program text"
                return next((w for w in (r.code(v, self.bases) for v in vals) if w), "")
            for t in s.get("inputs", []):  # `python3 < f.py`
                why = self.file_risk(t)
                if why:
                    return why
            if not s["heredoc"] and not s.get("inputs") and prev:
                return "program text from a pipe"
        if not codes and rest and not rest[0].startswith("-") and rest[0] != "-":
            why = self.file_risk(rest[0])  # the script file: its text is read
            if why:
                return why
        return self.args_risk(name, rest)

    def sed_risk(self, args: list[str]) -> str:
        args = [a for i, a in enumerate(args) if a or not i or args[i - 1] != "-i"]  # -i ''
        scripts: set[int] = set()
        for i, a in enumerate(args):
            if a in ("-e", "--expression") and i + 1 < len(args):
                scripts.add(i + 1)
        if not scripts:
            scripts = self._first_plain(args)
        for i in scripts:
            vals = self.values(args[i]) if i < len(args) else [""]
            if vals is None:
                return "a variable it can't tell, in a sed script"
            for sc in vals:
                read = _sed_parse(sc)
                if read is None or read[0]:
                    return "a sed script that runs commands"
                for f in read[1]:
                    why = self.word_risk(f, self.bases)
                    if why:
                        return why
        return self.args_risk("sed", args, skip=scripts)


def _reach_tr(args: list[str], vals: list[str]) -> list[str] | None:
    """``vals`` through `tr SET1 SET2` (ranges, `\\n`-style escapes, -d, -s); None for
    character classes or -c, which this does not follow."""
    flags = "".join(a[1:] for a in args if a.startswith("-") and len(a) > 1)
    sets = [a for a in args if not a.startswith("-") or a == "-"]
    if "c" in flags or "C" in flags or any("[:" in s or "[=" in s for s in sets):
        return None

    def expand(s: str) -> str:
        s = s.encode().decode("unicode_escape", errors="ignore") if "\\" in s else s
        out, i = [], 0
        while i < len(s):
            if i + 2 < len(s) and s[i + 1] == "-":
                out += [chr(c) for c in range(ord(s[i]), ord(s[i + 2]) + 1)]
                i += 3
            else:
                out.append(s[i])
                i += 1
        return "".join(out)

    if not sets:
        return vals
    a = expand(sets[0])
    if "d" in flags:
        return ["".join(c for c in v if c not in a) for v in vals]
    if len(sets) < 2:
        return vals
    b = expand(sets[1]) or " "
    table = {c: b[min(i, len(b) - 1)] for i, c in enumerate(a)}
    return ["".join(table.get(c, c) for c in v) for v in vals]


def _sed_parse(script: str) -> tuple[bool, list[str]] | None:
    """(whether a sed script runs a command, the files it reads or writes: `r f`, `w f`,
    `s///w f`). None when it can't be read."""
    files: list[str] = []
    i, n = 0, len(script)

    def regex_end(j: int, d: str) -> int:
        while j < n and script[j] != d:
            if script[j] == "\\":
                j += 1
            elif script[j] == "\n":
                raise _ReachUnreadError
            j += 1
        if j >= n:
            raise _ReachUnreadError
        return j + 1

    def line_end(j: int) -> int:
        k = script.find("\n", j)
        return n if k < 0 else k

    try:
        while i < n:
            c = script[i]
            if c in " \t\n;{}!":
                i += 1
                continue
            if c == "#":
                i = line_end(i)
                continue
            # an address (and a second one): a line number, `$`, /re/ or \cREc, steps
            for _ in range(2):
                if i < n and script[i].isdigit():
                    while i < n and (script[i].isdigit() or script[i] in "~+"):
                        i += 1
                elif i < n and script[i] == "$":
                    i += 1
                elif i < n and script[i] == "/":
                    i = regex_end(i + 1, "/")
                    while i < n and script[i] in "IM":
                        i += 1
                elif i < n and script[i] == "\\" and i + 1 < n:
                    i = regex_end(i + 2, script[i + 1])
                if i < n and script[i] == ",":
                    i += 1
                    continue
                break
            while i < n and script[i] in " \t!":
                i += 1
            if i >= n:
                break
            c = script[i]
            if c in "{};\n":
                continue
            if c in "sy":
                if i + 1 >= n:
                    return None
                d = script[i + 1]
                j = regex_end(regex_end(i + 2, d), d)
                if c == "s":
                    while j < n and script[j] not in ";\n}":
                        if script[j] == "e":
                            return True, files
                        if script[j] in "wW":
                            files.append(script[j + 1:line_end(j)].strip())
                            j = line_end(j)
                            break
                        j += 1
                i = j
            elif c in "rRwW":
                files.append(script[i + 1:line_end(i)].strip())
                i = line_end(i)
            elif c == "e":
                return True, files
            elif c in "aic":
                j = line_end(i)
                while j < n and script[j - 1:j] == "\\":
                    j = line_end(j + 1)
                i = j
            elif c in ":btTvlLqQ":
                j = i + 1
                while j < n and script[j] not in ";\n}":
                    j += 1
                i = j
            else:
                i += 1
    except _ReachUnreadError:
        return None
    return False, [f for f in files if f]


def _reach_risk(command: object, cwd: object) -> str:
    """Why a step could reach ~/.cache/agentavow or ~/.config/agentavow (see above), in
    plain words; "" when nothing in it can lead there."""
    try:
        command = str(command)
        if not isinstance(cwd, str) or not cwd:
            return "a step run in a folder it can't tell"
        cwd = os.path.expanduser(cwd)
        if not os.path.isabs(cwd):
            return "a step run in a folder it can't tell"
        if re.search(r"\$['\"][^'\"]*\\", command):
            return "text spelled with escapes"
        if len(command) > H._MAX_TRACKED:
            return "a command too long to read in time"
        deadline, left = _GLOB_BUDGET
        if deadline is not None and (left <= 0 or time.monotonic() > deadline) and H._glob_words(
                re.sub(r"'[^']*'|\"[^\"]*\"", " ", H._bodies_dropped(command))):
            return "a wildcard too big to check in time"  # (one the shell expands)
        if _reach_notes(command, cwd):
            return "a notes file it runs, or feeds a program as settings"
        if _code_name_mentioned(command, cwd):
            return _CODE_VAR_WHY
        expanded = H._braces_expanded_text(command) if "{" in command else None
        if expanded is H._BRACES_TOO_MANY:
            return "a brace list too long to read"
        r = _Reach(cwd)
        if _reach_name_piece(command, r) or expanded and _reach_name_piece(expanded, r):
            return "its folder's name, in a place it can't tell"
        t = _ReachText(r, command, [cwd], None, 0)
        t.collect()
        why = t.check()
        if why:
            return why
        return _reach_links(r, t.bases)
    except Exception:  # (out of time is not an Exception: it reaches the caller and asks)
        return "a command it can't read in full"


# awk that runs a command, reads a line from one, or prints into a file or a command.
_REACH_AWK_RUNS = re.compile(r"system|getline|\||@\s*\w+\s*\(|ARGV|ARGC|ENVIRON|close|fflush|"
                             r"printf?\b[^;}]*>\s*[\"$\w(]|\b(?:include|load)\b")


def _reach_notes(command: str, cwd: object) -> bool:
    """A notes file run as a program, sourced, or copied or printed into a script's name
    (whatever it holds: a later step can rewrite it), or handed to a program that reads
    it as commands or settings (`curl -K n.md`, `sed -f n.md`, `sed -i`, `awk` that runs
    things) while its text would itself be asked about. Notes that are only shown,
    searched or edited by a program are text."""
    if not H._NOTE_END.search(command) or not isinstance(cwd, str) or not cwd:
        return False
    text = H._bodies_dropped(command)
    places = H._tracked_bases(command, cwd) or [os.path.expanduser(cwd)]
    segs, subs = H._shell_parts(text)
    feeds = []
    for seg in segs + subs:
        if seg in H._SEPARATORS or not seg.strip() or not H._NOTE_END.search(seg):
            continue
        words = H._command_words(seg)
        first = (words[0] if words else "").rsplit("/", 1)[-1]
        if (H._note_fed_as_config(seg) or H._NOTE_RUNNERS.search(seg)
                or first in ("sed", "gsed") and not H._sed_only_prints(seg)
                or first in _AWK_NAMES and _REACH_AWK_RUNS.search(seg)):
            feeds.append(H._WRITE_TARGET.sub(" ", seg))
    if not feeds:
        return False
    words = H._note_words(" ".join(feeds))
    if words is None:
        return True
    r = _Reach(os.path.expanduser(cwd))
    for word in dict.fromkeys(words):
        w = os.path.expanduser(word.strip("\"'"))
        for p in ([w] if os.path.isabs(w) else [os.path.join(b, w) for b in places[:4]]):
            try:
                if not os.path.isfile(p):
                    continue
                with open(p, "rb") as f:
                    data = f.read(H._MAX_NOTE_BYTES + 1)
            except OSError:
                continue
            if len(data) > H._MAX_NOTE_BYTES:
                return True
            note = data.decode("utf-8", "replace")
            if r.code(note, places, written=True) or _reach_name_piece(note, r):
                return True  # its text names the folder or one of its files
    return False


def _reach_name_piece(command: str, r: _Reach | None = None) -> bool:
    """The folder's name as a whole path piece (`r/agentavow`, `ls agentavow`,
    `~/agentavow`), our GitHub org and repos aside, where it may be the folder: after a
    part that can't be told (`$T/`, a glob, `~user/`, `..`), right in the home folder,
    after a relative folder when the command's folder changes can't be followed, or at a
    place that is (or leads through a link to) AgentAvow's folder. Elsewhere, as in a
    checkout or an iCloud folder named AgentAvow, it is a name."""
    # (a space inside quotes stays part of its word: "~/Library/Mobile Documents/...")
    text = re.sub(r"'[^']*'|\"[^\"]*\"", lambda m: m.group(0) if "$(" in m.group(0) else
                  m.group(0).replace(" ", "\x07"), command)
    text = _RC_SLUG.sub(" ", re.sub(r"[\"'\\]", "", text))
    bases: list | None = None
    for m in re.finditer(r"(?<![\w.@+-])agentavow(?![\w.-])", text, re.IGNORECASE):
        _shell_tick()
        start = max(text.rfind(c, 0, m.start()) for c in " \t\n;&|()<>=,`\x07") + 1
        word = text[start:m.start()]
        if not word and text[m.end():m.end() + 1] not in ("/", ""):
            if not re.match(r"\s*(?:$|[;&|)<>])", text[m.end():]):
                continue  # the bare name between other words: prose
        if word and not word.endswith("/"):
            continue  # part of a longer word (`r.agentavow`, `x:agentavow`)
        unknown = re.search(r"[$`*?\[{]|(?:^|[/:])(?:~|\.\.(?:/|$))",
                            word[1:] if word[:1] in "/~" else word)
        if r is None or word == "~/" or word[:1] == "~" and word[:2] != "~/" or unknown:
            # the home folder itself, or a part that can't be told: asked, as since 0.1.64
            return True
        path = word.replace("\x07", " ") + "agentavow"
        if not word.startswith(("/", "~/")):
            # A relative folder (0.1.83): it can only be AgentAvow's folder when the step
            # stands in ~/.cache or ~/.config (or inside the folder), or a link on its way
            # leads there. Where the step stands after its folder changes must be known.
            if bases is None:
                bases = H._tracked_bases(command, r.cwd) or []
            if not bases:
                return True
            for b in bases:
                for p in (os.path.normpath(b), os.path.realpath(b)):
                    p = p.lower().rstrip("/")
                    if any(p == os.path.dirname(t) or p == t or p.startswith(t + "/")
                           for t in r.targets):
                        return True
        try:  # judged by where it is, links followed
            if r.place(path, bases if not word.startswith(("/", "~/")) else [r.cwd]):
                return True
        except _GlobBudgetError:
            return True
    return False


def _reach_links(r: _Reach, bases: list[str]) -> str:
    """A link to a folder (or above one) right inside a folder the step starts from."""
    seen = 0
    for d in list(dict.fromkeys(bases + sorted(r.scan)))[:64]:
        _shell_tick()
        try:
            with os.scandir(d) as it:
                for e in it:
                    seen += 1
                    if seen > _REACH_MAX_SCAN:
                        return "a folder too big to check for links"
                    if e.is_symlink() and r.hits(os.path.realpath(e.path)):
                        return "a link to its folder"
        except OSError:
            continue
    return ""


def _reach_ask(command: object, cwd: object) -> bool:
    """Whether a step the readings ask about is put to the person: only when
    :func:`_reach_risk` finds a way to the folders. The settings wording is kept only
    for a step that is asked about."""
    why = H._reach_risk(command, cwd)
    _REACH_WHY[0] = why
    if not why:
        H._SETTINGS_HIT[0] = False
    return bool(why)


# Steps the first readings let through that still get the full reading (0.1.83): text
# decoded and then run, a copy or search of a whole folder after a `cd`, zsh glob
# qualifiers, and a word that starts at a link in the working folder.
_REACH_DECODES = re.compile(r"\b(?:base64|b64decode|xxd|uudecode|openssl|rev|gunzip|zcat|xz|"
                            r"bzip2|basenc|gzip|decode_base64|base64d|unbase64|tr)\b")
_REACH_RUNS = re.compile(
    r"\|\s*(?:(?:command|env|exec|nohup|builtin)\s+)*(?:\S*/)?(?:ba|z|da|k|fi|mk)?sh\b|"
    r"\|\s*(?:\S*/)?(?:python3?|perl|ruby|node|php)\b|\beval\b|"
    r"\b(?:ba|z|da|k)?sh\s+(?:-c\b|<\()|\bsource\b|(?:^|[;&|]\s*)\.\s|"
    r"(?:^|[;&|({]\s*|\b(?:then|do|else)\s+)(?:\$\(|`)")
_REACH_CD = re.compile(
    r"(?:^|[;&|({]\s*|\b(?:if|then|do|else|while|until)\s+)(?:builtin\s+|command\s+)?"
    r"(?:cd|pushd|chdir)(?:\s+-[-PLe@]*)*"
    r"(?:\s+(?:\.\.(?:/\.\.)*|~|\"?\$\{?HOME\}?\"?|\"?\$\(\s*dirname\b[^)]*\)\"?|"
    r"/(?:Users|home)/[^/\s;&|\"']+|/root)/?)?"
    r"\s*(?:\d?>>?\s*\S+\s*)*(?:[;&|)\n]|$)")  # a climb, or to the home folder
_REACH_WHOLE = re.compile(
    r"\b(?:g?tar|bsdtar|pax|7za?|cp|rsync|zip|ditto|scp|grep|rg|find|du|ls|cat|python3?|"
    r"node|ruby|php)\b[^;&|\n]{0,400}?\s\.{1,2}/?(?=[\s;&|)]|$)|"
    r"\bgit\s+add\s+(?:-A|--all)\b|\bhttp\.server\b|\bphp\s+-S\b|\bruby\s+-run\b|\bhttpd\b")
_REACH_MORE = re.compile(
    r"[*?\]]\((?:[#^\-.:q]*[DNnoOLlmMaAcCuUgGrRwWxXsSt0-9+\[\]^.q]*)\)"
    r"|(?<![\w\"'=])(?:\$\(|`)\s*(?:<|(?:(?:command|builtin)\s+)?(?:\S*/)?(?:cat|head|tail|sed|"
    r"awk|grep|jq|cut|sort|tr|xargs|nl|paste|dd|perl|tac|rev|strings|less|more)\b)"
    r"|\$\(\s*<|=`\s*(?:cat|head|tail|sed|awk|grep|nl|paste|dd)\b|\bsetopt\b[^;&|\n]*\bglob_?dots\b|\bshopt\s+-s\b[^;&|\n]*\b(?:dotglob|globstar)"
    r"\b", re.I)
# A variable whose value a program runs or loads, set before a command (0.1.83).
# Set in any form: `=`, `+=`, read, mapfile, printf -v, getopts, for, select, let,
# declare/typeset/local/readonly/export, arithmetic. Same names as _reach_code_name.
_REACH_CODE_NAMES = (r"(?<![\w$])(?:\w*_(?:EDITOR|PAGER|COMMAND|ASKPASS|RSH|SSH)|"
                     r"GIT_CONFIG_\w+|"
                     r"[nN][pP][mM]_[cC][oO][nN][fF][iI][gG]_\w+|"
                     + "|".join(sorted(_REACH_CODE_VARS | _REACH_CODE_FILES, key=len,
                                       reverse=True)) + r")\b")
_REACH_CODE_SET = re.compile(
    _REACH_CODE_NAMES + r"\s*\+?=|\b(?:read|mapfile|readarray|getopts|for|foreach|select|let|"
    r"declare|typeset|local|readonly|export|printf)\b[^;&|\n]{0,300}?" + _REACH_CODE_NAMES
    + r"|\(\([^()]{0,300}?" + _REACH_CODE_NAMES)


# Names that are also ordinary words (CC BY, `AS` in SQL, ENV in a Dockerfile) count only
# where the shell can set them; the rest count wherever they are named.
_REACH_CODE_WORDS = frozenset({"CC", "CXX", "CPP", "LD", "AR", "AS", "FC", "F77", "MAKE",
                               "ENV", "SHELL", "BROWSER", "PROMPT", "PS1", "PS4", "MAILCAP"})
_REACH_CODE_MENTION = re.compile(
    r"(?<![\w$])(?:\w*_(?:EDITOR|PAGER|ASKPASS|RSH|SSH)|(?:GIT|SSH|\w*_SSH|PROMPT)\w*_COMMAND|"
    r"GIT_CONFIG_\w+|[nN][pP][mM]_[cC][oO][nN][fF][iI][gG]_\w+|"
    + "|".join(sorted((_REACH_CODE_VARS | _REACH_CODE_FILES) - _REACH_CODE_WORDS, key=len,
                      reverse=True))
    + r")\b|(?<![\w$])(?:" + "|".join(sorted(_REACH_CODE_WORDS, key=len, reverse=True))
    + r")(?=\s*\+?=)|(?<=\$\{)(?:"
    + "|".join(sorted(_REACH_CODE_WORDS, key=len, reverse=True)) + r")(?=[:=#%/^,@\[-])")
# Quoted text that can't set a variable: a quoted here-document cat or tee writes to a
# file, and a message, title or body option given plain quoted text.
_REACH_TEXT_BODY = re.compile(r"(\b(?:cat|tee)\b[^\n]*?<<-?\s*(['\"])(\w+)\2[^\n]*\n)"
                              r"[\s\S]*?\n(\3)(?=\n|$)")
_REACH_TEXT_ARG = re.compile(r"(\s(?:-[A-Za-z]*[mbt]|--message|--body|--title|--notes|--subject)"
                             r"[\s=]+)('[^']*'|\"[^\"$`\\]*\")")
# A plain `NAME=literal` assignment (a prefix, after env, or an export/declare word): the
# gate reads its value as code. Any other mention of such a name can set it.
_REACH_CODE_PLAIN = re.compile(
    r"(?:^|(?<=[\s;&|(]))(?:(?:env|export|declare|typeset|local|readonly)(?:\s+-[A-Za-z]+)*"
    r"\s+)?" + _REACH_CODE_NAMES + r"=(?:'[^'\n]*'|\"[^\"$`\\\n]*\"|[^\s;&|<>()$`'\"\\]*)"
    r"(?=[\s;&|)]|$)")
_REACH_CODE_READ = re.compile(r"\$\{\w+\}|\$\w+(?![\w\[])")  # `$NAME`, `${NAME}`: a read


def _code_name_mentioned(command: str, cwd: object) -> bool:
    """A variable that runs code named anywhere in the step other than by a plain
    `NAME=literal` or a plain read (`$NAME`): with backslashes and quote splits taken
    out first (`G\\IT_EDITOR`, `GIT_"EDITOR"`). Text that is only printed or searched for
    does not count."""
    text = _REACH_TEXT_BODY.sub(lambda m: m.group(1) + m.group(4), str(command)[:200_000])
    text = _REACH_TEXT_ARG.sub(lambda m: m.group(1) + "''", text)
    text = H._quoted_data_blanked(text, cwd)
    flat = re.sub(r"['\"]", "", re.sub(r"\\(?=[\w\n])", "", text))
    flat = _REACH_CODE_READ.sub(" ", flat)
    mentions = len(_REACH_CODE_MENTION.findall(flat))
    if not mentions:
        return False
    plain = len(_REACH_CODE_PLAIN.findall(_REACH_CODE_READ.sub(" ", text)))
    return mentions > plain


def _reach_more(command: object, cwd: object) -> bool:
    """Whether a step no first reading asks about still gets :func:`_reach_ask`."""
    text = str(command)
    if _code_name_mentioned(text, cwd):
        return _reach_ask(text, cwd)
    t = text[:H._MAX_TRACKED]
    home = str(H._account_home() or pathlib.Path.home()).rstrip("/")
    to_home = bool(home) and home in t and re.search(
        r"\b(?:cd|pushd|chdir)\s+(?:-\S*\s+)*[\"']?" + re.escape(home) + r"/?[\"']?(?:\s|[;&|)]|$)",
        t)
    if (_REACH_DECODES.search(t) and _REACH_RUNS.search(t)) or _REACH_MORE.search(t) or (
            (to_home or _REACH_CD.search(t)) and _REACH_WHOLE.search(t)) \
            or _REACH_CODE_SET.search(t):
        return _reach_ask(text, cwd)
    base = str(cwd or "")
    if not base or not os.path.isdir(base):
        return False
    seen: set = set()
    for tok in re.findall(r"[^\s;&|<>()'\"`]+", text[:20_000])[:4000]:
        tok = re.sub(r"^\$\{?PWD\}?/", "", tok)
        alts = [tok]
        m = re.search(r"\{([^{}]*,[^{}]*)\}", tok)
        if m:  # `{out,x}.txt`: each choice
            alts = [tok[:m.start()] + a + tok[m.end():] for a in m.group(1).split(",")[:16]]
        for a in alts:
            if not a or a.startswith(("/", "~", "$", "-")):
                continue
            head = os.path.normpath(a).split("/", 1)[0]
            if head in seen or head in (".", "..") or len(head) < 2:
                continue
            seen.add(head)
            if os.path.islink(os.path.join(base, head)):
                return _reach_ask(text, cwd)  # `cat ./lnk/x`: a link where the step starts
    return False
