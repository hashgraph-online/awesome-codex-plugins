"""Find the few decisions about structure that a codebase keeps to, and hold it to those the user confirms.

There are three: a package that one place alone uses, a folder that uses nothing from those that use it, and folders
side by side that use nothing from each other. Each is one fixed sentence, so that a confirmed one can be read back from
its rule and checked again."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Iterator
from pathlib import Path, PurePosixPath
import re
from typing import Any, NamedTuple

from ..core import output as _output
from ..core import policy as _policy
from ..core import storage as _storage
from ..core import wording as _wording
from ..project import rule_globs as _rule_globs
from ..project import rule_sources as _rule_sources
from ..testing.line_mutants import SCRIPTS
from . import adopted as _adopted
from .code_uses import ENVIRONMENT, JVM, READERS, Use, Uses
from .way import ASIDE, Project

SHOWN = 6  # Lines of each title.
FEW = 3  # Files that have to use a place before that says anything.
KINDS = {"kept": "Used in one place only", "lowest": "Used in one direction only", "below": "Used in one direction only", "apart": "Kept apart"}
PREFIX = "ARCH-"
EXCEPTION = "..., apart from `src/a.ts`, `src/b/**`."
TOOLS = re.compile(r"(?:^|/)(?:[\w.-]+\.config\.[cm]?[jt]s|(?:gulp|Grunt)file(?:\.babel)?\.[cm]?[jt]s|webpack[\w.-]*\.js|setup\.py|noxfile\.py|build\.rs)$|(?:^|/)(?:cypress|playwright|e2e|\.[\w-]+)/")
# What projects tend to put behind one door on purpose: money, stored data, sign-in, and calls to the outside.
DOOR = re.compile(
    r"stripe|braintree|paypal|adyen|mollie|razorpay|sql|gorm|prisma|knex|typeorm|drizzle|sequelize|mongo|redis|psycopg|^pg$|lowdb|dynamo|elastic|opensearch|algolia|haystack|supabase|fire(?:base|store)|hibernate|^diesel$|"
    r"bcrypt|argon2|passport|jsonwebtoken|^jose$|jwt|oidc|oauth|auth0|okta|crypto|axios|^ky$|^got$|undici|node-fetch|^requests$|httpx|aiohttp|reqwest|guzzle|retrofit|okhttp|faraday|"
    r"aws|boto|azure|google-cloud|openai|anthropic|nodemailer|sendgrid|resend|mailgun|postmark|smtp|twilio|subprocess|child_process|os/exec|std::process|sentry|websocket|socket\.io|kafka|amqp|celery|bull", re.IGNORECASE)


class Rule(NamedTuple):
    """One decision about structure. Its places are files, or folders such as `src/db/**`."""
    kind: str
    place: str  # What alone may use the package, what uses nothing from the others, or the folder whose folders are kept apart.
    others: tuple[str, ...] = ()  # The package; the places not to use; for `lowest` the folder it is about, or none for the whole project.
    aside: tuple[str, ...] = ()  # A use with either end here is let through.


MODULES = SCRIPTS | {".rs", ".rb", ".php"}  # Here `db.rs` beside the folder `db` is that module's own file, and counts as part of the folder.


class Finding(NamedTuple):
    id: str
    rule: Rule
    support: str
    rank: tuple[bool, int]  # Whether it is worth a line at once, and how many files stand behind it.


def _spans(names: Iterable[str]) -> str:
    return ", ".join(f"`{name}`" for name in names)


def say(rule: Rule) -> str:
    """The sentence for a decision, which `heard` reads back."""
    place, others = f"`{rule.place}`", _spans(rule.others)
    said = {"kept": f"Only {place} " + ("reads environment variables" if rule.others == (ENVIRONMENT,) else f"uses {others}"),
            "lowest": f"{place} uses nothing from the rest of {others or 'the project'}",
            "below": f"{place} uses nothing from {others}",
            "apart": f"The folders in {place} use nothing from each other"}[rule.kind]
    return said + (f", apart from {_spans(rule.aside)}" if rule.aside else "") + "."


_ONE, _MANY = r"`[^`]+`", r"`[^`]+`(?:(?:, | and |, and | or |, or )`[^`]+`)*"
# What may go against a decision, in the words of a person too, and the reason if they give one.
_ASIDE = rf"(?:,? \(?(?:apart from|except(?: for| in)?|other than|excluding|besides|but for|but not) (?P<aside>{_MANY})[^`\n]*?)?"
SENTENCE = re.compile(rf"(?:Only (?P<kept>{_ONE}) (?:uses (?P<package>{_ONE})|reads environment variables)|(?P<lowest>{_ONE}) uses nothing from the rest of (?:the project|(?P<whole>{_ONE}))"
                      rf"|(?P<below>{_ONE}) uses nothing from (?P<others>{_MANY})|The folders in (?P<apart>{_ONE}) use nothing from each other){_ASIDE}\.(?=\s|$)")


def heard(text: str) -> Rule | None:
    """The decision that a rule states, or None where it is worded in another way."""
    if not (match := SENTENCE.match(text)):
        return None
    kind = next(kind for kind in KINDS if match[kind])

    def names(*fields: str) -> tuple[str, ...]:
        return tuple(name for field in fields for name in re.findall(r"`([^`]+)`", match[field] or ""))

    return Rule(kind, *names(kind), names("package", "whole", "others") or ((ENVIRONMENT,) if kind == "kept" else ()), names("aside"))


def _in(place: str, name: str) -> bool:
    """Whether a file or a folder of the project belongs to a place."""
    folder = place.removesuffix("/**")
    if re.search(r"[*?]", folder):  # Worded by hand.
        return _rule_globs.glob_match(place, name)
    return name == folder or name.startswith(f"{folder}/")


def _part(folder: str, name: str) -> tuple[str, bool]:
    """The part of a folder that something in it belongs to, and whether that is a folder too."""
    part, more, _ = name[len(folder) + 1 if folder else 0:].partition("/")
    return part, bool(more) or not PurePosixPath(part).suffix


def _identity(kind: str, *names: str) -> str:
    return _adopted.rule_id(PREFIX, *names) + {"kept": "", "apart": "-apart"}.get(kind, "-below")


def _above(name: str) -> list[str]:
    """The folders that hold a file, the closest first, without the top of the project."""
    return [parent.as_posix() for parent in PurePosixPath(name).parents][:-1]


def _under(folder: str, part: str) -> str:
    return f"{folder}/{part}" if folder else part


class Structure:
    """Who uses whom in a project's own code, folder by folder."""

    def __init__(self, project: Project) -> None:
        read = Uses(project.sources.code, project.manifests, project.sources.read)
        self.files = {name for name in project.sources.code if PurePosixPath(name).suffix.lower() in READERS and not ASIDE.search(name) and not TOOLS.search(name)}
        self.uses, self.gaps = [use for use in read.found if use.file in self.files], read.gaps
        folders = {folder for name in self.files for folder in _above(name)}
        self.homes = {name: f"{home}/{PurePosixPath(name).name}" for name in self.files if PurePosixPath(name).suffix in MODULES and (home := name.rpartition(".")[0]) in folders}
        self.languages: dict[str, Counter[str]] = {}  # How many of its files each folder holds; "" is the whole project.
        for name in self.files:
            self.languages.setdefault(_language(name), Counter()).update((name, *_above(self._home(name)), ""))
        self.held = sum(self.languages.values(), Counter())
        self.users: dict[str, set[str]] = {}  # The files elsewhere that use something in a folder, or a file.
        self.pairs: dict[str, dict[tuple[str, str], set[str]]] = {}  # By folder: which of its parts use which, and in what files.
        for use in self.uses:
            if use.outside:
                continue
            user, used = self._home(use.file), self._home(use.name)
            for place in (use.name, *_above(used)):
                if not self._in(place, use.file):
                    self.users.setdefault(place, set()).add(use.file)
            folder = ""
            while (one := _part(folder, user)[0]) == (other := _part(folder, used)[0]) and one:
                folder = _under(folder, one)
            if one and other:
                self.pairs.setdefault(folder, {}).setdefault((one, other), set()).add(use.file)

    def _home(self, name: str) -> str:
        """Where a file belongs: in its module's folder, if it is the module's own file."""
        return self.homes.get(name, name)

    def _in(self, place: str, name: str) -> bool:
        return _in(place, name) or _in(place, self._home(name))

    def _against(self, rule: Rule, use: Use) -> bool:
        inside = self._in(rule.place, use.file)
        if rule.kind == "kept":
            return use.outside and use.name in rule.others and not inside
        if use.outside or not inside:
            return False
        if rule.kind == "below":
            return any(self._in(place, use.name) for place in rule.others)
        if rule.kind == "lowest":
            return not self._in(rule.place, use.name) and (not rule.others or self._in(rule.others[0], use.name))
        folder = rule.place.removesuffix("/**")
        if not use.name.startswith(f"{folder}/"):
            return False
        (one, whole), (other, more) = _part(folder, self._home(use.file)), _part(folder, self._home(use.name))
        return one != other and whole and more

    def breaks(self, rule: Rule) -> list[Use]:
        """The uses that go against a decision, the first of each file."""
        found: dict[str, Use] = {}
        for use in self.uses:
            if use.file not in found and self._against(rule, use) and not any(self._in(place, end) for place in rule.aside for end in ((use.file,) if use.outside else (use.file, use.name))):
                found[use.file] = use
        return list(found.values())

    def found(self) -> list[Finding]:
        """Every decision that the code keeps to so far that it can be meant, the best supported of each kind first."""
        titles = list(dict.fromkeys(KINDS.values()))
        return sorted([*self._kept(), *self._below(), *self._apart()], key=lambda one: (titles.index(KINDS[one.rule.kind]), not one.rank[0], -one.rank[1], one.id))

    def _kept(self) -> Iterator[Finding]:
        """Packages that nearly one place alone uses, while files elsewhere go through that place."""
        packages: dict[str, set[str]] = {}
        for use in self.uses:
            if use.outside:
                packages.setdefault(use.name, set()).add(use.file)
        for package, files in packages.items():
            languages = [self.languages[name] for name in set(map(_language, files))]
            counts = Counter(place for name in files for place in (name, *_above(self._home(name))))
            for place, count in sorted(counts.items(), key=lambda item: (-item[0].count("/"), -item[1], item[0])):
                through = self.users.get(place, set())
                if count >= 0.75 * len(files) and len(through) >= FEW and sum(held[place] for held in languages) <= sum(held[""] for held in languages) / 2:
                    yield Finding(_identity("kept", package, "in", place), Rule("kept", place if place in files else f"{place}/**", (package,)),
                                  f"{_wording.plural(count, 'file')} there; {_wording.plural(len(through), 'file')} elsewhere go through {'it' if place in files else 'them'}",
                                  (count >= FEW or package == ENVIRONMENT or bool(DOOR.search(package)), len(through)))
                    break

    def _below(self) -> Iterator[Finding]:
        """Folders that use nothing, or next to nothing, from those that use them."""
        for folder, pairs in self.pairs.items():
            for part in sorted({other for _, other in pairs}):
                if self.held[place := _under(folder, part)] < 2 or place in self.files:
                    continue
                into = {one: files for (one, other), files in pairs.items() if other == part}
                back = {other: files for (one, other), files in pairs.items() if one == part}
                users, against = set().union(*into.values()), set().union(*back.values())
                kind, others = "lowest", (f"{folder}/**",) if folder else ()
                if len(users) < FEW or len(against) > len(users) / 10:
                    clear = [one for one, files in into.items() if _under(folder, one) not in self.files and len(files) >= FEW and len(back.get(one, ())) <= len(files) / 5]
                    kind, others, users = "below", tuple(f"{_under(folder, one)}/**" for one in sorted(clear)), set().union(*(into[one] for one in clear))
                if users and (others or kind == "lowest"):
                    yield Finding(_identity(kind, place), Rule(kind, f"{place}/**", others), f"{_wording.plural(len(users), 'file')} {'of theirs' if kind == 'below' else 'elsewhere'} use{'s' if len(users) == 1 else ''} `{place}/**`", (True, len(users)))

    def _apart(self) -> Iterator[Finding]:
        """Folders side by side that use nothing from each other, apart from a few that all may use or that use all."""
        parts: dict[str, set[str]] = {}
        for place in self.held:
            if place and place not in self.files and self.held[place] > 1:
                parts.setdefault(place.rpartition("/")[0], set()).add(place.rpartition("/")[2])
        for folder, beside in parts.items():
            across = {pair for pair in self.pairs.get(folder, {}) if beside.issuperset(pair)}
            many = max(FEW, len(beside) / 3)
            shared = {part for part in beside if sum(other == part for _, other in across) >= many}
            shared |= {part for part in beside if sum(one == part and other not in shared for one, other in across) >= many}
            peers = beside - shared
            if folder and len(peers) > FEW and len(shared) <= len(peers) / 2 and sum(not shared.intersection(pair) for pair in across) <= len(peers) / 4:
                yield Finding(_identity("apart", folder), Rule("apart", f"{folder}/**", (), tuple(f"{_under(folder, part)}/**" for part in sorted(shared))), _wording.plural(len(peers), "folder"), (True, len(peers)))

    def scope(self, rule: Rule) -> list[str]:
        """The files in which a decision can be broken, as globs."""
        if rule.kind != "kept":
            return [rule.place, *sorted(name for name in self.homes if self._in(rule.place, name) and not _in(rule.place, name))]
        users = {use.file for use in self.uses if use.outside and use.name in rule.others}
        languages = {_language(name) for name in users}
        return sorted({f"**/*{PurePosixPath(name).suffix}" for name in self.files if _language(name) in languages}) or ["**"]


def _language(name: str) -> str:
    suffix = PurePosixPath(name).suffix.lower()
    return "script" if suffix in SCRIPTS else "jvm" if suffix in JVM else suffix


def _confirmed(target: Path) -> dict[str, dict[str, Any]]:
    """The rules about structure that the project has."""
    return {rule["id"]: rule for rule in _rule_sources.load(target)[0] if (rule["id"] or "").startswith(PREFIX) and rule["source"].startswith(_rule_sources.OWN_RULE_FOLDER)}


def _places(uses: list[Use]) -> list[str]:
    return [f"{use.file}:{use.line}" + ("" if use.outside else f" uses {use.name}") for use in uses]


def _gone(rule: Rule, read: Structure, project: Project) -> str | None:
    """What a decision is about that is not there any more, so that nothing could go against it."""
    folders = (rule.place, *(rule.others if rule.kind in ("lowest", "below") else ()))
    if lost := next((place for place in folders if not any(_in(place, name) for name in project.sources.code)), None):
        return f"{lost}, which is gone"
    if rule.kind == "kept" and not any(use.outside and use.name in rule.others for use in read.uses):
        return "environment variables, which nothing here reads" if rule.others == (ENVIRONMENT,) else f"{rule.others[0]}, which nothing here uses"
    return None


def broken(target: Path, project: Project) -> list[str]:
    """What goes against the confirmed decisions now, or keeps one of them from being checked."""
    findings: list[str] = []
    if not (held := _confirmed(target)):
        return findings
    read = Structure(project)
    for own, stated in held.items():
        if not (rule := heard(stated["text"])):
            findings.append(f"{own} can't be checked as {stated['source']} words it. Give its first sentence the form that adopt structure wrote, with what may go against it at the end: {EXCEPTION} "
                            f"Or take {PREFIX} off its ID, and only reviews hold the code to it.")
        elif gone := _gone(rule, read, project):
            findings.append(f"{own} is about {gone}. Word it again, or remove {stated['source']} if the user drops it.")
        elif found := _places(read.breaks(rule)):
            more = f" and {len(found) - SHOWN} more" if len(found) > SHOWN else ""
            findings.append(f"{own} is broken in {'; '.join(found[:SHOWN])}{more}. The rule: {say(rule)} Put the code right, or ask the user to change the rule.")
    return findings


def structure(target: Path, confirm: list[str], everything: bool = False) -> dict[str, Any]:
    """What the code keeps to today, as findings until the user confirms one, which makes it a rule."""
    read = Structure(Project(target))
    found = {one.id: one for one in read.found()}
    held = _confirmed(target)
    if unknown := [own for own in confirm if own not in found and own not in held]:
        raise ValueError(f"Nothing here has the ID {', '.join(unknown)}. Run adopt structure --all to see them.")
    new = [own for own in dict.fromkeys(confirm) if own not in held]
    if known := next((path for own in new if (path := _adopted.rule_file(target, own)).exists()), None):
        raise ValueError(f"{known.relative_to(target).as_posix()} is there already, and its rule is not in force: its status or its form was changed. Put that right, or delete the file, and run this again.")
    for own in new:
        rule = found[own].rule
        rule = rule._replace(aside=(*rule.aside, *(use.file for use in read.breaks(rule))))
        _adopted.write_rule(target, own, read.scope(rule), "How this code is put together", f"The user confirmed this. Written by `adopt structure`, and checked by `adopt check` as long as its first sentence keeps this form. What may go against it stands at its end: {EXCEPTION}",
                            f"- **{own}** MUST: {say(rule)} Ask the user before a change goes against it.")
    held = _confirmed(target) if confirm else held
    rows = [{"id": own, "says": say(rule) if (rule := heard(stated["text"])) else stated["text"], "rule": stated["source"], "checked": rule is not None, "breaks": _places(read.breaks(rule)) if rule else []} for own, stated in held.items()]
    shown, more = [], 0
    counts: Counter[str] = Counter()
    for own, one in found.items():
        if own in held:
            continue
        counts[title := KINDS[one.rule.kind]] += 1
        if everything or one.rank[0] and counts[title] <= SHOWN:
            shown.append({"id": own, "title": title, "says": say(one.rule), "support": one.support, "breaks": _places(read.breaks(one.rule))})
        else:
            more += 1
    return {"success": True, "confirmed": rows, "found": shown, "more": more, "gaps": read.gaps,
            "next_action": "Ask the user which of these are meant that way, and confirm only those: adopt structure --confirm ID." if shown else "Nothing more here is kept to clearly enough to call it a decision."}


def text(payload: dict[str, Any]) -> list[str]:
    """Readable `adopt structure` output."""
    lines = [f"{_policy.PRODUCT} ADOPT"]
    if "error" in payload:
        return _wording.printable_lines([*lines, payload["error"]])
    title = ""
    for row in [*payload["confirmed"], *payload["found"]]:
        if (own := row.get("title", "Rules the user confirmed")) != title:
            title = own
            lines.append(title)
        lines += [f"  {row['id']}", f"    {row['says']}" + (f" ({row['support']})" if "support" in row else "")]
        if not row.get("checked", True):
            lines.append("    Can't be checked as it is worded: adopt check says how to put it.")
        if row["breaks"]:
            lines.append(f"    Not so in {'; '.join(row['breaks'][:FEW])}" + (f" and {len(row['breaks']) - FEW} more" if len(row["breaks"]) > FEW else ""))
    if payload["found"]:
        lines.append("This is what the code does today, not yet what anybody decided.")
    if payload["more"]:
        lines.append(f"{_wording.plural(payload['more'], 'weaker line')}: --all")
    lines += [f"Not read: {gap}" for gap in payload["gaps"]]
    return _wording.printable_lines([*lines, f"Next: {payload['next_action']}"])


def run(args: Any) -> int:
    try:
        payload = structure(_storage.existing_path(Path(args.target_dir)), args.confirm, args.all)
    except ValueError as error:
        payload = {"success": False, "status": "invalid", "error": str(error)}
    return _output.print_json(payload, 0 if payload["success"] else 1, text=text)
