"""Which lines could break without a test noticing: one small mistake at a time in a copy, for any change or file.

It needs no plan and keeps no record. The mutation gate scores a planned change; this names the lines that need a test."""

from __future__ import annotations

import argparse
import codecs
from collections import Counter, deque
from collections.abc import Callable, Iterator
import contextlib
import io
from pathlib import Path, PurePosixPath
import platform
import re
import subprocess
import time
import tokenize
from typing import Any, NamedTuple

from ..changes import change_range as _change_range
from ..changes import integrity as _integrity
from ..changes import provenance as _provenance
from ..checks import run_counts as _run_counts
from ..core import child_process as _child_process
from ..core import output as _output
from ..core import policy as _policy
from ..core import redaction as _redaction
from ..core import storage as _storage
from ..core import wording as _wording
from ..core.throwaway import ThrowawayFolder
from . import changed_sources as _changed_sources
from . import code_marks as _code_marks
from . import line_mutants as _line_mutants
from . import mutants as _mutants
from . import mutation_workspace as _mutation_workspace
from . import project_copy as _project_copy
from . import risky_mutants as _risky_mutants
from . import sealed as _sealed

SHOWN = 40
SPARE = 1  # Seconds to stop a run and clear up. It can take one more while a program holds on to the copy.
ROOM = 1.25  # Of the longest run so far, for the next one.
TAIL = 512 * 1024  # Of the test run's output: it names the tests that failed, and its last lines hold the count.
PLACE = re.compile(r"(?P<name>.+?)(?::(?P<first>\d+)(?:-(?P<last>\d+))?)?")
# The Python mistakes in the order they are tried on a line, and what is then the case.
PYTHON = {"call": "this line is gone", "statement": "this line is gone", "loop": "the loop never runs", "condition": "the condition is turned around",
          "return": "it returns None", "not": "“not” is gone", "compare": "", "boolean": "", "arithmetic": "", "constant": "", "swap": "these lines are swapped"}
MARKS = {codecs.BOM_UTF8: "utf-8", codecs.BOM_UTF16_LE: "utf-16-le", codecs.BOM_UTF16_BE: "utf-16-be"}
DECLARES = re.compile(r"\.d\.[cm]?ts$", re.IGNORECASE)
BROKEN = {".py": 'raise RuntimeError("broken on purpose")\n', ".rb": 'raise "broken on purpose"\n', ".php": '<?php throw new \\Exception("broken on purpose");\n'}
Row = tuple[str, int, list[_line_mutants.Mistake]]  # A file, a line, and the mistakes to try there.


class Source(NamedTuple):
    """The text of a file, and what gives exactly the same bytes back."""
    text: str
    encoding: str
    mark: bytes

    def encoded(self, text: str) -> bytes:
        return self.mark + text.encode(self.encoding)

    def edited(self, start: int, end: int, new: str) -> str:
        return self.text[:start] + new + self.text[end:]


def _source(raw: bytes, python: bool = False) -> Source:
    mark = next((mark for mark in MARKS if raw.startswith(mark)), b"")
    encoding = MARKS.get(mark, "utf-8")
    if not mark and b"\0" in raw:
        raise ValueError("it holds no text")
    if not mark and python:
        try:
            encoding = tokenize.detect_encoding(io.BytesIO(raw).readline)[0]
        except SyntaxError as exc:
            raise ValueError(f"Python can't read it: {exc}") from exc
    try:
        return Source(raw[len(mark):].decode(encoding), encoding, mark)
    except UnicodeDecodeError:
        if python or mark:
            raise ValueError(f"it is not written in {encoding}") from None
        return Source(raw.decode("latin-1"), "latin-1", b"")  # Which reads any bytes, and gives them back as they were.


def _asked(target: Path, places: list[str]) -> dict[str, set[int]]:
    """The lines of the files that were named."""
    lines: dict[str, set[int]] = {}
    for place in places:
        found = PLACE.fullmatch(place)
        path = (target / found["name"]).resolve() if found else target
        if not found or not path.is_file() or not path.is_relative_to(target):
            raise ValueError(f"{place} is no file in {target}.")
        try:
            count = len(_mutants.split_lines(_source(path.read_bytes()).text))
        except ValueError:
            count = 1  # What can't be read is told with the results.
        first = int(found["first"] or 1)
        last = int(found["last"] or found["first"] or count)
        if found["first"] and not 1 <= first <= min(last, count):
            raise ValueError(f"{place} names no line: {found['name']} has {_wording.plural(count, 'line')}, counted from 1.")
        lines.setdefault(path.relative_to(target).as_posix(), set()).update(range(first, min(last, count) + 1))
    return lines


def _python(text: str, lines: set[int]) -> dict[int, list[_line_mutants.Mistake]]:
    """The mistakes for lines of Python, as `line_mutants.mistakes` gives them for other languages. A few may not compile."""
    order, rows = list(PYTHON), _line_mutants.running(text, ".py").split("\n")
    found: dict[int, list[_line_mutants.Mistake]] = {}
    for mutant in sorted(_mutants.mutants(text, lines), key=lambda item: order.index(item["operator"])):
        start, end, new = mutant["edit"]
        number = mutant["operator"] == "constant" and new.lstrip("-").isdigit()
        if not number or _line_mutants.NUMBER.match(text, start):
            found.setdefault(mutant["line"], []).append((PYTHON[mutant["operator"]] or f"“{text[start:end]}” is “{new}”", (start, end, new)))
        if mutant["operator"] == "condition" and mutant["line"] <= len(rows) and (stopped := _line_mutants.stops(rows, mutant["line"] - 1, ".py")):
            found[mutant["line"]].append((_line_mutants.NEVER, (start, end, stopped[2])))
    return found


def _same(text: str, one: tuple[int, int, str], other: tuple[int, int, str]) -> bool:
    """Whether two edits make the same of a text, but for spaces."""
    first, last = min(one[0], other[0]), max(one[1], other[1])
    return len({"".join(f"{text[first:start]}{new}{text[end:last]}".split()) for start, end, new in (one, other)}) == 1


def _broken(name: str, source: Source, lines: set[int]) -> tuple[dict[int, list[_line_mutants.Mistake]], set[int]]:
    """The mistakes for these lines of a file, and the lines where one costs most. An error says in words why there are none."""
    suffix = PurePosixPath(name).suffix.lower()
    if DECLARES.search(name):
        raise ValueError("it only declares types")
    if suffix != ".py" and suffix not in _code_marks.SUFFIXES:
        raise ValueError(f"{_policy.PRODUCT} can't make mistakes in this kind of file")
    try:
        found = _python(source.text, lines) if suffix == ".py" else _line_mutants.mistakes(source.text, suffix, lines)
    except SyntaxError as exc:
        raise ValueError(f"Python {platform.python_version()} can't read line {exc.lineno}: {exc.msg}") from exc
    except RecursionError as exc:
        raise ValueError("its code is nested too deeply") from exc
    risky = _risky_mutants.mistakes(source.text, suffix, lines)
    for line, made in risky.items():
        found[line] = [*made, *(plain for plain in found.get(line, []) if not any(_same(source.text, plain[1], edit) for _, edit in made))]
    if not found:
        raise ValueError("no ready-made mistake fits these lines")
    return found, set(risky)


def ordered(rows: list[Any], risky: Callable[[Any], bool]) -> list[Any]:
    """The rows where a mistake costs most, then the others, each spread so that a short run still sees every part."""
    return [row for _, row in sorted(enumerate(rows), key=lambda item: (not risky(item[1]), item[0] * 0.6180339887 % 1))]


def _mistakes(place: _mutation_workspace.Workspace, changed: dict[str, set[int]], until: float) -> tuple[list[Row], dict[str, Source], dict[str, str], int]:
    """The mistakes to try, line by line; their files; why others have none; and how many lines there was no time to read."""
    rows: list[Row] = []
    risky: set[tuple[str, int]] = set()
    sources, why, late = {}, {}, 0
    for name, lines in changed.items():
        if time.monotonic() > until:
            late += len(lines)
            continue
        try:
            if (raw := place.read(name)) is None:
                raise ValueError("it is left out of the copy, like ignored folders and .env files")
            sources[name] = _source(raw, name.lower().endswith(".py"))
            found, costly = _broken(name, sources[name], lines)
            rows += [(name, line, made) for line, made in sorted(found.items())]
            risky |= {(name, line) for line in costly}
        except ValueError as exc:
            why[name] = str(exc)
    return ordered(rows, lambda row: row[:2] in risky), sources, why, late


@contextlib.contextmanager
def _copied(target: Path, argv: list[str], keep: list[str], git: bool = True) -> Iterator[tuple[_mutation_workspace.Workspace, list[str], dict[str, str], dict[str, Any]]]:
    """A copy of the project, the test command and its variables as they are there, and what to tell about them."""
    with ThrowawayFolder(prefix=f"{_policy.PRODUCT}-gaps-") as temporary:
        copy = Path(temporary).resolve() / "target"
        notes = _project_copy.copy_project(target, None, copy) if git else _mutation_workspace.copy_folder(target, copy)
        _mutation_workspace.link_packages(target, copy)
        env, dropped, _ = _project_copy.clean_environment(copy, keep, target)
        yield (_mutation_workspace.Workspace(copy, target), _project_copy.command_in_copy(argv, copy, target), env,
               {**({"copy_notes": notes[:10]} if notes else {}), **({"dropped_env": dropped} if dropped else {})})


class _Tests:
    """The test command in the copy, for as long as there is time."""

    def __init__(self, place: _mutation_workspace.Workspace, command: list[str], env: dict[str, str], ends: float, spare: float) -> None:
        self.place, self.command, self.env, self.ends, self.spare = place, command, env, ends, spare
        self.longest = self.usual = 0.0  # Seconds that the first run took, and those of the longest one that passed since.
        self.last: dict[str, Any] = {}  # How the latest run ended.

    @property
    def limit(self) -> float:
        """A mistake that keeps the tests busy for longer than this is noticed."""
        return max(self.longest, self.usual * 3 + 10)

    def left(self) -> float:
        return self.ends - self.spare - time.monotonic()

    def first(self) -> dict[str, Any]:
        self.last = result = _child_process.execute(self.command, self.place.copy, timeout=self.left(), env=self.env, inherit_env=False, output_limit=TAIL)
        self.longest = self.usual = result["seconds"]
        return result

    def begin(self, budget: float, about: dict[str, Any], limits: str) -> None:
        """The first run, which has to pass, in time, having run a test."""
        first = self.first()
        _project_copy.refuse_installed(self.place.folder, self.place.target)
        if first["timed_out"]:
            raise _sealed.SealError("tests-too-slow", f"One run of the tests took more than the {budget:g} seconds there were. Name the tests that "
                                    "belong to this code instead of all of them, or give more time with --budget.", **about, **_ended(first))
        if not _project_copy.passed(first):
            raise _sealed.SealError("tests-fail-already", f"The tests fail in the copy before anything is changed. {limits}", **about, **_ended(first))
        about["tests"] = _run_counts.read(first["stdout"], first["stderr"], root=self.place.copy)
        if nothing := _run_counts.problem(about["tests"]):
            raise _sealed.SealError("no-tests-ran", f"It passed, but {nothing}. Name a command that runs the tests.", **about, **_ended(first))

    def settle(self, name: str, source: Source, about: dict[str, Any]) -> None:
        """Before the first mistake: learn how long a run takes, where a compiler has kept its work."""
        if self.place.restore() and self.rehearse(name, source.encoded(source.text + "\n")) is False and self.passes() is False:
            raise self.unstable(about)

    def rehearse(self, name: str, data: bytes) -> bool | None:
        """Learn from a change that changes nothing how long a run takes when a compiler has kept its work. The first run had to build everything."""
        self.usual = 0.0
        if not (passed := self.passes(name, data)):
            self.usual = self.longest
        return passed

    def passes(self, name: str | None = None, data: bytes = b"") -> bool | None:
        """Whether they pass with this in place of a file. None when the time is up before they tell."""
        after = self.usual * ROOM if name else 0  # The last run, which changes nothing, has to fit as well.
        if name and self.left() - after < self.usual * ROOM:
            return None
        self.place.restore()
        if name:
            self.place.write(name, data)
        allowed = min(self.limit, self.left() - after)
        if allowed <= 0:
            return None
        self.last = result = _child_process.execute(self.command, self.place.copy, timeout=allowed, env=self.env, inherit_env=False, output_limit=TAIL)
        if result["timed_out"] and allowed < self.limit:
            return None
        if passed := _project_copy.passed(result):
            self.usual = max(self.usual, result["seconds"])
        return passed

    def unstable(self, about: dict[str, Any]) -> _sealed.SealError:
        """The unchanged tests passed before, and the latest run says that they no longer do."""
        said = (f"A later run of the unchanged tests was stopped after {self.limit:.0f} seconds, where {max(self.usual, 1):.0f} is usual. Either this computer is "
                "busy with something else or a test hangs now and then, so what seemed noticed may only have been slow. Try again when less is running."
                if self.last["timed_out"] else "The unchanged tests failed on a later run, although the copy was put back as it was. They depend on something "
                "outside it, such as a database, the time or chance, so nothing here can be trusted.")
        return _sealed.SealError("tests-unstable", said, **about, **_ended(self.last))


def _ended(run: dict[str, Any]) -> dict[str, Any]:
    """How a run ended, with the last of what it printed: there it names the test that failed."""
    return {"exit_code": run["returncode"], **{f"{name}_tail": _redaction.redact(run[name], cut=bool(run.get(f"{name}_truncated")))[-2000:] for name in ("stdout", "stderr")}}


class _Found(NamedTuple):
    """What the runs said."""
    noticed: Counter[str]  # Mistakes in each file that failed a test.
    stopped: Counter[str]  # Those among them that only kept the tests busy until they were stopped.
    unnoticed: list[tuple[str, int, str]]
    loaded: dict[str, bool]  # Files with a gap, and whether a test fails when all of one is broken.
    waiting: deque[Row]  # What there was no time for.

    @property
    def tried(self) -> int:
        return self.noticed.total() + len(self.unnoticed) + sum(not loaded for loaded in self.loaded.values())


def _judge(tests: _Tests, rows: list[Row], sources: dict[str, Source]) -> _Found:
    found = _Found(Counter(), Counter(), [], {}, deque(rows))
    while found.waiting:
        name, line, made = row = found.waiting.popleft()
        if not found.loaded.get(name, True):
            continue
        what, edit = made[0]
        text = sources[name].edited(*edit)
        if name.lower().endswith(".py") and not _mutants.compiles(text):  # Any test that loads the file would notice.
            if made[1:]:
                found.waiting.appendleft((name, line, made[1:]))
            continue
        passed = tests.passes(name, sources[name].encoded(text))
        if passed and not found.noticed[name] and name not in found.loaded:
            broken = tests.passes(name, sources[name].encoded(BROKEN.get(PurePosixPath(name).suffix.lower(), "}}} broken on purpose\n")))
            if broken is not None:
                found.loaded[name] = not broken
            passed = None if broken is None else passed
        if passed is None:
            found.waiting.appendleft(row)
            break
        if not passed:
            found.noticed[name] += 1
            found.stopped[name] += tests.last["timed_out"]
            if made[1:]:  # A subtler one on this line comes after every line had its first.
                found.waiting.append((name, line, made[1:]))
        elif found.loaded.get(name, True):
            found.unnoticed.append((name, line, what))
    return found


def find(target: Path, argv: list[str], changed: dict[str, set[int]], *, budget: float, keep: list[str], git: bool = True) -> dict[str, Any]:
    started = time.monotonic()
    with _copied(target, argv, keep, git) as (place, command, env, about):
        took = time.monotonic() - started  # Clearing the copy away takes no longer.
        rows, sources, why, late = _mistakes(place, changed, (time.monotonic() + started + budget) / 2)
        found = _Found(Counter(), Counter(), [], {}, deque())
        if rows or late:
            tests = _Tests(place, command, env, started + budget, took + SPARE)
            if not rows or tests.left() <= 0:
                raise _sealed.SealError("copy-too-slow", f"Copying the project and reading the change took {time.monotonic() - started:.0f} of the {budget:g} seconds "
                                        "there were, which leaves too few for the tests. Give more time with --budget.", **about)
            tests.begin(budget, about, _project_copy.COPY_LIMITS if git else _mutation_workspace.LIMITS)
            tests.settle(rows[0][0], sources[rows[0][0]], about)
            found = _judge(tests, rows, sources)
            last = tests.passes() if found.tried else True
            if last is None:
                about["note"] = "The time was up before a last run without a mistake, so a test that fails now and then would not have shown."
            elif not last:
                raise tests.unstable(about)
    code = {name: _mutants.split_lines(source.text) if name.lower().endswith(".py") else source.text.split("\n") for name, source in sources.items()}
    return {"success": True, "command": argv, "seconds": round(time.monotonic() - started, 1), "files": len(changed),
            "lines": sum(map(len, changed.values())), "tried": found.tried, "noticed": found.noticed.total(), "stopped_at_limit": found.stopped.total(),
            "unnoticed": [{"path": name, "line": line, "when": _redaction.redact(what), "code": _redaction.redact(" ".join(code[name][line - 1].split()))[:160]}
                          for name, line, what in sorted(found.unnoticed)],
            "not_loaded": sorted(name for name, loaded in found.loaded.items() if not loaded),
            "lines_left": len({(name, line) for name, line, _ in found.waiting if found.loaded.get(name, True)}) + late,
            "cannot_change": [{"path": name, "why": reason} for name, reason in sorted(why.items())], **about}


def _text(report: dict[str, Any]) -> list[str]:
    if not report["success"]:
        tail = report.get("stdout_tail", "") + report.get("stderr_tail", "")
        return [report["error"], *report.get("copy_notes", []), *(["", *tail.strip().splitlines()[-20:]] if tail.strip() else [])]
    if "tried" not in report:
        return [report["note"]]
    lines = [f"{_wording.plural(report['tried'], 'small mistake')} in {_wording.plural(report['files'], 'file')}, one at a time: "
             f"the tests noticed {report['noticed']} ({report['seconds']:.0f} s)." if report["tried"] else "No mistake was tried."]
    if report["stopped_at_limit"]:
        lines.append(f"{report['stopped_at_limit']} of these only made the tests run far longer than usual, until they were stopped. On a busy computer that can happen without a mistake.")
    if "note" in report:
        lines.append(report["note"])

    def group(title: str, rows: list[str], *end: str) -> None:
        if rows:
            lines.extend(["", title, *(f"  {row}" for row in rows[:SHOWN]), *([f"  and {len(rows) - SHOWN} more"] if len(rows) > SHOWN else []), *end])

    group("No test loads", report["not_loaded"], "  With the whole file broken, the tests still pass. They may load another copy, such as an installed one.")
    # Where not every gap is shown, what costs most comes first and a slip in a sign or a number last.
    missed = sorted(report["unnoticed"], key=lambda item: (item["when"].startswith("“"), not item["when"].startswith("without")))
    missed = sorted(missed[:SHOWN], key=lambda item: (item["path"], item["line"])) + missed[SHOWN:]
    group("No test notices when", [f"{item['path']}:{item['line']}  {item['when']}: {item['code']}" for item in missed])
    group("Not tried to the end", [*([f"{_wording.plural(report['lines_left'], 'line')}: the time was up. Give it more with --budget."] if report["lines_left"] else []),
                                   *(f"{row['path']}: {row['why']}" for row in report["cannot_change"])])
    return lines


def run(args: argparse.Namespace) -> int:
    try:
        target = _storage.resolve_path(args.target_dir)
        argv = args.command_argv[1:] if args.command_argv[:1] == ["--"] else args.command_argv
        if not argv or not all(argv):
            raise ValueError("Pass the test command after --, such as -- npm test.")
        if not 0 < args.budget <= 86400:
            raise ValueError("Give --budget from 1 to 86400 seconds.")
        _project_copy.check_kept_names(args.keep_env)
        about: dict[str, Any] = {}
        git = True
        try:
            _provenance.repo_root(target)
        except ValueError as exc:
            if not args.places:
                raise ValueError(f"Name the files to try with --file: only Git can say what changed, and here it says “{str(exc.__cause__ or exc).splitlines()[0]}”.") from exc
            git = False
        if args.places:
            changed = _asked(target, args.places)
        else:
            base = _change_range.base_commit(target, args.base)
            changed, generated = _changed_sources.changed_lines(None, target, _sealed.Archive("", {}, [], [], 0.0, base), exact=True)
            about = {"base": base, **({"generated": generated} if generated else {})}
        if not changed:
            about |= {"success": True, "note": "No line of code changed outside the tests. Name a file with --file to try one anyway."}
        else:
            about |= find(target, argv, changed, budget=args.budget, keep=args.keep_env, git=git)
    except _sealed.SealError as exc:
        return _output.print_json({"success": False, "error_code": exc.code, "error": str(exc), **exc.details}, 1, text=_text)
    except (OSError, ValueError, subprocess.SubprocessError, _integrity.IntegrityError) as exc:
        return _output.print_json({"success": False, "error": str(exc)}, 1, text=_text)
    return _output.print_json(about, text=_text)
