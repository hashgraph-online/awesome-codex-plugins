"""Read an adopted area: where its spec says each behavior lives and what proves it, and whether that still holds.

An area is a unit of a project whose spec has an `Observed:` line. The brief holds each requirement's sentence, which
callers hand in, the spec its ways in, code and tests, and `observed.json` beside it their hashes and what the tests noticed."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Iterator, Sequence
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any, NamedTuple

from ..core import evidence_text as _evidence_text
from ..core import markdown as _markdown
from ..core import markdown_layout as _markdown_layout
from ..core import policy as _policy
from ..core import storage as _storage
from ..plan import decisions as _decisions
from . import code_places as _places

RECORD = "observed.json"
VERSION = 1  # Of the hashes and fields in `observed.json`.
PLACES = {str: {"lines": [int], "size": int, "sha": str}}
SHAPE = {"version": int, "target": str, "ways": [str], "requirements": {str: {"sentence": str, "code": PLACES}}}
ODD_ROWS = {str: {"code": PLACES}}
PARTS = {"failed": {"why": str, "met": PLACES},  # What a requirement may have besides.
         "leads": {str: str},  # What its routes name besides their address.
         "proof": {"argv": [str], "tests": PLACES, "breaks": [[str]], "why": [str], "noticed": int, "tried": int, "possible": int,
                   "unnoticed": [{"cited": str, "sha": str, "at": int, "code": str, "made": str}]}}
WITHOUT_GIT = "without Git"
RAN = ("verified", "partly-proven", "unproven")  # What a requirement comes to once its tests met broken code.
# A brief may also say what was observed, so the line of an area holds the commit it was read at and nothing else.
MARK = re.compile(rf"^[ \t]*(?:[-*+][ \t]+)?[*_]*Observed[*_]*:[*_]*[ \t]*`?([0-9a-f]{{7,64}}|{WITHOUT_GIT})`?[ \t]*$", re.MULTILINE)
BOUNDARY = re.compile(r"^[ \t]*(?:[-*+][ \t]+)?[*_]*Boundary[*_]*:[*_]*[ \t]*(.*)$", re.MULTILINE | re.IGNORECASE)
LABEL = re.compile(r"\s*(?:[-*+]\s+)?[*_]*(ways? in|code|proof|breaks?|gaps?)[*_]*\s*:[*_]*\s*(.*)", re.IGNORECASE)
SPAN = re.compile(r"(`+)(.+?)\1(?!`)")
WAY = re.compile(rf"{SPAN.pattern}(?:\s*\(\s*`([^`]+)`\s*\))?")
CHANGE = re.compile(rf"{SPAN.pattern}\s*(?:->|→|=>)\s*(?:nothing\b|(`+)(.+?)\3(?!`))[\s:,;(–—-]*(.*)")  # `old` -> `new`: why
ODD = re.compile(r"\bODD-[A-Z0-9][A-Z0-9-]*\b")
RULING = re.compile(r"(open|keep|fix|drop)\b\W*(.*)", re.IGNORECASE)
ODD_COLUMNS = {"id": {"id"}, "what": {"what happens", "what", "behavior"}, "code": {"code"}, "ruling": {"ruling"}, "words": {"in the user s words", "the user s words", "user s words", "words"}}
GUESS = re.compile(r"\b(?:probably|presumably|seems?|appears? to|might|maybe|perhaps|supposedly|apparently|unclear|not sure|I think|TODO|TBD)\b", re.IGNORECASE)
WISH = re.compile(r"\b(?:should|ought to|shall|we want|would like)\b", re.IGNORECASE)
VAGUE = re.compile(r"\b(?:correctly|properly|appropriately|as expected|as needed|etc)\b", re.IGNORECASE)
QUOTED = re.compile(r"`[^`]*`|\"[^\"]*\"|“[^”]*”")


class Behavior(NamedTuple):
    """One requirement of an area, as its spec describes it."""
    id: str
    title: str
    ways: dict[str, str]  # Each with the file it stands in, if the survey does not list it.
    code: list[str]
    proof: list[str]
    reason: str  # Why nothing proves it.
    breaks: list[tuple[str, str]]
    gaps: dict[tuple[str, str], str]  # Lines before and after a mistake that no test has to notice, and why.


class Odd(NamedTuple):
    """Behavior that looks wrong, and what the user made of it."""
    id: str
    what: str
    code: list[str]
    ruling: str
    requirement: str
    words: str


class Area(NamedTuple):
    folder: Path
    commit: str
    boundary: list[str]
    behaviors: dict[str, Behavior]
    left_out: dict[str, str]  # Ways in that no requirement names, and why.
    odd: list[Odd]
    findings: list[str]


class State(NamedTuple):
    """How a requirement stands, and why it is not `verified`."""
    state: str  # `verified`, `partly-proven`, `unproven`, `failing`, `stale` or `pending`.
    why: list[str]
    changed: Sequence[str] = ()  # The citations of what changed, as they were saved.
    rerun: bool = False  # Its code is as it was: running its tests again is enough.

    @property
    def files(self) -> list[str]:
        """Where that stands."""
        return sorted({_places.split(cited)[0] for cited in self.changed})


NEW = State("pending", ["not recorded yet"])


def spans(text: str) -> list[str]:
    """What stands between backticks or, without any, between commas."""
    found = [match[2].strip() for match in SPAN.finditer(text)]
    return found or [part for one in text.split(",") if (part := one.strip().rstrip("."))]


def _ways(text: str) -> dict[str, str]:
    """The ways in that a line names, as in `POST /cart`, `z` (`templates/bash.txt`)."""
    return {match[2].strip(): match[3] or "" for match in WAY.finditer(text)} or dict.fromkeys(spans(text), "")


def _held(text: str) -> str:
    """The code in a span, without the spaces that keep a backtick apart from the ones around it."""
    return text[1:-1] if text[:1] == text[-1:] == " " and text.strip() else text


def is_observed(text: str) -> bool:
    """Whether a unit's spec describes what the product does already."""
    return bool(MARK.search(_markdown_layout.visible_markdown(text)))


def _behavior(heading: str, lines: list[str], findings: list[str]) -> Behavior:
    own = _markdown.requirement_ids(heading)[0]
    title = re.sub(r"^\W+|\W+$", "", heading.replace(own, "", 1)).strip()
    said: dict[str, list[str]] = {}
    label = None
    for line in lines:
        if match := LABEL.fullmatch(line):
            label = "ways" if match[1].lower().startswith("way") else match[1].lower().rstrip("s")
            said.setdefault(label, []).append(match[2])
        elif label and line.strip() and line[:1] in " \t":
            said[label][-1] += f" {line.strip()}"
        else:
            label = None
    proof = " ".join(said.get("proof", []))
    nothing = re.fullmatch(r"none\b\W*(.*)", proof, re.IGNORECASE)
    breaks, gaps = [], {}
    for line in said.get("break", []):
        if match := CHANGE.fullmatch(line.strip()):
            breaks.append((_held(match[2]), _held(match[4] or "")))
        else:
            findings.append(f"{own}: write a break as `old text` -> `new text`, both in backticks.")
    for line in said.get("gap", []):
        if (match := CHANGE.fullmatch(line.strip())) and _evidence_text.substantive(match[5]):
            gaps[" ".join(match[2].split()), " ".join((match[4] or "").split())] = match[5]
        else:
            findings.append(f"{own}: write a gap as adopt prove names it, and why it does no harm: `old line` -> `new line`: nobody can see the difference.")
    ways = {way: file for line in said.get("ways", []) if not re.match(r"none\b", line, re.IGNORECASE) for way, file in _ways(line).items()}
    behavior = Behavior(own, title, ways,
                        [cited for line in said.get("code", []) for cited in spans(line)], [] if nothing else spans(proof), nothing[1].strip() if nothing else "", breaks, gaps)
    if not title:
        findings.append(f"{own}: give it a title of a few words.")
    if not behavior.code:
        findings.append(f"{own}: say where it lives, as in Code: `src/cart.ts#addItem`.")
    if not behavior.proof and not behavior.reason:
        findings.append(f"{own}: name the test that proves it, or write Proof: none, and why.")
    return behavior


def _odd(lines: list[str], findings: list[str]) -> Iterator[Odd]:
    for header, rows, _ in _decisions.tables(lines):
        columns = _decisions.columns(_decisions.header_names(header), ODD_COLUMNS)
        if min(columns["id"], columns["ruling"]) < 0:
            continue
        for row in rows:
            cells = {name: row[index].strip() if 0 <= index < len(row) else "" for name, index in columns.items()}
            own, ruled = ODD.search(cells["id"]), RULING.match(cells["ruling"].strip("`*_ ") or "open")
            if not own or not ruled:
                findings.append(f"{cells['id'] or 'A row'} under Odd behavior needs an ID such as ODD-CART-01 and a ruling: open, keep, fix or drop.")
                continue
            ruling, ids = ruled[1].lower(), _markdown.requirement_ids(ruled[2])
            yield (odd := Odd(own[0], cells["what"], spans(cells["code"]), ruling, ids[0] if ids else "", _decisions.clean(cells["words"])))
            if ruling != "open" and not ids:
                findings.append(f"{own[0]}: name the requirement that its ruling became, as in {ruling}: REQ-CART-07.")
            if ruling != "open" and not _evidence_text.substantive(cells["words"]):
                findings.append(f"{own[0]}: only the user rules on odd behavior; quote their words.")
            if not odd.what or not odd.code:
                findings.append(f"{own[0]}: say what happens and in which code, as in `src/cart.ts#addItem`.")


def read(folder: Path) -> Area:
    """An area as its spec describes it, with what the spec leaves out or says twice."""
    text = _storage.read_text(folder / "spec.md")
    lines, _ = _markdown_layout.markdown_visible_lines(text)
    findings: list[str] = []
    marked, boundary = (line.search("\n".join(lines)) for line in (MARK, BOUNDARY))
    behaviors: dict[str, Behavior] = {}
    left_out: dict[str, str] = {}
    parts: list[tuple[int, str, list[str]]] = []
    for line in lines:
        if heading := _markdown_layout.atx_heading(line):
            parts.append((*heading, []))
        elif parts:
            parts[-1][2].append(line)
    for level, title, held in parts:
        if level > 1 and re.match(r"\W*REQ-", title) and (ids := _markdown.requirement_ids(title)):
            if ids[0] in behaviors:
                findings.append(f"{ids[0]} has two entries.")
            behaviors[ids[0]] = _behavior(title, held, findings)
        elif re.match(r"left out\b", title, re.IGNORECASE):
            for line in filter(None, map(str.strip, held)):
                ends = SPAN.sub(lambda match: "_" * len(match[0]), line).find(":")  # The names stand before the first colon outside backticks.
                named, reason = [match[2].strip() for match in SPAN.finditer(line[:max(ends, 0)])], line[ends + 1:].strip()
                if not named or not reason:
                    findings.append(f"Under Left out, write each way in with its reason, as in - `GET /debug`: only answers in development. This does not: {line[:80]}")
                    continue
                left_out.update(dict.fromkeys(named, reason))
    odd = list(_odd(lines, findings))
    findings += [f"{own} has two rows." for own, count in Counter(row.id for row in odd).items() if count > 1]
    if not behaviors:
        findings.append("No requirement has an entry yet, such as ### REQ-CART-01 Put a product in the cart.")
    return Area(folder, marked[1] if marked else "", spans(boundary[1]) if boundary else [], behaviors, left_out, odd, findings)


def bounded(text: str, boundary: str) -> str:
    """A spec that names this boundary instead of its own, in the line where `read` finds it, or in a new one."""
    lines, seen = text.split("\n"), "\n".join(_markdown_layout.markdown_visible_lines(text.replace("\r\n", "\n"))[0])
    own = BOUNDARY.search(seen)
    if found := own or MARK.search(seen):
        at = seen.count("\n", 0, found.start())
        named = re.match(r"([^`]*)`[^`]*`(?:\s*,\s*`[^`]*`)*(.*)", lines[at], re.DOTALL) if own else None
        said = named[2].replace("`", "") if named else "\r" * lines[at].endswith("\r")  # What someone wrote behind it stays, as words.
        lines[at:at + bool(own)] = [f"{named[1] if named else 'Boundary: '}{boundary}{said}"]
    return "\n".join(lines)


def wording(own: str, sentence: str | None, brief: str) -> str | None:
    """What is wrong with how the file `brief` words a behavior, or None."""
    if not sentence:
        return f"{own} has no sentence in {brief}: say there what the product does."
    said = QUOTED.sub(" it ", re.sub(rf"^\W*{own}[^\w`\"“]*", "", sentence))
    if word := GUESS.search(said):
        return f"{own} guesses ({word[0]}): read the code or run it, then say what happens, or list it as odd."
    if word := WISH.search(said):
        return f"{own} says what is wanted ({word[0]}), not what happens today."
    if word := VAGUE.search(said):
        return f"{own} says {word[0]!r}: say what happens instead."
    return None if len(said.split()) > 3 else f"{own} says too little: who does what, and what happens then?"


def hashed(sentence: str) -> str:
    return hashlib.sha256(" ".join(sentence.split()).encode()).hexdigest()[:16]


def _holds(value: Any, shape: Any) -> bool:
    """Whether a value has this shape: a type, `[shape]` for a list, `{str: shape}` for any names, or the fields it has to have."""
    if isinstance(shape, type):
        return isinstance(value, shape)
    if isinstance(shape, list):
        return isinstance(value, list) and all(_holds(one, shape[0]) for one in value)
    if str in shape:
        return isinstance(value, dict) and all(_holds(one, shape[str]) for one in value.values())
    return isinstance(value, dict) and all(name in value and _holds(value[name], one) for name, one in shape.items())


def load(folder: Path) -> dict[str, Any]:
    """What was saved of an area; a record that a later release wrote, or that a merge or an editor damaged, is refused."""
    if not (path := folder / RECORD).exists():
        return {"version": VERSION, "target": "", "ways": [], "requirements": {}}
    saved = _storage.load_json(path)
    if not _holds(saved, SHAPE) or saved["version"] != VERSION or not _holds(saved.get("odd", {}), ODD_ROWS) or not all(_holds(held[part], shape) for held in saved["requirements"].values() for part, shape in PARTS.items() if part in held):
        raise ValueError(f"{path} is no record this release of {_policy.PRODUCT} can read: restore it from Git, or delete it and record the area again.")
    return saved


def save(folder: Path, target: Path, saved: dict[str, Any]) -> None:
    saved["target"] = Path(os.path.relpath(target, folder)).as_posix()
    _storage.write_bytes(folder / RECORD, (json.dumps(saved, indent=2, sort_keys=True) + "\n").encode(), new_mode=0o644)  # It belongs in Git.


def target_of(folder: Path, saved: dict[str, Any]) -> Path:
    """Where an area's code is: its record says or, before there is one, the repository around it."""
    if saved["target"]:
        return _storage.real_path(folder / saved["target"])
    return next((parent for parent in folder.resolve().parents if (parent / ".git").exists()), folder.parent)


def placed(files: _places.Files, cited: list[str], saved: dict[str, Any] | None = None) -> dict[str, Any]:
    """Where the code of these citations stands now. Refused where one was `saved` for code that is still there, though its
    name finds other code now: only its reader knows which is meant."""
    found = {one: _places.saved(files, one) for one in cited}
    known = {held["sha"] for held in found.values()}
    for one, held in (saved or {}).items():
        if one in found and held["sha"] not in known and (seen := _places.compare(files, one, held)).state == "taken":
            raise ValueError(f"{seen.why}. Cite that.")
    return found


def bound(files: _places.Files, behavior: Behavior, sentence: str, commit: str | None, saved: dict[str, Any] | None) -> dict[str, Any]:
    """What to save of a requirement: its sentence and code as they are now, and its proof while neither has changed."""
    kept = saved or {"sentence": "", "code": {}}
    code = placed(files, behavior.code, kept["code"])
    same = kept["sentence"] == hashed(sentence) and {one["sha"] for one in kept["code"].values()} == {one["sha"] for one in code.values()}
    return {"sentence": hashed(sentence), "code": code, "commit": kept["commit"] if same else commit, **{field: kept[field] for field in ("proof", "failed") if same and field in kept},
            **({"leads": kept["leads"]} if "leads" in kept else {})}


def misplaced(files: _places.Files, behavior: Behavior) -> str | None:
    """What keeps a break that an entry names from being tried, or None."""
    held = {}
    for cited in behavior.code if behavior.breaks else ():
        with contextlib.suppress(ValueError):  # The check says what is wrong with it.
            place = _places.find(files, cited)
            held[cited] = "\n".join(files.written(place.file).split("\n")[place.first - 1:place.last])
    for old, _ in behavior.breaks:
        if not any(old in text for text in held.values()):
            return f"its break {span(old)} stands nowhere in the code that it cites. Quote that as it is now."
        if several := next((cited for cited, text in held.items() if text.count(old) > 1), None):
            return f"its break {span(old)} stands more than once in {several}. Quote more of the line."
    return None


def met(files: _places.Files, behavior: Behavior) -> dict[str, Any]:
    """The code and the tests that a requirement cites, as they are now: what a run of its tests holds for."""
    found = {}
    for cited in [*behavior.code, *behavior.proof]:
        with contextlib.suppress(ValueError):
            found[cited] = _places.saved(files, cited)
    return found


def _holds_still(files: _places.Files, behavior: Behavior, run: dict[str, Any]) -> bool:
    """Whether what a run of its tests met is what a requirement cites, and still as it was."""
    return run.keys() == {*behavior.code, *behavior.proof} and all(_places.compare(files, cited, held).state in ("same", "moved") for cited, held in run.items())


class _Seen(NamedTuple):
    """What became of citations since they were saved."""
    changed: list[str]  # Code that says something else now, in words,
    dropped: list[str]  # and such code that is no longer cited.
    lost: list[str]  # Their citations, as they were saved.
    edited: bool  # Whether the entry cites other code than was saved, all of it as it was.
    moved: list[str]  # Citations whose code only stands on other lines.


def _compared(files: _places.Files, cited: list[str], saved: dict[str, Any], since: str) -> _Seen:
    known, now = {held["sha"] for held in saved.values()}, set()
    changed, altered, moved, lost, taken = [], [], [], {}, {}
    edited = False
    for one in dict.fromkeys([*cited, *saved]):
        if one not in saved:
            try:
                now.add(sha := _places.find(files, one).sha)
            except ValueError:
                sha = None  # The check says what is wrong with it.
            edited |= sha not in known
            continue
        seen = _places.compare(files, one, saved[one])
        if one not in cited:
            lost[one] = seen.state in ("changed", "gone")
            continue
        if seen.state == "taken":
            taken[one] = seen
            continue
        if seen.place:
            now.add(seen.place.sha)
        if seen.state == "moved":
            moved.append(f"{one} is {seen.why}")
        elif seen.state != "same":
            gone = f"{seen.why.partition('. Near it')[0].rstrip('.')} any more"
            changed.append(gone if seen.state == "gone" else seen.why.rstrip(".") or f"{one} changed{since}")
            altered.append(one)
    for one, seen in taken.items():
        if seen.place.sha in now:
            edited = True  # Its entry cites what was saved by a closer name, and the other code as well.
        else:
            changed.append(f"{seen.why}. Cite that")
            altered.append(one)
    lost = {one: differs for one, differs in lost.items() if saved[one]["sha"] not in now}  # The others stand under another citation.
    dropped = [one for one, differs in lost.items() if differs]
    return _Seen(changed, [f"{one} is no longer cited, and its code changed{since}" for one in dropped], [*altered, *dropped], edited or bool(lost), moved)


def span(text: str) -> str:
    """This code between backticks, more of them than stand in it."""
    fence = "`" * (max(map(len, re.findall("`+", text)), default=0) + 1)
    space = " " if text[:1] == "`" or text[-1:] == "`" else ""
    return f"{fence}{space}{text}{space}{fence}"


def told(files: _places.Files, behavior: Behavior, saved: dict[str, Any], mistakes: Iterable[dict[str, Any]]) -> list[str]:
    """Each of these mistakes: the line where it stands now, before and after it."""
    now: dict[Any, _places.Place] = {}
    for cited in behavior.code:
        if place := _places.compare(files, cited, saved[cited]).place if cited in saved else _places.find(files, cited):
            now |= {place.sha: place, (cited, place.sha): place}
    lines = []
    for one in mistakes:
        where = one["cited"]
        if place := now.get((where, one["sha"])) or now.get(one["sha"]):  # Its entry may cite the same code by another name now.
            held = _places.rows(files, place)
            where = f"{place.file}:{held[min(one['at'], len(held) - 1)]}"
        lines.append(f"{where} {span(one['code'])} -> {span(one['made']) if one['made'] else 'nothing'}")
    return lines


def who(by: list[str] | None, cut: list[int] | None = None) -> str:
    """Which tests failed where a requirement's own ones did not. `cut` holds how many ran and how many there are where the
    run ended with those."""
    if by is None:
        return "no test that ran fails"
    if not by:
        return "a test fails that the output doesn't name"
    by = [name for name in by if not any(other.startswith(f"{name}/") for other in by)]  # Go names the suite around it as well.
    several = len(by) > 1
    named = f"{', '.join(f'“{name}”' for name in by[:3])}{' and others' if by[3:] else ''} {'fail' if several else 'fails'}"
    if cut:
        return f"{named} and the run ends there, after {cut[0]} of {cut[1]} tests: a cited one may not have had its turn"
    return f"only {named}, and the proof does not cite {'them' if several else 'it'}"


def outcome(files: _places.Files, behavior: Behavior, saved: dict[str, Any], proof: dict[str, Any]) -> tuple[str, list[str]]:
    """What a requirement's tests showed, and what stands between that and `verified`: no gap that its entry accepts."""
    gaps = [one for one in proof["unnoticed"] if (one["code"], one["made"]) not in behavior.gaps]
    why = [*proof["why"], *(f"{line}: {who(one.get('by'), one.get('cut'))}" for line, one in zip(told(files, behavior, saved, gaps), gaps))]
    if not proof["noticed"]:
        return "unproven", why or ["its tests noticed no mistake, and accepted gaps prove nothing"]
    return "partly-proven" if why else "verified", why


def _code(files: _places.Files, cited: list[str], saved: dict[str, Any], reworded: Sequence[str] = ()) -> tuple[State | None, list[str]]:
    """How the code of an entry stands, None where all of it is as it was saved, and the citations that only stand on other lines now."""
    code = _compared(files, cited, saved["code"], "")
    if changed := [*reworded, *code.changed, *code.dropped]:
        return State("stale", changed, code.lost), code.moved
    return State("pending", ["its entry cites other code now"]) if code.edited else None, code.moved


def state(files: _places.Files, behavior: Behavior, sentence: str | None, saved: dict[str, Any] | None) -> tuple[State, list[str]]:
    """How one requirement stands, and its citations that only stand on other lines now."""
    if not saved:
        return NEW, []
    code, moved = _code(files, behavior.code, saved, ["its sentence changed"] if hashed(sentence or "") != saved["sentence"] else [])
    proof = saved.get("proof")
    tests = _compared(files, behavior.proof, proof["tests"], " since they last met broken code") if proof else None
    moved += tests.moved if tests else []
    if (failed := saved.get("failed")) and _holds_still(files, behavior, failed["met"]):
        return State("failing", [failed["why"]], rerun=True), moved
    if code:
        return code, moved
    if not behavior.proof:
        return State("unproven", [behavior.reason]), moved
    if not proof or not tests:
        return State("unproven", ["its tests have not met broken code yet"], rerun=True), moved
    if tests.changed:
        return State("stale", tests.changed, tests.lost, True), moved
    if tests.edited:
        return State("unproven", ["it names other tests now, which have not met broken code yet"], rerun=True), moved
    if proof["breaks"] != [list(one) for one in behavior.breaks]:
        return State("unproven", ["its Break lines changed since its tests last met broken code"], rerun=True), moved
    return State(*outcome(files, behavior, saved["code"], proof)), moved


def states(area: Area, saved: dict[str, Any], files: _places.Files, said: dict[str, str]) -> dict[str, tuple[State, list[str]]]:
    return {own: state(files, behavior, said.get(own), saved["requirements"].get(own)) for own, behavior in area.behaviors.items()}


def odd_states(area: Area, saved: dict[str, Any], files: _places.Files) -> dict[str, tuple[State | None, list[str]]]:
    """How the code of each odd row stands that waits for its ruling. What became of the others stands in a requirement."""
    rows = saved.get("odd", {})
    return {odd.id: _code(files, odd.code, rows[odd.id]) if odd.id in rows else (NEW, []) for odd in area.odd if odd.ruling == "open"}
