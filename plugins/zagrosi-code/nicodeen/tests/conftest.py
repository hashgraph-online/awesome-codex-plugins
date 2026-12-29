"""Keep isolated verified runtimes alive for their complete test-module lifetime."""

import os
import tempfile
from types import SimpleNamespace

import pytest

from forge_test_helpers import DETACHED_LOCK_ANCHOR_ENV, load_zagrosi_module
from runtime_support import runtime_scope


@pytest.fixture(scope="session", autouse=True)
def isolated_native_hosts(tmp_path_factory):
    """Keep host detection and installed-plugin reads independent of the developer's agent session."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path_factory.mktemp("claude-config")))
        for name in ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID", "CLAUDE_CODE_PLUGIN_CACHE_DIR"):
            patch.delenv(name, raising=False)
        yield


@pytest.fixture(scope="module", autouse=True)
def verified_runtime_scope():
    with runtime_scope():
        yield


@pytest.fixture(scope="session")
def detached_lock_anchors(tmp_path_factory):
    return tmp_path_factory.mktemp("detached-lock-anchors")


@pytest.fixture(autouse=True)
def private_detached_lock_anchor(detached_lock_anchors, monkeypatch):
    """Lock a per-test anchor so parallel workers and other suites never contend on the machine-wide lock."""
    monkeypatch.setenv(DETACHED_LOCK_ANCHOR_ENV, tempfile.mkdtemp(dir=detached_lock_anchors))


@pytest.fixture
def root_anchor_runtime(monkeypatch):
    """A runtime whose detached lock resolves the production root anchor, with flock on "/" recorded, never applied.

    A kernel lock on "/" would contend with every suite on the machine. Children keep this test's private anchor.
    """
    import fcntl

    runtime = load_zagrosi_module()
    # In-process lookups read a variable nobody sets; os.environ, inherited by children, keeps the private anchor.
    unset = "ZAGROSI_TEST_ROOT_ANCHOR_RUNTIME_UNSET"
    monkeypatch.delenv(unset, raising=False)
    monkeypatch.setattr(runtime.detached_contract, "DETACHED_GLOBAL_LOCK_ANCHOR_ENV", unset)
    root = os.stat(os.sep)
    real_flock = fcntl.flock
    root_requests: list[tuple[int, int]] = []

    def flock(file, operation: int) -> None:
        observed = os.fstat(file if isinstance(file, int) else file.fileno())
        if (observed.st_dev, observed.st_ino) == (root.st_dev, root.st_ino):
            root_requests.append((file, operation))
        else:
            real_flock(file, operation)

    monkeypatch.setattr(fcntl, "flock", flock)
    return SimpleNamespace(module=runtime, root_requests=root_requests)
