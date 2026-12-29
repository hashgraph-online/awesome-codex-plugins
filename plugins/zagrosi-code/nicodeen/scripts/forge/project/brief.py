"""The project brief's wording: what project postflight saved, what changed since, and what settled each change."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from difflib import SequenceMatcher
from itertools import groupby
from pathlib import Path
import re
from typing import TYPE_CHECKING, Any, NamedTuple

from ..checks import mutable_inputs
from ..core import markdown, markdown_layout, policy, storage
from ..implement import state_first
from ..plan import artifacts, decisions

if TYPE_CHECKING:
    from .projects import Manifest

RECORD = artifacts.PROJECT_BRIEF_FILE
_ID = policy.REQ_ID_RE.pattern
_IDS = rf"{_ID}(?:\s*(?:,|/|&|\band\b|, and\b)\s*{_ID})*"
# The ids a block opens with, after any marks or numbering: `REQ-001:`, `2.1 REQ-001 and REQ-002`, `[REQ-001]`.
OPENING = re.compile(rf"[\W\d_]*({_IDS})")
# Within a paragraph a line starts another requirement only with a label, as wrapped prose can start with an id too:
# `REQ-001:`, `REQ-001 (must) -`, or a capital after the id.
LABEL = re.compile(OPENING.pattern + r"[)\].]*\s*(?:\([^()]*\)\s*)?(?:[:|–—]|-\s|$|(?<=\s)(?=[^\W\da-z_]))")
NAMED = re.compile(rf"[^:.!?]*[(\[]\s*({_IDS})\s*[)\]]\s*:")  # `Sign-in (REQ-001): `.
CLOSING = re.compile(rf"[(\[]\s*({_IDS})\s*[)\]][\W_]*$")
MARKS = re.compile(r"[*_`]")
TASK_BOX = re.compile(r"\[[ xX]\]\s+")
STEP = re.compile(r"\d[.)] *$")  # The marker of a numbered item, whose order counts.
# `2.1 ` or `3. `, which moves when a section is added above; `1.0 ` names a version.
OUTLINE = r"(?:\d+(?:\.\d+)*\.[1-9]\d*\.?|\d+[.)])\s+"
HEADING_NUMBER = re.compile(rf"(?<![^*_]){OUTLINE}(?=[^\W\da-z_])")
ID_NUMBER = re.compile(OUTLINE + rf"(?=[^\w\s]*{_ID})")
BOLD = re.compile(r"(\*\*|__)(?:(?!\1).)*[^.!?\s]\1:?")  # A whole line, as briefs title text without a heading.
CAPTION = re.compile(r"[^\W\da-z_][^.!?]*:")  # A whole line such as `In scope:`.
CAPITAL = re.compile(r"[*_`]*[^\W\da-z_]")
# The levels of a line that heads what follows it, below those of headings, which count in twos so that a caption fits
# right above one: a caption over requirements, a requirement's own title, a caption within its text, and the line a list,
# table or code follows.
GROUP, TITLE, PART, LEAD = 14, 15, 16, 17
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
AROUND = 6  # Words an excerpt keeps on each side of a change.
LONGEST = 80  # Words an excerpt shows before it only counts the rest.


class BriefError(ValueError):
    """Why the brief cannot be compared with its saved wording, and what puts that right."""


class Passage(NamedTuple):
    first: int
    last: int
    under: str  # The headings, captions and items it stands under, up to the one that names its requirement.
    text: str  # On one line, without list markers, numbering or ticks.
    ids: frozenset[str]  # The requirements it states.
    named: frozenset[str]  # Those it only names, where it states none.


# What is saved and compared of passages: each one's `under` and `text`.
Texts = Sequence[Sequence[str]]


class Change(NamedTuple):
    code: str  # Names this very wording, to settle it.
    id: str | None  # None for text no requirement covers.
    split: str | None
    was: str | None
    now: str | None
    source: str  # The brief's name, and the lines that hold its text now.
    respecified: bool = False  # Settled, but its unit still follows the old wording.


class Comparison(NamedTuple):
    saved: dict[str, Any]
    now: dict[str, Any]  # What postflight would save: see `wordings`.
    loose: dict[str, tuple[Texts, Texts]]  # The changes to text no requirement covers, by code.
    changes: list[Change]  # Requirement by requirement, then the text none covers.
    unsaved: list[str]  # Requirements that joined, left or changed units since the last postflight that passed.


@dataclass(slots=True, eq=False)
class _Block:
    line: int
    lines: list[str]
    own: frozenset[str]  # The ids it opens with.
    after: frozenset[str]  # Those of the last block above it, under the same heading, that has any.
    parent: _Block | None = None  # The heading, caption or item it stands under.
    level: int = 0  # A heading's, or a line's that heads what follows it.
    step: int = 0  # Its place among numbered items.

    @property
    def text(self) -> str:
        return " ".join(" ".join(self.lines).split())


def _ids(match: re.Match[str] | None) -> frozenset[str]:
    return frozenset(markdown.requirement_ids(match[1])) if match else frozenset()


def _opening(text: str) -> frozenset[str]:
    plain = MARKS.sub("", text)
    return _ids(OPENING.match(plain) or NAMED.match(plain))


def _closing(text: str) -> frozenset[str]:
    return _ids(CLOSING.search(MARKS.sub("", text)))


def _cell_ids(line: str) -> frozenset[str]:
    """A table row's requirements: the ids of its first cell that names any. Later cells refer to others."""
    cells = (frozenset(markdown.requirement_ids(cell)) for cell in line.split("|"))
    return next((ids for ids in cells if ids), frozenset())


def _is_caption(text: str) -> bool:
    return bool(BOLD.fullmatch(text)) or text.endswith(":")


def _is_title(block: _Block) -> bool:
    """Whether a paragraph is a requirement's title: all bold, or nothing but ids."""
    plain = MARKS.sub("", block.text)
    ids = OPENING.match(plain)
    return bool(block.own and (BOLD.fullmatch(block.text) or ids and not re.search(r"\w", plain[ids.end():])))


def _restarts(line: str, block: _Block) -> bool:
    """Whether a line right under others starts a block: a caption such as `Later:`, what follows one, and another
    requirement. Where the one above has no label, any line that opens with an id is another."""
    plain, first = MARKS.sub("", line), block.lines[0]
    return bool(LABEL.match(plain) or NAMED.match(plain) or BOLD.fullmatch(line) or CAPTION.fullmatch(line)
                or len(block.lines) == 1 and (_is_title(block) or not block.own and _is_caption(first))
                or block.own and OPENING.match(plain) and not LABEL.match(MARKS.sub("", first)))


class _Outline:
    """The brief's headings, paragraphs, list items, table rows and code, each with what it stands under."""

    def __init__(self, text: str) -> None:
        self.blocks: list[_Block] = []
        # What is open: how many quotes and list items hold it, its level, 0 for a list item, and its block.
        self.open: list[tuple[int, int, _Block]] = []
        self.paragraph: tuple[int, _Block] | None = None  # The block right above, if it is one, and what holds it.
        self.inside = 0  # How many quotes and items hold the block right above.
        self.stated: frozenset[str] = frozenset()
        self.steps: Counter[_Block | None] = Counter()
        lines, raw = markdown_layout.markdown_lines(text), markdown_layout.LINE_ENDING.split(text)
        self.captions = Counter(_plain(line.text) for line in lines if _is_caption(line.text.strip()))
        kind, table = "blank", False
        for number, line in enumerate(lines, 1):
            if not line.lazy:
                self.close(line.kept)
            above, kind = kind, "code" if line.kind == "fence" else line.kind
            table = table and kind == above == "text" and not line.opened
            body = line.text.strip()
            if kind in {"blank", "break"}:
                continue
            if kind == "heading":
                if heading := markdown_layout.atx_heading(line.text):
                    self.add(number, heading[1], len(line.opened) + line.kept, level=2 * heading[0])
                elif not (self.open and self.open[-1][2] is self.blocks[-1]):  # A line's underline; an item heads its own.
                    self.head(self.blocks[-1], line.kept, 2 if body.startswith("=") else 4)
                continue
            if kind == above == "text" and not line.opened:
                if "|" in body and decisions.DELIMITER_RE.fullmatch(body):
                    table, self.paragraph = True, None  # What looked like one is the header.
                    continue
                # Right under a list, without a blank line, a capital starts text of its own, not more of the last item.
                outside = line.kept < self.inside and CAPITAL.match(body)
                if not (table or body.startswith("|") or outside or _restarts(body, self.blocks[-1])):
                    self.blocks[-1].lines.append(body)
                    continue
            elif kind == "code" and above in {"text", "code"} and not line.opened:
                self.blocks[-1].lines.append(body)
                continue
            marker = raw[number - 1].expandtabs(4)[:-len(line.text)]
            self.add(number, body, line.kept, line.opened, row=table or kind == "text" and body.startswith("|"),
                     code=kind == "code", step=bool(STEP.search(marker)))

    def close(self, depth: int, level: int = LEAD + 1) -> None:
        """Close what sits in more quotes and items than `depth` and, in as many, what has at least this level."""
        while self.open and (self.open[-1][0], self.open[-1][1]) >= (depth, level):
            self.open.pop()

    def head(self, block: _Block, depth: int, level: int) -> None:
        """Make a block the heading of what follows it."""
        self.close(depth, level)
        self.paragraph = None
        if level <= GROUP:
            self.stated = block.own
        block.lines[0] = HEADING_NUMBER.sub("", block.lines[0], count=1)
        block.level, block.parent = level, self.open[-1][2] if self.open else None
        self.open.append((depth, level, block))

    def add(self, number: int, body: str, depth: int, opened: Sequence[int] = (), *, level: int = 0, row: bool = False,
            code: bool = False, step: bool = False) -> None:
        self.close(depth)
        self.inside = depth + len(opened)
        listed = any(opened)
        if prefix := ID_NUMBER.match(body) or listed and TASK_BOX.match(body):
            body = body[prefix.end():]
        block = _Block(number, [body], _cell_ids(body) if row else _opening(body), self.stated)
        led = listed or row or code
        states = block.own or _closing(body)
        if self.paragraph and self.paragraph[0] <= depth and (rank := self.rank(self.paragraph[1], led, states, level)):
            self.head(self.paragraph[1], self.paragraph[0], rank)
        self.blocks.append(block)
        self.stated = block.own or self.stated
        if level:
            self.head(block, depth, level)
            return
        if not led:
            depth += len(opened)
            self.close(depth, TITLE if block.own else LEAD)
        block.parent = self.open[-1][2] if self.open else None
        self.paragraph = None if led else (depth, block)
        if step and not markdown.requirement_ids(body):
            self.steps[block.parent] += 1
            block.step = self.steps[block.parent]
        self.open.extend((depth + at, 0, block) for at, column in enumerate(opened, 1) if column and led)

    def rank(self, block: _Block, led: bool, states: frozenset[str], level: int) -> int:
        """The level at which a paragraph heads the block right after it, or 0: `led` tells a list item, table row or
        code, `states` its ids, and `level` a heading's."""
        text = block.text
        if _is_title(block):
            return TITLE
        if led:
            return LEAD if block.own or text[-1] not in ".!?" else 0
        if block.own or not _is_caption(text) or level and not states:
            return 0
        if states:
            return level - 1 if level else GROUP
        # One that comes back, such as `Details:`, is part of what it follows; any other heads all that comes after it.
        return PART if self.captions[_plain(text)] > 1 else GROUP


def passages(text: str) -> list[Passage]:
    """The brief block by block. A block states the ids it opens with, else those of what it stands under and any in
    brackets at its end; one that states none belongs to the ids it or what it stands under names. What stands under a
    heading or caption carries it, so that is a passage of its own only when it has ids or nothing under it, or is the
    title, which nothing carries."""
    blocks, nobody = _Outline(text).blocks, frozenset[str]()
    title = next((block for block in blocks if block.level == 2), None)
    carried: set[_Block] = set()  # What some text stands under.
    for block in reversed(blocks):
        if block.parent and (block in carried or re.search(r"\w", block.text)):
            carried.add(block.parent)
    heads = Counter((block.parent, _plain(block.text)) for block in blocks if block.level)
    read: dict[_Block | None, Passage] = {None: Passage(0, 0, "", "", nobody, nobody)}
    found = []
    for block in blocks:
        parent, said = read[block.parent], block.text
        closing = _closing(said)
        # A caption that comes back under one heading, such as `Acceptance criteria:`, is about the requirement above it.
        again = block.after if heads[block.parent, _plain(said)] > 1 else nobody
        ids = block.own or parent.ids | closing | again
        named = nobody if ids else frozenset(markdown.requirement_ids(said)) or parent.named
        last = block.line + max((at for at, line in enumerate(block.lines) if line), default=0)
        passage = Passage(block.line, last, parent.under, f"{block.step}) {said}" if block.step else said, ids, named)
        if re.search(r"\w", said) and (block.own or closing or not block.level or block is title or block not in carried):
            found.append(passage)
        # For what stands under it: a requirement's own line goes by its ids, and nothing stands apart for the title.
        under = (", ".join(sorted(block.own or closing)) if block.own or closing else
                 "" if block is title else " › ".join(filter(None, (parent.under, said))))
        read[block] = passage._replace(under=under)
    return found


def wordings(found: list[Passage], ids: Iterable[str]) -> dict[str, Any]:
    """What is saved of a brief: for each requirement the text that states or names it or, when there is none, other
    requirements' text that names it, and whether any states it; and the text no requirement covers."""
    rows = {}
    for req_id in ids:
        texts = ([passage for passage in found if req_id in passage.ids | passage.named]
                 or [passage for passage in found if req_id in markdown.requirement_ids(f"{passage.under} {passage.text}")])
        rows[req_id] = {"wording": _texts(texts), "stated": any(req_id in passage.ids for passage in texts)}
    return {"requirements": rows, "loose": _texts(passage for passage in found if not passage.ids | passage.named)}


def _texts(found: Iterable[Passage]) -> list[list[str]]:
    return [[passage.under, passage.text] for passage in found]


def _plain(text: str) -> str:
    return re.sub(r"\s+|\*\*|__|`", "", text)


def _sentences(texts: Texts) -> Counter[tuple[str, str]]:
    """The sentences of these texts with what each stands under, without white space, bold and code marks: what comparing
    them goes by, so that order, line breaks and splitting or joining paragraphs are no change."""
    return Counter((_plain(under), _plain(sentence)) for under, text in texts for sentence in SENTENCE_END.split(text))


def _without(texts: Texts, others: Texts) -> list[Sequence[str]]:
    """The texts with a sentence that none of the others holds."""
    known = _sentences(others).keys()
    return [text for text in texts if not _sentences([text]).keys() <= known]


def _shown(texts: Texts) -> str:
    """These texts on one line, each run of them after what it stands under."""
    return " ".join(" › ".join(filter(None, (under, " ".join(text for _, text in run))))
                    for under, run in groupby(texts, key=lambda pair: pair[0]))


def _cut(words: list[str], spans: list[tuple[int, int]]) -> str:
    shown = " … ".join(" ".join(words[first:last]) for first, last in spans)
    shown = ("… " if spans[0][0] else "") + shown + (" …" if spans[-1][1] < len(words) else "")
    kept = shown.split()
    return shown if len(kept) <= LONGEST else f"{' '.join(kept[:LONGEST])} … ({len(kept) - LONGEST} more words)"


def excerpt(was: Texts, now: Texts) -> tuple[str | None, str | None]:
    """The texts only one wording holds, cut to each place where they differ and a few words around it; None for a
    wording without any. Where only one side has such texts, both show in full, to place the change."""
    old, new = _without(was, now), _without(now, was)
    before, after = (_shown(texts).split() for texts in ((old, new) if old and new else (was, now)))
    groups = list(SequenceMatcher(None, before, after, autojunk=False).get_grouped_opcodes(AROUND))
    if not groups:
        return " ".join(before) or None, " ".join(after) or None
    return (_cut(before, [(group[0][1], group[-1][2]) for group in groups]) or None,
            _cut(after, [(group[0][3], group[-1][4]) for group in groups]) or None)


def _source(brief: Path, found: list[Passage], was: Texts, now: Texts) -> str:
    """Where the brief holds what is new in `now`, or all of it, as links name lines; its name alone when it holds none."""
    texts = [list(text) for text in _without(now, was) or now]
    spans: list[list[int]] = []
    for passage in found:
        if [passage.under, passage.text] not in texts:
            continue
        if spans and passage.first <= spans[-1][1] + 1:
            spans[-1][1] = passage.last
        else:
            spans.append([passage.first, passage.last])
    return ", ".join(f"{brief.name}#L{first}" + (f"-L{last}" if last > first else "") for first, last in spans) or brief.name


def _code(*what: Any) -> str:
    return mutable_inputs.digest(what)[:8]


def _spec(unit_dir: Path) -> str | None:
    path = unit_dir / "spec.md"
    return mutable_inputs.digest([storage.read_text(path)]) if storage.has_record(path) else None


def _made(unit_dir: Path, req_id: str) -> str | None:
    """A digest of what a unit made for a requirement's wording: the sections that name it, else its whole plan, and a
    Direct or state-first unit's failing checks. None before there is any."""
    texts = {path.name: storage.read_text(path) for path in storage.entries(unit_dir / "sections", "*.md")}
    naming = {name: text for name, text in texts.items()
              if name != "index.md" and req_id in markdown.requirement_ids(markdown_layout.visible_markdown(text))}
    texts.update({name: storage.read_text(unit_dir / name) for name in policy.PLAN_FILES if storage.has_record(unit_dir / name)})
    if mode := state_first.record_mode(unit_dir):
        if mode == "direct":  # Passing one marks it as proven, which makes it no other check.
            reds = storage.load_json(unit_dir / policy.STATUS_FILE).get("reds")
            checks = [{**red, "proven": None} if isinstance(red, dict) else red for red in reds or []]
        else:
            checks = [entry.get("red") for entry in state_first.load_status(unit_dir)["sections"].values()]
        return mutable_inputs.digest([naming or texts, checks])
    return mutable_inputs.digest([naming or texts]) if texts else None


def _owed(row: dict[str, Any], unit_dir: Path, req_id: str) -> dict[str, Any] | None:
    """What a unit has yet to follow since a change was settled. New sections show that it does. A Direct or state-first
    unit's records prove its tree, not each requirement, so it settles again; one that cannot be read still owes it."""
    if not (rework := row.get("rework")):
        return None
    try:
        return rework if state_first.record_mode(unit_dir) or _made(unit_dir, req_id) == rework["made"] else None
    except (OSError, ValueError):
        return rework


def _load(project_dir: Path) -> dict[str, Any] | None:
    path = project_dir / RECORD
    try:
        if not storage.has_record(path):
            return None
        saved = storage.load_json(path)
        rows = list(saved["requirements"].values())
        reworks = [row["rework"] for row in rows if "rework" in row]
        texts = [saved["loose"], *(row["wording"] for row in rows), *(owed[key] for owed in reworks for key in ("was", "now"))]
        if not (isinstance(saved["source"], str) and isinstance(saved["specs"], dict) and isinstance(saved["settled"], list)
                and all(isinstance(row["stated"], bool) and isinstance(row["unit"], str) for row in rows)
                and all(isinstance(owed["made"], str) for owed in reworks)
                and all(isinstance(part, str) for pairs in texts for under, text in pairs for part in (under, text))):
            raise ValueError("it is malformed")
        return saved
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise BriefError(f"The saved wording of the brief cannot be read ({exc}): restore {path}. Delete it only if the "
                         "user rules that nothing planned or built has to change.") from None


def _owners(manifest: Manifest) -> dict[str, str]:
    """Each requirement's unit, in manifest order. An adopted area's own record holds the wording that its code meets."""
    return {own: split for split, ids in manifest.ownership.requirements.items() if split not in manifest.ownership.adopted for own in sorted(ids)}


def _sections(texts: Texts) -> dict[str, list[Sequence[str]]]:
    """Texts by what they stand under."""
    sections: dict[str, list[Sequence[str]]] = {}
    for text in texts:
        sections.setdefault(_plain(text[0]), []).append(text)
    return sections


def _reattribute(saved: dict[str, Any], now: dict[str, Any]) -> None:
    """Text that stays as and where it was is no change when only its owner reads differently, such as the list under a
    caption once a second requirement gets one too: let what was saved follow, unless its new owner had text there."""
    def key(text: Sequence[str]) -> tuple[str, ...]:
        return tuple(map(_plain, text))

    def places(texts: Texts) -> set[str]:
        return {_plain(under) for under, _ in texts}

    rows, loose = saved["requirements"], {key(text) for text in now["loose"]}
    held = {req_id: {key(text) for text in row["wording"]} for req_id, row in now["requirements"].items() if req_id in rows}
    had, general = {req_id: places(rows[req_id]["wording"]) for req_id in held}, places(saved["loose"])
    stays = []
    for text in saved["loose"]:
        owners = [] if key(text) in loose else [
            req_id for req_id, keys in held.items() if key(text) in keys and _plain(text[0]) not in had[req_id]]
        for req_id in owners:
            rows[req_id]["wording"].append(text)
        if not owners:
            stays.append(text)
    for req_id, keys in held.items():
        left = [text for text in rows[req_id]["wording"] if key(text) in loose - keys and _plain(text[0]) not in general]
        rows[req_id]["wording"] = [text for text in rows[req_id]["wording"] if text not in left]
        stays.extend(left)
    saved["loose"] = stays


def _loose(was: Texts, now: Texts) -> dict[str, tuple[Texts, Texts]]:
    """The text no requirement covers, one change for all under one heading, caption or item: by code, the old and the
    new texts. A heading that got another name is one change with its texts, as far as half their words stayed."""
    before, after = _sections(was), _sections(now)
    changed = [under for under in {**after, **before} if _sentences(before.get(under, [])) != _sentences(after.get(under, []))]
    gone = {under: set(_shown(before[under]).split()) for under in changed if under not in after}
    pairs: list[tuple[Texts, Texts]] = []
    for under in changed:
        old = before.get(under, [])
        if under not in before:
            words = set(_shown(after[under]).split())
            share, name = max(((2 * len(words & theirs) / (len(words) + len(theirs)), name) for name, theirs in gone.items()),
                              default=(0, ""))
            if share >= 0.5:
                old = before[name]
                gone.pop(name)
        if under in after:
            pairs.append((old, after[under]))
    pairs.extend((before[under], []) for under in gone)
    return {_code(old, new): (old, new) for old, new in pairs}


def differences(saved: dict[str, Any], now: dict[str, Any]) -> tuple[dict[str, tuple[Texts, Texts]],
                                                                     dict[str, tuple[Texts, Texts]]]:
    """What a brief says otherwise than its saved wording, as old and new texts: by requirement, then by code for the text
    none covers."""
    _reattribute(saved, now)
    changed = {}
    for req_id, held in now["requirements"].items():
        if row := saved["requirements"].get(req_id):
            # Text that only names it does not hold what the brief once stated.
            texts = held["wording"] if held["stated"] or not row["stated"] else []
            if _sentences(row["wording"]) != _sentences(texts):
                changed[req_id] = row["wording"], texts
    return changed, _loose(saved["loose"], now["loose"])


def _moved(rows: dict[str, Any], owners: dict[str, str]) -> set[str]:
    """The requirements that went to another unit since their wording was saved, where they are new work: see `keep`. A
    unit under a new name is no other: its old name is gone, the new one is new, and nothing came from elsewhere."""
    before, now = {row["unit"] for row in rows.values()}, set(owners.values())
    origins = {split: {rows[req_id]["unit"] for req_id, owner in owners.items() if owner == split and req_id in rows}
               for split in now}
    return {req_id for req_id, split in owners.items() if req_id in rows and (unit := rows[req_id]["unit"]) != split
            and (unit in now or split in before or len(origins[split]) > 1)}


def compare(project_dir: Path, manifest: Manifest) -> Comparison | None:
    """How the brief differs from its saved wording, and each settled change its unit does not follow yet. None before
    the first project postflight that passed."""
    if (saved := _load(project_dir)) is None:
        return None
    if manifest.source is None:
        raise BriefError(f"The brief {saved['source']} is gone: restore it, or name it as `source` in the manifest's "
                         "metadata.")
    found, owners = passages(storage.read_text(manifest.source)), _owners(manifest)
    now, moved = wordings(found, owners), _moved(saved["requirements"], owners)
    changed, loose = differences(saved, now)
    changes = []
    for req_id, split in owners.items():
        settled = req_id not in changed
        if settled:
            row = saved["requirements"].get(req_id, {})
            if req_id in moved or not (owed := _owed(row, project_dir / split, req_id)):
                continue
            changed[req_id] = owed["was"], owed["now"]
        was, new = changed[req_id]
        changes.append(Change(_code(req_id, new), req_id, split, *excerpt(was, new), _source(manifest.source, found, was, new),
                              settled))
    for code, (was, new) in loose.items():
        changes.append(Change(code, None, None, *excerpt(was, new), _source(manifest.source, found, was, new)))
    units = {req_id: row["unit"] for req_id, row in saved["requirements"].items()}
    return Comparison(saved, now, loose, changes, [req_id for req_id in {**owners, **units} if owners.get(req_id) != units.get(req_id)])


def step(changes: Sequence[Change]) -> tuple[str, list[str]]:
    """What open changes to requirements, or to text no requirement covers, ask for, and the arguments that settle them;
    no arguments where the brief dropped a requirement, which goes first."""
    gone = [change for change in changes if change.id and change.now is None]
    where, ids, splits = (", ".join(dict.fromkeys(filter(None, parts))) for parts in zip(
        *((change.source, change.id, change.split) for change in gone or changes)))
    if gone:
        return (f"{where} no longer holds {ids}: ask the user whether to drop or restore that. Dropping it takes it out of the "
                f"manifest and {splits}, with what was built for it, and needs a new final suite; a unit left without "
                "requirements goes too"), []
    settling = [part for change in changes for part in ("--change", change.code)]
    how = f"project-settle {' '.join(settling)} --respecified"
    text = (f"{where} changed {ids}: update {splits.replace(',', '/spec.md,')}/spec.md, then settle that with {how}" if ids else
            f"{where} changed text no requirement covers: ask the user which requirements it touches, add one to the manifest "
            f"and a unit's spec for new work, update their specs, then settle that with {how} and --touches for each")
    return (f"{text}. Where the user rules that nothing has to change, give --same-meaning their words in place of "
            "--respecified"), [*settling, "--respecified"]


def _specs(project_dir: Path, manifest: Manifest) -> dict[str, str | None]:
    return {split: _spec(project_dir / split) for split in manifest.ownership.requirements}


def keep(project_dir: Path, manifest: Manifest) -> None:
    """Save how the brief words everything, once project postflight passed; not over a change made since it looked. A
    Direct or state-first unit has yet to follow a requirement that joined it since the last time, whatever its wording."""
    compared = compare(project_dir, manifest)
    if manifest.source is None or compared and any(not change.respecified for change in compared.changes):
        return
    owners = _owners(manifest)
    now = compared.now if compared else wordings(passages(storage.read_text(manifest.source)), owners)
    rows, known = now["requirements"], compared.saved["requirements"] if compared else {}
    joined = owners.keys() - known.keys() | _moved(known, owners) if compared else set()
    for req_id, split in owners.items():
        rows[req_id]["unit"] = split
        if req_id in joined and state_first.record_mode(project_dir / split):
            rows[req_id]["rework"] = {"made": _made(project_dir / split, req_id), "was": [], "now": rows[req_id]["wording"]}
        elif "rework" in known.get(req_id, {}):
            rows[req_id]["rework"] = known[req_id]["rework"]
    storage.write_json(project_dir / RECORD, {"version": 1, "source": manifest.source.name, **now, "specs": _specs(project_dir, manifest),
                                              "settled": compared.saved["settled"] if compared else []})


def _owe(row: dict[str, Any], unit_dir: Path, req_id: str, was: Texts, now: Texts, ruled: bool) -> None:
    """Note what a unit with a plan has yet to follow, with what it still owed. A ruling adds nothing of its own, and a
    change taken back before the unit followed it leaves nothing."""
    owed, made = _owed(row, unit_dir, req_id), _made(unit_dir, req_id)
    row.pop("rework", None)
    if owed:
        made = owed["made"] if ruled else made
        passing = owed["now"] if made == owed["made"] else []  # Wording that came and went before the unit followed it.
        was, now = [*owed["was"], *_without(was, passing)], [*_without(owed["now"], was), *now]
    elif ruled:
        return
    if made and _sentences(was) != _sentences(now):
        row["rework"] = {"made": made, "was": was, "now": now}


def _settling(compared: Comparison, owners: dict[str, str], codes: list[str], ruling: str | None,
              touches: list[str]) -> list[Change]:
    """The changes these codes name, or why they cannot be settled so."""
    listed = {change.code: change for change in compared.changes}
    if unknown := [code for code in codes if code not in listed]:
        raise ValueError(f"No change has the code {', '.join(unknown)}. The brief may have changed again: status lists each "
                         "change with its code")
    chosen = [listed[code] for code in dict.fromkeys(codes)]
    opened = [change for change in chosen if not change.respecified]
    if dropped := [change.id for change in opened if change.id and change.now is None]:
        raise ValueError(f"The brief no longer holds {', '.join(dropped)}: drop it from the manifest and its unit, or "
                         "restore it in the brief")
    if foreign := [req_id for req_id in touches if req_id not in owners]:
        raise ValueError(f"No unit owns {', '.join(foreign)}")
    if ruling is None and not touches and any(change.id is None for change in opened):
        raise ValueError("Name each requirement the changed text touches with --touches, as the user says, and for new work "
                         "one added to the manifest and a unit's spec. Only if nothing has to change, give the user's words "
                         "with --same-meaning")
    return sorted(chosen, key=lambda change: not change.respecified)  # An open one may add to what a settled one owes.


def _reworked(unit_dir: Path, change: Change, before: str) -> bool:
    """Whether settling a change again ends its unit's rework. Sections show that by themselves; a Direct or state-first
    unit needs a new plan or failing check, and a final suite that passed on the tree as it is now."""
    if not state_first.record_mode(unit_dir):
        return False
    if _made(unit_dir, str(change.id)) == before:
        raise ValueError(f"{change.split} still has the plan and failing checks it had when {change.id} was settled: rework "
                         "it first")
    status = storage.load_json(unit_dir / policy.STATUS_FILE)
    tree = state_first.observe_tree(unit_dir, state_first.target_dir(unit_dir, status))
    if error := state_first.final_error(unit_dir, status, tree):
        raise ValueError(f"{change.split} is not reworked yet. {error}")
    return True


def settle(project_dir: Path, manifest: Manifest, codes: list[str], ruling: str | None, touches: list[str]) -> list[Change]:
    """Take the brief's wording for these changes: because the specs now say it, which leaves planned units to follow
    it, or by the user's ruling that nothing has to change. `touches` names the requirements that new text changes
    without belonging to them. All or nothing: whatever it refuses is raised before the record is written."""
    if (compared := compare(project_dir, manifest)) is None:
        raise ValueError("No wording of the brief is saved yet: a project postflight that passes saves it")
    saved, now = compared.saved, compared.now["requirements"]
    owners, specs, rows = _owners(manifest), _specs(project_dir, manifest), saved["requirements"]
    chosen = _settling(compared, owners, codes, ruling, touches)
    reached = [*(change.id for change in chosen if change.id and not change.respecified), *touches]
    # As last taken in, a renamed unit's under its old name.
    unsaid = dict.fromkeys(split for req_id in reached if specs[split := owners[req_id]] in {
        None, *(saved["specs"].get(unit) for unit in (split, rows.get(req_id, {}).get("unit")))})
    if ruling is None and unsaid:
        raise ValueError(f"{', '.join(f'{split}/spec.md' for split in unsaid)} does not say it yet: update it first, or give "
                         "the user's words with --same-meaning if nothing has to change")
    for change in chosen:
        unit_dir = project_dir / (change.split or "")
        if change.respecified:
            row = rows[change.id]
            if ruling is None and not _reworked(unit_dir, change, row["rework"]["made"]):
                continue
            del row["rework"]
        elif change.id:
            was, new = rows[change.id]["wording"], now[change.id]["wording"]
            rows[change.id].update(now[change.id])
            _owe(rows[change.id], unit_dir, change.id, was, new, ruling is not None)
        else:
            was, new = compared.loose[change.code]
            saved["loose"] = [*(text for text in saved["loose"] if text not in was), *new]
        for req_id in touches if not change.respecified else []:
            if req_id != change.id:
                row = rows.setdefault(req_id, {**now[req_id], "unit": owners[req_id]})
                _owe(row, project_dir / owners[req_id], req_id, was, new, False)
        saved["settled"].append({key: value for key, value in (
            ("code", change.code), ("id", change.id), ("was", change.was), ("now", change.now), ("touches", touches or None),
            ("same_meaning", ruling), ("at", storage.now_iso())) if value is not None})
    if all(change in chosen for change in compared.changes if not change.respecified):
        saved["specs"] = specs  # Kept until then, as one edit of a spec can answer several changes.
    storage.write_json(project_dir / RECORD, saved)
    return chosen
