#!/usr/bin/env python3
"""Independent, generation-bound Codex watchers and lifecycle hooks."""

import argparse
import base64
import contextlib
import datetime
import fcntl
import hashlib
import html
import json
import math
import os
import pathlib
import plistlib
import re
import selectors
import shutil
import signal
import socket
import sqlite3
import stat
import struct
import subprocess
import sys
import time
import uuid
from typing import Any, Dict

RETENTION = 30 * 86400
LIMIT = 65536
RECORD_LIMIT = 4096
LIVE = ("starting", "waiting", "firing")
TERMINAL = ("queued", "submission-failed", "submission-uncertain", "cancelled", "failed", "interrupted", "condition-finished")
CANCEL_POLL = 5
SCHEMA_REVISION = 2
BOOTSTRAP_RETENTION = 86400
BOOTSTRAP_CAPACITY = 256
BOOTSTRAP_LIMIT = 256 * 1024
SCRIPT_REVISION = hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()
ENVIRONMENT = ("PATH", "LANG", "LC_ALL", "DISPLAY", "WAYLAND_DISPLAY", "DBUS_SESSION_BUS_ADDRESS", "XDG_RUNTIME_DIR", "XDG_DATA_DIRS")
GUARD_CODE = r"""
import json, os, selectors, signal, subprocess, sys
fd = int(sys.argv[1])
selector = selectors.DefaultSelector()
selector.register(0, selectors.EVENT_READ)
wake_read, wake_write = os.pipe()
os.set_blocking(wake_write, False)
signal.signal(signal.SIGCHLD, lambda _signum, _frame: None)
signal.set_wakeup_fd(wake_write)
selector.register(wake_read, selectors.EVENT_READ)
try:
    try:
        child = subprocess.Popen(sys.argv[2:], stdin=subprocess.DEVNULL)
        result = None
    except OSError as exc:
        child = None
        result = {"error": str(exc)}
    os.close(1)
    os.close(2)
    reported = False
    while True:
        if not reported:
            if child is not None:
                code = child.poll()
                if code is not None:
                    result = {"returncode": code}
            if result is not None:
                os.write(fd, (json.dumps(result) + "\n").encode("utf-8"))
                os.close(fd)
                reported = True
        closed = False
        for key, _mask in selector.select(5):
            if key.fd == 0:
                closed = not os.read(0, 1)
            else:
                os.read(wake_read, 4096)
        if closed:
            break
finally:
    os.killpg(os.getpgrp(), signal.SIGKILL)
"""


def compact(value):
    """Encode bounded protocol and state values consistently."""
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def identifier(value):
    """Accept only canonical full chat and generation UUIDs."""
    if not isinstance(value, str) or str(uuid.UUID(value)) != value:
        raise ValueError("a canonical full UUID is required")
    return value


def watch_envelope(prompt):
    """Classify reserved event markers without allowing prompt parser failures to bypass cancellation."""
    try:
        value = json.loads(prompt)
    except (ValueError, TypeError, RecursionError):
        return None
    return value if isinstance(value, dict) and type(value.get("toolkit_watch")) is int and value["toolkit_watch"] == 1 else None


def validate_execution(record, condition=False):
    """Validate role-specific execution identity before publishing native ownership."""
    for field in ("id", "thread", "epoch"):
        identifier(record[field])
    if (record.get("role") == "condition") != condition or record.get("role") not in (None, "condition"):
        raise ValueError("unexpected Watch execution role")
    if record["backend"] not in ("systemd", "launchd") or not isinstance(record["service"], str) or not record["service"]:
        raise ValueError("invalid native execution identity")
    domains = ("",) if record["backend"] == "systemd" else ("gui/{}".format(os.getuid()), "user/{}".format(os.getuid()))
    if record["domain"] not in domains:
        raise ValueError("invalid native execution domain")
    if record["phase"] != "starting" or not all(isinstance(record[field], (int, float)) and math.isfinite(record[field]) for field in ("created", "deadline")):
        raise ValueError("invalid initial execution state")
    if condition:
        identifier(record["owner"]["id"])
        if record["owner"]["backend"] != record["backend"] or record["owner"]["domain"] != record["domain"]:
            raise ValueError("condition service context differs from its owner")


def private(path, directory=False):
    """Validate ownership, permissions, and file type without following symlinks."""
    info = path.lstat()
    correct_type = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    if not correct_type or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("unsafe private Watch path: " + str(path))


def directory(path):
    """Create or validate an owned private directory."""
    path.mkdir(mode=0o700, exist_ok=True)
    private(path, directory=True)


def revision():
    """Identify the exact hook implementation observed by this chat."""
    return SCRIPT_REVISION


class Budget:
    """One monotonic deadline shared by a bounded sequence of operations."""

    def __init__(self, seconds=None):
        self.end = None if seconds is None else time.monotonic() + seconds

    def remaining(self, maximum):
        """Return a command's remaining allowance or stop exhausted work."""
        remaining = maximum if self.end is None else min(maximum, self.end - time.monotonic())
        if remaining <= 0:
            raise TimeoutError("Watch work budget exhausted")
        return remaining


def state_root(home):
    """Prepare private paths without opening or waiting for SQLite."""
    home = pathlib.Path(home).expanduser().resolve()
    home.mkdir(parents=True, exist_ok=True)
    directory(home / "toolkit")
    root = home / "toolkit" / "watchers"
    directory(root)
    return root


def atomic_json(path, value, durable=True):
    """Publish private JSON atomically, optionally syncing durable state; callers serialize writers."""
    temporary = path.with_name(".pending-" + path.name)
    fd = os.open(str(temporary), os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    owned = False
    try:
        private(temporary)
        owned = True
        os.ftruncate(fd, 0)
        with os.fdopen(fd, "w", encoding="utf-8") as output:
            fd = -1
            output.write(compact(value))
            output.flush()
            if durable:
                os.fsync(output.fileno())
        temporary.replace(str(path))
        if durable:
            parent = os.open(str(path.parent), os.O_RDONLY)
            try:
                os.fsync(parent)
            finally:
                os.close(parent)
    finally:
        if fd != -1:
            os.close(fd)
        if owned:
            with contextlib.suppress(FileNotFoundError):
                temporary.unlink()


@contextlib.contextmanager
def private_lock(path, budget, poll):
    """Hold an owned private flock within a monotonic acquisition budget."""
    fd = os.open(str(path), os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        private(path)
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                time.sleep(budget.remaining(poll))
        yield
    finally:
        os.close(fd)


class Invalidations:
    """Independent per-chat epochs that remain writable during SQLite contention."""

    def __init__(self, home, create=True):
        self.root = (state_root(home) if create else pathlib.Path(home).expanduser().resolve() / "toolkit" / "watchers") / "epochs"
        if create:
            directory(self.root)

    def locked(self, budget=None):
        """Serialize epoch replacement and expiry without acquiring a database lock."""
        return private_lock(self.root.parent / "epochs.lock", budget or Budget(1), 0.01)

    def read(self, thread):
        """Read an atomic epoch; absence never validates a saved generation."""
        path = self.root / identifier(thread)
        try:
            private(path)
            with path.open("r", encoding="utf-8") as source:
                value = json.loads(source.read(1024))
            identifier(value["token"])
            return value
        except FileNotFoundError:
            return None

    def advance(self, thread, prompt=False, budget=None):
        """Invalidate before SQLite, distinguishing new prompts from explicit cancellation."""
        with self.locked(budget):
            previous = self.read(thread)
            if previous is None:
                return None
            value = dict(previous, token=str(uuid.uuid4()), updated=time.time(), generation=None, prompt=str(uuid.uuid4()) if prompt else previous.get("prompt"))
            atomic_json(self.root / identifier(thread), value)
        return value["token"]

    def remove(self, thread):
        """Remove enrollment and its one bounded interrupted-write file under the epoch lock."""
        with self.locked():
            for name in (identifier(thread), ".pending-" + thread):
                with contextlib.suppress(FileNotFoundError):
                    path = self.root / name
                    private(path)
                    path.unlink()

    def invalidate(self, thread, generation):
        """Invalidate only a failed generation, preserving successors and prompt readiness."""
        with self.locked():
            value = self.read(thread)
            if value and value.get("generation") == generation:
                atomic_json(self.root / identifier(thread), dict(value, token=str(uuid.uuid4()), generation=None, updated=time.time()))


class CorruptBootstrap(ValueError):
    """Malformed disposable cache bytes that may be rebuilt under the cache lock."""


class Bootstrap:
    """Bounded, disposable evidence from genuine prompts before chat enrollment."""

    def __init__(self, home):
        self.root = pathlib.Path(home).expanduser().resolve() / "toolkit" / "watchers"
        self.path = self.root / "bootstrap.json"

    def locked(self, budget=None):
        """Serialize the shared cache without taking a database or epoch lock."""
        state_root(self.root.parent.parent)
        return private_lock(self.root / "bootstrap.lock", budget or Budget(0.05), 0.005)

    def read(self):
        """Read a bounded private cache, distinguishing repairable corruption from protected formats and paths."""
        try:
            private(self.root.parent, directory=True)
            private(self.root, directory=True)
            private(self.path)
            with self.path.open("rb") as source:
                raw = source.read(BOOTSTRAP_LIMIT + 1)
        except FileNotFoundError:
            return {}
        if len(raw) > BOOTSTRAP_LIMIT:
            raise ValueError("first-use cache exceeds its size limit")
        try:
            value = json.loads(raw.decode("utf-8"))
        except (ValueError, RecursionError) as exc:
            raise CorruptBootstrap("malformed first-use cache JSON") from exc
        if isinstance(value, dict) and type(value.get("version")) is int and value["version"] != 1:
            raise ValueError("unsupported first-use cache version")
        try:
            if (
                not isinstance(value, dict)
                or type(value.get("version")) is not int
                or value["version"] != 1
                or not isinstance(value.get("receipts"), dict)
                or len(value["receipts"]) > BOOTSTRAP_CAPACITY
            ):
                raise ValueError("unsupported or malformed first-use cache")
            for thread, receipt in value["receipts"].items():
                identifier(thread)
                if not isinstance(receipt, dict) or set(receipt) != {"turn", "revision", "nonce", "observed", "consumed"}:
                    raise ValueError("invalid first-use receipt")
                identifier(receipt["turn"])
                identifier(receipt["nonce"])
                if (
                    not isinstance(receipt["revision"], str)
                    or re.fullmatch("[0-9a-f]{64}", receipt["revision"]) is None
                    or type(receipt["observed"]) not in (int, float)
                    or abs(receipt["observed"]) > 1e20
                    or not math.isfinite(receipt["observed"])
                    or type(receipt["consumed"]) is not bool
                ):
                    raise ValueError("invalid first-use receipt revision or time")
            return value["receipts"]
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError) as exc:
            raise CorruptBootstrap("malformed first-use receipt data") from exc

    def candidate(self, thread):
        """Return current-revision evidence without writing or cleaning the cache."""
        receipt = self.read().get(identifier(thread))
        now = time.time()
        return receipt if receipt and not receipt["consumed"] and receipt["revision"] == revision() and 0 <= now - receipt["observed"] < BOOTSTRAP_RETENTION else None

    def write(self, receipts):
        """Expire old evidence and atomically replace a fixed-size cache under its lock."""
        now = time.time()
        entries = [(thread, receipt) for thread, receipt in receipts.items() if 0 <= now - receipt["observed"] < BOOTSTRAP_RETENTION]
        entries.sort(key=lambda item: (item[1]["observed"], item[0]))
        value = {"version": 1, "receipts": dict(entries[-BOOTSTRAP_CAPACITY:])}
        if len(compact(value).encode("utf-8")) > BOOTSTRAP_LIMIT:
            raise ValueError("first-use cache exceeds its size limit")
        atomic_json(self.path, value, durable=False)

    def record(self, thread, turn):
        """Record one genuine main-chat prompt while the caller owns the epoch lock."""
        identifier(thread)
        identifier(turn)
        with self.locked():
            try:
                receipts = self.read()
            except CorruptBootstrap:
                receipts = {}
            receipts[thread] = {"turn": turn, "revision": revision(), "nonce": str(uuid.uuid4()), "observed": time.time(), "consumed": False}
            self.write(receipts)

    def consume(self, thread, receipt):
        """Remove only the adopted receipt, preserving concurrent replacement evidence."""
        with self.locked():
            receipts = self.read()
            if receipts.get(thread) == dict(receipt, consumed=True):
                del receipts[thread]
            self.write(receipts)

    def collect(self):
        """Prune existing evidence and fixed pending bytes without creating an unused cache."""
        if not self.path.exists() and not self.path.with_name(".pending-" + self.path.name).exists():
            return
        with self.locked():
            try:
                receipts = self.read()
            except CorruptBootstrap:
                receipts = {}
            self.write(receipts)


class Store:
    """Private transactional definitions, execution ownership, and latest receipts."""

    def __init__(self, home, budget=None, readonly=False):
        self.budget = budget or Budget()
        self.home = pathlib.Path(home).expanduser().resolve()
        self.root = self.home / "toolkit" / "watchers" if readonly else state_root(self.home)
        self.epochs = Invalidations(self.home, create=not readonly)
        if not readonly:
            directory(self.root / "runs")
        path = self.root / "state.sqlite"
        memory = readonly and not path.exists()
        if readonly:
            if not memory:
                private(self.home / "toolkit", directory=True)
                private(self.root, directory=True)
                private(path)
            self.db = sqlite3.connect(":memory:" if memory else path.as_uri() + "?mode=ro", uri=True, timeout=self.budget.remaining(3), isolation_level=None)
        else:
            fd = os.open(str(path), os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
            os.close(fd)
            private(path)
            self.db = sqlite3.connect(str(path), timeout=self.budget.remaining(3), isolation_level=None)
        self._busy_timeout = None
        try:
            version = self.db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1):
                raise ValueError("unsupported Watch state layout")
            tables = {row[0] for row in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            base = {"chats", "runs", "maintenance", "notification_clears"}
            if version == 1 and not base.issubset(tables):
                raise ValueError("incomplete Watch state schema")
            row = self.db.execute("SELECT value FROM maintenance WHERE key='schema_revision'").fetchone() if "maintenance" in tables else None
            schema_revision = int(row[0]) if row else 1
            if schema_revision not in (1, SCHEMA_REVISION):
                raise ValueError("unsupported Watch state schema revision")
            if readonly and not memory:
                return
            if schema_revision == SCHEMA_REVISION:
                if not (base | {"ownership", "closed_notifications"}).issubset(tables):
                    raise ValueError("incomplete Watch state schema")
                return
            if version == 0:
                self.db.execute("PRAGMA auto_vacuum=FULL")
            # Layout major 1 remains readable by running snapshots. Additive migrations have their own explicit revision, committed atomically with the new tables and indexes.
            deadline = self.budget.end
            if deadline is not None:
                self.db.set_progress_handler(lambda: int(time.monotonic() >= deadline), 1000)
            self.db.executescript(
                "BEGIN IMMEDIATE; CREATE TABLE IF NOT EXISTS chats (thread TEXT PRIMARY KEY, definition TEXT, used REAL NOT NULL, generation TEXT, valid INTEGER NOT NULL DEFAULT 0, admitted INTEGER NOT NULL DEFAULT 0, receipt TEXT, finished REAL, hook_revision TEXT, hook_seen REAL); CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, record TEXT NOT NULL); CREATE TABLE IF NOT EXISTS maintenance (key TEXT PRIMARY KEY,value TEXT NOT NULL); CREATE TABLE IF NOT EXISTS notification_clears (thread TEXT,generation TEXT,reference TEXT NOT NULL,queued REAL NOT NULL,PRIMARY KEY(thread,generation)); CREATE TABLE IF NOT EXISTS ownership (key TEXT PRIMARY KEY,due REAL NOT NULL); CREATE INDEX IF NOT EXISTS ownership_due ON ownership(due,key); CREATE TABLE IF NOT EXISTS closed_notifications (digest TEXT PRIMARY KEY,reference TEXT NOT NULL UNIQUE,expires REAL NOT NULL); INSERT OR IGNORE INTO ownership SELECT 'c:'||thread,0 FROM chats; INSERT OR IGNORE INTO ownership SELECT 'r:'||id,0 FROM runs; INSERT OR IGNORE INTO ownership SELECT 'n:'||thread||':'||generation,0 FROM notification_clears; INSERT OR REPLACE INTO maintenance VALUES ('schema_revision','2'); PRAGMA user_version=1; COMMIT;"
            )
            self.db.set_progress_handler(None, 0)
        except BaseException:
            self.db.set_progress_handler(None, 0)
            if self.db.in_transaction:
                self.db.rollback()
            self.db.close()
            raise

    def schedule(self, key, due=0):
        """Register indexed cleanup ownership before creating its filesystem payload."""
        self.execute("INSERT OR REPLACE INTO ownership VALUES (?,?)", (key, due))

    def activate(self, thread, snapshot=None):
        """Enroll idempotently; optionally capture its epoch under lock before external verification."""
        identifier(thread)
        with self.transaction():
            self.execute("INSERT OR IGNORE INTO chats(thread,used) VALUES (?,?)", (thread, time.time()))
            self.execute("UPDATE chats SET used=? WHERE thread=?", (time.time(), thread))
            chat = self.chat(thread)
            receipt = json.loads(chat["receipt"]) if chat and chat["receipt"] else {}
            self.schedule("c:" + thread, time.time() + (CANCEL_POLL if receipt.get("notification") or receipt.get("previous_notification") else RETENTION))
            with self.epochs.locked(self.budget):
                marker = self.epochs.read(thread)
                existed = marker is not None
                if marker is None:
                    marker = {"token": str(uuid.uuid4()), "updated": time.time(), "prompt": None, "generation": None}
                    atomic_json(self.epochs.root / thread, marker)
                if snapshot is not None:
                    snapshot.append(dict(marker))
        ready = self.ready(thread)
        return {"phase": "already-active" if existed else "activated", "thread": thread, "hook_ready": ready, "needs_prompt": not ready}

    def publish_observation(self, thread, prompt, observed):
        """Publish one revision-bound prompt observation inside the caller's transaction."""
        self.execute("UPDATE chats SET hook_revision=?,hook_seen=? WHERE thread=?", (revision(), observed, thread))
        self.execute("INSERT OR REPLACE INTO maintenance VALUES (?,?)", ("prompt:" + thread, prompt))

    def adopt_bootstrap(self, thread, evidence):
        """Adopt verified evidence only while its enrolled epoch and cached nonce remain unchanged."""
        if not isinstance(evidence, VerifiedBootstrap):
            raise TypeError("verified first-use evidence is required")
        cache = Bootstrap(self.home)
        adopted = False
        with self.transaction(), self.epochs.locked(self.budget), cache.locked():
            if self.epochs.read(thread) == evidence.marker and cache.candidate(thread) == evidence.receipt:
                receipts = cache.read()
                receipts[thread] = dict(evidence.receipt, consumed=True)
                cache.write(receipts)
                self.publish_observation(thread, evidence.receipt["nonce"], evidence.receipt["observed"])
                atomic_json(self.epochs.root / thread, dict(evidence.marker, prompt=evidence.receipt["nonce"]))
                adopted = True
        if adopted:
            with contextlib.suppress(OSError, ValueError, TypeError, RecursionError):
                cache.consume(thread, evidence.receipt)
        return adopted

    def deactivate(self, thread, invalidate=True):
        """Forget enrollment, optionally invalidating before SQL when the CLI has not already done so."""
        if invalidate:
            self.epochs.remove(thread)
        result = self.cancel(thread, clear=True, advance_epoch=False)
        with self.transaction():
            self.execute("UPDATE chats SET hook_revision=NULL,hook_seen=NULL WHERE thread=?", (thread,))
            self.execute("DELETE FROM maintenance WHERE key=?", ("prompt:" + thread,))
        return dict(result, phase="deactivated")

    def execute(self, sql, parameters=()):
        """Apply the operation's remaining budget to database lock waits."""
        timeout = max(1, int(self.budget.remaining(3) * 1000))
        if timeout != self._busy_timeout:
            self.db.execute("PRAGMA busy_timeout={}".format(timeout))
            self._busy_timeout = timeout
        return self.db.execute(sql, parameters)

    def close(self):
        """Release the database without leaving a background connection."""
        self.db.close()

    @contextlib.contextmanager
    def transaction(self):
        """Serialize short state transitions, never external commands."""
        if self.db.in_transaction:
            raise RuntimeError("nested Watch transaction")
        try:
            self.execute("BEGIN IMMEDIATE")
            yield
            self.db.execute("COMMIT")
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise

    def chat(self, thread):
        """Read a chat's reusable definition and current generation."""
        row = self.execute("SELECT definition,used,generation,valid,admitted,receipt,finished,hook_revision,hook_seen FROM chats WHERE thread=?", (thread,)).fetchone()
        if row is None:
            return None
        return dict(zip(("definition", "used", "generation", "valid", "admitted", "receipt", "finished", "hook_revision", "hook_seen"), row))

    def ready(self, thread):
        """Check prompt-hook revision and the independently persisted prompt epoch."""
        chat = self.chat(thread)
        marker = self.epochs.read(thread)
        observed = self.execute("SELECT value FROM maintenance WHERE key=?", ("prompt:" + thread,)).fetchone()
        return bool(chat and chat["hook_revision"] == revision() and marker and observed and marker.get("prompt") == observed[0])

    def status(self, thread):
        """Report effective event validity, including invalidation outside SQLite."""
        chat = self.chat(thread)
        return {
            "thread": thread,
            "activated": self.epochs.read(thread) is not None,
            "hook_ready": self.ready(thread),
            "saved": bool(chat and chat["definition"]),
            "valid": bool(chat and chat["generation"] and self.current(thread, chat["generation"])),
            "admitted": bool(chat and chat["admitted"]),
            "receipt": json.loads(chat["receipt"]) if chat and chat["receipt"] else None,
        }

    def run(self, generation):
        """Read transient execution ownership by generation."""
        row = self.execute("SELECT record FROM runs WHERE id=?", (generation,)).fetchone()
        return json.loads(row[0]) if row else None

    def current(self, thread, generation):
        """Check cancellation and supersession independently of subprocesses."""
        row = self.execute("SELECT generation,valid,receipt FROM chats WHERE thread=?", (thread,)).fetchone()
        if row is None or row[:2] != (generation, 1) or not row[2]:
            return False
        receipt = json.loads(row[2])
        marker = self.epochs.read(thread)
        return bool(marker and receipt.get("epoch") == marker["token"] and marker.get("generation") == generation)

    def publish(self, record):
        """Save execution and latest receipt inside the caller's transaction."""
        terminal = record["phase"] not in LIVE
        if terminal:
            record.setdefault("finished", time.time())
        self.execute("UPDATE runs SET record=? WHERE id=?", (compact(record), record["id"]))
        self.schedule("r:" + record["id"], time.time() if record.get("complete") else time.time() + CANCEL_POLL)
        receipt = {key: value for key, value in record.items() if key not in ("spec", "environment")}
        self.execute("UPDATE chats SET receipt=?,finished=?,used=MAX(used,?) WHERE generation=?", (compact(receipt), record.get("finished"), record.get("finished", record["created"]), record["id"]))
        if record.get("role") != "condition":
            self.schedule("c:" + record["thread"], 0 if record.get("notification") or record.get("previous_notification") else record.get("finished", record["created"]) + RETENTION)

    def update(self, generation, expected=None, **fields):
        """Merge validated metadata; named transitions additionally constrain their source phases."""
        if "phase" in fields and fields["phase"] not in LIVE + TERMINAL:
            raise ValueError("unknown Watch lifecycle phase")
        if set(fields) & {"id", "thread", "epoch", "owner", "backend", "domain", "service", "role", "created", "deadline", "label"}:
            raise ValueError("Watch execution identity is immutable")
        allowed = {
            "phase",
            "ready",
            "complete",
            "spec",
            "notification",
            "previous_notification",
            "notification_error",
            "queue_accepted",
            "wake_clean",
            "queue_diagnostic",
            "queue_stop",
            "prompt",
            "triggered",
            "trigger",
            "trigger_kind",
            "summary",
            "error",
            "diagnostic",
            "invalidated",
            "finished",
            "consumed",
            "interruption_reported",
        }
        if set(fields) - allowed:
            raise ValueError("unknown Watch execution metadata")
        with self.transaction():
            record = self.run(generation)
            if record is None:
                raise ValueError("Watch execution no longer exists")
            if expected is not None and record["phase"] not in expected:
                if record["phase"] in TERMINAL:
                    raise WorkerCancelled()
                raise ValueError("invalid Watch lifecycle transition")
            if record.get("role") == "condition" and set(fields) & {"queue_accepted", "wake_clean", "queue_diagnostic", "prompt", "notification"}:
                raise ValueError("condition executions cannot own delivery")
            if record["phase"] not in LIVE:
                fields.pop("phase", None)
            record.update(fields)
            self.publish(record)
        return record

    def waiting(self, generation):
        """Acknowledge that execution setup has completed."""
        return self.update(generation, expected=("starting", "waiting"), phase="waiting", ready=True)

    def triggered(self, generation, event):
        """Persist an observed trigger before any queue submission."""
        return self.update(generation, expected=("waiting", "firing"), phase="firing", **event)

    def delivered(self, generation, receipt):
        """Retain late delivery outcomes over cancellation without downgrading known results."""
        if receipt.get("phase") not in ("queued", "submission-failed", "submission-uncertain"):
            raise ValueError("invalid delivery outcome")
        if set(receipt) - {"phase", "queue_accepted", "wake_clean", "queue_diagnostic", "queue_stop", "finished"}:
            raise ValueError("invalid delivery metadata")
        with self.transaction():
            record = self.run(generation)
            if record is None or record.get("role") == "condition":
                raise ValueError("delivery requires a Watch execution")
            if record["phase"] in ("starting", "waiting"):
                raise ValueError("delivery requires a recorded trigger")
            if record["phase"] in ("queued", "submission-failed") and record["phase"] != receipt["phase"]:
                return record
            record.update(receipt)
            record["spec"] = None
            self.publish(record)
        return record

    def completed(self, generation):
        """Record completion before discarding runtime payloads."""
        return self.update(generation, expected=TERMINAL, complete=True, spec=None)

    def failed(self, generation, error):
        """Record an execution failure without replacing any known delivery outcome."""
        return self.update(generation, phase="failed", spec=None, error=str(error)[:RECORD_LIMIT])

    def condition_finished(self, generation):
        """Finish a condition execution after its durable result has been written."""
        record = self.run(generation)
        if record is None or record.get("role") != "condition":
            raise ValueError("condition completion requires a condition execution")
        return self.update(generation, expected=("waiting",), phase="condition-finished", complete=True, spec=None)

    def observe_hook(self, thread, event):
        """Establish readiness only from the actual prompt-filtering hook."""
        with self.transaction():
            if self.epochs.read(thread) is None:
                return
            self.execute("INSERT OR IGNORE INTO chats(thread,used) VALUES (?,?)", (thread, time.time()))
            if event == "UserPromptSubmit":
                marker = self.epochs.read(thread)
                self.publish_observation(thread, marker.get("prompt") if marker else "", time.time())
                self.execute("UPDATE chats SET used=? WHERE thread=?", (time.time(), thread))
                self.schedule("c:" + thread, time.time() + RETENTION)

    def reserve(self, record, observed):
        """Atomically supersede a generation if no new prompt arrived during preparation."""
        validate_execution(record)
        with self.transaction():
            chat = self.chat(record["thread"])
            marker = self.epochs.read(record["thread"])
            ready = self.execute("SELECT value FROM maintenance WHERE key=?", ("prompt:" + record["thread"],)).fetchone()
            if (
                chat is None
                or chat["hook_seen"] != observed["hook_seen"]
                or chat["hook_revision"] != revision()
                or not marker
                or not ready
                or ready[0] != marker.get("prompt")
                or record["epoch"] != marker["token"]
            ):
                raise ValueError("a new prompt arrived during Watch preparation; arm from the current turn")
            previous = json.loads(chat["receipt"]) if chat["receipt"] else {}
            reference = previous.get("notification") or previous.get("previous_notification")
            if reference and not self.notification_closed(reference):
                record["previous_notification"] = reference
            with self.epochs.locked(self.budget):
                current = self.epochs.read(record["thread"])
                if current != marker:
                    raise ValueError("a new prompt arrived during Watch reservation")
                atomic_json(self.epochs.root / record["thread"], dict(marker, generation=record["id"]))
            self.execute(
                "UPDATE chats SET definition=?,used=?,generation=?,valid=1,admitted=0,receipt=NULL,finished=NULL WHERE thread=?",
                (compact(record["spec"]), record["created"], record["id"], record["thread"]),
            )
            self.execute("INSERT INTO runs VALUES (?,?)", (record["id"], compact(record)))
            self.publish(record)

    def reserve_condition(self, owner, record):
        """Record native condition ownership before the service can be launched."""
        validate_execution(record, condition=True)
        with self.transaction():
            if not self.current(owner["thread"], owner["id"]):
                raise ValueError("condition owner was invalidated")
            self.execute("INSERT INTO runs VALUES (?,?)", (record["id"], compact(record)))
            self.schedule("r:" + record["id"])

    def consume_condition(self, generation):
        """Acknowledge a result even if another cleanup already removed its record."""
        with self.transaction():
            record = self.run(generation)
            if record:
                record["consumed"] = True
                self.publish(record)

    def admit(self, thread, prompt, generation):
        """Consume only a current, exact, unexpired event in one transaction."""
        with self.transaction():
            chat = self.chat(thread)
            if chat is None:
                return False
            receipt = json.loads(chat["receipt"]) if chat["receipt"] else {}
            timestamp = chat["finished"] or receipt.get("triggered", receipt.get("created", 0))
            if not chat["admitted"] and self.current(thread, generation) and receipt.get("prompt") == prompt and timestamp > time.time() - RETENTION:
                self.execute("UPDATE chats SET admitted=1 WHERE thread=?", (thread,))
                return True
            return False

    def cancel(self, thread, clear=False, advance_epoch=True, expected_generation=None):
        """Invalidate delivery, optionally only for one generation, retaining code unless cleared."""
        if advance_epoch:
            self.epochs.advance(thread)
        with self.transaction():
            chat = self.chat(thread)
            if chat is None:
                return {"phase": "absent"}
            if expected_generation is not None and chat["generation"] != expected_generation:
                return {"phase": "superseded", "id": expected_generation}
            receipt = json.loads(chat["receipt"]) if chat["receipt"] else None
            self.execute("UPDATE chats SET valid=0,used=?,definition=CASE WHEN ? THEN NULL ELSE definition END WHERE thread=?", (time.time(), clear, thread))
            if receipt:
                receipt["invalidated"] = time.time()
                if receipt["phase"] in ("starting", "waiting"):
                    receipt["phase"] = "cancelled"
                    receipt.setdefault("finished", time.time())
                reference = receipt.get("notification") or receipt.get("previous_notification")
                if reference:
                    self.defer_clear(thread, chat["generation"], reference)
                record = self.run(chat["generation"])
                if record:
                    record.update({key: value for key, value in receipt.items() if key in ("invalidated", "phase", "finished")})
                    self.publish(record)
                else:
                    self.execute("UPDATE chats SET receipt=?,finished=? WHERE thread=?", (compact(receipt), receipt.get("finished"), thread))
        return {"phase": "cleared" if clear else "cancelled", "id": chat["generation"]}

    def defer_clear(self, thread, generation, reference):
        """Retain owned notification cleanup independently of receipt replacement."""
        if not self.notification_closed(reference):
            self.execute("INSERT OR REPLACE INTO notification_clears VALUES (?,?,?,?)", (thread, generation, compact(reference), time.time()))
            self.schedule("n:" + thread + ":" + generation)

    def notification_closed(self, reference):
        """Recognize acknowledged attention ownership independently of stale execution copies."""
        return self.execute("SELECT 1 FROM closed_notifications WHERE reference=?", (compact(reference),)).fetchone() is not None

    def acknowledge_notification(self, reference):
        """Retire a cleared or replaced ownership lease without closing its native ID again."""
        encoded = compact(reference)
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        expires = time.time() + RETENTION
        self.execute("INSERT OR IGNORE INTO closed_notifications VALUES (?,?,?)", (digest, encoded, expires))
        row = self.execute("SELECT expires FROM closed_notifications WHERE digest=?", (digest,)).fetchone()
        self.schedule("x:" + digest, row[0])

    def notification_posted(self, generation, reference):
        """Record notification ownership and preserve cancellation races for cleanup."""
        with self.transaction():
            record = self.run(generation)
            if record is None:
                raise ValueError("Watch execution no longer exists")
            if reference and self.notification_closed(reference):
                reference = None
            if reference:
                for field in ("notification", "previous_notification"):
                    previous = record.get(field)
                    if previous and previous != reference:
                        self.acknowledge_notification(previous)
                record.pop("previous_notification", None)
            record["notification"] = reference
            if record.get("previous_notification") and self.notification_closed(record["previous_notification"]):
                record.pop("previous_notification", None)
            self.publish(record)
            if reference and not self.current(record["thread"], generation):
                self.defer_clear(record["thread"], generation, reference)

    def classify_stopped(self, generation, report=True):
        """Classify fresh state and optionally acknowledge its one interruption report."""
        with self.transaction():
            record = self.run(generation)
            interrupted = False
            if record:
                if record.get("role") != "condition" and not self.current(record["thread"], generation):
                    reference = record.get("notification") or record.get("previous_notification")
                    if reference and record.get("finished", record["created"]) > time.time() - RETENTION:
                        self.defer_clear(record["thread"], generation, reference)
                if record["phase"] in LIVE:
                    interrupted = self.current(record["thread"], generation)
                    record.update(phase="interrupted" if interrupted else "cancelled", error="managed worker stopped before completion")
                record.update(complete=True, spec=None)
                interrupted = report and record["phase"] == "interrupted" and not record.get("interruption_reported")
                if interrupted:
                    record["interruption_reported"] = True
                self.publish(record)
            return record, interrupted

    def forget_run(self, generation, report=False):
        """Forget completed ownership and atomically acknowledge any returned interruption."""
        with self.transaction():
            record = self.run(generation)
            interrupted = False
            if record and record.get("complete") and record["phase"] not in LIVE:
                interrupted = report and record["phase"] == "interrupted" and not record.get("interruption_reported")
                if interrupted:
                    record["interruption_reported"] = True
                    self.publish(record)
                self.execute("DELETE FROM runs WHERE id=?", (generation,))
                self.execute("DELETE FROM ownership WHERE key=?", ("r:" + generation,))
        return record, interrupted

    def expire_chat(self, thread, now):
        """Expire inactive data without removing a live watch's definition."""
        with self.transaction():
            chat = self.chat(thread)
            if chat is None:
                return
            record = self.run(chat["generation"]) if chat["generation"] else None
            if record and not record.get("complete") and record["phase"] in LIVE:
                self.schedule("c:" + thread, now + 60)
                return
            if chat["finished"] is not None and chat["finished"] >= now - RETENTION:
                receipt = json.loads(chat["receipt"]) if chat["receipt"] else {}
                next_due = now + 5 if receipt.get("notification") or receipt.get("previous_notification") else max(chat["used"], chat["finished"], chat["hook_seen"] or 0) + RETENTION
                self.schedule("c:" + thread, next_due)
                return
            if chat["used"] < now - RETENTION:
                self.execute("UPDATE chats SET definition=NULL WHERE thread=?", (thread,))
            if chat["finished"] is not None and chat["finished"] < now - RETENTION:
                self.execute("UPDATE chats SET generation=NULL,valid=0,admitted=0,receipt=NULL,finished=NULL WHERE thread=?", (thread,))
            if chat["used"] < now - RETENTION and (chat["hook_seen"] or 0) < now - RETENTION:
                self.epochs.remove(thread)
                self.execute("DELETE FROM chats WHERE thread=?", (thread,))
                self.execute("DELETE FROM maintenance WHERE key=?", ("prompt:" + thread,))
                self.execute("DELETE FROM ownership WHERE key=?", ("c:" + thread,))
            else:
                self.schedule("c:" + thread, max(chat["used"], chat["hook_seen"] or 0) + RETENTION)

    def maintenance_keys(self, now):
        """Read one indexed batch of eligible ownership without directory discovery."""
        return [row[0] for row in self.execute("SELECT key FROM ownership WHERE due<=? ORDER BY due,key LIMIT 32", (now,))]

    def pending_clear(self, thread, generation):
        """Read notification cleanup ownership without exposing its SQL to adapters."""
        return self.execute("SELECT reference,queued FROM notification_clears WHERE thread=? AND generation=?", (thread, generation)).fetchone()

    def forget_clear(self, thread, generation, reference, closed=False):
        """Acknowledge exact cleanup ownership and forget IDs that are no longer owned."""
        with self.transaction():
            self.execute("DELETE FROM notification_clears WHERE thread=? AND generation=? AND reference=?", (thread, generation, reference))
            if self.pending_clear(thread, generation) is None:
                self.execute("DELETE FROM ownership WHERE key=?", ("n:" + thread + ":" + generation,))
            if closed:
                value = json.loads(reference)
                self.acknowledge_notification(value)
                chat = self.chat(thread)
                if chat and chat["receipt"]:
                    receipt = json.loads(chat["receipt"])
                    for field in ("notification", "previous_notification"):
                        if receipt.get(field) == value:
                            receipt.pop(field, None)
                    self.execute("UPDATE chats SET receipt=? WHERE thread=?", (compact(receipt), thread))
                for identity in {generation, chat["generation"] if chat else None}:
                    record = self.run(identity) if identity else None
                    if record:
                        for field in ("notification", "previous_notification"):
                            if record.get(field) == value:
                                record.pop(field, None)
                        self.execute("UPDATE runs SET record=? WHERE id=?", (compact(record), identity))


def kill_group(process):
    """Kill an unreaped supervisor's reserved process group, then release its PID."""
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM, signal.SIGINT})
    try:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
        process.wait()
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)


def drain_stderr(process, stderr):
    """Capture already available diagnostics without waiting for a noisy subscriber."""
    os.set_blocking(process.stderr.fileno(), False)
    for _index in range(LIMIT // 4096):
        try:
            pending = os.read(process.stderr.fileno(), 4096)
        except BlockingIOError:
            break
        if not pending:
            break
        stderr.extend(pending)
        del stderr[:-LIMIT]


def text(value, maximum):
    """Keep event metadata single-line and bounded without importing raw logs."""
    if not isinstance(value, str):
        raise ValueError("event text must be a string")
    return " ".join(value.split())[:maximum]


def event_record(raw):
    """Validate a condition's protocol record."""
    if len(raw) > RECORD_LIMIT:
        raise ValueError("condition record exceeded 4096 bytes")
    try:
        value = json.loads(raw.decode("utf-8"))
    except RecursionError:
        raise ValueError("condition JSON nesting exceeded the parser limit") from None
    if not isinstance(value, dict) or not isinstance(value.get("ready"), bool):
        raise ValueError("condition must return a JSON object with boolean ready")
    if not value["ready"]:
        return None
    trigger = value.get("trigger", "condition")
    if not isinstance(trigger, str) or re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}", trigger) is None:
        raise ValueError("invalid condition trigger name")
    return {"trigger": trigger, "summary": text(value.get("summary", ""), 160)}


def command(argv, timeout=20, cwd=None, env=None, control=None, stream=False, stdout_errors="replace", next_wake=None):
    """Run bounded argv with controls, protocol decoding, and optional deadline-aware waits."""
    status_read, status_write = os.pipe()
    try:
        process = subprocess.Popen(
            [sys.executable, "-I", "-c", GUARD_CODE, str(status_write), *argv],
            cwd=cwd,
            env=env,
            pass_fds=(status_write,),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
    except BaseException:
        os.close(status_read)
        raise
    finally:
        os.close(status_write)
    assert process.stdin is not None
    assert process.stdout is not None
    assert process.stderr is not None
    stdout = bytearray()
    stderr = bytearray()
    status = bytearray()
    end = None if timeout is None else time.monotonic() + timeout
    result = {"stdout": "", "stderr": "", "returncode": None, "stop": None, "event": None}
    drain_end = None
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout.fileno(), selectors.EVENT_READ, "stdout")
            selector.register(process.stderr.fileno(), selectors.EVENT_READ, "stderr")
            selector.register(status_read, selectors.EVENT_READ, "status")
            while True:
                stop = control() if control else None
                if stop or (end is not None and time.monotonic() >= end):
                    result["stop"] = stop or "timeout"
                    break
                if drain_end is not None and time.monotonic() >= drain_end:
                    if stream:
                        drain_stderr(process, stderr)
                        raise ValueError("condition stream exited without a trigger (exit {})".format(result["returncode"]))
                    break
                wait = next_wake() if next_wake else 0.1
                if end is not None:
                    wait = min(wait, max(0, end - time.monotonic()))
                if drain_end is not None:
                    wait = min(wait, max(0, drain_end - time.monotonic()))
                events = selector.select(max(0, wait))
                for key, _mask in events:
                    chunk = os.read(key.fd, 4096)
                    if not chunk:
                        selector.unregister(key.fileobj)
                        if key.data == "status" and result["returncode"] is None:
                            raise ValueError("command supervisor exited without a result")
                        if stream and key.data == "stdout":
                            drain_stderr(process, stderr)
                            raise ValueError("condition stream closed without a trigger")
                        continue
                    if key.data == "status":
                        status.extend(chunk)
                        if len(status) > RECORD_LIMIT:
                            raise ValueError("oversized command supervisor result")
                        if b"\n" in status:
                            value = json.loads(status.decode("utf-8"))
                            if "error" in value:
                                raise OSError(value["error"])
                            result["returncode"] = value["returncode"]
                            drain_end = time.monotonic() + 0.1
                        continue
                    target = stdout if key.data == "stdout" else stderr
                    target.extend(chunk)
                    if stream and key.data == "stderr":
                        del stderr[:-LIMIT]
                    if stream and key.data == "stdout":
                        while b"\n" in stdout:
                            line, _, remaining = stdout.partition(b"\n")
                            stdout[:] = remaining
                            event = event_record(line)
                            if event:
                                result["event"] = event
                                # Capture stderr already flushed before the event, without allowing a noisy writer to delay admission indefinitely.
                                drain_stderr(process, stderr)
                                result["stderr"] = stderr[-RECORD_LIMIT:].decode("utf-8", "replace")
                                return result
                        if len(stdout) > RECORD_LIMIT:
                            raise ValueError("condition stream record exceeded 4096 bytes")
                    if len(target) > LIMIT:
                        raise ValueError("command exceeded 64 KiB output limit")
                if result["returncode"] is not None and not events:
                    break
        result["stdout"] = stdout.decode("utf-8", stdout_errors)
        result["stderr"] = stderr[-RECORD_LIMIT:].decode("utf-8", "replace")
        return result
    except (ValueError, UnicodeError) as exc:
        diagnostic = stderr[-RECORD_LIMIT:].decode("utf-8", "replace")
        raise ValueError(str(exc) + ("; stderr: " + diagnostic if diagnostic else "")) from None
    finally:
        try:
            kill_group(process)
        finally:
            process.stdout.close()
            process.stderr.close()
            process.stdin.close()
            os.close(status_read)


def checked(argv, timeout=5):
    """Require a successful bounded native command."""
    result = command(argv, timeout=timeout)
    if result["stop"] or result["returncode"] != 0:
        raise ValueError("{} failed: {}".format(pathlib.Path(argv[0]).name, result["stop"] or result["stderr"][:240]))
    return result["stdout"]


def platform_supported():
    """Identify the supported POSIX hosts without opening plugin state."""
    return sys.platform == "darwin" or (sys.platform.startswith("linux") and not os.environ.get("WSL_DISTRO_NAME"))


class Native:
    """One-shot user-service management on supported Linux and macOS hosts."""

    def __init__(self, store):
        self.store = store
        self.namespace = hashlib.sha256(str(store.home).encode("utf-8")).hexdigest()[:12]
        if sys.platform.startswith("linux") and not os.environ.get("WSL_DISTRO_NAME"):
            self.backend = "systemd"
            self.domain = ""
        elif sys.platform == "darwin":
            self.backend = "launchd"
            self.domain = "gui/{}".format(os.getuid())
        else:
            raise ValueError("Watch supports Ubuntu 18.04+ and macOS 14+; Windows and WSL are unsupported")

    def available(self):
        """Check the existing user manager without starting or configuring it."""
        if self.backend == "systemd":
            if shutil.which("systemd-run") is None:
                raise ValueError("systemd-run is unavailable")
            checked(["systemctl", "--user", "show", "--property=Version"])
        else:
            try:
                checked(["launchctl", "print-disabled", self.domain])
            except ValueError:
                self.domain = "user/{}".format(os.getuid())
                checked(["launchctl", "print-disabled", self.domain])

    def service(self, generation):
        """Construct an unambiguous manager identity owned by this Codex home."""
        identifier(generation)
        return "toolkit-watch-{}-{}".format(self.namespace, generation) + (".service" if self.backend == "systemd" else "")

    def start(self, record, folder, environment):
        """Submit a one-shot service whose process is owned by the OS manager."""
        encoded = base64.urlsafe_b64encode(str(self.store.home).encode("utf-8")).decode("ascii")
        # Older systemd versions expand dollar signs in ExecStart arguments. Decode paths inside Python instead of depending on newer expansion switches.
        bootstrap = "import base64,os,runpy,sys; home=base64.urlsafe_b64decode(sys.argv[1]).decode('utf-8'); path=os.path.join(home,'toolkit','watchers','runs',sys.argv[2],'worker.py'); sys.argv=[path,sys.argv[3],'--home-b64',sys.argv[1],'--id',sys.argv[2]]; runpy.run_path(path,run_name='__main__')"
        argv = [sys.executable, "-I", "-c", bootstrap, encoded, record["id"], "_condition" if record.get("role") == "condition" else "_worker"]
        if self.backend == "systemd":
            args = [
                "systemd-run",
                "--user",
                "--quiet",
                "--unit=" + record["service"],
                "--property=Type=simple",
                "--property=Restart=no",
                "--property=CollectMode=inactive-or-failed",
                "--property=StandardOutput=null",
                "--property=StandardError=null",
            ]
            args.extend("--setenv={}={}".format(key, value) for key, value in environment.items())
            checked([*args, "--", *argv])
        else:
            path = folder / "job.plist"
            with path.open("xb") as output:
                plistlib.dump(
                    {
                        "Label": record["service"],
                        "ProgramArguments": argv,
                        "RunAtLoad": True,
                        "KeepAlive": False,
                        "EnvironmentVariables": environment,
                        "StandardOutPath": "/dev/null",
                        "StandardErrorPath": "/dev/null",
                        "ExitTimeOut": 2,
                    },
                    output,
                )
            path.chmod(0o600)
            checked(["launchctl", "bootstrap", record["domain"], str(path)])

    def alive(self, record, budget=None):
        """Inspect an owned service within the caller's remaining work budget."""
        budget = budget or Budget()
        if record["service"] != self.service(record["id"]) or record["backend"] != self.backend:
            raise ValueError("invalid Watch service identity")
        if self.backend == "systemd":
            result = command(["systemctl", "--user", "show", record["service"], "--property=LoadState", "--property=ActiveState"], timeout=budget.remaining(3))
            if result["stop"]:
                raise ValueError("service-manager status timed out")
            if result["returncode"] != 0 and "LoadState=not-found" not in result["stdout"]:
                raise ValueError("service-manager status unavailable")
            return "LoadState=loaded" in result["stdout"] and any("ActiveState=" + state in result["stdout"] for state in ("active", "activating", "deactivating"))
        result = command(["launchctl", "print", record["domain"] + "/" + record["service"]], timeout=budget.remaining(3))
        if result["stop"]:
            raise ValueError("service-manager status timed out")
        if result["returncode"] not in (0, 113):
            raise ValueError("launchd status unavailable")
        return result["returncode"] == 0 and "state = running" in result["stdout"]

    def remove(self, record, budget=None):
        """Stop this generation's service within the caller's remaining budget."""
        budget = budget or Budget()
        if record["service"] != self.service(record["id"]) or record["backend"] != self.backend:
            raise ValueError("invalid Watch service identity")
        if self.backend == "systemd":
            result = command(["systemctl", "--user", "stop", "--no-block", record["service"]], timeout=budget.remaining(3))
        else:
            if record["domain"] not in ("gui/{}".format(os.getuid()), "user/{}".format(os.getuid())):
                raise ValueError("invalid launchd domain")
            result = command(["launchctl", "bootout", record["domain"] + "/" + record["service"]], timeout=budget.remaining(3))
        if result["stop"]:
            raise TimeoutError("service removal timed out")
        if result["returncode"] != 0:
            if self.backend == "systemd":
                status = command(["systemctl", "--user", "show", record["service"], "--property=LoadState"], timeout=budget.remaining(3))
                absent = not status["stop"] and status["returncode"] in (0, 4) and "LoadState=not-found" in status["stdout"]
            else:
                status = command(["launchctl", "print", record["domain"] + "/" + record["service"]], timeout=budget.remaining(3))
                absent = not status["stop"] and status["returncode"] == 113
                if absent:
                    # The prior GUI domain may itself have disappeared on logout. Confirm a responsive user manager rather than requiring that old domain to exist.
                    checked(["launchctl", "print-disabled", "user/{}".format(os.getuid())], timeout=budget.remaining(3))
            if not absent:
                raise ValueError("service removal failed; registration ownership retained")


def notification_identity(budget=None):
    """Identify the session bus and unique owner within one shared budget."""
    budget = budget or Budget()
    identity = []
    for method, extra in (("GetId", []), ("GetNameOwner", ["org.freedesktop.Notifications"])):
        raw = checked(
            ["gdbus", "call", "--session", "--dest", "org.freedesktop.DBus", "--object-path", "/org/freedesktop/DBus", "--method", "org.freedesktop.DBus." + method, *extra],
            timeout=budget.remaining(5),
        )
        match = re.fullmatch(r"\('([a-zA-Z0-9_.:-]+)',\)\s*", raw)
        if match is None:
            raise ValueError("unrecognized notification server identity")
        identity.append(match.group(1))
    return identity


def notification_text(record, failure=False):
    """Format bounded desktop text from trigger and delivery evidence; failure marks an internal Watch error."""
    title = "Codex Watch: " + (text(record.get("label") or "", 80) or "Background wait")
    phase = record.get("phase")
    if record.get("queue_accepted", phase == "queued"):
        status = "Codex was asked to resume working." if record.get("wake_clean") else "Chat message queued. Open the chat to check whether Codex resumed working."
    elif phase == "submission-failed":
        status = "Chat message could not be sent. Open the chat to check."
    elif phase == "submission-uncertain":
        status = "Chat message delivery could not be confirmed. Open the chat to check."
    else:
        status = None
    if failure or phase == "failed":
        lines = ["Something went wrong. Open the chat to check what happened."]
        if status:
            lines.append(status)
    else:
        trigger = text(record.get("trigger") or "", 64)
        summary = text(record.get("summary") or "", 160)
        kind = record.get("trigger_kind", "condition")
        if kind == "deadline":
            reason = "The wait deadline was reached."
        elif kind == "monitoring-error":
            reason = "Monitoring the condition failed."
        elif summary:
            reason = "Condition met: " + summary
        elif trigger and trigger != "condition":
            readable = re.sub(r"[-_.]+", " ", trigger).strip()
            reason = "Condition met: " + readable[:1].upper() + readable[1:]
        else:
            reason = "The watched condition was met."
        if reason.rstrip("\"'\u201d\u2019)]}")[-1:] not in (".", "!", "?"):
            reason += "."
        lines = [reason, status or "Chat message delivery could not be confirmed. Open the chat to check."]
    lines.append("Open chat: codex resume " + identifier(record["thread"]))
    return title, "\n".join(lines)


def notify(record, previous=None, clear=False, budget=None, persistent=True, failure=False):
    """Post or clear native attention; failure identifies an internal Watch error and persistent selects requested alert lifetime."""
    budget = budget or Budget(20)
    title, body = ("", "") if clear else notification_text(record, failure=failure)
    if sys.platform == "darwin":
        if clear:
            return None
        script = "on run argv\n display notification (item 2 of argv) with title (item 1 of argv)\nend run"
        checked([shutil.which("osascript") or "/usr/bin/osascript", "-e", script, title, body], timeout=budget.remaining(5))
        return {"backend": "osascript", "persistence": "controlled by macOS notification settings", "lease": str(uuid.uuid4())}
    identity = notification_identity(budget)
    ident = previous.get("id", 0) if previous and previous.get("server") == identity else 0
    if clear:
        if ident:
            checked(
                ["gdbus", "call", "--session", "--dest", identity[1], "--object-path", "/org/freedesktop/Notifications", "--method", "org.freedesktop.Notifications.CloseNotification", str(ident)],
                timeout=budget.remaining(5),
            )
        return None
    raw = checked(
        [
            "gdbus",
            "call",
            "--session",
            "--dest",
            identity[1],
            "--object-path",
            "/org/freedesktop/Notifications",
            "--method",
            "org.freedesktop.Notifications.Notify",
            "Codex Watch",
            str(ident),
            "",
            json.dumps(title, ensure_ascii=False),
            json.dumps(html.escape(body, quote=False), ensure_ascii=False),
            "[]",
            "{'resident': <true>}" if persistent else "{'transient': <true>}",
            "0" if persistent else "10000",
        ],
        timeout=budget.remaining(5),
    )
    match = re.fullmatch(r"\(uint32 ([0-9]+),\)\s*", raw)
    if match is None or notification_identity(budget) != identity:
        raise ValueError("notification identity changed or response was invalid")
    return {
        "backend": "freedesktop",
        "id": int(match.group(1)),
        "server": identity,
        "persistence": "requested; desktop policy applies" if persistent else "transient requested",
        "lease": str(uuid.uuid4()),
    }


def remove_payload(store, generation):
    """Delete only a private generation's owned runtime and scratch directory."""
    identifier(generation)
    path = store.root / "runs" / generation
    if path.exists() or path.is_symlink():
        private(path, directory=True)
        shutil.rmtree(str(path))


def reap_execution(store, native, record, budget=None, forget=True, report=False):
    """Remove native ownership before final persistence and payload deletion; failures retain recovery state."""
    with limited_store(store, budget or Budget()) as work:
        native.remove(record, budget=work)
        if native.alive(record, budget=work):
            return None, False
        restore_journals(store, record)
        state, _changed = store.classify_stopped(record["id"], report=False)
        remove_payload(store, record["id"])
        if forget:
            return store.forget_run(record["id"], report=report)
        return state, False


@contextlib.contextmanager
def limited_store(store, budget):
    """Share the stricter caller deadline with database and external operations."""
    previous = store.budget
    if previous.end is not None:
        budget.end = previous.end if budget.end is None else min(budget.end, previous.end)
    store.budget = budget
    try:
        yield budget
    finally:
        store.budget = previous


@contextlib.contextmanager
def notification_lock(store, budget):
    """Serialize posting and clearing so an old clear cannot remove a replacement."""
    path = store.root / "notification.lock"
    fd = os.open(str(path), os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        private(path)
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                time.sleep(budget.remaining(0.05))
        yield
    finally:
        os.close(fd)


def clear_notification(store, thread, generation, budget, now=None):
    """Clear one owned notification, leaving failed work queued for later maintenance."""
    if store.pending_clear(thread, generation) is None:
        return
    with notification_lock(store, budget):
        row = store.pending_clear(thread, generation)
        if row is None:
            return
        reference = json.loads(row[0])
        chat = store.chat(thread)
        # A successful native post can be journaled while its SQL receipt is still blocked. Import that lease before closing an inherited native ID.
        if chat and chat["generation"]:
            path = store.root / "runs" / identifier(chat["generation"]) / "notification.json"
            if path.exists() and store.run(chat["generation"]):
                store.notification_posted(chat["generation"], owned_json(path))
                chat = store.chat(thread)
                row = store.pending_clear(thread, generation)
                if row is None:
                    return
                reference = json.loads(row[0])
        receipt = json.loads(chat["receipt"]) if chat and chat["receipt"] else {}
        transferred = chat and chat["valid"] and chat["generation"] != generation and reference in (receipt.get("notification"), receipt.get("previous_notification"))
        if not transferred and not store.notification_closed(reference) and row[1] > (time.time() if now is None else now) - RETENTION:
            notify(receipt, reference, clear=True, budget=budget)
        store.forget_clear(thread, generation, row[0], closed=not transferred)


def post_notification(store, record):
    """Post and bind ownership while excluding concurrent cleanup of the same ID."""
    with notification_lock(store, Budget(20)):
        if not recover_state(store, record, lambda: store.current(record["thread"], record["id"])):
            return
        record = recover_state(store, record, lambda: store.run(record["id"]))
        if record is None:
            return
        previous = record.get("previous_notification")
        if previous and recover_state(store, record, lambda: store.notification_closed(previous)):
            previous = None
        reference = notify(record, previous, budget=Budget(20))
        atomic_json(store.root / "runs" / record["id"] / "notification.json", reference)
        recover_state(store, record, lambda: store.notification_posted(record["id"], reference))


def report_failure(store, record, error):
    """Attempt failure persistence and current-generation attention independently, retaining acquired ownership."""
    folder = store.root / "runs" / record["id"]
    saved = False
    with contextlib.suppress(OSError, ValueError):
        atomic_json(folder / "failure.json", {"phase": "failed", "spec": None, "error": str(error)[:RECORD_LIMIT], "finished": time.time()})
        saved = True
    try:
        if not independently_current(store, record):
            return
        if not saved:
            notify(record, budget=Budget(5), persistent=False, failure=True)
            return
        with notification_lock(store, Budget(5)):
            if not independently_current(store, record):
                return
            path = folder / "notification.json"
            previous = owned_json(path) if path.exists() else record.get("notification") or record.get("previous_notification")
            reference = notify(record, previous=previous, budget=Budget(5), failure=True)
            try:
                atomic_json(path, reference)
            except (OSError, ValueError):
                if reference:
                    with contextlib.suppress(OSError, ValueError):
                        notify(record, reference, clear=True, budget=Budget(3))
                raise
    except (OSError, ValueError):
        with contextlib.suppress(OSError, ValueError):
            if independently_current(store, record):
                notify(record, budget=Budget(5), persistent=False, failure=True)


def cancel_watch(store, thread, clear=False, advance_epoch=True):
    """Invalidate first, then make a bounded best-effort attempt to clear attention state."""
    result = store.cancel(thread, clear, advance_epoch=advance_epoch)
    if result.get("id"):
        with contextlib.suppress(OSError, ValueError), limited_store(store, Budget(1)) as budget:
            clear_notification(store, thread, result["id"], budget)
    return result


def reconcile(store, native, now=None, budget=None):
    """Reap indexed ownership in bounded batches, advancing before external work."""
    now = time.time() if now is None else now
    interrupted = []
    diagnostics = []
    full = budget is None or budget.end is None
    cursor = ""
    with limited_store(store, budget or Budget()) as work:
        try:
            while True:
                work.remaining(3)
                keys = [row[0] for row in store.execute("SELECT key FROM ownership WHERE key>? ORDER BY key LIMIT 32", (cursor,))] if full else store.maintenance_keys(now)
                if not keys:
                    break
                for key in keys:
                    work.remaining(3)
                    cursor = key
                    store.schedule(key, now + 5)
                    try:
                        kind, name = key.split(":", 1)
                        if kind == "c":
                            # Epoch-only cancellation must also recover notification ownership after a failed prompt transaction.
                            chat = store.chat(name)
                            if chat and chat["generation"] and chat["valid"] and not store.current(name, chat["generation"]):
                                store.cancel(name, advance_epoch=False)
                            store.expire_chat(name, now)
                            continue
                        if kind == "n":
                            thread, generation = name.split(":", 1)
                            clear_notification(store, thread, generation, work, now)
                            continue
                        if kind == "x":
                            row = store.execute("SELECT expires FROM closed_notifications WHERE digest=?", (name,)).fetchone()
                            if row and row[0] > now:
                                store.schedule(key, row[0])
                            else:
                                store.execute("DELETE FROM closed_notifications WHERE digest=?", (name,))
                                store.execute("DELETE FROM ownership WHERE key=?", (key,))
                            continue
                        record = store.run(name)
                        if record is None:
                            remove_payload(store, name)
                            store.execute("DELETE FROM ownership WHERE key=?", (key,))
                            continue
                        if record["phase"] == "starting" and now - record["created"] < 15 and not (store.root / "runs" / name / "failure.json").exists():
                            continue
                        if record.get("role") == "condition" and not record.get("consumed"):
                            owner = store.run(record["owner"]["id"])
                            if owner and not owner.get("complete") and store.current(owner["thread"], owner["id"]):
                                continue
                        alive = native.alive(record, budget=work)
                        record = store.run(name)
                        if record is None:
                            continue
                        if alive and not record.get("complete") and store.current(record["thread"], name):
                            continue
                        record, changed = reap_execution(store, native, record, budget=work, report=True)
                        if record is None:
                            continue
                        if changed:
                            interrupted.append({"id": name, "thread": record["thread"], "label": record["label"]})
                    except TimeoutError:
                        raise
                    except (OSError, ValueError, sqlite3.Error) as exc:
                        store.schedule(key, now + 5)
                        diagnostics.append(str(exc)[:240])
                        if len(diagnostics) >= 10:
                            return {"interrupted": interrupted, "diagnostics": diagnostics}
        except TimeoutError:
            pass
    return {"interrupted": interrupted, "diagnostics": diagnostics}


def duration(value):
    """Parse positive seconds or a duration suffixed with s, m, h, or d."""
    match = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)([smhd]?)", value)
    if match is None:
        raise ValueError("duration must be positive seconds or use s, m, h, d")
    seconds = float(match.group(1)) * {"": 1, "s": 1, "m": 60, "h": 3600, "d": 86400}[match.group(2)]
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("duration must be finite and positive")
    return seconds


def absolute(value):
    """Parse an RFC 3339 whole-second timestamp with an explicit UTC offset."""
    match = re.fullmatch(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(Z|[+-]\d\d:\d\d)", value)
    if match is None:
        raise ValueError("absolute deadline must be YYYY-MM-DDTHH:MM:SSZ or include an HH:MM offset")
    instant = datetime.datetime.strptime(match.group(1), "%Y-%m-%dT%H:%M:%S")
    offset = match.group(2)
    seconds = 0
    if offset != "Z":
        hours, minutes = int(offset[1:3]), int(offset[4:6])
        if hours > 23 or minutes > 59:
            raise ValueError("invalid UTC offset")
        seconds = (hours * 3600 + minutes * 60) * (1 if offset[0] == "+" else -1)
    return (instant - datetime.datetime(1970, 1, 1)).total_seconds() - seconds


def executable_path(value, base):
    """Pin executable paths, including relative PATH entries, to their execution base."""
    base = pathlib.Path(base)
    search = os.pathsep.join(str((base / entry).absolute()) for entry in os.get_exec_path())
    candidate = str(base / value) if os.sep in value else value
    found = shutil.which(candidate, path=search)
    if found is None:
        raise ValueError("executable is unavailable: " + value)
    return str(pathlib.Path(found).absolute())


def queue_supported(executable):
    """Check the queue contract shared by arming and diagnostics."""
    help_text = checked([executable, "queue", "--help"])
    return all(option in help_text for option in ("--thread", "--message", "--resume"))


class HookConnection:
    """Bounded read-only JSON-RPC over the existing local daemon's WebSocket."""

    def __init__(self, path, budget):
        self.budget = budget
        self.received = 0
        self.sequence = 0
        self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            self.socket.settimeout(budget.remaining(4))
            self.socket.connect(str(path))
            key = base64.b64encode(os.urandom(16)).decode("ascii")
            self.send_bytes(
                ("GET / HTTP/1.1\r\nHost: localhost\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {}\r\nSec-WebSocket-Version: 13\r\n\r\n".format(key)).encode("ascii")
            )
            header = bytearray()
            while not header.endswith(b"\r\n\r\n"):
                header.extend(self.read(1))
                if len(header) > 8192:
                    raise ValueError("oversized daemon WebSocket handshake")
            lines = header.decode("ascii").split("\r\n")
            fields = {name.lower(): value.strip() for name, value in (line.split(":", 1) for line in lines[1:] if ":" in line)}
            expected = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()).decode("ascii")
            if (
                lines[0].split()[1] != "101"
                or fields.get("sec-websocket-accept") != expected
                or fields.get("upgrade", "").lower() != "websocket"
                or "upgrade" not in fields.get("connection", "").lower()
            ):
                raise ValueError("invalid daemon WebSocket handshake")
        except BaseException:
            self.close()
            raise

    def close(self):
        """Disconnect without changing the daemon or thread subscriptions."""
        self.socket.close()

    def send_bytes(self, data):
        """Send within the connection's single overall deadline."""
        self.socket.settimeout(self.budget.remaining(4))
        self.socket.sendall(data)

    def read(self, size):
        """Read exact bytes with a shared one-MiB receive ceiling."""
        if self.received + size > 1024 * 1024:
            raise ValueError("oversized hook inventory response")
        data = bytearray()
        while len(data) < size:
            self.socket.settimeout(self.budget.remaining(4))
            chunk = self.socket.recv(size - len(data))
            if not chunk:
                raise ValueError("daemon closed the hook inventory connection")
            self.received += len(chunk)
            data.extend(chunk)
        return bytes(data)

    def send(self, opcode, data):
        """Mask client frames as required by the WebSocket protocol."""
        mask = os.urandom(4)
        length = len(data)
        header = bytes((0x80 | opcode, 0x80 | (length if length < 126 else 126)))
        if length >= 126:
            header += struct.pack("!H", length)
        self.send_bytes(header + mask + bytes(value ^ mask[index % 4] for index, value in enumerate(data)))

    def message(self):
        """Read a bounded UTF-8 message, including fragments and control frames."""
        message = bytearray()
        started = False
        while True:
            first, second = self.read(2)
            opcode, final = first & 15, bool(first & 128)
            if first & 112 or second & 128:
                raise ValueError("unsupported daemon WebSocket frame")
            length = second & 127
            if length == 126:
                length = struct.unpack("!H", self.read(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self.read(8))[0]
            if opcode >= 8:
                if not final or length > 125:
                    raise ValueError("invalid daemon WebSocket control frame")
                payload = self.read(length)
                if opcode == 9:
                    self.send(10, payload)
                elif opcode != 10:
                    raise ValueError("daemon closed or rejected the hook inventory connection")
                continue
            if opcode != (0 if started else 1):
                raise ValueError("unexpected daemon WebSocket message")
            message.extend(self.read(length))
            started = True
            if final:
                value = json.loads(message.decode("utf-8"))
                if not isinstance(value, dict):
                    raise ValueError("invalid hook inventory RPC response")
                return value

    def request(self, method, params):
        """Issue the read-only initialization, hook-list, and turn-metadata methods used by readiness."""
        if method not in ("initialize", "hooks/list", "thread/turns/list"):
            raise ValueError("unsupported Watch diagnostic method")
        self.sequence += 1
        self.send(1, compact({"id": self.sequence, "method": method, "params": params}).encode("utf-8"))
        while True:
            value = self.message()
            if value.get("id") == self.sequence:
                if "error" in value:
                    raise ValueError("hook inventory RPC failed: " + compact(value["error"])[:240])
                return value["result"]


def hook_entry(response):
    """Require one unambiguous directory inventory without discovery failures."""
    data = response["data"]
    if not isinstance(data, list) or len(data) != 1 or data[0].get("errors") or data[0].get("warnings"):
        raise ValueError("hook discovery returned errors, warnings, or ambiguous inventory")
    entry = data[0]
    if not pathlib.Path(entry["cwd"]).is_absolute() or not isinstance(entry["hooks"], list):
        raise ValueError("invalid hook inventory")
    return entry


def watch_hooks(entry):
    """Select this exact installed Toolkit's local hook declarations."""
    source = pathlib.Path(__file__).resolve().parents[3] / "hooks" / "hooks.json"
    result = {}
    for event in ("sessionStart", "userPromptSubmit"):
        matches = [item for item in entry["hooks"] if item.get("source") == "plugin" and item.get("sourcePath") == str(source) and item.get("eventName") == event and not item.get("environmentId")]
        if len(matches) > 1:
            raise ValueError("ambiguous Watch hook declarations")
        if matches:
            item = matches[0]
            if item.get("handlerType") != "command" or item.get("async") is not False or item.get("matcher") or not isinstance(item["enabled"], bool) or not item["currentHash"] or not item["key"]:
                raise ValueError("unexpected Watch hook declaration")
            result[event] = {field: item[field] for field in ("key", "currentHash", "trustStatus", "enabled")}
    return result


class SessionInspection:
    """Separate hook configuration facts from optional current-turn verification."""

    def __init__(self, hooks, turn=None):
        self.hooks = hooks
        self.turn = turn
        self.turn_diagnostic = ""


def inspect_session(home, thread, executable=None, need_turn=False):
    """Inspect loaded and fresh hooks, optionally checking one current turn within the same budget."""
    if not thread:
        return SessionInspection({"state": "unknown", "diagnostic": "No chat was selected."})
    connection = None
    try:
        budget = Budget(6)
        executable = executable or executable_path("codex", pathlib.Path.cwd())
        environment = dict(os.environ, CODEX_HOME=str(home))
        result = command([executable, "app-server", "daemon", "version"], timeout=budget.remaining(3), env=environment)
        if result["returncode"] != 0 or result["stop"]:
            raise ValueError("the existing local daemon could not be queried")
        version = json.loads(result["stdout"])
        if version.get("status") != "running":
            raise ValueError("no existing local daemon is running")
        path = pathlib.Path(version["socketPath"])
        if not path.is_absolute():
            raise ValueError("relative local daemon control socket")
        private(path.parent, directory=True)
        # Codex advertises a stable symlink to a short socket in a private directory.
        path = path.resolve()
        private(path.parent, directory=True)
        info = path.lstat()
        if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("unsafe local daemon control socket")
        connection = HookConnection(path, budget)
        connection.request("initialize", {"clientInfo": {"name": "toolkit_watch", "version": "1"}})
        connection.send(1, compact({"method": "initialized"}).encode("utf-8"))
        loaded = hook_entry(connection.request("hooks/list", {"threadId": identifier(thread)}))
        fresh = hook_entry(connection.request("hooks/list", {"cwds": [loaded["cwd"]]}))
        if fresh["cwd"] != loaded["cwd"]:
            raise ValueError("hook discovery returned a different working directory")
        current, disk = watch_hooks(loaded), watch_hooks(fresh)
        if len(current) != 2 or len(disk) != 2:
            return SessionInspection({"state": "missing"})
        if any(not item["enabled"] for item in current.values()) or any(not item["enabled"] for item in disk.values()):
            return SessionInspection({"state": "disabled"})
        trusts = {item["trustStatus"] for item in disk.values()}
        if (trusts | {item["trustStatus"] for item in current.values()}) - {"trusted", "managed", "untrusted", "modified"}:
            raise ValueError("unknown hook trust status")
        if trusts & {"untrusted", "modified"}:
            return SessionInspection({"state": "needs-review"})
        # Loaded runtime declarations omit the plugin-content suffix used by fresh listing.
        comparable = {event: dict(item, currentHash=item["currentHash"].split("/", 1)[0]) for event, item in disk.items()}
        if current != comparable and current != disk:
            return SessionInspection({"state": "changed"})
        result = SessionInspection({"state": "trusted"})
        if need_turn:
            try:
                turns = connection.request("thread/turns/list", {"threadId": thread, "limit": 1, "sortDirection": "desc", "itemsView": "notLoaded"})["data"]
                if not isinstance(turns, list) or len(turns) != 1 or turns[0].get("itemsView") != "notLoaded" or turns[0].get("items") != []:
                    raise ValueError("current-turn inspection returned ambiguous or unexpected history")
                if turns[0].get("status") == "inProgress":
                    result.turn = identifier(turns[0]["id"])
            except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RuntimeError, struct.error) as exc:
                result.turn_diagnostic = str(exc)[:240]
        return result
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RuntimeError, struct.error) as exc:
        return SessionInspection({"state": "unknown", "diagnostic": str(exc)[:240]})
    finally:
        if connection is not None:
            connection.close()


def hook_inventory(home, thread, executable=None):
    """Read hook configuration facts without inspecting conversation history."""
    return inspect_session(home, thread, executable).hooks


def readiness(store, thread, executable=None, inspection=None):
    """Give the next action, optionally reusing activation's bounded session inspection."""
    inventory = inspection if inspection is not None else hook_inventory(store.home, thread, executable) if thread else {"state": "unknown"}
    state = inventory["state"]
    activated = bool(thread and store.epochs.read(thread) is not None)
    resume = "codex resume {}".format(thread)
    if not thread:
        code, action, message = "no-chat", "select-thread", "Select a chat with CODEX_THREAD_ID or --thread UUID."
    elif state == "needs-review":
        code, action, message = (
            "hooks-need-review",
            "review-hooks",
            "Ask the user to review and trust Toolkit hooks in /hooks. If review is not offered, ask them to close this chat and run `{}`, then complete the startup review.".format(resume),
        )
    elif state == "disabled":
        code, action, message = "hooks-disabled", "enable-hooks", "Ask the user to enable the Toolkit hooks in /hooks, then check readiness again."
    elif state == "missing":
        code, action, message = (
            "hooks-missing",
            "inspect-hooks",
            "Toolkit hooks for this installed helper are missing from the chat or directory inventory. Check the active Toolkit installation and hook configuration.",
        )
    elif state == "changed":
        code, action, message = (
            "hooks-changed",
            "resume-chat",
            "The loaded hook inventory differs from the current directory configuration. Ask the user to close this chat and run `{}`, completing hook review if prompted, then check readiness again.".format(
                resume
            ),
        )
    elif not activated:
        code, action, message = "not-activated", "start", "Start a watch directly. The helper enrolls this chat automatically and checks readiness before launching."
    elif not store.ready(thread):
        code, action, message = (
            "needs-prompt",
            "send-prompt",
            "End the turn and ask the user to send a new ordinary prompt. If readiness still fails after that prompt, inspect /hooks and hook failures.",
        )
    else:
        code, action, message = "ready", "start", "The current helper revision observed a genuine prompt for this chat. A watch can be started."
    if state == "unknown" and thread:
        message += " Hook approval could not be checked. This does not mean hooks are untrusted."
    if thread and not activated and action != "start":
        message += " After resolving the hook issue, retry the intended start. The helper enrolls this chat automatically."
    return {"code": code, "next_action": action, "message": message, "activated": activated, "hooks": inventory}


class VerifiedBootstrap:
    """Current-turn evidence tied to the enrollment epoch established before inspection."""

    def __init__(self, receipt, marker, inspection):
        if inspection.hooks["state"] != "trusted" or inspection.turn != receipt["turn"] or marker.get("prompt") is not None or receipt["revision"] != revision():
            raise ValueError("first-use evidence does not match the running turn and enrollment")
        self.receipt = dict(receipt)
        self.marker = dict(marker)


class Enrollment:
    """Public activation fields paired with the private epoch verified for reservation."""

    def __init__(self, result, marker):
        self.result = result
        self.marker = dict(marker)


def activate_chat(store, thread, executable=None):
    """Return enrollment fields and their verified epoch without exposing it in CLI output."""
    receipt = None
    issue = ""
    if store.epochs.read(thread) is None:
        issue = "No current first-use receipt is available."
        try:
            receipt = Bootstrap(store.home).candidate(thread)
        except (OSError, ValueError, TypeError, RecursionError) as exc:
            issue = "First-use evidence is unavailable: " + str(exc)[:160]
    snapshots = []
    result = store.activate(thread, snapshot=snapshots)
    marker = snapshots[0]
    eligible = receipt is not None and result["phase"] == "activated" and marker is not None and marker.get("prompt") is None
    inspection = inspect_session(store.home, thread, executable, need_turn=eligible)
    if store.epochs.read(thread) != marker:
        raise ValueError("Watch enrollment changed during preparation. Continue from the current prompt before starting a watch.")
    if eligible:
        if inspection.hooks["state"] != "trusted":
            issue = "First-use evidence requires successful trusted-hook inspection."
        elif inspection.turn != receipt["turn"]:
            issue = "First-use evidence could not be verified against this chat's running turn."
        else:
            issue = "First-use evidence changed or became unavailable during activation."
            try:
                if store.adopt_bootstrap(thread, VerifiedBootstrap(receipt, marker, inspection)):
                    marker = dict(marker, prompt=receipt["nonce"])
            except (OSError, ValueError, TypeError, RecursionError):
                pass
    if store.epochs.read(thread) != marker:
        raise ValueError("Watch enrollment changed during preparation. Continue from the current prompt before starting a watch.")
    result["hook_ready"] = store.ready(thread)
    result["needs_prompt"] = not result["hook_ready"]
    guidance = readiness(store, thread, executable, inspection=inspection.hooks)
    if guidance["next_action"] == "send-prompt" and issue:
        guidance["message"] += " " + issue
    result["readiness"] = guidance
    return Enrollment(result, marker)


def unenrolled_prompt(home, payload, marker_path=None):
    """Record optional evidence, rechecking enrollment using the caller's optional marker path."""
    thread = identifier(payload["session_id"])
    try:
        identifier(payload.get("turn_id"))
    except (ValueError, TypeError, AttributeError):
        return True
    if payload.get("agent_id") or payload.get("agent_type"):
        return True
    try:
        epochs = Invalidations(home)
        with epochs.locked(Budget(0.1)):
            if epochs.read(thread) is not None:
                return False
            with contextlib.suppress(OSError, ValueError, TypeError, RecursionError):
                Bootstrap(home).record(thread, payload["turn_id"])
            return True
    except (OSError, ValueError, TypeError, RecursionError):
        marker = marker_path or pathlib.Path(home).expanduser() / "toolkit" / "watchers" / "epochs" / thread
        try:
            marker.lstat()
        except FileNotFoundError:
            return True
        return False


class ReadinessError(ValueError):
    """An arm refusal carrying the same structured guidance as diagnostics."""

    def __init__(self, result):
        self.readiness = result
        super().__init__(result["message"])


def build_spec(args, saved=None):
    """Validate a new or reused definition before replacing an active watch."""
    spec = dict(saved or {})
    if args.after is not None:
        spec["deadline"] = {"after": duration(args.after)}
    elif args.at is not None:
        spec["deadline"] = {"at": absolute(args.at)}
    if "deadline" not in spec:
        raise ValueError("--after or --at is required")
    if "at" in spec["deadline"] and spec["deadline"]["at"] <= time.time():
        raise ValueError("absolute deadline has expired; supply a new deadline")
    if args.label is not None:
        spec["label"] = text(args.label, 80)
    if not spec.get("label"):
        raise ValueError("a short --label topic is required")
    spec["cwd"] = str(pathlib.Path(args.cwd or spec.get("cwd", str(pathlib.Path.cwd()))).resolve())
    if not pathlib.Path(spec["cwd"]).is_dir():
        raise ValueError("condition working directory does not exist")
    for field, default in (("poll", 30), ("probe_timeout", 20)):
        value = getattr(args, field)
        spec[field] = duration(value) if value is not None else spec.get(field, default)
    for field in ("probe_python", "probe_argv", "stream_python", "stream_argv"):
        value = getattr(args, field)
        if value is None:
            continue
        condition: Dict[str, Any] = {"stream": field.startswith("stream")}
        if field.endswith("python"):
            with pathlib.Path(value).open("rb") as source:
                raw = source.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise ValueError("saved Python condition exceeded 64 KiB")
            condition["source"] = raw.decode("utf-8")
        else:
            argv = json.loads(value)
            if not isinstance(argv, list) or not argv or not all(isinstance(item, str) and item and "\x00" not in item for item in argv):
                raise ValueError("condition argv must be a nonempty JSON string array")
            executable = executable_path(argv[0], spec["cwd"])
            condition["argv"] = [executable, *argv[1:]]
        spec["condition"] = condition
    codex = args.codex or spec.get("codex", "codex")
    spec["codex"] = executable_path(codex, pathlib.Path.cwd())
    return spec


def arm(store, native, thread, spec):
    """Enroll if needed, reserve its verified epoch, and await a managed watch's acknowledgement."""
    marker = store.epochs.read(thread)
    chat = store.chat(thread)
    native.available()
    if not queue_supported(spec["codex"]):
        raise ValueError("Codex CLI lacks the required queue interface")
    if store.epochs.read(thread) != marker:
        raise ValueError("Watch enrollment changed during prerequisite checks. Arm from the current turn.")
    if marker is None or chat is None:
        enrollment = activate_chat(store, thread, spec["codex"])
        guidance = enrollment.result["readiness"]
        marker = enrollment.marker
    else:
        guidance = readiness(store, thread, spec["codex"])
    chat = store.chat(thread)
    if store.epochs.read(thread) != marker:
        raise ValueError("Watch enrollment changed during preparation. Arm from the current turn.")
    if chat is None or guidance["code"] != "ready":
        raise ReadinessError(guidance)
    generation = str(uuid.uuid4())
    now = time.time()
    deadline = now + spec["deadline"]["after"] if "after" in spec["deadline"] else spec["deadline"]["at"]
    record = {
        "id": generation,
        "thread": thread,
        "label": spec["label"],
        "created": now,
        "deadline": deadline,
        "phase": "starting",
        "ready": False,
        "backend": native.backend,
        "domain": native.domain,
        "service": native.service(generation),
        "spec": spec,
        "epoch": marker["token"],
    }
    store.reserve(record, chat)
    folder = store.root / "runs" / generation
    try:
        folder, environment = prepare_payload(store, generation)
        native.start(record, folder, environment)
        end = time.monotonic() + 10
        while time.monotonic() < end:
            current = store.run(generation)
            if current is None:
                chat = store.chat(thread)
                current = json.loads(chat["receipt"]) if chat and chat["generation"] == generation and chat["receipt"] else None
                if current is None:
                    raise ValueError("worker initialization record disappeared")
            if current["ready"]:
                if not store.current(thread, generation):
                    raise ValueError("watch was cancelled or superseded during startup")
                return {key: current[key] for key in ("id", "thread", "label", "phase", "deadline", "backend")}
            if current["phase"] not in LIVE:
                raise ValueError(current.get("error", "worker failed to initialize"))
            time.sleep(0.05)
        raise ValueError("managed worker did not acknowledge startup within 10 seconds")
    except BaseException as exc:
        with contextlib.suppress(OSError, ValueError):
            store.epochs.invalidate(thread, generation)
        with contextlib.suppress(OSError, ValueError, sqlite3.Error):
            if store.run(generation):
                store.failed(generation, exc)
        with contextlib.suppress(OSError, ValueError, sqlite3.Error):
            store.cancel(thread, advance_epoch=False, expected_generation=generation)
        with contextlib.suppress(OSError, ValueError, sqlite3.Error):
            reap_execution(store, native, record, budget=Budget(3), forget=False)
        raise


class WorkerTerminated(BaseException):
    """External worker shutdown, distinct from an invalidated watch generation."""


class WorkerCancelled(BaseException):
    """Independent invalidation observed while database recovery is pending."""


def prepare_payload(store, generation):
    """Prepare one registered worker snapshot and its minimal inherited environment."""
    folder = store.root / "runs" / identifier(generation)
    directory(folder)
    shutil.copyfile(str(pathlib.Path(__file__)), str(folder / "worker.py"))
    (folder / "worker.py").chmod(0o600)
    environment = {key: os.environ[key] for key in ENVIRONMENT if key in os.environ}
    environment.update(CODEX_HOME=str(store.home), PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
    return folder, environment


def independently_current(store, record):
    """Check prompt cancellation and replacement without touching SQLite."""
    marker = store.epochs.read(record["thread"])
    owner = record["owner"]["id"] if record.get("role") == "condition" else record["id"]
    return bool(marker and marker["token"] == record["epoch"] and marker.get("generation") == owner)


def recover_state(store, record, operation, control=None):
    """Retry local state contention while honoring cancellation and optional condition supervision."""
    while True:
        if not independently_current(store, record):
            raise WorkerCancelled()
        if control is not None and control():
            raise WorkerCancelled()
        try:
            with limited_store(store, Budget(0.25)):
                return operation()
        except sqlite3.OperationalError as exc:
            if not any(message in str(exc).lower() for message in ("database is locked", "database table is locked", "database schema is locked", "database is busy")):
                raise
        except TimeoutError:
            pass
        time.sleep(0.25)


def restore_journals(store, record):
    """Recover durable outcomes without ever replaying a queue submission."""
    folder = store.root / "runs" / record["id"]
    for name in ("trigger", "delivery", "notification", "failure"):
        path = folder / (name + ".json")
        if not path.exists():
            continue
        value = owned_json(path)
        if name == "notification":
            store.notification_posted(record["id"], value)
        elif name == "delivery":
            store.delivered(record["id"], value)
        else:
            store.update(record["id"], **value)


def owned_json(path):
    """Read a bounded private record without accepting links or partial writes."""
    private(path)
    with path.open("r", encoding="utf-8") as source:
        value = source.read(8 * LIMIT)
    return json.loads(value)


def condition_worker(store, native, generation):
    """Run one native-owned condition, supervising its owning watcher and deadline."""
    record = store.run(generation)
    if record is None or record.get("role") != "condition":
        raise ValueError("unknown condition execution")
    native.domain = record["domain"]
    spec = record["spec"]
    next_owner_check = [0.0]
    owner_alive = [True]
    handlers = {signum: signal.getsignal(signum) for signum in (signal.SIGTERM, signal.SIGINT)}

    def terminated(_signum, _frame):
        raise WorkerTerminated()

    def control():
        if time.time() >= record["deadline"]:
            return "deadline"
        if time.monotonic() >= next_owner_check[0]:
            if not independently_current(store, record):
                return "cancelled"
            next_owner_check[0] = time.monotonic() + CANCEL_POLL
            owner_alive[0] = native.alive(record["owner"], budget=Budget(3))
        return None if owner_alive[0] else "cancelled"

    def next_wake():
        return max(0, min(CANCEL_POLL, record["deadline"] - time.time(), next_owner_check[0] - time.monotonic()))

    for signum in handlers:
        signal.signal(signum, terminated)
    try:
        try:
            recover_state(store, record, lambda: store.waiting(generation), control=control)
            stop = control()
            result = {"stop": stop} if stop else command(spec["argv"], timeout=spec["timeout"], cwd=spec["cwd"], stream=spec["stream"], control=control, stdout_errors="strict", next_wake=next_wake)
        except (WorkerTerminated, WorkerCancelled):
            result = {"stop": "cancelled"}
        except (OSError, ValueError) as exc:
            result = {"failure": str(exc)[:RECORD_LIMIT]}
        result = dict(result, observed_at=time.time())
        atomic_json(store.root / "runs" / generation / "condition.json", result)
        recover_state(store, record, lambda: store.condition_finished(generation), control=control)
        atomic_json(store.root / "runs" / generation / "result.json", result)
    except (WorkerCancelled, WorkerTerminated):
        # A durable condition result can outlive its cancelled publisher; ownership remains registered for cleanup.
        pass
    finally:
        for signum, handler in handlers.items():
            signal.signal(signum, handler)
        if native.backend == "launchd":
            with contextlib.suppress(OSError, ValueError):
                native.remove(record)


def supervised_condition(store, native, owner, argv, timeout, cwd, stream, control):
    """Launch and acknowledge a one-shot native condition without losing cleanup ownership."""
    generation = str(uuid.uuid4())
    now = time.time()
    record = {
        "id": generation,
        "role": "condition",
        "thread": owner["thread"],
        "label": owner["label"],
        "epoch": owner["epoch"],
        "owner": {key: owner[key] for key in ("id", "service", "backend", "domain")},
        "backend": native.backend,
        "domain": owner["domain"],
        "service": native.service(generation),
        "created": now,
        "deadline": owner["deadline"],
        "phase": "starting",
        "ready": False,
        "spec": {"argv": argv, "timeout": timeout, "cwd": cwd, "stream": stream},
    }
    recover_state(store, owner, lambda: store.reserve_condition(owner, record))
    folder = store.root / "runs" / generation
    result_path = folder / "result.json"
    try:
        stop = control()
        if stop:
            return {"stop": stop}
        folder, environment = prepare_payload(store, generation)
        native.start(record, folder, environment)
        next_check = time.monotonic() + CANCEL_POLL
        while True:
            stop = control()
            if stop == "cancelled":
                return {"stop": stop}
            pending_path = folder / "condition.json"
            if result_path.exists() or pending_path.exists():
                result = owned_json(result_path if result_path.exists() else pending_path)
                if stop == "deadline" and result.get("observed_at", 0) > owner["deadline"]:
                    return {"stop": stop}
                if "failure" in result:
                    raise ValueError(result["failure"])
                return result
            if stop:
                return {"stop": stop}
            if time.monotonic() >= next_check:
                next_check = time.monotonic() + CANCEL_POLL
                if not native.alive(record, budget=Budget(3)):
                    # Check again after the status query; completion may have raced it.
                    if result_path.exists() or pending_path.exists():
                        continue
                    raise ValueError("native condition exited without a result")
            time.sleep(max(0, min(1.0, next_check - time.monotonic(), owner["deadline"] - time.time())))
    finally:
        try:
            with contextlib.suppress(sqlite3.Error, TimeoutError), limited_store(store, Budget(0.25)):
                store.consume_condition(generation)
        finally:
            # Failed removals retain the record and payload for subsequent maintenance, but a database failure must not skip the native cleanup attempt.
            with contextlib.suppress(OSError, ValueError, sqlite3.Error):
                reap_execution(store, native, record, budget=Budget(3))


def worker(store, native, generation):
    """Monitor independently and journal one delivery through recoverable database contention."""
    record = store.run(generation)
    if record is None:
        raise ValueError("unknown Watch generation")
    native.domain = record["domain"]
    spec = record["spec"]
    folder = store.root / "runs" / generation
    next_cancel_check = [0.0]
    valid = [True]
    handlers = {signum: signal.getsignal(signum) for signum in (signal.SIGTERM, signal.SIGINT)}

    def terminated(_signum, _frame):
        raise WorkerTerminated()

    def control(force=False):
        now = time.monotonic()
        if force or now >= next_cancel_check[0]:
            valid[0] = independently_current(store, record)
            next_cancel_check[0] = now + CANCEL_POLL
        if not valid[0]:
            return "cancelled"
        return "deadline" if time.time() >= record["deadline"] else None

    def next_wake():
        return max(0, min(CANCEL_POLL, record["deadline"] - time.time(), next_cancel_check[0] - time.monotonic()))

    for signum in handlers:
        signal.signal(signum, terminated)
    try:
        condition = spec.get("condition")
        argv = None
        if condition:
            if "source" in condition:
                path = folder / "condition.py"
                with path.open("x", encoding="utf-8") as output:
                    output.write(condition["source"])
                path.chmod(0o600)
                argv = [sys.executable, "-I", str(path)]
            else:
                argv = condition["argv"]
        recover_state(store, record, lambda: store.waiting(generation))
        next_probe = 0
        event = None
        trigger_kind = "condition"
        diagnostic = None
        while event is None:
            stop = control()
            if stop == "cancelled":
                raise WorkerCancelled()
            if stop == "deadline":
                event = {"trigger": "deadline", "summary": ""}
                trigger_kind = "deadline"
            elif argv and time.monotonic() >= next_probe:
                try:
                    timeout = None if condition["stream"] else spec["probe_timeout"]
                    if native.backend == "launchd":
                        result = supervised_condition(store, native, record, argv, timeout, spec["cwd"], condition["stream"], control)
                    else:
                        result = command(argv, timeout=timeout, cwd=spec["cwd"], control=control, stream=condition["stream"], stdout_errors="strict", next_wake=next_wake)
                    if result["stop"] in ("deadline", "cancelled"):
                        continue
                    if result["stop"] or result["returncode"] not in (0, None):
                        raise ValueError("condition failed: " + (result["stop"] or result["stderr"] or "exit {}".format(result["returncode"])))
                    event = result["event"] if condition["stream"] else event_record(result["stdout"].encode("utf-8"))
                    if condition["stream"] and event is None:
                        raise ValueError("condition stream closed without a trigger")
                except (OSError, ValueError, UnicodeError, RecursionError) as exc:
                    event = {"trigger": "monitoring-error", "summary": "Custom condition failed"}
                    trigger_kind = "monitoring-error"
                    diagnostic = str(exc)[:RECORD_LIMIT]
                next_probe = time.monotonic() + spec["poll"]
            else:
                wake = next_wake()
                if argv:
                    wake = min(wake, max(0, next_probe - time.monotonic()))
                time.sleep(wake)
        if control(force=True) == "cancelled":
            raise WorkerCancelled()
        prompt = compact(dict({"toolkit_watch": 1, "id": generation, "topic": record["label"]}, **event))
        trigger = dict(event, trigger_kind=trigger_kind, prompt=prompt, triggered=time.time())
        if diagnostic:
            trigger["diagnostic"] = diagnostic
        atomic_json(folder / "trigger.json", dict(trigger, phase="firing"))
        record = recover_state(store, record, lambda: store.triggered(generation, trigger))
        if not recover_state(store, record, lambda: store.current(record["thread"], generation)) or control(force=True) == "cancelled":
            raise WorkerCancelled()
        receipt = {"phase": "submission-uncertain", "queue_accepted": False, "wake_clean": False, "queue_diagnostic": "submission started; outcome unavailable", "finished": time.time()}
        atomic_json(folder / "delivery.json", receipt)
        # The durable claim commits the one submission attempt; any later cancellation is filtered by the prompt hook.
        try:
            result = command([spec["codex"], "queue", "--thread", record["thread"], "--message", prompt, "--resume"], timeout=30, cwd=str(store.root))
            receipt = {
                "phase": "submission-uncertain" if result["stop"] else "queued" if result["returncode"] == 0 else "submission-failed",
                "queue_accepted": result["returncode"] == 0,
                "wake_clean": result["returncode"] == 0 and not result["stderr"].strip(),
                "queue_diagnostic": result["stderr"][:RECORD_LIMIT],
                "queue_stop": result["stop"],
            }
        except (OSError, ValueError) as exc:
            receipt["queue_diagnostic"] = str(exc)[:RECORD_LIMIT]
        receipt["finished"] = time.time()
        # Retain known delivery evidence for a fatal alert even if its journal or SQL publication fails.
        record.update(receipt)
        atomic_json(folder / "delivery.json", receipt)
        record = recover_state(store, record, lambda: store.delivered(generation, receipt))
        try:
            post_notification(store, record)
            if not independently_current(store, record):
                with limited_store(store, Budget(1)) as budget:
                    clear_notification(store, record["thread"], generation, budget)
        except (OSError, ValueError) as exc:
            notification_error = str(exc)[:240]
            recover_state(store, record, lambda: store.update(generation, notification_error=notification_error))
    except WorkerCancelled:
        with contextlib.suppress(OSError, ValueError, sqlite3.Error), limited_store(store, Budget(1)):
            store.update(generation, phase="cancelled", spec=None)
            restore_journals(store, record)
    except WorkerTerminated:
        with contextlib.suppress(OSError, ValueError, sqlite3.Error), limited_store(store, Budget(1)):
            restore_journals(store, record)
            store.classify_stopped(generation, report=False)
    except BaseException as exc:
        report_failure(store, record, exc)
        with contextlib.suppress(OSError, ValueError, sqlite3.Error), limited_store(store, Budget(1)):
            store.failed(generation, exc)
        raise
    finally:
        try:
            # Journals survive any failed final persistence; later maintenance imports them without replaying delivery.
            with limited_store(store, Budget(1)):
                restore_journals(store, record)
                store.completed(generation)
                remove_payload(store, generation)
        except (OSError, ValueError, sqlite3.Error):
            pass
        finally:
            for signum, handler in handlers.items():
                signal.signal(signum, handler)
            if native.backend == "launchd":
                with contextlib.suppress(OSError, ValueError):
                    native.remove(record)


def hook(store, payload, epoch_advanced=False):
    """Cancel enrolled chats on ordinary prompts and admit only current event envelopes."""
    thread = identifier(payload["session_id"])
    event = payload["hook_event_name"]
    if event not in ("UserPromptSubmit", "SessionStart"):
        return None
    prompt = payload.get("prompt", "")
    envelope = watch_envelope(prompt)
    if envelope is not None:
        try:
            generation = identifier(envelope.get("id"))
        except (ValueError, TypeError):
            generation = None
        if generation and store.admit(thread, prompt, generation):
            return None
        return {"decision": "block", "reason": "Obsolete Toolkit Watch event"}
    if store.epochs.read(thread) is None:
        return None
    if event == "UserPromptSubmit":
        if not epoch_advanced:
            store.epochs.advance(thread, prompt=True, budget=store.budget)
        store.expire_chat(thread, time.time())
        if store.epochs.read(thread) is None:
            return None
    store.observe_hook(thread, event)
    if event == "SessionStart":
        return None
    chat = store.chat(thread)
    if chat and chat["generation"] and chat["valid"]:
        cancel_watch(store, thread, advance_epoch=False)
    return None


def parser():
    """Build the compact command-line interface."""
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("action", choices=("activate", "deactivate", "start", "rearm", "cancel", "clear", "status", "list", "gc", "doctor", "hook", "_worker", "_condition"))
    result.add_argument("--thread", default=os.environ.get("CODEX_THREAD_ID"))
    result.add_argument("--home-b64", help=argparse.SUPPRESS)
    result.add_argument("--id", help=argparse.SUPPRESS)
    deadlines = result.add_mutually_exclusive_group()
    deadlines.add_argument("--after")
    deadlines.add_argument("--at")
    result.add_argument("--label")
    result.add_argument("--cwd")
    result.add_argument("--poll")
    result.add_argument("--probe-timeout")
    conditions = result.add_mutually_exclusive_group()
    for field in ("probe-python", "probe-argv", "stream-python", "stream-argv"):
        conditions.add_argument("--" + field)
    result.add_argument("--codex")
    return result


def main(argv=None):
    """Dispatch helper requests and bounded hooks with optional first-use evidence."""
    entered = time.monotonic()
    args = parser().parse_args(argv)
    home = base64.urlsafe_b64decode(args.home_b64).decode("utf-8") if args.home_b64 else os.environ.get("CODEX_HOME") or str(pathlib.Path.home() / ".codex")
    store = None
    payload = None
    envelope = None
    epoch_advanced = False
    marker_required = False
    hook_budget = None
    output: Any = None
    try:
        if args.action == "hook":
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise ValueError("hook input must be an object")
            thread = identifier(payload.get("session_id"))
            envelope = watch_envelope(payload.get("prompt", ""))
            if not platform_supported():
                if envelope is not None:
                    print(compact({"decision": "block", "reason": "Watch is unavailable on this host"}))
                return 0
            hook_budget = Budget()
            hook_budget.end = entered + (4 if payload.get("hook_event_name") == "UserPromptSubmit" else 8)
            marker_path = pathlib.Path(home).expanduser() / "toolkit" / "watchers" / "epochs" / thread
            marker_required = payload.get("hook_event_name") == "UserPromptSubmit" and envelope is None
            try:
                marker_path.lstat()
            except FileNotFoundError:
                if envelope is not None:
                    print(compact({"decision": "block", "reason": "Watch is not activated in this chat"}))
                    return 0
                if not marker_required or unenrolled_prompt(home, payload, marker_path):
                    return 0
            if marker_required:
                Invalidations(home).advance(thread, prompt=True, budget=hook_budget)
                epoch_advanced = True
        elif args.action in ("cancel", "clear", "deactivate"):
            if not args.thread:
                raise ValueError("--thread or CODEX_THREAD_ID is required")
            identifier(args.thread)
            if not (pathlib.Path(home).expanduser() / "toolkit" / "watchers" / "state.sqlite").exists():
                print(compact({"phase": "absent"}))
                return 0
            if args.action == "deactivate":
                Invalidations(home).remove(args.thread)
            else:
                Invalidations(home).advance(args.thread)
            epoch_advanced = True
        store = Store(home, readonly=True) if args.action == "doctor" else Store(home, budget=hook_budget)
        if args.action == "hook":
            if not isinstance(payload, dict):
                raise ValueError("hook input must be an object")
            output = hook(store, payload, epoch_advanced=epoch_advanced)
            if payload.get("hook_event_name") == "SessionStart" and payload.get("source") != "compact":
                maintenance = reconcile(store, Native(store), budget=Budget(2))
                if maintenance["interrupted"]:
                    output = {"systemMessage": "Toolkit Watch interrupted: " + compact(maintenance["interrupted"])[:1000]}
            if output:
                print(compact(output))
            return 0
        native = Native(store)
        if args.action in ("_worker", "_condition"):
            (worker if args.action == "_worker" else condition_worker)(store, native, identifier(args.id))
            return 0
        maintenance = {"interrupted": [], "diagnostics": []}
        if args.action in ("activate", "deactivate", "start", "rearm", "cancel", "clear", "status"):
            if not args.thread:
                raise ValueError("--thread or CODEX_THREAD_ID is required")
            thread = identifier(args.thread)
        else:
            thread = None
        if args.action in ("activate", "start", "rearm", "status"):
            store.expire_chat(thread, time.time())
        if args.action == "activate":
            output = activate_chat(store, thread, args.codex).result
        elif args.action == "deactivate":
            output = store.deactivate(thread, invalidate=False)
        elif args.action in ("start", "rearm"):
            chat = store.chat(thread)
            saved = json.loads(chat["definition"]) if args.action == "rearm" and chat and chat["definition"] else None
            if args.action == "rearm" and saved is None:
                raise ValueError("no reusable watch definition exists")
            output = arm(store, native, thread, build_spec(args, saved))
        elif args.action in ("cancel", "clear"):
            output = cancel_watch(store, thread, clear=args.action == "clear", advance_epoch=not epoch_advanced)
        elif args.action == "status" or args.action == "list":
            output = {}
        elif args.action == "doctor":
            native.available()
            executable = executable_path(args.codex or "codex", pathlib.Path.cwd())
            output = {
                "backend": native.backend,
                "queue_supported": queue_supported(executable),
                "hook_ready": bool(args.thread and store.ready(args.thread)),
                "activated": bool(args.thread and store.epochs.read(identifier(args.thread))),
                "notification_backend": shutil.which("osascript" if sys.platform == "darwin" else "gdbus"),
                "state": str(store.root),
            }
        else:
            output = {"phase": "collected"}
        if args.action != "doctor":
            if thread and args.action != "deactivate" and store.epochs.read(thread) is not None:
                with store.transaction():
                    store.execute("UPDATE chats SET used=? WHERE thread=?", (time.time(), thread))
            maintenance = reconcile(store, native, budget=Budget(None if args.action == "gc" else 1))
        if args.action == "status":
            output = store.status(thread)
        elif args.action == "list":
            output = {"watches": [store.status(row[0]) for row in store.execute("SELECT thread FROM chats").fetchall()]}
        if args.action in ("status", "doctor"):
            selected = identifier(args.thread) if args.thread else None
            output["readiness"] = readiness(store, selected, args.codex)
        if args.action == "gc":
            try:
                Bootstrap(home).collect()
            except (OSError, ValueError, TypeError, RecursionError) as exc:
                maintenance["diagnostics"].append("First-use cache cleanup: " + str(exc)[:160])
        if maintenance["interrupted"] or maintenance["diagnostics"]:
            output = dict(output, maintenance=maintenance)
        print(compact(output))
        return 0
    except (OSError, ValueError, sqlite3.Error, KeyError, TypeError, RecursionError) as exc:
        if args.action == "hook":
            # Human prompts proceed only after safe invalidation; own events fail closed.
            if marker_required and not epoch_advanced:
                print(compact({"decision": "block", "reason": "Cannot safely invalidate the current Watch: " + str(exc)[:240]}))
            elif envelope is not None:
                print(compact({"decision": "block", "reason": "Watch state unavailable; event not admitted"}))
            else:
                print(compact({"systemMessage": "Toolkit Watch unavailable: " + str(exc)[:240]}))
            return 0
        diagnostic = {"error": str(exc)[:512]}
        if isinstance(exc, ReadinessError):
            diagnostic["readiness"] = exc.readiness
        print(compact(diagnostic))
        return 1
    finally:
        if store is not None:
            store.close()


if __name__ == "__main__":
    sys.exit(main())
