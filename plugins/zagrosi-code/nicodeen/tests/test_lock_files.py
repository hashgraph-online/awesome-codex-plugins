"""Lock files: a command waiting for a lock never writes into it.

Windows locks bytes for real: a write onto a byte another handle has locked fails with EACCES. Two commands that found
a lock file empty both wrote its first byte before locking, so the second could write onto the byte the first had just
locked, fail with `[Errno 13] Permission denied` and lose its record.
"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

import pytest

from forge_test_helpers import load_zagrosi_module
from test_team_git import repositories


@pytest.fixture
def forge():
    return load_zagrosi_module()


@contextmanager
def held_while_empty(forge, lock: Path):
    """Hold the lock on a lock file that is still empty, as a waiter meets it when it found the file empty just before
    a peer wrote its byte and locked it."""
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a+b") as peer:
        forge.storage._lock_first_byte(peer.fileno())
        try:
            yield
        finally:
            forge.storage._lock_first_byte(peer.fileno(), release=True)


def test_a_state_lock_waiter_waits_without_writing_into_the_held_lock(forge, tmp_path):
    path = tmp_path / "implementation" / "nicodeen-progress.json"
    lock = path.with_name(f"{path.name}.lock")

    def record(state):
        state["events"].append("green")

    with held_while_empty(forge, lock):
        with pytest.raises(TimeoutError, match="Timed out waiting for state lock"):
            forge.storage.update_json_locked(path, lambda: {"events": []}, record, timeout_seconds=0.05)
        # Size, not content: Windows also refuses this process a read of the held byte through another handle.
        assert lock.stat().st_size == 0
    with forge.storage.file_lock(path):
        # Once held, the lock file gets the byte that older helpers, finding it empty, would write before locking.
        assert lock.stat().st_size == 1
    assert forge.storage.update_json_locked(path, lambda: {"events": []}, record) == {"events": ["green"]}
    assert lock.read_bytes() == b"\0"


def test_a_team_lock_waiter_waits_without_writing_into_the_held_lock(forge, repositories):
    _, (alice, _) = repositories
    local = forge.team_config.LocalTeam(forge.team_git.Repository.discover(alice))
    lock = local.directory / "lock"
    with held_while_empty(forge, lock):
        with pytest.raises(forge.models.TeamError) as busy, local.locked(timeout=0.05):
            pass
        assert busy.value.code == "team-local-busy" and lock.stat().st_size == 0
    with local.locked():
        assert lock.stat().st_size == 1
    with local.locked():
        pass
    assert lock.read_bytes() == b"\0"
