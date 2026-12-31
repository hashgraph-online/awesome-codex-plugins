"""The team's board, kept in a Git ref of the shared repository. No branch or file of the project is touched."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import uuid

from ..core import policy as _policy
from ..core import storage
from ..core.child_process import execute
from ..core.models import TeamError
from .team_state import STOP_VERSION, stop_marker, validate_board

# Checkout-private refs (fetch temporaries, pending writes) always take the current namespace.
_PRIVATE_REFS = _policy.REF_NAMESPACES[0]
BOARD_LIMIT = 1024 * 1024
_OID = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})\Z")
_REPOSITORY_ENV = {"GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
                   "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE"}


def _run(root, *args, prompt=None, check=True, timeout=30, identity=False):
    env = {key: value for key, value in os.environ.items() if key not in _REPOSITORY_ENV}
    env.update(GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never", GIT_NO_REPLACE_OBJECTS="1")
    if identity:
        env.update(GIT_AUTHOR_NAME="nicodeen", GIT_AUTHOR_EMAIL="nicodeen@example.invalid",
                   GIT_COMMITTER_NAME="nicodeen", GIT_COMMITTER_EMAIL="nicodeen@example.invalid")
    result = execute(["git", *args], Path(root), prompt=prompt, timeout=timeout,
                     env=env, inherit_env=False, output_limit=BOARD_LIMIT + 4096)
    if check and (result["returncode"] or result.get("stdout_truncated") or result.get("stderr_truncated")):
        raise TeamError("team-unavailable", "Git could not complete the team operation; check access, connectivity and repository policies.")
    return result


def _output(root, *args, **kwargs):
    return _run(root, *args, **kwargs)["stdout"].strip()


def _path_output(root, *args):
    # Git adds one LF; trailing whitespace before it belongs to the path.
    return _run(root, *args)["stdout"].removesuffix("\n")


def _oid(value):
    if not isinstance(value, str) or not _OID.fullmatch(value):
        raise TeamError("team-invalid-revision", "Team revision must be a complete Git object ID.")
    return value


def _rejected(result):
    """Git refused the push itself, so the remote never applied it."""
    return any(line.startswith("!\t") and ("\t[rejected]" in line or "\t[remote rejected]" in line)
               for line in result["stdout"].splitlines())


def _object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("duplicate key")
        value[key] = item
    return value


def decode_json(raw):
    """Reject ambiguous JSON before validating either marker or board schema."""
    def invalid_constant(value):
        raise ValueError("non-finite value")
    try:
        return json.loads(raw, object_pairs_hook=_object, parse_constant=invalid_constant)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise TeamError("team-invalid-data", "Team metadata is not valid unambiguous JSON.") from exc


@dataclass(frozen=True)
class Repository:
    root: Path
    git_dir: Path
    common_dir: Path
    branch: str | None
    head: str

    @classmethod
    def discover(cls, target):
        target = Path(target).resolve()
        try:
            root = Path(_path_output(target, "rev-parse", "--show-toplevel")).resolve()
            git_dir = Path(_path_output(root, "rev-parse", "--absolute-git-dir")).resolve()
            common_dir = Path(_path_output(root, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()
            head = _oid(_output(root, "rev-parse", "--verify", "HEAD"))
            branch_result = _run(root, "symbolic-ref", "--quiet", "--short", "HEAD", check=False)
            if branch_result["returncode"] not in (0, 1):
                raise TeamError("team-repository", "Could not identify the current checkout branch.")
            return cls(root, git_dir, common_dir, branch_result["stdout"].strip() or None, head)
        except TeamError as exc:
            try:
                look_up_repository(storage.listed(target))
            except FileNotFoundError:
                raise TeamError("team-repository", f"No folder is at {target}.") from exc
            except OSError as cause:  # Git takes a checkout it cannot open for none.
                raise TeamError("team-repository", f"Cannot read {cause.filename}: {cause.strerror}." if cause.strerror
                                else str(cause)) from cause
            except ValueError:
                pass  # A Git file that Git cannot follow either: its refusal stands.
            raise TeamError("team-repository", "Team collaboration requires a Git working tree with an initial commit.") from exc


def admin_folder(parent: Path) -> Path | None:
    """The Git folder of the checkout rooted at `parent`, found without running Git; None where no checkout is."""
    admin = storage.looked_up(parent / ".git")
    if admin.is_file():
        # Git owns these tiny path files; discovery validates them if opted in.
        raw = storage.read_text(admin) if admin.stat().st_size < 4096 else ""
        return storage.real_path(parent / raw[8:].strip()) if raw.startswith("gitdir: ") else admin
    return admin if admin.is_dir() else None


def local_state(parent: Path) -> Path | None:
    """Where the checkout rooted at `parent` would keep a team's local state, in the Git folder its worktrees share;
    None where no checkout is."""
    if (admin := admin_folder(parent)) is None:
        return None
    common = storage.looked_up(admin / "commondir")
    if common.is_file() and common.stat().st_size < 4096:
        admin = storage.real_path(admin / storage.read_text(common).strip())
    return admin / "forge-team/state.json"


def look_up_repository(target) -> None:
    """Raise why the Git folder of the checkout around `target` cannot be opened: Git itself takes it for none."""
    target = storage.resolve_path(target)
    for parent in (target, *target.parents):
        if state := local_state(parent):
            storage.looked_up(state)
            return


@dataclass(frozen=True)
class Snapshot:
    revision: str | None
    board: dict | None


class GitBoard:
    def __init__(self, repo: Repository, remote="origin", pin=None, ref=_policy.TEAM_REFS[0]):
        if not isinstance(remote, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_./-]{0,127}", remote):
            raise TeamError("team-remote", "Choose an existing named Git remote.")
        if ref not in _policy.TEAM_REFS:
            raise TeamError("team-marker", "Team board reference is unsupported.")
        self.repo, self.remote, self._pin, self.ref = repo, remote, pin, ref

    def pin(self):
        fetch = _output(self.repo.root, "remote", "get-url", "--all", self.remote).splitlines()
        push = _output(self.repo.root, "remote", "get-url", "--push", "--all", self.remote).splitlines()
        if len(fetch) != 1 or len(push) != 1 or fetch != push:
            code = "team-destination-changed" if self._pin else "team-remote"
            raise TeamError(code, "Team coordination requires one matching fetch and push destination; choose a dedicated named remote and join again.")
        current = {"remote": self.remote, "endpoint_digest": self._endpoint_digest(fetch[0])}
        if self._pin and any(self._pin.get(key) != value for key, value in current.items()):
            raise TeamError("team-destination-changed", "The joined Git destination changed; inspect it and explicitly join again.")
        self._pin = current
        return current.copy()

    def _endpoint_digest(self, endpoint):
        # Relative file remotes must remain pinned to the same filesystem location.
        if ":" not in endpoint or (os.name == "nt" and len(endpoint) > 1 and endpoint[1] == ":"):
            endpoint = str((self.repo.root / endpoint).resolve())
        return hashlib.sha256(endpoint.encode()).hexdigest()

    def _git(self, command, *args, **kwargs):
        return _run(self.repo.root, "-c", f"remote.{self.remote}.mirror=false", "-c", "push.followTags=false",
                    "-c", "push.recurseSubmodules=no", command, *args, **kwargs)

    def _transport_settings(self):
        settings = {key: [] for key in ("url", "pushurl", "receivepack", "proxy", "proxyAuthMethod", "vcs")}
        remote = self.remote.replace(".", r"\.")
        pattern = rf"^remote\.{remote}\.({'|'.join(settings).lower()})$"
        configured = _run(self.repo.root, "config", "--null", "--get-regexp", pattern, check=False)
        error = "Could not inspect the joined remote's transport settings."
        if configured["returncode"]:
            if configured["returncode"] == 1 and not configured["stdout"] and not configured.get("stdout_truncated"):
                return settings
            raise TeamError("team-remote", error)
        if configured.get("stdout_truncated"):
            # Combined keys can exceed the cap while every original value-only
            # read fits. Discard the batch and retain the old per-key limits.
            for key in settings:
                result = _run(self.repo.root, "config", "--null", "--get-all", f"remote.{self.remote}.{key}", check=False)
                if result["returncode"] not in (0, 1) or result.get("stdout_truncated"):
                    raise TeamError("team-remote", error)
                settings[key] = result["stdout"].split("\0")[:-1]
            return settings
        raw = configured["stdout"]
        if raw and not raw.endswith("\0"):
            raise TeamError("team-remote", error)
        names = {f"remote.{self.remote}.{key.lower()}": key for key in settings}
        for record in raw.split("\0")[:-1]:
            name, _, value = record.partition("\n")
            key = names.get(name)
            if key is None:
                raise TeamError("team-remote", error)
            settings[key].append(value)
        return settings

    def _push(self, receipt):
        return self._send([f"--force-with-lease={self.ref}:{receipt.get('expected') or ''}"],
                          [f"{receipt['revision']}:{self.ref}"])

    def _send(self, flags, refspecs):
        # Git push updates a named remote's tracking refs even with negative fetch
        # mappings. A command-local alias has no mappings and preserves raw URL
        # rewriting semantics; hooks still run, receiving this temporary name.
        alias = "forge-team-" + uuid.uuid4().hex
        options = ["-c", "push.followTags=false", "-c", "push.recurseSubmodules=no"]
        for key, values in self._transport_settings().items():
            for value in values:
                options += ["-c", f"remote.{alias}.{key}={value}"]
        # remote get-url rejects aliases that exist only in command config.
        # Transport resolves them; revalidate the source's two endpoints after
        # copying raw settings, avoiding a second rewrite of expanded URLs.
        self.pin()
        resolved = _output(self.repo.root, *options, "ls-remote", "--get-url", alias)
        if self._endpoint_digest(resolved) != self._pin["endpoint_digest"]:
            raise TeamError("team-destination-changed", "The team transport destination changed; inspect it and join again.")
        return _run(self.repo.root, *options, "push", "--porcelain", "--no-follow-tags", "--recurse-submodules=no",
                    *flags, alias, *refspecs, check=False)

    def read(self, board_id=None, allow_missing=False, allow_moved=False):
        self.pin()
        listing = self._git("ls-remote", "--quiet", "--exit-code", "--refs", self.remote, self.ref, check=False)
        if listing["returncode"] == 2 and not listing["stdout"]:
            if allow_missing:
                return Snapshot(None, None)
            raise TeamError("team-board-missing", "The joined team board is missing; inspect the remote before recovering.")
        if listing["returncode"] or listing.get("stdout_truncated"):
            raise TeamError("team-unavailable", "Could not read the team board; teammate visibility is unknown.")
        rows = [line.split("\t") for line in listing["stdout"].splitlines()]
        if len(rows) != 1 or len(rows[0]) != 2 or rows[0][1] != self.ref:
            raise TeamError("team-invalid-data", "The remote returned an ambiguous team reference.")
        _oid(rows[0][0])
        temporary = _PRIVATE_REFS + "team-fetch/" + uuid.uuid4().hex
        revision = None
        try:
            self._git("fetch", "--quiet", "--no-tags", "--no-prune", "--no-prune-tags",
                      "--no-write-fetch-head", "--no-recurse-submodules", "--no-auto-maintenance",
                      "--no-write-commit-graph", "--refmap=", self.remote, f"{self.ref}:{temporary}")
            revision = _oid(_output(self.repo.root, "rev-parse", "--verify", temporary))
            board = self._board_at(revision, allow_moved)
            if board_id is not None and board["board_id"] != board_id:
                raise TeamError("team-board-replaced", "The team board identity changed; inspect it and join again.")
            return Snapshot(revision, board)
        finally:
            if revision:
                _run(self.repo.root, "update-ref", "-d", temporary, revision, check=False)
            else:
                # A failed fetch can still have installed this invocation's private ref.
                found = _run(self.repo.root, "rev-parse", "--verify", temporary, check=False)
                if found["returncode"] == 0 and _OID.fullmatch(found["stdout"].strip()):
                    _run(self.repo.root, "update-ref", "-d", temporary, found["stdout"].strip(), check=False)

    def _board_at(self, revision, allow_moved=False):
        tree = _output(self.repo.root, "ls-tree", _oid(revision))
        match = re.fullmatch(r"100644 blob ([a-f0-9]{40}|[a-f0-9]{64})\tboard\.json", tree)
        if not match:
            raise TeamError("team-invalid-data", "The team commit must contain only a regular board.json file.")
        blob = match[1]
        if int(_output(self.repo.root, "cat-file", "-s", blob)) > BOARD_LIMIT:
            raise TeamError("team-invalid-data", "Team metadata exceeds the supported size limit.")
        raw = _output(self.repo.root, "cat-file", "blob", blob)
        if "\ufffd" in raw:
            raise TeamError("team-invalid-data", "Team metadata must use valid UTF-8.")
        value = decode_json(raw)
        # DEC-008: only a caller inspecting a move reads a stop marker as data.
        return value if allow_moved and stop_marker(value) is not None else validate_board(value)

    def _parents(self, revision):
        return _output(self.repo.root, "rev-list", "--parents", "-n", "1", _oid(revision)).split()[1:]

    def _ancestor(self, older, newer):
        result = _run(self.repo.root, "merge-base", "--is-ancestor", _oid(older), _oid(newer), check=False)
        if result["returncode"] not in (0, 1):
            raise TeamError("team-write-unknown", "The pending team publication cannot be reconciled from available Git history.")
        return result["returncode"] == 0

    def reconcile(self, receipt):
        """Return current state if applied, otherwise None; None is not a retry grant."""
        applied, current = self._reconcile(receipt)
        if applied:
            self.release(receipt)
        return current if applied else None

    def release(self, receipt):
        """Drop only this attempt's unchanged private ref, in either namespace, after confirmation or discard."""
        self._validate_receipt(receipt)
        revision = receipt["revision"]
        for namespace in _policy.REF_NAMESPACES:
            _run(self.repo.root, "update-ref", "--no-deref", "-d",
                 f"{namespace}team-pending/{revision}", revision, check=False)

    def _reconcile(self, receipt):
        self._validate_receipt(receipt)
        attempt = _oid(receipt["revision"])
        expected = receipt.get("expected")
        if expected is not None:
            _oid(expected)
        current = self.read(allow_missing=expected is None)
        if current.revision is None:
            return False, current
        if current.board["board_id"] != receipt["board_id"]:
            if expected is None:
                return False, current
            raise TeamError("team-board-replaced", "The pending operation belongs to a different team board.")
        if self._ancestor(attempt, current.revision):
            return True, current
        if expected is not None and not self._ancestor(expected, current.revision):
            raise TeamError("team-write-unknown", "The team history changed; inspect the pending operation before retrying.")
        return False, current

    @staticmethod
    def _validate_receipt(receipt):
        if (not isinstance(receipt, dict) or not isinstance(receipt.get("board_id"), str) or
                not re.fullmatch(r"[a-f0-9]{32}", receipt["board_id"])):
            raise TeamError("team-write-unknown", "The pending team receipt is invalid; preserve it before recovery.")
        _oid(receipt.get("revision"))
        if receipt.get("expected") is not None:
            _oid(receipt["expected"])

    def retry(self, receipt):
        """Retry exactly the retained commit; never create a second operation."""
        self._validate_receipt(receipt)
        applied, current = self._reconcile(receipt)
        if applied:
            self.release(receipt)
            return current
        if current.revision != receipt.get("expected"):
            raise TeamError("team-contention", "The team board changed; the pending publication was not applied.")
        board = self._board_at(receipt["revision"])
        parents = self._parents(receipt["revision"])
        if board["board_id"] != receipt["board_id"] or parents != ([receipt["expected"]] if receipt.get("expected") else []):
            raise TeamError("team-write-unknown", "The retained team commit does not match its receipt; preserve it before recovery.")
        return self._publish(receipt, board)

    def _commit(self, value, parent, message):
        """A commit whose tree holds only board.json."""
        raw = json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":")) + "\n"
        if len(raw.encode()) > BOARD_LIMIT:
            raise TeamError("team-invalid-data", "Team metadata exceeds the supported size limit.")
        blob = _oid(_output(self.repo.root, "hash-object", "-w", "--stdin", prompt=raw))
        tree = _oid(_output(self.repo.root, "mktree", prompt=f"100644 blob {blob}\tboard.json\n"))
        args = ["commit-tree", tree]
        if parent is not None:
            args += ["-p", _oid(parent)]
        signing = _run(self.repo.root, "config", "--bool", "--get", "commit.gpgSign", check=False)
        if signing["returncode"] == 0 and signing["stdout"].strip() == "true":
            args.append("-S")
        return _oid(_output(self.repo.root, *args,
                            prompt=message + f"\n\n{_policy.PRODUCT} operation: " + uuid.uuid4().hex + "\n", identity=True))

    def write(self, board, expected, remember, message=f"{_policy.PRODUCT} team update"):
        board = validate_board(board)
        self.pin()
        revision = self._commit(board, expected, message)
        receipt = {"revision": revision, "expected": expected, "board_id": board["board_id"]}
        # The receipt alone does not keep its commit alive through Git cleanup.
        # Retain it even if remember raises after persisting the receipt.
        _run(self.repo.root, "update-ref", "--no-deref", f"{_PRIVATE_REFS}team-pending/{revision}", revision, "")
        remember(receipt)
        return self._publish(receipt, board)

    def move(self, board_id, expect, message):
        """DEC-008: one atomic push starts the current ref at `expect` and leaves a stop marker on this Forge-era ref.

        Returns whether this call pushed and the revision the board moved from. Once any push moved
        this board, whoever sent it, a rerun sends nothing, so it only finishes the local steps."""
        target = _policy.TEAM_REFS[0]
        if self.ref == target:
            raise TeamError("team-marker", "Only a Forge-era team board can move to the current ref.")
        _oid(expect)
        moved = self._moved(board_id, expect, target)
        if moved is not None:
            return {"pushed": False, "moved_from": moved[1]}
        stop = self._commit({"version": STOP_VERSION, "board_id": board_id, "moved_to": target}, expect, message)
        # Leases: the current ref must not exist yet, and this ref must still be at the reviewed revision.
        flags = ["--atomic", f"--force-with-lease={target}:", f"--force-with-lease={self.ref}:{expect}"]
        refspecs = [f"{expect}:{target}", f"{stop}:{self.ref}"]
        # A dry run sends nothing; Git fails it when the remote cannot push atomically or a lease is stale.
        if self._send(["--dry-run", *flags], refspecs)["returncode"]:
            moved = self._moved(board_id, expect, target)
            if moved is not None:
                return {"pushed": False, "moved_from": moved[1]}
            raise TeamError("team-unavailable", "A dry run of the move failed, so nothing was sent: the remote must accept atomic pushes, and access and hooks must allow the push.")
        result = self._send(flags, refspecs)
        if result["returncode"] == 0:
            return {"pushed": True, "moved_from": expect}
        unconfirmed = "The board move was not confirmed; rerun team migrate with the same --expect to finish or retry it."
        try:
            moved = self._moved(board_id, expect, target)
        except TeamError as exc:
            if exc.code in ("team-upgrade-changed", "team-already-initialized"):
                raise  # Another write won a lease before this push could land, so it changed neither ref.
            raise TeamError("team-write-unknown", unconfirmed) from exc
        if moved is not None:
            return {"pushed": moved[0] == stop, "moved_from": moved[1]}
        if result.get("timed_out") or result.get("termination_error") or not _rejected(result):
            raise TeamError("team-write-unknown", unconfirmed)
        raise TeamError("team-unavailable", "Git rejected the move, so neither ref changed; check repository access, hooks and branch policies.")

    def _moved(self, board_id, expect, target):
        """None while this board still waits at `expect`; once it moved, its stop revision and the revision it moved from.

        The current ref is read first, so a move landing between the two reads shows its stop marker."""
        following = GitBoard(self.repo, self.remote, pin=self._pin, ref=target)
        existing = following.read(allow_missing=True, allow_moved=True).revision
        observed = self.read(board_id, allow_moved=True)
        if stop_marker(observed.board) is None:
            if existing is not None:
                raise TeamError("team-already-initialized", f"{target} already exists, so this board cannot move there; inspect that ref first.")
            if observed.revision != expect:
                raise TeamError("team-upgrade-changed", "The board changed; review its current revision before consenting to the move again.")
            return None
        parents = self._parents(observed.revision)
        if (observed.board["moved_to"] == target and len(parents) == 1
                and self._ancestor(parents[0], following.read(board_id).revision)):
            return observed.revision, parents[0]
        raise TeamError("team-marker", "The board's stop marker does not continue on the current ref; inspect both refs before continuing.")

    def _publish(self, receipt, board):
        revision, expected = receipt["revision"], receipt.get("expected")
        self.pin()
        result = self._push(receipt)
        if result["returncode"] == 0:
            self.release(receipt)
            return Snapshot(revision, board)
        try:
            applied, current = self._reconcile(receipt)
        except TeamError as exc:
            raise TeamError("team-write-unknown", "Team publication could not be confirmed; retain the pending operation and reconcile before retrying.") from exc
        if applied:
            self.release(receipt)
            return current
        if current.revision != expected:
            raise TeamError("team-contention", "The team board changed; the pending publication was not applied.")
        if result.get("timed_out") or result.get("termination_error") or not _rejected(result):
            raise TeamError("team-write-unknown", "Team publication was not confirmed; retain the pending operation until its result can be reconciled.")
        if any(reason in result["stdout"] for reason in ("stale info", "fetch first", "non-fast-forward")):
            raise TeamError("team-contention", "The team board changed; refresh ownership before retrying.")
        raise TeamError("team-unavailable", "Git rejected the team publication; check repository access, hooks and branch policies.")
