"""One checkout's part in a team: that it opted in, who it is, and work that has yet to reach the board."""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import math
import os
import re
import stat
import tempfile
import uuid

from ..core import policy, storage
from ..core.models import TeamError
from .team_git import decode_json
from .team_state import MAX_SESSIONS, validate_board

_LIMIT = 8 * 1024 * 1024
_MAX_CHECKOUTS = 128
_MAX_BINDINGS = 512


def _read(path, limit=_LIMIT):
    try:
        observed = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(observed.st_mode) or observed.st_nlink != 1 or observed.st_size > limit:
        raise TeamError("team-local-state", "Team metadata must be a bounded regular file without links.")
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(descriptor, "rb") as stream:
        opened = os.fstat(stream.fileno())
        if ((observed.st_dev, observed.st_ino) != (opened.st_dev, opened.st_ino) or
                not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1):
            raise TeamError("team-local-state", "Team metadata changed while opening it; retry after inspection.")
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise TeamError("team-local-state", "Team metadata exceeds the local size limit.")
    return decode_json(raw)


def _hex(value, length=32):
    return isinstance(value, str) and re.fullmatch(rf"[a-f0-9]{{{length}}}", value)


def _oid(value):
    return _hex(value, 40) or _hex(value, 64)


def _receipt(value):
    return (isinstance(value, dict) and _oid(value.get("revision")) and _hex(value.get("board_id"))
            and "expected" in value and (value["expected"] is None or _oid(value["expected"])))


def _valid_group(record):
    names = record.get("sections")
    return ("sections" not in record or
            isinstance(names, list) and 0 < len(names) <= 99
            and all(isinstance(name, str) and policy.SECTION_RE.fullmatch(name) for name in names)
            and names == sorted(set(names)))


def _checkout_valid(value):
    if (not isinstance(value, dict) or set(value) != {"checkout_id", "sessions", "bindings", "pending"}
            or not _hex(value["checkout_id"]) or not isinstance(value["sessions"], dict)
            or len(value["sessions"]) > MAX_SESSIONS or not isinstance(value["bindings"], dict)
            or len(value["bindings"]) > _MAX_BINDINGS):
        return False
    if any(not _hex(key) or not _hex(generation) for key, generation in value["sessions"].items()):
        return False
    for key, binding in value["bindings"].items():
        if (not _hex(key, 64) or not isinstance(binding, dict) or set(binding) - {"sections"} != {"session_id", "generation"}
                or not _valid_group(binding)
                or not _hex(binding["session_id"]) or not _hex(binding["generation"])):
            return False
    pending = value["pending"]
    if pending is not None and (not _receipt(pending) or not isinstance(pending.get("action"), str)
            or pending.get("action") not in {"start", "update", "finish", "recover", "request", "ack", "result"}
            or not _hex(pending.get("session_id")) or not _hex(pending.get("generation"))
            or not _valid_group(pending) or "binding" not in pending or (pending["binding"] is not None and not _hex(pending["binding"], 64))):
        return False
    return True


def _cache_valid(cache):
    if cache is not None:
        if (not isinstance(cache, dict) or set(cache) != {"revision", "board", "observed_at"}
                or not _oid(cache["revision"]) or type(cache["observed_at"]) not in (int, float)
                or not 0 <= cache["observed_at"] <= 1e12 or not math.isfinite(cache["observed_at"])):
            return False
        validate_board(cache["board"])
    return True


def _state_valid(value):
    if (not isinstance(value, dict) or set(value) != {"version", "participant_id", "connection", "pending_init", "checkouts", "cache"}
            or type(value["version"]) is not int or value["version"] != 1 or not _hex(value["participant_id"])
            or not isinstance(value["checkouts"], dict) or len(value["checkouts"]) > _MAX_CHECKOUTS or not _cache_valid(value["cache"])):
        return False
    connection = value["connection"]
    if connection is not None and (not isinstance(connection, dict)
            or set(connection) != {"remote", "endpoint_digest", "board_id", "marker_digest", "name"}
            or not _hex(connection["board_id"]) or not _hex(connection["endpoint_digest"], 64)
            or not _hex(connection["marker_digest"], 64)
            or any(not isinstance(connection[key], str) or not connection[key] for key in ("remote", "name"))):
        return False
    pending = value["pending_init"]
    if pending is not None and (not isinstance(pending, dict) or not _hex(pending.get("board_id"))
            or not isinstance(pending.get("pin"), dict)
            or set(pending["pin"]) != {"remote", "endpoint_digest"}
            or not isinstance(pending["pin"]["remote"], str) or not _hex(pending["pin"]["endpoint_digest"], 64)
            or not isinstance(pending.get("name"), str)
            or ("ref" in pending and pending["ref"] not in policy.TEAM_REFS)
            or ("receipt" in pending and not _receipt(pending["receipt"]))):
        return False
    return all((_hex(key) or _hex(key, 64)) and _checkout_valid(checkout)
               for key, checkout in value["checkouts"].items())


def _marker_text(value):
    return json.dumps(value, sort_keys=True, indent=2) + "\n"


def marker_file(ref):
    """A board ref's discovery marker lives in the same name family (DEC-003)."""
    return f"{policy.STATE_DIRS[policy.TEAM_REFS.index(ref)]}/team.json"


def _directory(path):
    if path.is_symlink():
        raise TeamError("team-local-state", "Team metadata directories cannot be symbolic links.")
    path.mkdir(mode=0o700, exist_ok=True)
    if not path.is_dir():
        raise TeamError("team-local-state", "Team metadata requires a directory.")


def _encoded(value):
    return (json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def _write(path, value):
    raw = _encoded(value)
    if len(raw) > _LIMIT and value["cache"] is not None:
        value["cache"] = None
        raw = _encoded(value)
    if len(raw) > _LIMIT:
        raise TeamError("team-local-state", "Team metadata exceeds the local size limit.")
    _replace(path, raw)


def _replace(path, raw):
    _read(path)
    descriptor, name = tempfile.mkstemp(prefix=".team-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
        if os.name == "posix":
            parent = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(parent)
            finally:
                os.close(parent)
    finally:
        if os.path.exists(name):
            os.unlink(name)


class LocalTeam:
    def __init__(self, repo):
        self.repo = repo
        self.directory = repo.common_dir / "forge-team"
        self.path = self.directory / "state.json"
        self.key = self._identity(repo.git_dir) or self._checkout_key(repo.git_dir)
        self._held = False

    @staticmethod
    def _checkout_key(directory):
        return hashlib.sha256(os.fsencode(str(directory))).hexdigest()

    @staticmethod
    def _identity(directory):
        value = _read(directory / "forge-team-checkout.json", limit=4096)
        if value is None:
            return None
        if (not isinstance(value, dict) or set(value) != {"version", "key"}
                or type(value["version"]) is not int or value["version"] != 1 or not _hex(value["key"])):
            raise TeamError("team-checkout-identity", "The checkout identity is invalid; preserve it and inspect Git administrative metadata.")
        return value["key"]

    def _registered_keys(self):
        directory = self.repo.common_dir / "worktrees"
        try:
            entries = list(directory.iterdir())
        except FileNotFoundError:
            entries = []
        directories = [self.repo.common_dir, *(path.resolve() for path in entries if path.is_dir())]
        registered = {self.key}
        for path in directories:
            registered.add(self._checkout_key(path))
            if identity := self._identity(path):
                registered.add(identity)
        return registered

    def compact(self, state, board=None):
        """Retire known former ownership; never discard unresolved or registered work."""
        if board is not None:
            for checkout in state["checkouts"].values():
                if checkout["pending"] is not None:
                    continue
                owned = {identity: row["generation"] for identity, row in board["sessions"].items()
                         if row["participant_id"] == state["participant_id"]
                         and row["checkout_id"] == checkout["checkout_id"]}
                checkout["sessions"] = {identity: generation for identity, generation in checkout["sessions"].items()
                                        if owned.get(identity) == generation}
                # Retain the old generation until explicit rebinding or finish:
                # existing callers must still receive ownership-lost fencing.
                checkout["bindings"] = {key: binding for key, binding in checkout["bindings"].items()
                                        if binding["session_id"] in board["sessions"]}
        # Administrative registration survives a locked or unmounted worktree.
        # Merely missing its working directory is not evidence of retirement.
        registered = self._registered_keys()
        observed = board if board is not None else (state.get("cache") or {}).get("board")
        active = {row["checkout_id"] for row in (observed or {}).get("sessions", {}).values()
                  if row["participant_id"] == state["participant_id"]}
        state["checkouts"] = {key: checkout for key, checkout in state["checkouts"].items()
                              if key in registered or checkout["checkout_id"] in active
                              or checkout["pending"] is not None or checkout["sessions"] or checkout["bindings"]}

    def admit_checkout(self, state, checkout):
        if self.key not in state["checkouts"]:
            if len(state["checkouts"]) >= _MAX_CHECKOUTS:
                raise TeamError("team-local-capacity", "Local checkout capacity is full; resolve retained work before joining another checkout.")
            state["checkouts"][self.key] = checkout

    @staticmethod
    def require_capacity(checkout, identity, binding):
        if (identity not in checkout["sessions"] and len(checkout["sessions"]) >= MAX_SESSIONS
                or binding is not None and binding not in checkout["bindings"]
                and len(checkout["bindings"]) >= _MAX_BINDINGS):
            raise TeamError("team-local-capacity", "Local task or plan binding capacity is full; finish retained work before adding another binding.")

    @contextmanager
    def locked(self, timeout=storage.LOCK_WAIT_SECONDS):
        _directory(self.directory)
        lock_path = self.directory / "lock"
        if lock_path.is_symlink():
            raise TeamError("team-local-state", "The team state lock cannot be a symbolic link.")
        descriptor = os.open(lock_path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
        try:
            observed = os.fstat(descriptor)
            if not stat.S_ISREG(observed.st_mode) or observed.st_nlink != 1:
                raise TeamError("team-local-state", "The team lock must be a regular single-link file.")
            # Held across the board publication: a free lock is what lets a later command
            # treat a leftover pending receipt as abandoned and reconcile or retry it.
            with storage.exclusive_lock(descriptor, timeout, lambda: TeamError(
                    "team-local-busy", "Another nicodeen process is updating local team state; retry shortly.")):
                self._held = True
                try:
                    yield self
                finally:
                    self._held = False
        finally:
            os.close(descriptor)

    def load(self):
        if self.directory.is_symlink():
            raise TeamError("team-local-state", "Team state directory cannot be a symbolic link.")
        value = _read(self.path)
        if value is None:
            return {"version": 1, "participant_id": uuid.uuid4().hex, "connection": None,
                    "pending_init": None, "checkouts": {}, "cache": None}
        if not _state_valid(value):
            raise TeamError("team-local-state", "Local team state is invalid; preserve it before recovery.")
        return value

    def save(self, state):
        if not self._held:
            raise TeamError("team-local-state", "Local team state must be saved while holding its lock.")
        if not _state_valid(state):
            raise TeamError("team-local-state", "Refusing to save invalid local team state.")
        _write(self.path, state)

    def checkout(self, state, *, defer=False):
        if not self._held:
            raise TeamError("team-local-state", "Checkout identity must be saved while holding the team lock.")
        # Re-read under the lock: another invocation may have created the
        # identity after this LocalTeam object was constructed.
        identity = self._identity(self.repo.git_dir)
        legacy_key = self._checkout_key(self.repo.git_dir)
        self.key = identity or legacy_key
        value = state["checkouts"].get(self.key)
        migrated_key = None
        if identity is not None and value is None:
            # Legacy migration writes the identity before replacing state.
            # The durable identity is proof of the matching original record,
            # even if the clone moved before that state replacement completed.
            matches = [(key, checkout) for key, checkout in state["checkouts"].items()
                       if _hex(key, 64) and checkout["checkout_id"] == identity]
            if len(matches) > 1:
                raise TeamError("team-checkout-recovery", "The checkout identity matches multiple legacy records; preserve them and inspect local team state.")
            if matches:
                migrated_key, value = matches[0]
        elif identity is None and value is not None:
            migrated_key = legacy_key
            self.key = value["checkout_id"]
            if self.key in state["checkouts"]:
                raise TeamError("team-checkout-recovery", "The legacy checkout identity conflicts with another record; preserve both before recovery.")
        self.compact(state)
        if value is None:
            if not defer and len(state["checkouts"]) >= _MAX_CHECKOUTS:
                raise TeamError("team-local-capacity", "Local checkout capacity is full; resolve retained work before joining another checkout.")
            if identity is None:
                registered = self._registered_keys()
                if any(_hex(key, 64) and key not in registered and
                       (checkout["pending"] is not None or checkout["sessions"] or checkout["bindings"])
                       for key, checkout in state["checkouts"].items()):
                    raise TeamError("team-checkout-recovery", "Retained legacy checkout work cannot be identified at this location. Restore the original repository location and run team status once before moving it again; do not discard its state.")
                self.key = uuid.uuid4().hex
            value = {"checkout_id": uuid.uuid4().hex, "sessions": {}, "bindings": {}, "pending": None}
        if not _checkout_valid(value):
            raise TeamError("team-local-state", "The checkout's team state is invalid; preserve it before recovery.")
        if identity is None:
            _replace(self.repo.git_dir / "forge-team-checkout.json", _encoded({"version": 1, "key": self.key}))
        if migrated_key is not None:
            state["checkouts"].pop(migrated_key, None)
        # A fresh observation may free historical ownership at the capacity limit.
        # Keep a new checkout transient until that observation can admit it.
        if not defer or len(state["checkouts"]) < _MAX_CHECKOUTS:
            self.admit_checkout(state, value)
        return value

    def _discovery(self, ref):
        """One family's discovery file; a Forge-era one may be DEC-008's tombstone, read as the new ref's marker."""
        path = self.repo.root / marker_file(ref)
        if not os.path.lexists(path):
            return None  # Including a regular file where the family's directory would be.
        if path.parent.is_symlink():
            raise TeamError("team-marker", "Team discovery directory cannot be a symbolic link.")
        marker = _read(path, limit=4096)
        if marker is None:
            return None
        keys = set(marker) if isinstance(marker, dict) else set()
        if keys in ({"version", "board_id", "ref"}, {"version", "board_id", "moved_to"}) and _hex(marker["board_id"]):
            if marker["version"] == 1 and type(marker["version"]) is int and marker.get("ref") == ref:
                return marker
            if (marker["version"] == 2 and type(marker["version"]) is int and ref != policy.TEAM_REFS[0]
                    and marker.get("moved_to") == policy.TEAM_REFS[0]):
                return {"version": 1, "board_id": marker["board_id"], "ref": marker["moved_to"]}
        raise TeamError("team-marker", "Team discovery marker is invalid or unsupported.")

    def marker(self):
        """DEC-003 and DEC-008: the current family's marker wins, and both families must name one board."""
        found = [marker for marker in map(self._discovery, policy.TEAM_REFS) if marker is not None]
        if len({marker["board_id"] for marker in found}) > 1:
            raise TeamError("team-marker", "Team discovery files name different boards; inspect them before continuing.")
        return found[0] if found else None

    @staticmethod
    def marker_digest(marker):
        return hashlib.sha256(json.dumps(marker, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    @classmethod
    def marker_digests(cls, marker):
        """A moved board keeps its identity: its marker in either family names the same team (DEC-008)."""
        return {cls.marker_digest({**marker, "ref": ref}) for ref in policy.TEAM_REFS}

    def movable(self, board_id):
        """DEC-008: raise unless move_marker can rewrite this checkout's discovery for `board_id`."""
        found = self.marker()
        if found is None or found["board_id"] != board_id:
            raise TeamError("team-marker", "Team discovery names another board; it will not be moved.")
        family = (self.repo.root / marker_file(policy.TEAM_REFS[0])).parent
        if family.is_symlink() or (os.path.lexists(family) and not family.is_dir()):
            raise TeamError("team-local-state", f"{family.name} must be a directory, not a link or file, before the board moves.")

    def move_marker(self, board_id):
        """DEC-008: the Forge-era discovery file becomes the tombstone, then the current family gets its marker.

        Only the two team.json files change, and a rerun changes nothing."""
        current, forge_era = policy.TEAM_REFS
        self.movable(board_id)
        tombstone = {"version": 2, "board_id": board_id, "moved_to": current}
        path = self.repo.root / marker_file(forge_era)
        if _read(path, limit=4096) != tombstone:
            _replace(path, _marker_text(tombstone).encode())
        self.write_marker(board_id, current)
        return self.marker()

    def write_marker(self, board_id, ref=policy.TEAM_REFS[0]):
        """Discovery for a board under `ref`, written in that ref's name family.

        A moved board's tombstone already names the current ref, so its missing current marker is still written."""
        if not isinstance(board_id, str) or not re.fullmatch(r"[a-f0-9]{32}", board_id):
            raise TeamError("team-marker", "Team board identity is invalid.")
        if ref not in policy.TEAM_REFS:
            raise TeamError("team-marker", "Team board reference is unsupported.")
        wanted = {"version": 1, "board_id": board_id, "ref": ref}
        existing = self.marker()
        if existing is not None and existing != wanted:
            raise TeamError("team-marker", "An unrelated team marker exists; it will not be replaced.")
        if self._discovery(ref) is not None:
            return
        parent = (self.repo.root / marker_file(ref)).parent
        _directory(parent)
        descriptor, temporary = tempfile.mkstemp(prefix=".team-", dir=parent)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                stream.write(_marker_text(wanted))
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.link(temporary, parent / "team.json")
            except FileExistsError:
                if self.marker() != wanted:
                    raise TeamError("team-marker", "A team marker appeared during setup; it will not be replaced.")
        finally:
            os.unlink(temporary)
