"""Stable release selection, daily scheduling and host upgrades in isolated profiles."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from dataclasses import replace
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from forge_test_helpers import load_zagrosi_module

PLUGIN = "nicodeen@zagrosi"
REPOSITORY = "zagrosi-code/nicodeen"
VERSION = "0.9.0"
COMMIT = "b" * 40
PACKAGE = {"skill": hashlib.sha256(b"current").digest()}


@pytest.fixture(scope="module")
def engine():
    return load_zagrosi_module()


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    home = tmp_path.resolve()
    monkeypatch.chdir(home)
    isolate_git(home, monkeypatch)
    monkeypatch.delenv("CLAUDE_CODE_PLUGIN_CACHE_DIR", raising=False)
    for name, path in {
        "HOME": home,
        "USERPROFILE": home,
        "CLAUDE_CONFIG_DIR": home / "claude",
        "CODEX_HOME": home / "codex",
    }.items():
        monkeypatch.setenv(name, str(path))
    monkeypatch.setenv("GIT_TERMINAL_PROMPT", "0")
    return home


@pytest.fixture
def release(engine):
    return engine.common.Release(f"v{VERSION}", VERSION, COMMIT, PACKAGE)


@pytest.fixture
def published(engine, release, monkeypatch):
    metadata = {
        "tag_name": release.tag,
        "published_at": "2026-12-15",
        "draft": False,
        "prerelease": False,
    }

    def github(*command):
        assert command[0] == "curl"
        assert command[-1] == f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
        return metadata

    monkeypatch.setattr(engine.common, "json_cmd", github)
    return metadata


@pytest.mark.parametrize(
    "invalid",
    [
        {"tag_name": "v0.9.1-rc.1"},
        {"tag_name": "main"},
        {"prerelease": True},
        {"draft": True},
        {"published_at": None},
    ],
)
def test_rejects_unpublished_or_unstable_tags_before_fetch(engine, published, monkeypatch, invalid):
    published.update(invalid)
    monkeypatch.setattr(engine.common, "run", Mock(side_effect=AssertionError("unexpected fetch")))
    with pytest.raises(ValueError):
        engine.common.latest_release()


def isolate_git(base, patch):
    for name in tuple(os.environ):
        if name.startswith("GIT_"):
            patch.delenv(name)
    patch.setenv("GIT_CONFIG_GLOBAL", str(base / "gitconfig"))
    patch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def git(cwd, *args):
    command = [
        "git",
        "-c",
        "user.name=Fixture",
        "-c",
        "user.email=f@example.invalid",
        *args,
    ]
    return subprocess.run(
        command, cwd=cwd, check=True, timeout=15, capture_output=True, encoding="utf-8"
    ).stdout.strip()


@pytest.mark.parametrize("mismatch", [False, True])
def test_annotated_release_uses_peeled_commit_and_both_manifests(
    engine, published, home, monkeypatch, mismatch
):
    repo = home / "local source"
    git(home, "init", "-q", repo)
    inventory = ".codex-plugin/package-files.json"
    members = [
        inventory,
        ".codex-plugin/plugin.json",
        ".claude-plugin/plugin.json",
        "skill",
    ]
    for name in members[1:3]:
        plugin = repo / name
        plugin.parent.mkdir()
        version = "0.9.1" if mismatch and name.startswith(".claude") else VERSION
        plugin.write_text(json.dumps({"name": "nicodeen", "version": version}), encoding="utf-8")
    (repo / inventory).write_text(json.dumps(members), encoding="utf-8")
    (repo / "skill").write_bytes(b"current")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "release")
    git(repo, "tag", "-am", "published", published["tag_name"])
    monkeypatch.setattr(engine.common, "REPO", repo.as_uri())

    if mismatch:
        with pytest.raises(ValueError, match="disagree"):
            engine.common.latest_release()
    else:
        stable = engine.common.latest_release()
        assert stable.commit == git(repo, "rev-parse", "HEAD")
        assert stable.hashes == {
            name: hashlib.sha256((repo / name).read_bytes()).digest() for name in members
        }


@pytest.fixture(scope="module")
def worktrees(tmp_path_factory):
    """One read-only family shared by the registry tests, including two abandoned locations."""
    base = tmp_path_factory.mktemp("trees").resolve()
    root = base / "primary project"
    tree = root / ".claude/worktrees/feature"
    peer = base / "side by side"
    reused = base / "reused"
    empty = root / "empty"
    other = root / "independent"
    with pytest.MonkeyPatch.context() as patch:
        isolate_git(base, patch)
        git(base, "init", "-q", root)
        git(root, "commit", "--allow-empty", "-qm", "initial")
        for checkout in (tree, peer, reused, empty):
            git(root, "worktree", "add", "-q", "--detach", checkout)
        reused.rename(base / "moved")
        empty.rename(base / "elsewhere")
        empty.mkdir()
        for checkout in (other, reused):
            git(base, "init", "-q", checkout)
    return SimpleNamespace(root=root, tree=tree, peer=peer, reused=reused, empty=empty, other=other)


class ClaudeHost:
    """The CLI can report success but leave a linked project registration stale."""

    def __init__(self, home, release, updater):
        self.release = release
        self.updater = updater
        self.config = home / "claude"
        self.registry = self.config / "plugins/installed_plugins.json"
        self.market = self.config / "plugins/marketplaces/zagrosi"
        self.cache = self.config / "plugins/cache/zagrosi/nicodeen"
        self.latest = self.cache / VERSION
        (self.market / ".git").mkdir(parents=True)
        self.latest.mkdir(parents=True)
        for folder in (self.market, self.latest):
            (folder / "skill").write_bytes(b"current")
        self.disabled = set()
        self.updates = []
        self.outcome = {"outcome": "ok", "newVersion": VERSION}
        self.apply_native = False

    def row(self, path=None, current=False, scope="project"):
        version = VERSION if current else "0.8.20"
        row = {
            "scope": scope,
            "version": version,
            "installPath": str(self.cache / version),
            "installedAt": "original",
            "lastUpdated": "new" if current else "old",
            "gitCommitSha": COMMIT if current else "a" * 40,
            "extra": str(path),
        }
        if path is not None:
            row["projectPath"] = str(path)
        return row

    def seed(self, *rows, version=2):
        data = {
            "version": version,
            "plugins": {PLUGIN: list(rows), "independent@other": [{"keep": True}]},
        }
        self.registry.write_text(json.dumps(data), encoding="utf-8")
        return data

    def read(self):
        return json.loads(self.registry.read_bytes())

    def cli(self, *args, cwd):
        if args == ("claude", "plugin", "marketplace", "list", "--json"):
            return [
                {
                    "name": "zagrosi",
                    "source": "github",
                    "repo": REPOSITORY,
                    "ref": self.release.tag,
                    "installLocation": str(self.market),
                }
            ]
        rows = self.read()["plugins"][PLUGIN]
        if args == ("claude", "plugin", "list", "--json"):
            # Claude omits the Git revision and reports enablement for the invoking directory.
            return [
                dict(
                    {k: v for k, v in row.items() if k != "gitCommitSha"},
                    id=PLUGIN,
                    enabled=cwd not in self.disabled,
                )
                for row in rows
            ]
        assert args[:5] == ("claude", "plugin", "update", PLUGIN, "--scope")
        scope = args[5]
        self.updates.append((scope, cwd))
        if self.apply_native:
            (row,) = (
                row
                for row in rows
                if row["scope"] == scope and row.get("projectPath", str(self.config)) == str(cwd)
            )
            row.update(
                version=VERSION,
                installPath=str(self.latest),
                gitCommitSha=COMMIT,
                lastUpdated="new",
            )
            self.seed(*rows)
        return self.outcome

    def update(self):
        return self.updater.update_claude(self.release)

    def expect_unchanged_failure(self):
        before = self.registry.read_bytes()
        with pytest.raises((RuntimeError, ValueError, FileNotFoundError)):
            self.update()
        assert self.registry.read_bytes() == before


@pytest.fixture
def claude(engine, home, release, monkeypatch):
    updater = engine.claude_updater
    host = ClaudeHost(home, release, updater)

    def checkout(*argv):
        if argv == ("git", "-C", str(host.market), "rev-parse", "HEAD"):
            return COMMIT
        assert argv[:2] == ("git", "-C")
        return engine.common.run(*argv)

    monkeypatch.setattr(updater, "json_cmd", host.cli)
    monkeypatch.setattr(updater, "run", checkout)
    return host


def test_only_enabled_available_claude_scopes_update_once(claude, home):
    active, disabled = home / "active", home / "disabled"
    active.mkdir()
    disabled.mkdir()
    claude.disabled.add(disabled)
    claude.apply_native = True
    # A newer copy that is not in use does not hold the others back.
    ignored = [
        row | {"version": "0.10.0"}
        for row in (claude.row(disabled), claude.row(home / "missing"), claude.row(scope="managed"))
    ]
    claude.seed(
        claude.row(scope="user"),
        claude.row(active),
        claude.row(active, scope="local"),
        *ignored,
    )
    for _ in range(2):
        assert claude.update().verified
    assert claude.updates == [
        ("user", claude.config),
        ("project", active),
        ("local", active),
    ]
    assert claude.read()["plugins"][PLUGIN][3:] == ignored
    settings = json.loads((claude.config / "settings.json").read_bytes())
    assert settings["extraKnownMarketplaces"]["zagrosi"] == {
        "source": {"source": "github", "repo": REPOSITORY, "ref": claude.release.tag},
        "autoUpdate": False,
    }


def test_newer_claude_copy_leaves_every_registration_and_the_marketplace_alone(claude, home):
    """All scopes share one marketplace, so a pin for the older copy could downgrade the newer one."""
    project = home / "project"
    project.mkdir()
    registered = claude.seed(claude.row(project), claude.row(scope="user") | {"version": "0.10.0"})
    result = claude.update()
    assert not result.verified and result.ahead == {"Claude user": "0.10.0"}
    assert result.messages == [
        "Claude user: nicodeen 0.10.0 is ahead of the latest release 0.9.0, left unchanged",
        f"Claude project ({project}): nicodeen 0.8.20 left unchanged, as every Claude copy shares one marketplace",
    ]
    assert not claude.updates and claude.read() == registered
    assert not (claude.config / "settings.json").exists()


def test_claude_copy_moves_once_a_release_is_newer(claude, release):
    claude.apply_native = True
    claude.seed(claude.row(scope="user"))
    claude.release = replace(release, tag="v0.8.19", version="0.8.19")
    assert claude.update().ahead == {"Claude user": "0.8.20"}
    assert not claude.updates
    claude.release = release
    result = claude.update()
    assert result.verified and not result.ahead
    assert claude.updates == [("user", claude.config)]


def test_newer_claude_copy_from_another_source_is_refused(claude, monkeypatch):
    def fork(*args, cwd):
        rows = claude.cli(*args, cwd=cwd)
        return [rows[0] | {"repo": "other/nicodeen"}] if args[2] == "marketplace" else rows

    monkeypatch.setattr(claude.updater, "json_cmd", fork)
    claude.seed(claude.row(scope="user") | {"version": "0.10.0"})
    with pytest.raises(RuntimeError, match="different source"):
        claude.update()


# nicodeen-req: REQ-001
def test_stale_before_parent_repaired_once_without_touching_disabled_peer(claude, worktrees):
    tree, root, peer = worktrees.tree, worktrees.root, worktrees.peer
    claude.disabled.add(peer)
    expected = claude.seed(claude.row(tree), claude.row(peer), claude.row(root, True))
    expected["plugins"][PLUGIN][0] = claude.row(tree, True)
    assert claude.update().verified
    assert claude.read() == expected
    before = claude.registry.read_bytes()
    assert claude.update().verified
    assert claude.registry.read_bytes() == before
    assert claude.updates == [("project", tree)]


def test_current_sibling_repairs_both_parent_and_nested_tree(claude, worktrees):
    tree, root, peer = worktrees.tree, worktrees.root, worktrees.peer
    expected = claude.seed(claude.row(peer, True), claude.row(tree), claude.row(root))
    expected["plugins"][PLUGIN][1:] = [claude.row(tree, True), claude.row(root, True)]
    assert claude.update().verified
    assert claude.read() == expected


@pytest.mark.parametrize("invalid", ["other", "empty"])
def test_unrelated_or_abandoned_checkout_prevents_partial_repair(claude, worktrees, invalid):
    path = getattr(worktrees, invalid)
    claude.seed(claude.row(worktrees.root, True), claude.row(worktrees.tree), claude.row(path))
    claude.expect_unchanged_failure()


def test_reused_worktree_location_cannot_supply_a_current_registration(claude, worktrees):
    claude.seed(claude.row(worktrees.tree), claude.row(worktrees.reused, True))
    claude.expect_unchanged_failure()


@pytest.mark.parametrize("outcome", [{"outcome": "error", "newVersion": VERSION}, {"outcome": "ok"}])
def test_repair_requires_successful_native_update_to_target(claude, worktrees, outcome):
    claude.outcome = outcome
    claude.seed(claude.row(worktrees.root, True), claude.row(worktrees.tree))
    claude.expect_unchanged_failure()


@pytest.mark.parametrize(
    "invalid",
    [
        "duplicate",
        "registry",
        "scope",
        "revision",
        "source_folder",
        "source_path",
        "target_folder",
        "target_path",
        "disabled",
        "corrupt",
    ],
)
def test_unverified_registrations_cannot_authorise_a_repair(claude, worktrees, home, invalid):
    source, target = claude.row(worktrees.root, True), claude.row(worktrees.tree)
    if invalid == "scope":
        source["scope"] = "local"
    elif invalid == "revision":
        source["gitCommitSha"] = "c" * 40
    elif invalid.endswith("_folder"):
        (source if invalid.startswith("source") else target)["readFromFolder"] = str(claude.latest)
    elif invalid.endswith("_path"):
        (home / "skill").write_bytes(b"current")
        (source if invalid.startswith("source") else target)["installPath"] = str(home)
    elif invalid == "disabled":
        claude.disabled.add(worktrees.root)
    elif invalid == "corrupt":
        (claude.latest / "skill").write_bytes(b"wrong")
    rows = [target, source, target] if invalid == "duplicate" else [target, source]
    claude.seed(*rows, version=3 if invalid == "registry" else 2)
    claude.expect_unchanged_failure()


def test_disabled_first_project_blocks_native_update(claude, worktrees):
    claude.disabled.add(worktrees.root)
    claude.seed(claude.row(worktrees.root), claude.row(worktrees.tree))
    claude.expect_unchanged_failure()
    assert not claude.updates


def test_abandoned_disabled_project_does_not_block_unrelated_update(claude, worktrees, home):
    abandoned = home / "abandoned"
    abandoned.mkdir()
    (abandoned / ".git").write_text("gitdir: ../removed/worktrees/old\n", encoding="utf-8")
    claude.disabled.add(abandoned)
    claude.apply_native = True
    disabled = claude.row(abandoned)
    claude.seed(disabled, claude.row(worktrees.tree))

    assert claude.update().verified
    assert claude.updates == [("project", worktrees.tree)]
    assert claude.read()["plugins"][PLUGIN] == [disabled, claude.row(worktrees.tree, True)]


def test_concurrent_claude_registration_change_preserved(claude, worktrees, monkeypatch):
    target, source = claude.row(worktrees.tree), claude.row(worktrees.root, True)
    claude.seed(target, source)
    write = claude.updater.update_json

    def race(path, mutate):
        if path == claude.registry:
            claude.seed(target | {"lastUpdated": "concurrent"}, source)
        write(path, mutate)

    monkeypatch.setattr(claude.updater, "update_json", race)
    with pytest.raises(RuntimeError, match="changed"):
        claude.update()
    assert claude.read()["plugins"][PLUGIN] == [
        target | {"lastUpdated": "concurrent"},
        source,
    ]


@pytest.fixture
def codex(engine, home, monkeypatch):
    updater = engine.codex_updater
    config = home / "codex/config.toml"
    config.parent.mkdir()
    config.write_text(
        f'[plugins."{PLUGIN}"]\nenabled = true\n[marketplaces.zagrosi]\n'
        f'source_type = "git"\nsource = "https://github.com/{REPOSITORY}.git"\n',
        encoding="utf-8",
    )
    cache = config.parent / "plugins/cache/zagrosi/nicodeen" / VERSION
    snapshot = config.parent / ".tmp/marketplaces/zagrosi"
    row = {
        "pluginId": PLUGIN,
        "enabled": True,
        "version": "0.8.20",
        "source": {"path": str(snapshot)},
    }
    for name in ("pin_ref", "json_cmd", "run"):
        monkeypatch.setattr(updater, name, Mock())
    return SimpleNamespace(updater=updater, config=config, row=row, cache=cache, snapshot=snapshot)


def test_codex_pins_then_rechecks_install_before_repairing_cache(codex, release):
    updater = codex.updater
    updated = codex.row | {"version": VERSION}

    def cli(*args):
        if args == ("codex", "plugin", "list", "--marketplace", "zagrosi", "--json"):
            return {"installed": [updated if codex.snapshot.exists() else codex.row]}
        if args[:4] == ("codex", "plugin", "marketplace", "upgrade"):
            updater.pin_ref.assert_called_once_with(COMMIT, codex.config)
            assert args[4:] == (
                "zagrosi",
                "--json",
                "-c",
                f'marketplaces.zagrosi.ref="{COMMIT}"',
            )
            (codex.snapshot / ".git").mkdir(parents=True)
            return {"selectedMarketplaces": ["zagrosi"]}
        assert args == ("codex", "plugin", "add", PLUGIN, "--json")
        codex.cache.mkdir(parents=True)
        (codex.cache / "skill").write_bytes(b"current")
        return {"version": VERSION, "installedPath": str(codex.cache)}

    updater.json_cmd.side_effect = cli
    updater.run.return_value = COMMIT
    assert updater.update_codex(release).verified
    updater.run.assert_called_once_with("git", "-C", str(codex.snapshot), "rev-parse", "HEAD")
    assert (codex.cache / "skill").read_bytes() == b"current"


@pytest.mark.parametrize("reason", ["disabled", "newer", "foreign"])
def test_codex_does_not_pin_or_mutate_unavailable_targets(codex, release, reason):
    updater = codex.updater
    if reason == "disabled":
        updater.json_cmd.return_value = {"installed": [codex.row | {"enabled": False}]}
        assert not updater.update_codex(release).verified
    elif reason == "newer":
        updater.json_cmd.return_value = {"installed": [codex.row | {"version": "0.10.0"}]}
        result = updater.update_codex(release)
        assert not result.verified and result.ahead == {"Codex": "0.10.0"}
        assert result.messages == [
            "Codex: nicodeen 0.10.0 is ahead of the latest release 0.9.0, left unchanged"
        ]
        updater.json_cmd.assert_called_once()
    else:
        config = codex.config.read_text(encoding="utf-8")
        codex.config.write_text(config.replace(REPOSITORY, "other/nicodeen"), encoding="utf-8")
        with pytest.raises(RuntimeError, match="official"):
            updater.update_codex(release)
        updater.json_cmd.assert_not_called()
    updater.pin_ref.assert_not_called()
    updater.run.assert_not_called()


@pytest.fixture
def schedule(engine, release, home, monkeypatch, capsys):
    if os.name != "posix":
        pytest.skip("LaunchAgent scheduler uses POSIX file locks")
    update = engine.update
    monkeypatch.setenv("PATH", str(home / "bin"))
    clock = Mock()
    monkeypatch.setattr(update, "datetime", clock)
    monkeypatch.setattr(update.shutil, "which", lambda name: name)
    monkeypatch.setattr(update, "latest_release", Mock(return_value=release))
    for host in ("update_codex", "update_claude"):
        result = engine.common.HostResult(True, [])
        monkeypatch.setattr(update, host, Mock(return_value=result))

    def check(day, hour=9, minute=0, *, expected=0):
        clock.now.return_value = datetime(2026, 12, day, hour, minute)
        status = update.main(scheduled=True)
        captured = capsys.readouterr()
        assert status == expected, captured
        return json.loads(captured.err if status else captured.out)["outcome"]

    state = home / ".local/share/nicodeen-stable-update/last-release.json"
    return SimpleNamespace(check=check, state=state, update=update)


# nicodeen-req: REQ-001
def test_login_catches_up_after_nine_once_per_local_day(schedule):
    assert schedule.check(15, 8, 59) == "before_schedule"
    schedule.update.latest_release.assert_not_called()
    assert schedule.check(15) == "checked"
    assert schedule.check(15, 15, 30) == "already_checked"
    assert schedule.check(16, 14) == "checked"
    assert schedule.update.latest_release.call_count == 2
    assert schedule.update.update_codex.call_count == schedule.update.update_claude.call_count == 2
    assert json.loads(schedule.state.read_bytes()) == {
        "plugin_id": PLUGIN,
        "version": VERSION,
        "commit": COMMIT,
        "last_success_date": "2026-12-16",
    }


def test_same_day_number_next_month_triggers_one_new_lookup(schedule, capsys):
    assert schedule.check(15) == "checked"
    update = schedule.update
    update.datetime.now.return_value = datetime(2027, 1, 15, 9)
    assert update.main(scheduled=True) == 0
    assert json.loads(capsys.readouterr().out)["outcome"] == "checked"
    assert update.latest_release.call_count == 2

    update.datetime.now.return_value = datetime(2027, 1, 15, 15)
    assert update.main(scheduled=True) == 0
    assert json.loads(capsys.readouterr().out)["outcome"] == "already_checked"
    assert update.latest_release.call_count == 2


def test_partial_failure_preserves_last_success_for_retry(schedule):
    assert schedule.check(15) == "checked"
    previous = schedule.state.read_bytes()
    schedule.update.update_codex.side_effect = RuntimeError("cache incomplete")
    assert schedule.check(16, expected=1) == "failed"
    assert schedule.state.read_bytes() == previous
    assert schedule.update.update_claude.call_count == 2
    schedule.update.update_codex.side_effect = None
    assert schedule.check(16) == "checked"
    assert schedule.check(16) == "already_checked"


def test_missing_and_disabled_hosts_do_not_stamp_success(engine, schedule, monkeypatch):
    monkeypatch.setattr(schedule.update.shutil, "which", lambda name: name if name == "claude" else None)
    schedule.update.update_claude.return_value = engine.common.HostResult(False, ["disabled"])
    assert schedule.check(15, expected=1) == "failed"
    assert not schedule.state.exists()
    schedule.update.update_claude.return_value = engine.common.HostResult(True, [])
    assert schedule.check(15) == "checked"
    schedule.update.update_codex.assert_not_called()


def test_no_cli_skips_network_and_does_not_stamp_success(schedule, monkeypatch):
    monkeypatch.setattr(schedule.update.shutil, "which", lambda name: None)
    assert schedule.check(15, expected=1) == "failed"
    schedule.update.latest_release.assert_not_called()
    assert not schedule.state.exists()


def test_manual_run_yields_to_active_check(schedule, capsys):
    import fcntl

    schedule.state.parent.mkdir(parents=True)
    with (schedule.state.parent / "run.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        assert schedule.update.main() == 0
    assert json.loads(capsys.readouterr().out)["outcome"] == "busy"
    schedule.update.latest_release.assert_not_called()
    schedule.update.update_codex.assert_not_called()
    schedule.update.update_claude.assert_not_called()
    assert not schedule.state.exists()


def newer(engine, label, version="0.9.1"):
    return engine.common.HostResult(False, [f"{label}: ahead"], {label: version})


def test_newer_copy_neither_fails_the_check_nor_stops_the_other_host(engine, schedule, release):
    schedule.update.update_codex.return_value = newer(engine, "Codex")
    assert schedule.check(15) == "checked"
    schedule.update.update_claude.assert_called_once_with(release)
    state = json.loads(schedule.state.read_bytes())
    assert (state["version"], state["commit"], state["ahead"]) == (VERSION, COMMIT, {"Codex": "0.9.1"})
    assert schedule.check(15, 15) == "already_checked"

    schedule.update.update_codex.return_value = engine.common.HostResult(True, [])
    assert schedule.check(16) == "checked"
    assert "ahead" not in json.loads(schedule.state.read_bytes())


def test_newer_copy_does_not_hide_a_failure_on_the_other_host(engine, schedule):
    schedule.update.update_codex.return_value = newer(engine, "Codex")
    schedule.update.update_claude.side_effect = RuntimeError("cache incomplete")
    assert schedule.check(15, expected=1) == "failed"
    assert not schedule.state.exists()


def test_daily_job_stays_quiet_while_every_copy_is_newer(engine, schedule, monkeypatch, capsys):
    update = schedule.update
    update.update_codex.return_value = newer(engine, "Codex")
    update.update_claude.return_value = newer(engine, "Claude user")
    update.datetime.now.return_value = datetime(2026, 12, 15, 9)
    failed = Mock(side_effect=AssertionError("The daily job retried or sent a notification"))
    monkeypatch.setattr(update, "time", SimpleNamespace(sleep=failed))
    monkeypatch.setattr(update, "subprocess", SimpleNamespace(run=failed))
    assert update.scheduled_run() == 0
    report = json.loads(capsys.readouterr().out)
    assert (report["outcome"], report["version"]) == ("checked", VERSION)
    assert report["messages"] == ["Codex: ahead", "Claude user: ahead"]
    assert json.loads(schedule.state.read_bytes())["ahead"] == {"Codex": "0.9.1", "Claude user": "0.9.1"}


def test_withdrawn_release_leaves_its_copies_ahead(engine, schedule, release):
    assert schedule.check(15) == "checked"
    schedule.update.latest_release.return_value = replace(release, tag="v0.8.20", version="0.8.20")
    schedule.update.update_codex.return_value = newer(engine, "Codex", VERSION)
    for day in (16, 17):
        assert schedule.check(day) == "checked"
    state = json.loads(schedule.state.read_bytes())
    assert (state["version"], state["ahead"]) == ("0.8.20", {"Codex": VERSION})

    # It can return, but not on another commit.
    schedule.update.latest_release.return_value = replace(release, commit="c" * 40)
    assert schedule.check(18, expected=1) == "failed"
    assert json.loads(schedule.state.read_bytes()) == state
    schedule.update.latest_release.return_value = release
    schedule.update.update_codex.return_value = engine.common.HostResult(True, [])
    assert schedule.check(18) == "checked"
    assert not {"ahead", "withdrawn"} & json.loads(schedule.state.read_bytes()).keys()


def test_previous_success_blocks_retag(schedule, release):
    assert schedule.check(15) == "checked"
    previous = schedule.state.read_bytes()
    schedule.update.latest_release.return_value = replace(release, commit="c" * 40)
    assert schedule.check(16, expected=1) == "failed"
    assert schedule.state.read_bytes() == previous
    schedule.update.update_codex.assert_called_once_with(release)
    schedule.update.update_claude.assert_called_once_with(release)


@pytest.mark.parametrize("retry_status", [0, 1])
def test_scheduled_runner_retries_once_before_notifying(engine, monkeypatch, retry_status):
    update = engine.update
    check = Mock(side_effect=[1, retry_status])
    sleep = Mock()
    notify = Mock()
    monkeypatch.setattr(update, "main", check)
    monkeypatch.setattr(update, "time", SimpleNamespace(sleep=sleep))
    monkeypatch.setattr(update, "sys", SimpleNamespace(platform="darwin", stderr=update.sys.stderr))
    monkeypatch.setattr(
        update,
        "subprocess",
        SimpleNamespace(run=notify, TimeoutExpired=subprocess.TimeoutExpired),
    )
    assert update.scheduled_run() == retry_status
    assert check.call_count == 2
    assert all(call.kwargs == {"scheduled": True} for call in check.call_args_list)
    sleep.assert_called_once_with(60)
    assert notify.call_count == retry_status


def test_separate_claude_plugin_root_ignores_default_registry(claude, worktrees, home, monkeypatch):
    root = home / "custom plugin root"
    (claude.config / "plugins").rename(root)
    monkeypatch.setenv("CLAUDE_CODE_PLUGIN_CACHE_DIR", str(root))
    default_registry = claude.registry
    default_registry.parent.mkdir()
    default_registry.write_bytes(b"unrelated profile")
    claude.registry = root / "installed_plugins.json"
    claude.market = root / "marketplaces/zagrosi"
    claude.cache = root / "cache/zagrosi/nicodeen"
    claude.latest = claude.cache / VERSION
    claude.seed(claude.row(worktrees.tree), claude.row(worktrees.root, True))
    assert claude.update().verified
    assert claude.read()["plugins"][PLUGIN][0] == claude.row(worktrees.tree, True)
    assert default_registry.read_bytes() == b"unrelated profile"


def test_failed_claude_marketplace_pin_restores_user_settings(claude, monkeypatch):
    claude.seed(claude.row(scope="user"))
    settings = claude.config / "settings.json"
    entry = {
        "source": {"source": "github", "repo": REPOSITORY, "ref": "v0.8.20"},
        "autoUpdate": True,
    }
    settings.write_text(json.dumps({"extraKnownMarketplaces": {"zagrosi": entry}}))

    def refuse(*args, cwd):
        if args[2:4] == ("marketplace", "list"):
            return [dict(claude.cli(*args, cwd=cwd)[0], ref="v0.8.20")]
        if args[2:4] == ("marketplace", "add"):
            snapshot = json.loads(settings.read_bytes())
            settings.write_text(json.dumps({**snapshot, "keep": "concurrent edit"}))
            raise RuntimeError("cannot change tag")
        return claude.cli(*args, cwd=cwd)

    monkeypatch.setattr(claude.updater, "json_cmd", refuse)
    with pytest.raises(RuntimeError, match="cannot change tag"):
        claude.update()
    assert json.loads(settings.read_bytes()) == {
        "extraKnownMarketplaces": {"zagrosi": entry},
        "keep": "concurrent edit",
    }


@pytest.mark.parametrize("old_runner", [True, False])
def test_migration_reminder_follows_the_first_verified_copy_once(engine, schedule, release, capsys, old_runner):
    update = schedule.update
    update.latest_release.return_value = replace(release, tag="v0.11.3", version="0.11.3")
    if old_runner:
        schedule.state.parent.mkdir(parents=True)
        schedule.state.write_text(json.dumps({"plugin_id": PLUGIN, "version": "0.11.3", "commit": COMMIT,
                                             "last_success_date": "2026-12-14"}))
    else:
        update.update_codex.return_value = newer(engine, "Codex", "0.12.0")
        update.update_claude.return_value = newer(engine, "Claude user", "0.12.0")
        assert schedule.check(14) == "checked"
        update.update_codex.return_value = engine.common.HostResult(True, [])
    for day in (15, 16):
        update.datetime.now.return_value = datetime(2026, 12, day, 9)
        assert update.main(scheduled=True) == 0
        messages = "\n".join(json.loads(capsys.readouterr().out)["messages"])
        for prefix in ("$", "/"):
            assert messages.count(prefix + "nicodeen:user-testing") == (1 if day == 15 else 0)
