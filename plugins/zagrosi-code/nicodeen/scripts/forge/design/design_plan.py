"""A design's screens and states, as `design.json` lists them, and how to put a page into each."""
from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import time
from typing import Any, NamedTuple

from ..core import storage
from . import browser as _browser

STEPS = ("click", "hover", "type", "press", "drag", "lift", "file", "wait", "scroll")
KEYS = {"Enter": 13, "Escape": 27, "Tab": 9, "Space": 32, "ArrowUp": 38, "ArrowDown": 40, "ArrowLeft": 37, "ArrowRight": 39}
HELD = {"Alt": 1, "Control": 2, "Meta": 4, "Shift": 8}  # Keys held while another is pressed, as in Meta+K.
SITUATION = {"open", "do", "at", "storage", "network", "offline", "dark", "still"}
# What data does to a screen sooner or later. A plan shows each, or says why it cannot happen there.
CERTAIN = ("empty", "loading", "error", "long")
# Runs before the page's own scripts: the clock the state needs, and what an earlier visit left behind.
BEFORE = """(now, storage) => {
  if (now) { const Real = Date, shift = now - Real.now(), later = () => Real.now() + shift;
    globalThis.Date = new Proxy(Real, {construct: (_, given, made) => Reflect.construct(Real, given.length ? given : [later()], made), apply: () => new Real(later()).toString(), get: (_, name) => name === "now" ? later : Reflect.get(Real, name)}); }
  try { for (const [key, value] of Object.entries(storage)) if (localStorage.getItem(key) === null) localStorage.setItem(key, typeof value === "string" ? value : JSON.stringify(value)); } catch { /* A page without storage has no earlier visit. */ }
}"""
# Where to find the first match for a CSS selector, or for `text=` and words a control or any element shows. Of two with the same words a visitor means the one
# in sight, and to `press` it, one that a pointer reaches: whatever is see-through, inert or under something else is taken only when nothing better turns up.
FIND = """async (target, press, stay, late) => {
  const CONTROLS = "a, button, summary, label, input, select, textarea, [role=button], [role=link], [role=tab], [role=option], [role=switch], [role=checkbox], [role=radio], [role^=menuitem], [role=treeitem]", words = target.startsWith("text=") ? target.slice(5).trim().toLowerCase() : null;
  if (words === null) try { document.createDocumentFragment().querySelector(target); } catch { return false; }
  const there = el => el.checkVisibility({visibilityProperty: true}) && el.getBoundingClientRect().width;
  // The middle of its first line, and what lies over it there. A link that covers its whole card is what a press on the card's words is meant for.
  const spot = el => { const r = [...el.getClientRects()].find(r => r.width && r.height) ?? el.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2, top = document.elementFromPoint(x, y);
    const own = !top || el.contains(top) || top.contains(el) || [...el.labels ?? []].some(one => one.contains(top)); return {x, y, own, under: own || top.closest(CONTROLS) ? "" : top.localName + (top.id && "#" + top.id)}; };
  const clear = el => there(el) && el.checkVisibility({opacityProperty: true}) && !el.closest("[inert]") && (!press || spot(el).own);
  const said = el => (el.innerText || el.getAttribute("aria-label") || el.value || "").replace(/\\s+/g, " ").trim().toLowerCase();
  const best = all => all.find(el => said(el) === words) || all.sort((a, b) => said(a).length - said(b).length)[0];
  const inside = (scope, seen) => { if (words === null) return [...scope.querySelectorAll(target)].find(seen);
    const all = [...scope.querySelectorAll("*")].filter(el => there(el) && said(el).includes(words) && seen(el)); return best(all.filter(el => el.matches(CONTROLS))) || best(all); };
  // What lies behind an open dialog is out of reach, so look in there first.
  const pick = late => { const open = [...document.querySelectorAll("dialog[open], [aria-modal=true]")].filter(el => there(el) && el.checkVisibility({opacityProperty: true})).at(-1);
    for (const scope of open ? [open, document.body] : [document.body]) { const right = inside(scope, clear), any = right || inside(scope, there); if (any) return right || late && any; } };
  const el = pick(late);
  if (!el) return null;
  if (!stay) el.scrollIntoView({block: "center", behavior: "instant"});
  await new Promise(done => setTimeout(done, 60));
  return spot(el);
}"""
# Put words into the field that has the focus, in place of what it held. A date, a time or a colour takes no typing, so it gets its value the way a script would give it.
FILL = """words => {
  const el = document.activeElement, kinds = ["date", "time", "datetime-local", "month", "week", "color", "range"];
  if (!(el instanceof HTMLInputElement) || !kinds.includes(el.type)) { document.execCommand("selectAll"); return ""; }
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(el, words);
  for (const kind of ["input", "change"]) el.dispatchEvent(new Event(kind, {bubbles: true}));
  return words && el.value.toLowerCase().startsWith(words.toLowerCase()) ? "filled" : "refused";
}"""


class LostStep(ValueError):
    """A step whose target is not on the page: the page has changed since the plan was written, or is broken."""

    width = 0  # Of the screen it was tried on.


class State(NamedTuple):
    screen: str
    name: str  # Empty for the screen as it opens.
    how: dict[str, Any]

    @property
    def label(self) -> str:
        return f"{self.screen} ({self.name})" if self.name else self.screen


class Plan(NamedTuple):
    missing: list[tuple[str, str]]  # A screen and a certain state it neither has nor explains.
    path: Path
    root: Path
    facts: list[Path]
    states: list[State]
    accept: list[dict[str, str]]


def _bad(path: Path, message: str) -> ValueError:
    return ValueError(f"{path}: {message}")


def _keys(text: str) -> tuple[str, int] | None:
    """A key and the sum of what is held with it, from `k`, `Enter` or `Meta+K`."""
    *held, key = [text] if len(text) == 1 else text.split("+")
    return (key, sum(HELD[name] for name in held)) if {*held} <= HELD.keys() and (key in KEYS or len(key) == 1) else None


def _situation(path: Path, label: str, how: Any, base: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(how, dict) or (extra := how.keys() - SITUATION - {"states"}):
        raise _bad(path, f"{label} may hold {', '.join(sorted(SITUATION))}" + (f", not {', '.join(sorted(extra))}" if isinstance(how, dict) else ""))
    how = {**base, **{key: value for key, value in how.items() if key != "states"}}
    if not isinstance(how.get("open"), str) or not how["open"]:
        raise _bad(path, f"{label} needs `open`: a page of the site, or an address")
    if "at" in how:
        try:
            datetime.fromisoformat(how["at"])
        except (TypeError, ValueError):
            raise _bad(path, f"{label} has an `at` that is not an ISO 8601 time") from None
    steps = how.get("do", [])
    if not isinstance(steps, list) or any(not isinstance(step, dict) or len(step) != 1 or next(iter(step)) not in STEPS for step in steps):
        raise _bad(path, f"each step of {label} is one of {', '.join(STEPS)}, such as {{\"click\": \"text=Save\"}}")
    if any("press" in step and not (isinstance(step["press"], str) and _keys(step["press"])) for step in steps):
        raise _bad(path, f"{label} presses one character or one of {', '.join(KEYS)}, after {', '.join(HELD)} and a + if they are held")
    for action in ("drag", "lift"):  # A lift is a drag that has not been let go.
        if any(action in step and not (isinstance(step[action], list) and len(step[action]) == 2) for step in steps):
            raise _bad(path, f"{label} drags from one place to another: {{\"{action}\": [\"#card\", \"#done\"]}}")
    for step in steps:
        if "file" in step:
            if not (isinstance(step["file"], list) and len(step["file"]) == 2 and all(isinstance(part, str) for part in step["file"])):
                raise _bad(path, f"{label} gives a field a file: {{\"file\": [\"#csv\", \"examples/till.csv\"]}}")
            step["file"] = [step["file"][0], str(storage.existing_path(path.parent / step["file"][1]))]
    if not isinstance(how.get("storage", {}), dict):
        raise _bad(path, f"{label} has a `storage` that is not an object")
    network = how.get("network", {})
    if not isinstance(network, dict) or not all(answer == "never" or type(answer) is int and 400 <= answer < 600
                                                or isinstance(answer, dict) and answer.keys() == {"json"} for answer in network.values()):
        raise _bad(path, f"{label} answers each `network` address with \"never\", an error status such as 500, or {{\"json\": …}}")
    return how


def load(raw: str) -> Plan:
    path = storage.existing_path(raw)
    data = storage.load_json(path)
    if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("screens"), dict) or not data["screens"]:
        raise _bad(path, "a design plan has `version` 1 and its `screens` by name")
    states, missing = [], []
    for screen, how in data["screens"].items():
        never = how.pop("never", {}) if isinstance(how, dict) else {}
        if not isinstance(never, dict) or not all(isinstance(why, str) and why.strip() for why in never.values()):
            raise _bad(path, f"`never` of “{screen}” gives a reason for each state that cannot happen")
        base = _situation(path, f"screen “{screen}”", how, {})
        states.append(State(screen, "", base))
        named = how.get("states", {})
        if not isinstance(named, dict):
            raise _bad(path, f"the states of “{screen}” go by name")
        missing += [(screen, name) for name in CERTAIN if name not in never and not any(name in given.lower() for given in named)]
        states += [State(screen, name, _situation(path, f"“{screen}” in state “{name}”", state, base)) for name, state in named.items()]
    accept = data.get("accept", [])
    if not isinstance(accept, list) or any(not isinstance(item, dict) or not all(isinstance(item.get(key), str) and item[key].strip()
                                                                                for key in ("rule", "at", "why", *({"screen", "says"} & item.keys()))) for item in accept):
        raise _bad(path, "each entry of `accept` names a `rule`, `at` which place, and `why`, each in words, and may name one `screen` and words the finding `says`")
    if any(item["rule"] == "script-error" and "says" not in item for item in accept):
        raise _bad(path, "an exception for `script-error` names words of that error under `says`, or it would hide the next one too")
    if lost := {item["screen"] for item in accept if "screen" in item} - {name for state in states for name in (state.screen, state.label)}:
        raise _bad(path, f"`accept` names a screen it does not have: {', '.join(sorted(map(str, lost)))}")
    folder, root, facts = path.parent, data.get("root", "."), data.get("facts", [])
    if not isinstance(root, str) or not isinstance(facts, list) or not all(isinstance(name, str) for name in facts):
        raise _bad(path, "`root` is one folder and `facts` a list of files")
    served = storage.resolve_path(folder / root)
    if not any(served.is_relative_to(storage.resolve_path(home)) for home in (folder, ".")):
        raise _bad(path, f"`root` leads to {served}, outside this plan's folder and the one you work in")  # Pages could read all of it.
    return Plan(missing, path, served, [storage.existing_path(folder / name) for name in facts], states, accept)


# Stands in front of what a page can do past the browser's own guard, before its scripts can keep one of these for themselves: speak over a socket, also through a worker,
# open a window, go away, ask or play something. All of them work until `on`; from then on `hit` hears what they were asked, and nothing happens.
GUARD = """on => {
  const key = Symbol.for("nicodeen.held");
  if (globalThis[key]) return void (globalThis[key].on = on);
  const held = {on, hit() {}}, away = new WeakSet(), ends = new WeakMap();
  try { if (parent !== globalThis && parent[key]?.on) Object.assign(held, parent[key]); } catch {}  // A frame that a press has made.
  globalThis[key] = held;
  const stop = (names, says, meant = () => true) => { for (const [kind, name] of names) { const on = globalThis[kind]?.prototype, real = on?.[name];
    if (real) on[name] = function (...given) {
      if (held.on && meant(this)) { held.hit(); return says?.(); }
      for (const port of [given[1]?.transfer ?? given[1]].flat()) if (ends.has(port)) away.add(ends.get(port));  // Whoever gets one end of a channel may write what the other end says.
      return real.apply(this, given); }; } };
  stop([["WebSocket", "send"], ["RTCDataChannel", "send"], ["HTMLFormElement", "submit"], ["Worker", "postMessage"], ["ServiceWorker", "postMessage"], ["BroadcastChannel", "postMessage"],
    ["History", "back"], ["History", "forward"], ["History", "go"], ["AudioScheduledSourceNode", "start"]]);
  stop([["Navigator", "sendBeacon"]], () => true);
  stop([["Navigator", "share"], ["Clipboard", "write"], ["Clipboard", "writeText"]], () => Promise.resolve());
  stop([["ServiceWorkerContainer", "register"], ["SyncManager", "register"], ["PeriodicSyncManager", "register"], ["PushManager", "subscribe"], ["BackgroundFetchManager", "fetch"],
    ["WebTransport", "createUnidirectionalStream"], ["WebTransport", "createBidirectionalStream"]], () => new Promise(() => {}));
  stop([["MessagePort", "postMessage"]], undefined, port => away.has(port));  // Pages also send themselves messages, to do things in turns.
  for (const name of ["open", "close", "print", "alert", "confirm", "prompt"]) { const real = globalThis[name]; globalThis[name] = (...given) => held.on ? (held.hit(), null) : real(...given); }
  const made = (kind, then) => { if (globalThis[kind]) globalThis[kind] = new Proxy(globalThis[kind], {construct: (real, given, as) => then(() => Reflect.construct(real, given, as))}); };
  made("MessageChannel", make => { const channel = make(), {port1, port2} = channel; ends.set(port1, port2).set(port2, port1); return channel; });
  for (const kind of ["Worker", "SharedWorker"]) made(kind, make => {
    if (held.on) { held.hit(); const idle = {postMessage() {}, start() {}, close() {}, terminate() {}}; return Object.assign(new EventTarget(), idle, {port: Object.assign(new EventTarget(), idle)}); }
    const worker = make(); if (worker.port) away.add(worker.port); return worker; });
}"""


def ready(page: _browser.Page, how: dict[str, Any]) -> None:
    """What a state needs before its page opens."""
    if how.get("guarded"):
        page.before(GUARD, False)
        page.browser.answer({"*": None})  # It has to listen before the page opens.
    page.media(dark=bool(how.get("dark")), still=bool(how.get("still")))
    if "at" in how or how.get("storage"):
        now = datetime.fromisoformat(how["at"]).timestamp() * 1000 if "at" in how else None
        page.before(BEFORE, now, how.get("storage", {}))
    if how.get("network"):
        page.browser.answer(how["network"], page.session)


def _find(page: _browser.Page, target: Any, *, press: bool = False, stay: bool = False) -> dict[str, Any]:
    spot = False
    for turn in range(60 * isinstance(target, str)):
        if (spot := page.evaluate(FIND, target, press, stay, turn > 9)) is not None:  # False: no selector at all.
            break
        page.wait(0.05)
    if not spot:
        raise LostStep("found nothing on the page to act on")
    if press and spot["under"]:
        raise LostStep(f"cannot reach what it names, which lies under {spot['under']}")
    return spot


def _act(page: _browser.Page, action: str, value: Any) -> None:
    """One thing a visitor does. When it cannot be done, a LostStep says how that sentence ends."""
    if action == "press":
        key, held = _keys(value)
        page.press(key, KEYS.get(key, ord(key[0].upper())), held)
    elif action == "file":
        if not page.evaluate("target => { try { return !!document.querySelector(target)?.matches('input[type=file]'); } catch { return false; } }", value[0]):
            raise LostStep("found no input of type file: name the field itself, not the place around it")
        page.call("DOM.enable")
        root = page.call("DOM.getDocument")["root"]["nodeId"]
        page.call("DOM.setFileInputFiles", {"nodeId": page.call("DOM.querySelector", {"nodeId": root, "selector": value[0]})["nodeId"], "files": [value[1]]})
    elif action in ("drag", "lift"):
        places = [_find(page, value[0], press=True), _find(page, value[1], stay=True)]
        before, finger = page.capture(), page.evaluate("() => navigator.maxTouchPoints > 1")
        page.drag(*places, finger=finger, keep=action == "lift")
        page.wait(0.35)
        if not page.changed(before, page.capture()):
            raise LostStep(f"moved nothing{' under a finger' if finger else ''}")
    elif action in ("wait", "scroll"):
        _find(page, value, stay=action == "wait")
    else:
        target, words = value if action == "type" and isinstance(value, list) and len(value) == 2 else (value, None)
        spot = _find(page, target, press=True)
        page.point(spot["x"], spot["y"], click=action != "hover")
        if words is not None and (done := page.evaluate(FILL, str(words))) != "filled":
            if done == "refused":
                raise LostStep("gives the field a value it does not take: a date is 2026-12-24, a time 09:30")
            page.call("Input.insertText", {"text": str(words)})


def reach(page: _browser.Page, how: dict[str, Any]) -> None:
    """What a visitor does, or what goes wrong around them, once the page is open."""
    if how.get("offline"):
        page.call("Network.emulateNetworkConditions", {"offline": True, "latency": 0, "downloadThroughput": 0, "uploadThroughput": 0})
        page.frame()
    for step in how.get("do", []):
        (action, value), = step.items()
        if action == "wait" and isinstance(value, (int, float)):
            page.wait(min(value, 60_000) / 1000)
            continue
        try:
            _act(page, action, value)
        except LostStep as exc:
            raise LostStep(f"Step {json.dumps(step, ensure_ascii=False)} {exc}.") from None
        page.quiet(time.monotonic() + 10)  # What a step asks the server for belongs to the state it leads to.
        page.wait(0.1)
