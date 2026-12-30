"""Mutation testing with nicodeen's own Python mutants: choose them, run the tests on each, and note which lines had none."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from ..core.policy import PRODUCT
from .changed_sources import line_ranges
from .mutants import BUILTIN, STATEMENT_OPERATORS, build, mutants, split_lines
from .project_copy import COPY_LIMITS, passed, run_altered, run_tests, tails
from .proof_inputs import HAND_WRITTEN
from .sealed import COMMENTS, SealError

CONTROL = f"{PRODUCT} mutation control"
MAX_MUTANTS = 100


def _unstable(result: dict) -> SealError:
    return SealError("mutation-suite-unstable", "The unchanged tests failed on a later run in the copy: they depend on "
                     "files, databases or counters earlier runs leave, so mutant kills cannot be trusted.", **tails(result))


def _sample(items: list, limit: int) -> list:
    return items if len(items) <= limit else [items[index * len(items) // limit] for index in range(limit)]


def _candidates(root: Path, changed: dict[str, set[int]]) -> tuple[list[tuple[str, dict]], list[tuple[str, dict]],
                                                                   list[str], list[tuple[str, int]]]:
    """Unbuilt mutants for changed lines under root, every file's existing-operator mutants and then every file's
    statement mutants; files that cannot be mutated; and line counts of parsed files."""
    existing, statements, unmutated, parsed = [], [], [], []
    for name, lines in changed.items():
        try:
            if not name.endswith(".py"):
                raise ValueError(name)
            text = (root / name).read_text(encoding="utf-8")
            found = mutants(text, lines)
        except (OSError, SyntaxError, ValueError, RecursionError):
            unmutated.append(name)
            continue
        for mutant in found:
            (statements if mutant["operator"] in STATEMENT_OPERATORS else existing).append((name, mutant))
        parsed.append((name, len(split_lines(text))))
    return existing, statements, unmutated, parsed


def _considered(changed: dict[str, set[int]], candidates: list[tuple[str, dict]], chosen: list[tuple[str, dict]],
                parsed: list[tuple[str, int]]) -> tuple[list[str], dict[str, list[list[int]]]]:
    """Files mutated in full, and per parsed file the [start, end] ranges of changed lines whose every candidate ran:
    there a line without a mutant had nothing to mutate."""
    ran = {(name, mutant["operator"], mutant["edit"]) for name, mutant in chosen}
    skipped: dict[str, set[int]] = {}
    for name, mutant in candidates:
        if (name, mutant["operator"], mutant["edit"]) not in ran:
            skipped.setdefault(name, set()).update(range(mutant["line"], mutant["end_line"] + 1))
    full = [name for name, count in parsed if changed[name] == set(range(1, count + 1)) and name not in skipped]
    lines = {name: [list(span) for span in line_ranges(changed[name] - skipped.get(name, set()))] for name, _ in parsed}
    return full, lines


@dataclass(frozen=True)
class _Selection:
    chosen: list[tuple[str, dict]]
    available: int
    unmutated: list[str]
    paths: list[str]
    lines: dict[str, list[list[int]]]


def select_mutants(root: Path, changed: dict[str, set[int]]) -> _Selection:
    """The built-in mutants a run builds for the change under root. Existing-operator mutants are sampled as they
    were before statement operators, and statement mutants take only the slots left, so every earlier mutant keeps
    its id. Wrong versions run beside these and never change them."""
    existing, statements, unmutated, parsed = _candidates(root, changed)
    chosen = _sample(existing, MAX_MUTANTS)
    chosen = chosen + _sample(statements, MAX_MUTANTS - len(chosen))  # A new list: _sample may return existing itself.
    paths, lines = _considered(changed, existing + statements, chosen, parsed)
    return _Selection(chosen, len(existing) + len(statements), unmutated, paths, lines)


def _status(copy: Path, name: str, source: str | None, argv: list[str], env: dict[str, str], limit: float) -> str:
    """A mutant's status: error when it does not compile, so it never runs; else what the tests make of it."""
    if source is None:
        return "error"
    result = run_altered(copy, [name], lambda _name, _raw: source.encode("utf-8"), argv, env, limit)
    return "timeout" if result["timed_out"] else "survived" if result["returncode"] == 0 else "killed"


def wrong_version_row(index: int, version: dict) -> dict:
    """A wrong version's record fields before it runs."""
    return {"id": f"H{index:03d}", "path": version["path"], "line": version["line"], "end_line": version["end_line"],
            "operator": HAND_WRITTEN, "description": version["description"], "original": version["original"],
            "mutated": version["mutated"], "origin": HAND_WRITTEN, "edited": version["edited"]}


def run_builtin(copy: Path, env: dict[str, str], argv: list[str], changed: dict[str, set[int]],
                timeout: float, estimate: bool, wrong: list[dict]) -> dict:
    selection = select_mutants(copy, changed)
    chosen = selection.chosen
    baseline = run_tests(argv, copy, env, timeout)
    if not passed(baseline):
        raise SealError("mutation-baseline-failed", f"The tests fail in the copy before any mutation. {COPY_LIMITS} "
                        "Make them pass there first.", **tails(baseline))
    summary = {"tool": BUILTIN, "available": selection.available, "unmutated": selection.unmutated}
    if estimate:  # A full run adds a second baseline, two controls, the mutants and a final run.
        runs = len(chosen) + len(wrong)
        return {**summary, "mutants": len(chosen), "wrong_versions": len(wrong), "baseline_seconds": baseline["seconds"],
                "projected_seconds": round(baseline["seconds"] * (runs + 5 if runs else 1), 1)}
    limit = min(timeout, baseline["seconds"] * 3 + 10)
    modules = sorted({name for name, _ in chosen} | {version["path"] for version in wrong if version["path"].endswith(".py")})
    # Other files a wrong version edits get a comment line, so a suite that checks their bytes cannot kill it.
    marked = [name for name in sorted({version["path"] for version in wrong} - set(modules))
              if with_comment(name, (copy / name).read_bytes()) is not None]
    controls = {"baseline_seconds": baseline["seconds"], "negative": None, "positive": None}
    if modules or marked:
        if not passed(again := run_tests(argv, copy, env, limit)):
            raise _unstable(again)
        negative = run_altered(copy, modules + marked, _inert, argv, env, limit)
        if not passed(negative):
            raise SealError("mutation-suite-nonspecific", "The tests fail when a no-op line is added to changed code, so "
                            "they check source bytes or syntax trees, not behavior. Leave those checks out of the "
                            "mutation command with the test tool's selection options.", **tails(negative))
        controls["negative"] = "passed"
        if modules:
            positive = run_altered(copy, modules, lambda _name, _raw: f'raise RuntimeError("{CONTROL}")\n'.encode(),
                                   argv, env, limit)
            if passed(positive):
                raise SealError("mutation-sandbox-not-loaded", "The tests pass while every changed module raises on "
                                "import: they load code from outside the copy (an installed package or absolute path) or "
                                "never import it.", modules=modules)
            controls["positive"] = "failed"
        if marked:
            controls["marked"] = marked
    records = []
    for index, (name, mutant) in enumerate(chosen, 1):
        source, mutated, compiles = build((copy / name).read_text(encoding="utf-8"), mutant)
        records.append({"id": f"M{index:03d}", "path": name, **{key: mutant[key] for key in (
            "line", "end_line", "operator", "description", "original")}, "mutated": mutated,
            "status": _status(copy, name, source if compiles else None, argv, env, limit), "suite": None, "killed_by": []})
    for index, version in enumerate(wrong, 1):  # After the built-in mutants, so their ids never move.
        status = _status(copy, version["path"], version["source"] if version["compiles"] else None, argv, env, limit)
        records.append({**wrong_version_row(index, version), "status": status, "suite": None, "killed_by": []})
    if records and not passed(final := run_tests(argv, copy, env, limit)):
        raise _unstable(final)
    return {**summary, "controls": controls, "mutants": records, "paths": selection.paths, "lines": selection.lines}


def with_comment(name: str, raw: bytes) -> bytes | None:
    """The file with a comment line appended, or None when its kind takes none."""
    comment = COMMENTS.get(PurePosixPath(name).suffix.lower())
    if not comment or (name.endswith(".php") and raw.rstrip().endswith(b"?>")):
        return None
    return raw + (b"\n" if raw and not raw.endswith(b"\n") else b"") + f"{comment} {CONTROL}\n".encode()


def _inert(name: str, raw: bytes) -> bytes:
    """The file with a line that changes no behavior: a no-op statement in Python, else a comment line."""
    if name.endswith(".py"):
        return raw + f"\npass  # {CONTROL}\n".encode()
    commented = with_comment(name, raw)
    return raw if commented is None else commented
