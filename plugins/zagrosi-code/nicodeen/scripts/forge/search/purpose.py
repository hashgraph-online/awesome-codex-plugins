"""What a file says it is for: the first sentence of its docstring or of the comment above its code."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import PurePosixPath
import re

from ..changes import changed_file as _changed_file
from ..changes import leftover_comments as _leftover_comments
from ..core import wording as _wording
from .code_search import STYLES, defined
from .request_words import stems
from .test_finder import said as words

TOP = 80  # Lines in which a file has said what it is for, or never will.
SENTENCE = 160
LONGEST = 2_000  # Characters of a comment that are read for its first sentence, with the marks around its words.
DOCSTRING = re.compile(r'\s*[rRuU]?("""|\'\'\'|")(.*?)(?:\1|\Z)', re.DOTALL)
# What stands before the code: other files that it needs, the package that it belongs to, and settings.
BEFORE = re.compile(r"\s*(?:$|[)\]}*{]|<\?php|<script|@file:|#!?\[|(?:const|var|let) .*\brequire\(|(?:import|from|package|namespace|using|use|pub use|mod|pub mod|extern|require\w*|include\w*"
                    r"|@?import_?\w*|#\w+|export \* from|declare|module)\b)")
STRICT = re.compile(r"\s*[\"']use \w+[\"']")
BRINGS = re.compile(r"\s*(?:import|from|use|using|const|var|let)\b")  # A list of what is needed may go on over the next lines.
# Marks around the words, and lines that only a documentation tool reads.
LINKED = re.compile(r"\{@\w+ (?:[^\s}]*[ \t]+)?@?(?P<tag>[^}]*)\}|\[(?P<link>[^\]\n]+)\]\([^)\s]*\)|<(?:see|seealso|paramref|typeparamref) \w+=\"(?:[\w.:]*[.:])?(?P<name>[^\"]+)\"\s*/>")
HEADING = re.compile(r"^(?:[ \t]*=+[ \t][^\n]*|[^\n]+\n[ \t]*(?:={3,}|-{3,})[ \t]*)$", re.MULTILINE)
MARKUP = re.compile(r"</?\w[^>]*>|^[ \t]*@(?:file(?:overview)?|module|packageDocumentation|description|brief)\b[ \t]*|[*_`]{2,}|^[ \t]*[@:]\w[^\n]*$|^[ \t]*=+[ \t]|(?<!\S)\\(?=[A-Z])"
                    r"|^[ \t]*(?:[-=*#~_]{4,}[ \t]*$|(?:--|\+\+)(?!\S))|(?<!\S)#{3,}(?!\S)|^[ \t]*(?:description|purpose|summary|overview)[ \t]*:[ \t]*|\A\s*https?://\S+", re.MULTILINE | re.IGNORECASE)
# Lines such as `Author: Ada`, which say something about the file that is not what it is for.
LABEL = re.compile(r"^[ \t]*(?:authors?|date|created(?: on)?|version|e-?mail|file(?:name)?|project|since|(?:last )?(?:modified|updated)|maintainers?|contact|website|url|source|see(?: also)?)[ \t]*:[^\n]*$",
                   re.MULTILINE | re.IGNORECASE)
# Whose the file is, not what it is for.
LEGAL = re.compile(_changed_file.LEGAL.pattern + r"|\bdistributed under\b|\bsee (?:the )?licen[cs]e\b|^\s*(?:created|written|maintained) by\b|\bthis file is part of\b|\bredistributions? (?:and use )?(?:in|of) source\b"
                   r"|\blicensed to the\b|\b(?:MIT|BSD|ISC|Apache|public) licen[cs]e\b|\byou may (?:not use|obtain a copy)\b|\bfull copyright\b|\brequired by applicable law\b|\bfree software\b"
                   r"|\bwithout (?:any )?warrant(?:y|ies)\b|\bprovided [\"“'`]*as[ -]is\b|\buse of this source code\b", re.IGNORECASE)
CODE = re.compile(r"[;{]\s*$|^\s*(?:import|export|const|let|var|interface|return|using|require)\s|^\s*(?:MARK:|#region\b|[Ss]ee\s)|^\W*?[-=*~_]{3}")  # Code that somebody switched off, headings, and pointers elsewhere.
# What is left to do, or the heading of a list of imports.
ASIDE = re.compile(r"\s*(?:(?:TODO|FIXME|XXX|HACK)\b|(?:(?:the|our|and|other|standard|std\w*|(?:third|3rd|first)[ -]?party|local|external|internal|built-?in|core|common|project|app\w*|type"
                   r"|node\w*|npm|python|library|package|relative|absolute|needed|required|necessary)[ /&,-]*)+(?:imports?|includes?|modules?|libraries|packages|dependencies)\W*$)", re.IGNORECASE)
GROUP = re.compile(r"\s*(?:(?:const|var|type|let)\s*\(|(?:export|declare|enum)\b)")  # A comment above such a line speaks of what follows it.
EXPORT = re.compile(r"\s*(?:export default|module\.exports)\b")
SETTING = re.compile(r"\s*#\s*pragma (?:warning|clang|GCC)\b")  # A comment above such a line gives the reason for it.
ENDS = re.compile(r"(?<=[\w)`'\"\]][.!?])(?<!\be\.g\.)(?<!\bi\.e\.)(?<!\beg\.)(?<!\bie\.)(?<!\bvs\.)(?<!\b[A-Z]\.)(?:\s+(?=[A-Z`\"'(])|[ \t]*\n)|\n\s*\n|\n\s*(?=[-*@:=]|\w+:$)|(?<=[。！？])")
UNSPACED = re.compile(r"[\u0e00-\u0eff\u3040-\u30ff\u3400-\u9fff]{6}")  # A sentence in a script that puts no spaces between words.


def _sentence(text: str, name: str) -> str:
    """The first sentence, or "" where it says no more than a heading would."""
    text = MARKUP.sub("", LABEL.sub("", LINKED.sub(lambda found: found[found.lastgroup or 0], text[:LONGEST]))).strip()
    if called := re.match(rf"(?:[\w.-]+/)*{re.escape(name)}[ \t]*(?:[-:–—]+|\n|$)\s*", text, re.IGNORECASE):
        text = text[called.end():]
        if "\n" in called[0] and not ENDS.search(f"{text}\n"):  # The name of the project under that of the file, as Xcode writes them.
            return ""
    said = ENDS.split(text, 1)[0]
    if CODE.search(said) or ASIDE.match(said) or len(re.findall(r"[^\W\d_]{2,}", re.sub(r"https?://\S+", "", said))) < 3 and not UNSPACED.search(said):
        return ""
    return _wording.brief(said, SENTENCE)


def _said(comment: str, name: str) -> str:
    """The first sentence under the headings of a comment, or else a heading that says something."""
    parts = (part for body in (HEADING.sub("\n", comment), comment) for part in body.split("\n\n") if not LEGAL.search(part))
    return next(filter(None, (_sentence(part, name) for part in parts)), "")


def _about(path: str, line: str, below: Iterable[str]) -> bool:
    """Whether a comment above this line speaks for the whole file: the line defines what the file is called after, all that the file holds, or nothing."""
    name, value = defined(line)
    if name:
        whole = re.search(rf"{re.escape(name)}(?:(?:::|\.)\w+)*", line)[0]  # Such as `Billing::Invoice` in Ruby.
        if not value and {*words(path)} <= {*stems(whole)} or {*words(name)} <= {*words(path)}:
            return True
    elif not GROUP.match(line):
        return True
    depth = len(line) - len(line.lstrip())
    return not any(len(other) - len(other.lstrip()) <= depth and (defined(other)[0] or EXPORT.match(other) and name not in other) for other in below if other.strip())


def purpose(path: str, text: str) -> str:
    """What the file says about itself, or "" where its first words are about something else."""
    suffix, name = PurePosixPath(path).suffix.lower(), PurePosixPath(path).name
    lines = [*text.split("\n", TOP)[:TOP], "end"]
    if python := suffix in _changed_file.PYTHON:
        start = next((number for number, line in enumerate(lines) if line.strip() and not line.lstrip().startswith("#")), 0)
        if found := DOCSTRING.match("\n".join(lines[start:])):
            return _said(found[2], name)
    bare, notes, _ = _changed_file.lex_lines(lines, suffix)
    comments: list[list[str]] = [[]]  # Those since the last line of code, the last of them right above the next one unless it is empty.
    depth = 0
    for number, code in enumerate(bare, 1):
        line, note = lines[number - 1], notes.get(number)
        if note and note.whole:
            if not _leftover_comments.DIRECTIVE.match(note.text):
                comments[-1].append(note.text)
            continue
        if not code.strip():
            comments += [[]] if comments[-1] and not line.strip() else []
            continue
        before = depth > 0 or BEFORE.match(code) or STRICT.match(line)
        if comments[-1] and (suffix in STYLES or not (before and not GROUP.match(line) or _about(path, line, text.split("\n")[number:]))):
            comments.pop()
        if not SETTING.match(code) and (said := next(filter(None, (_said("\n".join(comment), name) for comment in comments)), "")):
            return said
        if python or not before:
            break
        comments = [[]]
        if depth or BRINGS.match(code):
            depth = max(0, depth + sum(map(code.count, "([{")) - sum(map(code.count, ")]}")))
    return ""
