"""When a step is put to the person because of AgentAvow's own files (used by
agentavow_pre_install.py and, for MCP calls, by agentavow_pretool_gate.py, each after its
package and server checks).

A shell command asks only when a whole word of it is the path of the confirmation key, or
when it changes a file in ~/.cache/agentavow or ~/.config/agentavow in one of the common
ways. Reading anything else, and text that only mentions the folders, never asks. This is
a courtesy question for the plain case, not a lock. It has LIMIT seconds; when they run
out, or on any error, there is no question.
"""
from __future__ import annotations

import bisect
import itertools
import os
import re
import shlex
import time

LIMIT = 0.4  # seconds
MAX_READ = 200_000  # characters
KEY = "allow.key"
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
CHANGES = {"rm", "rmdir", "unlink", "shred", "mv", "ln", "tee", "touch", "truncate", "chmod",
           "chown", "mkdir", "dd", "vi", "vim", "nvim", "nano", "ed", "emacs"}
COPIES = {"cp", "rsync", "scp", "install", "ditto"}
PACKS = {"tar", "zip"}
EDITS = {"sed", "gsed", "perl"}
NAMES = {"ls", "du", "stat", "test", "[", "[[", "echo", "printf"}  # name a file, don't read it
LEADS = {"if", "elif", "then", "else", "while", "until", "do", "!", "{", "time"}
VERBS = CHANGES | COPIES | PACKS | EDITS | {"find", "curl", "wget"}
# One piece of a command: a comment, a quoted string, an escaped character, a redirect, a
# separator, blanks or plain characters. Each is one run, so the time grows with the length.
_PIECE = re.compile(r"(?<!\S)#[^\n]*|'[^']*'?|\"(?:[^\"\\]+|\\.)*\"?|\\.?|&?[<>]+[&|]?"
                    r"|[;&|\n()`]|[^\S\n]+|[^\s'\"\\;&|<>()`]+", re.DOTALL)
_DOCUMENT = re.compile(r"(?<!<)<<(?!<)-?[ \t]*['\"\\]?(\w+)")
_PATH_CHARS = "abcdefghijklmnopqrstuvwxyz0123456789_./-~"
# Program text just before or after our path that changes the file there.
_BEFORE = ("writefile", "appendfile", "file.write(", "unlink", "rmtree(", "os.remove(", "rmsync(")
_AFTER = re.compile(r"\)*(?:,[rbt]?[wax][+bt]{0,2}\)|\.(?:write|unlink|touch|rename))")


def _program(word: str) -> str:
    return word.rsplit("/", 1)[-1]


def _runs_code(name: str) -> bool:
    return name in SHELLS or name in ("node", "perl", "ruby") or name.startswith("python")


def _without_documents(text: str) -> tuple[str, list[tuple[str, str]]]:
    """The command without its here-documents, and (the program each belongs to, text)."""
    lines, kept, docs, i = text.split("\n"), [], [], 0
    places: dict[str, list[int]] = {}
    for n, line in enumerate(lines):
        places.setdefault(line.strip(" \t"), []).append(n)
    while i < len(lines):
        line = lines[i]
        kept.append(line)
        i += 1
        for m in _DOCUMENT.finditer(line):
            ends = places.get(m.group(1), [])
            k = bisect.bisect_left(ends, i)
            if k < len(ends):
                head = line[max(0, m.start() - 300):m.start()]
                start = max(head.rfind(c) for c in ";|&(`") + 1
                owner = next((w for w in head[start:].split() if "=" not in w), "")
                docs.append((_program(owner), "\n".join(lines[i:ends[k]])))
                i = ends[k] + 1
    return "\n".join(kept), docs


class _Reader:
    def __init__(self, cwd: str | None, own: str, settings: str):
        self.cwd, self.end = cwd, time.monotonic() + LIMIT
        self.home = os.path.dirname(os.path.dirname(own))
        self.vars = {"HOME": self.home, "XDG_CACHE_HOME": os.path.dirname(own),
                     "XDG_CONFIG_HOME": os.path.dirname(settings)}
        self.roots = [(p.lower(), which) for f, which in ((own, "own"), (settings, "settings"))
                      for p in (f, os.path.realpath(f))]

    def tick(self) -> None:
        if time.monotonic() > self.end:
            raise TimeoutError

    def path(self, word: str) -> str | None:
        """Where a word leads, with ~, $HOME, a variable set in this command and the
        working folder filled in. Nothing is looked up on the disk."""
        for mark in "=@":
            tail = word.rsplit(mark, 1)[-1]
            word = tail if tail[:1] in ("~", "/", "$", "@") else word
        if word == "~" or word.startswith("~/"):
            word = self.home + word[1:]
        elif word.startswith("$"):
            name, slash, rest = word[1:].partition("/")
            word = self.vars.get(name.strip("{}"), "\0") + slash + rest
        if not word.startswith("/"):
            word = f"{self.cwd or chr(0)}/{word}"
        return os.path.normpath(word) if word.startswith("/") else None

    def place(self, word: str) -> tuple[str, str] | None:
        """("own" or "settings", the rest of the path) for a path into either folder."""
        if len(word) > 4096 or not ("agentavow" in word.lower() or "$" in word
                                    or "agentavow" in (self.cwd or "").lower()):
            return None
        path = (self.path(word) or "").lower()
        return next(((which, path[len(root) + 1:]) for root, which in self.roots
                     if path == root or path.startswith(root + "/")), None)

    def command(self, text: str, depth: int = 0) -> str:
        text, docs = _without_documents(text)
        found = self.steps(text, depth)
        for owner, body in docs:
            found = found or (self.program(owner, body, depth) if _runs_code(owner) else "")
        return found

    def program(self, name: str, text: str, depth: int) -> str:
        if name in SHELLS:
            return self.command(text, depth + 1) if depth < 3 else ""
        return self.code(text)

    def steps(self, text: str, depth: int) -> str:
        """Reads the simple commands one by one, quotes undone. What runs inside $(...),
        (...) or backticks is a command of its own."""
        words: list[str] = []
        word: str | None = None
        into = False  # the next word is a file written with >
        for m in _PIECE.finditer(text + "\n"):
            self.tick()
            piece, c = m.group(), m.group()[0]
            if c == "'":
                word = (word or "") + piece[1:].rstrip("'")
            elif c == '"':
                inner = piece[1:-1] if piece.endswith('"') and len(piece) > 1 else piece[1:]
                for part in re.split(r"\$\(|`", inner)[1:]:
                    found = self.steps(part.partition(")")[0], depth)
                    if found:
                        return found
                word = (word or "") + re.sub(r"\\(.)", r"\1", inner)
            elif c == "\\":
                word = (word or "") + piece[1:].strip("\n")
            elif c in ";&|\n()`<> \t" or c.isspace():
                if word is not None:
                    at = self.place(word) if into else None
                    if at:
                        return at[0]
                    if not into:
                        words.append(word)
                    word, into = None, False
                if "<" in piece or ">" in piece:
                    into = ">" in piece
                elif c in ";&|\n()`":
                    found = self.step(words, depth)
                    if found:
                        return found
                    words, into = [], False
            elif c != "#" or word is not None:  # else a comment
                word = (word or "") + piece
        return ""

    def step(self, words: list[str], depth: int) -> str:
        """The rule for one simple command."""
        sets = 0
        for w in words:
            self.tick()
            name, equals, value = w.partition("=")
            if not equals or not name.isidentifier():
                break
            if self.place(value) == ("own", KEY):
                return "key"
            self.vars[name] = (self.path(value) or value)[:4096]
            sets += 1
        words = words[sets:]
        first = _program(words[0]) if words else ""
        names = next((_program(w) for w in words if w not in LEADS), "") in NAMES
        if first in ("cd", "pushd"):
            self.cwd = self.path(next((w for w in words[1:] if w[:1] != "-"), "~"))
            return ""
        at = 2 if words[:2] == ["git", "grep"] else 1
        skip = next((i for i, w in enumerate(words) if i >= at and w[:1] != "-"), 0) \
            if first in ("grep", "egrep", "fgrep", "rg") or at == 2 else -1  # a pattern is text
        verb, name = len(words), ""
        for i, w in enumerate(words):
            self.tick()
            prog = _program(w)
            if prog == "agentavow_pretool_gate.py" and words[i + 1:i + 2] == ["--allow-line"]:
                return "code"
            if _runs_code(prog):
                flags = list(itertools.takewhile(lambda f: f[:1] == "-", words[i + 1:i + 6]))
                if flags and flags[-1][-1] in "cep" and flags[-1][:2] != "--" and not (
                        prog == "perl" and any(f[:2] in ("-p", "-i", "-n") for f in flags)):
                    return self.program(prog, " ".join(words[i + len(flags) + 1:][:1]), depth)
            if not name and prog in VERBS:
                verb, name = i, prog
            at = self.place(w) if i != skip else None
            if not at:
                continue
            which, rest = at
            if which == "own" and rest in (KEY, "*") and not names:
                return "key"
            flag = words[i - 1] if i else ""
            if (name in CHANGES or name in COPIES and i == len(words) - 1
                    or name in EDITS and any(x.startswith(("-i", "-pi", "--in-place"))
                                             for x in words[verb:i])
                    or name == "find" and ("-delete" in words or "rm" in words)
                    or name in ("curl", "wget") and flag[:1] == "-" and flag[-1:] in "oOP"):
                return which
            if name in COPIES | PACKS and which == "own" and not rest:
                return "key"  # the whole folder, key included
        return ""

    def code(self, text: str) -> str:
        """Program text: the key's path, or our path in a call that changes the file."""
        flat = "".join(re.sub(r"['\"`]", "", text.lower()).split())
        names = flat.replace(",", "/")
        for folder, which in ((".cache/agentavow", "own"), (".config/agentavow", "settings")):
            at = names.find(folder)
            while at >= 0:
                self.tick()
                stop = at + len(folder)
                before, after = flat[max(0, at - 200):at], flat[stop:stop + 200]
                above = before[len(before.rstrip(_PATH_CHARS)):].rstrip("/")
                if (names[stop:stop + 1] or "/") not in _PATH_CHARS.replace("/", "") and (
                        not above.startswith("/") or above == self.home.lower()):
                    if which == "own" and names.startswith("/" + KEY, stop):
                        return "key"
                    if any(b in before[-80:] for b in _BEFORE) or _AFTER.match(
                            after.lstrip(_PATH_CHARS)):
                        return which
                at = names.find(folder, stop)
        return ""


def command_asks(command: object, cwd: object, own: str, settings: str) -> str:
    """Whether a shell command is put to the person: "key" (it reads the key, or copies the
    folder that holds it), "code" (it shows a confirmation code), "own" or "settings" (it
    changes a file there), or "" (no question)."""
    try:
        text = str(command)[:MAX_READ]
        here = os.path.realpath(cwd) if isinstance(cwd, str) and cwd else None
        plain = text.replace("'", "").replace('"', "").replace("\\", "") + (here or "")
        if "agentavow" not in plain.lower():
            return ""
        return _Reader(here, own, settings).command(text)
    except Exception:
        return ""


# Fields of an MCP call that hold text to send, show, search for or store: a path in one
# is a mention. Fields that hold a command or a program are read as one.
_TEXT_FIELDS = frozenset({"text", "body", "content", "contents", "message", "title",
                          "description", "query", "q", "prompt", "comment", "summary",
                          "subject", "note", "notes", "markdown", "html", "pattern", "name",
                          "old_string", "new_string", "old_text", "new_text", "oldtext",
                          "newtext", "snippet", "search", "label", "labels"})
_COMMAND_FIELDS = frozenset({"command", "cmd", "commands", "script", "shell"})
_CODE_FIELDS = frozenset({"code", "function", "expression", "javascript", "python"})
_TOOL_WRITES = re.compile(r"write|edit|creat|delet|remov|move|rename|copy|append|save|update|"
                          r"replace|patch|mkdir|touch|truncat|chmod|link|upload|insert|unlink",
                          re.IGNORECASE)


def mcp_asks(tool: str, tool_input: object, cwd: object, own: str, settings: str) -> str:
    """Whether an MCP call is put to the person, by the same rule: the path of the key, a
    path of ours given to a tool that writes, or a command or program that does either."""
    writes = bool(_TOOL_WRITES.search(tool))
    here = os.path.realpath(cwd) if isinstance(cwd, str) and cwd else None
    todo: list[tuple[str, object]] = [("", tool_input)]
    reader = _Reader(here, own, settings)
    try:
        while todo:
            reader.tick()
            field, value = todo.pop()
            if isinstance(value, dict):
                args = value.get("args")
                if isinstance(value.get("command"), str) and isinstance(args, list):
                    value = dict(value, args=None, command=" ".join(
                        [value["command"], *(shlex.quote(str(a)) for a in args)]))
                todo += [(str(k).lower(), v) for k, v in value.items()]
            elif isinstance(value, list):
                if field in _COMMAND_FIELDS and value and all(isinstance(v, str) for v in value):
                    value = [shlex.join(value), *value]  # one command as words, or several
                todo += [(field, v) for v in value]
            elif not isinstance(value, str) or not value:
                continue
            elif field in _COMMAND_FIELDS or field in _CODE_FIELDS:
                reader.cwd = here
                found = (reader.command if field in _COMMAND_FIELDS else reader.code)(
                    value[:MAX_READ])
                if found:
                    return found
            elif field not in _TEXT_FIELDS:
                path = value[len("file://"):] if value.startswith("file://") else value
                at = reader.place(path)
                if at == ("own", KEY):
                    return "key"
                if writes and (at or path[:1] in ("/", "~")):
                    found = at[0] if at else path_asks(path, cwd, own, settings)
                    if found:
                        return found
    except Exception:
        pass
    return ""


def path_asks(path: str, cwd: object, own: str, settings: str) -> str:
    """The same for a file an edit writes, links followed: "own", "settings" or ""."""
    try:
        base = cwd if isinstance(cwd, str) and cwd else os.getcwd()
        real = os.path.realpath(os.path.join(base, os.path.expanduser(path))).lower() + "/"
        return next((which for f, which in ((own, "own"), (settings, "settings"))
                     if path and real.startswith(os.path.realpath(f).lower() + "/")), "")
    except Exception:
        return ""
