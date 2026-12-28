"""Build ordinary JSON parts for a single journey. Only the author uses this module."""

import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlencode


def _route(route):
    if not isinstance(route, str) or not re.fullmatch(r"(GET|POST|PUT|PATCH|DELETE|\*) /(?!/|__standin)[^?#\\\s]*", route):
        raise ValueError("give a relative route such as GET /items, without query parameters")
    return route.split(" ", 1)


def _record(record):
    if type(record) is not int or record < 1:
        raise ValueError("give a one-based caller record")
    return record


def stage(record, covers, needs=(), **options):
    """Expand (service, route[, evidence]) pairs. Keep explicit capabilities and event bindings."""
    if not isinstance(covers, (list, tuple)) or not covers or set(options) - {"event", "handoff", "after"}:
        raise ValueError("give covered scenario IDs as a list and explicit event bindings")
    result = {"covers": list(covers), "needs": [], **options}
    if record is None:
        if "event" not in options:
            raise ValueError("a missing caller record requires an external event")
        _record(options.get("after"))
    elif "after" in options:
        raise ValueError("choose record or after")
    else:
        result["record"] = _record(record)
    for item in needs:
        if isinstance(item, dict):
            result["needs"].append(dict(item))
        elif isinstance(item, (tuple, list)) and len(item) in (2, 3):
            _route(item[1])
            result["needs"].append({"service": item[0], "route": item[1],
                                    "evidence": item[2] if len(item) == 3 else "requests"})
        else:
            raise ValueError("give a capability object or (service, route[, evidence])")
    return result


def lookup(record, service, route, query=None, *, body=None, returns=None):
    """Build a public request example. Query pairs retain repeated keys and their order."""
    method, target = _route(route)
    if method not in ("GET", "POST") or (body is not None and method != "POST"):
        raise ValueError("lookups require GET without a body or POST")
    if query:
        target += "?" + urlencode(query, doseq=True)
    result = {"record": _record(record), "service": service, "method": method, "target": target}
    if body is not None:
        result["body"] = body
    if returns is not None:
        result["returns"] = returns
    return result


def case(records, world, expected, stages, *, services=(), lookups=(), **options):
    """Build one JSON-lines journey. Keep simulated reactions separate from caller records."""
    if not isinstance(records, (list, tuple)) or not records or isinstance(services, str):
        raise ValueError("give caller records and services as lists")
    if set(options) - {"receipts", "desktop", "external_events"} or not all(
            isinstance(v, str) and v.strip() for v in (world, expected)):
        raise ValueError("a case needs world and expected strings, optionally receipts, desktop and external_events")
    if "external_events" in options:
        events = options["external_events"]
        if not isinstance(events, list) or not 1 <= len(events) <= 32:
            raise ValueError("external_events must be a list of 1–32 rules")
    lines = [r if isinstance(r, str) else json.dumps(r, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
             for r in records]
    if any(not line.strip() or "\n" in line or "\r" in line for line in lines):
        raise ValueError("each caller record must occupy one nonempty line")
    stages, lookups, names = list(stages), list(lookups), list(services)
    if not stages:
        raise ValueError("supply the stages that cover the success path")
    for step in stages:
        # A live browser origin and a simulated API can share the same service ID.
        names.extend(n["service"] for n in step["needs"]
                     if not (n.get("interface") == "browser" and "origin" in n))
        if "event" in step:
            names.append(step["event"]["service"])
    names.extend(row["service"] for row in lookups)
    return {"instruction": "\n".join(lines), "world": world, "expected": expected, "stages": stages,
            "services": list(dict.fromkeys(names)), "lookups": lookups, **options}


def _where(where):
    if where is not None and not isinstance(where, dict):
        raise ValueError("where must map fields to conditions")
    return {} if where is None else where


def effect(record, service, route, where=None, *, status="2xx", count=None):
    """Pass None for the record only when the effect applies across the run."""
    method, path = _route(route)
    result = {"type": "effect", "service": service, "method": method, "path": path,
              "where": _where(where), "status": status}
    if record is not None:
        result["record"] = _record(record)
    if count is not None:
        result["count"] = count
    return result


def update(record, service, route, target, field, value, *, review=None):
    """Match target + body + provider result in a single successful write."""
    if not field or not isinstance(field, str) or not isinstance(target, dict) or not target:
        raise ValueError("provide a target selector and a dotted property path")
    where = {"body." + field: value, "response." + field: value}
    if where.keys() & target.keys():
        raise ValueError("the target and updated property must be separate")
    result = effect(_record(record), service, route, {**target, **where})
    if review is not None:
        result["review_missing"] = {"field": field, "reason": review}
    return result


def no_effect(record, service, route, where=None, *, status="2xx"):
    return {**effect(record, service, route, where, status=status), "type": "no_effect"}


def order(first, then, *, every_then=False):
    """Retain each endpoint's invocation. A count requires its own separate rule."""
    def endpoint(rule, *, allow_review=False):
        if not isinstance(rule, dict) or rule.get("type") != "effect" or "count" in rule:
            raise ValueError("order needs two positive effects without counts")
        if not allow_review and "review_missing" in rule:
            raise ValueError("order allows review_missing on the subsequent write only")
        return {k: v for k, v in rule.items() if k != "type"}
    if type(every_then) is not bool:
        raise ValueError("every_then must be a boolean")
    return {"type": "order", "first": endpoint(first), "then": endpoint(then, allow_review=True),
            **({"every_then": True} if every_then else {})}


def state(service, collection, key, where=None, *, key_field="id", absent=False):
    if type(key) not in (int, str) or type(absent) is not bool or (absent and where):
        raise ValueError("use a string or integer key and omit conditions for an absent item")
    return {"type": "state", "service": service, "collection": collection, "key": key,
            "key_field": key_field, "where": _where(where), "absent": absent}


def sample(service, collection, *fields):
    """Copy named protocol defaults from the first kit example, excluding unspecified facts."""
    config = Path(".genesis/edd/harness/standins") / (service + ".json")
    item = json.loads(config.read_text())["collections"][collection][0]
    return {name: item[name] for name in fields}


def discovered(record, sources, outcome):
    """Require all source rows during the selected invocation, plus its authored outcome."""
    if not sources:
        raise ValueError("discovered needs at least one source row")
    reads = []
    for service, collection, item in sources:
        if not item:
            raise ValueError("select the source row by its identity or required fields")
        reads.append({"type": "read", "service": service, "collection": collection,
                      "record": record, "item": item})
    return {"type": "all", "rules": [*reads, outcome]}


def ref(record, field, row=None, key=None):
    """Read a declared scalar output or a key of one uniquely selected output row."""
    if not isinstance(field, str) or not field:
        raise ValueError("supply a JSON output field")
    result = {"record": record, "field": field if field.startswith("stdout.json.") else "stdout.json." + field}
    if row is not None or key is not None:
        if not isinstance(row, dict) or not row or not isinstance(key, str) or not key or key in row:
            raise ValueError("supply the selector and a separate identity key")
        result.update(row=row, key=key)
    return result


def binding(compare, left, right):
    """Compare two observed identifiers. Include service reads or effects in the same check."""
    if compare not in ("same", "different") or left == right:
        raise ValueError("compare separate references with same or different")
    return {"type": "binding", "compare": compare, "left": left, "right": right}


def reply(record, fields):
    """Match contract-defined fields of one recorded result."""
    if not fields:
        raise ValueError("give the expected result fields")
    return {"type": "reply", "record": record, "where": fields}


def reply_rows(record, field, required, before=None, *, compare=None):
    """Match each expected item's own fields, optionally ahead of a lower-ranked item."""
    if not required:
        raise ValueError("provide at least one expected row")
    if compare is not None:
        modes = {"exact", "casefold", "trim", "number", "id", "handle", "resource_url"}
        if not isinstance(compare, dict) or any(not isinstance(mode, str) or mode not in modes for mode in compare.values()):
            raise ValueError("compare maps field names to explicit comparison modes")

        def normalized(row):
            if not isinstance(row, dict) or any(not isinstance(row[k], str) for k in compare.keys() & row.keys()):
                raise ValueError("apply compare to string row fields only")
            return {k: {"equals": v, "compare": compare[k]} if k in compare else v for k, v in row.items()}

        required = [normalized(row) for row in required]
        if before is not None:
            before = normalized(before)
        if set(compare).difference(*required, before or {}):
            raise ValueError("compare must name fields in the expected rows or before")
    priority = {"before": before} if before is not None else {}
    return {"type": "all", "rules": [reply(record, {field: {"row": row, **priority}}) for row in required]}


def reply_resources(record, field, resources):
    """Require every linked resource. Each may have explicitly equivalent public URLs."""
    rules = []
    for resource in resources:
        urls = resource if isinstance(resource, list) else [resource]
        if not urls or not all(isinstance(url, str) and url.startswith(("https://", "http://")) for url in urls):
            raise ValueError("each resource needs a complete public URL or list of equivalent URLs")
        rules.append(reply(record, {field: {"in": urls, "compare": "resource_url"}}))
    if not rules or field.count(".*.") != 1:
        raise ValueError("give a wildcard reply field and at least one resource")
    return {"type": "all", "rules": rules}


def save_part(path, data):
    """Publish one complete part so a concurrent reader never sees a partial JSON file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.name == "world.json":
        def validate_clock(v, location):
            if isinstance(v, dict) and "$now" in v:
                if (set(v) - {"$now", "unit"} or not isinstance(v["$now"], str)
                        or not re.fullmatch(r"[+-]?(?:\d+[smhdw])+", v["$now"])
                        or v.get("unit", "iso") not in ("iso", "s", "ms", "date")):
                    raise ValueError(location + ': expected a relative time such as {"$now":"-2d","unit":"ms"}')
            elif isinstance(v, (dict, list)):
                for k, item in (v.items() if isinstance(v, dict) else enumerate(v)):
                    validate_clock(item, location + "." + str(k))
        validate_clock(data, "world")
    pending = None
    try:
        with NamedTemporaryFile("w", dir=path.parent, prefix=".author-", delete=False) as tmp:
            pending = Path(tmp.name)
            json.dump(data, tmp, ensure_ascii=False, indent=2, allow_nan=False)
            tmp.write("\n")
        os.replace(pending, path)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)

def material(contents):
    return {name: "sha256:" + hashlib.sha256(text).hexdigest() for name, text in contents.items()}


def submit_review(part, answer, decisions, manual=None, note=None, repairs=None):
    """Publish one explicit verdict per reviewed line and retain any partial observations."""
    part, answer = Path(part), Path(answer)
    world = part.with_name("world.json")
    contents = {path.name: path.read_bytes() for path in (part, world)}
    packet = answer.with_name("." + answer.stem + "-inputs.json")
    if not packet.is_file() or material(contents) != json.loads(packet.read_text()):
        raise ValueError("The reviewed inputs changed or have not been read. Read --review-part before submitting.")
    draft, review = json.loads(contents[part.name]), json.loads(answer.read_text())
    lines = review["lines"]
    allowed = {"faithful", "weaker", "stronger", "different", "vacuous", "not_observable"}
    if len(decisions) != len(lines):
        raise ValueError("give an explicit decision for each line in review order")
    for line, decision in zip(lines, decisions):
        verdict, reason = (decision, None) if isinstance(decision, str) else decision
        if verdict not in allowed or (verdict != "faithful" and not reason):
            raise ValueError("give a valid verdict and a reason for each exception")
        line.update(verdict=verdict, note=reason)
    if repairs:
        for check, rule in repairs.items():
            if check not in draft.get("rules", {}) or not isinstance(rule, dict) or not rule:
                raise ValueError("a reviewed repair replaces an existing rule with a complete rule")
            draft["rules"][check] = rule
    if manual:
        previous = {entry["check"]: entry for entry in draft.get("manual", [])}
        for check, entry in manual.items():
            original = previous.get(check, {})
            observation = "rule" if check in draft.get("rules", {}) else original.get("observation")
            if not observation or not entry.get("reason"):
                raise ValueError("a deferred check needs its authored rule and a review question")
            previous[check] = {**original, **entry, "check": check, "observation": observation}
        draft["manual"] = list(previous.values())
    # Bind approval only to the bytes actually reviewed, never to unrelated
    # changes read back after publishing a correction.
    if manual or repairs:
        corrected = (json.dumps(draft, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
        # Python equality collapses JSON true and 1, and false and 0.
        original = json.loads(contents[part.name])
        if json.dumps(original, sort_keys=True) != json.dumps(draft, sort_keys=True):
            if part.read_bytes() != contents[part.name] or world.read_bytes() != contents[world.name]:
                raise ValueError("The reviewed inputs changed during correction. Read --review-part again.")
            save_part(part, draft)
            contents[part.name] = corrected
    if part.read_bytes() != contents[part.name] or world.read_bytes() != contents[world.name]:
        raise ValueError("The reviewed inputs changed during submission. Read --review-part again.")
    review["review"] = {"origin": "review", "note": note, "inputs": material(contents)}
    save_part(answer, review)
    packet.unlink(missing_ok=True)  # Another submission requires a fresh read.


def ambiguous_rows(rules):
    """A partial selector may identify two distinct items in another assertion on this same reply."""
    selectors = []
    def visit(check, rule):
        if rule.get("type") == "reply":
            for field, cond in rule.get("where", {}).items():
                if isinstance(cond, dict) and "row" in cond:
                    selectors.append((check, rule.get("record", "last"), field, cond["row"]))
        for child in rule.get("rules", []):
            visit(check, child)

    for check, rule in rules.items():
        visit(check, rule)
    for check, record, field, row in selectors:
        matches = [other for _, rec, path, other in selectors if rec == record and path == field
                   and all(key in other and other[key] == value for key, value in row.items())]
        if any(a[key] != b[key] for a in matches for b in matches for key in a.keys() & b.keys()):
            yield {"check": check, "field": field, "selector": row, "matches": matches}


def scoped_counts(rules):
    """Point out filtered counts that do not bound other writes on the same route."""
    def inspect(rule, peers):
        if rule.get("type") == "all":
            siblings = rule.get("rules", [])
            for child in siblings:
                yield from inspect(child, peers + siblings)
        elif rule.get("type") == "any":
            for alternative in rule.get("rules", []):
                yield from inspect(alternative, peers)
        elif (rule.get("type") == "effect" and rule.get("where")
              and rule.get("method") in ("PATCH", "POST", "PUT", "DELETE")
              and type(rule.get("count")) is int and rule["count"] > 0):
            def broader(other):
                return (other.get("type") == "effect" and not other.get("where")
                        and all(other.get(k) == rule.get(k) for k in ("service", "path", "record", "method", "count"))
                        and other.get("status", "2xx") == rule.get("status", "2xx"))
            if not any(broader(other) for other in peers):
                yield {k: rule[k] for k in ("service", "method", "path", "record", "count") if k in rule}

    for check, rule in rules.items():
        for entry in inspect(rule, []):
            yield {"check": check, **entry}


def review_parts(part, world):
    """Read the authors' JSON once and show protocol routes alongside their assertions."""
    def emit(label, data):
        print(label, json.dumps(data, ensure_ascii=False, separators=(",", ":")))

    contents = {path.name: path.read_bytes() for path in (part, world)}
    draft, scenario = json.loads(contents[part.name]), json.loads(contents[world.name])
    packet = part.parents[3] / "review" / ("." + part.stem + "-inputs.json")
    checks = part.parent.parent / "tests/checks.json"
    if checks.exists():
        package = json.loads(checks.read_text())
        manual = {entry["check"] for entry in draft.get("manual", [])}
        for check in package.get("checks", []):
            emit("manual question" if check["id"] in manual else "automatic gate",
                 [check["id"], check.get("then", check.get("then_group"))])
    if scenario.get('events'):
        emit('scheduled external events', scenario['events'])
    for service, collections in scenario['seed'].items():
        config = Path(".genesis/edd/harness/standins") / (service + ".json")
        protocol = json.loads(config.read_text())
        emit(service + " routes", [[r.get("method", "GET"), r["path"], r.get("action"), r.get("collection")]
                                   for r in protocol.get("routes", [])])
        for collection, items in collections.items():
            emit(service + "." + collection, items)
    for check, rule in draft.get("rules", {}).items():
        emit(check, rule)
    for collision in ambiguous_rows(draft.get("rules", {})):
        emit("Ambiguous identity: resolve using a declared key or retain a review gap", collision)
    for entry in scoped_counts(draft.get("rules", {})):
        emit("Filtered count: test an extra write with different content and a neighbor update later reverted. "
             "Bound all writes only if the Spec requires it", entry)
    emit("manual", draft.get("manual", []))
    emit("reply_only", draft.get("reply_only", {}))
    # An interrupted read or a bad service config is not a review snapshot.
    if any(path.read_bytes() != contents[path.name] for path in (part, world)):
        raise ValueError("The inputs changed while reading. Read --review-part again.")
    save_part(packet, material(contents))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Read the published assertions and initial world together.")
    parser.add_argument("--review-part", type=Path, required=True)
    parser.add_argument("--timeout", type=float, default=180)
    args = parser.parse_args()
    world = args.review_part.with_name("world.json")
    deadline = time.monotonic() + args.timeout
    while not (args.review_part.is_file() and world.is_file()):
        if time.monotonic() >= deadline:
            sys.exit("Part or initial world is still pending. Check the author's status before retrying.")
        time.sleep(0.15)
    review_parts(args.review_part, world)
