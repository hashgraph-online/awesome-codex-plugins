"""Build a message-button callback from a sealed test service's own receipt.

Use only trusted, ordered Slack ledger data from the current journey. This
module never reads application state, accesses credentials or opens a socket.
"""
import hashlib
import hmac
import json
import math
import time
from urllib.parse import urlencode


def _accepted(row):
    """Unwrap a hosted event or a local stand-in ledger entry."""
    if not isinstance(row, dict) or row.get("service", "slack") != "slack":
        return None
    entry = row.get("entry", row)
    if not isinstance(entry, dict) or entry.get("method") != "POST" or entry.get("status") != 200:
        return None
    response = entry.get("response")
    if not isinstance(response, dict) or response.get("ok") is not True:
        return None
    return entry


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _identity(entry):
    response = entry["response"]
    message = response.get("message", {})
    if not isinstance(message, dict):
        raise ValueError("Invalid Slack message receipt")
    channel, stamp = response.get("channel"), response.get("ts")
    if (not _text(channel) or not _text(stamp) or message.get("ts", stamp) != stamp
            or message.get("channel", channel) != channel):
        raise ValueError("Missing or inconsistent Slack message identity")
    return channel, stamp


def _card(row):
    entry = _accepted(row)
    if not entry or entry.get("path") not in ("/chat.postMessage", "/api/chat.postMessage"):
        raise ValueError("Expected a successful Slack message post")
    channel, stamp = _identity(entry)
    body = entry.get("body")
    if not isinstance(body, dict) or not _text(body.get("channel")):
        raise ValueError("Missing Slack post body")
    message = entry["response"].get("message", {})
    # A provider echo represents the rendered card. Some simulators return
    # only the assigned timestamp, so recover the submitted blocks there.
    blocks = message.get("blocks", body.get("blocks", []))
    if isinstance(blocks, str):
        try:
            blocks = json.loads(blocks)
        except ValueError:
            raise ValueError("Invalid Slack blocks") from None
    if not isinstance(blocks, list) or not all(isinstance(b, dict) for b in blocks):
        raise ValueError("Invalid Slack blocks")
    card = {key: message[key] for key in ("user", "bot_id", "thread_ts") if key in message}
    card.update(type="message", ts=stamp, text=message.get("text", body.get("text", "")), blocks=blocks)
    return channel, card


def _items(block, name):
    items = block.get(name, [])
    if not isinstance(items, list):
        raise ValueError("Invalid Slack block contents")
    return items


def _visible(blocks):
    for block in blocks:
        for field in [block.get("text"), *_items(block, "fields"), *_items(block, "elements"), block.get("accessory")]:
            if not isinstance(field, dict):
                continue
            text = field.get("text")
            if isinstance(text, dict):
                text = text.get("text")
            if _text(text):
                yield text


def select_message(receipts, *, channel, contains):
    """Select one message by its channel and literal visible text terms.

    Edits and deletes invalidate original buttons. Reject ambiguous selections.
    """
    terms = [contains] if isinstance(contains, str) else contains
    if not _text(channel) or not isinstance(terms, (list, tuple)) or not terms or not all(map(_text, terms)):
        raise ValueError("Specify a Slack channel and nonempty visible message terms")
    active = {}
    for row in receipts:
        entry = _accepted(row)
        if not entry:
            continue
        method = str(entry.get("path", "")).removeprefix("/api")
        if method not in ("/chat.postMessage", "/chat.update", "/chat.delete"):
            continue
        chan, stamp = _identity(entry)
        if chan != channel:
            continue
        if method != "/chat.postMessage":
            active.pop(stamp, None)
            continue
        _, card = _card(row)
        rendered = list(_visible(card["blocks"])) if card["blocks"] else [card["text"]]
        if all(any(_text(line) and term in line for line in rendered) for term in terms):
            if stamp in active:
                raise ValueError("Duplicate Slack post receipt")
            active[stamp] = row
    if len(active) != 1:
        raise ValueError(f"Expected one matching Slack message, found {len(active)}")
    return next(iter(active.values()))


def action_payload(receipt, *, actor, action_id, team=None, block_id=None, now=None):
    """Build the unsigned event for the observed button on one accepted card."""
    if not _text(actor) or not _text(action_id) or any(
            v is not None and not _text(v) for v in (team, block_id)):
        raise ValueError("Invalid Slack action selector")
    channel, card = _card(receipt)
    matches = []
    for block in card["blocks"]:
        if block_id is not None and block.get("block_id") != block_id:
            continue
        if block.get("type") == "actions":
            elements = _items(block, "elements")
        elif block.get("type") == "section":
            elements = [block.get("accessory")]
        else:
            continue
        for element in elements:
            if (isinstance(element, dict) and element.get("type") == "button"
                    and element.get("action_id") == action_id):
                matches.append((block.get("block_id"), element))
    if len(matches) != 1:
        raise ValueError(f"Expected one matching Slack button, found {len(matches)}")
    selected, button = matches[0]
    instant = time.time() if now is None else now
    if type(instant) not in (float, int) or not math.isfinite(instant) or instant <= 0:
        raise ValueError("Invalid Slack event clock")
    action = {k: button[k] for k in ("type", "action_id", "text", "value") if k in button}
    action["action_ts"] = f"{instant:.6f}"
    if selected is not None:
        action["block_id"] = selected
    payload = {
        "type": "block_actions",
        "user": {"id": actor},
        "channel": {"id": channel},
        "container": {"type": "message", "channel_id": channel, "message_ts": card["ts"], "is_ephemeral": False},
        "message": card,
        "actions": [action],
    }
    if team is not None:
        payload["team"] = {"id": team}
        payload["user"]["team_id"] = team
    return payload


def block_actions(receipt, *, actor, action_id, secret, team=None, block_id=None, now=None):
    """Sign a simulated interaction at delivery time."""
    prefix = "genesis-test-"
    if not isinstance(secret, str) or not secret.startswith(prefix) or not _text(secret[len(prefix):]):
        raise ValueError("Slack events require a synthetic signing secret")
    payload = action_payload(receipt, actor=actor, action_id=action_id, team=team, block_id=block_id, now=now)
    stamp = payload["actions"][0]["action_ts"].split(".")[0]
    raw = urlencode({"payload": json.dumps(payload, ensure_ascii=False, separators=(",", ":"))})
    base = ("v0:" + stamp + ":" + raw).encode("ascii")
    signature = "v0=" + hmac.new(secret.encode(), base, hashlib.sha256).hexdigest()
    return {"raw_body": raw, "headers": {
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Slack-Request-Timestamp": stamp,
        "X-Slack-Signature": signature,
    }}


async def start_service_relay(environment, service):
    """Return a loopback base URL for a service in a sealed main container."""
    import re
    from pathlib import Path
    if not isinstance(service, str) or not re.fullmatch("[a-z][a-z0-9_-]*", service):
        raise ValueError("Invalid service name")
    dest = "/root/edd_relay_" + service + ".py"
    await environment.upload_file(Path(__file__).with_name("service_relay.py"), dest)
    result = await environment.exec(command="python3 -I " + dest + " " + service, user="root")
    if result.return_code or not re.fullmatch(r"http://127\.0\.0\.1:[0-9]+(/api)?", result.stdout.strip()):
        raise RuntimeError("Cannot start the isolated transport")
    return result.stdout.strip()


async def start_slack_relay(environment):
    return await start_service_relay(environment, "slack")


def resolve(value, receipts, secret):
    """Expand one explicit callback marker, leaving all unrelated inputs alone."""
    seen = []

    def visit(item):
        if isinstance(item, list):
            return [visit(v) for v in item]
        if not isinstance(item, dict):
            return item
        if "$event" not in item:
            return {k: visit(v) for k, v in item.items()}
        spec = item["$event"]
        if seen or len(item) != 1 or not isinstance(spec, dict):
            raise ValueError("Expected one isolated callback marker")
        seen.append(spec)
        fields = {"service", "name", "channel", "contains", "action_id", "actor", "team", "block_id"}
        if set(spec) - fields or spec.get("service") != "slack" or spec.get("name") != "block_actions":
            raise ValueError("Unsupported callback marker")
        receipt = select_message(receipts, channel=spec["channel"], contains=spec["contains"])
        return block_actions(receipt, actor=spec["actor"], action_id=spec["action_id"],
                             team=spec.get("team"), block_id=spec.get("block_id"), secret=secret)

    return visit(value)


async def resolve_input(environment, text, secret, logs_dir, number):
    """Call just before record.py. Only synthetic, event-bearing inputs are retained."""
    obj = json.loads(text)
    if '"$event"' not in json.dumps(obj):
        return text
    rows = await environment.exec(command="cat /root/edd-slack.jsonl", user="root")
    if rows.return_code:
        raise RuntimeError("Current Slack receipts unavailable")
    resolved = resolve(obj, [json.loads(line) for line in rows.stdout.splitlines()], secret)
    result = json.dumps(resolved, ensure_ascii=False, separators=(",", ":"))
    with (logs_dir / "callbacks.jsonl").open("a", encoding="utf-8") as log:
        log.write(json.dumps({"record": number, "stdin": result}, ensure_ascii=False) + "\n")
    return result
