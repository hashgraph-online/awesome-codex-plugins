"""Put what changed on many screens and widths into one short answer: what is wrong now, then what nobody meant, and each change once."""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass, field
from itertools import takewhile
import re
from types import MappingProxyType
from typing import Any, NamedTuple

from ..core import wording
from . import compare_words as _words
from .compare_screen import Screen, Told
from .site_pages import shown

NTH = re.compile(r":nth-of-type\(\d+\)")
BY_KIND = {"there", "picture", "place", "stays"}  # Facts that say nothing of the element, so only elements of a kind are told together.
MOST, FOLLOWED = 14, 5  # Lines for what changed, and for what merely followed.
UNSEEN = "Not compared: what else opens on a click or a hover, and how things move."
CLOSED = ("absent", "led")  # States of a screen that is in neither version.


class Look(NamedTuple):
    """One comparison that was made."""
    screen: str
    width: int
    dark: bool
    got: Screen
    files: list[str] | None  # The changed files it loads, where that is known.
    own: str | None  # The file of the page itself.
    meant: bool  # Whether all of this screen was meant to change.

    @property
    def at(self) -> str:
        return f"{self.width} px{' in the dark' if self.dark else ''}"


def listed(names: Iterable[str], most: int = 8) -> str:
    """Names in a sentence."""
    names = list(names)
    if len(names) > most:
        names[most - 1:] = [f"{len(names) - most + 1} more"]
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}" if names else ""


def _places(places: Iterable[str]) -> str:
    """Widths in a sentence, those in the dark last."""
    light, dark = [], []
    for place in sorted(dict.fromkeys(places), key=lambda place: int(place.split()[0])):
        (dark if place.endswith("dark") else light).append(place.split()[0])
    return " and ".join([*([f"at {listed(light)} px"] if light else []), *([f"in the dark at {listed(dark)} px"] if dark else [])])


def _between(sizes: Iterable[float]) -> str:
    """A number, or the smallest and the largest of several."""
    rounded = [round(abs(size)) for size in sizes]
    return f"{min(rounded):,}" if min(rounded) == max(rounded) else f"{min(rounded):,} to {max(rounded):,}"


def _by(sizes: list[float], more: str, less: str) -> str:
    """How much larger or smaller, or how far one way and the other, in one phrase: `up to` so much where some of them did neither."""
    parts = ((more, [size for size in sizes if size >= 0.5]), (less, [size for size in sizes if size <= -0.5]))
    still = any(abs(size) < 0.5 for size in sizes)
    return " or ".join(f"up to {_between([max(some, key=abs)])} px {word}" if still else f"{_between(some)} px {word}" for word, some in parts if some)


def _ways(shifts: Iterable[tuple[float, float]]) -> str:
    """How far several elements moved, down and across."""
    across, down = zip(*shifts)
    return ", ".join(filter(None, (_by([*down], "down", "up"), _by([*across], "to the right", "to the left")))) or "by less than a pixel"


def _at(looks: Iterable[Look], among: dict[str, list[str]]) -> dict[str, list[str]]:
    """The screens on which something was found, by the widths at which it was: none where it was at every one the screen was looked at."""
    found, at = defaultdict(list), defaultdict(list)
    for look in looks:
        found[look.screen].append(look.at)
    for screen, places in found.items():
        at["" if {*places} == {*among[screen]} else _places(places)].append(screen)
    return at


def _where(at: dict[str, list[str]]) -> str:
    """The widths at which something was found, on which screens where that differs."""
    return next(iter(at)) if len(at) == 1 else ", ".join(f"{places or 'at every width'} on {listed(screens, 5)}" for places, screens in at.items())


@dataclass
class Group:
    """One change, on every element, screen and width that has it."""
    kind: str
    meant: bool
    tag: str
    facts: list[str]
    found: list[tuple[Look, Told]] = field(default_factory=list)

    @property
    def screens(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(look.screen for look, _ in self.found))

    @property
    def names(self) -> list[str]:
        return list(dict.fromkeys(told.name for _, told in self.found))

    @property
    def alike(self) -> bool:
        """Whether it is one element that says the same on every screen. At another width it may say less."""
        first = dict.fromkeys(self.screens, "") | {look.screen: told.says for look, told in reversed(self.found) if told.says}
        return len(self.names) == 1 and len({*first.values()}) == 1

    @property
    def element(self) -> tuple[str, str]:
        """The element, or what all of them have in common, and the words by which a person knows it."""
        says = [f"“{word}”" for word in dict.fromkeys(told.says for _, told in self.found if told.says)]
        if self.alike:
            return self.names[0], says[0] if says else ""
        count, paths = Counter((look.screen, look.at) for look, _ in self.found).values(), [NTH.sub("", name).split(" > ")[::-1] for name in self.names]
        # The rows of one list, and the like, have the end of their path in common.
        kind = self.names[0] if len(self.names) == 1 else " > ".join(reversed([steps[0] for steps in takewhile(lambda steps: len({*steps}) == 1, zip(*paths))]))
        if not kind:
            shared, tags = [name for name in self.found[0][1].classes.split() if all(name in told.classes.split() for _, told in self.found)], sorted({told.tag for _, told in self.found})
            # With more classes than that, they are the utilities of a framework, and name nothing.
            kind = (tags[0] if len(tags) == 1 else "") + (f".{shared[0]}" if shared and len(shared) < 4 else "") or (listed(tags) if len(tags) < 4 else "elements")
            says = says or [name for name in self.names[:2] if name not in tags]
        return f"{f'{_between(count)} × ' if max(count) > 1 else ''}{kind}", f"such as {listed(says[:3])}" if says else ""

    @property
    def subject(self) -> str:
        element, words = self.element
        return f"{element} ({words})" if words and not self.alike else f"{element} {words}".rstrip()

    @property
    def what(self) -> list[str]:
        """Its facts, by how much the elements grew or moved with them, and whether nobody sees that before a menu is opened, say."""
        return [*self._what, *(["out of sight"] if all(told.hidden for _, told in self.found) else [])]

    @property
    def _what(self) -> list[str]:
        sizes = [told.size or (0, 0, 0, 0) for _, told in self.found if told.tag not in ("html", "body") or not told.facts]
        grew = any(map(any, sizes))
        if grew and len({(told.name, told.size) for _, told in self.found}) == 1:
            return [*self.facts, _words.size(sizes[0])]
        grown = [_by([wide - w for w, _, wide, _ in sizes], "wider", "narrower"), _by([tall - h for _, h, _, tall in sizes], "taller", "shorter")]
        shifts = {told.shift for _, told in self.found} if self.kind == "own" and not grew else set()
        moved = [_words.moved(*next(iter(shifts)))] if len(shifts) == 1 and max(map(abs, *shifts)) >= 1 else [f"moved {_ways(shifts)}"] if shifts and not self.facts else []
        return [*self.facts, *filter(None, [", ".join(filter(None, grown))]), *moved]


def grouped(looks: list[Look], kind: str) -> list[Group]:
    """The same change on several elements, screens and widths, as one."""
    found: dict[tuple, Group] = {}
    for look in looks:
        for told in look.got.changes:
            if told.kind == kind:
                facts, alike = _words.facts(told.facts, told.tag), (told.tag, told.classes, bool(told.size)) if not told.facts or any(fact.name in BY_KIND for fact in told.facts) else ()
                group = found.setdefault((look.meant or told.meant, alike, *facts), Group(kind, look.meant or told.meant, told.tag, facts))
                group.found.append((look, told))
    return sorted(found.values(), key=lambda group: -len(group.found))


def _varied(groups: list[Group]) -> list[list[Group]]:
    """Bring together what differs only by the width: a headline that grows with the screen has another size on each."""
    found: dict[tuple, list[Group]] = {}
    for index, group in enumerate(groups):
        names = tuple(fact.name for fact in group.found[0][1].facts)
        same = found.setdefault((group.kind, group.meant, frozenset(group.names), names, group.screens) if names else index, [])
        same.append(group)
    return list(found.values())


def _line(groups: list[Group], among: dict[str, list[str]]) -> dict[str, Any]:
    """One change as the answer gives it."""
    ways = [(_where(_at((look for look, _ in group.found), among)), ", ".join(group.what)) for group in groups]
    found = [pair for group in groups for pair in group.found]
    return {"kind": groups[0].kind, "meant": groups[0].meant, "screens": list(groups[0].screens), "element": groups[0].subject, "selectors": list(dict.fromkeys(told.name for _, told in found))[:20],
            "says": "; ".join(f"{what}{f' {where}' if where else ''}" for where, what in ways)}


def followed(looks: list[Look]) -> list[str]:
    """What only went along: elements that others made larger or smaller, that moved, and pages that grew."""
    among = _among(looks)
    groups, went = [], defaultdict(list)
    for group in grouped(looks, "then"):
        name = next((fact.name for fact in group.found[0][1].facts), "")
        went[name].append(group) if name in ("picture", "scroll") else groups.append(group)
    groups.sort(key=lambda group: not any(fact.name == "stays" for fact in group.found[0][1].facts))  # A header that no longer stays in sight is worth the first look.

    def on(found: Iterable[Look]) -> str:
        """At which widths and on which screens, where that isn't clear."""
        at = _at(found, among)
        where = _where(at)
        return f"{f' {where}' if where else ''}{_on(*at.values(), among) if len(at) == 1 else ''}"

    said = [f"{group.subject}: {', '.join(group.what)}{on(look for look, _ in group.found)}" for group in groups]
    if len(said) > FOLLOWED:
        rest = {(look.screen, told.name) for group in groups[FOLLOWED - 1:] for look, told in group.found}
        said[FOLLOWED - 1:] = [f"Different with it as well: {wording.plural(len(rest), 'more element')}"]
    for name, start in (("scroll", "What scrolling drives is at another point of its run"), ("picture", "Drawn differently with it")):
        if went[name]:
            said.append(f"{start}: {listed(dict.fromkeys(name for group in went[name] for name in group.names), 4)}{on(look for group in went[name] for look, _ in group.found)}")
    moved = [(look, told.shift) for look in looks for told in look.got.changes if told.kind == "moved"]
    if moved:
        said.append(f"Other elements moved {_ways(shift for _, shift in moved)}{on(look for look, _ in moved)}")
    grown = [look for look in looks if look.got.changes and abs(look.got.taller) >= 1]
    if grown:
        said.append(f"The page is {_by([look.got.taller for look in grown], 'taller', 'shorter')}{on(grown)}")
    return said


def _among(looks: list[Look]) -> dict[str, list[str]]:
    """Each screen, with the widths at which it was looked at."""
    among: dict[str, list[str]] = {}
    for look in looks:
        among.setdefault(look.screen, []).append(look.at)
    return among


def narrowed(looks: list[Look]) -> tuple[list[Look], list[str]]:
    """The looks without those at a width that has nothing of a screen which another width opens, such as a menu that only a phone has a button for, and what to say of these."""
    there = {look.screen for look in looks if look.got.state not in CLOSED}
    kept, closed = [], defaultdict(list)
    for look in looks:
        if look.got.state in CLOSED and look.screen in there:
            closed[look.screen, look.got.leads].append(look.at)
        else:
            kept.append(look)
    alike = defaultdict(list)
    for (screen, leads), at in closed.items():
        alike[_places(at), leads].append(screen)
    return kept, [f"Neither version has {listed(screens, 6)} {at}{f', which leads to {shown(leads)} there' if leads else ''}." for (at, leads), screens in alike.items()]


def _on(screens: Iterable[str], among: dict[str, list[str]]) -> str:
    """On which screens, where that isn't clear from there being one."""
    screens = list(screens)
    return "" if len(among) == 1 else f", on {listed(screens, 5)}" if len(screens) < len(among) else ", on every screen"


def answer(looks: list[Look], named: str, *, meant: Collection[str] = (), unfit: Collection[str] = (), asked: Collection[str] = (), behind: Mapping[str, str] = MappingProxyType({}), notes: list[str]) -> dict[str, Any]:
    """The whole answer. Where somebody said what was `meant` to change, anything else fails it, as what is wrong now always does, and a screen that nobody could look at:
    one that was `asked` for, or that something kept from being compared. So does what changed `behind` the pages and could not be compared, with the reason.
    The `unfit` are those of `meant` that fit nothing here."""
    among, gate = _among(looks), bool(meant)
    wrong: dict[tuple[str, str], list[Look]] = {}
    for look in looks:
        for said in [*look.got.trouble, *([look.got.why] if look.got.state == "lost" and not look.meant else [])]:
            wrong.setdefault((look.screen, said), []).append(look)
    states = {state: [screen for screen in among if any(look.screen == screen and look.got.state == state for look in looks)] for state in ("changed", "new", "lost", "absent", "led", "unread")}
    changes = [_line(groups, among) for groups in _varied(grouped(looks, "own"))]
    own = {look.screen for look in looks if look.files is not None and look.own in look.files}
    through = {look.screen: [file for file in look.files if file != look.own] for look in looks if look.files and look.screen in states["changed"] and look.screen not in own}
    # First what was not meant, or what changed on screens whose own page nobody touched, then what most screens share.
    changes.sort(key=lambda change: (change["meant"], -sum(screen in through for screen in change["screens"]) * bool(own), -len(change["screens"])))
    stray = [*dict.fromkeys(screen for change in changes if gate and not change["meant"] for screen in change["screens"]),
             *(screen for screen in states["new"] if gate and not any(look.meant for look in looks if look.screen == screen))]
    blocked = dict(behind) | {look.screen: look.got.why for look in looks if look.got.state == "unread" or look.got.state == "absent" and look.screen in asked}
    same = [screen for screen in among if not any(screen in found for found in states.values())]
    quiet = [look.files for look in looks if look.screen in same]
    return {
        "success": not (wrong or stray or blocked), "compared_with": named, "gate": gate, "meant": [*meant], "unfit": [*unfit], "stray": stray, "blocked": blocked,
        "looked_at": {screen: {"at": places, "opened_before": any(look.got.looked for look in looks if look.screen == screen)} for screen, places in among.items()}, **states,
        "same": same, "leads": {look.screen: shown(look.got.leads) for look in looks if look.got.leads}, "loaded": None if None in quiet else sorted({file for files in quiet for file in files}),
        "wrong": [{"screen": screen, "says": said, "at": _where(_at(found, among))} for (screen, said), found in wrong.items()],
        "changes": changes, "followed": followed(looks), "own": sorted(own), "through": through,
        "unsteady": {screen: names for screen in among if (names := list(dict.fromkeys(name for look in looks if look.screen == screen for name in look.got.unsteady)))},
        "once": {look.screen: look.got.once for look in looks if look.got.once},
        "unseen": {screen: count for screen in among if (count := max(look.got.unseen for look in looks if look.screen == screen))}, "notes": notes}


def _are(names: list[str], what: str) -> str:
    """`a is new`, or `a and b are new`."""
    return f"{listed(names)} {'is' if len(names) == 1 else 'are'} {what}" if names else ""


def headline(data: dict[str, Any], name: Callable[[str], str] = str) -> tuple[str, list[str]]:
    """What came out of it in one line, and what to know first. `name` writes the name of a screen or a file."""
    changed, every = data["changed"], len(_compared(data))
    broken, more = list(dict.fromkeys(row["screen"] for row in data["wrong"])), []
    lost = [name(screen) for screen in broken if screen in data["lost"]]
    wrong = " and ".join(filter(None, (
        f"{listed(lost)} no longer open{'s' if len(lost) == 1 else ''}" if lost else "", _are([name(screen) for screen in broken if screen not in data["lost"]], "wrong now"),
        f"{listed(map(name, data['blocked']))} could not be compared" if data["blocked"] else "")))
    if data["unfit"]:
        more.append(f"Meant, but no screen and no element here fits: {listed(map(name, data['unfit']))}.")
    files = sorted({file for screen in (data["stray"] if data["gate"] else data["through"]) for file in data["through"].get(screen, [])})
    if not (changed or data["new"] or data["lost"]):
        # An answer is about what was looked at, and the files say when there may be more.
        title = f"Nothing {'changed' if data['loaded'] == [] else 'in sight changed'}{'' if every == 1 else f' on {every} screens'}"
        if data["loaded"] != []:
            more += [*([f"{listed(map(name, data['loaded']), 4)} changed all the same."] if data["loaded"] else []), UNSEEN]
    elif data["stray"]:
        moved, new = [name(screen) for screen in data["stray"] if screen in changed], [name(screen) for screen in data["stray"] if screen not in changed]
        title = " and ".join(filter(None, (f"{listed(moved)} changed in ways that were not meant{f', through {listed(map(name, files), 4)}' if files else ''}" if moved else "", _are(new, "new, which was not meant"))))
    elif data["gate"]:
        title = "Only what was meant changed" if changed else "Nothing else changed"
    else:
        title = f"{listed(map(name, changed)) if every == 1 else f'{len(changed)} of {every} screens'} changed" if changed else "No screen that was there before changed"
        if files:
            also = listed(map(name, data["through"]), 6)
            more.append(f"Outside the pages that were edited: {also} changed too, through {listed(map(name, files), 4)}." if data["own"]
                        else f"No page itself was edited: this comes through {listed(map(name, files), 4)}{f', which {also} load' if every > 1 else ''}.")
    if wrong:
        title += f"{', and' if data['stray'] or changed and not data['gate'] else ', but'} {wrong}"
    return title, more


def _compared(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """The screens that were looked at in either version."""
    return {screen: one for screen, one in data["looked_at"].items() if not any(screen in data[state] for state in (*CLOSED, "unread"))}


def _leading(data: dict[str, Any], screens: Iterable[str]) -> str:
    """Which of these screens lead to another page, and to which."""
    leads = defaultdict(list)
    for screen in screens:
        if screen in data["leads"]:
            leads[data["leads"][screen]].append(screen)
    return listed((f"{listed(names, 6)} lead{'s' if len(names) == 1 else ''} to {there}" for there, names in leads.items()), 6)


def rest(data: dict[str, Any]) -> list[str]:
    """What did not change, what could not be compared, and what the answer rests on."""
    said, looked = [], _compared(data)
    if data["gate"]:
        said.append(f"Meant to change: {listed(data['meant'], 12)}.")
    if data["same"] and (data["changed"] or data["new"] or data["lost"]):
        said.append(f"Not changed: {listed(data['same'], 12)}.")
    if missing := [screen for screen in data["absent"] if screen not in data["blocked"]]:
        said.append(f"Opens in neither version: {listed(missing, 12)}.")
    if elsewhere := _leading(data, data["led"]):
        said.append(f"Not compared: {elsewhere}.")
    if hidden := {screen: count for screen, count in data["unseen"].items() if screen in data["same"]}:
        said.append(f"Styles changed that no picture shows: {listed(f'{count} on {screen}' for screen, count in hidden.items())}.")
    for screen, names in data["unsteady"].items():
        said.append(f"Different on each visit, so not compared{f', on {screen}' if len(looked) > 1 else ''}: {listed(names, 5)}.")
    said += [f"Looked at once only{f', on {screen}' if len(looked) > 1 else ''}, so some of it may be different on each visit: on the second it could not {why}." for screen, why in data["once"].items()]
    if looked:
        said.append(f"Looked at {listed(looked, 12)} {_places(place for one in looked.values() for place in one['at'])}.")
    if elsewhere := _leading(data, looked):
        said.append(f"{elsewhere}.")
    if unopened := [screen for screen, one in looked.items() if not one["opened_before"]]:
        said.append(f"No file that changed is loaded by {'any of them' if len(unopened) == len(looked) > 1 else listed(unopened, 6)}.")
    return [*said, *data["notes"]]


def lines(data: dict[str, Any]) -> list[str]:
    """The answer as text, the most pressing first."""
    (title, more), every = headline(data), len(data["looked_at"])
    said = [f"{title}{'. Compared' if data['blocked'] else ', compared'} with {data['compared_with']}.", *more]
    if data["wrong"]:
        said += ["", "Wrong now, and not before:", *(f"- {row['screen']} {row['says']}{' ' + row['at'] if row['at'] else ''}" for row in data["wrong"])]
    if data["blocked"]:
        said += ["", "Not compared:", *(f"- {screen} {why}" for screen, why in data["blocked"].items())]
    title, left = None, MOST
    for change in data["changes"]:
        on = f"On {listed(change['screens'], 6)}" if 1 < every != len(change["screens"]) else "On every screen" if every > 1 else ""
        now = ("Not meant" if not change["meant"] else "Meant") + (f", {on[0].lower()}{on[1:]}" if on else "") if data["gate"] else on
        if left and now != title:
            said += ["", f"{now}:"] if now else [""]
            title = now
        if left:
            left -= 1
            said.append(f"- {change['element']}: {change['says']}")
    if beyond := len(data["changes"]) - MOST + left:
        said.append(f"- and {wording.plural(beyond, 'more change')}")
    if data["followed"]:
        said += ["", "As a result:", *(f"- {line}" for line in data["followed"])]
    new = [f"New: {listed(data['new'], 12)}."] if data["new"] else []
    return [*said, "", *new, *rest(data), *(["", *data["files"]] if data.get("files") else [])]
