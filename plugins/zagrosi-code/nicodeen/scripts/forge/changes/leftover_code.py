"""Find debug output, stand-ins, invented data, hidden errors and deeply nested decisions."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterator
from pathlib import PurePosixPath

from . import integrity as _integrity
from .changed_file import HASH, LEXERS, MAX_LINE, PYTHON, SLASH, Changed, Finding, family

_DATA = r"(?:data|implementation|users?|orders?|products?|items?|customers?|records?)"
FAKE = re.compile(
    r"\bin (?:a |the |an )?(?:real|actual|real-world|production|proper|full) (?:app|application|implementation|system|scenario|environment|"
    r"project|code|version|setup|deployment)(?=,| (?:this|you|we|it|would|should)\b)|\bin production,? (?:this|you|we|use|it)\b"
    r"|\b(?:rest of (?:the|your)|existing|remaining) (?:code|logic|implementation|functions?|methods?) (?:here|goes here|remains?|stays?|unchanged|as before)\b"
    r"|\byour (?:code|logic|implementation|api key) (?:goes )?here\b|\b(?:temporary|quick|dirty) (?:fix|hack|workaround|solution)\b"
    r"|\bsimplified (?:version|implementation|for (?:now|this|demo))\b|\bjust a placeholder\b|\bplaceholder (?:implementation|data|logic|function)\b"
    r"|\bsimulat(?:e|es|ed|ing) (?:an? |the )?(?:api|network|async|delay|response|request|call|processing|loading|latency)\b"
    r"|\bnot (?:been )?implemented yet\b|\bnot yet (?:been )?implemented\b|\b(?:actual|real) implementation (?:would|will|goes|should)\b"
    r"|\bthis should be replaced\b|\breplace (?:this )?with (?:your|the|an?) (?:actual|real|own)\b", re.IGNORECASE)
FAKE_OPENS = re.compile(
    rf"^\W*(?:\.\.\.|\u2026)\s*(?:rest|existing|remaining|other|more)\b|^(?:[\w-]+ ){{0,3}}(?:(?:mock|mocked|dummy|fake|hard-?coded) (?:{_DATA}|responses?|values?|results?|api)|sample {_DATA})\b"
    r"|^(?:\w+:? ){0,2}placeholder (?:until|values?|for (?:now|the (?:real|actual|final|eventual)))\b|^(?:\w+:? )?implement (?:this|me|later|(?:the )?(?:actual|real) \w+)\W*$"
    r"|^(?:(?:this|the) (?:\w+ )?(?:is )?)?not implemented\W*$|^(?:\w+ )?(?:(?:this|it|here|we|you) )?would (?:normally|typically|usually|actually) "
    r"(?:be|call|use|fetch|send|query|come)\b", re.IGNORECASE)
# Notes of work left open. Every project has them, so they only count where a change adds them, unless they name a stand-in too.
UNDONE = re.compile(r"\b(?-i:TODO|FIXME)\b|\bfor now\b", re.IGNORECASE)
MAKESHIFT = re.compile(r"\b(?:return\w*|mock\w*|stub\w*|fake\w*|dummy|hard-?cod\w*|placeholder|static|pretend\w*|simulat\w*|in-memory)\b[^.!?]*\bfor now\b"
                       r"|\bfor now\b[^.!?]*\b(?:return\w*|mock\w*|stub\w*|fake\w*|dummy|hard-?cod\w*|placeholder|static|pretend\w*|simulat\w*|in-memory)\b", re.IGNORECASE)
FAKE_SECRET = re.compile(
    r"""["'](?:your[-_](?:super[-_]?)?(?:secret|api|jwt|token|password)[\w-]*|(?-i:your(?:api|jwt|secret|token)\w*)|your (?:\w+ ){1,3}here|(?-i:YOUR [A-Z ]+)"""
    r"""|change[-_ ]?me(?![a-z])[\w-]*|super[-_ ]?secret[\w-]*|(?:dev|default|fallback)[-_]?(?:jwt[-_]?)?secret[\w-]*"""
    r"""|my[-_]?(?:jwt[-_]?)?secret[-_]?(?:key|token)[\w-]*|password123|secret123)["']""", re.IGNORECASE)
# What a field shows before someone types is meant to look like a stand-in.
HINT = re.compile(r"\b(?:placeholder|label|title|hint|help\w*|metavar|example\w*|description|aria-label|alt)[\"']?\s*[=:]\s*\{?\s*$", re.IGNORECASE)
LOREM = re.compile(r"\blorem ipsum\b(?!\.\w)", re.IGNORECASE)
# Made-up data, by the name it is given: a list or a record of literals, or one that opens here.
ASSIGNED = re.compile(r"^\s*(?:(?:export|const|let|var|val|final|static|private|public|internal|readonly)\s+)*(?:[\w<>\[\],.]+\s+)?\$?(?P<name>\w+)\s*(?::[^=]+)?:?=\s*"
                      r"(?:[\[{(]|(?:List|Map|Set|Arrays)\.\w+\(|(?:list|map|array|set)Of\(|new\s+\w*(?:List|Map|\[)[^{]*\{?)(?=\s*$|[^\"'`]*[\"'`\d])")
INVENTED = re.compile(rf"(?:^|_)(?:mock|fake|dummy)(?:_\w|[A-Z])|(?:^|_)(?:MOCK|FAKE|DUMMY)_|[a-z](?:Mock|Fake|Dummy)[A-Z]|(?:^|_)(?i:sample_?{_DATA})$")
PRETEND = re.compile(r"(?:^|/)(?:_*(?:mocks?|fixtures?|fakes?|stubs?)_*|examples?|demos?|samples?|docs|playground|sandbox|testing|test_?utils?|test_?data)/", re.IGNORECASE)

MEASURED = re.compile(r"(?:^|/)bench(?:marks?|es)?/")  # Code that times failures passes over them on purpose.
BREAKPOINT = re.compile(r"^\s*debugger;?\s*$|\bbreakpoint\(\)|\b(?:i?pdb|pudb)\.set_trace\(|\bbinding\.pry\b|^\s*byebug\s*$|\bvar_dump\(|(?P<macro>\bdbg!\()")
PRINTED = re.compile(r"\b(?:console\.(?:log|debug|dir|table)|print|println!?|Println|printf|Printf|puts|echo|NSLog)\s*\(?\s*f?[\"'`]"
                     r"(?!\[DEBUG\])[\s>*=#!-]*(?:(?:here|debug|got here|xxx+|asdf|reached)\b|(?P<sample>foo|test(?:ing)?)[\s\d!.]*[\"'`])", re.IGNORECASE)
LOGGED = {".js": re.compile(r"\bconsole\.(?:log|debug|dir|table)\("), ".py": re.compile(r"(?<![\w.])print\(")}
# A server that says where it answers does so on purpose.
STARTED = re.compile(r"\b(?:listening|running|serving|started|ready)\b", re.IGNORECASE)
# Programs that print on purpose.
SPEAKS = re.compile(r"(?:^|/)(?:scripts?|bin|tools?|cli|examples?|demos?|benchmarks?|docs)/|(?:^|/)(?:cli|main|manage|setup|__main__|gulpfile|"
                    r"[\w.-]*(?:script|seed|build|config|bench|logger|logging))[\w.-]*\.\w+$", re.IGNORECASE)
PROGRAM = re.compile(r"\A#!|__name__ == [\"']__main__|\b(?:argparse|import click|import typer|process\.argv|commander|yargs)\b")

# A narrow exception passed over is a choice; a broad one hides the next bug too.
EXCEPT = re.compile(r"^\s*except(?:\s*\(?[\w., ]*\b(?:Base)?Exception\b[^#:]*)?:\s*(?:(?P<inline>pass|\.\.\.|continue|return(?: None)?)\s*)?$")
QUIET = re.compile(r"^\s*(?:pass|\.\.\.|continue|return(?: (?:None|\[\]|\{\}|\"\"|''))?)\s*$")
RESCUE = re.compile(r"^\s*rescue(?:\s+(?:StandardError|Exception))?(?:\s*=>\s*\w+)?\s*$")
CATCH = re.compile(r"\bcatch\s*(?:\([^)]*\))?\s*(?:\{\s*(?P<closed>\})?\s*)?$|\bcatch\s*(?:\([^)]*\))?\s*\{\s*\}")
CATCH_CALL = re.compile(r"\.catch\(\s*(?:\(\s*\w*\s*\)|\w+)\s*=>\s*(?:\{\s*\}|null|undefined)\s*\)|\.catch\(\s*(?:noop|_\.noop)\s*\)")

# A method that only raises is there for others to fill in when its words or the name of its class say so.
MEANT = re.compile(r"\bsub-?class(?:es|ed|ing)?\b|\b(?:child|derived|concrete) class|\boverrid\w+|\babstract\w*|\b(?:an?|this|common) interface\b|@overload\b"
                   r"|\b(?:must|should|needs? to) (?:be )?implement|\bimplementors?\b|\bimplementations? (?:must|should|may)\b", re.IGNORECASE)
BASE = re.compile(r"Base|Abstract|Interface|Protocol|Mixin|Null|Stub|Fake|Mock|\(ABC\b")
CLASS = re.compile(r"^\s*(?:(?:export|default|public|private|protected|internal|static|final|sealed|open|abstract|partial)\s+)*class\s+(\w+)")
EXTENDS = re.compile(r"^\s*(?:(?:export|default|public|private|protected|internal|static|final|sealed|open|abstract|partial)\s+)*class\s+\w+\s*"
                     r"(?:\(([^)]*)\)|(?:<[^{>]*>)?\s*(?:<|extends|implements|:)\s*([^{\n]*))", re.MULTILINE)


BRANCH_DEPTH = 4
PYTHON_DECISION = re.compile(r"(?:if|elif|while|(?:async\s+)?for)\b.*:")
SCRIPT_DECISION = re.compile(r"(?:(?:}\s*)?else\s+if|if|while|for(?:\s+await)?)\s*\(")
# Match literals and comments before ordinary words and punctuation. Only the literal values distinguish siblings.
HEADER_TOKENS = {kind: re.compile(LEXERS[kind].pattern + r"|\w+|\S", re.DOTALL) for kind in ("python", "script")}
Header = tuple[str, ...]


def _header_key(file: Changed, line: str) -> Header:
    tokens = HEADER_TOKENS["python" if file.suffix in PYTHON else "script"]
    return tuple(token[0] for token in tokens.finditer(line) if token.lastgroup != "note")


def _script_decision(code: str) -> bool:
    """The brace must follow the condition itself. A callback in an unbraced body opens a different scope."""
    if not code.endswith("{") or not (start := SCRIPT_DECISION.match(code)):
        return False
    depth = 1
    for index in range(start.end(), len(code)):
        depth += (code[index] == "(") - (code[index] == ")")
        if not depth:
            return code[index + 1:].strip() == "{"
    return False


def _deep_paths(file: Changed) -> Iterator[tuple[tuple[int, ...], tuple[Header, ...]]]:
    """Track consecutive decision headers by indentation. A sibling replaces its predecessor, even on a closing brace."""
    parents: list[tuple[int, tuple[int, ...]]] = []
    decision = PYTHON_DECISION.fullmatch if file.suffix in PYTHON else _script_decision
    for number in range(1, len(file.lines) + 1):
        line = file.bare(number).rstrip()
        if not line:
            continue
        code = line.lstrip()
        indent = len(line) - len(code)
        while parents and parents[-1][0] >= indent:
            parents.pop()
        path = ()
        if decision(code):
            outer = parents[-1][1] if parents else ()
            path = outer + (number,) if len(outer) < BRANCH_DEPTH else outer
        parents.append((indent, path))
        if len(path) == BRANCH_DEPTH and path[-1] == number:
            yield path, tuple(_header_key(file, file.line(n)) for n in path)


def _branch_lead(file: Changed, path: tuple[int, ...], added: set[int], removed: set[Header]) -> Finding:
    # Prefer a new wrapper over the lines it reindented. A moved guard can itself be the new fourth decision.
    anchor = next((n for n in reversed(path) if n in added and _header_key(file, file.line(n)) not in removed), path[-1])
    lines = ", ".join(map(str, path))
    return Finding("deep-branch", file.path, anchor,
                   f"Lines {lines}. Test the inner result and what stays unchanged when an earlier condition fails.")


def _occurrence_edit(file: Changed, line: int, added: set[int]) -> tuple[bool, bool]:
    """Git may align an inserted guard with an old one. Prefer the new body, then the new header."""
    body = next((n for n in range(line + 1, len(file.lines) + 1) if file.bare(n).strip()), None)
    return body in added, line in added


def deep_branches(files: list[Changed]) -> Iterator[Finding]:
    """Match complete paths in their original file first, then cancel moves between files one for one."""
    missing = Counter()
    candidates = []
    for file in files:
        if file.test or family(file.suffix) not in {".py", ".js"} or (file.unread and file.status != "D"):
            continue
        # For a deletion the diff already contains the old file and there is no current text.
        old_lines = file.removed if file.status == "D" else file.before.split("\n")
        before = Changed(file.path, file.status, old_lines, [], [], "")
        previous = Counter(key for _, key in _deep_paths(before))
        paths = list(_deep_paths(file))
        current = Counter(key for _, key in paths)
        missing.update(previous - current)
        fresh = current - previous
        if not fresh:
            continue
        added = set(file.added)
        removed = {_header_key(file, line) for line in file.removed if len(line) <= MAX_LINE}
        # Keep the original limit of one lead per added fourth-level header, even when several paths share a key.
        fresh &= Counter(key for path, key in paths if path[-1] in added)
        if any(current[key] > 1 for key in fresh):
            paths.sort(key=lambda item: _occurrence_edit(file, item[0][-1], added), reverse=True)
        for path, key in paths:
            if fresh[key]:
                fresh[key] -= 1
                candidates.append((key, _branch_lead(file, path, added, removed)))
    for key, lead in candidates:
        if missing[key]:
            missing[key] -= 1
        else:
            yield lead


def debug_output(file: Changed, whole: bool) -> Iterator[Finding]:
    logged = LOGGED.get(family(file.suffix))
    # A first print in a file that never spoke is a trace someone forgot; a program or a script may print, and a project read whole has no first.
    silent = bool(logged) and not (whole or file.test or logged.search(file.before) or SPEAKS.search(file.path) or PROGRAM.search("\n".join(file.lines)))
    for number in file.added:
        text, bare = file.line(number), file.bare(number)
        # Rust's guide allows `dbg!` in tests, and there `test` and `foo` are data.
        trying = file.test or number > file.shipped or PRETEND.search(file.path)
        if ((match := BREAKPOINT.search(bare)) and not (match["macro"] and trying)
                or (match := PRINTED.search(text)) and bare[match.start()].strip() and not (match["sample"] and trying)
                or silent and logged.search(bare) and not STARTED.search(text)):
            yield Finding("debug", file.path, number, text)


def extended_classes(texts: dict[str, bytes]) -> set[str]:
    """The names of the classes that another class here builds on."""
    return {name for path, data in texts.items() if PurePosixPath(path).suffix.lower() in _integrity.CODE_SUFFIXES
            for groups in EXTENDS.findall(data.decode("utf-8", "replace")) for name in re.findall(r"\w+", "".join(groups))}


def _meant(file: Changed, number: int, extended: set[str]) -> bool:
    """Whether a method that only raises waits for a subclass: it says so, or its class is a base by its name, its use or its other methods."""
    near = range(max(1, number - 12), min(len(file.lines), number + 3) + 1)
    above = next((at for at in range(number - 1, 0, -1) if file.bare(at).strip()), 0)
    explained = any((note := file.note(at)) and note.text and not (FAKE.search(note.text) or UNDONE.search(note.text) or FAKE_OPENS.search(note.text))
                    for at in range(above + 1, number + 1))
    if explained or MEANT.search("\n".join(file.line(at) for at in near)):
        return True
    while number := file.holders[number]:
        if CLASS.match(file.line(number)):
            return _awaits(file, number, extended)
    return False


def _awaits(file: Changed, number: int, extended: set[str]) -> bool:
    """Whether the class on this line is there to be built on."""
    if number not in file.awaits:
        end = next((below for below in range(number + 1, len(file.lines) + 1) if file.bare(below).strip() and file.holders[below] < number), len(file.lines) + 1)
        opening, body = range(number, min(number + 15, end)), [file.bare(below) for below in range(number + 1, end)]
        head = next((at for at in opening if file.bare(at).rstrip().endswith((":", "{"))), number)  # Its bases may stand on lines of their own.
        methods = sum(bool(re.match(r"\s*(?:async )?def (?!__init__)", text)) for text in body)
        file.awaits[number] = (bool(BASE.search("".join(file.line(at).strip() for at in range(number, head + 1)))) or CLASS.match(file.line(number))[1] in extended
                               or bool(MEANT.search("\n".join(map(file.line, opening)))) or 1 < methods <= sum("raise NotImplementedError" in text for text in body))
    return file.awaits[number]


def _unwritten(file: Changed, number: int, extended: set[str]) -> bool:
    """Whether the line stands in for work nobody did: its message says so, or it is all that a function does."""
    if not (match := _integrity.STUB.search(file.line(number))) or not file.bare(number)[match.start()].strip():
        return False
    rest = file.line(number)[match.end():] + "".join(file.line(at).strip() for at in range(number + 1, number + 5) if file.line(number).rstrip().endswith("("))
    if match[0] == "unimplemented!(" and re.match(r"\s*\"", rest):
        return bool(re.match(rf"\s*{_integrity.UNWRITTEN}", rest))
    if match[0].startswith("raise") and "NotImplementedError" in match[0]:
        if re.match(r"\s*[(,]?\s*[^\s)#]", rest):  # It names a case, unless its words say that nobody wrote it yet.
            return bool(re.match(rf"\s*[(,]?\s*f?{_integrity.UNWRITTEN}", rest)) and not _meant(file, number, extended)
        above = next((text for at in range(number - 1, 0, -1) if (text := file.bare(at).strip())), "")
        if "def " not in file.line(number)[:match.start()] and not re.match(r"(?:async )?def\b|\)[^()]*:$", above):
            return False
    return not _meant(file, number, extended)


def stand_ins(file: Changed, extended: set[str]) -> Iterator[Finding]:
    if file.test:
        return
    for number in (at for at in file.added if at <= file.shipped):
        text, bare = file.line(number), file.bare(number)
        if secret := next((match for match in FAKE_SECRET.finditer(text) if bare[match.start()].strip() and not HINT.search(text[:match.start()])), None):
            # What follows the words may be a real one.
            yield Finding("placeholder", file.path, number, text[:secret.start() + 16] + ("..." if len(secret[0]) > 16 else "") + text[max(secret.end() - 1, secret.start() + 16):])
        elif (LOREM.search(text) and not (file.note(number) or SPEAKS.search(file.path) or file.suffix in HASH and file.quoted(number))
              or _unwritten(file, number, extended)
              or (made := ASSIGNED.match(text)) and INVENTED.search(made["name"]) and bare[made.start("name")].strip() and not PRETEND.search(file.path)):
            yield Finding("placeholder", file.path, number, text)


def swallowed_errors(file: Changed) -> Iterator[Finding]:
    if file.test or MEASURED.search(file.path):
        return
    added = set(file.added)
    for number in sorted(added | {number - 1 for number in added if QUIET.search(file.line(number))}):
        text, below = file.line(number), file.line(number + 1).strip()
        if not file.bare(number).strip():
            continue
        if file.suffix in PYTHON:
            hidden = (match := EXCEPT.search(text)) and (match["inline"] or QUIET.search(below))
        elif file.suffix == ".rb":
            hidden = RESCUE.search(text) and below in ("nil", "end") or re.search(r"\brescue nil\b", file.bare(number))
        elif file.suffix in SLASH:
            match = CATCH_CALL.search(text) or CATCH.search(text)
            hidden = match and file.bare(number)[match.start()].strip() and (
                match[0].rstrip().endswith(("}", ")")) and "{" in match[0] or match[0].startswith(".catch") or below.startswith("}") and "{" in match[0]
                or "{" not in match[0] and (below == "{" and file.line(number + 2).strip().startswith("}") or re.match(r"\{\s*\}", below)))
        else:
            continue
        if hidden:
            yield Finding("swallowed-error", file.path, number, text)
