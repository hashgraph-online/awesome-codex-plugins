"""Find what a browser reads and changes without asking the project's own code: Supabase's tables, functions and files, and what Firebase's rules allow."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import PurePosixPath
import re
from typing import Any

from ..core import recognize_tests as _recognize_tests
from .project_code import Sources
from .scanned_code import Code, hashed

_ID = r"(?:\"[^\"\n]+\"|\w+)"
NAME = rf"(?:(?P<schema>{_ID})\s*\.\s*)?(?P<name>{_ID})"
_BODY = r"(?:\$(?P<tag>\w*)\$[\s\S]*?\$(?P=tag)\$|'(?:[^']|'')*'|[^;$']++)*"  # Up to the semicolon that ends it, over the text of a function.
# What a migration does to what a browser can reach, in the order it says so.
EVENTS = {kind: re.compile(pattern, re.IGNORECASE) for kind, pattern in {
    "table": rf"\bcreate\s+(?:unlogged\s+|foreign\s+)?table\s+(?:if\s+not\s+exists\s+)?{NAME}\s*(?:\(|as\b|partition\b)",
    "view": rf"\bcreate\s+(?:or\s+replace\s+)?(?:recursive\s+)?(?P<stored>materialized\s+)?view\s+(?:if\s+not\s+exists\s+)?{NAME}(?P<rest>[^;]{{0,2000}}?)\bas\b",
    "function": rf"\bcreate\s+(?:or\s+replace\s+)?function\s+{NAME}\s*\((?P<rest>{_BODY})",
    "alter": rf"\balter\s+(?:foreign\s+|materialized\s+)?(?:table|view)\s+(?:if\s+exists\s+)?(?:only\s+)?{NAME}(?P<rest>[^;]*)",
    "drop": r"\bdrop\s+(?:(?:foreign\s+)?table|(?:materialized\s+)?view|function)\s+(?:if\s+exists\s+)?(?P<rest>[^;]*)",
    "policy": rf"\b(?P<verb>create|alter|drop)\s+policy\s+(?:if\s+exists\s+)?(?P<policy>{_ID})\s+on\s+{NAME}(?P<rest>[^;]*)",
    "grant": r"\b(?P<later>alter\s+default\s+privileges\b(?:(?!\b(?:grant|revoke)\b)[^;]){0,300})?\b(?P<verb>grant|revoke)\s+(?P<rights>(?:all|execute|select)\b[^;]*)",
    "bucket": r"\b(?P<verb>insert\s+into|update|delete\s+from)\s+\"?storage\"?\s*\.\s*\"?buckets\"?(?P<rest>[^;]*)"}.items()}
GRANTED = re.compile(r"\bon\s+(?P<all>all\s+)?(?P<functions>functions?\b)?")
RENAMED = re.compile(rf"\brename\s+to\s+(?P<name>{_ID})|\bset\s+schema\s+(?P<schema>{_ID})", re.IGNORECASE)
ROW_SECURITY = re.compile(r"\b(enable|disable)\s+row\s+level\s+security", re.IGNORECASE)
INVOKER = re.compile(r"\bsecurity_invoker\b(?!\s*=\s*(?:off|false|0))", re.IGNORECASE)
DEFINER = re.compile(r"\bsecurity\s+definer\b", re.IGNORECASE)
ASKS = re.compile(r"\breturns\s+(?:event_)?trigger\b|\bauth\"?\.\"?(?:uid|jwt|role)\"?\(", re.IGNORECASE)
IN_A_LOOP = re.compile(r"\bexecute\b[^;]*\brow\s+level\s+security", re.IGNORECASE)
CONDITION = re.compile(r"\b(?P<kind>using|with\s+check)\s*(?P<open>\()", re.IGNORECASE)
TO = re.compile(r"\bto\s+([\w,\s\"]+)", re.IGNORECASE)
ACTION = re.compile(r"\bfor\s+(select|insert|update|delete|all)\b", re.IGNORECASE)
PEOPLE = {"anon": "anyone", "public": "anyone", "authenticated": "everyone signed in"}
ROLES = {"anon", "authenticated"}
ALLOWED = {("select", "using"): "read every row", ("delete", "using"): "delete every row", ("update", "using"): "change every row", ("all", "using"): "read and change every row",
           ("insert", "check"): "add rows in anyone's name", ("update", "check"): "turn a row of theirs into someone else's", ("all", "check"): "add rows in anyone's name"}
SCHEMAS = re.compile(r"^\s*schemas\s*=\s*\[([^\]]*)\]", re.MULTILINE)
BUCKET_SETTING = re.compile(r"^[ \t]*\[storage\.buckets\.\"?(?P<name>[^\]\"\n]+)\"?\](?:\n(?!\s*\[).*)*?\n\s*public\s*=\s*true\b", re.MULTILINE)
BUCKET_CALL = re.compile(r"\.(?:create|update)Bucket\(\s*[\"'`](?P<name>[^\"'`]+)[\"'`]\s*,\s*\{[^}]*\bpublic[\"']?\s*:\s*true\b")

# Conditions in either language that let too many people through.
EVERYONE = re.compile(r"true|(\w+)\s*={1,3}\s*\1|bucket_id\s*=\s*'[^']*'|request\.time\s*<=?\s*timestamp\..*|now\s*<=?\s*\d+", re.IGNORECASE | re.DOTALL)
SIGNED_IN = re.compile(r"(?:request\.)?auth(?:\.uid|\.token(?:\.\w+)?)?\s*!==?\s*null|auth\.(?:uid|jwt)\(\)\s+is\s+not\s+null|auth\.role\(\)\s*=\s*'authenticated'|'authenticated'\s*=\s*auth\.role\(\)", re.IGNORECASE)
OR, AND = r"\|\||\bor\b", r"&&|\band\b"

RULES = re.compile(r"\.rules$|(?:^|/)[\w.-]*rules\.json$")
ALLOW = re.compile(r"\ballow\s+[\w,\s]+?(?:\s*:\s*if\b(?P<condition>[^;}]*))?\s*(?=[;}]|\Z)")
KEY = re.compile(r"\"\.(?:read|write)\"\s*:\s*(?:\"(?P<condition>[^\"]*)\"|(?P<plain>true)\b)")
CONDITION_NAME = re.compile(r"\bfunction\s+(\w+)\s*\(\s*\)\s*\{\s*return\s+([^;}]*);?\s*(?:\}|\Z)")
FIREBASE = re.compile(r"[\"'](?:firebase/(?:compat/)?|@react-native-firebase/)(?:firestore|database|storage)\b|\bpackage:(?:cloud_firestore|firebase_database|firebase_storage)/")


@dataclass
class Table:
    """A table, view, function or folder of files that the browser's key can reach, as the last migration leaves it."""
    name: str
    file: str
    line: int
    row_security: bool = False
    problem: str | None = None  # What is wrong with it from its making on.
    policies: dict[str, dict[str, str]] = field(default_factory=dict)
    closed_to: set[str] = field(default_factory=set)  # The browser's roles that lost their right to it.
    made: bool = True  # Or it only has policies here, and was made in the dashboard.

    @property
    def problems(self) -> list[str]:
        if self.closed_to >= ROLES:
            return []
        found = [None if self.row_security else "no row security: the browser reads and changes every row its key was granted", self.problem,
                 *(_allows(policy, self.name.startswith("storage.")) for policy in self.policies.values())]
        return [problem for problem in found if problem]

    @property
    def reached(self) -> bool:
        """Whether a browser gets at any of it, be it only at someone's own rows."""
        return bool(self.problems) or self.closed_to < ROLES and any(map(_people, self.policies.values()))

    @property
    def fingerprint(self) -> str:
        """All that decides who gets at it, wherever that is written."""
        policies = ("\n".join(f"{key} {said}" for key, said in sorted(policy.items()) if key != "where") for policy in self.policies.values())
        return hashed(str(self.row_security), self.problem or "", *sorted(self.closed_to), *sorted(policies))

    def as_dict(self) -> dict[str, Any]:
        return {"table": self.name, "file": self.file, "line": self.line, "problems": self.problems}


def _split(text: str, operator: str) -> list[str]:
    """The parts of a condition between operators that stand outside brackets and strings."""
    parts, depth, start = [], 0, 0
    for found in re.finditer(rf"'[^']*'|\"[^\"]*\"|[(\[]|[)\]]|{operator}", text, re.IGNORECASE):
        if found[0] in "([":
            depth += 1
        elif found[0] in ")]":
            depth -= 1
        elif not depth and found[0][0] not in "'\"":
            parts.append(text[start:found.start()])
            start = found.end()
    return [*parts, text[start:]]


def _reach(condition: str, named: dict[str, str]) -> int:
    """Whom a condition lets through: 2 for everyone, 1 for everyone who signs in, 0 for whom it picks."""
    text = condition.strip()
    for operator, pick in ((OR, max), (AND, min)):
        if len(parts := _split(text, operator)) > 1:
            return pick(_reach(part, named) for part in parts)
    if text.startswith("(") and text.endswith(")"):
        return _reach(text[1:-1], named)
    if (called := re.fullmatch(r"(\w+)\(\s*\)", text)) and called[1] in named:
        return _reach(named[called[1]], {name: body for name, body in named.items() if name != called[1]})
    return 2 if EVERYONE.fullmatch(text) else 1 if SIGNED_IN.fullmatch(text) else 0


def _clauses(code: Code, match: re.Match[str]) -> dict[str, str]:
    """What a policy says about whom it is for, what they may do and on which condition, as far as this statement says so."""
    start, end = match.span("rest")
    conditions = list(CONDITION.finditer(code.bare, start, end))
    head = code.text[start:conditions[0].start() if conditions else end]
    said = {"roles": TO.search(head), "action": ACTION.search(head), "restrictive": re.search(r"\bas\s+(restrictive)\b", head, re.IGNORECASE)}
    return {**{name: found[1].lower() for name, found in said.items() if found}, **{found["kind"][-5:].lower(): code.text[found.end():code.end(found.start("open"))] for found in conditions}}


def _people(policy: dict[str, str]) -> str | None:
    """Whom of those in a browser a policy lets in. A restrictive one only takes away."""
    roles = re.findall(r"\w+", policy.get("roles", "public"))
    return next((who for role, who in PEOPLE.items() if role in roles and "restrictive" not in policy), None)


def _allows(policy: dict[str, str], files: bool) -> str | None:
    """What a policy lets too many people do."""
    people = _people(policy)
    for (action, kind), what in ALLOWED.items() if people else ():
        if action != policy.get("action", "all") or kind not in policy:
            continue
        plain = re.sub(r"\(\s*select\s+(auth\.\w+\(\))(?:\s+as\s+\w+)?\s*\)", r"\1", re.sub(r"::\s*\w+", "", policy[kind].replace('"', "")), flags=re.IGNORECASE)
        if reach := _reach(plain, {}):
            return f"lets {people if reach == 2 else PEOPLE['authenticated']} {what.replace('row', 'file') if files else what} ({policy['where']})"
        if re.search(r"\b(?:raw_)?user_meta_?data\b", plain):
            return f"trusts user_metadata, which people can edit themselves ({policy['where']})"
    return None


def _buckets(code: Code, match: re.Match[str]) -> dict[str, bool]:
    """The buckets that a statement names, and whether it makes them public."""
    start, end = match.span("rest")
    text = code.text[start:end]
    public = found[1].lower() == "true" if (found := re.search(r"\bpublic\"?\s*=\s*(true|false)\b", text, re.IGNORECASE)) else None
    if not match["verb"].lower().startswith("insert"):
        named = re.findall(r"'([^']+)'", re.split(r"\bwhere\b", text, flags=re.IGNORECASE)[-1])
        return dict.fromkeys(named, bool(public)) if public is not None or match["verb"].lower().startswith("delete") else {}
    rows = [[code.text[slice(*span)].strip("\"'").lower() for span in code.parts(opening)] for opening in sorted(code.closing) if start <= opening < end and code.bare[opening] == "("]
    if not rows or "id" not in rows[0]:
        return {}
    at = rows[0].index("public") if "public" in rows[0] else len(rows[0])
    return {row[rows[0].index("id")]: public or row[at:at + 1] == ["true"] for row in rows[1:] if len(row) == len(rows[0])}


class Database:
    """What a Supabase project hands to the browser, as its migrations leave it."""

    def __init__(self) -> None:
        self.tables: dict[str, Table] = {}
        self.served = {"public"}  # Schemas that the browser can ask for.
        self.closed: dict[bool, set[str]] = {True: set(), False: set()}  # Who has no right to functions, or to tables, made from now on.

    def key(self, name: str, schema: str | None = None) -> str:
        return f"{schema or 'public'}.{name}".replace('"', "").lower()

    def named(self, text: str) -> list[str]:
        """The keys of a list such as `a, public.b, c(int, text)`."""
        return [self.key(found["name"], found["schema"]) for one in re.findall(r"(?:[^,(]|\([^)]*\)?)+", text) if (found := re.match(rf"\s*(?:table\s+)?{NAME}", one, re.IGNORECASE))]

    def put(self, key: str, name: str, file: str, line: int, problem: str | None = None) -> None:
        """A thing the browser reaches. A table's problems come from what is said about it later, any other's from its making."""
        self.tables[key] = Table(name, file, line, bool(problem), problem, closed_to=set(self.closed[name.endswith("(function)")]))

    def bucket(self, name: str, public: bool, file: str, line: int) -> None:
        self.tables.pop(f"bucket {name}", None)
        if public:
            self.put(f"bucket {name}", f"bucket {name}", file, line, "is public: whoever has the address of a file in it can read that file")

    def migrate(self, file: str, text: str) -> None:
        """Apply what one file of SQL does."""
        code = Code(text, ".sql")
        for at, kind, match in sorted(((match.start(), kind, match) for kind, pattern in EVENTS.items() for match in pattern.finditer(code.text)), key=lambda event: event[0]):
            given = match.groupdict()
            rest, line = given.get("rest") or "", code.line(at)
            key = self.key(given["name"], given["schema"]) if given.get("name") else ""
            name, reached = (given.get("name") or "").strip('"'), key.partition(".")[0] in self.served
            if kind == "table" and reached and key not in self.tables:
                self.put(key, name, file, line)
            elif kind == "view" and reached and given["stored"]:
                self.put(key, f"{name} (materialized view)", file, line, "row security can't protect it: revoke it from anon and authenticated, or move it to a schema that is not served")
            elif kind == "view" and reached and not INVOKER.search(rest):
                self.put(key, f"{name} (view)", file, line, "shows rows that its tables' policies would hide: set security_invoker")
            elif kind == "function" and reached and DEFINER.search(rest) and not ASKS.search(rest):
                self.put(key, f"{name}() (function)", file, line, "skips row security, and anyone may call it")
            elif kind == "alter" and key in self.tables:
                self._alter(key, rest)
            elif kind == "drop":
                for one in self.named(rest):
                    self.tables.pop(one, None)
            elif kind == "policy":
                self._policy(key, name, file, line, code, match)
            elif kind == "grant":
                self._grant(match["verb"].lower() == "revoke", match["later"] is not None, match["rights"])
            elif kind == "bucket":
                for bucket, public in _buckets(code, match).items():
                    self.bucket(bucket, public, file, line)

    def _alter(self, key: str, rest: str) -> None:
        if INVOKER.search(rest):
            del self.tables[key]
            return
        table = self.tables[key]
        for state in ROW_SECURITY.findall(rest):
            table.row_security = state.lower() == "enable"
        if new := RENAMED.search(rest):
            del self.tables[key]
            schema, _, name = key.partition(".")
            table.name = (new["name"] or table.name).strip('"')
            if (moved := self.key(new["name"] or name, new["schema"] or schema)).partition(".")[0] in self.served:
                self.tables[moved] = table

    def _policy(self, key: str, name: str, file: str, line: int, code: Code, match: re.Match[str]) -> None:
        verb, files, policy = match["verb"].lower(), key == "storage.objects", match["policy"].strip('"')
        if key not in self.tables and (verb == "drop" or not files and key.partition(".")[0] not in self.served):
            return
        table = self.tables.setdefault(key, Table("storage.objects, which holds every uploaded file" if files else name, file, line, True, made=False))
        before = table.policies.pop(policy, {})
        if verb == "alter" and (renamed := RENAMED.search(match["rest"])):
            table.policies[renamed["name"].strip('"')] = before
        elif verb != "drop":  # Changing one keeps what the statement leaves out.
            table.policies[policy] = {**(before if verb == "alter" else {}), **_clauses(code, match), "where": f"{file}:{line}"}

    def _grant(self, taken: bool, later: bool, rights: str) -> None:
        what, *whom = re.split(r"\b(?:from|to)\b", rights.lower())
        if not whom or not (on := GRANTED.search(what)):
            return
        functions, people = bool(on["functions"]), set(re.findall(r"\w+", whom[-1]))
        # A function everyone may call until that is taken back; once only those who sign in may, it counts as closed.
        roles = people & ROLES if not functions else ROLES if people & {"public", "anon"} else set()
        every = [key for key, table in self.tables.items() if table.name.endswith("(function)") is functions and not key.startswith(("bucket ", "storage."))]
        for held in [self.closed[functions]] if later else [self.tables[key].closed_to for key in (every if on["all"] else self.named(what[on.end():])) if key in self.tables]:
            (held.update if taken else held.difference_update)(roles)


def _supabase(sources: Sources) -> bool:
    return any(name.startswith("supabase/") or "/supabase/" in name for name in sources.names) or any(
        "@supabase/" in sources.text(name) for name in sources.names if name.endswith("package.json"))


def tables(sources: Sources) -> tuple[list[Table], list[str]]:
    """What a Supabase project hands to the browser. Any other database only answers the server."""
    if not _supabase(sources):
        return [], []
    # What a test sets up or drops is no part of the schema. A migration may have the word in its name.
    scripts = sorted(name for name in sources.names if name.endswith(".sql") and not _recognize_tests.is_test_path(f"{PurePosixPath(name).parent}/x"))
    gaps = [] if scripts else ["The database's tables and policies are not in this project: ask Supabase's security advisor about them."]
    database = Database()
    for name in sources.names:
        if name.endswith("supabase/config.toml"):
            text = sources.text(name)
            database.served.update(schema for listed in SCHEMAS.findall(text) for schema in re.findall(r"\w+", listed))
            for match in BUCKET_SETTING.finditer(text):
                database.bucket(match["name"], True, name, text.count("\n", 0, match.start("name")) + 1)
    for name in scripts:
        text = sources.text(name)
        database.migrate(name, text)
        if IN_A_LOOP.search(text):
            gaps.append(f"{name} turns on row security in a loop, which this list can't follow.")
    for name, text in sources.code.items():
        for match in BUCKET_CALL.finditer(text):
            database.bucket(match["name"], True, name, sources.line(name, match.start()))
    return [table for table in database.tables.values() if table.made or table.reached], gaps


def rules(sources: Sources) -> tuple[list[dict[str, Any]], list[str]]:
    """What Firebase's rules let everyone do, and whether there are any to read."""
    rows: list[dict[str, Any]] = []
    files = [name for name in sources.names if RULES.search(name)]
    for name in files:
        code = Code(sources.text(name), PurePosixPath(name).suffix)
        named = dict(CONDITION_NAME.findall(code.text))
        for match in (KEY if name.endswith(".json") else ALLOW).finditer(code.text):
            if reach := 2 if match["condition"] is None else _reach(match["condition"], named):
                kind, why = (("open-rules", "anyone on the internet may do this") if reach == 2 else ("any-account-rules", "everyone who signs up may do this to everyone's records"))
                rows.append({"kind": kind, "file": name, "line": code.line(match.start()), "text": why, "fingerprint": hashed(code.text)})  # What it opens stands above it.
    used = not files and any(FIREBASE.search(text) for text in sources.code.values())
    return rows, ["Firebase's rules are not in this project: read them in its console, since they decide what a visitor's browser may read and change."] if used else []
