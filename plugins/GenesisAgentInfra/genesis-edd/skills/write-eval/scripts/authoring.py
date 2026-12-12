"""Build ordinary JSON parts for a single journey. Only the author uses this module."""

import hashlib
import json
import os
import sys
import time
from pathlib import Path
from tempfile import NamedTemporaryFile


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


def reply(record, fields):
    """Match contract-defined fields of one recorded result."""
    if not fields:
        raise ValueError("give the expected result fields")
    return {"type": "reply", "record": record, "where": fields}


def reply_rows(record, field, required, before=None):
    """Match each expected item's own fields, optionally ahead of a lower-ranked item."""
    if not required:
        raise ValueError("provide at least one expected row")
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
    if manual or repairs:
        save_part(part, draft)
        contents[part.name] = part.read_bytes()
    review["review"] = {"origin": "review", "note": note, "inputs": material(contents)}
    save_part(answer, review)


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


def review_parts(part, world):
    """Read the authors' JSON once and show protocol routes alongside their assertions."""
    def emit(label, data):
        print(label, json.dumps(data, ensure_ascii=False, separators=(",", ":")))

    contents = {path.name: path.read_bytes() for path in (part, world)}
    draft, seed = json.loads(contents[part.name]), json.loads(contents[world.name])["seed"]
    packet = part.parents[3] / "review" / ("." + part.stem + "-inputs.json")
    save_part(packet, material(contents))
    checks = part.parent.parent / "tests/checks.json"
    if checks.exists():
        package = json.loads(checks.read_text())
        manual = {entry["check"] for entry in draft.get("manual", [])}
        for check in package.get("checks", []):
            emit("manual question" if check["id"] in manual else "automatic gate",
                 [check["id"], check.get("then", check.get("then_group"))])
    for service, collections in seed.items():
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
    emit("manual", draft.get("manual", []))
    emit("reply_only", draft.get("reply_only", {}))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Read the published assertions and initial world together.")
    parser.add_argument("--review-part", type=Path, required=True)
    parser.add_argument("--timeout", type=float, default=120)
    args = parser.parse_args()
    world = args.review_part.with_name("world.json")
    deadline = time.monotonic() + args.timeout
    while not (args.review_part.is_file() and world.is_file()):
        if time.monotonic() >= deadline:
            sys.exit("Part or initial world is still pending. Check the author's status before retrying.")
        time.sleep(0.15)
    review_parts(args.review_part, world)
