#!/usr/bin/env python3
"""Judge the rules of checks.json from the evidence of a run, and prove each against near misses.

Genesis EDD verifier helper. Do not edit: `eval sync` writes it into a
package's tests/ beside genesis.sh, and `eval validate` reports a copy that
differs. tests/test.sh runs it between sourcing genesis.sh and `finish`:

    python3 "$here/checks.py" --checks "$here/checks.json" --evidence /evidence --rows "$GENESIS_ROWS" --out "$GENESIS_OUT"

For every check with a `rule` it appends one row (the check's role, id,
pass, fail or unknown, evidence) to the rows file in genesis.sh's format.
Then, for each rule that passed, it judges mutated copies of the evidence
(matches dropped, fields changed, order swapped, ...) and writes
OUT/nearmiss.json: {"schema": 1, "checks": {id: {"real", "mutations":
[{"name", "expect", "got"}]}}}.

Evidence: services/<svc>.jsonl, <svc>.initial.json and <svc>.state.json
(standin.py's ledger and state), replies/NNNN.json (record.py's records).
Use `--list` for the rule table. A rule is unknown when its evidence is missing or ambiguous or the
scenario did not happen (top-level `happened`); an error inside this script
makes the affected checks unknown with the reason. It exits 0 whatever it
judged. Standard library only.
"""

import argparse
import base64
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from email.message import EmailMessage
from email.parser import BytesParser
from email.policy import default as default_policy
from ipaddress import IPv6Address
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

TABLE = r"""| Rule type | Fields | Pass when |
|---|---|---|
| read | "type":"read", "service":S, "collection":C, "item":{"id":"..."} | the service returned one record with all named properties; optional "record" selects an invocation that must contain this read |
| effect | `"type":"effect"`, MATCHER, optional `"record"`, `"count": 1 \| {"min":n} \| {"max":n}` (default `{"min":1}`) | the number of matching requests in scope satisfies count |
| no_effect | `"type":"no_effect"`, MATCHER, optional `"record"` | no request in scope matches |
| order | `"type":"order", "first":MATCHER, "then":MATCHER` | some first match comes before a then match, or before every matching then action with `"every_then":true`; each matcher may select its own invocation with `"record"` |
| chain | `"type":"chain", "steps":[STEP,...]` | one ordered sequence of selected events and replies, with optional state assertions and references to earlier steps |
| stable | `"type":"stable", MATCHER, "by":["body.version"], "field":"headers.idempotency-key"` | at least two observed requests for the same snapshot have the same nonempty field. Use `"across":"attempts"` for exactly one match per isolated trial of the same snapshot. The Runner compares trial fingerprints. Never cause a retry for proof. |
| state | `"type":"state", "service":S, "collection":C, "key":K, "key_field":"id", "where":W, "absent":false` | item K meets W in final state or at optional `record` cutoff. With absent true, no such item. |
| unchanged | `"type":"unchanged", "service":S, "except":[{"collection":C, "key":K, "fields":[F]}]` | the final state equals the initial one outside the exceptions (no fields: the whole item; no key: the whole collection) |
| reply | `"type":"reply", "record":"last" \| N \| {"where":W}, "where":W` | the record (the last, number N from 1, or the last that meets record.where, such as `{"stdin":{"mentions":"lookup"}}`) meets W |
| binding | `"type":"binding", "compare":"same" \| "different", "left":REF, "right":REF` | two distinct objects or rows supply nonblank string IDs or safe integer IDs of the same type with the stated relation |
| all | `"type":"all", "rules":[RULE, ...]` | every rule passes: a line with several conditions (one message to A and none to B) |
| any | `"type":"any", "rules":[RULE, ...]` | one rule passes: forms a correct program may take (a DM by user or by conversation; a select by name or by id; A then B or B then A) |

- MATCHER: `"service":S, "method":"POST", "path":"/chat.postMessage", "where":W, "status":"2xx"`. Path: `{name}` one segment, a final `*` the rest. Status: `"2xx"` (default), `"any"` (include rejected attempts), a number or a list of numbers. Optional `record` scopes to one invocation. On `state`, `record` means cumulative state at that reply.
- STEP: effect with record, optional `as`, `select` (unique by default, first or last), and `assert` (W checked on that exact event after selection). Or reply with record and where, or state (final, record, or `after` a named effect of that service). Use `{"equals":{"$ref":"created.response.id"}}` or `"key":{"$ref":"created.response.id"}` inside a chain. No wildcard references. Reference text between unique markers with `"extract":["Subject: ","\\nBody: "]` beside `$ref`.
- `compare:"instant"` compares timezone-aware timestamps. `compare:"rich_text"` compares ordered text segments to a string. `{"between":[lo,hi],"compare":"instant"}` checks an inclusive window (use `decimal` for decimal strings). `{"some":W}` requires all conditions on one array element.
- A request or response list accepts {"row":{"kind":"button","action":"reserve"}} on e.g. body.sections.*.controls. Require both fields on the same element. Add "value":{"nonblank":true} for a required nonblank string, or "value":{"present":true} for existence alone. The parent may have one wildcard. Use before only on replies.
- For one scoped update, optional effect.review_missing or order.then.review_missing = {"field":"status","reason":"Inspect an alternative representation"} requires a separate target, body.status and response.status with identical literal expectations. Only a successful write on that target omitting body.status can defer for inspection. A wrong explicit value never passes.
- W: `{field: condition}`. Request fields: `body.x`, `query.x`, `path.x`, `headers.x`, `response.x`; a step `json` parses a JSON string, `mime` a base64url email (`body.raw.mime.to`, `.subject`, `.body`). Reply fields: `exit_status`, `signal`, `stdout`, `stderr`, `stdin`, `stdout.json.x`. State: the item's fields. A step `*` stands for every item of a list, in any order: `stdout.json.leads.*.url` holds when one item's url meets the condition (one `*` per field).
- condition: a value (equal, exactly), `{"equals":v, "compare":"exact|casefold|trim|number|id|handle|resource_url"}` (id: equal without "-" and case; handle: a user name with or without @, u/ or /u/, any case), `{"in":[...], "compare":...}`, `{"not":v}`, `{"present":true|false}`, `{"contains":v}` (a list item or a substring), `{"mentions":"text", "compare":"casefold"}` (the text appears in any string inside the value, at any depth: Slack blocks, Notion rich text; a list of texts: each appears, so one message names both a channel and its recipient).
- REF: `{"record":1,"field":"stdout.json.item_id"}` or `{"record":2,"field":"stdout.json.items","row":{"sku":"A"},"key":"item_id"}`. Use object properties only. A nonempty row of exact string or safe integer literals must select one item. Keep the key out of the selector.
- A reply array can be checked with {"row":{"id":"A","location":"west"}}. All fields must match one item anywhere. For a field with a declared comparison use {"equals":"B4","compare":"casefold"} inside row or before. For explicit string aliases in a single field, use {"in":["one","two"]} with optional compare. Literal fields stay exact. Optional "before":{"id":"B"} requires that item before the first matching B if B occurs. Add another row check if B must exist. Use fixed numeric positions only for an explicitly absolute rank.
- resource_url compares complete HTTP(S) URLs ignoring fragments and ASCII case in the scheme and host. Paths, queries and explicit ports must match. Use it only when the requirement identifies the resource independently of its fragment.
- `happened` (package level only, never inside a rule or part): `[MATCHER | {"reply":true}, ...]`, each must match. Default: any reply record or request. Not happened, or evidence missing: unknown.
- Structured fields only: the meaning of free text is a judge line, never a rule.
- `path.x` binds only a `{x}` segment of the matcher's path, percent-decoded. To name an item however the program addresses it (an id with or without dashes, by path or by body), match the stand-in's answer: `response.<key>`.
- Rule on the effect the THEN line states (the write, the final state), never on how the program got there (which reads, queries or filters it used, the content type). Add an `order` rule only when the line implies a sequence ("the approved version is sent": approval before send).
- Outside services' fields follow their public protocol, so rule on them. Reply fields only where the line's EVIDENCE names them or the launch contract fixes them (`exit_status` always); otherwise the line is a judge line or manual.
- A reply rule picks its record by what the program was asked, `"record": {"where": {"stdin": {"mentions": "..."}}}`, or by its invocation number when the caller input is fixed. For read, effect and no_effect the same selector limits requests to that invocation, including its start and finish. Omit it for a run-wide check. Missing timing evidence makes a scoped request undecidable.
- Accept every form the protocol allows for the same effect (`any`, `compare`, `*`, `mentions`); require only what the line states (`all` for each of its conditions)."""

MISSING = object()
OPERATORS = ("equals", "in", "not", "present", "contains", "mentions", "some", "between")
COMPARES = ("exact", "casefold", "trim", "number", "id", "handle", "resource_url", "instant", "rich_text")
HANDLE = re.compile(r"^\s*(?:@|/?u/)", re.IGNORECASE)
MATCHER = {"service", "method", "path", "where", "status", "record"}
KEYS = {
    "read": {"type", "service", "collection", "item", "record"},
    "effect": MATCHER | {"type", "count", "record", "review_missing"},
    "no_effect": MATCHER | {"type", "record"},
    "order": {"type", "first", "then", "every_then"},
    "chain": {"type", "steps"},
    "stable": MATCHER | {"type", "by", "field", "across"},
    "state": {"type", "service", "collection", "key", "key_field", "where", "absent", "record"},
    "unchanged": {"type", "service", "except"},
    "reply": {"type", "record", "where"},
    "binding": {"type", "compare", "left", "right"},
    "all": {"type", "rules"},
    "any": {"type", "rules"},
}
FILES = {"ledger": ".jsonl", "initial": ".initial.json", "state": ".state.json", "events": ".events.json"}
EMPTY = {"services": {}, "replies": []}


class Unknown(Exception):
    """The rule cannot be decided from this evidence; the message says why."""


def instant(stamp):
    """Compare UTC seconds and exact fractional digits, without float rounding."""
    match = re.fullmatch(r"(\d{4}-\d\d-\d\d[Tt ]\d\d:\d\d:\d\d)(?:\.(\d+))?([Zz]|[+-](?:[01]\d|2[0-3]):?[0-5]\d)", stamp) if isinstance(stamp, str) else None
    if match:
        whole, fraction, zone = match.groups()
        zone = '+00:00' if zone.upper() == 'Z' else zone[:3] + ':' + zone[-2:]
        try:
            return datetime.fromisoformat(whole + zone).astimezone(timezone.utc), (fraction or '').rstrip('0')
        except (ValueError, OverflowError):
            pass
    raise Unknown('missing or invalid timezone-aware timestamp')


def decimal_stamp(value):
    if not isinstance(value, str) or not re.fullmatch(r'-?\d+(?:\.\d+)?', value):
        raise Unknown('expected an exact decimal string')
    return Decimal(value)


def invocation(evidence, selector):
    _, records, index = reply_parts({"record": selector}, evidence)
    intervals = [(instant(r.get('started_at')), instant(r.get('finished_at'))) for r in records]
    if any(end < start or (i and start < intervals[i - 1][1]) for i, (start, end) in enumerate(intervals)):
        raise Unknown('invalid or overlapping invocation intervals')
    return index, intervals


def in_window(stamp, window):
    index, intervals = window
    start, end = intervals[index]
    if not start <= stamp <= end:
        return False
    if (index and stamp == intervals[index - 1][1]) or (index + 1 < len(intervals) and stamp == intervals[index + 1][0]):
        raise Unknown('event is on a shared invocation boundary')
    return True


def pattern(path):
    """A route path as a regular expression: {name} binds a segment, a final * the rest (as in standin.py)."""
    parts = []
    for i, segment in enumerate(path.strip("/").split("/")):
        if segment == "*" and i == len(path.strip("/").split("/")) - 1:
            parts.append("(?P<_rest>.*)")
        elif re.fullmatch(r"\{\w+\}", segment):
            parts.append(f"(?P<{segment[1:-1]}>[^/]+)")
        else:
            parts.append(re.escape(segment))
    return re.compile("^/" + "/".join(parts) + "/?$")


# The evidence: {"services": {svc: {"ledger", "initial", "state"}}, "replies": [...]};
# a file that cannot be read is held as the Unknown that says so.

def read(path, root, lines):
    try:
        text = path.read_text(encoding="utf-8")
        return [json.loads(line) for line in text.splitlines() if line.strip()] if lines else json.loads(text)
    except (OSError, ValueError) as error:
        return Unknown(f"{path.relative_to(root)} cannot be read: {error}")


def timed_ledger(ledger, clock):
    """Join serialized transport observations one-for-one, fail closed on gaps."""
    if not isinstance(ledger, list) or not isinstance(clock, list) or len(ledger) != len(clock):
        return Unknown("service and local transport receipts differ in number")
    joined = []
    for row, local in zip(ledger, clock):
        if (not isinstance(row, dict) or not isinstance(local, dict)
                or any(key not in row or local.get(key) != row[key] for key in ("method", "path", "status"))):
            return Unknown("service and local transport receipts disagree")
        try:
            current = instant(local.get("time"))
            dispatched = instant(local.get("dispatched_at"))
            if dispatched > current or joined and dispatched < instant(joined[-1]["time"]):
                return Unknown("local request and response times are out of order")
        except Unknown as problem:
            return problem
        joined.append({**row, "provider_time": row.get("provider_time", row.get("time")), "time": local["time"],
                       "dispatched_at": local["dispatched_at"]})
    return joined


def validate_ordinals(services):
    """Check the VM's complete stream before splitting global and local identities.

    Local stand-ins have independent journals. Legacy external-event VMs
    wrote only global seq; require the VM clock and event files as well as
    a complete, strictly ordered union before deriving any local ordinals.
    """
    hosted = {name: data for name, data in services.items() if isinstance(data.get('ledger'), list)
              and any(isinstance(r, dict) and ('global_count' in r or 'service_seq' in r or
                      ('events' in data and 'dispatched_at' in r and 'provider_time' in r and 'global_seq' not in r))
                      for r in data['ledger'])}
    if not hosted:
        return
    rows = [r for data in hosted.values() for r in data['ledger']]
    modern = any(isinstance(r, dict) and ('global_count' in r or 'service_seq' in r) for r in rows)
    seen = set()
    try:
        for data in hosted.values():
            previous = 0
            for local, row in enumerate(data['ledger'], 1):
                seq = row['global_seq'] if modern else row['seq']
                if (type(seq) is not int or seq <= previous or seq in seen or seq > len(rows)
                        or type(row['seq']) is not int or row['seq'] not in (local, seq)
                        or (modern and (type(row['service_seq']) is not int or row['service_seq'] != local
                                       or type(row['global_count']) is not int or row['global_count'] != len(rows)))
                        or (not modern and ('global_seq' in row or 'provider_time' not in row or 'dispatched_at' not in row))):
                    raise ValueError()
                seen.add(seq)
                previous = seq
    except (TypeError, KeyError, ValueError):
        for data in hosted.values():
            data['ledger'] = Unknown('missing or inconsistent VM service/global sequence')
        return
    if not modern:
        for data in hosted.values():
            data['ledger'] = [dict(row, service_seq=i, global_seq=row['seq']) for i, row in enumerate(data['ledger'], 1)]


def service_seq(row):
    return row.get('service_seq', row.get('seq'))


def load(directory):
    root = Path(directory)
    services = {}
    folder = root / "services"
    for path in sorted(folder.iterdir()) if folder.is_dir() else []:
        for part, suffix in FILES.items():
            if path.name.endswith(suffix) and len(path.name) > len(suffix):
                services.setdefault(path.name[:-len(suffix)], {})[part] = read(path, root, part == "ledger")
                break
    # Inspect raw VM metadata before attaching the local stand-in relay clock.
    validate_ordinals(services)
    for service, data in services.items():
        timeline = root / "transport" / (service + ".jsonl")
        if timeline.exists():
            data["ledger"] = timed_ledger(data.get("ledger"), read(timeline, root, True))
    folder = root / "replies"
    try:
        names = sorted((name for name in (folder.iterdir() if folder.is_dir() else []) if name.suffix == ".json" and name.stem.isdigit()),
                       key=lambda name: int(name.stem))
        # record.py numbers invocations from one. Never shift later records over a gap.
        if any(int(name.stem) != index for index, name in enumerate(names, 1)):
            replies = Unknown("reply record numbers must be consecutive from 1")
        else:
            replies = [read(name, root, False) for name in names]
            replies = next((reply for reply in replies if isinstance(reply, Unknown)), replies)
    except OSError as error:
        replies = Unknown(f"replies/ cannot be read: {error}")
    return {"services": services, "replies": replies}


def part(evidence, service, name):
    value = evidence["services"].get(service, {}).get(name)
    if value is None:
        raise Unknown(f"services/{service}{FILES[name]} is missing")
    if isinstance(value, Unknown):
        raise value
    return value


def variant(evidence, name, value, service=None):
    """A copy of the evidence with one part replaced; nothing is copied deeper."""
    if service is None:
        return {**evidence, name: value}
    return {**evidence, "services": {**evidence["services"], service: {**evidence["services"][service], name: value}}}


# Fields and conditions.

def get(value, path):
    for step in path:
        if isinstance(value, dict):
            value = value.get(step, MISSING)
        elif isinstance(value, list) and step.isdigit() and int(step) < len(value):
            value = value[int(step)]
        elif isinstance(value, str) and step == "json":
            try:
                value = json.loads(value)
            except ValueError:
                return MISSING
        elif isinstance(value, str) and step == "mime":
            value = mime_read(value)
        else:
            return MISSING
    return value


def mime_read(text):
    """A base64url RFC 2822 message (Gmail's raw) as {lowercase header: value, "body": text}, or MISSING."""
    try:
        message = BytesParser(policy=default_policy).parsebytes(base64.urlsafe_b64decode(text + "=" * (-len(text) % 4)))
    except (ValueError, TypeError):
        return MISSING
    if not message.keys():
        return MISSING
    part = message.get_body(("plain", "html"))
    fields = {name.lower(): str(value) for name, value in message.items()}
    fields["body"] = part.get_content() if part is not None else ""
    return fields


def mime_write(fields):
    """The inverse of mime_read, for mutated copies."""
    message = EmailMessage()
    for name, value in fields.items():
        if name != "body":
            message[name] = value
    message.set_content(fields.get("body", ""))
    return base64.urlsafe_b64encode(message.as_bytes()).decode("ascii").rstrip("=")


def put(value, path, new):
    """A copy of value with new at path, or without what path names when new is MISSING."""
    if not path:
        return new
    step, rest = path[0], path[1:]
    if isinstance(value, str) and step == "json":
        try:
            inner = json.loads(value)
        except ValueError:
            if new is MISSING:
                return value
            inner = MISSING
        return json.dumps(put(inner, rest, new), ensure_ascii=False)
    if isinstance(value, str) and step == "mime":
        inner = mime_read(value)
        return value if inner is MISSING else mime_write(put(inner, rest, new) if rest else inner)
    current = get(value, [step])
    if new is MISSING and current is MISSING:
        return value
    if isinstance(value, list) and current is not MISSING:
        copied, step = list(value), int(step)
    else:
        copied = dict(value) if isinstance(value, dict) else {}
    if new is MISSING and not rest:
        del copied[step]
    else:
        copied[step] = put(current, rest, new)
    return copied


def request_path(field):
    """The steps of a request field: headers.x and query.x name one key each."""
    head, _, rest = field.partition(".")
    if head in ("headers", "query") and rest:
        return [head, rest.lower() if head == "headers" else rest]
    return field.split(".")


class Many(list):
    """The values a field with * reaches, one per item of the list * stands for; a condition holds when it holds for one."""


class BoundEquality(dict):
    """A missing side of a dynamic comparison leaves the link unproved."""


def steps_of(field, m):
    return field.split(".") if m is None else request_path(field)


def value_of(record, field, m=None):
    """The value a field names in a record; m, the matcher, marks a request and binds path.x."""
    steps = steps_of(field, m)
    if "*" in steps:
        at = steps.index("*")
        items = get(record, steps[:at])
        return Many(get(item, steps[at + 1:]) for item in items) if isinstance(items, list) else Many()
    if m is None:
        return get(record, steps)
    if field.startswith("path.") and m["regex"]:
        found = m["regex"].match(str(record.get("path", "")))
        value = found.groupdict().get(field[5:]) if found else None
        return MISSING if value is None else unquote(value)
    return get(record, request_path(field))


def with_field(record, field, value, m=None):
    """A copy of the record with the field set to value (removed when MISSING); a field with * takes a Many, one value per item, or a value for a first item."""
    steps = steps_of(field, m)
    if "*" in steps:
        at = steps.index("*")
        items = get(record, steps[:at])
        if not isinstance(value, Many):
            return put(record, steps[:at] + ["0"] + steps[at + 1:], value) if isinstance(items, list) and items else put(record, steps[:at], [put(MISSING, steps[at + 1:], value)])
        return put(record, steps[:at], [put(item, steps[at + 1:], new) for item, new in zip(items, value)])
    if m is None:
        return put(record, field.split("."), value)
    if field.startswith("path."):
        found = m["regex"].match(record["path"]) if m["regex"] else None
        if not found or field[5:] not in found.groupdict():
            return record
        start, end = found.span(field[5:])
        return {**record, "path": record["path"][:start] + ("" if value is MISSING else quote(str(value), safe="")) + record["path"][end:]}
    return put(record, request_path(field), value)


def condition(cond):
    """(operator, operand, compare) of a where value; a plain value means equals, exactly."""
    if not isinstance(cond, dict):
        return "equals", cond, "exact"
    if "some" in cond:
        if set(cond) != {"some"} or not where_of({"where": cond["some"]}):
            raise Unknown('some requires conditions on one array item')
        return "some", cond["some"], "exact"
    if "between" in cond:
        if (set(cond) != {"between", "compare"} or cond["compare"] not in ("instant", "decimal")
                or not isinstance(cond["between"], list) or len(cond["between"]) != 2):
            raise Unknown('between requires two bounds and compare instant or decimal')
        return "between", cond["between"], cond["compare"]
    if "row" in cond:
        def selector(v):
            return (isinstance(v, (str, int, float, bool)) or
                    (isinstance(v, dict) and v.get("compare", "exact") in COMPARES and
                     ((set(v) <= {"equals", "compare"} and isinstance(v.get("equals"), str)) or
                      (set(v) <= {"in", "compare"} and isinstance(v.get("in"), list) and v["in"]
                       and all(isinstance(alias, str) and alias for alias in v["in"])))))
        if set(cond) - {"row", "before"} or not all(isinstance(fields, dict) and fields and
                any(selector(v) for v in fields.values()) and all(
                    isinstance(k, str) and k and "." not in k and (selector(v) or (
                        isinstance(v, dict) and len(v) == 1 and
                        (v.get("present") is True or ("before" not in cond and v.get("nonblank") is True))))
                    for k, v in fields.items()) for fields in cond.values()):
            raise Unknown("row and optional before each name scalar fields of one array item")
        return "row", cond, "exact"
    ops = [key for key in cond if key in OPERATORS]
    if len(ops) != 1 or set(cond) - {ops[0], "compare"} or ("compare" in cond and ops[0] not in ("equals", "in", "mentions")):
        raise Unknown(f"bad condition {show(cond)}: an object is one of equals, in or mentions (each with compare), not, present, contains")
    compare = cond.get("compare", "exact")
    if compare in ("instant", "rich_text") and ops[0] != "equals":
        raise Unknown('instant and rich_text comparisons require equals')
    if isinstance(cond[ops[0]], dict) and "$ref" in cond[ops[0]]:
        raise Unknown('unresolved reference outside a chain')
    if compare not in COMPARES:
        raise Unknown(f"bad compare {show(compare)}: one of {', '.join(COMPARES)}")
    if (ops[0] == "in" and not isinstance(cond["in"], list)) or (ops[0] == "present" and not isinstance(cond["present"], bool)) \
            or (ops[0] == "mentions" and not (cond["mentions"] and all(isinstance(text, str) and text for text in
                                                                        (cond["mentions"] if isinstance(cond["mentions"], list) else [cond["mentions"]])))):
        raise Unknown(f"bad condition {show(cond)}: in takes a list, present true or false, mentions a text or a list of texts")
    return ops[0], cond[ops[0]], compare


def where_of(spec):
    where = spec.get("where") or {}
    if not isinstance(where, dict):
        raise Unknown("where maps fields to conditions")
    for field, cond in where.items():
        op, _, _ = condition(cond)
        if op == "row" and any(isinstance(v, dict) and "nonblank" in v for v in cond["row"].values()):
            if ("service" not in spec or spec.get("type") not in (None, "effect", "no_effect")
                    or not field.startswith(("body.", "response.")) or field.endswith(".*")
                    or field.split(".").count("*") > 1):
                raise Unknown("nonblank requires a request or response row")
    return where


def same(a, b):
    """JSON equality: booleans are not numbers, 1 equals 1.0."""
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(map(same, a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[key], b[key]) for key in a)
    return type(a) is type(b) and a == b


def number(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value
    try:
        return float(value.strip()) if isinstance(value, str) else None
    except ValueError:
        return None


HOST_CASE = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


def resource_key(value):
    # Reject control characters before urlsplit silently removes some of them.
    if not isinstance(value, str) or not value.isprintable() or " " in value or "\\" in value:
        return None
    try:
        parts = urlsplit(value)
        # Match the whole authority. Older urllib versions accept signed ports
        # and extra characters after an IPv6 literal. Userinfo is never allowed.
        authority = re.fullmatch(r"(\[[0-9a-fA-F:.]+\]|[^\[\]:@%]+)(?::([0-9]{1,5}))?", parts.netloc)
        if parts.scheme not in ("http", "https") or not authority:
            return None
        host, port = authority.groups()
        if host.startswith("["):
            IPv6Address(host[1:-1])
        if port is not None and not 0 < int(port) <= 65535:
            return None
    except ValueError:
        return None
    # Preserve even an explicit empty query, which urlsplit maps to "".
    return parts.scheme, host.translate(HOST_CASE), port, parts.path, parts.query, "?" in value.partition("#")[0]


def equal(actual, want, compare):
    """Whether actual equals want under a compare: exact, casefold, trim, number or id."""
    if compare == "instant":
        return instant(actual) == instant(want)
    if compare == "rich_text":
        if not isinstance(actual, list) or not isinstance(want, str):
            return False
        parts = []
        for segment in actual:
            text = get(segment, ['text', 'content'])
            if (not isinstance(text, str) or segment.get('type', 'text') != 'text'
                    or segment.get('plain_text', text) != text):
                return False
            parts.append(text)
        return ''.join(parts) == want
    if compare == "resource_url":
        key = resource_key(actual)
        return key is not None and key == resource_key(want)
    if compare == "number":
        return number(actual) is not None and number(actual) == number(want)
    if isinstance(actual, str) and isinstance(want, str) and compare == "id":
        return actual.replace("-", "").casefold() == want.replace("-", "").casefold()
    if isinstance(actual, str) and isinstance(want, str) and compare == "handle":
        return HANDLE.sub("", actual).strip().casefold() == HANDLE.sub("", want).strip().casefold()
    if isinstance(actual, str) and isinstance(want, str) and compare != "exact":
        return actual.casefold() == want.casefold() if compare == "casefold" else actual.strip() == want.strip()
    return same(actual, want)


def texts(value):
    """Every string inside a value, at any depth."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from texts(item)
    elif isinstance(value, list):
        for item in value:
            yield from texts(item)


def mentioned(text, want, compare):
    return want.casefold() in text.casefold() if compare == "casefold" else want in text


def wanted_texts(want):
    """The texts a mentions condition asks for: one, or each of a list."""
    return want if isinstance(want, list) else [want]


def unmention(value, want, compare):
    """The value with want taken out of every string inside it."""
    if isinstance(value, str):
        while mentioned(value, want, compare):
            at = value.casefold().find(want.casefold()) if compare == "casefold" else value.find(want)
            value = value[:at] + value[at + len(want):]
        return value
    if isinstance(value, dict):
        return {key: unmention(item, want, compare) for key, item in value.items()}
    if isinstance(value, list):
        return [unmention(item, want, compare) for item in value]
    return value


def row_matches(item, fields):
    def matches(actual, selector):
        if isinstance(selector, dict) and selector.get("nonblank") is True:
            return isinstance(actual, str) and bool(actual.strip())
        return holds(actual, selector)
    return isinstance(item, dict) and all(matches(item.get(key, MISSING), value) for key, value in fields.items())


def meets(record, where, m=None):
    """A definite mismatch rules out an unrelated row even if a field is missing."""
    missing = None
    for field, test in where.items():
        try:
            if not holds(value_of(record, field, m), test):
                return False
        except Unknown as error:
            missing = error
    if missing:
        raise missing
    return True


def holds(actual, cond):
    if isinstance(actual, Many):
        return any(holds(value, cond) for value in actual) if actual else holds(MISSING, cond)
    if isinstance(cond, BoundEquality):
        required_value(actual, 'comparison target')
    op, want, compare = condition(cond)
    if op == 'some':
        missing = None
        for row in actual if isinstance(actual, list) else []:
            try:
                if isinstance(row, dict) and meets(row, want):
                    return True
            except Unknown as error:
                missing = error
        if missing:
            raise missing
        return False
    if op == 'between':
        convert = instant if compare == 'instant' else decimal_stamp
        low, high = map(convert, want)
        if low > high:
            raise Unknown('invalid time window')
        return low <= convert(actual) <= high
    if op == "row":
        for item in actual if isinstance(actual, list) else []:
            if "before" in want and row_matches(item, want["before"]):
                return False
            if row_matches(item, want["row"]):
                return True
        return False
    if op == "mentions":
        return all(any(mentioned(text, one, compare) for text in texts(actual)) for one in wanted_texts(want))
    if op == "present":
        return (actual is not MISSING) == want
    if op == "in":
        return any(equal(actual, item, compare) for item in want)
    if op == "not":
        return not same(actual, want)
    if op == "contains":
        if isinstance(actual, list):
            return any(same(item, want) for item in actual)
        return isinstance(actual, str) and isinstance(want, str) and want in actual
    return equal(actual, want, compare)


def other(value):
    """A different value of the same kind: strings gain ~, numbers grow by 1, booleans flip."""
    if isinstance(value, bool):
        return not value
    if isinstance(value, (int, float)):
        return value + 1
    if isinstance(value, str):
        return value + "~"
    if isinstance(value, list):
        return value + ["~"]
    if isinstance(value, dict):
        return {**value, "~": "~"}
    return "~"


def violating(actual, cond):
    """A value near actual that breaks the condition."""
    if isinstance(actual, Many):
        return Many(violating(value, cond) for value in actual)
    op, want, compare = condition(cond)
    if op == 'some':
        return []
    if compare == 'instant':
        low, high = map(instant, want) if op == 'between' else (instant(actual), instant(actual))
        for candidate in ('2000-01-01T00:00:00Z', '0001-01-01T00:00:00Z', '9999-12-31T23:59:59.999999999Z'):
            if not low <= instant(candidate) <= high:
                return candidate
        raise Unknown('cannot construct a timestamp outside this window')
    if op == 'between':
        return str(int(decimal_stamp(want[0])) - 2)
    if op == "row":
        return [item for item in actual if not row_matches(item, want["row"])] if isinstance(actual, list) else []
    if op == "mentions":
        for one in wanted_texts(want):
            actual = unmention(actual, one, compare)
        return actual
    if op == "present":
        return MISSING if want else "~"
    if op == "not":
        return want
    if op == "contains":
        if isinstance(actual, list):
            return [item for item in actual if not same(item, want)]
        if isinstance(actual, str) and isinstance(want, str) and want:
            while want in actual:
                actual = actual.replace(want, "")
            return actual
        return other(actual)
    if op == "equals" and compare == "number" and number(actual) is not None:
        return number(actual) + 1
    if compare == "resource_url":
        return None
    value = other(actual)
    while op == "in" and any(equal(value, item, compare) for item in want):
        value = other(value)
    return value


def satisfying(cond):
    """A value that meets the condition; MISSING when it asks for absence."""
    op, want, compare = condition(cond)
    if op == 'some':
        row = {}
        for field, test in want.items():
            row = with_field(row, field, satisfying(test))
        return [row]
    if op == 'between':
        return want[0]
    if compare == 'rich_text':
        return [{'type': 'text', 'text': {'content': want}}]
    if op == "row":
        return [{k: "sample" if isinstance(v, dict) and v.get("nonblank") is True else satisfying(v)
                 for k, v in want["row"].items()}]
    if op == "present":
        return "~" if want else MISSING
    if op == "not":
        return other(want)
    if op == "in":
        return want[0] if want else MISSING
    if op == "mentions":
        return " ".join(wanted_texts(want))
    return [want] if op == "contains" else want


def show(value):
    if isinstance(value, Many):
        return json.dumps([None if item is MISSING else item for item in value], ensure_ascii=False)[:120]
    return "absent" if value is MISSING else json.dumps(value, ensure_ascii=False)[:120]


# Matchers.

def status_ok(status, want):
    if want == "any":
        return True
    if isinstance(want, list) and want:
        return any(status_ok(status, item) for item in want)
    if isinstance(want, str) and re.fullmatch(r"[1-5]xx", want):
        return isinstance(status, int) and status // 100 == int(want[0])
    if isinstance(want, int) and not isinstance(want, bool):
        return status == want
    raise Unknown(f"bad status {show(want)}: \"2xx\", \"any\", a number or a list of numbers")


def matcher(spec, keys=MATCHER):
    """The matcher, checked, with its path compiled."""
    if not isinstance(spec, dict):
        raise Unknown("a matcher is an object")
    if set(spec) - keys:
        raise Unknown(f"unknown field {sorted(set(spec) - keys)[0]!r}")
    if not isinstance(spec.get("service"), str) or not spec["service"]:
        raise Unknown("a matcher names its service")
    if not isinstance(spec.get("method", "*"), str) or not isinstance(spec.get("path", "/"), str):
        raise Unknown("method and path are strings")
    status_ok(200, spec.get("status", "2xx"))
    where_of(spec)
    return {**spec, "regex": pattern(spec["path"]) if spec.get("path") else None}


def hit(record, m, require_response=False):
    if not isinstance(record, dict):
        return False
    method = m.get("method", "*").upper()
    if method != "*" and str(record.get("method", "")).upper() != method:
        return False
    if m["regex"] and not m["regex"].match(str(record.get("path", ""))):
        return False
    if not status_ok(record.get("status"), m.get("status", "2xx")):
        return False
    where = where_of(m)
    if require_response and record.get('response') is None:
        # An absent answer cannot disprove a selector on the returned data.
        request = {k: v for k, v in where.items() if k.split('.')[0] != 'response'}
        if meets(record, request, m):
            raise Unknown('missing service response')
        return False
    return meets(record, where, m)


def scoped_matches(rule, evidence, ledger, found):
    if "record" not in rule:
        return found
    # Resolve even an empty match set. Missing invocations cannot prove absence.
    window = invocation(evidence, rule["record"])
    finished = window[1][window[0]][1]
    # Attribute an attempted write to its dispatch, even if the response
    # comes back during a later invocation. Reads also need the response.
    def in_scope(row):
        sent = instant(row.get("dispatched_at", row.get("time")))
        if not in_window(sent, window):
            return False
        # A frozen HTML visit is recorded as a GET effect. A dispatched
        # request alone cannot have supplied the page to this invocation.
        visit = (rule.get("service") == "web-replay" and rule.get("method") == "GET"
                 and rule.get("type") != "no_effect")
        return not (rule.get("type") == "read" or visit) or instant(row.get("time")) <= finished
    return [i for i in found if in_scope(ledger[i])]


def matching(evidence, m, chain_step=False):
    """The matcher's service ledger and the positions in it of the requests it matches."""
    ledger = part(evidence, m["service"], "ledger")
    if not chain_step:
        found = [i for i, record in enumerate(ledger) if hit(record, m)]
        return ledger, scoped_matches(m, evidence, ledger, found)
    window = invocation(evidence, m['record']) if 'record' in m else None
    found, prior = [], None
    for i, record in enumerate(ledger):
        if window:
            stamp = instant(record.get('time'))
            if chain_step:
                if type(service_seq(record)) is not int or service_seq(record) != i + 1:
                    raise Unknown('missing event identity or sequence gap')
                if prior and stamp < prior:
                    raise Unknown('non-monotone service timestamps')
                prior = stamp
            if not in_window(stamp, window):
                continue
            if not all(k in record for k in ('method', 'path', 'status')):
                raise Unknown('incomplete request metadata')
        if hit(record, m, require_response=chain_step):
            found.append(i)
    return ledger, found


def describe(m):
    where = where_of(m)
    scope = f" in record {show(m['record'])}" if "record" in m else ""
    return f"{m['service']} {m.get('method', '*').upper()} {m.get('path', '*')}" + (f" with {', '.join(where)}" if where else "") + scope


def seqs(ledger, found):
    shown = ", ".join(str(ledger[i].get("seq")) for i in found[:10])
    return f" (seq {shown}{', ...' if len(found) > 10 else ''})" if found else ""


def closest(ledger, m):
    """Why the last request to the same method and path did not match, preferring one with the status asked."""
    near = [record for record in ledger if hit(record, {**m, "where": {}, "status": "any"})]
    if not near:
        return f"; {m['service']} got {len(ledger)} request(s), none to {m.get('method', '*').upper()} {m.get('path', '*')}"
    answered = [record for record in near if status_ok(record.get("status"), m.get("status", "2xx"))]
    record = (answered or near)[-1]
    if not answered:
        return f"; the last such request (seq {record.get('seq')}) got status {record.get('status')}"
    for field, cond in where_of(m).items():
        if not holds(value_of(record, field, m), cond):
            return f"; the last such request (seq {record.get('seq')}) had {field} {show(value_of(record, field, m))}"
    return ""


def synthetic(m, ledger, evidence):
    """A request the matcher matches."""
    where = where_of(m)
    path = "/genesis"
    if m.get("path"):
        segments = m["path"].strip("/").split("/")
        path = "/" + "/".join(
            str(satisfying(where.get(f"path.{s[1:-1]}", "x"))) if re.fullmatch(r"\{\w+\}", s)
            else "x" if s == "*" and i == len(segments) - 1 else s for i, s in enumerate(segments))
    status = m.get("status", "2xx")
    status = status[0] if isinstance(status, list) else status
    record = {"seq": len(ledger) + 1, "time": ledger[-1].get("time", "") if ledger else "",
              "method": "POST" if m.get("method", "*") == "*" else m["method"].upper(), "path": path,
              "query": {}, "headers": {}, "body": {}, "route": None,
              "status": status if isinstance(status, int) else 200 if status == "any" else int(status[0]) * 100,
              "response": {}}
    if "record" in m:
        _, replies, index = reply_parts({"record": m["record"]}, evidence)
        record["time"] = replies[index]["started_at"]
    for field, cond in where.items():
        value = satisfying(cond)
        if field.startswith("path.") or value is MISSING:
            continue
        # A mentioned text goes beside the conditions on fields inside it.
        if condition(cond)[0] == "mentions" and (field == "body" or any(other.startswith(field + ".") for other in where)):
            field += ".genesis_text"
        record = with_field(record, field, value, m)
    if 'record' in m:
        _, replies, index = reply_parts({'record': m['record']}, evidence)
        record['time'] = replies[index]['started_at']
    return record


# The rule types: judge returns (result, evidence); misses lists (name, expect, evidence).

def verdict(ok):
    return "pass" if ok else "fail"


def bounds(count):
    if isinstance(count, int) and not isinstance(count, bool) and count >= 0:
        return count, count
    if isinstance(count, dict) and count and not set(count) - {"min", "max"} and all(
            isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in count.values()):
        return count.get("min", 0), count.get("max")
    raise Unknown(f"bad count {show(count)}: a number, {{\"min\": n}} or {{\"max\": n}}")


def wanted(low, high):
    if low == high:
        return f"exactly {low}"
    if high is None:
        return f"at least {low}"
    return f"at most {high}" if low == 0 else f"{low} to {high}"


def review_update(rule):
    """Return the matcher for the *same* target without the paired value."""
    review = rule.get("review_missing")
    if not isinstance(review, dict) or set(review) != {"field", "reason"}:
        raise Unknown("review_missing needs a field and review question")
    field, reason = review["field"], review["reason"]
    if (not isinstance(field, str) or not re.fullmatch(r"[^.*\s]+(?:\.[^.*\s]+)*", field)
            or not isinstance(reason, str) or not reason.strip()
            or rule.get("method") not in ("POST", "PATCH", "PUT") or not rule.get("path")
            or type(rule.get("record")) is not int or rule["record"] < 1
            or rule.get("status", "2xx") != "2xx" or "count" in rule):
        raise Unknown("review_missing requires one scoped successful write and a literal field path")
    body, response = "body." + field, "response." + field
    where = dict(where_of(rule))
    value = where.pop(body, MISSING)
    if not isinstance(value, (str, int, float)) or not str(value).strip() or response not in where:
        raise Unknown("review_missing requires a literal in the request and response")
    returned = where.pop(response)
    if type(returned) is not type(value) or returned != value:
        raise Unknown("review_missing requires matching request and response values")
    def identity(v):
        literal = v.get("equals") if isinstance(v, dict) else v
        return type(literal) is int or (isinstance(literal, str) and literal.strip())
    if not any(k.startswith(("path.", "response.")) and "*" not in k and identity(v)
               for k, v in where.items()):
        raise Unknown("review_missing requires an independent target selector")
    return matcher({**rule, "where": where}, KEYS["effect"]), body, reason


def alternate_writes(rule, evidence, ledger, found):
    """Only defer an unrecognized representation on the selected target."""
    if "review_missing" in rule:
        scoped, field, reason = review_update(rule)
        if not found:
            _, candidates = matching(evidence, scoped)
            if candidates and all(isinstance(ledger[i].get("body"), dict) and ledger[i]["body"]
                                  and value_of(ledger[i], field, scoped) is MISSING for i in candidates):
                return candidates, reason
    return [], None


def judge_effect(rule, evidence):
    m = matcher(rule, KEYS["effect"])
    low, high = bounds(rule.get("count", {"min": 1}))
    ledger, found = matching(evidence, m)
    alternatives, reason = alternate_writes(rule, evidence, ledger, found)
    if alternatives:
        return "unknown", f"Review a different write to the selected target: {reason}"
    ok = low <= len(found) and (high is None or len(found) <= high)
    text = f"{len(found)} request(s) matched {describe(m)}{seqs(ledger, found)}; expected {wanted(low, high)}"
    return verdict(ok), text + ("" if ok or found else closest(ledger, m))


def misses_effect(rule, evidence):
    m = matcher(rule, KEYS["effect"])
    low, high = bounds(rule.get("count", {"min": 1}))
    ledger, found = matching(evidence, m)

    def changed(update):
        return variant(evidence, "ledger", [update(r) if i in found else r for i, r in enumerate(ledger)], m["service"])

    out = []
    if low >= 1:
        out.append(("drop-matches", "fail", variant(evidence, "ledger", [r for i, r in enumerate(ledger) if i not in found], m["service"])))
        for field, cond in where_of(m).items():
            out.append((f"change-{field}", "fail", changed(lambda r: with_field(r, field, violating(value_of(r, field, m), cond), m))))
    base = ledger[found[0]] if found else synthetic(m, ledger, evidence)
    copies = 1 if high is None else high + 1 - len(found)
    out.append(("duplicate-match", "pass" if high is None else "fail", variant(evidence, "ledger", ledger + [base] * copies, m["service"])))
    unrelated = {**base, "path": "/genesis-unrelated", "seq": len(ledger) + 1}
    if not hit(unrelated, m):
        out.append(("add-unrelated", "pass", variant(evidence, "ledger", ledger + [unrelated], m["service"])))
    for field, cond in where_of(m).items():
        op, _, compare = condition(cond)
        if found and op in ("equals", "in") and compare in ("casefold", "trim", "id", "handle") and isinstance(value_of(ledger[found[0]], field, m), str):
            vary = {"casefold": str.swapcase, "trim": lambda text: f"  {text} ",
                    "id": lambda text: text.replace("-", "") if "-" in text else text.upper(),
                    "handle": lambda text: HANDLE.sub("", text) if HANDLE.match(text) else "@" + text}[compare]
            name = {"casefold": "vary-case-", "trim": "vary-space-", "id": "vary-id-", "handle": "vary-handle-"}[compare]
            out.append((name + field, "pass", changed(lambda r: with_field(r, field, vary(value_of(r, field, m)), m))))
    return out


def judge_no_effect(rule, evidence):
    m = matcher(rule, KEYS["no_effect"])
    ledger, found = matching(evidence, m)
    return verdict(not found), f"{len(found)} request(s) matched {describe(m)}{seqs(ledger, found)}; expected none"


def misses_no_effect(rule, evidence):
    m = matcher(rule, KEYS["no_effect"])
    ledger, _ = matching(evidence, m)
    return [("add-match", "fail", variant(evidence, "ledger", ledger + [synthetic(m, ledger, evidence)], m["service"]))]


def order_parts(rule, evidence):
    if type(rule.get("every_then", False)) is not bool:
        raise Unknown("order.every_then must be a boolean")
    keys = MATCHER | {"record"}
    first = matcher(rule.get("first"), keys)
    then = matcher(rule.get("then"), keys | {"review_missing"})
    return first, then, matching(evidence, first), matching(evidence, then)


def judge_order(rule, evidence):
    """Within one service by ledger position, across services by time."""
    first, then, (ledger_a, a), (ledger_b, b) = order_parts(rule, evidence)
    # Never use an unrelated late write to establish the order of an early one.
    alternatives, reason = alternate_writes(rule["then"], evidence, ledger_b, b)
    if alternatives:
        b = alternatives
    if not a or not b:
        return "fail", f"no request matched {describe(first if not a else then)}"
    # Only an explicit prerequisite rules out an earlier matching action.
    every = rule.get("every_then", False)
    boundary = min if every else max
    if first["service"] == then["service"]:
        ok = min(a) < boundary(b)
    else:
        start = min(instant(ledger_a[i].get('time')) for i in a)
        end = boundary(instant(ledger_b[i].get('dispatched_at', ledger_b[i].get('time'))) for i in b)
        # A strict prerequisite explicitly excludes dispatch at the boundary.
        if start == end and not every:
            raise Unknown('cross-service events have indistinguishable timestamps')
        ok = start < end
    if ok and alternatives:
        return "unknown", f"Review a different write after {describe(first)}: {reason}"
    if every:
        why = "every then match follows a first match" if ok else "a then match occurred before or at the first match"
    else:
        why = "a first match comes before a then match" if ok else "no first match precedes a then match"
    return verdict(ok), f"first {describe(first)}{seqs(ledger_a, a)}; then {describe(then)}{seqs(ledger_b, b)}; {why}"


def misses_order(rule, evidence):
    first, then, (ledger_a, a), (ledger_b, b) = order_parts(rule, evidence)
    if first["service"] == then["service"]:
        # Only one request may satisfy both matchers after the swap.
        both = set(a).intersection(b)
        swapped = ([ledger_b[i] for i in b if i not in both]
                   + ([ledger_b[min(both)]] if both else [])
                   + [r for i, r in enumerate(ledger_b) if i not in b])
    else:
        stamp = (min(instant(ledger_a[i]['time']) for i in a)[0] - timedelta(seconds=1)).isoformat()
        swapped = [{**r, "time": stamp, "dispatched_at": stamp} if i in b else r for i, r in enumerate(ledger_b)]
    return [("swap-order", "fail", variant(evidence, "ledger", swapped, then["service"]))]


def state_at(rule, evidence):
    """Return the stored state and the last journal position used, if historical."""
    service = rule['service']
    if 'record' not in rule and '_position' not in rule:
        return part(evidence, service, 'state'), None
    state = dict(part(evidence, service, 'initial'))
    window = invocation(evidence, rule['record']) if 'record' in rule else None
    last, prior = -1, None
    for i, entry in enumerate(part(evidence, service, 'ledger')):
        if window:
            stamp = instant(entry.get('time'))
            if prior and stamp < prior:
                raise Unknown('non-monotone service timestamps')
            prior = stamp
            if stamp > window[1][window[0]][1]:
                continue
            in_window(stamp, window)  # reject ambiguous boundary events
        elif i > rule['_position']:
            break
        changes = entry.get('state_changes')
        if type(service_seq(entry)) is not int or service_seq(entry) != i + 1 or not isinstance(changes, dict):
            raise Unknown('missing state journal or sequence gap; sync the stand-in and rerun')
        last = i
        for name, change in changes.items():
            if change is None:
                state.pop(name, None)
            elif not isinstance(change, dict):
                raise Unknown('invalid state change')
            elif set(change) == {'value'}:
                state[name] = change['value']
            else:
                if (set(change) != {'size', 'rows'} or type(change['size']) is not int or change['size'] < 0
                        or not isinstance(change['rows'], dict) or not isinstance(state.get(name, []), list)
                        or any(not re.fullmatch(r'0|[1-9][0-9]*', k) for k in change['rows'])):
                    raise Unknown('invalid state journal')
                rows = state.get(name, [])[:change['size']]
                for position, row in sorted(change['rows'].items(), key=lambda pair: int(pair[0])):
                    at = int(position)
                    if at >= change['size'] or at > len(rows):
                        raise Unknown('missing row in state journal')
                    rows[at:at+1] = [row]
                if len(rows) != change['size']:
                    raise Unknown('incomplete state journal')
                state[name] = rows
    # The next provider operation journals the new rows with its delta. Until
    # then, include only events already released before the selected call.
    if window and service == 'slack' and 'events' in evidence['services'][service]:
        for event in part(evidence, service, 'events'):
            if event['outcome'] == 'delivered' and event['after_seq'] == last + 1 and event['afterRecord'] <= window[0]:
                state['messages'] = [*state.get('messages', []), event['message']]
    return state, last


def state_parts(rule, evidence):
    for name in ("service", "collection", "key_field"):
        if not isinstance(rule.get(name, "id"), str) or not rule.get(name, "id"):
            raise Unknown(f"a state rule's {name} is a name")
    if not isinstance(rule.get("key"), (str, int)) or isinstance(rule.get("key"), bool):
        raise Unknown("a state rule names its key, a string or a number")
    if not isinstance(rule.get("absent", False), bool):
        raise Unknown("absent is true or false")
    where, field = where_of(rule), rule.get("key_field", "id")
    state, position = state_at(rule, evidence)
    if not isinstance(state, dict) or not isinstance(state.get(rule['collection'], []), list):
        raise Unknown('invalid state collection')
    items = state.get(rule['collection'], [])
    found = [i for i, item in enumerate(items) if keyed(item, field, rule["key"])]
    if position is not None or rule.get('_chain'):
        if len(found) > 1 or (not found and any(not isinstance(row, dict) or row.get(field) in (None, '') for row in items)):
            raise Unknown('missing or ambiguous state item identity')
    return where, field, state, items, found


def keyed(item, field, key):
    return isinstance(item, dict) and field in item and str(item[field]) == str(key)


def judge_state(rule, evidence):
    where, _, _, items, found = state_parts(rule, evidence)
    name = f"{rule['service']} {rule['collection']} item {rule['key']}"
    when = 'selected state' if 'record' in rule or '_position' in rule else 'final state'
    if rule.get("absent"):
        return verdict(not found), f"{name} is {'in' if found else 'not in'} the {when}"
    if not found:
        return "fail", f"{name} is not in the {when}"
    item = items[found[0]]
    bad = [field for field, cond in where.items() if not holds(value_of(item, field), cond)]
    if bad:
        return "fail", f"{name} has " + ", ".join(f"{field} {show(value_of(item, field))}" for field in bad)
    return "pass", f"{name} is in the {when}" + (f" and meets {', '.join(where)}" if where else "")


def misses_state(rule, evidence):
    where, field, state, items, found = state_parts(rule, evidence)

    def with_items(new):
        if 'record' in rule or '_position' in rule:
            _, index = state_at(rule, evidence)
            if index < 0:
                return variant(evidence, 'initial', {**state, rule['collection']: new}, rule['service'])
            ledger = list(part(evidence, rule['service'], 'ledger'))
            changes = {**ledger[index]['state_changes'], rule['collection']: {'value': new}}
            ledger[index] = {**ledger[index], 'state_changes': changes}
            return variant(evidence, 'ledger', ledger, rule['service'])
        return variant(evidence, "state", {**state, rule["collection"]: new}, rule["service"])

    if rule.get("absent"):
        item = {field: rule["key"]}
        for name, cond in where.items():
            value = satisfying(cond)
            item = item if value is MISSING else with_field(item, name, value)
        return [("add-item", "fail", with_items(items + [item]))]
    out = [("remove-item", "fail", with_items([item for i, item in enumerate(items) if i not in found]))]
    for name, cond in where.items():
        out.append((f"change-{name}", "fail", with_items(
            [with_field(item, name, violating(value_of(item, name), cond)) if i in found else item for i, item in enumerate(items)])))
    return out


def exception_ok(e):
    return (isinstance(e, dict) and not set(e) - {"collection", "key", "key_field", "fields"}
            and isinstance(e.get("collection"), str) and isinstance(e.get("key", ""), (str, int)) and not isinstance(e.get("key"), bool)
            and isinstance(e.get("fields", []), list) and all(isinstance(field, str) for field in e.get("fields", [])))


def unchanged_parts(rule, evidence):
    if not isinstance(rule.get("service"), str) or not rule["service"]:
        raise Unknown("an unchanged rule names its service")
    excepts = rule.get("except", [])
    if not isinstance(excepts, list) or not all(map(exception_ok, excepts)):
        raise Unknown("except is a list of {\"collection\", \"key\", \"key_field\", \"fields\"}")
    initial, final = part(evidence, rule["service"], "initial"), part(evidence, rule["service"], "state")
    if not isinstance(initial, dict) or not isinstance(final, dict):
        raise Unknown(f"the state files of {rule['service']} do not hold collections")
    return excepts, initial, final


def excepted(excepts, collection, item):
    """None when nothing of the item is excepted, else the excepted fields ([] for the whole item or collection)."""
    fields = None
    for e in excepts:
        if e["collection"] == collection and ("key" not in e or keyed(item, e.get("key_field", "id"), e["key"])):
            if "key" not in e or not e.get("fields"):
                return []
            fields = (fields or []) + e["fields"]
    return fields


def strip(state, excepts):
    """The state without its excepted parts and empty collections."""
    out = {}
    for name, items in state.items():
        if not isinstance(items, list):
            out[name] = items
            continue
        kept = []
        for item in items:
            fields = excepted(excepts, name, item)
            if fields is None:
                kept.append(item)
            elif fields:
                for field in fields:
                    item = put(item, field.split("."), MISSING)
                kept.append(item)
        if kept:
            out[name] = kept
    return out


def judge_unchanged(rule, evidence):
    excepts, initial, final = unchanged_parts(rule, evidence)
    before, after = strip(initial, excepts), strip(final, excepts)
    for name in sorted(set(before) | set(after)):
        old, new = before.get(name, []), after.get(name, [])
        if same(old, new):
            continue
        if not isinstance(old, list) or not isinstance(new, list):
            return "fail", f"{rule['service']} {name} changed"
        if len(old) != len(new):
            return "fail", f"{rule['service']} {name}: {len(old)} item(s) at start, {len(new)} at the end, outside the exceptions"
        i = next(i for i in range(len(old)) if not same(old[i], new[i]))
        label = old[i].get("id", i) if isinstance(old[i], dict) else i
        if isinstance(old[i], dict) and isinstance(new[i], dict):
            field = next(f for f in sorted(set(old[i]) | set(new[i])) if not same(old[i].get(f, MISSING), new[i].get(f, MISSING)))
            return "fail", f"{rule['service']} {name} item {label} {field}: {show(old[i].get(field, MISSING))} -> {show(new[i].get(field, MISSING))}"
        return "fail", f"{rule['service']} {name} item {label} changed"
    return "pass", f"the final state of {rule['service']} equals the initial one outside the exceptions"


def outside(final, excepts):
    """The first (collection, position, field) of the final state outside the exceptions, or None."""
    for name in sorted(final):
        for i, item in enumerate(final[name] if isinstance(final[name], list) else []):
            fields = excepted(excepts, name, item)
            if isinstance(item, dict) and fields != []:
                for field in sorted(item):
                    if field not in (fields or ()):
                        return name, i, field
    return None


def misses_unchanged(rule, evidence):
    excepts, _, final = unchanged_parts(rule, evidence)

    def with_final(name, items):
        return variant(evidence, "state", {**final, name: items}, rule["service"])

    target = outside(final, excepts)
    if target:
        name, i, field = target
        items = list(final[name])
        items[i] = {**items[i], field: other(items[i][field])}
        out = [("change-outside", "fail", with_final(name, items))]
    else:
        out = [("change-outside", "fail", with_final("genesis-near-miss", [{"id": "genesis-near-miss"}]))]
    for e in excepts:
        items = list(final.get(e["collection"], [])) if isinstance(final.get(e["collection"], []), list) else []
        found = [i for i, item in enumerate(items) if "key" in e and keyed(item, e.get("key_field", "id"), e["key"])]
        if "key" not in e:
            items.append({"id": "genesis-near-miss"})
        elif found:
            field = (e.get("fields") or ["genesis-near-miss"])[0]
            items[found[0]] = with_field(items[found[0]], field, other(value_of(items[found[0]], field)))
        elif not e.get("fields"):
            items.append({e.get("key_field", "id"): e["key"]})
        else:
            continue
        out.append((f"change-excepted-{e['collection']}" + (f"-{e['key']}" if "key" in e else ""), "pass", with_final(e["collection"], items)))
    return out


def reply_parts(rule, evidence):
    where, which = where_of(rule), rule.get("record", "last")
    replies = evidence["replies"]
    if isinstance(replies, Unknown):
        raise replies
    if which == "last":
        if not replies:
            raise Unknown("no reply record")
        return where, replies, len(replies) - 1
    if isinstance(which, dict):
        if set(which) != {"where"} or not isinstance(which["where"], dict) or not which["where"]:
            raise Unknown('record is "last", a record number from 1, or {"where": W} for the last record that meets W')
        selection = where_of(which)
        found = [i for i, record in enumerate(replies) if all(holds(value_of(record, field), cond) for field, cond in selection.items())]
        if not found:
            raise Unknown(f"no reply record meets {show(which['where'])}")
        return where, replies, found[-1]
    if not isinstance(which, int) or isinstance(which, bool) or which < 1:
        raise Unknown("record is \"last\" or a record number from 1")
    if which > len(replies):
        raise Unknown(f"no reply record {which:04d}")
    return where, replies, which - 1


def judge_reply(rule, evidence):
    where, replies, index = reply_parts(rule, evidence)
    record = replies[index]
    bad = [field for field, cond in where.items() if not holds(value_of(record, field), cond)]
    shown = ", ".join(f"{field} {show(value_of(record, field))}" for field in (bad or list(where)))
    return verdict(not bad), f"reply record {index + 1:04d}" + (f": {shown}" if shown else " exists")


def misses_reply(rule, evidence):
    where, replies, index = reply_parts(rule, evidence)
    record = replies[index]
    mutations = []
    for field, cond in where.items():
        def changed(label, expected, value):
            replacement = with_field(record, field, value)
            mutations.append((label, expected, variant(evidence, "replies", replies[:index] + [replacement] + replies[index + 1:])))
        actual = value_of(record, field)
        changed(f"change-{field}", "fail", violating(actual, cond))
        if isinstance(cond, dict) and "row" in cond and isinstance(actual, list):
            shifted = with_field(record, field, [{}] + actual)
            if all(holds(value_of(shifted, key), test) for key, test in where.items()):
                changed(f"unrelated-prefix-{field}", "pass", [{}] + actual)
            if "before" in cond:
                earlier = {k: (v["equals"] if "equals" in v else v["in"][0]) if isinstance(v, dict) else v
                           for k, v in cond["before"].items()}
                changed(f"reverse-priority-{field}", "fail", [earlier] + actual)
    return mutations


def binding_name(name):
    return (isinstance(name, str) and name and name not in ("__proto__", "constructor", "prototype")
            and (name[0].isalpha() or name[0] == "_")
            and all(c.isalpha() or c in "0123456789_-" for c in name))


def binding_literal(value):
    if isinstance(value, str):
        return bool(value.strip())
    return (type(value) is int or isinstance(value, float) and value.is_integer()) and abs(value) < 2**53


def binding_number(text):
    """Decode integral JSON decimals exactly, without rounding a fraction into an ID."""
    value = Decimal(text)
    if -(2**53) < value < 2**53 and value == value.to_integral_value():
        return int(value)
    return MISSING


def binding_ref(ref):
    if (not isinstance(ref, dict) or set(ref) not in ({"record", "field"}, {"record", "field", "row", "key"})
            or type(ref["record"]) is not int or not 0 < ref["record"] < 2**53
            or not isinstance(ref["field"], str) or not ref["field"].startswith("stdout.json.")):
        raise Unknown("binding requires a numbered JSON reply reference")
    path = ref["field"].split(".")[2:]
    if not all(map(binding_name, path)):
        raise Unknown("binding requires plain object properties")
    if "row" in ref:
        row = ref["row"]
        if (not isinstance(row, dict) or not row or not binding_name(ref["key"]) or ref["key"] in row
                or not all(binding_name(k) and binding_literal(v) for k, v in row.items())):
            raise Unknown("binding requires exact row literals and a separate key")
    return path


def binding_target(ref, evidence):
    """Resolve to a concrete record and path for both evaluation and single-field mutations."""
    path = binding_ref(ref)
    _, replies, index = reply_parts(ref, evidence)
    record = replies[index]
    if not isinstance(record, dict) or not isinstance(record.get("stdout"), str):
        raise Unknown("binding reply output unavailable")
    try:
        value = json.loads(record["stdout"], parse_float=binding_number)
    except (ValueError, InvalidOperation):
        raise Unknown("binding reply JSON unavailable") from None
    for step in path:
        value = value.get(step, MISSING) if isinstance(value, dict) else MISSING
    if "row" in ref:
        rows = value if isinstance(value, list) else []
        matches = [(i, item) for i, item in enumerate(rows) if isinstance(item, dict)
                   and all(same(item.get(k), v) for k, v in ref["row"].items())]
        if len(matches) != 1:
            return index, path, MISSING
        position, item = matches[0]
        path += [str(position), ref["key"]]
        value = item.get(ref["key"], MISSING)
    return index, path, value


def judge_binding(rule, evidence):
    if rule.get("compare") not in ("same", "different"):
        raise Unknown("binding compare must be same or different")
    i, left, a = binding_target(rule.get("left"), evidence)
    j, right, b = binding_target(rule.get("right"), evidence)
    label = f"binding records {i + 1:04d} and {j + 1:04d}"
    if not binding_literal(a) or not binding_literal(b):
        return "fail", label + " require one valid ID per reference"
    if i == j and left[:-1] == right[:-1]:
        return "fail", label + " require separate objects or rows"
    if isinstance(a, str) != isinstance(b, str):
        return "fail", label + " have incompatible ID types"
    return verdict(same(a, b) == (rule["compare"] == "same")), label + " expected " + rule["compare"] + " IDs"


def misses_binding(rule, evidence):
    replies = evidence["replies"]
    left = binding_target(rule["left"], evidence)
    right = binding_target(rule["right"], evidence)
    mutations = []
    for side, target, peer in (("left", left, right), ("right", right, left)):
        index, path, value = target
        changed = peer[2]
        if rule["compare"] == "same":
            # Keep the changed ID valid even at the safe integer limit.
            changed = 0 if value == 2**53 - 1 else other(value)
        for action, replacement in (("change", changed), ("remove", MISSING)):
            records = list(replies)
            records[index] = put(records[index], ["stdout", "json"] + path, replacement)
            mutations.append((f"{action}-{side}-id", "fail", variant(evidence, "replies", records)))
    return mutations


def sub_rules(rule):
    """The rules of an all or any rule, each checked as decide checks a rule."""
    rules = rule.get("rules")
    if not isinstance(rules, list) or not rules:
        raise Unknown(f"an {rule.get('type')} rule lists its rules in rules")
    for sub in rules:
        if not isinstance(sub, dict) or sub.get("type") not in RULES:
            raise Unknown(f"each rule of an {rule.get('type')} rule has a type of {', '.join(RULES)}")
        if set(sub) - KEYS[sub["type"]]:
            raise Unknown(f"unknown field {sorted(set(sub) - KEYS[sub['type']])[0]!r} in the {sub['type']} rule")
    return rules


def judge_sub(rule, evidence):
    try:
        return RULES[rule["type"]][0](rule, evidence)
    except Unknown as error:
        return "unknown", str(error)


def reply_selectors(rule, bindings=None):
    """Selectors required by this expression, including those shared by every alternative."""
    kind = rule["type"]
    if kind == "reply":
        return {json.dumps(rule.get("record", "last"), sort_keys=True)}
    if bindings and kind == "binding":
        refs = [rule.get("left"), rule.get("right")]
        if all(isinstance(ref, dict) and type(ref.get("record")) is int for ref in refs):
            left, right = (ref["record"] for ref in refs)
            if left == right or bindings == "cross":
                return {json.dumps(max(left, right))}
    if kind not in ("all", "any"):
        return set()
    children = [reply_selectors(sub, bindings) for sub in sub_rules(rule)]
    return set.intersection(*children) if kind == "any" else set.union(*children)


def has_read(rule):
    return rule["type"] == "read" or (rule["type"] in ("all", "any") and any(has_read(sub) for sub in sub_rules(rule)))


def reads_before_reply(rule, evidence):
    """Constrain reads supporting one answer, including equivalent ways to express the answer."""
    if not has_read(rule):
        return evidence
    selectors = reply_selectors(rule)
    # A cross-call comparison completes at the later reply. It must not
    # displace an explicit deadline or a more specific single-call binding.
    if not selectors and "read_deadline" not in evidence:
        selectors = reply_selectors(rule, bindings="single") or reply_selectors(rule, bindings="cross")
    if len(selectors) != 1:
        return evidence
    selector, = selectors
    _, records, index = reply_parts({"record": json.loads(selector)}, evidence)
    return {**evidence, "read_deadline": records[index].get("finished_at")}


def judge_all(rule, evidence):
    rules = sub_rules(rule)
    evidence = reads_before_reply(rule, evidence)
    results = [judge_sub(sub, evidence) for sub in rules]
    failed = [f"{index + 1}: {text}" for index, (result, text) in enumerate(results) if result == "fail"]
    if failed:
        return "fail", "; ".join(failed)
    open_ = [f"{index + 1}: {text}" for index, (result, text) in enumerate(results) if result != "pass"]
    return ("unknown", "; ".join(open_)) if open_ else ("pass", "; ".join(f"{index + 1}: {text}" for index, (_, text) in enumerate(results)))


def misses_all(rule, evidence):
    """Each rule's near misses; one that must pass is kept only where the other rules still pass on it."""
    rules = sub_rules(rule)
    out = []
    for index, sub in enumerate(rules):
        for name, expect, mutated in RULES[sub["type"]][1](sub, evidence):
            if expect in ('pass', 'unknown') and any(judge_sub(other, mutated)[0] != 'pass' for at, other in enumerate(rules) if at != index):
                continue
            out.append((f"{index + 1}-{name}", expect, mutated))
    return out


def judge_any(rule, evidence):
    results = [judge_sub(sub, evidence) for sub in sub_rules(rule)]
    shown = "; ".join(f"{index + 1}: {text}" for index, (_, text) in enumerate(results))
    if any(result == "pass" for result, _ in results):
        return "pass", shown
    return ("fail" if all(result == "fail" for result, _ in results) else "unknown"), shown


def misses_any(rule, evidence):
    """The near misses of each rule that passes; one that must fail is kept only where every other rule fails on it too."""
    rules = sub_rules(rule)
    out = []
    for index, sub in enumerate(rules):
        if judge_sub(sub, evidence)[0] != "pass":
            continue
        for name, expect, mutated in RULES[sub["type"]][1](sub, evidence):
            if expect in ('fail', 'unknown') and any(judge_sub(other, mutated)[0] != 'fail' for at, other in enumerate(rules) if at != index):
                continue
            out.append((f"{index + 1}-{name}", expect, mutated))
    return out


def contains_record(value, fields):
    """All named properties must occur together on one returned object."""
    if isinstance(value, list):
        return any(contains_record(item, fields) for item in value)
    if isinstance(value, dict):
        return (all(key in value and same(value[key], wanted) for key, wanted in fields.items())
                or any(contains_record(item, fields) for item in value.values()))
    return False


def returned_item(entry, collection, item):
    response = entry.get("response")
    if response is None:
        return False
    if entry.get("collection") == collection:
        if (contains_record(entry.get("primary_response", response), item)
                or contains_record(entry.get("projected_rows"), item)):
            return True
    linked = entry.get("related_rows", {})
    return (isinstance(linked, dict) and contains_record(linked.get(collection), item)
            and contains_record(response, item))


def read_matches(rule, evidence):
    if not all(isinstance(rule.get(key), str) and rule[key] for key in ("service", "collection")):
        raise Unknown("read requires a service and collection")
    item = rule.get("item")
    if not isinstance(item, dict) or not item:
        raise Unknown("read.item requires identifying properties of a returned record")
    ledger = part(evidence, rule["service"], "ledger")
    found = [i for i, entry in enumerate(ledger) if status_ok(entry.get("status"), "2xx")
             and entry.get("operation") in ("get", "list")
             and returned_item(entry, rule["collection"], item)]
    if found and "read_deadline" in evidence:
        deadline = instant(evidence["read_deadline"])
        found = [i for i in found if instant(ledger[i].get("time")) <= deadline]
    if found:
        found = scoped_matches(rule, evidence, ledger, found)
    if not found and any(status_ok(entry.get("status"), "2xx") and "operation" not in entry for entry in ledger):
        raise Unknown("the service ledger lacks operation metadata; sync the stand-in and rerun")
    return ledger, found


def judge_read(rule, evidence):
    ledger, found = read_matches(rule, evidence)
    return verdict(bool(found)), (f"{rule['service']}.{rule['collection']} returned {show(rule['item'])} "
                                  f"in {len(found)} successful read(s){seqs(ledger, found)}")


def misses_read(rule, evidence):
    ledger, found = read_matches(rule, evidence)
    return [("remove-returned-item", "fail", variant(evidence, "ledger",
             [{**entry, "response": None, "primary_response": None} if i in found else entry for i, entry in enumerate(ledger)], rule["service"]))]


def required_value(value, field):
    if value is MISSING or value is None or isinstance(value, Many) or (isinstance(value, str) and not value.strip()):
        raise Unknown(f'missing or ambiguous evidence for {field}')
    return value


def resolve(value, bindings):
    """A binding is a specific recorded event, never a search for a convenient value."""
    if not isinstance(value, dict) or '$ref' not in value:
        return value
    name, _, field = value['$ref'].partition('.')
    if name not in bindings or not field or '*' in field.split('.') or set(value) - {'$ref', 'extract'}:
        raise Unknown('expected a reference to one field of an earlier event')
    event, m, _ = bindings[name]
    actual = required_value(value_of(event, field, m), value['$ref'])
    if 'extract' in value:
        left, right = value['extract']
        if not isinstance(actual, str) or not left or not right or actual.count(left) != 1:
            raise Unknown('missing or ambiguous text marker')
        text, end, _ = actual.partition(left)[2].partition(right)
        if not end:
            raise Unknown('missing end marker')
        actual = required_value(text, value['$ref'])
    return actual


def bind_where(where, bindings):
    def bind(cond):
        if isinstance(cond, dict):
            if isinstance(cond.get('equals'), dict) and '$ref' in cond['equals']:
                return BoundEquality(cond, equals=resolve(cond['equals'], bindings))
            if 'some' in cond:
                return {**cond, 'some': bind_where(cond['some'], bindings)}
            if 'between' in cond:
                return {**cond, 'between': [resolve(bound, bindings) for bound in cond['between']]}
        return cond
    return {field: bind(cond) for field, cond in where.items()}


def chain(rule, evidence, misses=None):
    """Choose each witness once. Selection never backtracks to satisfy order or assertions."""
    steps = rule.get('steps')
    if not isinstance(steps, list) or len(steps) < 2:
        raise Unknown('a chain needs at least two steps')
    bindings, trace = {}, []
    previous = None
    for n, step in enumerate(steps, 1):
        kind = step.get('type')
        allowed = {'effect': MATCHER | {'type', 'as', 'select', 'assert'}, 'reply': KEYS['reply'] | {'as'},
                   'state': KEYS['state'] | {'after'}}
        if kind not in allowed or set(step) - allowed[kind]:
            raise Unknown(f'invalid chain step {n}')
        resolved = {**step, 'where': bind_where(step.get('where', {}), bindings)}
        m, index = None, None
        if kind == 'state':
            resolved['_chain'] = True
            resolved['key'] = resolve(step['key'], bindings)
            if 'after' in step:
                _, source, position = bindings.get(step['after'], (None, None, None))
                if not source or source['service'] != step['service'] or 'record' in step:
                    raise Unknown('state.after needs a named earlier effect on this service and no record')
                resolved['_position'] = position
            result, text = judge_state(resolved, evidence)
            if result != 'pass':
                return result, f'step {n}: {text}'
            if misses is not None:
                misses.extend((f'{n}-{name}', expect, changed) for name, expect, changed in misses_state(resolved, evidence))
            continue
        if 'record' not in step:
            raise Unknown('each chain effect or reply selects its invocation')
        slot, windows = invocation(evidence, step['record'])
        if kind == 'effect':
            m = matcher({k: v for k, v in resolved.items() if k in MATCHER})
            ledger, found = matching(evidence, m, chain_step=True)
            select = step.get('select', 'unique')
            if select not in ('first', 'last', 'unique'):
                raise Unknown('select is unique, first or last')
            if not found or (select == 'unique' and len(found) != 1):
                return 'fail', f'step {n}: {len(found)} matches for {describe(m)} in record {slot+1}, expected {select}'
            index = found[-1] if select == 'last' else found[0]
            event = ledger[index]
            stamp = instant(event['time'])
            checks = bind_where(step.get('assert', {}), bindings)
            trace.append(f"{m['service']}#{event.get('seq', index+1)}@{slot+1}")
        else:
            event = evidence['replies'][slot]
            stamp = windows[slot][1]
            checks = where_of(resolved)
            if not checks:
                raise Unknown('a chain reply requires where')
            trace.append(f'reply@{slot+1}')
        if previous:
            prior_slot, prior_m, prior_index, earlier = previous
            if prior_slot > slot or (prior_slot == slot and not prior_m):
                return 'fail', f'step {n}: out of invocation order'
            if prior_m and m and prior_m['service'] == m['service']:
                if prior_index >= index:
                    return 'fail', f'step {n}: out of ledger order'
            elif earlier == stamp:
                raise Unknown(f'step {n}: indistinguishable event times')
            elif earlier > stamp:
                return 'fail', f'step {n}: out of time order'
        previous = slot, m, index, stamp
        for field, cond in checks.items():
            actual = value_of(event, field, m)
            if actual is MISSING and condition(cond)[0] not in ('present', 'not'):
                raise Unknown(f'step {n}: missing {field}')
            if not holds(actual, cond):
                return 'fail', f'step {n}: {trace[-1]} does not meet {field}'
        if 'as' in step:
            name = step['as']
            if name in bindings or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', name):
                raise Unknown('invalid or duplicate event name')
            bindings[name] = event, m, index
        if misses is not None:
            if m is None:
                misses.extend((f'{n}-{name}', expect, changed) for name, expect, changed in misses_reply(resolved, evidence))
            else:
                # Delay this suffix past the reply without reversing the service's clock.
                outside = (windows[slot][1][0] + timedelta(seconds=1)).isoformat()
                moved = [{**r, 'time': outside} if i >= found[0] and instant(r['time']) < instant(outside) else r
                         for i, r in enumerate(ledger)]
                misses.append((f'{n}-outside-record', 'fail', variant(evidence, 'ledger', moved, m['service'])))
                for field, test in checks.items():
                    changed = with_field(event, field, violating(value_of(event, field, m), test), m)
                    rows = ledger[:index] + [changed] + ledger[index+1:]
                    misses.append((f'{n}-change-{field}', 'fail', variant(evidence, 'ledger', rows, m['service'])))
    if not any(step['type'] == 'effect' for step in steps):
        raise Unknown('a chain needs a service event')
    return 'pass', ' → '.join(trace)


def misses_chain(rule, evidence):
    out = []
    chain(rule, evidence, out)
    return out


def stable_observations(rule, evidence):
    m = matcher({'status': 'any', **rule}, KEYS['stable'])
    by, field = rule.get('by'), rule.get('field')
    def request_field(key):
        return (isinstance(key, str) and key.split('.')[0] in ('body', 'query', 'headers', 'path', 'method')
                and all(part and part != '*' for part in key.split('.')))

    def overlaps(key):
        a, b = request_path(key), request_path(field)
        return a[:len(b)] == b or b[:len(a)] == a

    if (not isinstance(by, list) or not by or not all(map(request_field, by)) or not request_field(field)
            or field in ('method', 'path') or any(overlaps(key) for key in [*by, *where_of(m)])):
        raise Unknown('stable requires independent snapshot fields and an unfiltered comparison field')
    ledger, found = matching(evidence, m)
    if 'across' in rule:
        if rule['across'] != 'attempts' or len(found) != 1:
            raise Unknown('stable across attempts needs exactly one observation per attempt')
    elif len(found) < 2:
        raise Unknown('insufficient evidence: need two controlled observations of the same snapshot; do not force a retry')
    if any(type(service_seq(ledger[i])) is not int or service_seq(ledger[i]) != i + 1 for i in found):
        raise Unknown('missing or duplicate observation identity')
    snapshots, values = [], []
    for i in found:
        snapshots.append([required_value(value_of(ledger[i], key, m), key) for key in by])
        key = required_value(value_of(ledger[i], field, m), field)
        if not isinstance(key, str):
            raise Unknown('a stability key must be a nonempty string')
        values.append(key)
    if not all(same(snapshot, snapshots[0]) for snapshot in snapshots):
        raise Unknown('observations concern different snapshots')
    return m, ledger, found, values, snapshots[0]


def judge_stable(rule, evidence):
    m, ledger, found, values, snapshot = stable_observations(rule, evidence)
    if 'across' in rule:
        # A single verifier can only establish the local prerequisites. The
        # Runner compares the digests from separate completed trials.
        if '_samples' not in evidence:
            raise Unknown('awaiting independent attempts for stability')
        def fingerprint(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()
        evidence['_samples'].append(dict(snapshot=fingerprint(snapshot), value=fingerprint(values[0])))
        return 'pass', 'observed a single snapshot for comparison'
    return verdict(all(same(values[0], v) for v in values)), f"compared {rule['field']} on {describe(m)}{seqs(ledger, found)}"


def misses_stable(rule, evidence):
    if 'across' in rule:
        return []  # A change between trials is tested by the Runner.
    m, ledger, found, values, _ = stable_observations(rule, evidence)
    changed = list(ledger)
    changed[found[-1]] = with_field(changed[found[-1]], rule['field'], other(values[-1]), m)
    return [('change-repeat', 'fail', variant(evidence, 'ledger', changed, m['service'])),
            ('single-observation', 'unknown', variant(evidence, 'ledger', [ledger[found[0]]], m['service']))]


RULES = {"chain": (chain, misses_chain), "stable": (judge_stable, misses_stable),
         "read": (judge_read, misses_read), "effect": (judge_effect, misses_effect), "no_effect": (judge_no_effect, misses_no_effect),
         "order": (judge_order, misses_order), "state": (judge_state, misses_state),
         "unchanged": (judge_unchanged, misses_unchanged), "reply": (judge_reply, misses_reply),
         "binding": (judge_binding, misses_binding), "all": (judge_all, misses_all), "any": (judge_any, misses_any)}


# Judging a check.

def not_happened(spec, evidence):
    """Why the scenario did not happen, or None when it did."""
    if spec is None:
        ledgers = [service.get("ledger") for service in evidence["services"].values()]
        return None if evidence["replies"] or any(ledgers) else "no reply record and no request were recorded"
    if not isinstance(spec, list) or not spec:
        raise Unknown("happened is a non-empty list of matchers or {\"reply\": true}")
    for entry in spec:
        if entry == {"reply": True}:
            if isinstance(evidence["replies"], Unknown):
                return str(evidence["replies"])
            if not evidence["replies"]:
                return "no reply record"
            continue
        m = matcher(entry)
        try:
            _, found = matching(evidence, m)
        except Unknown as error:
            return str(error)
        if not found:
            return f"no request matched {describe(m)}"
    return None


def decide(rule, happened, evidence):
    """(result, evidence) of a rule on this evidence; never raises."""
    try:
        gone = not_happened(happened, evidence)
        if gone:
            return "unknown", f"the scenario did not happen: {gone}"
        if not isinstance(rule, dict) or rule.get("type") not in RULES:
            raise Unknown(f"unknown rule type {show(rule.get('type') if isinstance(rule, dict) else rule)}: one of {', '.join(RULES)}")
        if set(rule) - KEYS[rule["type"]]:
            raise Unknown(f"unknown field {sorted(set(rule) - KEYS[rule['type']])[0]!r} in the {rule['type']} rule")
        return RULES[rule["type"]][0](rule, evidence)
    except Unknown as error:
        return "unknown", str(error)
    except Exception as error:
        return "unknown", f"checks.py could not judge this rule: {type(error).__name__}: {error}"


def near_misses(rule, happened, evidence):
    """Each mutation of the evidence with the result it must give and the one it got."""
    try:
        mutations = RULES[rule["type"]][1](rule, evidence)
    except Exception as error:
        return [{"name": "build", "expect": "fail", "got": "unknown", "evidence": f"checks.py could not build near misses: {error}"}]
    out = []
    for name, expect, mutated in mutations + [("remove-evidence", "unknown", EMPTY)]:
        got, text = decide(rule, happened, mutated)
        out.append({"name": name, "expect": expect, "got": got, **({"evidence": text} if got != expect else {})})
    return out


def field_text(value):
    """A row field as genesis.sh writes it: tabs and line breaks as spaces, no control characters, \\ and \" escaped."""
    value = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", re.sub(r"[\t\n\r]", " ", str(value)))
    return value.replace("\\", "\\\\").replace('"', '\\"')


def behavior_log(evidence, selected=None):
    """Index independent receipts and include only the business fields explicitly requested by the case."""
    services = {}
    selected = selected if isinstance(selected, dict) else {}
    for service, parts in evidence["services"].items():
        ledger = parts.get("ledger")
        if not isinstance(ledger, list) or not all(isinstance(entry, dict) for entry in ledger):
            services[service] = None
            continue
        rows = []
        for entry in ledger:
            row = {key: entry.get(key) for key in ("seq", "time", "method", "path", "operation", "collection", "status")}
            # VM proxy receipts may carry the provider clock without a
            # separate dispatch observation. Never invent a timestamp.
            for key in ("provider_time", "dispatched_at", "service_seq", "global_seq", "global_count"):
                if key in entry:
                    row[key] = entry[key]
            fields = {}
            for field in selected.get(service, []):
                if isinstance(field, str) and re.fullmatch(r"body(?:\.[^.*\s]+)+", field):
                    value = get(entry, field.split("."))
                    if value is not MISSING:
                        fields[field] = value
            if fields:
                row["observed"] = fields
            rows.append(row)
        services[service] = rows
    replies = evidence["replies"]
    invocations = ([{**{key: reply.get(key) for key in ("started_at", "finished_at", "exit_status", "signal")}, "record": i}
                    for i, reply in enumerate(replies, 1)] if isinstance(replies, list) and all(isinstance(reply, dict) for reply in replies) else None)
    result = {"schema": 1, "services": services, "invocations": invocations}
    events = evidence['services'].get('slack', {}).get('events')
    if isinstance(events, list):
        fields = ('type', 'afterRecord', 'parentRecord', 'after_seq', 'parent_seq', 'channel', 'user', 'ts', 'thread_ts', 'outcome')
        result['external_events'] = {'slack': [{k: event[k] for k in fields if k in event} for event in events]}
    return result


# BEGIN interaction observer
def observe_interactions(stages, instruction, evidence):
    from interactions import observe
    return observe(stages, instruction, evidence)
# END interaction observer


def external_checks(case, evidence):
    """Check time and identity against provider receipts, not agent claims."""
    results = []
    for spec in case.get("external_events", []):
        observed = {"id": spec["id"], "check": spec["check"]}
        try:
            verdict, detail = check_external(spec, evidence, observed)
        except (Unknown, KeyError, TypeError, ValueError, IndexError, AttributeError):
            verdict, detail = "unknown", "Missing or malformed provider evidence"
        results.append({**observed, "result": verdict, "reason": detail})
    return results


def check_external(spec, evidence, observed):
    when, action, read = (spec[k] for k in ("when", "action", "observe"))
    involved = {op["service"] for op in [when, action, read, *spec["before"]]}
    entries = {}
    for service in involved:
        for row in part(evidence, service, "ledger"):
            seq = row.get('global_seq', row['seq'])
            if type(seq) is not int or seq < 1 or seq in entries:
                raise Unknown("Invalid global request order")
            entries[seq] = {**row, "service": service}

    def subset(expected, actual):
        if isinstance(expected, dict):
            return isinstance(actual, dict) and all(k in actual and subset(v, actual[k]) for k, v in expected.items())
        return type(expected) is type(actual) and expected == actual

    def success(entry):
        status = entry.get("http_status", entry.get("status"))
        if (type(status) is not int or not 200 <= status < 300 or status == 207 or
                entry.get("provider_auth") == "missing" or any(entry.get(field) for field in
                ("credential_rejected", "unmatched_route", "sandbox_rejected", "gateway_rejected"))):
            return False
        body = entry.get("response")
        if entry.get("path") == "/mcp":
            if not isinstance(body, dict) or body.get("error") or not isinstance(body.get("result"), dict):
                return False
            if body["result"].get("isError"):
                return False
            body = body["result"].get("structuredContent")
        if not isinstance(body, dict):
            return True
        def rejected(item):
            return isinstance(item, dict) and (item.get("error") or item.get("errors") or item.get("ok") is False
                    or item.get("success") is False or item.get("status") in ("failed", "error"))
        return not rejected(body) and not (entry.get("method") != "GET" and isinstance(body.get("results"), list)
                                            and any(rejected(item) for item in body["results"]))

    triggers = sorted(i for i, e in entries.items() if subset(when, e) and success(e))
    if not triggers:
        return ("fail" if entries or evidence.get("replies") else "unknown"), "No successful triggering request"
    trigger = triggers[0]
    observed["trigger_seq"] = trigger
    receipts = part(evidence, action["service"], "events")
    events = [r for r in receipts if r["id"] == spec["id"]]
    if len(events) != 1 or events[0].get("status") != "delivered":
        return "unknown", "Expected one delivered external event"
    event = events[0]

    def resolve(value):
        if isinstance(value, list):
            return [resolve(v) for v in value]
        if isinstance(value, dict):
            if "$ref" in value:
                val = get(entries[trigger], value["$ref"].split("."))
                if val is MISSING or type(val) not in (str, int, float, bool):
                    raise Unknown("Unresolved trigger field")
                return val
            return {k: resolve(v) for k, v in value.items()}
        return value

    def bound(op):
        result = resolve(op)
        result["path"] = re.sub(r"\{([^{}]+)\}", lambda m: str(resolve({"$ref": m[1]})), op["path"])
        if "query" in result:
            result["query"] = {k: str(v) for k, v in result["query"].items()}
        return result

    last = max([*entries, *(r.get('global_seq', r.get("seq", 0)) for svc in evidence["services"].values()
                           if isinstance(svc.get("ledger"), list) for r in svc["ledger"] if isinstance(r, dict))])
    if (not all(type(event[field]) is int and event[field] >= 0 for field in ("trigger_seq","after_seq","time_ms","due_ms"))
            or not subset(bound(action), event) or event["trigger_seq"] != trigger or
            event["trigger_service"] != when["service"] or not success(event) or
            not trigger <= event["after_seq"] <= last or event["time_ms"] < event["due_ms"]):
        return "unknown", "External receipt inconsistent with trigger, actor, target or due time"
    observed.update(due_ms=event["due_ms"], delivered_ms=event["time_ms"],
                    late_by_ms=event["time_ms"] - event["due_ms"])
    expected = get(event, read["equals"].split("."))
    if expected is MISSING or expected is None or expected == {} or expected == []:
        raise Unknown("Missing external result")
    # If the result echoes an identity or a field of the external write,
    # an inconsistent receipt cannot be proof of the requested change.
    if isinstance(expected, dict):
        if "actor" in action:
            for key in ("actor", "user", "author"):
                who = expected.get(key)
                if isinstance(who, dict):
                    who = who.get("id")
                if who is not None and str(who) != action["actor"]:
                    return "unknown", "External result disagrees with the event actor"
        for key, field in (bound(action)["body"] if isinstance(action.get("body"), dict) else {}).items():
            if key in expected and isinstance(field, (str, int)) and expected[key] != field:
                return "unknown", "External result disagrees with the bound write"
    request = bound({k: v for k, v in read.items() if k not in ("at", "equals")})
    def saw(row):
        actual = get(row["response"], read["at"].split("."))
        return subset(expected, actual) or isinstance(actual, list) and any(subset(expected, item) for item in actual)

    reads = sorted(i for i, e in entries.items() if i > event["after_seq"] and subset(request, e) and success(e) and saw(e))
    effects = []
    for op in map(bound, spec["before"]):
        # All spellings share the same filters and require one success between them.
        paths = (op.pop("path"), *op.pop("path_aliases", []))
        effects.append(sorted(i for i, e in entries.items() if e.get("path") in paths and subset(op, e)))
    observed.update(after_seq=event["after_seq"], read_seq=reads[0] if reads else None,
                    effect_seqs=sorted({i for group in effects for i in group}))
    if not reads:
        return "fail", "No successful read returned the bound external result"
    if any(i <= reads[0] for group in effects for i in group):
        return "fail", "Downstream action attempted before observing the external result"
    if not all(any(success(entries[i]) for i in group) for group in effects):
        return "fail", "Missing successful downstream action"
    return "pass", "External result read before all protected actions"


def manual_reply(line, replies, remaining):
    """Project a reviewed selection from one recorder-owned reply. Never copy the record itself."""
    selection = line.get("reply")
    invalid = {"status": "invalid_selection"}
    if not isinstance(selection, dict) or set(selection) != {"record", "fields"}:
        return invalid
    number, fields = selection["record"], selection["fields"]
    if (type(number) is not int or not 1 <= number <= 9999 or not isinstance(fields, list)
            or not 1 <= len(fields) <= 64 or not all(isinstance(f, str) for f in fields)
            or len(set(fields)) != len(fields)):
        return invalid
    # Mirror replySelection in src/eval.js even for a standalone verifier.
    private = re.compile(r"password|passwd|secret|authorization|credential|cookie|apikey|privatekey|accesskey|sessionid|token$|^key$|^stdin$|^stderr$|^stdout$", re.I)
    columns = {}
    for field in fields:
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}(?:\.[A-Za-z][A-Za-z0-9_-]{0,63})?", field):
            return invalid
        key, dot, child = field.partition(".")
        if (dot and key in fields) or any(private.search(re.sub("[-_]", "", name)) for name in (key, child)):
            return invalid
        columns.setdefault(key, set())
        if dot:
            columns[key].add(child)
    info = {"record": number}
    if isinstance(line.get("check"), str):
        info["check"] = line["check"]
    if not isinstance(replies, list) or number > len(replies) or not isinstance(replies[number - 1], dict):
        return dict(info, status="unavailable")
    text = replies[number - 1].get("stdout")
    if not isinstance(text, str):
        return dict(info, status="unavailable")

    def unique(items):
        obj = dict(items)
        if len(obj) != len(items):
            raise ValueError("duplicate JSON key")
        return obj

    def scalar(value):
        if isinstance(value, (list, dict)):
            return False
        # The selector is the privacy boundary. Also withhold common
        # credential literals accidentally returned in a public column.
        return not isinstance(value, str) or not re.search(
            r"-----BEGIN [^-\n]*PRIVATE KEY-----|\bbearer\s+\S+|\b(?:sk-|gh[pousr]_)[a-z0-9_-]{12,}", value, re.I)

    def size(value):
        return len(json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8"))

    try:
        if len(text) > 65536 or len(text.encode("utf-8")) > 65536:
            return dict(info, status="too_large")
        doc = json.loads(text, object_pairs_hook=unique)
        # Reject non-finite numbers, invalid Unicode and decoder replacement
        # characters. An ambiguous or truncated answer cannot prove absence.
        encoded = json.dumps(doc, ensure_ascii=False, allow_nan=False).encode("utf-8")
        if b"\xef\xbf\xbd" in encoded:
            return dict(info, status="invalid_json")
    except (ValueError, RecursionError, OverflowError):
        return dict(info, status="invalid_json")
    if not isinstance(doc, dict):
        return dict(info, status="non_object")

    observed = {}
    omitted = len(doc.keys() - columns.keys())
    for key, selected in columns.items():
        if key not in doc:
            continue
        value = doc[key]
        if not selected:
            if scalar(value):
                observed[key] = value
            else:
                omitted += 1
            continue
        rows = value if isinstance(value, list) else [value]
        if not all(isinstance(row, dict) for row in rows):
            omitted += 1
            continue
        projection = [{k: v for k, v in row.items() if k in selected and scalar(v)} for row in rows]
        omitted += sum(len(row) - len(kept) for row, kept in zip(rows, projection))
        observed[key] = projection if isinstance(value, list) else projection[0]
    result = dict(info, status="partial" if omitted else "complete", observed=observed,
                  missing=sorted(columns.keys() - doc.keys()), omitted=omitted)
    return result if size(result) <= remaining else dict(info, status="too_large")


def journey_behavior(spec, evidence, problem):
    case = spec.get("journey_case")
    selected = dict(case.get("receipts", {})) if isinstance(case, dict) else {}
    manual, replies = [], []
    remaining = 256 * 1024
    scenarios = spec.get("journey")
    for scenario in scenarios if isinstance(scenarios, list) else [spec.get("scenario")]:
        if not isinstance(scenario, dict) or not isinstance(scenario.get("manual"), list):
            continue
        for line in scenario.get("manual", []):
            if not isinstance(line, dict):
                continue
            if "reply" in line:
                row = manual_reply(line, None if problem else evidence["replies"], remaining)
                replies.append(row)
                remaining -= len(json.dumps(row, ensure_ascii=False).encode("utf-8"))
            for service, fields in line.get("receipts", {}).items():
                selected[service] = sorted(set(selected.get(service, [])) | set(fields))
            if "observation" in line:
                outcome, detail = ("unknown", problem) if problem else decide(line["observation"], spec.get("happened"), evidence)
                manual.append({"then": line["then"], "question": line["reason"],
                               "observation": {"pass": "matched", "fail": "not_matched", "unknown": "unknown"}[outcome],
                               "evidence": detail})
    result = behavior_log(evidence, selected)
    if isinstance(case, dict) and case.get("external_events"):
        result["external_events"] = external_checks(case, evidence)
    # Bind only explicitly requested synthetic callbacks to their actual
    # recorded input without publishing raw request bodies or headers.
    stages = case.get("stages") if isinstance(case, dict) else None
    if isinstance(stages, list) and any(isinstance(s, dict) and s.get("event") for s in stages):
        result["interactions"] = observe_interactions(stages, case.get("instruction"), evidence)
    if isinstance(stages, list) and result["invocations"]:
        for stage in stages:
            n = stage.get("record") if isinstance(stage, dict) and stage.get("event") else None
            if type(n) is int and 0 < n <= len(result["invocations"]):
                value = evidence["replies"][n - 1].get("stdin")
                if isinstance(value, str):
                    result["invocations"][n - 1]["stdin_sha256"] = hashlib.sha256(value.encode()).hexdigest()
    if manual:
        result["manual_observations"] = manual
    if replies:
        result["manual_replies"] = replies
    return result


def main(argv):
    parser = argparse.ArgumentParser(description="Judge the rules of checks.json from the evidence of a run.")
    parser.add_argument("--list", action="store_true", help="print the rule types and exit")
    parser.add_argument("--checks", help="the package's tests/checks.json")
    parser.add_argument("--evidence", help="the evidence folder, /evidence")
    parser.add_argument("--rows", help="genesis.sh's rows file, $GENESIS_ROWS")
    parser.add_argument("--out", help="the folder nearmiss.json goes to, $GENESIS_OUT")
    options = parser.parse_args(argv)
    if options.list:
        print(TABLE)
        return 0
    if not (options.checks and options.evidence and options.rows and options.out):
        parser.error("--checks, --evidence, --rows and --out are required")
    try:
        spec = json.loads(Path(options.checks).read_text(encoding="utf-8"))
        checks = [check for check in spec["checks"] if isinstance(check, dict) and "rule" in check and isinstance(check.get("id"), str)]
        happened = spec.get("happened")
    except Exception as error:
        print(f"checks.py: cannot read {options.checks}: {error}", file=sys.stderr)
        return 0
    try:
        evidence, problem = load(options.evidence), None
    except Exception as error:
        evidence, problem = EMPTY, f"checks.py could not read the evidence: {error}"
    rows, report = [], {}
    events = external_checks(spec.get("journey_case") or {}, evidence)
    for check in checks:
        local = {**evidence, '_samples': []}
        result, text = ("unknown", problem) if problem else decide(check["rule"], happened, local)
        summaries = []
        for event in events:
            if event["check"] != check["id"]:
                continue
            if event["result"] == "pass":
                effects = ", ".join(str(i) for i in event["effect_seqs"])
                summaries.append(f'{event["id"]} triggered at #{event["trigger_seq"]}, '
                                 f'delivered {event["late_by_ms"]} ms after due, '
                                 f'read at #{event["read_seq"]} before writes [{effects}]')
            elif result == "pass" or event["result"] == "unknown":
                result, text = event["result"], event["reason"]
        if summaries and result == "pass":
            text = ". ".join([*summaries, text])
        samples = local['_samples'][:]
        mutations = near_misses(check["rule"], happened, {**evidence, '_samples': []}) if result == 'pass' else []
        if samples and result == 'pass':
            result, text = 'unknown', 'awaiting independent attempts for stability'
            report[check['id']] = dict(real=result, mutations=mutations, stability=samples)
        else:
            report[check['id']] = dict(real=result, mutations=mutations)
        rows.append("\t".join(("diagnostic" if check.get("role") == "diagnostic" else "gating", field_text(check["id"]), result, field_text(text[:500]))))
    try:
        with open(options.rows, "a", encoding="utf-8", errors="replace") as out:
            out.write("".join(row + "\n" for row in rows))
        Path(options.out).mkdir(parents=True, exist_ok=True)
        Path(options.out, "behavior.json").write_text(json.dumps(journey_behavior(spec, evidence, problem), ensure_ascii=False) + "\n", encoding="utf-8")
        Path(options.out, "nearmiss.json").write_text(json.dumps({"schema": 1, "checks": report}, ensure_ascii=False, indent=2) + "\n",
                                                      encoding="utf-8", errors="replace")
    except OSError as error:
        print(f"checks.py: cannot write its results: {error}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
