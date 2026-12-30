"""The LaunchAgent must outlive the plugin cache and respect other jobs."""

import json
import plistlib
import subprocess
import sys
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import Mock
from zipfile import ZipFile

import pytest
from forge_test_helpers import home_env, load_zagrosi_module, run_cmd

LABEL = "com.zagrosi.nicodeen.stable-update"
DOMAIN = "gui/501"
SERVICE = f"{DOMAIN}/{LABEL}"
STATE = {
    "plugin_id": "nicodeen@zagrosi",
    "version": "0.9.0",
    "commit": "b" * 40,
    "last_success_date": "2026-12-16",
}
CHECKED = {
    "success": True,
    "outcome": "checked",
    "version": STATE["version"],
    "commit": STATE["commit"],
    "messages": [],
}


# nicodeen-req: REQ-001
def test_status_is_read_only(tmp_path):
    home = tmp_path / "empty home"
    home.mkdir()
    result = run_cmd("auto-update", "status", cwd=home, env=home_env(home))
    assert result["supported"] == (sys.platform == "darwin")
    assert not result["installed"]
    assert not list(home.iterdir())


class LaunchAgent:
    """Simulate the user's launchd domain, including a job loaded from another path."""

    def __init__(self, home, updates):
        self.home = home
        self.manage = updates._manage
        self.plist = home / "Library/LaunchAgents" / f"{LABEL}.plist"
        self.runner = home / ".local/share/nicodeen-stable-update/updater.pyz"
        self.state = self.runner.with_name("last-release.json")
        self.loaded = None
        self.changes = []
        self.fail_bootstrap = False
        self.check = Mock(return_value=CHECKED)

    def launchctl(self, *args):
        def result(status=0, stdout="", stderr=""):
            return subprocess.CompletedProcess(args, status, stdout, stderr)

        if args == ("print", SERVICE):
            if self.loaded is None:
                return result(113, stderr=f"Could not find service {LABEL}")
            return result(stdout=f"path = {self.loaded}\n")
        if args == ("bootout", SERVICE):
            assert self.loaded == self.plist
            self.changes.append("bootout")
            self.loaded = None
            return result()
        assert args[:2] == ("bootstrap", DOMAIN)
        assert Path(args[2]) == self.plist and self.plist.is_file()
        assert self.loaded is None
        self.changes.append("bootstrap")
        if self.fail_bootstrap:
            self.fail_bootstrap = False
            return result(5, stderr="Bootstrap failed")
        self.loaded = self.plist
        return result()


@pytest.fixture(scope="module")
def updates():
    return load_zagrosi_module().automatic_updates


@pytest.fixture
def agent(tmp_path, updates, monkeypatch):
    home = tmp_path.resolve() / "isolated home"
    home.mkdir()
    monkeypatch.chdir(home)
    for name, path in {
        "HOME": home,
        "USERPROFILE": home,
        "CODEX_HOME": home / "codex",
        "CLAUDE_CONFIG_DIR": home / "claude",
    }.items():
        monkeypatch.setenv(name, str(path))
    monkeypatch.setenv("CLAUDE_CODE_PLUGIN_CACHE_DIR", str(home / "plugin root"))
    agent = LaunchAgent(home, updates)
    if sys.platform == "win32":
        # Exercise the macOS job lifecycle where POSIX file locking is unavailable.
        monkeypatch.setattr(updates.Job, "exclusive", lambda self: nullcontext())
    monkeypatch.setattr(updates.shutil, "which", lambda name: str(home / "bin" / name))
    monkeypatch.setenv("PRIVATE_VALUE", "keep out of plist")
    monkeypatch.setattr(updates, "_supported", lambda: True)
    monkeypatch.setattr(updates, "_domain", lambda: DOMAIN)
    monkeypatch.setattr(updates, "_launchctl", agent.launchctl)
    monkeypatch.setattr(updates, "_check", agent.check)
    return agent


# nicodeen-req: REQ-001
def test_repeat_install_and_removal_preserve_state(agent):
    installed = agent.manage("install")
    assert installed["success"] and installed["installed"] and installed["loaded"]
    assert installed["result"] == CHECKED
    agent.check.assert_called_once_with(agent.runner.read_bytes())
    job = plistlib.loads(agent.plist.read_bytes())
    assert job["Label"] == LABEL
    assert job["RunAtLoad"] and job["StartCalendarInterval"] == {"Hour": 9, "Minute": 0}
    assert str(agent.runner) in job["ProgramArguments"] and "--scheduled" in job["ProgramArguments"]
    env = job["EnvironmentVariables"]
    assert "PRIVATE_VALUE" not in env
    assert env["HOME"] == str(agent.home)
    assert env["CODEX_HOME"] == str(agent.home / "codex")
    assert env["CLAUDE_CONFIG_DIR"] == str(agent.home / "claude")
    assert env["CLAUDE_CODE_PLUGIN_CACHE_DIR"] == str(agent.home / "plugin root")

    agent.state.write_text(json.dumps(STATE), encoding="utf-8")
    before = agent.runner.read_bytes(), agent.plist.read_bytes()
    assert agent.manage("install")["loaded"]
    assert agent.manage("status")["state"] == STATE
    assert (agent.runner.read_bytes(), agent.plist.read_bytes()) == before
    assert agent.changes == ["bootstrap"]

    for _ in range(2):
        result = agent.manage("uninstall")
        assert result["success"] and not result["installed"] and not result["loaded"]
        assert not agent.plist.exists() and not agent.runner.exists()
        assert json.loads(agent.state.read_bytes()) == STATE
    assert agent.changes == ["bootstrap", "bootout"]


def test_manual_check_needs_no_launch_agent(agent):
    result = agent.manage("check")
    assert result["result"] == CHECKED and not result["installed"]
    agent.check.assert_called_once()
    assert not agent.changes and not agent.runner.exists() and not agent.plist.exists()


def test_install_schedules_the_job_while_a_copy_is_ahead(agent, updates):
    message = "Codex: nicodeen 0.9.1 is ahead of the latest release 0.9.0, left unchanged"

    def check(bundle):
        agent.state.parent.mkdir(parents=True)
        agent.state.write_text(json.dumps(STATE | {"ahead": {"Codex": "0.9.1"}}), encoding="utf-8")
        return CHECKED | {"messages": [message]}

    agent.check.side_effect = check
    result = agent.manage("install")
    assert result["installed"] and result["loaded"]
    assert updates._pretty(result) == [
        message,
        "LaunchAgent loaded.",
        "Last successful check on 2026-12-16: release 0.9.0.",
        "Already newer, so left unchanged: Codex 0.9.1.",
    ]


def test_status_names_only_copies_still_ahead_of_the_last_release(agent, updates):
    agent.state.parent.mkdir(parents=True)

    def status(**saved):
        agent.state.write_text(json.dumps(STATE | saved), encoding="utf-8")
        report = agent.manage("status")
        return report["state"].get("ahead"), updates._pretty(report)[1:]

    assert status() == (None, ["Last verified 0.9.0 on 2026-12-16."])
    copies = {"Codex": "0.9.1", "Claude user": "0.10.0"}
    assert status(ahead=copies) == (
        copies,
        [
            "Last successful check on 2026-12-16: release 0.9.0.",
            "Already newer, so left unchanged: Codex 0.9.1, Claude user 0.10.0. Any other Claude Code copy was left unchanged too.",
        ],
    )
    # A runner installed before this state existed moves the hosts on and leaves the old entries behind.
    assert status(version="0.9.1", ahead=copies)[0] == {"Claude user": "0.10.0"}
    assert status(version="0.10.0", ahead=copies) == (None, ["Last verified 0.10.0 on 2026-12-16."])


def test_failed_check_does_not_enable_automatic_updates(agent):
    agent.check.side_effect = RuntimeError("cache mismatch")
    with pytest.raises(RuntimeError, match="cache mismatch"):
        agent.manage("install")
    assert not agent.changes and not agent.runner.exists() and not agent.plist.exists()


def test_unsupported_platform_reports_status_without_writes(agent, updates, monkeypatch):
    monkeypatch.setattr(updates, "_supported", lambda: False)
    assert not agent.manage("status")["supported"]
    for action in ("install", "check", "uninstall"):
        with pytest.raises(RuntimeError):
            agent.manage(action)
    agent.check.assert_not_called()
    assert not agent.changes and not list(agent.home.iterdir())


@pytest.mark.parametrize("conflict", ["plist", "runner", "damaged", "service"])
def test_unmanaged_jobs_and_files_are_never_replaced_or_removed(agent, conflict):
    agent.manage("install")
    if conflict == "plist":
        job = {
            "Label": LABEL,
            "ProgramArguments": ["/bin/sh", str(agent.home / "other.sh")],
        }
        agent.plist.write_bytes(plistlib.dumps(job))
    elif conflict == "damaged":
        agent.runner.write_bytes(b"not a zip file")
    elif conflict == "runner":
        with ZipFile(agent.runner, "w") as bundle:
            bundle.writestr("__main__.py", b"unrelated file")
    else:
        agent.loaded = agent.home / "another.plist"

    agent.check.reset_mock()
    before = agent.plist.read_bytes(), agent.runner.read_bytes(), agent.loaded
    for action in ("install", "uninstall"):
        with pytest.raises(RuntimeError):
            agent.manage(action)
        assert (
            agent.plist.read_bytes(),
            agent.runner.read_bytes(),
            agent.loaded,
        ) == before
    agent.check.assert_not_called()
    assert agent.changes == ["bootstrap"]


@pytest.mark.parametrize("name", ["plist", "runner"])
def test_managed_files_cannot_be_redirected_through_symlinks(agent, name):
    agent.manage("install")
    path = getattr(agent, name)
    outside = agent.home / "outside"
    original = path.read_bytes()
    path.rename(outside)
    try:
        path.symlink_to(outside)
    except OSError:
        pytest.skip("Symlinks are unavailable")
    for action in ("install", "uninstall"):
        with pytest.raises(RuntimeError):
            agent.manage(action)
        assert path.is_symlink() and outside.read_bytes() == original
    assert agent.changes == ["bootstrap"]


def test_failed_replacement_restores_previous_runner_and_loaded_job(agent, monkeypatch):
    agent.manage("install")
    with ZipFile(agent.runner, "a") as bundle:
        bundle.writestr("previous-version", b"old")
    previous = agent.runner.read_bytes(), agent.plist.read_bytes()
    monkeypatch.setenv("CODEX_HOME", str(agent.home / "new location"))
    agent.fail_bootstrap = True
    with pytest.raises(RuntimeError):
        agent.manage("install")
    assert (agent.runner.read_bytes(), agent.plist.read_bytes()) == previous
    assert agent.loaded == agent.plist
    assert agent.changes == ["bootstrap", "bootout", "bootstrap", "bootstrap"]


def test_legacy_shell_job_migrates_in_place_without_deleting_old_script(agent):
    script = agent.runner.with_name("run-scheduled.sh")
    script.parent.mkdir(parents=True)
    script.write_bytes(b"legacy")
    agent.state.write_text(json.dumps(STATE), encoding="utf-8")
    agent.plist.parent.mkdir(parents=True)
    legacy = {"Label": LABEL, "ProgramArguments": ["/bin/sh", str(script)]}
    agent.plist.write_bytes(plistlib.dumps(legacy))
    agent.loaded = agent.plist

    assert agent.manage("status")["installed"]
    result = agent.manage("install")
    assert result["loaded"] and result["state"] == STATE
    assert str(agent.runner) in plistlib.loads(agent.plist.read_bytes())["ProgramArguments"]
    assert agent.changes == ["bootout", "bootstrap"]
    assert script.read_bytes() == b"legacy"


@pytest.mark.parametrize("stage", ["bootout", "bootstrap"])
def test_cancelling_replacement_restores_previous_service(agent, updates, monkeypatch, stage):
    agent.manage("install")
    previous = agent.runner.read_bytes(), agent.plist.read_bytes()
    monkeypatch.setenv("CODEX_HOME", str(agent.home / "moved"))

    def interrupt_once(*args):
        response = agent.launchctl(*args)
        if args[0] == stage:
            monkeypatch.setattr(updates, "_launchctl", agent.launchctl)
            raise KeyboardInterrupt
        return response

    monkeypatch.setattr(updates, "_launchctl", interrupt_once)
    with pytest.raises(KeyboardInterrupt):
        agent.manage("install")
    assert (agent.runner.read_bytes(), agent.plist.read_bytes()) == previous
    assert agent.loaded == agent.plist


def test_missing_plist_does_not_hide_loaded_service(agent):
    agent.manage("install")
    agent.plist.unlink()
    with pytest.raises(RuntimeError, match="missing"):
        agent.manage("status")
    with pytest.raises(RuntimeError, match="missing"):
        agent.manage("uninstall")
    assert agent.loaded and agent.runner.is_file()


def test_ask_about_plugin_updates_offers_setup_without_running_it(tmp_path):
    before = list(tmp_path.iterdir())
    result = run_cmd(
        "help",
        "--target-dir",
        str(tmp_path),
        "--question",
        "Can I automatically update nicodeen in both apps?",
        env=home_env(tmp_path),
    )
    assert result["topic"] == "updates" and "auto-update install" in result["commands"]
    assert list(tmp_path.iterdir()) == before


def test_installed_runner_starts_in_isolation_without_host_or_checkout(agent, updates):
    agent.manage("install")
    environment = home_env(agent.home)
    environment["PATH"] = str(agent.home / "no-clients")
    command = updates._command(agent.runner)
    result = subprocess.run(
        command,
        env=environment,
        check=False,
        cwd=agent.home,
        capture_output=True,
        encoding="utf-8",
        timeout=15,
    )
    assert result.returncode == 1
    error = json.loads(result.stderr)
    assert error["outcome"] == "failed"
    reason = "requires macOS" if sys.platform == "win32" else "Neither the Codex nor the Claude Code CLI"
    assert reason in error["error"]
    assert not agent.state.exists()


def test_failed_bootstrap_keeps_the_completed_plugin_check(agent, updates, monkeypatch):
    from types import SimpleNamespace

    reminder = "Replace with $nicodeen:user-testing and /nicodeen:user-testing."
    checked = dict(CHECKED, version="0.11.3", messages=[reminder])
    agent.check.side_effect = [checked, dict(checked, messages=[])]
    agent.fail_bootstrap = True
    output = Mock()
    monkeypatch.setattr(updates, "print_json", output)

    updates.run(SimpleNamespace(action="install"))
    report, exit_code = output.call_args.args
    assert exit_code == 1 and "Bootstrap failed" in report["error"]
    assert report.get("result") == checked
    assert updates._pretty(report) == [report["error"], reminder]
    updates.run(SimpleNamespace(action="install"))
    retry, exit_code = output.call_args.args
    assert exit_code == 0 and retry["loaded"] and reminder not in updates._pretty(retry)
