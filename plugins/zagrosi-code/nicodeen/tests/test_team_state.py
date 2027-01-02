"""Portable task claims retain ownership across aliases, contention and recovery."""
from copy import deepcopy
import errno
import io
import json
import os
import subprocess
import tarfile

import pytest

from forge_test_helpers import ROOT, git_out, load_zagrosi_module, run_raw, run_script_raw
from test_team_collaboration import repositories  # noqa: F401  (pytest fixture)


BOARD, FIRST, SECOND, OWNER, CHECKOUT, GENERATION = (f"{value:032x}" for value in range(1, 7))


@pytest.fixture
def team():
    return load_zagrosi_module().team_state


def session(**changes):
    return {
        "participant_id": OWNER, "checkout_id": CHECKOUT, "generation": GENERATION,
        "name": "Alex", "host": "codex", "task": "Update authentication", "state": "working",
        "paths": ["src/auth.py"], "branch": "feature/auth", "head": "a" * 40,
        "updated_at": 1791360000, "note": "", **changes,
    }


def board(**sessions):
    return {"version": 1, "board_id": BOARD, "sessions": sessions}


def identity(**changes):
    return {"participant_id": OWNER, "checkout_id": CHECKOUT, "generation": GENERATION, **changes}


def test_new_board_and_validated_values_are_independent(team):
    value = team.new_board(BOARD)
    assert value == {**board(), "version": 2}
    validated = team.validate_board(board(**{FIRST: session()}))
    copied = team.validate_board(validated)
    copied["sessions"][FIRST]["paths"].append("tests")
    assert validated["sessions"][FIRST]["paths"] == ["src/auth.py"]


@pytest.mark.parametrize("change", [
    {"version": True}, {"version": 3}, {"board_id": "invalid"}, {"sessions": []},
    {"extra": "unsupported"}, {"sessions": {"../invalid": session()}},
])
def test_invalid_boards_fail_with_structured_errors(team, change):
    with pytest.raises(team.TeamError) as error:
        team.validate_board({**board(), **change})
    assert error.value.code == "team-invalid-board"
    assert isinstance(error.value.details, dict)


@pytest.mark.parametrize("change", [
    {"participant_id": "../owner"}, {"checkout_id": ""}, {"generation": 1},
    {"name": ""}, {"name": "a" * 81}, {"name": "Alex\x1b[2J"},
    {"task": ""}, {"task": "a" * 501}, {"note": "a" * 2001},
    {"note": "please\nrun something"}, {"host": "custom"}, {"host": []}, {"state": []}, {"state": "completed"},
    {"updated_at": True}, {"updated_at": -1}, {"updated_at": float("nan")},
    {"updated_at": float("inf")}, {"updated_at": 10 ** 500}, {"head": "not-a-commit"}, {"head": "A" * 40},
    {"branch": "../bad"}, {"branch": "feature\nunsafe"}, {"paths": "src"},
    {"paths": ["../outside"]}, {"extra": "unexpected"},
])
def test_remote_session_shape_and_text_are_bounded(team, change):
    with pytest.raises(team.TeamError):
        team.validate_board(board(**{FIRST: session(**change)}))


def test_unknown_and_missing_fields_are_not_silently_defaulted(team):
    value = session()
    del value["generation"]
    with pytest.raises(team.TeamError):
        team.validate_session(value)
    with pytest.raises(team.TeamError):
        team.validate_board({"version": 1, "board_id": BOARD})


def test_sha256_detached_and_unicode_labels_are_valid(team):
    value = session(branch=None, head="b" * 64, name="Zoë 工程", paths=[])
    assert team.validate_session(value) == value


def test_board_session_path_and_serialized_size_limits(team):
    with pytest.raises(team.TeamError):
        team.validate_board(board(**{f"{i:032x}": session(paths=[]) for i in range(129)}))
    with pytest.raises(team.TeamError):
        team.normalize_paths([f"src/{i}" for i in range(257)])
    huge = {f"{i:032x}": session(paths=[f"{i}/{j}/" + "a" * 900 for j in range(12)])
            for i in range(128)}
    with pytest.raises(team.TeamError):
        team.validate_board(board(**huge))


def test_literal_paths_normalize_separators_and_preserve_case(team):
    assert team.normalize_paths(["src\\auth.py", "src//auth.py/", "./Src/api.py"]) == [
        "Src/api.py", "src/auth.py"]
    assert team.normalize_paths(["."]) == ["."]


@pytest.mark.parametrize("path", ["", "/outside", "C:/outside", "../x", "a/../x",
    ".git/config", "src/.GIT/index", "src/*.py", "src/a?.py", "src/[ab]", "src/a\0b",
    "src/a\nb", "src/a\u202eb", "src/a.", "src/a ", "CON", "src/NUL.txt", "src/aux"])
def test_unsafe_and_ambiguous_paths_rejected(team, path):
    with pytest.raises(team.TeamError):
        team.normalize_paths([path])


@pytest.mark.parametrize("left,right,expected", [
    ("src", "src/a.py", True), ("src/a.py", "src", True),
    ("src/a.py", "src/b.py", False), ("src", "src-other", False),
    ("src/A.py", "SRC/a.py", True), ("café/x", "cafe\u0301/x", True),
    ("Straße/x", "STRASSE/x", True), (".", "anything/file", True),
])
def test_portable_scope_overlap(team, left, right, expected):
    assert team.paths_overlap(left, right) is expected


def test_path_coverage_is_directional_and_all_required_paths_must_fit(team):
    assert team.paths_cover(["src", "tests/auth.py"], ["src/auth.py", "tests/auth.py"])
    assert not team.paths_cover(["src/auth.py"], ["src"])
    assert not team.paths_cover(["src"], ["src/auth.py", "tests/auth.py"])
    assert not team.paths_cover([], ["src"])
    assert team.paths_cover([], [])


def make_link(path, target, *, hard=False):
    try:
        os.link(target, path) if hard else path.symlink_to(target, target_is_directory=target.is_dir())
    except OSError:
        pytest.skip("filesystem links unavailable")


def test_local_symlinks_retain_declared_and_resolved_claims(team, tmp_path):
    (tmp_path / "src").mkdir()
    make_link(tmp_path / "alias", tmp_path / "src")
    assert team.normalize_paths(["alias/new.py"], root=tmp_path) == ["alias/new.py", "src/new.py"]
    assert team.paths_cover(team.normalize_paths(["alias"], root=tmp_path), ["src/new.py"], root=tmp_path)
    assert team.paths_overlap("alias", "src/new.py", root=tmp_path)


def test_outside_symlink_and_loop_do_not_grant_ownership(team, tmp_path):
    make_link(tmp_path / "escape", tmp_path.parent)
    with pytest.raises(team.TeamError):
        team.normalize_paths(["escape/file"], root=tmp_path)
    try:
        (tmp_path / "loop").symlink_to("loop")
    except OSError:
        pytest.skip("symlink unavailable")
    with pytest.raises(team.TeamError):
        team.normalize_paths(["loop/file"], root=tmp_path)


@pytest.mark.parametrize("missing_child", [False, True], ids=["loop-error", "missing-child-before-loop"])
def test_nonstrict_resolution_cannot_hide_a_loop_ancestor(team, tmp_path, monkeypatch, missing_child):
    loop = tmp_path.resolve() / "loop"
    original = team.Path.resolve
    def windows_resolve(path, strict=False):
        if path == loop or loop in path.parents:
            if strict:
                if missing_child and path != loop:
                    raise FileNotFoundError(errno.ENOENT, "Missing descendant", str(path))
                raise OSError(errno.ELOOP, "Cannot resolve symlink loop", str(path))
            return path
        return original(path, strict=strict)
    monkeypatch.setattr(team.Path, "resolve", windows_resolve)
    for operation in (
        lambda: team.normalize_paths(["loop/missing/file"], root=tmp_path),
        lambda: team.paths_cover(["."], ["loop/missing/file"], root=tmp_path),
        lambda: team.with_session(board(), FIRST, session(paths=["loop/missing/file"]), root=tmp_path),
    ):
        with pytest.raises(team.TeamError) as error:
            operation()
        assert error.value.code == "team-invalid-path"


def test_nonexistent_future_paths_remain_reservable(team, tmp_path):
    assert team.normalize_paths(["future/nested/new.py"], root=tmp_path) == ["future/nested/new.py"]
    assert team.paths_cover(["future"], ["future/nested/new.py"], root=tmp_path)


def test_dangling_internal_symlink_retains_future_target(team, tmp_path):
    make_link(tmp_path / "alias.py", tmp_path / "future.py")
    assert team.normalize_paths(["alias.py"], root=tmp_path) == ["alias.py", "future.py"]
    assert team.paths_cover(["alias.py", "future.py"], ["alias.py"], root=tmp_path)


def test_local_hardlink_aliases_overlap_and_cover(team, tmp_path):
    (tmp_path / "original").write_text("shared")
    make_link(tmp_path / "alias", tmp_path / "original", hard=True)
    assert team.paths_overlap("original", "alias", root=tmp_path)
    assert team.paths_cover(["original"], ["alias"], root=tmp_path)


def test_claim_conflict_retains_original_board_and_identifies_peer(team):
    original = board(**{FIRST: session()})
    snapshot = deepcopy(original)
    with pytest.raises(team.TeamError) as error:
        team.with_session(original, SECOND, session(checkout_id="b" * 32, paths=["SRC"]))
    assert error.value.code == "team-conflict"
    assert error.value.details["session_id"] == FIRST
    assert original == snapshot


def test_disjoint_claims_survive_updates_and_own_claim_is_excluded(team):
    original = board(**{FIRST: session()})
    result = team.with_session(original, SECOND, session(checkout_id="b" * 32, paths=["tests"]))
    updated = team.with_session(result, FIRST, session(paths=["src"], note="expanded"))
    assert updated["sessions"][SECOND] == result["sessions"][SECOND]
    assert updated["sessions"][FIRST]["paths"] == ["src"]
    assert original["sessions"][FIRST]["paths"] == ["src/auth.py"]


def test_same_checkout_writers_serialize_but_planning_announcements_coexist(team):
    original = board(**{FIRST: session()})
    with pytest.raises(team.TeamError) as error:
        team.with_session(original, SECOND, session(paths=["tests"]))
    assert error.value.code == "team-conflict"
    result = team.with_session(original, SECOND, session(paths=[], state="planning"))
    assert len(result["sessions"]) == 2


def test_stale_handoff_and_blocked_claims_keep_reservations(team):
    for state in ("handoff", "blocked", "review"):
        original = board(**{FIRST: session(state=state, updated_at=0)})
        with pytest.raises(team.TeamError):
            team.with_session(original, SECOND, session(checkout_id="b" * 32))


def test_require_session_fences_owner_checkout_and_recovered_generation(team):
    current = board(**{FIRST: session()})
    assert team.require_session(current, FIRST, **identity()) == session()
    for key in identity():
        with pytest.raises(team.TeamError) as error:
            team.require_session(current, FIRST, **identity(**{key: "b" * 32}))
        assert error.value.code == "team-ownership-lost"
    with pytest.raises(team.TeamError) as error:
        team.require_session(current, SECOND, **identity())
    assert error.value.code == "team-session-missing"


def test_named_branch_commits_advance_but_branch_switch_requires_update(team):
    current = board(**{FIRST: session()})
    assert team.require_session(current, FIRST, **identity(), branch="feature/auth", head="b" * 40)
    for branch in ("feature/other", None):
        with pytest.raises(team.TeamError) as error:
            team.require_session(current, FIRST, **identity(), branch=branch, head="a" * 40)
        assert error.value.code == "team-checkout-changed"


def test_detached_head_requires_exact_commit_when_checkout_is_checked(team):
    current = board(**{FIRST: session(branch=None)})
    assert team.require_session(current, FIRST, **identity(), branch=None, head="a" * 40)
    assert team.require_session(current, FIRST, **identity())
    with pytest.raises(team.TeamError):
        team.require_session(current, FIRST, **identity(), branch=None, head="b" * 40)


def test_explicit_removal_preserves_peers_and_fails_for_missing_session(team):
    original = board(**{FIRST: session(), SECOND: session(paths=[], state="planning")})
    result = team.without_session(original, FIRST)
    assert result == board(**{SECOND: session(paths=[], state="planning")})
    assert FIRST in original["sessions"]
    with pytest.raises(team.TeamError) as error:
        team.without_session(result, FIRST)
    assert error.value.code == "team-session-missing"


def test_retargeted_symlink_does_not_expand_stored_reservation(team, tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "other").mkdir()
    make_link(tmp_path / "alias", tmp_path / "src")
    owned = team.normalize_paths(["alias"], root=tmp_path)
    (tmp_path / "alias").unlink()
    make_link(tmp_path / "alias", tmp_path / "other")
    assert not team.paths_cover(owned, ["alias/new.py"], root=tmp_path)
    assert not team.paths_cover(owned, ["alias"], root=tmp_path)


@pytest.mark.parametrize("hard", [False, True])
def test_claims_detect_local_aliases_without_modifying_existing_claims(team, tmp_path, hard):
    (tmp_path / "source").write_text("shared")
    make_link(tmp_path / "alias", tmp_path / "source", hard=hard)
    original = board(**{FIRST: session(paths=["source"])})
    with pytest.raises(team.TeamError) as error:
        team.with_session(original, SECOND, session(checkout_id="b" * 32, paths=["alias"]), root=tmp_path)
    assert error.value.code == "team-conflict"
    assert original["sessions"][FIRST]["paths"] == ["source"]


@pytest.mark.parametrize("field", ["name", "task", "note"])
@pytest.mark.parametrize("control", ["\x7f", "\u202e", "\u2028", "\u2029"])
def test_display_text_cannot_hide_controls_or_inject_lines(team, field, control):
    with pytest.raises(team.TeamError) as error:
        team.validate_board(board(**{FIRST: session(**{field: "before" + control + "after"})}))
    assert error.value.code == "team-invalid-board"


def test_shared_plain_text_rule_handles_unicode_empty_and_non_strings(team):
    assert team.is_plain_text("Zoë 工程", 80)
    assert team.is_plain_text("", 80, empty=True)
    assert not team.is_plain_text("", 80)
    assert not team.is_plain_text([], 80)
    assert not team.is_plain_text("a" * 81, 80)


# DEC-008 moved boards, written by hand the way `team migrate` publishes them.
NEW_REF, OLD_REF = "refs/heads/nicodeen/team", "refs/heads/forge/team"


def _publish(remote, ref, content, parent=None):
    blob = git_out(remote, "hash-object", "-w", "--stdin", stdin=json.dumps(content, sort_keys=True) + "\n")
    tree = git_out(remote, "mktree", stdin=f"100644 blob {blob}\tboard.json\n")
    commit = git_out(remote, "-c", "user.name=Test engineer", "-c", "user.email=test@example.invalid",
                  "commit-tree", tree, *(("-p", parent) if parent else ()), "-m", "Team board")
    git_out(remote, "update-ref", ref, commit)


def _discovery(root, directory, value):
    (root / directory).mkdir(exist_ok=True)
    (root / directory / "team.json").write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


def _forge_era_team(remote, *roots):
    """A board and discovery file as Forge 0.6.0 left them."""
    _publish(remote, OLD_REF, {"version": 2, "board_id": BOARD, "sessions": {}})
    for root in roots:
        _discovery(root, ".forge", {"version": 1, "board_id": BOARD, "ref": OLD_REF})


def _move_board(remote, board_id=BOARD):
    """The board continues on the new ref; the old ref keeps only a stop marker."""
    head = git_out(remote, "rev-parse", OLD_REF)
    git_out(remote, "update-ref", NEW_REF, head)
    _publish(remote, OLD_REF, {"version": 3, "board_id": board_id, "moved_to": NEW_REF}, parent=head)
    return head


def _move_discovery(root, board_id=BOARD):
    """A checkout that merged the move: the new marker plus the Forge-era tombstone."""
    _discovery(root, ".nicodeen", {"version": 1, "board_id": BOARD, "ref": NEW_REF})
    _discovery(root, ".forge", {"version": 2, "board_id": board_id, "moved_to": NEW_REF})


def _team(root, action, *args, script=None):
    argv = ("team", action, "--target-dir", str(root), *args)
    result = run_script_raw(script, *argv) if script else run_raw(*argv)
    return result.returncode, json.loads(result.stdout)


def _join(root, name="Alex", script=None):
    return _team(root, "join", "--remote", "origin", "--name", name, script=script)


def test_moved_board_stop_marker_is_followed_for_the_same_board(repositories):
    first, _, remote = repositories
    _forge_era_team(remote, first)
    assert _join(first)[0] == 0
    head = _move_board(remote)  # This branch still has the Forge-era marker.
    code, status = _team(first, "status")
    assert (code, status["status"], status["revision"]) == (0, "fresh", git_out(remote, "rev-parse", NEW_REF)), status
    code, started = _team(first, "start", "--task", "Update docs", "--host", "codex")
    assert code == 0, started
    assert git_out(remote, "rev-parse", f"{NEW_REF}~1") == head and git_out(remote, "rev-parse", f"{OLD_REF}^") == head


def test_moved_board_stop_marker_for_another_board_fails_team_marker(repositories):
    first, _, remote = repositories
    _forge_era_team(remote, first)
    assert _join(first)[0] == 0
    _move_board(remote, board_id=SECOND)
    code, status = _team(first, "status")
    assert (code, status["error_code"]) == (1, "team-marker"), status


@pytest.mark.parametrize("beside", [True, False], ids=["beside-new-marker", "tombstone-only"])
def test_moved_discovery_tombstone_yields_to_the_new_marker(repositories, beside):
    first, second, remote = repositories
    _forge_era_team(remote, first)
    assert _join(first)[0] == 0
    _move_board(remote)
    _move_discovery(first)
    _move_discovery(second)
    if not beside:
        (second / ".nicodeen/team.json").unlink()
    code, status = _team(first, "status")  # Joined before the move.
    assert (code, status["status"]) == (0, "fresh"), status
    assert load_zagrosi_module().team.configured(second)
    code, joined = _join(second, "Blair")
    assert (code, joined["joined"], joined["revision"]) == (0, True, git_out(remote, "rev-parse", NEW_REF)), joined


def test_moved_discovery_files_must_name_one_board(repositories):
    first, _, remote = repositories
    _forge_era_team(remote, first)
    _move_board(remote)
    _move_discovery(first, board_id=SECOND)
    code, joined = _join(first)
    assert (code, joined["error_code"]) == (1, "team-marker"), joined


@pytest.mark.parametrize("board_id", [BOARD, SECOND], ids=["same-board", "another-board"])
def test_joining_from_a_branch_before_the_move_follows_only_its_board(repositories, board_id):
    _, second, remote = repositories
    _forge_era_team(remote, second)
    head = _move_board(remote, board_id=board_id)
    code, joined = _join(second, "Blair")
    if board_id != BOARD:
        assert (code, joined["error_code"]) == (1, "team-marker"), joined
        return
    assert (code, joined["joined"], joined["revision"]) == (0, True, head), joined
    code, started = _team(second, "start", "--task", "Write docs", "--host", "codex")
    assert code == 0, started
    assert git_out(remote, "rev-parse", f"{NEW_REF}~1") == head and git_out(remote, "rev-parse", f"{OLD_REF}^") == head


def test_pending_forge_era_write_is_retried_on_the_moved_board(repositories, capsys, monkeypatch):
    first, _, remote = repositories
    _forge_era_team(remote, first)
    assert _join(first)[0] == 0
    forge = load_zagrosi_module()

    def invoke(action, *args):
        code = forge.entrypoint.main(["team", action, "--target-dir", str(first), *args])
        return code, json.loads(capsys.readouterr().out)

    with monkeypatch.context() as patch:
        patch.setattr(forge.team_git.GitBoard, "_push",
                      lambda *args: {"returncode": 124, "stdout": "", "stderr": "", "timed_out": True})
        assert invoke("start", "--task", "Before the move")[1]["error_code"] == "team-write-unknown"
    head = _move_board(remote)
    stop = git_out(remote, "rev-parse", OLD_REF)
    code, retried = invoke("retry")
    assert (code, retried["recovered_operation"]) == (0, True), retried
    assert git_out(remote, "rev-parse", f"{NEW_REF}~1") == head and git_out(remote, "rev-parse", OLD_REF) == stop


@pytest.mark.parametrize("case", ["moved-to-forge-era-ref", "stop-on-current-ref", "stop-on-both-refs"])
def test_stop_marker_must_lead_from_the_forge_era_ref_to_the_current_one(repositories, case):
    first, _, remote = repositories
    stop = {"version": 3, "board_id": BOARD, "moved_to": NEW_REF}
    if case == "stop-on-current-ref":
        _publish(remote, NEW_REF, {"version": 2, "board_id": BOARD, "sessions": {}})
        _discovery(first, ".nicodeen", {"version": 1, "board_id": BOARD, "ref": NEW_REF})
        assert _join(first)[0] == 0
        _publish(remote, NEW_REF, stop, parent=git_out(remote, "rev-parse", NEW_REF))
    else:
        _forge_era_team(remote, first)
        assert _join(first)[0] == 0
        head = _move_board(remote)
        if case == "moved-to-forge-era-ref":
            _publish(remote, OLD_REF, {**stop, "moved_to": OLD_REF}, parent=head)
        else:
            _publish(remote, NEW_REF, stop, parent=head)
    code, status = _team(first, "status")
    assert (code, status["error_code"]) == (1, "team-marker"), status


@pytest.mark.parametrize("change", [{"version": True}, {"version": 3.0}, {"board_id": "A" * 32},
                                    {"moved_to": None}, {"sessions": {}}])
def test_stop_markers_are_strict(team, change):
    with pytest.raises(team.TeamError) as moved:
        team.validate_board({"version": 3, "board_id": BOARD, "moved_to": NEW_REF})
    assert (moved.value.code, moved.value.details) == ("team-board-moved", {"board_id": BOARD, "moved_to": NEW_REF})
    value = {"version": 3, "board_id": BOARD, "moved_to": NEW_REF, **change}
    assert team.stop_marker(value) is None
    with pytest.raises(team.TeamError) as failed:
        team.validate_board(value)
    assert failed.value.code == "team-invalid-board"


@pytest.mark.parametrize("directory, value", [
    (".nicodeen", {"version": 2, "board_id": BOARD, "moved_to": NEW_REF}),
    (".forge", {"version": 2, "board_id": BOARD, "moved_to": OLD_REF}),
    (".forge", {"version": 2.0, "board_id": BOARD, "moved_to": NEW_REF}),
    (".forge", {"version": 2, "board_id": "A" * 32, "moved_to": NEW_REF}),
    (".forge", {"version": 2, "board_id": BOARD, "moved_to": NEW_REF, "ref": OLD_REF}),
], ids=["current-family", "names-the-forge-era-ref", "float-version", "uppercase-board", "extra-key"])
def test_tombstones_are_strict(repositories, directory, value):
    first, _, _ = repositories
    forge = load_zagrosi_module()
    _discovery(first, directory, value)
    with pytest.raises(forge.models.TeamError) as failed:
        forge.team_config.LocalTeam(forge.team_git.Repository.discover(first)).marker()
    assert failed.value.code == "team-marker"


def test_tombstone_only_checkout_gets_its_current_marker(repositories):
    first, _, _ = repositories
    forge = load_zagrosi_module()
    local = forge.team_config.LocalTeam(forge.team_git.Repository.discover(first))
    _discovery(first, ".forge", {"version": 1, "board_id": BOARD, "ref": OLD_REF})
    with pytest.raises(forge.models.TeamError):
        local.write_marker(BOARD)  # This board has not moved.
    _discovery(first, ".forge", {"version": 2, "board_id": BOARD, "moved_to": NEW_REF})
    local.write_marker(BOARD)
    assert json.loads((first / ".nicodeen/team.json").read_text()) == {"version": 1, "board_id": BOARD, "ref": NEW_REF}


def test_client_joined_on_the_current_ref_never_returns_to_a_forge_era_board(repositories):
    first, _, remote = repositories
    _publish(remote, NEW_REF, {"version": 2, "board_id": BOARD, "sessions": {}})
    _discovery(first, ".nicodeen", {"version": 1, "board_id": BOARD, "ref": NEW_REF})
    assert _join(first)[0] == 0
    current = git_out(remote, "rev-parse", NEW_REF)
    # An older branch's Forge-era discovery file, and a restored live board under the Forge-era ref.
    (first / ".nicodeen/team.json").unlink()
    _discovery(first, ".forge", {"version": 1, "board_id": BOARD, "ref": OLD_REF})
    _publish(remote, OLD_REF, {"version": 1, "board_id": BOARD, "sessions": {}})
    restored = git_out(remote, "rev-parse", OLD_REF)
    assert restored != current
    code, status = _team(first, "status")
    assert (code, status["revision"]) == (0, current), status
    assert git_out(remote, "rev-parse", OLD_REF) == restored


def test_a_forge_file_is_not_a_discovery_family(repositories):
    first, _, remote = repositories
    _publish(remote, NEW_REF, {"version": 2, "board_id": BOARD, "sessions": {}})
    _discovery(first, ".nicodeen", {"version": 1, "board_id": BOARD, "ref": NEW_REF})
    (first / ".forge").write_text("Another tool's settings\n")
    code, joined = _join(first)
    assert (code, joined["joined"]) == (0, True), joined


@pytest.fixture(scope="module")
def forge_060(tmp_path_factory):
    """The last Forge release, built from its tag."""
    found = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "-q", "--verify", "refs/tags/v0.6.0^{commit}"],
                           capture_output=True, timeout=30)
    if found.returncode:
        pytest.skip("Tag v0.6.0 is absent (shallow clone); the Forge 0.6.0 client check needs it.")
    archive = subprocess.run(["git", "-C", str(ROOT), "archive", "--format=tar", "v0.6.0"],
                             capture_output=True, check=True, timeout=60).stdout
    root = tmp_path_factory.mktemp("forge-0.6.0")
    with tarfile.open(fileobj=io.BytesIO(archive)) as bundle:
        bundle.extractall(root, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))  # Python before 3.11.4 has none.
    return root / "scripts/zagrosi_skills.py"


def _outcomes(**results):
    return {case: (code, result.get("error_code")) for case, (code, result) in results.items()}


def test_moved_board_halts_a_forge_060_client(forge_060, repositories):
    first, second, remote = repositories
    _forge_era_team(remote, first, second)
    assert _join(first, script=forge_060)[0] == 0
    head = _move_board(remote)
    stop = git_out(remote, "rev-parse", OLD_REF)
    # The stop marker halts it on a branch from before the move; the tombstone halts it once the move is merged.
    assert _outcomes(joined=_team(first, "status", script=forge_060), joining=_join(second, "Blair", script=forge_060)) == {
        "joined": (1, "team-invalid-board"), "joining": (1, "team-invalid-board")}
    _move_discovery(first)
    _move_discovery(second)
    assert _outcomes(joined=_team(first, "status", script=forge_060), joining=_join(second, "Blair", script=forge_060)) == {
        "joined": (1, "team-marker"), "joining": (1, "team-marker")}
    assert (git_out(remote, "rev-parse", NEW_REF), git_out(remote, "rev-parse", OLD_REF)) == (head, stop)
