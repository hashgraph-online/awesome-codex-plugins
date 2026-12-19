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
"""
from __future__ import annotations

import fnmatch
import functools
import os
import pathlib
import re
import shlex
import time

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


def _glob_spend(folders: int = 1) -> None:
    """``folders`` folder reads against the command's budget (0: only the clock);
    raises when it is used up."""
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
        # `2>&1` and `> /dev/null` lead nowhere this guard cares about: not named.
        masked = re.sub(r"\d*[<>]&[\d-]|&?[<>]+\s*/dev/null\b", " ",
                        H._quoted_angles_masked(text))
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
