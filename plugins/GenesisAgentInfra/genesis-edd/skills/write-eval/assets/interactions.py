"""Link recorded inputs to provider receipts without exposing their contents."""
import hashlib
import json
import re
from datetime import datetime
from urllib.parse import parse_qs
from slack_events import _accepted, _card, _identity, _items, _text, action_payload, select_message


def possible_crossed_controls(receipts, *, channel, action_id, block_id=None):
    """Count selected buttons in reciprocal pairs, never infer their private bindings."""
    from collections import Counter

    active = {}
    for row in receipts:
        entry = _accepted(row)
        if not entry:
            continue
        method = str(entry.get("path", "")).removeprefix("/api")
        if method not in ("/chat.postMessage", "/chat.update", "/chat.delete"):
            continue
        chan, stamp = _identity(entry)
        if chan == channel:
            # Edits, deletions and duplicate identities invalidate the original controls.
            active[stamp] = row if method == "/chat.postMessage" and stamp not in active else None

    occurrences, pairs = Counter(), {}
    for row in active.values():
        if row is None:
            continue
        _, card = _card(row)
        buttons = []
        for block in card["blocks"]:
            if block.get("type") == "actions":
                buttons.extend((block, element) for element in _items(block, "elements"))
            elif block.get("type") == "section" and "accessory" in block:
                buttons.append((block, block["accessory"]))
        # A value shared by a third card cannot identify this pair uniquely,
        # even if that card has too few buttons to be a candidate itself.
        occurrences.update({b["value"] for _, b in buttons if isinstance(b, dict) and _text(b.get("value"))})
        if len(buttons) < 3 or any(block is not buttons[0][0] or not isinstance(b, dict)
                                   or b.get("type") != "button" or not _text(b.get("action_id"))
                                   or not _text(b.get("value")) for block, b in buttons):
            continue
        if block_id is not None and buttons[0][0].get("block_id") != block_id:
            continue
        values = {b["action_id"]: b["value"] for _, b in buttons}
        if len(values) != len(buttons) or action_id not in values:
            continue
        selected = values.pop(action_id)
        peers = set(values.values())
        if len(peers) == 1 and selected not in peers:
            pairs[selected, peers.pop()] = frozenset(values)
    # Require matching action sets and two corroborating peers per card.
    return sum(1 for (a, b), actions in pairs.items()
               if occurrences[a] == occurrences[b] == 2 and pairs.get((b, a)) == actions)


class _InteractionMismatch(Exception):
    pass


class _HandoffFailure(_InteractionMismatch):
    """A downstream mismatch proved after the callback and evidence checks."""


def _interaction_check(stage, instruction, evidence, result, required):
    def require(ok, reason):
        if not ok:
            raise _InteractionMismatch(reason)

    def at(value):
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            raise ValueError()
        return dt.timestamp()

    def same_json(left, right):
        return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(right, sort_keys=True, allow_nan=False)

    def recipient(value):
        if isinstance(value, str):
            return bool(value.strip())
        return (type(value) is int or isinstance(value, float) and value.is_integer()) and abs(value) < 2**53

    def ledger(service):
        rows = services[service]["ledger"]
        if not required:
            return rows
        # An unavailable ledger must never look like a completed run with zero writes.
        if not isinstance(rows, list):
            raise ValueError()
        for row in rows:
            if (not isinstance(row["method"], str) or not row["method"].strip()
                    or not isinstance(row["path"], str) or not row["path"].startswith("/")
                    or type(row["status"]) is not int or not 100 <= row["status"] <= 599):
                raise ValueError()
            received = at(row["time"])
            if "provider_time" in row or "dispatched_at" in row:
                if at(row["dispatched_at"]) > received:
                    raise ValueError()
            # A missing Slack receipt could hide another card, edit or deletion.
            if (service == "slack" and row["method"] == "POST" and row["status"] == 200
                    and row["path"].removeprefix("/api") in ("/chat.postMessage", "/chat.update", "/chat.delete")
                    and type(row["response"]["ok"]) is not bool):
                raise ValueError()
        return rows

    def field(obj, path):
        for key in path.split("."):
            obj = obj[int(key) if isinstance(obj, list) and key.isdigit() else key]
        require(not isinstance(obj, (list, dict)), "Expected scalar field")
        return obj

    def envelope(template, actual):
        if isinstance(template, dict) and "$event" in template:
            require(len(template) == 1, "Invalid event marker")
            markers.append((template["$event"], actual))
        elif isinstance(template, dict) and isinstance(actual, dict) and template.keys() == actual.keys():
            for key, item in template.items():
                envelope(item, actual[key])
        elif isinstance(template, list) and isinstance(actual, list) and len(template) == len(actual):
            for item, received in zip(template, actual):
                envelope(item, received)
        else:
            require(same_json(template, actual), "Caller envelope differs")

    n, services, replies = stage["record"], evidence["services"], evidence["replies"]
    require(type(n) is int and n > 0, "Invalid event record")
    call, markers = replies[n - 1], []
    lines = [s for s in instruction.splitlines() if s.strip()]
    envelope(json.loads(lines[n - 1]), json.loads(call["stdin"]))
    require(len(markers) == 1, "Expected one callback")
    spec, request = markers[0]
    require(stage["event"] == {"service": "slack", "name": "block_actions"} and
            all(spec[k] == v for k, v in stage["event"].items()), "Event type differs")
    form = parse_qs(request["raw_body"], keep_blank_values=True, strict_parsing=True)
    require(set(form) == {"payload"} and len(form["payload"]) == 1, "Unexpected form fields")
    payload, headers = json.loads(form["payload"][0]), request["headers"]
    clicked, start = float(payload["actions"][0]["action_ts"]), at(call["started_at"])
    require(-0.001 <= start - clicked <= 300 and start <= at(call["finished_at"]), "Invalid callback timing")
    require(headers["X-Slack-Request-Timestamp"] == str(int(clicked)) and
            headers["Content-Type"] == "application/x-www-form-urlencoded" and
            re.fullmatch("v0=[0-9a-f]{64}", headers["X-Slack-Signature"]), "Invalid callback headers")
    rows = [r for r in ledger("slack") if at(r["time"]) < min(start, clicked)]
    try:
        card = select_message(rows, channel=spec["channel"], contains=spec["contains"])
        expected = action_payload(card, actor=spec["actor"], action_id=spec["action_id"],
                                  team=spec.get("team"), block_id=spec.get("block_id"), now=clicked)
    except ValueError:
        raise _InteractionMismatch("Missing or ambiguous card or button") from None
    require(same_json(payload, expected), "Callback differs from the selected button or message")
    # This is a consistency hint about other controls. It never grades a
    # callback, including when a separate message cannot be inspected.
    try:
        crossed = possible_crossed_controls(rows, channel=spec["channel"], action_id=spec["action_id"],
                                            block_id=spec.get("block_id"))
    except (TypeError, ValueError, KeyError, AttributeError, RecursionError):
        crossed = 0
    if crossed:
        result["possible_crossed_controls"] = crossed
    if "handoff" not in stage:
        return "Observed the selected button in recorded input"

    target = stage["handoff"]
    m = target["record"]
    require(type(m) is int and m >= n, "Invalid handoff record")
    if required:
        # Establish that the requested comparison was possible before judging a missing write.
        worker = replies[m - 1]
        begin, end = at(worker["started_at"]), at(worker["finished_at"])
        require(begin <= end and (m == n or begin >= at(call["finished_at"])), "Invalid handoff invocation timing")
        where, equals = target["where"], target["equals"]
        require(target["method"] in ("POST", "PUT", "PATCH") and re.fullmatch(r"/[^*{}\s]*", target["path"])
                and where and equals and where.keys().isdisjoint(equals)
                and all(k.startswith("body.") for k in where.keys() | equals.keys()),
                "Invalid handoff route, recipient or mapping")
        require(any(map(recipient, where.values()))
                and all(isinstance(v, bool) or recipient(v) for v in where.values()), "Missing handoff recipient")
        for source in equals.values():
            require(source == "text" or source.startswith("blocks."), "Invalid approved text mapping")
            approved = field(expected["message"], source)
            require(isinstance(approved, str) and approved.strip(), "Selected message lacks nonempty approved text")
    writes = [r for r in ledger(target["service"]) if r["method"] == target["method"]
              and r["path"] == target["path"] and 200 <= r["status"] < 300]
    if len(writes) != 1:
        raise _HandoffFailure("Expected one successful request on the target route")
    write, worker = writes[0], replies[m - 1]
    received = at(write["time"])
    sent = at(write.get("dispatched_at", write["time"]))
    if not (sent > start and at(worker["started_at"]) <= sent <= received <= at(worker["finished_at"])):
        raise _HandoffFailure("Request outside the specified invocation or before callback")
    require(target["equals"] and target.get("where"), "Missing handoff mapping or recipient")
    if required and "body" not in write:
        raise ValueError()

    def request_field(path):
        try:
            return field(write, path)
        except (KeyError, IndexError, TypeError, _InteractionMismatch):
            if required:
                raise _HandoffFailure("Required field absent or invalid in request body") from None
            raise

    fields = {}
    for path, literal in target["where"].items():
        fields[path] = request_field(path)
        if not same_json(fields[path], literal):
            raise _HandoffFailure("Request field differs")
    for path, source in target["equals"].items():
        fields[path] = request_field(path)
        if not same_json(fields[path], field(expected["message"], source)):
            raise _HandoffFailure("Message field differs")
    # Make the comparison independently checkable against the selected
    # message even when the case does not publish request bodies.
    encoded = json.dumps(fields, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    result["fields_sha256"] = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    if type(write.get("seq")) is int:
        result["request_seq"] = write["seq"]
    return "Observed the selected button and one matching subsequent HTTP request"


def observe(stages, instruction, evidence):
    """Only explicit required handoffs receive a result. The host verifies input provenance."""
    results = []
    for stage in stages:
        if not isinstance(stage, dict) or "event" not in stage:
            continue
        result = {"record": stage.get("record") if type(stage.get("record")) is int else None}
        if isinstance(stage.get("handoff"), dict) and type(stage["handoff"].get("record")) is int:
            result["handoff_record"] = stage["handoff"]["record"]
        required = isinstance(stage.get("handoff"), dict) and stage["handoff"].get("required") is True
        if required:
            result["handoff_result"] = "unknown"
        try:
            reason = _interaction_check(stage, instruction, evidence, result, required)
            result.update(observation="matched", reason=reason)
            if required:
                result["handoff_result"] = "pass"
        except _InteractionMismatch as err:
            result.update(observation="not_matched", reason=str(err))
            if required and isinstance(err, _HandoffFailure):
                result["handoff_result"] = "fail"
        except (TypeError, ValueError, KeyError, IndexError, AttributeError, OverflowError, RecursionError):
            result.update(observation="unknown", reason="Missing or malformed interaction evidence")
        results.append(result)
    return results
