"""One-shot, data-only actions inside a local provider. Never make an HTTP call."""
import copy
import json
import re
import threading
import time


def matches(expected, actual):
    if type(expected) != type(actual):
        return False
    if isinstance(expected, dict):
        return expected.keys() <= actual.keys() and all(matches(v, actual[k]) for k, v in expected.items())
    if isinstance(expected, list):
        return len(expected) == len(actual) and all(map(matches, expected, actual))
    return expected == actual


def accepted(method, path, status, response):
    if status == 207 or not 200 <= status < 300:
        return False
    if path == "/mcp":
        if not isinstance(response, dict) or "error" in response:
            return False
        result = response.get("result")
        if not isinstance(result, dict) or result.get("isError"):
            return False
        response = result.get("structuredContent")
    if not isinstance(response, dict):
        return True
    if any(response.get(k) for k in ("error", "errors")) or any(response.get(k) is False for k in ("ok", "success")):
        return False
    if method != "GET" and isinstance(response.get("results"), list):
        for row in response["results"]:
            if isinstance(row, dict) and (row.get("error") or row.get("errors") or row.get("success") is False
                                         or row.get("status") in ("error", "failed")):
                return False
    return True


def small(value):
    return len(json.dumps(value, allow_nan=False)) <= 16384


def bind(spec, entry=None, *, trigger=False):
    """Check a template at startup, then render it against a single immutable receipt."""
    remaining = 16384

    def reference(key):
        nonlocal remaining
        if not isinstance(key, str) or not re.fullmatch(r"(body|response)(\.[a-zA-Z0-9_-]+){1,12}", key):
            raise ValueError("Expected a reference into the trigger body or response")
        if entry is None:
            return "placeholder"
        value = entry
        for part in key.split("."):
            if isinstance(value, dict):
                value = value.get(part)
            elif isinstance(value, list) and part.isdigit() and len(part) <= 6 and int(part) < len(value):
                value = value[int(part)]
            else:
                raise ValueError("Missing event reference")
        if type(value) not in (int, float, bool, str):
            raise ValueError("Expected a non-null scalar")
        remaining -= len(json.dumps(value, allow_nan=False))
        if remaining < 0:
            raise ValueError("Event reference too large")
        return value

    def render(value, depth=0):
        if depth > 16:
            raise ValueError("Event JSON is nested too deeply")
        if isinstance(value, list):
            return [render(v, depth + 1) for v in value]
        if not isinstance(value, dict):
            return value
        if not trigger and "$ref" in value:
            if len(value) != 1:
                raise ValueError("Event $ref must be the only key")
            return reference(value["$ref"])
        return {k: render(v, depth + 1) for k, v in value.items()}

    path = spec.get("path")
    if not isinstance(path, str) or len(path) > 1024 or not path.startswith("/"):
        raise ValueError("Expected a relative event path")
    path_parts = []
    for segment in path.split("/")[1:]:
        if not trigger and segment.startswith("{") and segment.endswith("}"):
            segment = reference(segment[1:-1])
        if type(segment) not in (str, int) or not re.fullmatch(r"[\w~:@+-][\w~.:@+-]{0,255}", str(segment), re.ASCII):
            raise ValueError("Invalid event path segment")
        path_parts.append(str(segment))
    path = "/" + "/".join(path_parts)
    if path_parts[0] == "__standin" or len(path) > 1024:
        raise ValueError("Invalid event path")
    body = spec.get("body", {})
    if trigger:
        render(spec.get("response"))
        render(body)
    else:
        if not small(body):
            raise ValueError("Event body exceeds 16 KiB")
        body = render(body)
        if not small(body):
            raise ValueError("Bound event body exceeds 16 KiB")
    return path, body


class LocalEvents:
    def __init__(self, provider, name, rules, realtime):
        self.provider = provider
        self.name = name
        self.realtime = realtime
        self.waiting = {}
        self.pending = []
        self.receipts = []
        self.clock = time.time_ns() // 1000000
        if not isinstance(rules, list) or len(rules) > 32 or provider.frozen_html:
            raise ValueError("Expected at most 32 events on an ordinary service")
        for rule in rules:
            if not isinstance(rule, dict) or set(rule) - {"id", "when", "action", "delay_ms"}:
                raise ValueError("Invalid external event")
            key, delay = rule.get("id"), rule.get("delay_ms", 0)
            if not isinstance(key, str) or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]{0,63}", key) or key in self.waiting:
                raise ValueError("Invalid or duplicate event ID")
            if type(delay) != int or not 0 <= delay <= 86400000:
                raise ValueError("Expected an integer event delay in milliseconds up to one day")
            for field in ("when", "action"):
                spec = rule.get(field)
                trigger = field == "when"
                if not isinstance(spec, dict) or spec.keys() - {"service", "method", "path", "body", "response" if trigger else "actor"}:
                    raise ValueError("Invalid event " + field)
                if spec.get("service") != name or not name:
                    raise ValueError("Local events must trigger and act on their own service. Use hosted twins for cross-service events.")
                path, _ = bind(spec, trigger=trigger)
                method = spec.get("method")
                if method not in ("POST", "PATCH", "PUT", "DELETE") and not (trigger and method == "GET"):
                    raise ValueError("Invalid event method")
                if "actor" in spec and not provider.accepts_actor(spec):
                    raise ValueError("Unsupported event actor or route")
                if trigger and method == "POST" and path == "/mcp" and provider.config.get("mcp"):
                    continue
                if not any(route.get("method", "GET") in (method, "*") and regex.fullmatch(path)
                           and not route.get("binary_in") for route, regex in provider.routes):
                    raise ValueError("Event requires an existing JSON route")
            self.waiting[key] = rule
        self.provider.save_events(self.receipts)

    def observe(self, entry):
        if not accepted(entry["method"], entry["path"], entry["status"], entry["response"]):
            return
        now = self.tick()
        for key, rule in list(self.waiting.items()):
            if not matches(rule["when"], dict(entry, service=self.name)):
                continue
            del self.waiting[key]
            action = rule["action"]
            delay = rule.get("delay_ms", 0)
            receipt = {"id": key, "trigger_service": self.name, "trigger_seq": entry["seq"], "due_ms": now + delay,
                       **{k: action[k] for k in ("service", "method", "actor") if k in action}}
            try:
                receipt["path"], receipt["body"] = bind(action, entry)
            except ValueError:
                receipt.update(status="failed", reason="binding_failed", time_ms=now, after_seq=entry["seq"])
                self.receipts.append(receipt)
                self.provider.save_events(self.receipts)
                continue
            self.pending.append(receipt)
            if self.realtime and delay:
                timer = threading.Timer(delay / 1000, self.wake)
                timer.daemon = True
                timer.start()
        self.advance()

    def tick(self):
        return time.time_ns() // 1000000 if self.realtime else self.clock

    def wake(self):
        # Docker reads the evidence files directly, even if the agent never polls.
        with self.provider.transaction():
            self.advance()

    def flush(self):
        """Only the in-process fixture probe may advance its clock without sleeping."""
        if self.realtime:
            raise RuntimeError("Cannot skip time in a real trial")
        with self.provider.transaction():
            for due in sorted({item["due_ms"] for item in self.pending}):
                self.clock = due
                self.advance()

    def advance(self):
        now = self.tick()
        self.pending.sort(key=lambda item: item["due_ms"])
        while self.pending and self.pending[0]["due_ms"] <= now:
            item = self.pending.pop(0)
            item.update(time_ms=now, after_seq=self.provider.seq, status="failed")
            body = item.pop("body")
            try:
                # Isolate a failed action from the agent write that scheduled it.
                target = copy.copy(self.provider)
                target.state_path = None
                target.state = copy.deepcopy(self.provider.state)
                target.counters = copy.deepcopy(self.provider.counters)
                target.served = self.provider.served.copy()
                status, response, _ = target.external(item, body)
                item["http_status"] = status
                for key, value in (("body", body), ("response", response)):
                    if small(value):
                        item[key] = copy.deepcopy(value)
                    else:
                        item[key + "_omitted"] = True
                if accepted(item["method"], item["path"], status, response):
                    item["status"] = "delivered"
                elif 200 <= status < 300 and target.state != self.provider.state:
                    item["reason"] = "partial_failure"
                else:
                    item["reason"] = "provider_rejected"
            except Exception:
                item["reason"] = "dispatch_failed"
            if item["status"] == "delivered" or item.get("reason") == "partial_failure":
                self.provider.state, self.provider.counters, self.provider.served = target.state, target.counters, target.served
                self.provider.changed()
            self.receipts.append(item)
            self.provider.save_events(self.receipts)
