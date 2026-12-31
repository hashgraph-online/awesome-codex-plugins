"""Find comments that talk to the chat or say what the code already says, and code that was commented out."""

from __future__ import annotations

import ast
import re
import textwrap
from collections import Counter
from collections.abc import Iterator

from . import integrity as _integrity
from .changed_file import HASH, LEGAL, PYTHON, Changed, Finding
from .leftover_code import FAKE, FAKE_OPENS, MAKESHIFT, UNDONE

# Comments that speak to a tool, not to a reader.
DIRECTIVE = re.compile(r"^(?:noqa|nosec|(?:type|fmt|isort|ruff|flake8|pylint|mypy|pyright|yapf|encoding|coding|go|shellcheck|rubocop|swiftlint|ktlint|vim?|ex)\s?[:=]"
                       r"|pragma\b|eslint|prettier-|@?ts-|tslint|js[hl]int|jscs|globals? \w|istanbul|[cv]8 |webpack|biome-|deno-|nolint|\+build|clang-format|frozen_string|-\*-"
                       r"|@(?:flow|jsx|vite|license|preserve)|(?:end)?region\b|[@#] ?source(?:MappingURL|URL))", re.IGNORECASE)

# What a comment says about the edit itself, which means nothing to someone who reads the file later.
CHAT = re.compile(
    r"\bas (?:you|the user|the review(?:er)?|we) (?:\w+ )?(?:requested|asked|instructed|suggested|discussed|agreed)\b"
    r"|\bas (?:requested|instructed|suggested|discussed|asked)(?=,| (?:by (?:you|the (?:user|reviewer))|in (?:the |our )?(?:review|chat|issue|ticket|PR))\b)"
    r"|\b(?:per|based on|following|according to|from) (?:your|the user'?s?|user|the review(?:er)?'?s?|review(?:er)?|PR|code review) "
    r"(?:requests?|feedback|instructions?|comments?|suggestions?)\b"
    r"|\b(?:because|since) (?:you|the user) (?:asked|wanted|requested|said)\b"
    r"|\b(?:address(?:es|ed|ing)?|fix(?:es|ed)?) (?:the )?(?:review(?:er)?|PR|code review|feedback) (?:comment|feedback|note|finding)s?\b"
    r"|\bin this (?:change|PR|pull request|commit|refactor(?:ing)?)\b|\b(?:before|after|prior to) this (?:change|refactor(?:ing)?|fix|PR|commit)\b"
    r"|\b(?:the|this) (?:old|previous|original) (?:(?:code|implementation|approach|logic|behaviou?r) (?:is|has)|(?:code|implementation|approach|version|logic|behaviou?r) "
    r"(?:was|did|used|had|would))\b"
    r"|\binstead of the (?:old|previous|original) (?:code|implementation|approach|version|logic|one)\b", re.IGNORECASE)
# The same as a comment's first words; further on they only continue a sentence.
CHAT_OPENS = re.compile(
    r"^as (?:requested|instructed|discussed)\b(?! (?:below|above|in (?:section|rfc|the (?:docs|documentation|spec))))"
    r"|^(?-i:Added|Removed|Moved|Renamed|Refactored|Replaced|Fixed|Updated|Changed|Simplified|Switched|Modified|Improved|Extracted):"
    r"|^(?:added|removed|moved|renamed|refactored|replaced|fixed|updated|changed|simplified|switched|modified|improved|extracted) "
    r"(?:to|the|this|a|an|for|because|so|here|in favou?r of|with|out of|(?<!simplified )(?<!modified )(?<!extracted )from)\b(?!.*\b(?:in|since) (?:v|version )?\d)"
    r"|^now (?:uses|using|handles|supports|returns|includes|calls|works|with)\b"
    r"|^(?:new|improved|enhanced|optimi[sz]ed|better|fixed|corrected|updated|simplified) (?:implementation|approach|version|logic|code)\b"
    r"|^(?-i:NEW|CHANGED|UPDATED|FIXED|ADDED|MODIFIED|REMOVED)(?=\s*(?::(?!:)|!)|\s+-|$)"
    r"|^\W*[\u2705\u274c\U0001f680\U0001f389\u2728\U0001f525\U0001f527\U0001f3af]", re.IGNORECASE)
# Words that carry a reason or a condition, so the comment says more than the code.
REASON = re.compile(r"\b(?:not|no|never|only|unless|until|because|since|so|but|before|after|when|while|if|must|should|may|might|without|"
                    r"except|instead|otherwise|first|last|again|also|already|still|yet|avoid|ensure|make sure|e\.g|i\.e|note|see|via|per|"
                    r"why|warning|todo|fixme|hack|noqa|type)\b|[:=(){}\[\]<>/`'\"%$@]|\d|--", re.IGNORECASE)
FILLER = frozenset("a an and any are as at be by can do for from get given has have here in into is it its let me my new of on or our that "
                   "the their them then these this to up us we will with you your current".split())
# Verbs and nouns that name what a statement is, so they add nothing when the rest is in the code.
FORMS = frozenset("add append apply assign build call check clear close compute construct convert create declare decrement define delete "
                  "fetch filter find format function generate handle helper import increment init initial initialize insert instance "
                  "iterate join list loop load make map method object open parse print process push put read receive remove render "
                  "return run save send set setup sort split start state stop store update use value variable write all each every "
                  "over through class constant component array dict string number".split())
WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+")
# Declarations whose plain comment is their documentation, which repeats the name on purpose.
DOCUMENTED = {".go": re.compile(r"\s*(?:func|type|const|var|package)\b|\s+[A-Z]\w*\s+[^=:({]*$"), ".rb": re.compile(r"\s*(?:def|class|module|attr_\w+|alias\w*)\b")}

# A row of data or a group of imports, whose comment is a heading.
LISTED = re.compile(r"\s*(?:[(\[{\"'`]|import\b|from\b|export\s*[{*]|(?:pub )?use\b|#include\b)")

CODE_LINE = re.compile(r"[;{}]\s*$|=>\s*[\w({\[]|^\s*(?:const|let|var|return|import|export|await|if|for|while|switch|func|fn|def|class|"
                       r"public|private|static)\b.*[;({})]\s*$|^\s*[\w.$\[\]]+\s*(?:=|\+=|:=)\s*\S+.*[;)\]}\"'\w]$|^\s*[\w.$]+\([^)]*\);?\s*$")
JSX = re.compile(r"\{/\*\s*</?[A-Za-z]")
SAMPLE_OUTPUT = re.compile(r"(?:Unordered o|O)utput:")  # Go checks what an example prints against such a comment.


def _words(text: str) -> set[str]:
    """Lower-case word stems, so `users` meets `getUser`."""
    found = set()
    for word in WORD.findall(text):
        word = word.lower()
        for ending in ("ing", "ies", "ed", "es", "s", "e"):
            if word.endswith(ending) and len(word) - len(ending) >= 3:
                word = word.removesuffix(ending)
                break
        found.add(word)
    return found


FILLER_STEMS = frozenset().union(*map(_words, FILLER))
FORM_STEMS = FILLER_STEMS.union(*map(_words, FORMS))


def _restates(comment: str, code: str, alone: bool) -> bool:
    """Whether a comment only repeats the code under it. A bare name, or a verb the code lacks, repeats a single statement but heads
    several, so then the code must stand `alone`."""
    if REASON.search(comment) or not 2 <= len(comment.split()) <= 9 or comment.endswith("..."):
        return False
    words, used = _words(comment), _words(code)
    named = not re.search(r"\b(?:is|are)\b", comment) and not _words(comment.split()[0]) <= FORM_STEMS - FILLER_STEMS
    return bool(words - FORM_STEMS) and len(words - FILLER_STEMS - used) + named <= alone and words - FORM_STEMS <= used


def _alone(file: Changed, number: int) -> bool:
    """Whether the statement on this line is all that a comment above it speaks of: no block, no empty holder, and nothing right below."""
    text = file.bare(number).rstrip()
    if text.endswith(("{", ":")) or re.search(r"(?:\{\s*\}|\[\s*\]|\w\(\))\s*;?$", text) and "=" in text:
        return False
    depth = len(text) - len(text.lstrip())
    for at in range(number + 1, min(len(file.lines), number + 30) + 1):
        below = file.bare(at)
        if not below.strip():
            return True
        if len(below) - len(below.lstrip()) <= depth and not re.match(r"\s*[)\]}]", below):
            return len(below) - len(below.lstrip()) < depth
    return True


def chatty_comments(file: Changed, whole: bool) -> Iterator[Finding]:
    for number in file.added:
        if (note := file.note(number)) is None or not note.text:
            continue
        said, below = note.text, file.line(number + 1)
        if CHAT.search(said) or note.opens and CHAT_OPENS.search(said):
            kind = "chat-note"
        elif not file.test and number <= file.shipped and (FAKE.search(said) or note.opens and FAKE_OPENS.search(said) or (MAKESHIFT if whole else UNDONE).search(said)):
            kind = "placeholder"
        elif (note.whole and not note.documents and not file.line(number).strip().startswith("/*") and below.strip()
              and not any((near := file.note(at)) and near.whole for at in (number - 1, number + 1))
              and _restates(said, below, _alone(file, number + 1)) and not LISTED.match(below)
              and not ((declared := DOCUMENTED.get(file.suffix)) and (declared.match(below) or below.split()[0] == said.split()[0]))):
            kind = "restates"
        else:
            continue
        if number not in file.legal and not LEGAL.search(said):
            yield Finding(kind, file.path, number, said)


def _blocks(file: Changed) -> Iterator[tuple[int, list[str]]]:
    """Runs of new lines that are comments and nothing else, without documentation blocks and words for tools."""
    run: list[str] = []
    start = previous = 0
    mark = "#" if file.suffix in HASH else "//"
    for number in [*file.added, 0]:
        note = file.note(number)
        plain = (note is not None and note.whole and not note.documents and file.line(number).lstrip().startswith(mark)
                 and not DIRECTIVE.search(note.text))
        if run and (not plain or number != previous + 1):
            yield start, run
            run = []
        if plain:
            start = start if run else number
            run.append(re.sub(rf"^\s*{re.escape(mark)}+ ?", "", file.line(number)))
        previous = number


def _parses(block: list[str]) -> bool:
    """Whether Python would run these lines as statements that do something."""
    try:
        tree = ast.parse(textwrap.dedent("\n".join(block)))
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False
    telling = [node for node in tree.body if not isinstance(node, ast.Expr) or isinstance(node.value, (ast.Call, ast.Await))]
    return len(telling) * 2 > len(tree.body)


def commented_out_code(file: Changed) -> Iterator[Finding]:
    removed = Counter(" ".join(text.split()) for text in file.removed if len(text.strip()) > 8)
    for start, block in _blocks(file):
        kept = [text for text in block if text.strip()]
        lines = [" ".join(text.split()) for text in kept]
        declared = DOCUMENTED.get(file.suffix)
        if declared and declared.match(file.line(start + len(block))) or kept and SAMPLE_OUTPUT.match(kept[0]):
            continue
        if any(removed[text] for text in lines):
            yield Finding("dead-code", file.path, start, kept[0])
        elif len(kept) < 2:
            continue
        elif file.suffix in PYTHON:
            if any(re.search(r"[(=\[:]", text) for text in kept) and _parses(block):
                yield Finding("dead-code", file.path, start, kept[0])
        elif sum(bool(CODE_LINE.search(text)) and (file.suffix == ".go" or ":=" not in text) for text in kept) * 10 >= len(kept) * 7:
            yield Finding("dead-code", file.path, start, kept[0])
    if file.suffix in _integrity.JS_SUFFIXES:
        for number in file.added:
            if JSX.search(file.line(number)):
                yield Finding("dead-code", file.path, number, file.line(number))
