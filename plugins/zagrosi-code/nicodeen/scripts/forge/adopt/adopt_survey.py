"""Sort the ways into a program by what they are about and by what it would cost if they broke: `adopt survey`.

Both are leads for a person to correct. An area is what several names share, and a risk is said with its reasons."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
import re
from typing import Any, NamedTuple

from ..changes import provenance as _provenance
from ..core import output as _output
from ..core import policy as _policy
from ..core import storage as _storage
from ..core import wording as _wording
from ..project import rule_globs as _rule_globs
from . import adopt_ways as _ways
from .way import Project, Way, owns

SHOWN, LARGE = 5, 30  # Examples that an area shows, and ways in from which on it is worth splitting.
ADDRESSED = frozenset({"page", "screen", "route", "webhook", "procedure"})
SIGN_IN = "sign-in"
_ENTERS = "login logout logon signin signout signup register registration password mfa otp passkey"  # Wherever in an address it stands.
_SIGNS = f"{_ENTERS} auth oauth oidc saml sso session checkauth authenticate authentication"
# Words that say nothing about what a way in is for.
PLAIN = frozenset(("api rest rpc app web www public private internal external v1 v2 v3 v4 get list show read view index main new create add make update edit save set put patch post delete remove destroy "
                   "send process handle handler run start do on by for from with to of the a all any item detail details data table job task worker command cmd manage src lib current me my self own mine").split())
FEATURE = re.compile(r"(?:^|/)(?:apps|modules|features?|domains?|contexts|engines|plugins|components)/(?P<name>[A-Za-z][\w-]*)/")
MONEY, LOSS, SIGNS = "money", "data loss", "sign-in"
WORDS = {MONEY: frozenset(("pay payment checkout charge refund invoice billing bill subscription price pricing balance payout wallet transfer voucher coupon discount offer credit order cart basket purchase transaction "
                           "bank bankaccount banktransfer bankcard iban deposit withdrawal loan fee tax stock inventory").split()),
         LOSS: frozenset("delete remove purge prune destroy wipe reset clear cleanup drop truncate erase anonymize merge import restore migrate overwrite seed".split()),
         SIGNS: frozenset([*_SIGNS.split(), *"role permission token credential invite impersonate".split()])}
CODE = {MONEY: re.compile(r"\b(?:stripe|paypal|braintree|adyen|razorpay|mollie|klarna)\b|\b(?:payment_?intent|refund|capture|charge)\w*\(", re.IGNORECASE),
        LOSS: re.compile(r"(?<!session)(?<!session[!?])\.destroy\w*\(|(?<!cookies)(?<!cookies\(\))(?<!cache)(?<!headers)(?<!params)\.(?:delete(?!_?cookie)\w*|truncate)\(|\bDELETE\s+FROM\b|"
                         r"\b(?:unlink\w*|rmtree|rmSync|remove_file|remove_dir_all|RemoveAll|os\.Remove)\(", re.IGNORECASE),
        SIGNS: re.compile(r"\b(?:hash_?password|(?:check|set|verify|compare)_?password|bcrypt|argon2|sign_?in\w*|create_?session|jwt\.sign)\b", re.IGNORECASE)}
WEIGHT = {MONEY: 4, LOSS: 3, SIGNS: 3}
WRITES = re.compile(r"(?:POST|PUT|PATCH|DELETE|mutation|action) ")
PEOPLE = frozenset("user account member".split())
OFTEN = 5  # Commits in a year from which on a file can count as one that changes often.
DEFINED = re.compile(r"(?!(?:async|function)\b)\b(\w{5,})\s*[(=:]")  # The name of a function, on the line that defines it.
NAMED = re.compile(r"\bname\s*=\s*[\"']([\w-]+)[\"']\s*,?\s*\)\s*\Z")  # How Django's table calls a route.
COMMON = frozenset("index route routes page pages view views model models urls apps main app server handler handlers controller api admin forms utils init schema types user users test tests config settings".split())
HOME = re.compile(r"(?<![\w$])(?:(?:get|head|post|goto|visit|request|fetch)(?:Async|Request|Page)?|new_?request(?:WithContext)?)\((?:\s*[\"'\w.()]+\s*,){0,2}\s*[\"'`]/[\"'`?]", re.IGNORECASE)  # How a test asks for the first page.
KEPT = re.compile(r"\bnock\(|\b(?:headers|cookies?|settings|config|cache|store|\w*storage|session|params|registry|map)\s*\.\s*\Z", re.IGNORECASE)  # And what stands in front where it asks something else.


class Rated(NamedTuple):
    way: Way
    area: str
    why: list[str]
    weight: int


def words(name: str) -> list[str]:
    """The words of a name in the singular: `order_items` and `OrderItem` give the same."""
    found = re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", re.sub(r"[<{\[(:$][^/]*", " ", name) if "/" in name else name)
    return [re.sub(r"(?<=[a-z]{2})ies$", "y", re.sub(r"(?<=[a-z](?<!s))s$", "", word.lower()) if not word.lower().endswith("ies") else word.lower()) for word in found]


def _segments(way: Way) -> list[str]:
    """The parts of an address that name something, without its parameters."""
    parts = way.own.split("." if way.kind == "procedure" else "/")
    return [part.lower() for part in parts if re.fullmatch(r"[\w.-]+", part) and any(word not in PLAIN for word in words(part) or [part])]


def _signs(name: str) -> bool:
    return bool(set(words(name)).intersection(_SIGNS.split()))


def _lets_in(way: Way) -> bool:
    """Whether it changes who may sign in: `POST /users`, `PATCH /users/:id`, `mutation deleteUser`; but not `POST /users/:id/photo`."""
    last = (_segments(way) or [""])[-1] if "/" in way.own else way.own
    return bool(WRITES.match(way.name)) and {word for word in words(last) if word not in PLAIN} in ({one} for one in PEOPLE)


def _areas(ways: list[Way]) -> dict[Way, str]:
    """A suggested area for each way in: the first word of its address, else what stands in the same folder, else a word they share."""
    found: dict[Way, str] = {}
    first = Counter(parts[0] for way in ways if way.kind in ADDRESSED and (parts := _segments(way)))
    for way in ways:
        if way.kind in ADDRESSED and (parts := _segments(way)):
            deep = first[parts[0]] > LARGE and len(parts) > 1
            found[way] = SIGN_IN if _signs(parts[0]) or any(set(words(part)).intersection(_ENTERS.split()) for part in parts) else f"{parts[0]} {parts[1]}" if deep else parts[0]
    folders: dict[str, Counter[str]] = defaultdict(Counter)
    spelled: dict[str, Counter[str]] = defaultdict(Counter)  # `plugin` and `plugins` are one area, under the name that is used most.
    for way, area in found.items():
        spelled["".join(words(area))][area] += 1
    named = {short: spellings.most_common(1)[0][0] for short, spellings in spelled.items()}
    for way, area in found.items():
        found[way] = named["".join(words(area))]
        folders[str(PurePosixPath(way.file).parent)][found[way]] += 1
    for way in ways:
        if way in found:
            continue
        own = words(way.own)
        folder = folders.get(str(PurePosixPath(way.file).parent), Counter())
        near, size = folder.most_common(1)[0] if folder else ("", 0)
        shared = next((named[one] for one in [*map("".join, zip(own, own[1:])), *reversed(own)] if one in named), None)
        feature = FEATURE.search(way.file)
        word = next((word for word in own if word not in PLAIN and not word.isdigit()), "other")
        found[way] = (near if size * 2 > folder.total() else shared or (SIGN_IN if _signs(way.own) else way.own.split()[0] if way.kind == "command" and not named and own
                                                                       else feature["name"].lower() if feature else word))
    # `dashboard orders` and the table Order are about the same thing.
    alone = {"".join(words(area)): area for area in found.values() if " " not in area}
    found = {way: alone.get("".join(words(area.partition(" ")[2])), area) if " " in area else area for way, area in found.items()}
    sizes = Counter(found.values())
    return {way: area if sizes[area] > 1 or way.kind in ("command", "job", "queue", "webhook") else "other" for way, area in found.items()}


def changed(root: Path) -> Counter[str]:
    """How many commits of the last year touched each file; nothing without a history."""
    try:
        listed = _provenance.git(root, "log", "--since=1 year ago", "--max-count=5000", "--no-merges", "--no-renames", "--relative", "--name-only", "--format=", check=False) or ""
    except ValueError:
        return Counter()
    return Counter(line for line in listed.splitlines() if line)


class _Tests:
    """What the tests name: words, addresses and what they type."""

    def __init__(self, project: Project) -> None:
        self.code = project.sources.code
        within = (project.sources.text(name).partition("#[cfg(test)]")[2] for name in self.code if name.endswith(".rs"))  # Rust keeps tests below their code.
        self.text = "\n".join([*project.sources.tests.values(), *within])
        self.names = {word.lower() for word in re.findall(r"[A-Za-z_]\w{2,}", self.text)}
        self.addresses = defaultdict(set)
        for path in set(re.findall(r"(?<![\w.{}$:<>*-])[\w.{}$:<>*-]*/[\w./{}$:<>*-]+", self.text)):
            for part in path.split("/"):
                self.addresses[part.lower()].add(path)
        self.called = set(re.findall(r"(?<=[\"':])[\w-]+(?=[\"'])", self.text))  # How Django's `reverse("shop:cart")` names a route.
        self.handed = set(re.findall(r"\binvoke\(\s*(?:\w+\.)*(\w+)", self.text))
        self.typed: set[tuple[str, str]] = set()  # Each word in a string, alone and with the one before it: `["user", "delete"]`.
        last = ""
        for line in self.text.splitlines():
            for word in re.findall(r"[^\s,()\[\]]+", " ".join(re.split(r"[\"'`]", line)[1:-1])):
                if not word.startswith("-"):
                    word = word.rpartition("/")[2]
                    self.typed |= {("", word), (last, word)}
                    last = word

    def name(self, way: Way) -> bool:
        """Whether a test names this way in: its address, the function behind it or, where that has no name of its own, its file."""
        file, _, line = way.behind.partition(":")
        defined = DEFINED.search(self.code[file].splitlines()[int(line) - 1]) if file else None
        handler = defined[1].lower() if defined and defined[1].lower() not in COMMON | PLAIN else ""
        if handler in self.names:
            return True
        own = way.own
        if way.kind == "command":  # A test types its name, behind the command it belongs to, or hands its function over. A test's own function `add` says nothing.
            *_, above, last = "", *own.split()
            spelled = last.replace("-", "_").lower()
            return "_" in spelled and spelled in self.names or (above, last) in self.typed or last in self.handed
        stem = PurePosixPath(file or way.file).stem.lower()
        if not handler and stem not in COMMON and len(stem) > 3 and (stem in self.names or stem.replace("-", "_") in self.names):
            return True
        if (called := NAMED.search(way.text)) and called[1] in self.called:
            return True
        if "/" not in own:
            return own.lower().replace("-", "_") in self.names or own.lower() in self.names
        parts = [part for part in own.split("/") if part]
        while parts and parts[0].startswith("${"):  # A test can leave out the language, or what a setting puts in front.
            parts = parts[1:]
        if not parts:  # Of an address that is only a name, nobody can say whether a test asks for it.
            return own.strip("/") not in ("", "${language}") or any(not KEPT.search(self.text, max(self.text.rfind("\n", 0, one.start()), one.start() - 200), one.start()) for one in HOME.finditer(self.text))
        plain = [part for part in parts if re.fullmatch(r"[\w.-]+", part)]
        shape = re.compile("/".join(re.escape(part) if part in plain else r"[^/]+" for part in parts) + r"/?$", re.IGNORECASE)
        return bool(plain) and any(shape.search(path) for path in self.addresses.get(plain[-1].lower(), ()))


def rate(project: Project, ways: list[Way]) -> list[Rated]:
    """Each way in with its area and why a break there would hurt, the worst first."""
    areas, commits, tests = _areas(ways), changed(project.sources.root), _Tests(project)
    touched = sorted((commits[file] for file in {way.behind.partition(":")[0] or way.file for way in ways} if commits[file]), reverse=True)
    often = max(OFTEN, touched[len(touched) // 10]) if touched else OFTEN
    rated = []
    for way in ways:
        feature = FEATURE.search(way.file)
        own = {*words(way.label), *words(areas[way]), *(words(feature["name"]) if feature else ())}
        if "password" in own:
            own.discard("reset")  # That loses nothing.
        why = [reason for reason in WEIGHT if own & WORDS[reason] or CODE[reason].search(way.text) or reason == SIGNS and _lets_in(way)]
        weight = sum(WEIGHT[reason] for reason in why)
        file = way.behind.partition(":")[0] or way.file
        if commits[file] >= often:
            why.append(f"{file} changed {commits[file]} times in a year")
            weight += 2
        if not tests.name(way):
            why.append("no test names it")
            weight += 2
        rated.append(Rated(way, areas[way], why, weight))
    return sorted(rated, key=lambda one: -one.weight)


def _grouped(rated: list[Rated]) -> list[dict[str, Any]]:
    """The suggested areas, the riskiest first."""
    held: dict[str, list[Rated]] = defaultdict(list)
    for one in rated:
        held[one.area].append(one)
    rows = []
    for area, some in held.items():
        reasons = Counter(reason for one in some for reason in one.why if reason in WEIGHT)
        silent = sum("no test names it" in one.why for one in some)
        why = [reason for reason, _ in reasons.most_common()] + ([f"no test names {silent} of {len(some)}"] if silent else [])
        why += list(dict.fromkeys(reason for one in some for reason in one.why if " changed " in reason))[:1]
        rows.append({"area": area, "ways": len(some), "why": why, "examples": [one.way.name for one in some[:SHOWN]],
                     "weight": sum(one.weight for one in some[:3])})
    rows.sort(key=lambda row: (row["area"] == "other", -row["weight"], row["area"]))
    return [{key: value for key, value in row.items() if key != "weight"} for row in rows]


def listed(one: Rated) -> dict[str, Any]:
    return {**one.way.as_dict(), "area": one.area, "why": one.why}


def line(one: dict[str, Any]) -> str:
    """One way in: its name, where it stands, where its code is, and what a break there would cost."""
    return f"{one['name']}{' (its address may begin earlier)' if 'unsure' in one else ''}  {one['file']}:{one['line']}" + (f" → {one['behind']}" if "behind" in one else "") + (f"  [{'; '.join(one['why'])}]" if one["why"] else "")


def survey(root: Path, named: list[str] | None = None, paths: list[str] | None = None, every: bool = False) -> dict[str, Any]:
    """The ways into a project in suggested areas; one area, or what some globs cover, way by way."""
    project, ways, gaps = _ways.find(root)
    rated = rate(project, ways)
    if paths:
        rated = [one for one in rated if any(owns(path, one.way) for path in paths)]
    if named:
        rated = [one for one in rated if one.area in named]
    whole = every or bool(named or paths)
    if (named or paths) and not rated:
        choices = [row["area"] for row in _grouped(rate(project, ways))]
        files = [name for name in project.sources.names if any(_rule_globs.glob_match(path.rstrip("/"), name) for path in paths or ())]
        error = (f"No way in starts in {_wording.plural(len(files), 'file')} such as {files[0]}. They can be an area all the same: what they do shows in the ways in that use them." if files
                 else "No way in matches. Name one of these areas, or a file, address or name.")
        return {"success": False, "status": "unknown", "error": error, "areas": [] if files else choices}
    counts = Counter(one.way.kind for one in rated)
    unsure = sum(one.way.unsure for one in rated)
    return {"success": True, "status": "surveyed", "ways": len(rated), **({"unsure": unsure} if unsure else {}), "kinds": {kind: counts[kind] for kind in _ways.KINDS if counts[kind]}, "areas": _grouped(rated),
            **({"list": [listed(one) for one in rated]} if whole else {}), "gaps": gaps}


def text(payload: dict[str, Any]) -> list[str]:
    """Readable `adopt survey` output."""
    lines = [f"{_policy.PRODUCT} SURVEY"]
    if not payload["success"]:
        return [*lines, payload["error"], *map(str, payload.get("areas", []))]
    kinds = ", ".join(_plural(count, kind) for kind, count in payload["kinds"].items())
    lines.append(f"{_plural(payload['ways'], 'way')} in: {kinds or 'none'}" + (f"; the address of {payload['unsure']} was not read to its beginning" if "unsure" in payload else ""))
    if "list" in payload:
        lines += map(line, payload["list"])
    else:
        lines.append("Suggested areas, riskiest first; names and borders are yours to correct:")
        for row in payload["areas"]:
            lines.append(f"  {row['area']}: {_plural(row['ways'], 'way')} in" + (f"  [{'; '.join(row['why'])}]" if row["why"] else ""))
            lines.append(f"    {', '.join(row['examples'])}" + (", …" if row["ways"] > len(row["examples"]) else ""))
        lines.append("List some with --area NAME, or what a glob covers with --covers '/api/cart', --covers 'src/cart/**' or --covers 'table Cart*'.")
    return _wording.printable_lines([*lines, *(f"Not read: {gap}" for gap in payload["gaps"])])


def _plural(count: int, noun: str) -> str:
    many = {"query": "queries", "way": "ways"}.get(noun)
    return f"{count} {many}" if many and count != 1 else _wording.plural(count, noun)


def run(args: Any) -> int:
    payload = survey(_storage.existing_path(Path(args.target_dir)), args.area, args.covers, args.all)
    return _output.print_json(payload, 0 if payload["success"] else 1, text=text)
