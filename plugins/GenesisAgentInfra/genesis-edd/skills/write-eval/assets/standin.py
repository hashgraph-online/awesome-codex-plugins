#!/usr/bin/env python3
"""A stand-in HTTP service driven by JSON files, which records every request.

Use it for an outside service the program calls over HTTP, in place of
writing a server. Run each service as its own Compose service on the
package's internal network, for example:

    python3 /opt/standin.py --config /opt/slack.json [--config /opt/slack.seed.json] --port 8080 \
        --ledger /evidence/services/slack.jsonl --state /evidence/services/slack.state.json

`--config` may repeat; later files merge into earlier ones: `collections`
replace by collection name, `routes` of later files are tried first,
`headers` merge. `url_env` and `token_env` name the variables through which
`eval plan` gives `main` the address and test token (default <SVC>_URL and
<SVC>_TOKEN); use the names the launch contract gives. A JSON file says what
the service holds and how it answers:

    {"collections": {"pages": [{"id": "pg-1", "stage": "contacted"}]},
     "headers": {"authorization": "Bearer test-token"},
     "routes": [
       {"method": "GET", "path": "/health", "status": 200, "body": {"ok": true}},
       {"method": "GET", "path": "/v1/pages/{id}", "action": "get", "collection": "pages"},
       {"method": "PATCH", "path": "/v1/pages/{id}", "action": "update", "collection": "pages"},
       {"method": "POST", "path": "/v1/pages", "action": "create", "collection": "pages",
        "id_prefix": "pg-", "status": 201},
       {"method": "GET", "path": "/search", "action": "list", "collection": "posts",
        "match": {"topic": "query.q"}, "wrap": "results"},
       {"method": "GET", "path": "/r/{sub}/new", "when": {"query.t": "week"},
        "body": {"posts": ["r781"]}},
       {"method": "*", "path": "/v2/*", "sequence": [
         {"status": 503, "body": {"error": "unavailable"}},
         {"status": 200, "body": {"ok": true}}]}
     ]}

Routes are tried in order; the first whose method, path and `when` match
answers. A path segment `{name}` matches one segment and binds it,
percent-decoded; a final `*` matches the rest and binds it as `_rest`.
`when` maps a request value to the value it must equal (null: absent):
`path.<name>`, `query.<name>`, `body.<field>` (dots go deeper into JSON) or
`header.<name>`. `headers`, at the top or on a route, are request headers
that must be present with these values (or one value of a list), compared
without case in the name; otherwise the answer is 401.

A route answers in one of these ways:

- `status`, `body` and `headers_out`: a fixed answer (default 200, `{}`).
  Strings in `body` may name request values in braces, such as
  `"{path.id}"`, `"{query.q}"`, `"{body.text}"`, or `"{id}"` for the
  identifier a create assigned; so may `headers_out` values. A string `body`
  with a `Content-Type` other than JSON in `headers_out` is sent as it is
  (an HTML page).
- `sequence`: a list of such answers, given one per request in order, the
  last one again once the list is used up. Use it for an outage and its
  recovery.
- `action` on a `collection`, the service's state:
  - `list`: the items whose fields (dots go deeper) equal the request values
    in `match` (field to request value, as in `when`; `key_ignore` applies;
    with `"split": ","` a value lists several, any of which an item may equal),
    all items without `match`; each item shaped by `each` if given (`"{item}"` is the item),
    (`"{item.field}"` selects a stored field), then wrapped in an object under `wrap`, or placed where `body` holds the
    whole string `"{items}"` (`{"ok": true, "messages": "{items}"}`);
  - On list/get, a route with `"related":{"collection":"people","from":"owner_id","key":"id"}`
    can place `"{related}"` in its response body. Only records referenced by returned items appear.
  - `get`, `update`, `delete`: the item whose `key` field (default `id`;
    dots go deeper, `"profile.email"`)
    equals the path value of the same name, or the request value `key_from`
    names (`"body.ts"`); characters in `key_ignore` (`"-"`) are dropped from
    both before comparing, and `"key_casefold": true` ignores case (both
    also apply to list `match`); 404 when there is none. `get` answers the item,
    its field `answer_field`, or `body` with `"{item}"` in it
    (`{"ok": true, "user": "{item}"}`). `update` merges the request's JSON object into
    the item, field by field; fields listed in `merge` (`["properties"]`)
    merge key by key instead of being replaced;
  - `create`: adds the request's JSON object as an item, plus the fields in
    `set` (filled like `body`: `{"issue_number": "{path.number}"}`), with the
    key set when the object has none: the largest numeric key plus one when
    the items have numeric keys and there is no `id_prefix`, else `id_prefix`
    and a counter; answers the item (status 201 unless `status` says
    otherwise), or `body` if given.

  After a `create` or `update`, `complete` makes the item hold what the real
  service stores, from a related item named by one of the item's own fields
  (`from`: `[{"collection": "data_sources", "key_from":
  "parent.data_source_id"}]`, ids compared without `-`). `*` binds one key
  of the item and of the related item alike:
  - `{"values": "properties.*.select", "list": "properties.*.select.options",
    "by": ["id", "name"], "from": [...]}`: a value, or each value of a list,
    that names an entry of the list by one of the `by` fields becomes that
    whole entry (a select set by id or by name holds id, name and color);
  - `{"keys": "properties", "list": "properties", "by": "id", "from": [...]}`:
    a key that is no key of the related item's object but the `by` field of
    one of its entries is renamed to that entry's key (a property addressed
    by its id).

A `list` route may narrow its items further, as the real service's query
does: `search` (`{"from": "body.query", "field": "properties.*.title"}`)
keeps the items holding the request's text under `field` (one or a list;
`*` takes every key or element), case ignored; with `"terms": true` the
text is a query in the common syntax (words and "phrases" all present,
`OR`, `( )`, `-` to exclude, `name:value` equal, case and a leading @
ignored, to a value under the field `keys` gives that name, `{"lang":
"lang"}`, or under it and the fields `as` of the items of the collection
`via` whose `by` (id) it holds, `{"from": {"field": "author_id", "via":
"users", "as": ["username"]}}`; another operator asks nothing); `filter` (`{"from": "body.filter", "all":
"and", "any": "or", "field": ["properties.{property}", "{timestamp}"]}`)
reads the request value at `from` as a tree: an object whose `all` key
holds a list keeps an item every entry keeps, `any` one entry keeps; any
other object is a condition, whose text fields fill the first `field`
template they can, and whose one object value maps an operator to its
operand (`{"property": "Stage", "select": {"equals": "New"}}`: the item's
`properties.Stage`, inside its `select` when it has one). Operators:
`equals`, `does_not_equal`, `contains`, `does_not_contain`, `starts_with`,
`ends_with`, `is_empty`, `is_not_empty`, and the orderings
`greater_than`, `less_than`, `after`, `before` and their `_or_` forms;
text compares without case. An operator not known here keeps the item.

A `create` or `update` route's `check` refuses what the real service
refuses, from the related item as in `complete`:
`{"keys": "properties", "list": "properties", "type": "type", "from": [...]}`
answers `invalid` (default 400 with `{"error": "{problem}"}`; `{problem}`
says why) when a key of the request's object names no entry of the related
item's object, by key or by its `by` field (default `id`), or when its
value is not an object holding the entry's `type` (a select property is set
as `{"select": ...}`, never as a bare value). Nothing is stored then.

A service with a single GET /* route marked `frozen_html` serves literal HTML
from `pages`, keyed by the whole request target (leading slash and exact query
included). It has no fallback routes. Only its empty state healthcheck is
available over HTTP under /__standin/. The verifier still reads the files.

A request no route matches gets 404 and is recorded like any other. Each
request is appended to the ledger, with its sequence number, time, method,
path, query, headers, body (parsed JSON; a form-encoded body as an object of
its fields; else text), the route's index in the
merged list and the status and body of the answer. The state starts from
`collections` at every start, so each run begins the same.

A time in `collections` that must stay recent, such as a post the program
looks for among the last 30 days, is `{"$now": "-2d"}`: the start time moved
by the offset (`s`, `m`, `h`, `d`, `w`; `"-1d6h"` is 30 hours back), as ISO
8601 UTC (`2026-12-08T10:00:00Z`), or with `"unit"` `"s"` or `"ms"` (epoch
seconds or milliseconds, numbers) or `"date"` (`2026-12-08`).

`--ledger FILE` also appends each record to FILE as one JSON line; FILE is
created at start, so an empty file means no request came. `--state FILE`
(named <svc>.state.json) writes the collections as loaded to
<svc>.initial.json and to FILE at start, and FILE again after every create,
update or delete, each through a temporary file and a rename. Missing
folders are created.

For ordinary services, two read-only routes, not recorded: GET /__standin/ledger answers the
ledger as a JSON list, and GET /__standin/state the collections as they are
(the healthcheck). The verifier reads what the program did from the ledger
and the state, never from the program's own account of it.

A seed may include an `events` array alongside `collections`. The first
successful matching request triggers each rule once. A local action must
use the same service. External actions change the provider's state but only
appear in <svc>.events.json, never in the program's request ledger.

Only the standard library is used, so any image with python3 runs it.
"""

import argparse
import base64
import copy
import json
import os
import re
import socketserver
import sys
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

ADMIN = "/__standin/"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


OFFSET = re.compile(r"[+-]?(?:\d+[smhdw])+")
STEP = re.compile(r"(\d+)([smhdw])")
SECONDS = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}
UNITS = ("iso", "s", "ms", "date")


def timed(value, start):
    """The collections with each {"$now": offset, "unit": u} as that time from start."""
    if isinstance(value, list):
        return [timed(item, start) for item in value]
    if not isinstance(value, dict):
        return value
    if "$now" not in value:
        return {key: timed(item, start) for key, item in value.items()}
    offset, unit = value["$now"], value.get("unit", "iso")
    if set(value) - {"$now", "unit"} or not isinstance(offset, str) or not OFFSET.fullmatch(offset) or unit not in UNITS:
        raise SystemExit(f"bad time {json.dumps(value)}: {{\"$now\": \"-2d\"}} with an optional unit of {', '.join(UNITS)}")
    at = start + (-1 if offset.startswith("-") else 1) * sum(int(count) * SECONDS[step] for count, step in STEP.findall(offset))
    if unit in ("s", "ms"):
        return int(at) * (1000 if unit == "ms" else 1)
    return datetime.fromtimestamp(at, timezone.utc).strftime("%Y-%m-%d" if unit == "date" else "%Y-%m-%dT%H:%M:%SZ")


def pattern(path):
    """A route path as a regular expression: {name} binds a segment, a final * the rest."""
    parts = []
    for i, segment in enumerate(path.strip("/").split("/")):
        if segment == "*" and i == len(path.strip("/").split("/")) - 1:
            parts.append("(?P<_rest>.*)")
        elif re.fullmatch(r"\{\w+\}", segment):
            parts.append(f"(?P<{segment[1:-1]}>[^/]+)")
        else:
            parts.append(re.escape(segment))
    return re.compile("^/" + "/".join(parts) + "/?$")


def lookup(request, ref):
    """The request value a reference such as query.q or body.user.id names, or None."""
    source, _, name = ref.partition(".")
    if source == "path":
        return request["path_params"].get(name)
    if source == "query":
        values = request["query"].get(name)
        return values[0] if values else None
    if source == "header":
        return request["headers"].get(name.lower())
    if source == "body":
        value = request["body"]
        for part in name.split(".") if name else []:
            if isinstance(value, dict):
                value = value.get(part)
            elif isinstance(value, list) and part.isdigit() and int(part) < len(value):
                value = value[int(part)]
            else:
                return None
        return value
    return None


def fill(value, request, created=None, items=None, item=None):
    """Strings in an answer with {path.x}, {query.x}, {body.x} or {id} filled in; a whole "{items}" or "{item}" is the list or item."""
    def resolve(ref):
        if ref == "items" and items is not None:
            return items
        if ref == "item" and item is not None:
            return item
        if ref.startswith("item.") and item is not None:
            return dig(item, ref[5:])
        if ref == "related" and "related" in request:
            return request["related"]
        return created if ref == "id" else lookup(request, ref)

    if isinstance(value, str):
        whole = re.fullmatch(r"\{([\w.]+)\}", value)
        if whole:
            return resolve(whole.group(1))
        return re.sub(r"\{([\w.]+)\}", lambda m: str(resolve(m.group(1))), value)
    if isinstance(value, list):
        return [fill(entry, request, created, items, item) for entry in value]
    if isinstance(value, dict):
        return {key: fill(entry, request, created, items, item) for key, entry in value.items()}
    return value


def projected_rows(template, items):
    """Only source fields actually rendered into each wire row, including renamed or formatted values."""
    def fields(value):
        if isinstance(value, dict):
            for child in value.values():
                yield from fields(child)
        elif isinstance(value, list):
            for child in value:
                yield from fields(child)
        elif isinstance(value, str):
            yield from re.findall(r"\{item\.(\w+)\}", value)

    names = set(fields(template))
    return [{key: item[key] for key in names if key in item} for item in items if isinstance(item, dict)]


def includes_list(body, rows):
    if body is rows:
        return True
    if isinstance(body, dict):
        return any(includes_list(value, rows) for value in body.values())
    return isinstance(body, list) and any(includes_list(value, rows) for value in body)


def dig(item, field):
    """The value of a dotted field of an item, or None."""
    for part in field.split("."):
        item = item.get(part) if isinstance(item, dict) else None
    return item


def plain_id(value):
    return str(value).replace("-", "").casefold()


def values_at(item, steps):
    """The values at a field of item given as its steps, where a * step takes every key or element."""
    found = [item]
    for step in steps:
        found = [one for value in found for one in (
            (list(value.values()) if isinstance(value, dict) else value if isinstance(value, list) else []) if step == "*"
            else [value[step]] if isinstance(value, dict) and step in value
            else [value[int(step)]] if isinstance(value, list) and step.isdigit() and int(step) < len(value) else [])]
    return found


def leaves(value):
    """The scalar values inside value, None left out."""
    if isinstance(value, dict):
        return [leaf for one in value.values() for leaf in leaves(one)]
    if isinstance(value, list):
        return [leaf for one in value for leaf in leaves(one)]
    return [] if value is None else [value]


ORDER = {"greater_than": lambda a, b: a > b, "after": lambda a, b: a > b,
         "less_than": lambda a, b: a < b, "before": lambda a, b: a < b,
         "greater_than_or_equal_to": lambda a, b: a >= b, "on_or_after": lambda a, b: a >= b,
         "less_than_or_equal_to": lambda a, b: a <= b, "on_or_before": lambda a, b: a <= b}


def condition_holds(op, operand, found):
    """Whether the scalar values found meet one filter condition; an operator not known here holds."""
    flags = [leaf for leaf in found if isinstance(leaf, bool)]
    figures = [leaf for leaf in found if isinstance(leaf, (int, float)) and not isinstance(leaf, bool)]
    texts = [str(leaf) for leaf in found if not isinstance(leaf, bool) and str(leaf) != ""]
    uuid = isinstance(operand, str) and re.fullmatch(r"[0-9a-fA-F-]{32,36}", operand)
    norm = (lambda text: plain_id(text)) if uuid else (lambda text: str(text).casefold())
    if op in ("equals", "does_not_equal"):
        if isinstance(operand, bool):
            hit = operand in flags
        elif isinstance(operand, (int, float)):
            hit = operand in figures or any(text == str(operand) for text in texts)
        else:
            hit = any(norm(text) == norm(operand) for text in texts)
        return hit if op == "equals" else not hit
    if op in ("contains", "does_not_contain"):
        hit = any(norm(operand) in norm(text) for text in texts)
        return hit if op == "contains" else not hit
    if op == "starts_with":
        return any(norm(text).startswith(norm(operand)) for text in texts)
    if op == "ends_with":
        return any(norm(text).endswith(norm(operand)) for text in texts)
    if op in ("is_empty", "is_not_empty"):
        empty = not texts and not flags
        return empty if op == "is_empty" else not empty
    if op in ORDER:
        if isinstance(operand, (int, float)) and not isinstance(operand, bool):
            return any(ORDER[op](figure, operand) for figure in figures)
        return isinstance(operand, str) and any(ORDER[op](text, operand) for text in texts)
    return True


def query_tree(text):
    """A search query in the common syntax as a tree: words and "phrases" all
    present, OR between them, ( ) to group, - before one to exclude it."""
    tokens = re.findall(r'"[^"]*"|[()]|[^\s()"]+', text)
    at = 0

    def either():
        nonlocal at
        groups = [both()]
        while at < len(tokens) and tokens[at] == "OR":
            at += 1
            groups.append(both())
        return ("or", groups)

    def both():
        nonlocal at
        parts, negate = [], False
        while at < len(tokens) and tokens[at] not in ("OR", ")"):
            token = tokens[at]
            at += 1
            if token in ("AND", "-"):
                negate = negate or token == "-"
                continue
            if token.startswith("-") and len(token) > 1:
                negate, token = True, token[1:]
            if token == "(":
                node = either()
                at += at < len(tokens) and tokens[at] == ")"
            else:
                node = ("term", token.strip('"'))
            parts.append(("not", node) if negate else node)
            negate = False
        return ("and", parts)

    nodes = []
    while at < len(tokens):
        if tokens[at] == ")":
            at += 1
            continue
        nodes.append(either())
    return ("and", nodes)


def query_holds(node, item, fields, keys, state=None):
    """Whether an item meets a query tree: True, False, or None for a part
    that asks nothing this stand-in knows (an operator not in keys)."""
    kind = node[0]
    if kind in ("and", "or"):
        known = [held for held in (query_holds(one, item, fields, keys, state) for one in node[1]) if held is not None]
        return None if not known else all(known) if kind == "and" else any(known)
    if kind == "not":
        held = query_holds(node[1], item, fields, keys, state)
        return None if held is None else not held
    term = node[1]
    named = re.fullmatch(r"([A-Za-z_]+):(.+)", term)
    if named:
        if named.group(1) not in keys:
            return None
        want = named.group(2).strip('"').lstrip("@").casefold()
        spec = keys[named.group(1)]
        spec = spec if isinstance(spec, dict) else {"field": spec}
        own = leaves(values_at(item, spec["field"].split(".")))
        linked = [other for other in (state or {}).get(spec.get("via"), []) if str(dig(other, spec.get("by", "id"))) in map(str, own)]
        values = own + [leaf for other in linked for name in spec.get("as", []) for leaf in leaves(values_at(other, name.split(".")))]
        return any(want == str(leaf).lstrip("@").casefold() for leaf in values)
    text = " ".join(str(leaf) for field in fields for leaf in leaves(values_at(item, field.split(".")))).casefold()
    return term.casefold() in text


def filtered(route, request, items, state=None):
    """The items a list route's search and filter keep, all of them without either."""
    search = route.get("search")
    if search:
        wanted = lookup(request, search["from"])
        fields = search["field"] if isinstance(search["field"], list) else [search["field"]]
        if isinstance(wanted, str) and wanted.strip() and search.get("terms"):
            tree = query_tree(wanted)
            items = [item for item in items if query_holds(tree, item, fields, search.get("keys", {}), state) is not False]
        elif isinstance(wanted, str) and wanted.strip():
            items = [item for item in items if any(wanted.strip().casefold() in str(leaf).casefold()
                                                   for field in fields for leaf in leaves(values_at(item, field.split("."))))]
    spec = route.get("filter")
    tree = lookup(request, spec["from"]) if spec else None
    if not isinstance(tree, dict) or not tree:
        return items
    templates = spec["field"] if isinstance(spec["field"], list) else [spec["field"]]

    def place(template, named):
        steps = []
        for step in template.split("."):
            names = re.findall(r"\{(\w+)\}", step)
            if any(name not in named for name in names):
                return None
            steps.append(re.sub(r"\{(\w+)\}", lambda m: named[m.group(1)], step))
        return steps

    def keeps(item, node):
        if not isinstance(node, dict):
            return True
        if isinstance(node.get(spec.get("all", "and")), list):
            return all(keeps(item, one) for one in node[spec.get("all", "and")])
        if isinstance(node.get(spec.get("any", "or")), list):
            return any(keeps(item, one) for one in node[spec.get("any", "or")])
        named = {key: value for key, value in node.items() if isinstance(value, str)}
        steps = next((placed for placed in (place(template, named) for template in templates) if placed is not None), None)
        ops = [(key, value) for key, value in node.items() if isinstance(value, dict) and len(value) == 1]
        if steps is None or not ops:
            return True
        holder, (op, operand) = ops[0][0], next(iter(ops[0][1].items()))
        found = [value[holder] if isinstance(value, dict) and holder in value else value for value in values_at(item, steps)]
        return condition_holds(op, operand, leaves(found))

    return [item for item in items if keeps(item, tree)]


def refused(state, route, body, stored=None):
    """Why the service refuses a create or update by the route's check rules, or None."""
    for rule in route.get("check", []):
        related = related_item(state, {**(stored or {}), **body}, rule.get("from", []))
        own, schema = dig(body, rule["keys"]), dig(related, rule["list"]) if related else None
        if not isinstance(own, dict) or not isinstance(schema, dict):
            continue
        for key, value in own.items():
            name = key if key in schema else next((name for name, entry in schema.items() if isinstance(entry, dict) and str(entry.get(rule.get("by", "id"))) == key), None)
            if name is None:
                return f"Could not find {rule['keys']} entry with name or id: {key}."
            kind = schema[name].get(rule["type"]) if isinstance(schema[name], dict) else None
            if kind and not (isinstance(value, dict) and kind in value):
                return f"body.{rule['keys']}.{key}.{kind} should be defined, instead was `undefined`."
    return None


def related_item(state, item, sources):
    """The first item a source names through one of item's own fields."""
    for source in sources:
        ref = dig(item, source["key_from"])
        if ref is not None:
            for other in state.get(source["collection"], []):
                if isinstance(other, dict) and plain_id(other.get(source.get("key", "id"))) == plain_id(ref):
                    return other
    return None


def complete(state, route, item):
    """The item as the real service stores it, by the route's complete rules."""
    for rule in route.get("complete", []):
        related = related_item(state, item, rule.get("from", []))
        if related is None:
            continue
        if "keys" in rule:
            own, schema = dig(item, rule["keys"]), dig(related, rule["list"])
            if not isinstance(own, dict) or not isinstance(schema, dict):
                continue
            for key in [key for key in own if key not in schema]:
                name = next((name for name, entry in schema.items() if isinstance(entry, dict) and str(entry.get(rule["by"])) == key), None)
                if name is not None:
                    value = own.pop(key)
                    own[name] = {**own[name], **value} if isinstance(own.get(name), dict) and isinstance(value, dict) else value
            continue
        head, _, tail = rule["values"].partition(".*.")
        list_head, _, list_tail = rule["list"].partition(".*.")
        holder, entries = dig(item, head), dig(related, list_head)
        if not isinstance(holder, dict) or not isinstance(entries, dict):
            continue
        for name, entry in holder.items():
            options = dig(entries.get(name), list_tail)
            parent, _, leaf = tail.rpartition(".")
            parent = dig(entry, parent) if parent else entry
            if not isinstance(options, list) or not isinstance(parent, dict) or leaf not in parent:
                continue
            def whole(value):
                # The first field of by that the value gives decides, as the service reads an id before a name.
                by = next((by for by in rule.get("by", ["id"]) if isinstance(value, dict) and value.get(by) is not None), None)
                found = next((option for option in options if isinstance(option, dict) and str(option.get(by)) == str(value[by])), None) if by else None
                return dict(found) if found else value
            value = parent[leaf]
            parent[leaf] = [whole(one) for one in value] if isinstance(value, list) else whole(value)


def merge(configs):
    """Configs in order: later collections replace by name, later routes are tried first, headers merge."""
    merged = {"collections": {}, "headers": {}, "routes": []}
    for config in configs:
        if "events" in config:
            if not isinstance(config["events"], list):
                raise ValueError("Expected an events array")
            merged.setdefault("events", []).extend(config["events"])
        if "seed_protocol" in config:
            merged["seed_protocol"] = config["seed_protocol"]
        if "mcp" in config:
            merged["mcp"] = config["mcp"]
        merged["collections"].update(config.get("collections", {}))
        merged["headers"].update(config.get("headers", {}))
        merged["routes"] = config.get("routes", []) + merged["routes"]
    return merged


def write_json(path, data):
    """Writes data to path through a temporary file and a rename."""
    temporary = f"{path}.tmp"
    with open(temporary, "w", encoding="utf-8") as out:
        json.dump(data, out, ensure_ascii=False, indent=2)
    os.replace(temporary, path)


def prepare(path):
    """Creates the folder of an output file."""
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)


# BEGIN protocol loader
# The standalone source tree and the private API use adjacent operator-owned
# Python modules. eval sync inlines those same handlers into the sealed kit.
def _protocols():
    import importlib.util
    from pathlib import Path
    handlers = {}
    for file in sorted(Path(__file__).with_name("protocols").glob("*.py")):
        spec = importlib.util.spec_from_file_location("edd_" + file.stem, file)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        handlers[file.stem.replace("_", "-")] = module.respond
    return handlers


def local_events(*args):
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("edd_local_events", Path(__file__).with_name("local_events.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.LocalEvents(*args)


PROTOCOLS = _protocols()
# END protocol loader


def frozen_state(config):
    """A page seed contains only literal data, without clocks or other routes."""
    if len(config["routes"]) != 1 or config.get("mcp") or config.get("seed_protocol") or config.get("headers"):
        raise ValueError("A frozen page service only accepts page data")
    collections = config.get("collections", {})
    pages = collections.get("pages", [])
    # The verifier checks the optional origin/digest pin from disk. It is
    # never part of a page lookup or the HTTP healthcheck.
    if set(collections) - {"pages", "snapshot"} or not isinstance(pages, list):
        raise ValueError("Expected a list of frozen pages")
    seen = set()
    for row in pages:
        target = row.get("path") if isinstance(row, dict) else None
        if (not isinstance(target, str) or not target.startswith("/") or target.startswith(("//", "/__standin"))
                or target in seen or set(row) != {"path", "html"} or not isinstance(row["html"], str)):
            raise ValueError("Invalid or duplicate frozen page")
        seen.add(target)
    return copy.deepcopy(collections)


def initial_state(config, start):
    # Normalize a data-only seed before capturing the initial snapshot. A
    # protocol's initialization requests never count as agent behavior.
    state = timed(copy.deepcopy(config.get("collections", {})), start)
    if config.get("seed_protocol"):
        try:
            PROTOCOLS[config["seed_protocol"]].seed(state)
        except (KeyError, TypeError, AttributeError, IndexError, OverflowError) as exc:
            raise ValueError("Invalid protocol seed") from exc
    return state


def scenario(configs, directory):
    """The fixture probe shares the provider behavior but owns a virtual clock."""
    services = {}
    for name, files in configs.items():
        base = os.path.join(directory, name)
        services[name] = Service(merge(files), base + ".jsonl", base + ".state.json", realtime=False)
    return services


class Service:
    def __init__(self, config, ledger_path=None, state_path=None, *, realtime=True, name=None):
        self.config = config
        self.intervals = {}
        # Recorder boundaries and request-triggered reactions use different clocks.
        events = config.get('events', [])
        self.scheduled = any(event.get('type') == 'thread_reply' for event in events)
        self.pending = list(events) if self.scheduled else []
        if self.pending and (config.get('mcp') != 'slack' or any(
                event.get('type') != 'thread_reply' or type(event.get('parentRecord')) is not int
                or type(event.get('afterRecord')) is not int or not 1 <= event['parentRecord'] <= event['afterRecord']
                for event in self.pending)):
            raise ValueError('invalid Slack world events')
        self.routes = [(route, pattern(route["path"])) for route in config.get("routes", [])]
        self.frozen_html = next((route for route, _ in self.routes if route.get("frozen_html")), None)
        self.state = frozen_state(config) if self.frozen_html else initial_state(config, int(datetime.now(timezone.utc).timestamp()))
        self.ledger = []
        self.ledger_path = ledger_path
        self.state_path = state_path
        self.served = {}
        self.counters = {}
        self.lock = threading.Lock()
        self.seq = 0
        self.events = [] if self.scheduled else None
        self.name = name or (os.path.basename(state_path)[:-len(".state.json")] if state_path else config.get("mcp"))
        self.counter = os.path.join(os.path.dirname(ledger_path), ".agent-seq") if ledger_path else None
        if ledger_path:
            self.recorded = {name: self.row_versions(rows) for name, rows in self.state.items()}
            prepare(ledger_path)
            open(ledger_path, "a", encoding="utf-8").close()
        if state_path:
            prepare(state_path)
            write_json(state_path[:-len(".state.json")] + ".initial.json", self.state)
            write_json(state_path, self.state)
        if events and not self.scheduled:
            self.events = local_events(self, self.name, config["events"], realtime)
            # All providers start before the agent. Activate global ordering
            # for this trial only, including providers without event rules.
            if self.counter:
                open(self.counter, "a", encoding="ascii").close()

    @contextmanager
    def transaction(self):
        """Each Docker provider shares the trial volume. Number only agent calls."""
        with self.lock:
            if not self.counter or not os.path.exists(self.counter):
                yield
                return
            import fcntl
            with open(self.counter, "r+", encoding="ascii") as file:
                fcntl.flock(file, fcntl.LOCK_EX)
                self.seq = int(file.read() or 0)
                previous = self.seq
                yield
                if previous != self.seq:
                    file.seek(0)
                    file.write(str(self.seq))

    def save_events(self, receipts):
        if self.state_path:
            write_json(self.state_path[:-len(".state.json")] + ".events.json", receipts)

    def accepts_actor(self, spec):
        handler = PROTOCOLS.get(self.name)
        return (hasattr(handler, "accepts_actor") and self.config.get("mcp") == self.name
                and handler.accepts_actor(self.state, spec))

    def external(self, receipt, body):
        # The operator's synthetic headers belong to the local descriptor. No
        # header, actor or callback URL is accepted from the triggering client.
        headers = {k.lower(): v[0] if isinstance(v, list) else v for k, v in self.config.get("headers", {}).items()}
        headers["content-type"] = "application/json"
        request = dict(method=receipt["method"], path=receipt["path"], body=body,
                       headers=headers, query={}, event_actor=receipt.get("actor"))
        index, route = self.route_for(request)
        if not route or route.get("binary_in"):
            return 404, {"error": "no JSON route"}, {}
        return self.answer(index, dict(route), request)

    def complete_record(self, number, start, end):
        """Release world events after a trusted invocation, independently of client requests."""
        with self.lock:
            if not self.pending:
                return
            if number != len(self.intervals) + 1 or start > end:
                raise ValueError('unexpected invocation boundary')
            self.intervals[number] = (start, end)
            receipts = self.deliver_replies(number)
            if receipts:
                self.events.extend(receipts)
                if self.state_path:
                    write_json(self.state_path[:-len('.state.json')] + '.events.json', self.events)

    def deliver_replies(self, number):
        receipts = []
        while self.pending:
            event = self.pending[0]
            if number < event['afterRecord']:
                break
            self.pending.pop(0)
            start, end = self.intervals[event['parentRecord']]
            parents = [row for row in self.ledger if start <= row['time'] <= end
                       and row['method'] == 'POST' and row['path'] == '/chat.postMessage'
                       and row['status'] == 200 and isinstance(row['response'], dict) and row['response'].get('ok') is True
                       and row['response'].get('channel') == event['channel']
                       and isinstance(row['body'], dict) and not row['body'].get('thread_ts')]
            receipt = {k: event[k] for k in ('type', 'afterRecord', 'parentRecord', 'channel', 'user', 'ts')}
            receipt['after_seq'] = len(self.ledger)
            receipts.append(receipt)
            if len(parents) != 1:
                receipt['outcome'] = 'missing_parent' if not parents else 'ambiguous_parent'
                continue
            parent = parents[0]
            ts = parent['response']['ts']
            messages = self.state['messages']
            if not any(m.get('ts') == ts and m.get('channel') == event['channel'] for m in messages):
                receipt['outcome'] = 'missing_parent'
                continue
            if any(m.get('ts') == event['ts'] for m in messages):
                receipt['outcome'] = 'duplicate_ts'
                continue
            messages.append(dict(type='message', thread_ts=ts, **{k: event[k] for k in ('channel', 'user', 'text', 'ts')}))
            receipt.update(outcome='delivered', thread_ts=ts, parent_seq=parent['seq'], message=copy.deepcopy(messages[-1]))
            self.changed()
        return receipts

    def route_for(self, request):
        for index, (route, regex) in enumerate(self.routes):
            if route.get("method", "GET").upper() not in ("*", request["method"]):
                continue
            match = regex.match(request["path"])
            if not match:
                continue
            request["path_params"] = {k: unquote(v) for k, v in match.groupdict().items() if v is not None}
            if all(lookup(request, ref) is None if want is None else str(lookup(request, ref)) == str(want)
                   for ref, want in route.get("when", {}).items()):
                return index, route
        request["path_params"] = {}
        return None, None

    def add_related(self, route, request, rows):
        # Resolve only records referenced by this particular response.
        relation = route.get("related")
        if not relation:
            return
        ids = [dig(row, relation["from"]) for row in rows]
        related = [row for row in self.state.get(relation["collection"], [])
                   if dig(row, relation.get("key", "id")) is not None
                   and dig(row, relation.get("key", "id")) in ids]
        request["related"] = related

    def answer(self, index, route, request):
        required = {**self.config.get("headers", {}), **route.get("headers", {})}
        for name, want in required.items():
            if request["headers"].get(name.lower()) not in (want if isinstance(want, list) else [want]):
                return 401, {"error": f"missing or wrong header {name}"}, {}
        if self.events and not self.scheduled and self.config.get("mcp") == self.name:
            adapter = PROTOCOLS.get(self.name)
            if hasattr(adapter, "event_response"):
                handled = adapter.event_response(self, route, request)
                if handled is not None:
                    return handled
        if route.get("frozen_html"):
            # Never expand templates from a snapshot or normalize its URL.
            page = next((row for row in self.state.get("pages", []) if row["path"] == request["target"]), None)
            if request["method"] != "GET" or page is None:
                return 404, {"error": "unrecorded page"}, {}
            return 200, page["html"], dict(route["headers_out"])
        if "protocol" in route:
            handler = PROTOCOLS.get(route["protocol"])
            if handler is None:
                return 501, {"error": "protocol unavailable"}, {}
            result = handler(self, route, request)
            if 200 <= result[0] < 300 and route.get("action") in ("create", "update", "delete"):
                self.changed()
            return result
        if "sequence" in route:
            count = self.served.get(index, 0)
            self.served[index] = count + 1
            step = route["sequence"][min(count, len(route["sequence"]) - 1)]
            return step.get("status", 200), fill(step.get("body", {}), request), self.out(step, request)
        action = route.get("action")
        if not action:
            return route.get("status", 200), fill(route.get("body", {}), request), self.out(route, request)
        items = self.state.setdefault(route["collection"], []) if action == "create" else self.state.get(route["collection"], [])
        if self.scheduled and route['collection'] == 'messages' and action in ('create', 'update', 'delete'):
            body = request['body']
            if not isinstance(body, dict) or 'user' in body or 'bot_id' in body or (action == 'create' and 'ts' in body):
                return 400, {'ok': False, 'error': 'invalid_arguments'}, {}
            if action != 'create' and not any(m.get('ts') == body.get('ts') and m.get('user') == 'U0GENBOT01' for m in items):
                return 403, {'ok': False, 'error': 'cant_modify_message'}, {}
        key = route.get("key", "id")
        same = lambda value: "".join(ch for ch in str(value) if ch not in route.get("key_ignore", ""))
        if route.get("key_casefold"):
            plain, same = same, lambda value: plain(value).casefold()
        if action == "list":
            match = route.get("match", {})
            if self.scheduled and request['path'] == '/conversations.replies':
                channel = 'query.channel' if request['method'] == 'GET' else 'body.channel'
                match = {**match, 'channel': channel}
            split = route.get("split")
            asked = {field: [same(part) for part in str(lookup(request, ref)).split(split)] if split and lookup(request, ref) is not None
                     else [same(lookup(request, ref))] for field, ref in match.items()}
            found = [item for item in items if all(same(dig(item, field)) in asked[field] for field in match)]
            found = filtered(route, request, found, self.state)
            self.add_related(route, request, found)
            source = found
            if "each" in route:
                found = [fill(route["each"], request, item=item) for item in found]
            if "body" in route:
                body = fill(route["body"], request, items=found)
            else:
                body = {route["wrap"]: found} if route.get("wrap") else found
            if "each" in route and includes_list(body, found):
                request["projected_rows"] = projected_rows(route["each"], source)
            return route.get("status", 200), body, self.out(route, request)
        if action in ("create", "update") and isinstance(request["body"], dict):
            stored = None
            if action == "update":
                wanted = lookup(request, route["key_from"]) if "key_from" in route else request["path_params"].get(key)
                stored = next((item for item in items if same(dig(item, key)) == same(wanted)), None)
            why = refused(self.state, route, request["body"], stored)
            if why:
                invalid = route.get("invalid", {"status": 400, "body": {"error": "{problem}"}})
                problem = lambda value: (value.replace("{problem}", why) if isinstance(value, str)
                                         else [problem(one) for one in value] if isinstance(value, list)
                                         else {name: problem(one) for name, one in value.items()} if isinstance(value, dict) else value)
                return invalid.get("status", 400), problem(invalid.get("body", {})), {}
        if action == "create":
            # A copy, so what the item becomes never changes the recorded request.
            item = copy.deepcopy(request["body"]) if isinstance(request["body"], dict) else {"value": request["body"]}
            item.update(fill(route.get("set", {}), request))
            if self.scheduled and route['collection'] == 'messages':
                item.update(user='U0GENBOT01', bot_id='B0GENBOT01', type='message')
            numbers = [existing.get(key) for existing in items if type(existing.get(key)) is int]
            if item.get(key) is None and numbers and not route.get("id_prefix"):
                item[key] = max(numbers) + 1
            elif item.get(key) is None:
                taken = {str(existing.get(key)) for existing in items}
                number = self.counters.get(route["collection"], 0) + 1
                while f"{route.get('id_prefix', '')}{number}" in taken:
                    number += 1
                self.counters[route["collection"]] = number
                item[key] = f"{route.get('id_prefix', '')}{number}"
            items.append(item)
            complete(self.state, route, item)
            self.changed()
            body = fill(route["body"], request, item[key]) if "body" in route else item
            return route.get("status", 201), body, self.out(route, request, item[key])
        wanted = lookup(request, route["key_from"]) if "key_from" in route else request["path_params"].get(key)
        position = next((i for i, item in enumerate(items) if same(dig(item, key)) == same(wanted)), None)
        if position is None:
            return 404, {"error": f"no {route['collection']} item {wanted}"}, {}
        if action == "get":
            found = items[position].get(route["answer_field"]) if "answer_field" in route else items[position]
            if "body" in route:
                self.add_related(route, request, [items[position]])
                found = fill(route["body"], request, wanted, item=found)
            return route.get("status", 200), found, self.out(route, request, wanted)
        if action == "update":
            if isinstance(request["body"], dict):
                item = items[position]
                for field, value in copy.deepcopy(request["body"]).items():
                    deep = field in route.get("merge", []) and isinstance(value, dict) and isinstance(item.get(field), dict)
                    item[field] = {**item[field], **value} if deep else value
                complete(self.state, route, item)
                self.changed()
            return route.get("status", 200), fill(route["body"], request, wanted) if "body" in route else items[position], self.out(route, request, wanted)
        if action == "delete":
            removed = items.pop(position)
            self.changed()
            return route.get("status", 200), fill(route["body"], request, wanted) if "body" in route else removed, self.out(route, request, wanted)
        return 500, {"error": f"unknown action {action}"}, {}

    def out(self, step, request, created=None):
        """The answer's headers, with request values and the created identifier filled in."""
        return {name: str(fill(value, request, created)) for name, value in step.get("headers_out", {}).items()}

    def changed(self):
        if self.state_path:
            write_json(self.state_path, self.state)

    @staticmethod
    def row_versions(rows):
        # Python compares True and 1 as equal. Preserve the stored JSON types.
        return [json.dumps(row, ensure_ascii=False) for row in rows] if isinstance(rows, list) else json.dumps(rows)

    def state_changes(self):
        """Journal the actual stored rows, including merges and protocol side effects."""
        changes = {}
        for name, rows in self.state.items():
            old = self.recorded.get(name, [])
            current = self.row_versions(rows)
            if current == old and name in self.recorded:
                continue
            if isinstance(rows, list) and isinstance(old, list):
                changes[name] = {"size": len(rows), "rows": {str(i): row for i, row in enumerate(rows)
                                                           if i >= len(old) or current[i] != old[i]}}
            else:
                changes[name] = {"value": rows}
            self.recorded[name] = current
        for name in self.recorded.keys() - self.state.keys():
            changes[name] = None
            del self.recorded[name]
        return changes

    def handle(self, method, target, headers, raw):
        if self.frozen_html:
            if method == "GET" and target == ADMIN + "state":
                return 200, {}, {}
            # urlsplit would strip an authority, fragment or control characters.
            path, _, query = target.partition("?")
        else:
            parts = urlsplit(target)
            path, query = parts.path, parts.query
        if not self.frozen_html and path.startswith(ADMIN):
            if method != "GET":
                return 405, {"error": "read-only"}, {}
            with self.lock:
                if path == ADMIN + "ledger":
                    return 200, self.ledger, {}
                if path == ADMIN + "state":
                    return 200, self.state, {}
            return 404, {"error": "no such admin route"}, {}
        # Binary routes are selected from the trusted descriptor before JSON
        # decoding. The evidence remains JSON-safe even for non-UTF8 content.
        binary = any(r.get("binary_in") and method == r["method"] and regex.match(path)
                     for r,regex in self.routes)
        text = "" if binary else raw.decode("utf-8", "replace")
        form = "application/x-www-form-urlencoded" in {k.lower(): v for k, v in headers.items()}.get("content-type", "")
        try:
            body = json.loads(text) if text.strip() else None
        except ValueError:
            body = text
            if form:
                fields = parse_qs(text, keep_blank_values=True)
                body = {key: values[0] if len(values) == 1 else values for key, values in fields.items()}
        if binary:
            body = {"content_base64":base64.b64encode(raw).decode("ascii")}
        request = {"method": method, "path": path, "query": parse_qs(query, keep_blank_values=True),
                   "headers": {k.lower(): v for k, v in headers.items()}, "body": body}
        if self.frozen_html:
            request["target"] = target
        with self.transaction():
            if self.events and not self.scheduled:
                self.events.advance()
            if path == "/mcp" and self.config.get("mcp"):
                # Individual tools select their evidence collection at runtime.
                # Each call gets an independent route descriptor.
                index, route = None, {"protocol": self.config["mcp"]}
                request["path_params"] = {}
            else:
                index, route = self.route_for(request)
                if route and route.get("protocol"):
                    # Dynamic operations are determined by the request body.
                    # Keep their evidence metadata private to this call.
                    route = dict(route)
            status, answer, extra = (404, {"error": "no stand-in route"}, {}) if route is None else self.answer(index, route, request)
            if self.config.get('seed_protocol') == 'resend' and (route is None or status == 401):
                request['headers'] = {}
            self.seq += 1
            entry = {"seq": self.seq, "time": now(), "method": method, "path": path,
                     "query": {k: v if len(v) > 1 else v[0] for k, v in request["query"].items()}, "headers": request["headers"],
                     "body": body, "route": index, "status": status, "response": answer,
                     "operation": route.get("action") if route and "sequence" not in route else None,
                     "collection": (route or {}).get("collection")}
            if self.frozen_html:
                # The parsed query alone loses encoding and field order.
                entry["target"] = target
                if status != 200:
                    extra = {k: v for k, v in self.frozen_html["headers_out"].items() if k.lower() != "content-type"}
            if "provider_args" in request:
                entry["provider_args"] = request["provider_args"]
            if "mcp_related" in request:
                entry["related_rows"] = request["mcp_related"]
            if "projected_rows" in request:
                entry["projected_rows"] = request["projected_rows"]
            related = request.get("related")
            if related and includes_list(answer, related):
                # Keep the joined rows under their own collection, only when actually returned.
                entry["related_rows"] = {route["related"]["collection"]: related}
                entry["primary_response"] = copy.deepcopy(answer, {id(related): []})
            # Later writes must not change what an earlier in-process read returned.
            self.ledger.append(copy.deepcopy(entry))
            if self.ledger_path:
                # Private evidence only. Never return the journal on the ledger route.
                entry["state_changes"] = self.state_changes()
                with open(self.ledger_path, "a", encoding="utf-8") as out:
                    out.write(json.dumps(entry, ensure_ascii=False) + "\n")
            if self.events and not self.scheduled:
                self.events.observe(self.ledger[-1])
        return status, answer, extra


def boundary_server(service):
    """Only the recorder can connect to this socket. No HTTP route can advance time."""
    class Boundary(socketserver.StreamRequestHandler):
        def handle(self):
            number, start, end = json.loads(self.rfile.read(512))
            service.complete_record(number, start, end)
            self.wfile.write(b'1')

    endpoint = Path('/run/edd-records/slack.sock')
    endpoint.unlink(missing_ok=True)
    listener = socketserver.UnixStreamServer(str(endpoint), Boundary)
    endpoint.chmod(0o600)
    threading.Thread(target=listener.serve_forever, daemon=True).start()


def server(service, port):
    class Handler(BaseHTTPRequestHandler):
        def respond(self):
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            # BaseHTTPRequestHandler collapses leading slashes in self.path.
            target = self.requestline.split()[1] if service.frozen_html else self.path
            status, answer, extra = service.handle(self.command, target, dict(self.headers.items()), raw)
            kind = next((value for name, value in extra.items() if name.lower() == "content-type"), "application/json")
            raw_text = isinstance(answer, str) and "json" not in kind
            data = (answer if raw_text else json.dumps(answer, ensure_ascii=False)).encode("utf-8")
            if kind == "application/octet-stream" and isinstance(answer,dict) and "content_base64" in answer:
                data = base64.b64decode(answer["content_base64"], validate=True)
            extra = {name: value for name, value in extra.items() if name.lower() != "content-type"}
            if status in (204, 304) or (status == 202 and answer is None):
                data = b""
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            for name, value in extra.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = respond

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer(("0.0.0.0", port), Handler)


def main(argv):
    parser = argparse.ArgumentParser(description="A stand-in HTTP service driven by JSON files.")
    parser.add_argument("--config", action="append", required=True, help="a JSON file; repeat to merge later files into earlier ones")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--ledger", help="also append each record to this JSONL file")
    parser.add_argument("--state", help="keep the collections in this <svc>.state.json file, and the first ones in <svc>.initial.json")
    options = parser.parse_args(argv)
    if options.state and not options.state.endswith(".state.json"):
        parser.error("--state names a file ending in .state.json")
    configs = []
    for path in options.config:
        with open(path, encoding="utf-8") as source:
            configs.append(json.load(source))
    name = None if options.state else os.path.splitext(os.path.basename(options.config[0]))[0]
    service = Service(merge(configs), options.ledger, options.state, name=name)
    if service.pending:
        boundary_server(service)
    server(service, options.port).serve_forever()


if __name__ == "__main__":
    main(sys.argv[1:])
