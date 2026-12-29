"""Which of a project's rules a change calls for: by the paths a rule names, or by the words of its title."""

from __future__ import annotations

import re
from typing import Any

from ..core import wording as _wording
from . import lessons as _lessons
from . import rule_globs as _rule_globs
from . import rule_sources as _rule_sources

LEVEL_RANK = {"MUST NOT": 0, "MUST": 1, "SHOULD NOT": 2, "SHOULD": 3}
BINDING = frozenset({"MUST", "MUST NOT"})
# DEC-006: generic words never count toward the two a title must share.
STOPWORDS = frozenset({
    "use", "add", "for", "the", "and", "with", "from", "into", "must", "should", "never", "always", "when", "not",
    "this", "that", "adr", "decision", "record", "all", "any", "are", "but", "can", "does", "each", "every", "has",
    "have", "how", "its", "may", "more", "only", "other", "our", "out", "over", "per", "section", "shall", "some",
    "such", "than", "then", "there", "these", "they", "those", "under", "upon", "via", "was", "were", "what",
    "where", "which", "while", "will", "within", "without", "you", "your",
})
LETTERS = re.compile(r"[^\W\d_]+")


def _parts(run: str) -> list[str]:
    """A run of letters split where a lowercase letter meets an uppercase one."""
    parts, start = [], 0
    for index in range(1, len(run)):
        if run[index - 1].islower() and run[index].isupper():
            parts.append(run[start:index])
            start = index
    return [*parts, run[start:]]


def _word(piece: str) -> str | None:
    """A piece case-folded, without a plural `s` once it has four letters (never `ss`, so `tls` and `class` stay);
    None under three letters or for a stopword."""
    folded = piece.casefold()
    word = folded[:-1] if len(folded) >= 4 and folded.endswith("s") and not folded.endswith("ss") else folded
    return word if len(word) >= 3 and folded not in STOPWORDS and word not in STOPWORDS else None


def words(text: str, parts: bool = True) -> set[str]:
    """The words of each run of letters: the whole run and, with `parts`, its pieces split where a lowercase letter
    meets an uppercase one, so `PostgreSQL` gives postgresql, postgre and sql."""
    return {word for run in LETTERS.findall(text) for piece in ([run, *_parts(run)] if parts else [run])
            if (word := _word(piece)) is not None}


def _same(one: str, other: str) -> bool:
    """Equal words, or a word of five letters or more and a word it begins."""
    return one == other or (len(one) >= 5 and other.startswith(one)) or (len(other) >= 5 and one.startswith(other))


def _title_match(title: str, vocabulary: set[str]) -> dict[str, Any] | None:
    """Titles keep whole runs, so `PostgreSQL` needs postgresql and never matches on sql alone."""
    own = sorted(words(title, parts=False))
    shared = [word for word in own if any(_same(word, other) for other in vocabulary)]
    return {"by": "title", "words": shared} if own and len(shared) >= min(2, len(own)) else None


def _literal_depth(pattern: str) -> int:
    """The pattern's segments before its first wildcard."""
    depth = 0
    for segment in pattern.split("/"):
        if "*" in segment or "?" in segment:
            break
        depth += 1
    return depth


def _path_match(root: str, paths: list[str], touched: list[str], folders: set[str]) -> dict[str, Any] | None:
    """The first touched path that an include covers and no exclude does, with the deepest include. Patterns sit
    under the root, which is literal; a folder counts when an include can match a path under it and no exclude
    matches every one."""
    def rooted(pattern: str) -> str:
        return f"{root}/{pattern}" if root else pattern

    includes = ([(rooted(pattern), pattern) for pattern in paths if not pattern.startswith("!")]
                or [(rooted("**"), "**")])
    excludes = [rooted(pattern[1:]) for pattern in paths if pattern.startswith("!")]
    for file in touched:
        folder = file in folders
        if any(_rule_globs.glob_reaches(pattern, file, folder=folder, every=True) for pattern in excludes):
            continue
        covering = [(_literal_depth(full), pattern) for full, pattern in includes
                    if _rule_globs.glob_reaches(full, file, folder=folder, every=False)]
        if covering:
            depth, pattern = max(covering, key=lambda item: item[0])
            return {"by": "path", "pattern": pattern, "file": file, "depth": depth}
    return None


def _source_rank(source: str) -> int:
    if _lessons.is_lesson_path(source):
        return 0
    return 1 if source.startswith(f"{_rule_sources.RULE_FOLDER}/") else 2


def _rank(entry: dict[str, Any]) -> tuple[Any, ...]:
    match = entry["match"]
    by_path = match["by"] == "path"
    return (not entry["verdict_required"], not by_path, -(match["depth"] if by_path else len(match["words"])),
            LEVEL_RANK.get(entry["level"], len(LEVEL_RANK)), _source_rank(entry["source"]), entry["source"],
            entry["line"])


def select(rules: list[dict[str, Any]], touched: list[str], context: str, limit: int | None,
           folders: set[str] | None = None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The matching rules in rank order, split at the cap, which None lifts; a path match names the first touched
    path in sorted order. `folders` names the touched paths that are folders."""
    touched = sorted(touched)
    vocabulary = words(" ".join(touched)) | words(context)
    matched = []
    for rule in rules:
        match = (_title_match(rule["title"], vocabulary) if rule["root"] is None
                 else _path_match(rule["root"], rule["paths"], touched, folders or set()))
        if match is not None:
            matched.append({"id": rule["id"], "level": rule["level"], "source": rule["source"], "line": rule["line"],
                            "text": rule["text"], "verdict_required": rule["level"] in BINDING,
                            "match": match})
    matched.sort(key=_rank)
    cut = len(matched) if limit is None else limit
    return matched[:cut], matched[cut:]


def one_line(rule: dict[str, Any]) -> str:
    """A rule's text on one line, as briefs and readable output show it."""
    return " ".join(str(rule["text"]).split())


def label(rule: dict[str, Any]) -> str:
    """A rule as briefs and readable output name it: its level, or advisory, its id when it has one and its source
    line, each part printable."""
    name = f"{_wording.printable_text(rule['id'])} " if rule["id"] else ""
    return f"{_wording.printable_text(rule['level'] or 'advisory')} {name}({_wording.printable_text(rule['source'])}:{rule['line']})"
