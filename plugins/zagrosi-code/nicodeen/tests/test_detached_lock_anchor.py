"""A private detached lock anchor isolates concurrent runs; any unsafe anchor fails closed."""
from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from forge_test_helpers import DETACHED_LOCK_ANCHOR_ENV as ANCHOR, DETACHED_POSIX_ONLY, load_zagrosi_module

pytestmark = DETACHED_POSIX_ONLY


def private_directory(path: Path) -> Path:
    path.mkdir(mode=0o700)
    path.chmod(0o700)
    return path


def test_private_anchor_serializes_holders_and_names_itself(tmp_path, monkeypatch):
    module = load_zagrosi_module()
    anchor = private_directory(tmp_path / "anchor")
    monkeypatch.setenv(ANCHOR, str(anchor))
    with module.locks.detached_global_lock(time.monotonic() + 2.0) as require_authority:
        require_authority()
        with pytest.raises(module.models.DetachedImplementationError) as caught:
            with module.locks.detached_global_lock(time.monotonic() + 0.2):
                raise AssertionError("unreachable")
    assert caught.value.code == "detached-lock-timeout"
    assert caught.value.details["path"] == str(anchor)
    with module.locks.detached_global_lock(time.monotonic() + 0.2) as require_authority:
        require_authority()


def test_distinct_private_anchors_do_not_contend_and_holders_keep_their_own(tmp_path, monkeypatch):
    module = load_zagrosi_module()
    first, second = (private_directory(tmp_path / name) for name in ("first", "second"))
    monkeypatch.setenv(ANCHOR, str(first))
    with module.locks.detached_global_lock(time.monotonic() + 2.0) as require_first:
        monkeypatch.setenv(ANCHOR, str(second))
        with module.locks.detached_global_lock(time.monotonic() + 0.2) as require_second:
            require_second()
            require_first()


def test_private_anchor_must_belong_to_the_current_user(tmp_path, monkeypatch):
    module = load_zagrosi_module()
    monkeypatch.setenv(ANCHOR, str(private_directory(tmp_path / "anchor")))
    anchor = module.locks.detached_global_lock_anchor()
    descriptor = os.open(anchor.path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        module.locks.require_safe_detached_global_anchor(descriptor, anchor)
        with pytest.raises(module.models.DetachedImplementationError) as caught:
            module.locks.require_safe_detached_global_anchor(descriptor, anchor._replace(owner=anchor.owner + 1))
    finally:
        os.close(descriptor)
    assert caught.value.code == "unsafe-detached-global-lock"


@pytest.mark.parametrize("change", ["opened-to-group", "replaced"])
def test_private_anchor_changed_while_held_loses_authority(tmp_path, monkeypatch, change):
    module = load_zagrosi_module()
    anchor = private_directory(tmp_path / "anchor")
    monkeypatch.setenv(ANCHOR, str(anchor))
    with module.locks.detached_global_lock(time.monotonic() + 2.0) as require_authority:
        require_authority()
        if change == "opened-to-group":
            anchor.chmod(0o750)
        else:
            anchor.rename(tmp_path / "moved")
            private_directory(anchor)
        with pytest.raises(module.models.DetachedImplementationError) as caught:
            require_authority()
    assert caught.value.code == "unsafe-detached-global-lock"


def unsafe_anchors(tmp_path: Path) -> dict[str, str]:
    target = private_directory(tmp_path / "target")
    (tmp_path / "link").symlink_to(target, target_is_directory=True)
    shared = tmp_path / "shared"
    shared.mkdir()
    shared.chmod(0o750)
    regular = tmp_path / "regular"
    regular.write_text("not a directory\n")
    return {
        "empty": "",
        "relative": "relative/anchor",
        "group-readable": str(shared),
        "missing": str(tmp_path / "missing"),
        "symlink": str(tmp_path / "link"),
        "regular-file": str(regular),
    }


@pytest.mark.parametrize("case", ["empty", "relative", "group-readable"])
def test_unsafe_private_anchor_is_refused(tmp_path, monkeypatch, case):
    module = load_zagrosi_module()
    monkeypatch.setenv(ANCHOR, unsafe_anchors(tmp_path)[case])
    with pytest.raises(module.models.DetachedImplementationError) as caught:
        with module.locks.detached_global_lock(time.monotonic() + 0.2):
            raise AssertionError("unreachable")
    assert caught.value.code == "unsafe-detached-global-lock"


@pytest.mark.parametrize("case", ["missing", "symlink", "regular-file"])
def test_unopenable_private_anchor_fails_like_an_unopenable_root(tmp_path, monkeypatch, case):
    module = load_zagrosi_module()
    monkeypatch.setenv(ANCHOR, unsafe_anchors(tmp_path)[case])
    with pytest.raises(OSError) as caught:
        with module.locks.detached_global_lock(time.monotonic() + 0.2):
            raise AssertionError("unreachable")
    assert not isinstance(caught.value, module.models.DetachedImplementationError)
