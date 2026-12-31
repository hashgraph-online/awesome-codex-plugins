"""Proof-weighted review map: which changed lines tests prove, which they only run, and which nothing runs."""

from __future__ import annotations

import ast
from bisect import bisect_left, bisect_right
from collections.abc import Callable
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tokenize
from typing import Any
import unicodedata

from ..checks import mutable_inputs, verification, verification_allowance
from ..core import command_args, managed_path, output, storage, wording
from ..core.policy import ENV_PREFIXES, PLAN_OUTPUTS, STATE_DIRS
from ..core.recognize_tests import is_test_path
from ..plan import sections
from ..testing import proof_inputs, wrong_versions
from ..testing.mutants import BUILTIN, STATEMENT_OPERATORS

STATUSES = ("proven", "weak", "unproven")
RECORDS = ("implementation", "code_review")
SAVED = {"review_map": "review-map.json", "markdown": "review-map.md", "pr_snippet": "review-map-pr.md"}
REPORT_SLACK_SECONDS = 2.0  # filesystem timestamps can trail the receipt clock
COVERAGE_SOURCES = ("integration", "captured", "supplied", "none")
PYTHON_SUFFIXES = {".py", ".pyi"}
# A line holding only one of these and a colon has no statement of its own: it runs when its block's first one does.
BLOCK_KEYWORDS = {"else", "try", "finally"}
BLOCK_OPENER = re.compile(r"\s*(?:\}\s*)?(?:else|finally|try|do)\b[^;]*[:{]\s*$")
LAYOUT_TOKENS = {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENCODING,
                 tokenize.ENDMARKER}

PROSE_SUFFIXES = {".md", ".markdown", ".rst", ".txt", ".adoc", ".org"}
PROSE_NAMES = {"LICENSE", "NOTICE", "COPYING", "AUTHORS", "CHANGELOG", "CONTRIBUTORS", "README"}
# Plain text that build tools read is code whatever its suffix: pip requirements and constraints, in files or folders
# named for them, and CMake, Meson and runtime pins.
BUILD_TEXT = re.compile(r"(?:.*/)?(?:[^/]*(?:requirements|constraints)[^/]*(?:/.*)?|CMakeLists|meson_options|runtime)"
                        r"\.txt", re.IGNORECASE)
GENERATED_NAMES = {"package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml", "go.sum",
                   "Cargo.lock", "uv.lock", "poetry.lock", "Gemfile.lock", "composer.lock", "Pipfile.lock"}
METADATA_NAMES = {".gitignore", ".gitattributes", ".gitmodules", ".editorconfig", ".mailmap"}

# Comment syntax per suffix: line prefixes, then (open, close) block pairs that start a line.
HASH = (("#",), ())
SLASH = (("//",), (("/*", "*/"),))
DASH = (("--",), (("/*", "*/"),))
COMMENTS = {
    **dict.fromkeys((".py", ".pyi", ".pyx", ".sh", ".bash", ".zsh", ".pl", ".pm", ".r", ".ex", ".exs", ".jl"), HASH),
    ".rb": (("#",), (("=begin", "=end"),)),
    ".php": (("//", "#"), (("/*", "*/"),)),
    **dict.fromkeys((".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts", ".java", ".kt", ".kts", ".go",
                     ".rs", ".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".hh", ".m", ".mm", ".cs", ".swift", ".scala",
                     ".groovy", ".dart", ".zig", ".sol"), SLASH),
    ".sql": DASH,
    ".lua": (("--",), (("--[[", "]]"),)),
    ".hs": (("--",), (("{-", "-}"),)),
    **dict.fromkeys((".vue", ".svelte"), (("//",), (("/*", "*/"), ("<!--", "-->")))),
    **dict.fromkeys((".html", ".htm", ".xml"), ((), (("<!--", "-->"),))),
}
# Suffixes coverage tools measure; any other file is scored only when a coverage report instruments it.
CODE_SUFFIXES = set(COMMENTS) - {".html", ".htm", ".xml"}

DECISION_RE = re.compile(r"\b(?:if|elif|for|foreach|while|case|catch|except|when|unless|until|rescue|and|or)\b"
                         r"|&&|\|\||\?\?| \? ", re.I)
# Whole identifier tokens after camelCase/snake_case splits: "auth" never matches "author" or "authority".
SENSITIVE = {
    "auth": re.compile(r"o?auth(?:[nz]|entic\w*|ori[sz]\w*)?\d*|log(?:in|out)s?|sign(?:in|up)s?|passw(?:or)?ds?"
                       r"|credentials?|tokens?|jwts?|acls?|rbac|permissions?|secrets?|csrf"
                       r"|(?:en|de|b|s)?crypt(?:o|ed|ion|ions|ing|s|ograph\w*)?"
                       r"|sso|saml|mfa|t?otp"),
    # Not "ledger": it names any kept record, so accounting code counts only where it uses another of these words.
    "money": re.compile(r"pay(?:ments?|outs?|ees?|ers?|able|roll)?|billing|bills?|invoices?|pric(?:e|es|ing)"
                        r"|amounts?|currenc(?:y|ies)|refunds?|charges?|wallets?|balances?|tax(?:es)?"
                        r"|fees?|money|cash|checkout|subscriptions?|stripe|paypal|cents|discounts?|coupons?"
                        r"|salar(?:y|ies)"),
    "migrations": re.compile(r"migrat\w*|alembic|flyway|liquibase|ddl"),
    "concurrency": re.compile(r"thread\w*|locks?|locking|locked|unlock\w*|mutex\w*|semaphores?|atomic\w*"
                              r"|concurren\w*|deadlocks?|races?|goroutines?|synchronized|volatile|multiprocess\w*"
                              r"|executors?|asyncio|flock|fcntl|barriers?|rwlocks?|spinlocks?"),
}
SQL_DDL_RE = re.compile(r"\b(?:alter|create|drop)\s+(?:table|index|column)\b|\badd\s+column\b"
                        r"|\brename\s+(?:column|table)\b", re.I)


_plural = wording.plural  # review_packet and review_findings import it under this name


def _span(start: int, end: int) -> str:
    return str(start) if start == end else f"{start}-{end}"


def _tokens(text: str) -> set[str]:
    """Words of each identifier after camelCase and snake_case splits, plus each identifier joined: signIn, log_in."""
    tokens = set()
    for name in re.findall(r"[A-Za-z0-9_]+", text):
        split = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", name))
        tokens.update(word.lower() for word in re.findall(r"[A-Za-z0-9]+", split))
        tokens.add(name.replace("_", "").lower())
    return tokens


def sensitive_tags(path: str, lines) -> list[str]:
    tokens = _tokens(path).union(*(_tokens(line) for line in lines))
    tags = {name for name, pattern in SENSITIVE.items() if any(pattern.fullmatch(token) for token in tokens)}
    if path.lower().endswith(".sql") or any(SQL_DDL_RE.search(line) for line in lines):
        tags.add("migrations")
    return sorted(tags)


def is_prose(name: str) -> bool:
    """Documentation by suffix, or by a conventional name such as LICENSE without one, unless a build tool reads it."""
    path = PurePosixPath(name)
    return not BUILD_TEXT.fullmatch(name) and (
        path.suffix.lower() in PROSE_SUFFIXES or (not path.suffix and path.name.upper() in PROSE_NAMES))


def _unscored_kind(item: dict, lines: list[str] | None, measured: bool) -> str | None:
    path = PurePosixPath(item["path"])
    if item["kind"] == "deleted":
        return "deleted"
    if item["binary"]:
        return "binary"
    if lines is None:  # a symlink or submodule, or an oversized or undecodable file
        return "non-text"
    if is_test_path(item["path"]):
        return "tests"
    if is_prose(item["path"]):
        return "prose"
    if path.name in GENERATED_NAMES or path.suffix == ".lock":
        return "generated"
    if path.name in METADATA_NAMES:
        return "metadata"
    if not item["added"]:
        if item["removed"]:
            return "removals"
        return item["kind"] if item["kind"] in {"renamed", "copied"} else (
            "empty" if item["kind"] in {"added", "untracked"} else "mode")
    return None if measured or path.suffix.lower() in CODE_SUFFIXES else "unmeasured"


def _inert_statements(tree: ast.Module) -> set[ast.stmt]:
    """Statements that compile to no code, which coverage.py never reports: docstrings, global and nonlocal, and
    bare annotations of local names."""
    found: set[ast.stmt] = set()
    pending: list[tuple[ast.AST, bool]] = [(tree, False)]
    while pending:
        node, local = pending.pop()
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                found.add(first)
        for child in ast.iter_child_nodes(node):
            if not isinstance(child, (ast.stmt, ast.excepthandler, ast.match_case)):
                continue  # expressions hold no statements
            if isinstance(child, (ast.Global, ast.Nonlocal)) or (
                    local and isinstance(child, ast.AnnAssign) and child.value is None and isinstance(child.target, ast.Name)):
                found.add(child)
            pending.append((child, isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
                            or (local and not isinstance(child, ast.ClassDef))))
    return found


def _python_layout(lines: list[str]) -> tuple[set[int], dict[int, int]] | None:
    """Python lines nothing measures, and the line coverage.py reports each other line on: its statement's first
    line, or for an else, try or finally line the first statement of its block. None when the text is not Python."""
    source = "\n".join(lines).removeprefix("﻿") + "\n"
    try:
        tree = ast.parse(source)
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (SyntaxError, ValueError, RecursionError, MemoryError, tokenize.TokenError):
        return None
    logical, code, start, words = [], set(), None, []
    for token in tokens:
        if token.type == tokenize.NEWLINE and start is not None:
            logical.append((start, token.start[0], words))
            start, words = None, []
        elif token.type not in LAYOUT_TOKENS:  # comment and blank lines inside a statement stay out of code
            start = token.start[0] if start is None else start
            words.append(token.string)
            code.update(range(token.start[0], token.end[0] + 1))
    inert, only_inert = _inert_statements(tree), {}
    for node in ast.walk(tree):  # per start line: does every statement starting there compile to nothing?
        if isinstance(node, ast.stmt):
            only_inert[node.lineno] = only_inert.get(node.lineno, True) and node in inert

    def compiles(first: int, last: int) -> bool:  # an else or except line starts no statement, yet it stays
        flags = [only_inert[number] for number in range(first, last + 1) if number in only_inert]
        return not flags or not all(flags)

    kept = [(first, last, words) for first, last, words in logical if compiles(first, last)]
    noncode = set(range(1, len(lines) + 1)) - {number for first, last, _ in kept for number in range(first, last + 1)
                                                if number in code}
    anchors = {}
    for index, (first, last, words) in enumerate(kept):
        opener = len(words) == 2 and words[0] in BLOCK_KEYWORDS and words[1] == ":" and index + 1 < len(kept)
        for number in range(first, last + 1):
            anchors[number] = kept[index + 1][0] if opener else first
    return noncode, anchors


def _layout(path: str, lines: list[str]) -> tuple[set[int], dict[int, int], bool]:
    """Lines nothing measures, the line each other line is measured on, and whether that mapping is exact: Python's
    is; elsewhere a line no report measures takes the status of its nearest measured neighbor."""
    if PurePosixPath(path).suffix.lower() in PYTHON_SUFFIXES and (python := _python_layout(lines)) is not None:
        return (*python, True)
    return _comment_lines(path, lines), {}, False


def _comment_lines(path: str, lines: list[str]) -> set[int]:
    """Blank and comment lines by comment syntax: nothing there executes, so nothing there is measured.

    A block comment counts only where it starts a line, so a glob such as "src/**/*.js" in code never hides the
    lines after it; an unknown suffix skips blank lines only."""
    prefixes, blocks = COMMENTS.get(PurePosixPath(path).suffix.lower(), ((), ()))
    skipped, closing = set(), None
    for number, text in enumerate(lines, start=1):
        rest, code = text.strip(), False
        while rest and not code:
            if closing:
                end = rest.find(closing)
                rest, closing = ("", closing) if end < 0 else (rest[end + len(closing):].lstrip(), None)
            elif opened := next((pair for pair in blocks if rest.startswith(pair[0])), None):
                rest, closing = rest[len(opened[0]):], opened[1]
            else:
                code = not (prefixes and rest.startswith(prefixes))
                rest = ""
        if not code:
            skipped.add(number)
    return skipped


def _coverage_lookup(entry: dict | None, lines: list[str]) -> Callable[[int], bool]:
    if entry is None:
        return lambda _: False
    executed = entry["executed"]
    instrumented = sorted(executed | entry["missing"])

    def covered(number: int) -> bool:
        if number in executed or number in entry["missing"]:
            return number in executed
        index = bisect_left(instrumented, number)
        if BLOCK_OPENER.match(lines[number - 1]):
            # An else, finally, try or do line runs when the block it opens runs.
            return index < len(instrumented) and instrumented[index] in executed
        # Continuation lines of a multi-line statement take the status of the statement's first line.
        return index > 0 and instrumented[index - 1] in executed
    return covered


def _index_mutants(mutations: dict | None, texts: dict[str, list[str]], changed: dict[str, set[int]],
                   current_digest: str | None):
    """Current mutants by line, lines whose mutants are stale, errored or skipped, the files mutated in full and the
    changed lines whose every mutant ran, and of those the files and lines whose mutation run saw this exact source:
    there a line with no mutant had nothing to mutate. Stale and ignored counts cover changed lines only, as the
    detected and surviving counts do."""
    stats = {"stale": 0, "ignored": 0}
    evidence = {"by_line": {}, "tainted": set(), "listed": set(), "tested": set(), "credited": set(),
                "uncredited": set(), "credited_lines": set(), "uncredited_lines": set(), "builtin": False}
    if mutations is None:
        return evidence, stats
    digest = mutations["snapshot_digest"]
    stale = digest is not None and current_digest is not None and digest != current_digest
    by_line, tainted, edited = evidence["by_line"], evidence["tainted"], set()
    for mutant in mutations["mutants"]:
        path, lines = mutant["path"], texts.get(mutant["path"])
        if lines is None:
            continue
        span = [(path, number) for number in range(mutant["line"], min(mutant["end_line"], len(lines)) + 1)]
        # Line endings may differ between the tool and Git; a carriage return inside a line is content.
        original = "\n".join(line.removesuffix("\r") for line in mutant["original"].split("\n"))
        if (stale or mutant["end_line"] > len(lines)
                or "\n".join(lines[mutant["line"] - 1:mutant["end_line"]]) != original):
            stats["stale"] += any(number in changed[path] for _, number in span)
            edited.add(path)  # this file changed after the mutation run
            tainted.update(span)
            continue
        # A wrong version spans the lines between its edits too, but changes only some of them: those its hunks
        # edit, when the row lists them, else those comparing its texts finds.
        if mutant.get("edited") is not None:
            span = [(path, number) for number in mutant["edited"]]
        elif mutant.get("origin") == proof_inputs.HAND_WRITTEN and mutant["mutated"] is not None:
            span = [(path, mutant["line"] + index) for index in wrong_versions.touched(original, mutant["mutated"])]
        if mutant["outcome"] == "ignored":
            stats["ignored"] += any(number in changed[path] for _, number in span)
            tainted.update(span)
        else:
            for key in span:
                by_line.setdefault(key, []).append(mutant)
    spans = mutations.get("lines") or {}
    listed = {item["path"] for item in mutations["mutants"]}
    evidence["listed"] = listed | set(spans)
    evidence["tested"] = listed if mutations["paths"] is None else mutations["paths"]
    evidence["builtin"] = mutations["tool"] in (BUILTIN, "python+stryker")
    if digest is not None and digest == current_digest:
        evidence["credited"] = evidence["tested"] - edited
        evidence["credited_lines"] = {(path, number) for path, ranges in spans.items() if path not in edited
                                      for number in changed.get(path, ()) if _within(ranges, number)}
    return evidence, stats


def _within(ranges: list[tuple[int, int]], number: int) -> bool:
    """Whether the number falls in one of the ordered, disjoint [start, end] ranges."""
    position = bisect_right(ranges, number, key=lambda span: span[0])
    return position > 0 and number <= ranges[position - 1][1]


def _proves(mutant: dict, number: int, builtin: bool) -> bool:
    """Whether a mutant proves the line: it was detected and changed what the line does. A built-in statement mutant
    drops, empties or moves a whole statement, which says nothing about the expressions on its later lines, so it
    proves only its first."""
    return mutant["outcome"] == "detected" and (
        mutant["line"] == number or not builtin or mutant["operator"] not in STATEMENT_OPERATORS)


def _classify(number: int, covered: bool, mutants: list[dict], proof: list[dict], tainted: bool, credit: bool) -> str:
    # A detected mutant proves its first line ran under a green suite; later lines of a block may not have.
    if not (covered or any(item["line"] == number for item in proof)):
        return "unproven"
    if tainted or any(item["outcome"] == "undetected" for item in mutants):
        return "weak"
    return "proven" if proof or credit else "weak"


def _reason(group: dict, unproven: str, path: str, evidence: dict) -> str:
    if group["status"] == "unproven":
        return unproven
    if group["survived"]:
        return _plural(len(group["survived"]), "surviving mutant")
    if group["status"] == "weak":
        keys = {(path, number) for number in group["numbers"]}
        return ("executed; mutants here are stale, errored or skipped" if group["tainted"] else
                "executed per a supplied report, which earns no whole-file credit" if path in evidence["uncredited"]
                else "executed per a supplied report, which earns no nothing-to-mutate credit"
                if keys & evidence["uncredited_lines"] else
                "executed; mutation results not bound to this source" if path in evidence["tested"] else
                "executed; no mutant at these lines" if path in evidence["listed"] else
                "executed, never mutation-tested")
    sealed = sum(item["suite"] == "sealed" for item in group["detected"].values())
    hand = sum(item.get("origin") == proof_inputs.HAND_WRITTEN for item in group["detected"].values())
    notes = [f"{sealed} by sealed tests"] * bool(sealed) + [f"{hand} {proof_inputs.HAND_WRITTEN}"] * bool(hand)
    detected = _plural(len(group["detected"]), "mutant") + " detected"
    return (f"{detected} ({', '.join(notes)})" if notes else detected) if group["detected"] else (
        "executed; nothing to mutate")


def _survivor(item: dict) -> dict:
    return {**{key: item[key] for key in ("id", "line", "end_line", "operator", "original", "mutated", "description")},
            **({"origin": item["origin"]} if item.get("origin") else {})}


def _file_map(item: dict, lines: list[str], entry: dict | None, evidence: dict, unproven: str):
    path, tainted = item["path"], evidence["tainted"]
    noncode, anchors, exact = _layout(path, lines)
    executed = entry["executed"] if entry else set()
    nearest = _coverage_lookup(entry, lines)
    groups: list[dict[str, Any]] = []
    found: dict[str, set[str]] = {"detected": set(), "undetected": set(), proof_inputs.HAND_WRITTEN: set()}
    for number in sorted(set(item["added"])):
        if number > len(lines) or number in noncode:
            continue
        here = evidence["by_line"].get((path, number), [])
        proof = [mutant for mutant in here if _proves(mutant, number, evidence["builtin"])]
        covered = anchors.get(number, number) in executed if exact else nearest(number)
        status = _classify(number, covered, here, proof, (path, number) in tainted,
                           path in evidence["credited"] or (path, number) in evidence["credited_lines"])
        # One range spans blank and comment lines, never an unchanged code line.
        if (not groups or groups[-1]["status"] != status
                or any(line not in noncode for line in range(groups[-1]["end"] + 1, number))):
            groups.append({"start": number, "end": number, "status": status, "numbers": [], "detected": {},
                           "survived": {}, "tainted": False})
        last = groups[-1]
        last["end"] = number
        last["numbers"].append(number)
        last["tainted"] |= (path, number) in tainted
        for mutant in here:
            found[mutant["outcome"]].add(mutant["id"])
            if mutant.get("origin") == proof_inputs.HAND_WRITTEN:
                found[proof_inputs.HAND_WRITTEN].add(mutant["id"])
            if mutant["outcome"] != "detected":
                last["survived"][mutant["id"]] = mutant
        last["detected"].update((mutant["id"], mutant) for mutant in proof)
    ranges, hotspots = [], []
    for group in groups:
        tests = [] if group["status"] == "unproven" else sorted(
            {test for mutant in group["detected"].values() for test in mutant["killed_by"]}
            or {test for number in group["numbers"] for test in (entry or {}).get("contexts", {}).get(
                anchors.get(number, number), ())})
        survivors = sorted(group["survived"].values(), key=lambda mutant: (mutant["line"], mutant["id"]))
        ranges.append({"start": group["start"], "end": group["end"], "status": group["status"],
                       "lines": len(group["numbers"]), "reason": _reason(group, unproven, path, evidence),
                       "tests": tests[:5],
                       "tests_total": len(tests), "detected": len(group["detected"]),
                       "survivors": [_survivor(mutant) for mutant in survivors]})
        if group["status"] != "proven":
            code = [lines[number - 1] for number in group["numbers"]]
            decisions = sum(len(DECISION_RE.findall(text)) for text in code)
            tags = sensitive_tags(path, code)
            gap = len(code) * (1.0 if group["status"] == "unproven" else 0.5)
            hotspots.append({"path": path, "start": group["start"], "end": group["end"], "status": group["status"],
                             "lines": len(code), "complexity": 1 + decisions, "tags": tags,
                             "score": round(gap * (1 + decisions) * (1 + 2 * len(tags)), 1)})
    counts = {status: sum(item["lines"] for item in ranges if item["status"] == status) for status in STATUSES}
    return ({"path": path, "kind": item["kind"], **counts, "removed": item["removed"], "ranges": ranges},
            hotspots, len(found["detected"]), len(found["undetected"]), len(found[proof_inputs.HAND_WRITTEN]))


def build(base: str, files: list[dict], read: Callable[[str], list[str] | None], coverage: dict | None,
          mutations: dict | None, *, coverage_source: str, current_digest: str | None) -> dict:
    """Classify each changed code line; coverage None means no coverage source at all.

    current_digest is the source digest the green receipt verified; mutation results bound to another digest are
    stale, and only results bound to this one credit a covered line that has no mutant."""
    mutated = set() if mutations is None else (
        {mutant["path"] for mutant in mutations["mutants"]} | (mutations["paths"] or set())
        | set(mutations.get("lines") or ()))
    texts, scored, unscored = {}, [], []
    for item in files:
        lines = None if item["kind"] == "deleted" or item["binary"] else read(item["path"])
        kind = _unscored_kind(item, lines, (coverage is not None and item["path"] in coverage)
                              or item["path"] in mutated)
        if kind:
            unscored.append({"path": item["path"], "kind": kind, "added": len(item["added"]), "removed": item["removed"]})
        else:
            texts[item["path"]] = [line.removesuffix("\r") for line in lines or []]
            scored.append(item)
    evidence, stats = _index_mutants(mutations, texts, {item["path"]: set(item["added"]) for item in scored},
                                     current_digest)
    if coverage_source == "supplied":  # a report not tied to the green run may predate this code
        evidence["uncredited"], evidence["credited"] = evidence["credited"], set()
        evidence["uncredited_lines"], evidence["credited_lines"] = evidence["credited_lines"], set()
    mapped, hotspots, detected, survived, hand = [], [], 0, 0, 0
    matched = sum(coverage is not None and item["path"] in coverage for item in scored)
    for item in scored:
        entry = None if coverage is None else coverage.get(item["path"])
        unproven = ("no coverage source" if coverage is None else "file missing from coverage" if entry is None
                    else "no green test executes these lines")
        file_map, spots, found, lived, written = _file_map(item, texts[item["path"]], entry, evidence, unproven)
        if file_map["ranges"]:
            mapped.append(file_map)
        else:  # only lines that carry no status changed
            unscored.append({"path": item["path"], "kind": "comments", "added": len(item["added"]),
                             "removed": item["removed"]})
        hotspots.extend(spots)
        detected, survived, hand = detected + found, survived + lived, hand + written
    # Any line no test runs outranks lines tests run, however long or complex.
    hotspots.sort(key=lambda spot: (spot["status"] != "unproven", -spot["score"], spot["path"], spot["start"]))
    totals = {status: sum(item[status] for item in mapped) for status in STATUSES}
    measured = sum(totals.values())
    return {
        "version": 1, "kind": "forge-review-map", "base": base,
        "coverage": {"source": coverage_source, "matched_files": matched},
        "mutation": {"source": None, "loaded": mutations is not None,
                     "tool": mutations["tool"] if mutations else None,
                     "detected": detected, "survived": survived, **({"hand_written": hand} if hand else {}), **stats,
                     "matched_files": sum(path in evidence["listed"] or path in evidence["tested"] for path in texts)},
        "summary": {"score": totals["proven"] * 100 // measured if measured else None, **totals,
                    "measured": measured, "survivors": survived},
        "hotspots": hotspots, "files": mapped, "unscored": unscored,
    }


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _shown(text: str) -> str:
    """Text that stays on one Markdown line: undecodable bytes as \\xNN, control and format characters escaped."""
    return "".join(f"\\x{ord(char) - 0xDC00:02x}" if "\udc80" <= char <= "\udcff"
                   else ascii(char)[1:-1] if unicodedata.category(char).startswith("C") else char for char in text)


def _code(text: str) -> str:
    """An inline code span that no backtick, newline or other character in the text can break."""
    shown = _shown(text)
    fence = "`" * (1 + max((len(run) for run in re.findall(r"`+", shown)), default=0))
    pad = " " if shown.startswith("`") or shown.endswith("`") else ""
    return f"{fence}{pad}{shown}{pad}{fence}"


def _diff(path: str, survivor: dict) -> list[str]:
    where = f"{path}:{_span(survivor['line'], survivor['end_line'])}"
    if survivor["mutated"] is None:  # the tool described the edit without giving its text
        what = " ".join((survivor["description"] or survivor["operator"] or "unnamed edit").split())
        return [f"Mutant {_shown(survivor['id'])} at {_code(where)}: {_shown(what)}."]
    hand = survivor.get("origin") == proof_inputs.HAND_WRITTEN
    origin = f" ({proof_inputs.HAND_WRITTEN})" if hand else ""
    edits = (wrong_versions.rows(survivor["original"], survivor["mutated"]) if hand else
             [*(f"-{line}" for line in survivor["original"].split("\n")),
              *(f"+{line}" for line in survivor["mutated"].split("\n") if survivor["mutated"])])
    body = [f"--- {_shown(where)}", f"+++ mutant {_shown(survivor['id'])}{origin}", *edits]
    fence = "`" * max(3, 1 + max((len(run) for run in re.findall(r"`+", "\n".join(body))), default=0))
    return [f"{fence}diff", *body, fence]


def _place(spot: dict) -> str:
    return f"{spot['path']}:{_span(spot['start'], spot['end'])}"


def _why(spot: dict) -> str:
    parts = [*spot["tags"]]
    if spot["complexity"] > 1:
        parts.append(_plural(spot["complexity"] - 1, "decision"))
    return " · ".join([*parts, _plural(spot["lines"], "line"), f"score {spot['score']:g}"])


def _sources(result: dict) -> str:
    mutation = result["mutation"]
    if mutation["loaded"]:
        notes = [f"{mutation['detected']} detected", f"{mutation['survived']} surviving"]
        notes += [f"{mutation['hand_written']} {proof_inputs.HAND_WRITTEN}"] if mutation.get("hand_written") else []
        notes += [f"{mutation['stale']} stale dropped"] if mutation["stale"] else []
        notes += [f"{mutation['ignored']} errored or skipped"] if mutation["ignored"] else []
        mutants = f"mutation results ({', '.join(notes)})"
    else:
        mutants = "no mutation results, so covered lines stay weak"
    return f"Base `{result['base'][:12]}` · coverage: {result['coverage']['source']} · {mutants}"


def render_markdown(result: dict) -> str:
    summary = result["summary"]
    out = ["# Proof-weighted review map", ""]
    if summary["measured"]:
        out.append(f"**Proof score: {summary['score']}%** · {summary['proven']} proven · {summary['weak']} weak · "
                   f"{summary['unproven']} unproven of {_plural(summary['measured'], 'changed code line')}.")
        need = summary["weak"] + summary["unproven"]
        out.append(f"Review the {_plural(need, 'weak or unproven line')} first: green tests run proven lines and "
                   "detect every mutant there." if need else "Every changed code line is proven.")
    else:
        out.append("No changed code lines to prove.")
    out += ["", _sources(result)]
    if result["coverage"]["source"] == "none":
        out += ["", "> No coverage source: changed code lines are unproven unless a detected mutant proves them. Pass "
                    "`--coverage` reports or a coverage command after `--`."]
    elif result["files"] and not result["coverage"]["matched_files"]:
        out += ["", "> No changed code file appears in the coverage reports: check that report paths are relative "
                    "to the target directory or absolute inside it."]
    if result["mutation"]["loaded"] and result["files"] and not result["mutation"]["matched_files"]:
        out += ["", "> No changed code file appears in the mutation results: check that mutant paths are relative "
                    "to the target directory."]
    if result["hotspots"]:
        out += ["", "## Look here first", "", "| # | Lines | Status | Why |", "|---|---|---|---|"]
        out += [f"| {rank} | {_cell(_code(_place(spot)))} | {spot['status']} | {_cell(_why(spot))} |"
                for rank, spot in enumerate(result["hotspots"][:5], start=1)]
    if result["files"]:
        out += ["", "## Files"]
    for entry in result["files"]:
        counts = [f"{entry[status]} {status}" for status in STATUSES if entry[status]]
        counts += [f"{entry['removed']} removed"] if entry["removed"] else []
        out += ["", f"### {_code(entry['path'])} · {' · '.join(counts)}", "", "| Lines | Status | Evidence |",
                "|---|---|---|"]
        for item in entry["ranges"]:
            evidence = [item["reason"], *map(_code, item["tests"])]
            if item["tests_total"] > len(item["tests"]):
                evidence.append(f"+{item['tests_total'] - len(item['tests'])} more")
            out.append(f"| {_span(item['start'], item['end'])} | {item['status']} | {_cell(' · '.join(evidence))} |")
        # A survivor spanning lines of several ranges is shown once.
        survivors = {survivor["id"]: survivor for item in entry["ranges"] for survivor in item["survivors"]}
        if survivors:
            out += ["", "Each edit below passes every test:"]
            for survivor in survivors.values():
                out += ["", *_diff(entry["path"], survivor)]
    if result["unscored"]:
        out += ["", "## Not scored", ""]
        for item in result["unscored"]:
            counts = [_plural(item["added"], "added line")] if item["added"] else []
            counts += [_plural(item["removed"], "removed line")] if item["removed"] else []
            out.append(f"- {_code(item['path'])}: {', '.join([item['kind'], *counts])}")
    return "\n".join(out) + "\n"


def pr_snippet(result: dict) -> str:
    summary = result["summary"]
    if not summary["measured"]:
        return "**Proof map:** no changed code lines to prove.\n"
    lines = [f"**Proof map:** {summary['score']}% proven · {summary['proven']} proven · {summary['weak']} weak · "
             f"{summary['unproven']} unproven of {_plural(summary['measured'], 'changed code line')} · "
             f"{_plural(summary['survivors'], 'surviving mutant')}. Coverage: {result['coverage']['source']}."]
    if result["hotspots"]:
        lines.append("Look here first:")
        lines += [f"{rank}. {_code(_place(spot))} {spot['status']}" + (f" ({', '.join(spot['tags'])})" if spot["tags"] else "")
                  for rank, spot in enumerate(result["hotspots"][:3], start=1)]
    return "\n".join(lines) + "\n"


def _records(planning: Path) -> Path:
    return planning.joinpath(*RECORDS)


def _explicit_command(args) -> list[str] | None:
    """The coverage argv after --; nothing else ever runs."""
    argv = args.command_argv
    if argv and argv[0] != "--":
        raise ValueError("Separate the coverage command with --.")
    command = argv[1:]
    if command and args.coverage:
        raise ValueError("Use --coverage reports or a coverage command after --, not both.")
    if not all(command):
        raise ValueError("Coverage command arguments must be non-empty.")
    if args.allowance_seconds is not None and not command:
        raise ValueError("Verification allowance requires a coverage command after --.")
    return command or None


def _configured_command(planning: Path) -> list[str] | None:
    """PROJECT_CONFIG coverage_command, offered as explicit argv: plan text never runs."""
    configured = sections.check_section_progress(planning).get("project_config", {}).get("coverage_command")
    if configured is None:
        return None
    try:
        command = json.loads(configured)
    except ValueError:
        command = None
    if not isinstance(command, list) or not command or not all(isinstance(part, str) and part for part in command):
        raise ValueError("PROJECT_CONFIG coverage_command must be a JSON array of argument strings.")
    return command


def _from_capture(paths: list[Path], receipt: dict, target: Path) -> bool:
    """Whether the current integration capture wrote every report: written while it ran, to a file or folder its
    command names. Another job may write a report meanwhile; only a named one is the capture's own output."""
    try:
        start, end = (datetime.fromisoformat(receipt[key]).timestamp() for key in ("started_at", "finished_at"))
        argv = receipt["command"]
    except (KeyError, TypeError, ValueError):
        return False  # attestation and inspection receipts never ran a command
    if not isinstance(argv, list):
        return False

    def spelled(text: str) -> str:
        # Commands spell one path with either separator, doubled inside code literals; Windows ignores case.
        return os.path.normcase(re.sub(r"[\\/]+", "/", text))

    parts = [spelled(part) for part in argv if isinstance(part, str)]

    def named(path: Path) -> bool:
        names = {str(path), str(path.parent)}
        if path.is_relative_to(target):
            names |= {path.relative_to(target).as_posix(), path.parent.relative_to(target).as_posix()}
        names = {spelled(name) for name in names} - {"", ".", spelled(str(target))}
        return any(name in part for name in names for part in parts)

    return all(start - REPORT_SLACK_SECONDS <= path.stat().st_mtime <= end + REPORT_SLACK_SECONDS and named(path)
               for path in paths)


def _described(used: list[dict]) -> list[dict]:
    """Each report used, with the digest of the bytes parsed and its modification time."""
    return [{**item, "modified_at": datetime.fromtimestamp(Path(item["path"]).stat().st_mtime, timezone.utc).isoformat()}
            for item in used]


def _reports(folder: Path) -> list[Path]:
    found = []
    for root, _, names in storage.walk(folder):
        # .coverage* are coverage.py data files, never reports; reading them would decode whole databases.
        found += [path for name in names if not name.startswith(".coverage")
                  and not (path := Path(root, name)).is_symlink() and path.is_file()]
    return sorted(found)


def _captured(planning: Path, target: Path, command: list[str], timeout: float,
              allowance: verification_allowance.Allowance) -> tuple[dict, dict]:
    """Run the coverage command under the plan's verification allowance; it may not change source inputs."""
    folder = _records(planning) / "coverage"
    argv = [part.replace("{coverage_dir}", str(folder)) for part in command]
    timeout = allowance.reserve(timeout)
    with allowance.preparation():
        # Reports left by an earlier run would claim coverage this run never measured.
        if managed_path.check_managed_path(planning, folder, directory=True):
            shutil.rmtree(folder)
        folder.mkdir(parents=True)
        mutable_inputs.prepared_contract(planning, target)
    result = verification.run_check(argv, target, timeout,
                                    env={"COVERAGE_FILE": str(folder / ".coverage"),
                                         **{f"{prefix}_COVERAGE_DIR": str(folder) for prefix in ENV_PREFIXES}})
    allowance.settle(result)
    errors = []
    if result["outcome"] != "passed":
        detail = " ".join(part for part in (result.get("termination_error"),
                                            (result["stderr_tail"] or result["stdout_tail"]).strip()[-400:]) if part)
        failure = (f"timed out after {_plural(timeout, 'second')}" if result["outcome"] == "timed_out"
                   else "ran no tests" if result.get("error") else f"failed with exit code {result['exit_code']}")
        errors.append(f"Coverage command {failure}" + (f": {detail}" if detail else ""))
    current = verification.integration_report(planning, target)
    if not current["success"]:
        errors.append(f"Coverage command changed source inputs ({', '.join(current['changed_components'])}); delete "
                      "or revert what it wrote, and the receipt is current again once the sources match. Write "
                      "reports and data only under {coverage_dir}"
                      if current["changed_components"] else f"Integration receipt is no longer current: {current['error']}")
    if errors:
        raise ValueError("; ".join(errors))
    coverage, used = proof_inputs.load_coverage(_reports(folder), target, strict=False)
    if not used:
        raise ValueError(f"Coverage command wrote no coverage.py JSON, Istanbul JSON or lcov report to {folder}.")
    return coverage, {"source": "captured", "reports": _described(used), "command": argv,
                      "exit_code": result["exit_code"], "seconds": result.get("seconds")}


def _mutation_results(planning: Path, supplied: str | None) -> tuple[dict | None, str | None]:
    path = storage.resolve_path(supplied) if supplied else planning / "implementation" / "verification" / "mutation.json"
    if not supplied and not managed_path.check_managed_path(planning, path, single_link=True):
        return None, None
    return proof_inputs.load_mutations(path), str(path)


def _receipt(path: Path) -> tuple[dict, dict]:
    """The integration receipt the map is built from, and its binding: the summary attests only while it stays
    current."""
    raw = path.read_bytes()
    receipt = json.loads(raw)
    return {"receipt_sha256": hashlib.sha256(raw).hexdigest(),
            **{key: receipt[key] for key in ("run_id", "started_at", "finished_at") if key in receipt}}, receipt


def _save(planning: Path, result: dict) -> dict:
    paths = {key: _records(planning) / name for key, name in SAVED.items()}
    for path in paths.values():
        managed_path.check_managed_path(planning, path, single_link=True)
    paths["review_map"].unlink(missing_ok=True)  # a failed save must leave no older map to attest
    # Git names may carry undecodable bytes; render both texts before writing anything, and the JSON last,
    # since attestation reads it.
    texts = {key: render(result).encode("utf-8", "backslashreplace")
             for key, render in (("markdown", render_markdown), ("pr_snippet", pr_snippet))}
    for key, data in texts.items():
        storage.write_bytes(paths[key], data)
    storage.write_json(paths["review_map"], result)
    return {f"{key}_path": str(path) for key, path in paths.items()}


def _plan_records(planning: Path, target: Path) -> list[str]:
    """Target-relative paths the map leaves out: a plan folder inside the target whole and, for a plan at the target
    root, only what nicodeen writes there: its records, generated plan outputs and prompt folders. Root plan
    documents such as `decisions.md` may be user files, so they stay listed."""
    if planning != target:
        return [planning.relative_to(target).as_posix()] if planning.is_relative_to(target) else []
    names = sections.check_section_progress(planning).get("sections", [])
    written = {*mutable_inputs.written_records(planning, names),
               *(planning / state / name for state in STATE_DIRS for name in PLAN_OUTPUTS),
               *(planning / name for name in ("sections/.prompts", ".prompts/agents", "reviews/.prompts"))}
    return sorted(path.relative_to(target).as_posix() for path in written)


def run(args) -> int:
    """review-map: classify the change against the current passing integration receipt and save the records."""
    from ..implement import state_first
    from ..team import team_workflow

    planning = storage.resolve_path(args.planning_dir)
    allowance = None
    try:
        if state_first.active(planning):
            raise ValueError("Review map needs a section plan's integration receipt; state-first runs keep their "
                             "checks in status.json.")
        target = mutable_inputs.target_directory(planning, getattr(args, "target_dir", None))
        if not 0 < args.timeout <= 86400:
            raise ValueError("Coverage timeout must be positive and at most 86400 seconds.")
        command = _explicit_command(args)
        configured = None if command or args.coverage else _configured_command(planning)
        team = team_workflow.guard(planning, target, None)
        if team is not None and not team["success"]:
            return output.print_json({**team, "team": team}, 1)
        with verification.verification_lock(planning):
            current = verification.integration_report(planning, target)
            if not current["success"]:
                reason = "none found; capture integration first" if current["outcome"] == "missing" else current["error"]
                raise ValueError(f"Review map needs a current passing integration receipt: {reason}")
            binding, receipt = _receipt(Path(current["receipt_path"]))
            base, files = proof_inputs.changed_files(target, args.base, exclude=_plan_records(planning, target))
            mutations, mutation_source = _mutation_results(planning, args.mutations)
            if command:
                allowance = verification_allowance.Allowance(planning, target, args.allowance_seconds)
                coverage, provenance = _captured(planning, target, command, args.timeout, allowance)
            elif args.coverage:
                paths = [storage.resolve_path(path) for path in args.coverage]
                coverage, used = proof_inputs.load_coverage(paths, target)
                provenance = {"source": "integration" if _from_capture(paths, receipt, target) else "supplied",
                              "reports": _described(used)}
            else:
                coverage, provenance = None, {"source": "none"}
            digest = receipt["snapshot"]["source_digest"]
            result = build(base, files, lambda path: proof_inputs.file_lines(target, path), coverage, mutations,
                           coverage_source=provenance["source"], current_digest=digest)
            result["coverage"].update(provenance)
            result["mutation"].update(source=mutation_source, sha256=mutations["sha256"] if mutations else None)
            result.update(source_digest=digest, integration=binding)
            # An editor may save while the map reads the sources; the map must describe what the receipt verified.
            again = verification.integration_report(planning, target)
            if not again["success"] or _receipt(Path(again["receipt_path"]))[0] != binding:
                raise ValueError(f"Sources changed while the map was built ({again.get('error') or 'a newer capture'}); "
                                 "build it again once the integration receipt is current.")
            saved = _save(planning, result)
        offer = {} if not configured else {
            "next_command": command_args.command(
                "review-map", "--planning-dir", str(planning), "--target-dir", str(target), "--base", args.base,
                *(("--mutations", args.mutations) if args.mutations else ()), "--timeout", f"{args.timeout:g}",
                "--", *configured),
            "note": "PROJECT_CONFIG declares coverage_command, and plan text never runs: check next_command, then "
                    "run it for a map with captured coverage, a second suite run."}
        return output.print_json({"success": True, **saved, "coverage": provenance["source"],
                                  "summary": result["summary"], "hotspots": result["hotspots"][:3], **offer,
                                  **(allowance.report() if allowance else {})})
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return output.print_json({"success": False, "error": str(exc), **(allowance.report() if allowance else {})}, 1)


def _valid_hotspot(spot: dict) -> bool:
    path = PurePosixPath(spot["path"]) if isinstance(spot["path"], str) else None
    return (path is not None and bool(path.parts) and not path.is_absolute() and ".." not in path.parts
            and all(type(spot[key]) is int for key in ("start", "end")) and 1 <= spot["start"] <= spot["end"]
            and spot["status"] in STATUSES[1:]
            and isinstance(spot["tags"], list) and all(isinstance(tag, str) and tag in SENSITIVE for tag in spot["tags"]))


def _summary(result: dict, raw: bytes) -> dict:
    """The attestation fields of a saved map; ValueError when any is missing, mistyped or inconsistent."""
    summary, mutation = result["summary"], result["mutation"]
    lines = {key: summary[key] for key in ("proven", "weak", "unproven", "measured")}
    mutants = {key: mutation[key] for key in ("detected", "survived")}
    hotspots = [{key: spot[key] for key in ("path", "start", "end", "status", "tags")} for spot in result["hotspots"][:3]]
    totals, spans = dict.fromkeys(STATUSES, 0), set()
    for entry in result["files"]:
        for item in entry["ranges"]:
            if item["status"] not in STATUSES or type(item["lines"]) is not int or item["lines"] < 1:
                raise ValueError("inconsistent ranges")
            totals[item["status"]] += item["lines"]
            spans.add((entry["path"], item["start"], item["end"], item["status"]))
    if (result["version"] != 1 or result["kind"] != "forge-review-map"
            or any(totals[status] != lines[status] for status in STATUSES) or summary["survivors"] != mutants["survived"]
            or any((spot["path"], spot["start"], spot["end"], spot["status"]) not in spans for spot in hotspots)
            or not (isinstance(result["base"], str) and re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", result["base"]))
            or not (isinstance(result["source_digest"], str) and re.fullmatch(r"[0-9a-f]{64}", result["source_digest"]))
            or not all(type(value) is int and value >= 0 for value in (*lines.values(), *mutants.values()))
            or lines["proven"] + lines["weak"] + lines["unproven"] != lines["measured"]
            or summary["score"] != (lines["proven"] * 100 // lines["measured"] if lines["measured"] else None)
            or result["coverage"]["source"] not in COVERAGE_SOURCES or not all(map(_valid_hotspot, hotspots))):
        raise ValueError("inconsistent fields")
    return {"version": 1, "kind": "forge-review-map-summary", "sha256": hashlib.sha256(raw).hexdigest(),
            "base": result["base"], "source_digest": result["source_digest"], "score": summary["score"],
            "lines": lines, "mutants": mutants, "coverage": result["coverage"]["source"], "hotspots": hotspots}


def _digest(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def attestation_summary(planning_dir, target_dir=None) -> dict | None:
    """The saved map's summary for evidence attestation, or None when there is no map or it no longer binds the
    current passing integration receipt, its sources and its mutation results; ValueError for a malformed map."""
    planning = storage.resolve_path(planning_dir)
    path = _records(planning) / SAVED["review_map"]
    if not managed_path.check_managed_path(planning, path, single_link=True):
        return None
    raw = path.read_bytes()
    try:
        result = json.loads(raw)
        fields = _summary(result, raw)
        bound, mutation = result["integration"], result["mutation"]
        source, digest = mutation["source"], mutation["sha256"]
        if not (isinstance(bound, dict) and isinstance(source, (str, type(None))) and isinstance(digest, (str, type(None)))):
            raise TypeError
    except (KeyError, TypeError, ValueError):
        raise ValueError(f"Malformed review map: {path}") from None
    target = mutable_inputs.target_directory(planning, target_dir)
    current = verification.integration_report(planning, target)
    if not current["success"]:
        return None
    binding, receipt = _receipt(Path(current["receipt_path"]))
    if (binding != bound or receipt["snapshot"]["source_digest"] != result["source_digest"]
            or (source is not None and _digest(Path(source)) != digest)):
        return None  # another capture, other sources, or mutation results changed since the map was built
    return fields
