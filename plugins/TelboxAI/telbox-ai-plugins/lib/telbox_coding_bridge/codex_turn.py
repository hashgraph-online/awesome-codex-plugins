"""Give the saved phone replies of one Codex chat to Codex, in their order (``codex app-server``).

Codex keeps a queue for each chat on disk and every Codex window on the computer reads it, so a
chat that is open somewhere takes a reply in its own window: at once when it is idle, after the
current step when it is busy. A chat that is open nowhere is opened here, in its own folder and
with its own permissions, and stays open until its turns are over.

It runs as its own process, one for each chat (``python -m telbox_coding_bridge.codex_turn <chat>
<config>``), because a turn stops with the app-server that runs it, and the relay that reads the
phone's messages stops with the window that started it. The saved journal (``routing``) says how
far each reply got, so when this process is killed the next one goes on from there.
"""

from __future__ import annotations

import contextlib
import json
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

from telbox_coding_bridge import __version__, filelock, routing
from telbox_coding_bridge.activity import clear_pending_reactions, record_live_activity
from telbox_coding_bridge.checkin import CheckinCoordinator
from telbox_coding_bridge.mcp_client import TelboxMCPClient
from telbox_coding_bridge.sidecar import (
    _build_phone_prompt,
    _cached_bot_id,
    _find_cli_binary,
    _queue_for,
    codex_worker_entries,
    codex_worker_lock,
    report_outcome,
    send_owed_notices,
)

# Codex answers within a second, also for a chat of 1.2 GB. One that says nothing for this long hangs.
ANSWER_WITHIN_SECONDS = 60.0
# An idle window looks at the queue every 10 s. A reply nobody took by then gets a word to the owner.
TELL_WAITING_AFTER_SECONDS = 15.0
# shortcut: a busy or stopped chat is watched for 8 hours (then its reply is left in Codex's own
# list and only its "read" is missing); watch longer if owners leave chats busy for days.
WAIT_IN_QUEUE_SECONDS = 8 * 3600.0
# How often another window's turn is looked at: at first every 2 s, then a tenth of the time it runs
# already, at most every 30 s. It ends with the turn, with that window, or after the 8 hours above.
LOOK_AGAIN_SECONDS = (2.0, 30.0)
# That a turn waits for the owner's OK is seen only in its own window. What can be seen from outside
# is that the chat's file has not grown for this long.
QUIET_AFTER_SECONDS = 300.0
# Telbox was offline or busy: how often a word to the owner is tried again after the work is done.
# The relay does so too, at its next read of the chat.
SAY_AGAIN_AFTER_SECONDS = (5, 15, 40, 90, 150)


class CodexRefused(Exception):
    """Codex answered a request with an error."""


class CodexClosed(CodexRefused):
    """Codex ended, or said nothing for too long, before it answered."""


class AppServer:
    """One ``codex app-server`` over stdio (JSON-RPC, one message per line)."""

    def __init__(self, exe: str) -> None:
        self.turn_running: bool | None = None  # None: none started here
        self.events: list[tuple[str, dict[str, Any]]] = []  # what the turns here did, for the worker
        self._still_since = 0.0
        self._last_id = 0
        self._messages: queue.SimpleQueue[dict[str, Any] | None] = queue.SimpleQueue()
        # In the home folder: a plugin update may delete this process's own while it runs.
        self._proc = subprocess.Popen(
            [exe, "app-server"], cwd=str(Path.home()), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
        )
        threading.Thread(target=self._read, name="telbox-codex-events", daemon=True).start()
        try:
            self.call("initialize", {
                "clientInfo": {"name": "telbox", "title": "Telbox", "version": __version__},
                "capabilities": {"experimentalApi": True},
            })
            self._send({"method": "initialized"})
        except CodexClosed:
            self.close()
            raise

    def _read(self) -> None:
        for line in self._proc.stdout:
            try:
                message = json.loads(line)
            except ValueError:
                continue
            if isinstance(message, dict):
                self._messages.put(message)
        self._messages.put(None)

    def _send(self, message: dict[str, Any]) -> None:
        try:
            self._proc.stdin.write(json.dumps(message) + "\n")
            self._proc.stdin.flush()
        except (OSError, ValueError) as exc:  # ValueError: we closed it ourselves
            raise CodexClosed from exc

    def _next(self, until: float) -> dict[str, Any] | None:
        """The next answer, or None: an event was noted, or the time is over."""
        try:
            message = self._messages.get(timeout=max(0.0, until - time.monotonic()))
        except queue.Empty:
            return None
        if message is None:
            self._messages.put(None)
            raise CodexClosed("Codex ended")
        method, params = message.get("method"), message.get("params") or {}
        if method is None:
            return message
        if "id" in message:
            # Codex asks something only a person at its window can answer. Left unanswered
            # the turn would hang; an error is a no, and the turn goes on without that step.
            self.events.append(("asked", params))
            self._send({"id": message["id"], "error": {"code": -32601, "message": "No window is open to ask"}})
        elif method in ("turn/started", "turn/completed"):
            self.turn_running = method == "turn/started"
            self.busy()
            self.events.append((method, params))
        elif method == "item/started" and (params.get("item") or {}).get("type") == "userMessage":
            self.events.append((method, params))
        return None

    def ask(self, method: str, params: dict[str, Any]) -> None:
        self._last_id += 1
        self._send({"id": self._last_id, "method": method, "params": params})

    def answer(self) -> dict[str, Any]:
        until = time.monotonic() + ANSWER_WITHIN_SECONDS
        while (answer := self._next(until) or {}).get("id") != self._last_id:
            if time.monotonic() > until:
                raise CodexClosed("Codex does not answer")
        if "error" in answer:
            raise CodexRefused(str((answer["error"] or {}).get("message")))
        return answer.get("result") or {}

    def call(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        self.ask(method, params)
        return self.answer()

    def watch(self, seconds: float) -> None:
        """Until something happens in the chat, or the time is over."""
        until = time.monotonic() + seconds
        while not self.events and time.monotonic() < until:
            self._next(until)

    def busy(self) -> None:
        self._still_since = time.monotonic()

    def rests(self) -> bool:
        """Closing now would stop no turn. A queued reply that follows a turn starts within a second."""
        return not self.turn_running and time.monotonic() - self._still_since > 2.0

    def close(self) -> None:
        with contextlib.suppress(OSError):
            self._proc.stdin.close()
        until = time.monotonic() + 10.0
        with contextlib.suppress(CodexClosed):  # a turn that this cuts off is still reported
            while time.monotonic() < until:
                self._next(until)
        try:
            self._proc.wait(timeout=5.0)
        except subprocess.TimeoutExpired:
            self._proc.kill()
            self._proc.wait()


class Worker:
    """Takes every saved reply of one chat to Codex. A reply goes only after the one before it was
    confirmed, refused or given up on, and never a second time."""

    def __init__(self, chat: str, config_path: Path | None, start_app: Any) -> None:
        self.chat, self.config_path, self.start_app = chat, config_path, start_app
        self.account, _ = routing.codex_account_config(config_path)
        self.thread_id: str | None = None
        self.replies: dict[str, dict[str, Any]] = {}  # by message ID, in their order; "state" None: over
        self.told: dict[str, set[str]] = {}
        self.locks: list[Any] = []
        self.steps = 0  # grows with every reply that got further

    # ── one worker for each chat ──

    def hold(self, chat: str) -> bool:
        """False: another worker has this chat. It looks at the journal again before it ends."""
        path = codex_worker_lock(chat, self.config_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        lock = path.open("a+")
        for _ in range(10):  # someone who only looks whether it is held has it for a moment too
            try:
                filelock.lock(lock, blocking=False)
            except OSError:
                time.sleep(0.1)
            else:
                self.locks.append(lock)
                return True
        lock.close()
        return False

    def release(self) -> None:
        while self.locks:
            self.locks.pop().close()

    # ── the saved replies ──

    def saved(self) -> list[dict[str, Any]]:
        """What was saved for this chat since the last look."""
        return [
            entry for entry in codex_worker_entries(self.config_path)
            if entry["message_id"] not in self.replies
            and (routing.codex_chat(entry) == self.chat or (self.thread_id and entry["conv"] == self.thread_id))
        ]

    def _load(self) -> bool:
        """True: there is something to do."""
        for entry in self.saved():
            self.replies[entry["message_id"]] = entry
            self.thread_id = self.thread_id or entry["conv"]
        return bool(self._in("ready", "given", "listed", "running", "followed"))

    def _in(self, *states: str) -> list[dict[str, Any]]:
        return [entry for entry in self.replies.values() if entry["state"] in states]

    def _note(self, entry: dict[str, Any], state: str | None) -> None:
        self.steps += 1
        entry["state"] = state
        with contextlib.suppress(OSError):  # a full disk: this process still knows
            routing.set_state("codex", entry["message_id"], state, config_path=self.config_path)

    def _over(self, entry: dict[str, Any], completed: bool = False) -> None:
        """Only a turn that completed gets the check mark on the phone."""
        self.steps += 1
        ran, entry["state"] = entry["state"] in ("running", "followed"), None
        with contextlib.suppress(OSError):
            routing.settle("codex", entry["message_id"], config_path=self.config_path)
            if ran:
                clear_pending_reactions(
                    [entry["message_id"]], completed=completed, host="codex", config_path=self.config_path
                )
                if not self._in("running", "followed"):
                    record_live_activity(
                        state="idle", conversation_id=self.thread_id, host="codex", config_path=self.config_path
                    )

    def tell(self, entry: dict[str, Any], reason: str, target: str = "hook_queue", **more: Any) -> None:
        told = self.told.setdefault(entry["message_id"], set())
        if reason in told or (told and reason == "codex_waiting"):
            return
        told.add(reason)
        now, cfg = routing.codex_account_config(self.config_path)
        if now != self.account or not cfg.effective_access_token():
            return
        coord = CheckinCoordinator(TelboxMCPClient(cfg, config_path=self.config_path), host="codex")
        if bot_id := _cached_bot_id(cfg, coord):
            outcome = {
                "delivered": True, "message_id": entry["message_id"], "text": entry["text"], "target": target,
                "reason": reason, "conversation_id": self.thread_id or entry["conv"], **more,
            }
            with contextlib.suppress(OSError):  # a full disk
                report_outcome("codex", coord, bot_id, cfg, outcome, entry["input_kind"], self.config_path)

    def give_up(self, entry: dict[str, Any], reason: str = "codex_not_started", **more: Any) -> None:
        """Codex does not have it. It stays saved, the owner hears so, and nothing starts it later."""
        _queue_for(
            "codex", text=entry["text"], input_kind=entry["input_kind"], message_id=entry["message_id"],
            conversation_id=entry["conv"], config_path=self.config_path, reason=reason,
        )
        self.steps += 1
        entry["state"] = None
        self.tell(entry, reason, **more)

    # ── the work ──

    def run(self) -> bool:
        """False: what is left cannot be noted as offered (a full disk), so it stays saved."""
        while self._load():
            for entry in self._in("running"):  # its turn stopped with the worker that ran it
                self._stopped(entry)
            steps, app = self.steps, None
            self.opened = self.old_codex = False
            self.thread_id = next((entry["conv"] for entry in self.replies.values() if entry["conv"]), None)
            self.turns: dict[str, dict[str, Any]] = {}
            self.since: dict[str, float] = {}
            self.look_at = 0.0
            self.sign_of_life = (0.0, time.monotonic())
            try:
                self.app = app = self.start_app()
                done = self._serve()
            except Exception:  # whatever it was, the owner hears where each reply is
                done = None
            if app is not None:
                app.close()
                self._take_events()
                for entry in self._in("running"):
                    self._stopped(entry)
            if done is not None:
                return done
            for entry in self._in("given"):
                self._unsure(entry)
            if self.steps == steps:  # the same would happen again
                for entry in self._in("ready"):
                    self.give_up(entry)
                for entry in self._in("listed"):  # the chat takes it when the owner opens it
                    self.tell(entry, "codex_waiting")
                    self._over(entry)
                for entry in self._in("followed"):  # Codex cannot be asked how it goes
                    self.tell(entry, "codex_quiet")
                    self._over(entry)
        return True

    def _serve(self) -> bool:
        while True:
            saved = self._give_ready()
            self._look()
            self._take_events()
            self._follow()
            if self.app.rests():
                for entry in self._in("running"):
                    self._over(entry)
                if not self._in("listed", "followed") and (not saved or not self._in("ready")):
                    return saved
            self.app.watch(1.0 if self.opened else 2.0)
            self._load()

    def _give_ready(self) -> bool:
        for entry in self._in("ready"):
            if routing.is_late(entry):
                self.give_up(entry, "too_late", detail=routing.late_words(entry))
                continue
            if self.old_codex and self._in("running"):
                break  # it has no queue: one at a time
            try:
                self._give(entry)
            except OSError:
                return False  # it could not be noted as offered, so it was not offered
            except CodexClosed:
                raise
            except CodexRefused as exc:
                if self.old_codex or "unknown variant" not in str(exc):
                    self.give_up(entry)
                    continue
                self.old_codex = True  # a Codex from before the queue
                entry["state"] = "ready"
                routing.set_state("codex", entry["message_id"], "ready", config_path=self.config_path)
                return self._give_ready()
        return True

    def _give(self, entry: dict[str, Any]) -> None:
        if self.thread_id is None:
            self.thread_id = self.app.call("thread/start", {"cwd": self._last_folder()})["thread"]["id"]
            self.opened = True
            self.hold(self.thread_id)
        elif self.old_codex and not self.opened:
            self._open()
        with routing.offer_to_codex(entry["message_id"], self.thread_id, self.config_path) as wanted:
            if not wanted:  # the owner signed out or discarded it
                entry["state"] = None
                return
            entry.update(state="given", conv=self.thread_id)
            self.app.ask("turn/start" if self.old_codex else "thread/queue/add", {
                "threadId": self.thread_id,
                "clientUserMessageId": entry["message_id"],
                "input": [{"type": "text", "text": _build_phone_prompt(entry["text"], entry["input_kind"]), "text_elements": []}],
            })
        answer = self.app.answer()
        if self.old_codex:
            self._started(entry, answer["turn"]["id"])
        else:
            self._note(entry, "listed")

    def _open(self) -> None:
        # No overrides: the chat keeps its own folder, model, sandbox and approval settings.
        self.app.call("thread/resume", {"threadId": self.thread_id, "excludeTurns": True})
        self.opened = True
        self.app.busy()

    def _queued(self) -> dict[str, str]:
        """What Codex's own list for this chat holds: message ID -> its ID there."""
        found: dict[str, str] = {}
        cursor = None
        while True:
            page = self.app.call("thread/queue/list", {"threadId": self.thread_id, "cursor": cursor})
            found.update({item.get("clientUserMessageId"): item["id"] for item in page.get("data") or []})
            cursor = page.get("nextCursor")
            if not cursor:
                return found

    def _look(self) -> None:
        """See what became of the replies Codex has."""
        if not self._in("given", "listed"):
            return
        try:
            queued = self._queued()
        except CodexRefused as exc:
            if "unknown variant" not in str(exc):
                raise
            queued = {}
        for entry in self._in("given", "listed"):
            if entry["message_id"] in queued:
                if entry["state"] == "given":
                    self._note(entry, "listed")
                self.since.setdefault(entry["message_id"], time.monotonic())
            elif entry["state"] == "given":  # offered by a worker that was killed, and not in the list
                self._unsure(entry)
            else:
                self._started(entry)
        left = self._in("listed")
        try:
            if left and not self.opened:
                self._open()
            elif left and self.app.rests():  # the owner had stopped this chat, which pauses its queue
                self.app.call("thread/queue/start", {
                    "threadId": self.thread_id, "queuedSubmissionId": queued[left[0]["message_id"]],
                })
        except CodexClosed:
            raise
        except CodexRefused as exc:
            # "active writer": another window has the chat, and takes the replies itself.
            if not self.opened and "active writer" not in str(exc):
                for entry in left:
                    item = {"threadId": self.thread_id, "queuedSubmissionId": queued[entry["message_id"]]}
                    if self.app.call("thread/queue/delete", item).get("deleted"):
                        self.give_up(entry)
        for entry in self._in("listed"):
            waited = time.monotonic() - self.since[entry["message_id"]]
            if waited > TELL_WAITING_AFTER_SECONDS:
                self.tell(entry, "codex_waiting")
            if waited > WAIT_IN_QUEUE_SECONDS:
                self._over(entry)

    def _started(self, entry: dict[str, Any], turn_id: str | None = None) -> None:
        if turn_id:
            self.turns[turn_id] = entry
        if entry["state"] == "running":
            return
        self.app.busy()
        # In another window it does not stop with this process.
        entry["state"] = "running" if self.opened else "followed"
        self.since[entry["message_id"]] = time.monotonic()
        self.tell(entry, "codex_started", "conversation", running=entry["state"])
        self._note(entry, entry["state"])

    def _follow(self) -> None:
        """How do the turns in another window go? From here Codex calls such a turn "interrupted" while
        it runs, waits for an OK, was stopped or died with its window. Stopped by the owner, it has a
        time at which it ended. Dead, this process can open the chat."""
        now, followed = time.monotonic(), self._in("followed")
        if not followed or now < self.look_at:
            return
        newest = self.app.call("thread/turns/list", {"threadId": self.thread_id, "limit": 20}).get("data") or []
        by_message = {item.get("clientId"): turn for turn in newest for item in turn.get("items") or []}
        for entry in followed:
            turn, ran = by_message.get(entry["message_id"]), now - self.since.setdefault(entry["message_id"], now)
            if turn and turn["status"] == "completed":
                self._over(entry, completed=True)
            elif turn and turn["status"] == "failed":
                self._stopped(entry, (turn.get("error") or {}).get("message"))
            elif turn and turn.get("completedAt"):  # by the owner, who knows
                self._over(entry)
            elif self.opened:
                self._stopped(entry)
            elif ran > WAIT_IN_QUEUE_SECONDS or (not turn and ran > ANSWER_WITHIN_SECONDS):
                self._over(entry)
            elif self._quiet():
                self.tell(entry, "codex_quiet")
        shortest, longest = LOOK_AGAIN_SECONDS
        self.look_at = now + min(longest, max(shortest, (now - max(self.since[e["message_id"]] for e in followed)) / 10))
        if self._in("followed") and not self.opened:
            try:
                self._open()
                self.look_at = now  # nobody else has the chat any more: look once more, and that is how it ended
            except CodexClosed:
                raise
            except CodexRefused:  # "active writer": its window is still there
                pass

    def _quiet(self) -> bool:
        """The chat's file has not grown for a while. This computer's sleep does not count."""
        path = self.app.call("thread/read", {"threadId": self.thread_id, "includeTurns": False})["thread"].get("path")
        with contextlib.suppress(OSError, TypeError):
            grown = Path(path).stat().st_mtime
            if grown != self.sign_of_life[0]:
                self.sign_of_life = (grown, time.monotonic())
        return time.monotonic() - self.sign_of_life[1] > QUIET_AFTER_SECONDS

    def _stopped(self, entry: dict[str, Any], why: str | None = None) -> None:
        self.tell(entry, "codex_turn_failed", detail=why)
        self._over(entry)

    def _unsure(self, entry: dict[str, Any]) -> None:
        self._note(entry, None)
        self.tell(entry, "codex_unsure")

    def _take_events(self) -> None:
        events, self.app.events = self.app.events, []
        for event, params in events:
            turn = params.get("turn") or {}
            entry = self.turns.get(params.get("turnId") or turn.get("id"))
            if event == "item/started":
                entry = self.replies.get(params["item"].get("clientId"))
                if entry and entry["state"] in ("listed", "running"):
                    self._started(entry, params.get("turnId"))
            elif entry is None or entry["state"] != "running":
                continue  # the owner's own
            elif event == "asked":
                self.tell(entry, "codex_needs_owner")
            elif event == "turn/completed" and turn.get("status") == "completed":
                self._over(entry, completed=True)
            elif event == "turn/completed":
                self._stopped(entry, (turn.get("error") or {}).get("message"))

    def _last_folder(self) -> str:
        """A new chat starts in the folder of the last one, as the owner would do by hand."""
        last = routing.fallback_conversation("codex", config_path=self.config_path)
        try:
            folder = self.app.call("thread/read", {"threadId": last, "includeTurns": False})["thread"]["cwd"] if last else ""
        except CodexClosed:
            raise
        except CodexRefused:
            folder = ""
        return folder if folder and Path(folder).is_dir() else str(Path.home())


def start_codex() -> AppServer:
    desktop = Path("/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex")
    exe = _find_cli_binary("TELBOX_CODEX_EXE", str(desktop) if desktop.is_file() else "codex", [
        Path.home() / ".local" / "bin" / "codex",
        Path("/opt/homebrew/bin/codex"),
        Path("/usr/local/bin/codex"),
        Path("/Applications/Codex.app/Contents/Resources/codex"),
    ])
    if not exe:
        raise CodexRefused("Codex was not found")
    return AppServer(exe)


def say_what_is_owed(worker: Worker) -> bool:
    now, cfg = routing.codex_account_config(worker.config_path)
    if now != worker.account or not cfg.effective_access_token():
        return True
    coord = CheckinCoordinator(TelboxMCPClient(cfg, config_path=worker.config_path), host="codex")
    bot_id = _cached_bot_id(cfg, coord)
    return not bot_id or send_owed_notices("codex", coord, bot_id, worker.config_path)


def main() -> None:
    chat, config_path = sys.argv[1], Path(sys.argv[2]) if sys.argv[2] else None
    worker = Worker(chat, config_path, start_codex)
    try:
        while worker.saved() and all(worker.hold(name) for name in {chat, worker.thread_id or chat}):
            done = worker.run()
            worker.release()  # what was saved after the last look found this lock held: look once more
            if not done:
                return
    finally:
        worker.release()
    for wait in SAY_AGAIN_AFTER_SECONDS:
        if say_what_is_owed(worker):
            return
        time.sleep(wait)


if __name__ == "__main__":
    main()
