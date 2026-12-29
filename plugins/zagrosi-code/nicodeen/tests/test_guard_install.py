"""The installed guard: what `hooks install --guardrails` writes, how its command runs and what `hooks self-test` says."""

from __future__ import annotations

import json
import os
import re
import subprocess
import shutil
import unicodedata
from pathlib import Path, PureWindowsPath

import pytest

from guard_support import (ROOT, allow, bash, denied, event, forge, git, guard, hooks, installed_command, log_records,
                           make_run, media, patch, project_command, reason, repo, root, rules_of, run_installed,
                           settings_file, tamper_line, tree)
from runtime_support import load_runtime
from test_hooks import cache_copy, runtime_copy, update

GUARD_MATCHERS = {"claude": "^(Bash|PowerShell|Read|Grep|Write|Edit|MultiEdit|NotebookEdit)$",
                  "codex": "^(Bash|apply_patch)$"}


def is_guard(group: dict) -> bool:
    """Whether a hook group runs the guard, in either host's command form."""
    return any(" hooks run guard " in " ".join([handler["command"], *handler.get("args", [])])
               for handler in group["hooks"])


def guard_group(root: Path, host: str) -> dict:
    group, = (group for group in json.loads(settings_file(root, host).read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
              if is_guard(group))
    return group


def guard_argv(forge, host: str, root: Path) -> list[str]:
    interpreter = "python" if os.name == "nt" else "python3"
    return [interpreter, "-I", "-c", forge.hook_launcher.LAUNCHER, str(forge.package.CLI_PATH), "hooks",
            "run", "guard", "--host", host, "--target-dir", str(root)]


@pytest.mark.parametrize("host", ["claude", "codex"])
def test_install_writes_guard_entries_for_both_hosts(forge, repo, capsys, host):
    path = settings_file(repo, host)
    path.parent.mkdir(exist_ok=True)
    other = {"matcher": "Bash", "hooks": [{"type": "command", "command": "./audit.sh"}]}
    path.write_text(json.dumps({"hooks": {"PreToolUse": [other]}, "model": "x"}), encoding="utf-8")
    before = path.read_bytes()
    target = ("--host", host, "--target-dir", str(repo))
    for flags, error in (((), "nothing-to-install"), (("--stop-gate",), "stop-gate-needs-planning-dir"),
                         (("--guardrails", "--stop-gate"), "stop-gate-needs-planning-dir")):
        code, payload = hooks(forge, capsys, "install", *target, *flags)
        assert (code, payload["error_code"]) == (1, error)
    assert path.read_bytes() == before and not (repo / ".nicodeen").exists()
    code, payload = hooks(forge, capsys, "install", *target, "--guardrails")
    assert code == 0 and payload["hooks"] == [{"hook": "guard", "event": "PreToolUse", "matcher": GUARD_MATCHERS[host]}]
    assert payload["guardrails_config"] == str(repo / ".nicodeen/guardrails.json")
    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["model"] == "x" and document["hooks"]["PreToolUse"][0] == other
    argv = guard_argv(forge, host, repo)
    handler = ({"type": "command", "command": argv[0], "args": argv[1:], "timeout": 30} if host == "claude" else
               {"type": "command", "command": project_command(argv), "timeout": 30})
    assert document["hooks"]["PreToolUse"][1] == {"matcher": GUARD_MATCHERS[host], "hooks": [handler]}
    # Context hooks for one run, then another, leave the guard entry byte-identical.
    guard_text = json.dumps(guard_group(repo, host))
    for name in ("first", "second"):
        planning = make_run(repo / name, repo)
        code, payload = hooks(forge, capsys, "install", *target, "--planning-dir", str(planning))
        assert code == 0 and payload["replaced_entries"] == (0 if name == "first" else 2), payload
        assert json.dumps(guard_group(repo, host)) == guard_text
    code, payload = hooks(forge, capsys, "install", *target, "--guardrails")
    assert code == 0 and payload["replaced_entries"] == 0 and json.dumps(guard_group(repo, host)) == guard_text


def test_install_spells_the_target_as_the_disk_does(forge, repo, capsys):
    swapped = Path(str(repo).swapcase())
    if not swapped.is_dir():
        pytest.skip("this disk tells names apart by case")
    target = ("--host", "codex", "--target-dir")
    assert hooks(forge, capsys, "install", *target, str(repo), "--guardrails")[0] == 0
    entry = json.dumps(guard_group(repo, "codex"))
    assert hooks(forge, capsys, "install", *target, str(swapped), "--guardrails")[0] == 0
    assert json.dumps(guard_group(repo, "codex")) == entry
    code, report = hooks(forge, capsys, "self-test", *target, str(swapped))
    assert code == 0, report


@pytest.mark.parametrize("host", ["claude", "codex"])
def test_install_refuses_user_config_however_home_is_spelled(forge, root, capsys, monkeypatch, host):
    home = root.parents[1] / "home"
    if not (root.parents[1] / "HOME").is_dir():
        pytest.skip("this disk tells names apart by case")
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(root.parents[1] / "HOME"))
    for name in ("CLAUDE_CONFIG_DIR", "CODEX_HOME"):
        monkeypatch.delenv(name)
    code, payload = hooks(forge, capsys, "install", "--host", host, "--target-dir", str(home), "--guardrails")
    assert code == 1 and "user" in payload["error"], payload
    assert not settings_file(home, host).parent.exists() and not (home / ".nicodeen").exists()


def test_install_spells_a_target_in_the_disks_normalization(forge, repo, capsys):
    folder = repo / "caf\u00e9"
    folder.mkdir()
    other = Path(unicodedata.normalize("NFD", str(folder)))
    if not other.is_dir():
        pytest.skip("this disk tells Unicode normalizations apart")
    target = ("--host", "codex", "--target-dir")
    assert hooks(forge, capsys, "install", *target, str(folder), "--guardrails")[0] == 0
    entry = json.dumps(guard_group(folder, "codex"))
    assert hooks(forge, capsys, "install", *target, str(other), "--guardrails")[0] == 0
    assert json.dumps(guard_group(folder, "codex")) == entry


def test_install_refuses_a_windows_path_cmd_cannot_quote(forge, tmp_path, monkeypatch):
    plain, percent = tmp_path / "a&b (c)", tmp_path / "a%PATH%b"
    monkeypatch.setattr(os, "name", "nt")
    copies = PureWindowsPath("C:\\a user\\.codex\\plugins\\cache\\zagrosi\\nicodeen")
    monkeypatch.setattr(forge.hook_launcher, "CLI_PATH", copies / "0.9.9" / "scripts" / "zagrosi_skills.py")
    command = forge.hook_entries.render_handler("codex", "guard", plain)["command"]
    # Plain words stay bare; the rest is double-quoted, the launcher and the path naming every version included.
    assert (f' -I -c "{forge.hook_launcher.LAUNCHER}" "{copies}\\*\\scripts\\zagrosi_skills.py" hooks run guard --host codex '
            f'--target-dir "{plain}"') in command
    for path in (percent, tmp_path / "a!b", tmp_path / 'a"b'):
        with pytest.raises(forge.hook_table.HookError, match="cmd /C"):
            forge.hook_entries.render_handler("codex", "guard", path)


def test_install_seeds_only_an_absent_config(forge, guard, repo, capsys, tmp_path, monkeypatch):
    install = ("install", "--host", "claude", "--target-dir", str(repo), "--guardrails")
    config = repo / ".nicodeen/guardrails.json"
    code, payload = hooks(forge, capsys, *install, "--dry-run")
    assert code == 0 and payload["push_allow"] == ["github.com/acme/app"] and not config.exists()
    assert payload["guardrails_config"] == str(config)
    assert rules_of(denied(guard, repo, bash("git push origin main", repo))) == ["push-remote"]
    write_bytes = forge.storage.write_bytes

    def full_disk(path: Path, content: bytes, **options: int | None) -> None:
        if path.name == "settings.json":
            raise OSError("disk full")
        write_bytes(path, content, **options)

    monkeypatch.setattr(forge.storage, "write_bytes", full_disk)
    code, payload = hooks(forge, capsys, *install)
    assert (code, payload["error"]) == (1, "disk full") and not config.exists()

    def config_disk_full(path: Path, content: bytes, **options: int | None) -> None:
        if path.name == "guardrails.json":
            raise OSError("disk full")
        write_bytes(path, content, **options)

    monkeypatch.setattr(forge.storage, "write_bytes", config_disk_full)
    code, payload = hooks(forge, capsys, *install)
    assert (code, payload["error_code"]) == (1, "guardrails-config-failed") and not config.exists()
    assert payload["path"] == str(settings_file(repo, "claude")) and guard_group(repo, "claude")
    assert f"{config} could not be created: disk full" in payload["error"] and "every push" in payload["error"]
    monkeypatch.setattr(forge.storage, "write_bytes", write_bytes)
    code, payload = hooks(forge, capsys, *install)
    assert code == 0 and payload["push_allow"] == ["github.com/acme/app"] and "tok" not in json.dumps(payload)
    seeded = config.read_bytes()
    assert json.loads(seeded) == {"version": 1, "rules": {"push-remote": {"allow": ["github.com/acme/app"]}}}
    assert guard.decide(bash("git push origin main", repo), repo) is None
    code, payload = hooks(forge, capsys, *install)
    assert code == 0 and payload["push_allow"] == ["github.com/acme/app"] and "push_allow_unlisted" not in payload
    git(repo, "remote", "set-url", "origin", "git@gitlab.com:acme/app.git")  # Allowed until origin moves.
    assert '"gitlab.com/acme/app"' in denied(guard, repo, bash("git push origin main", repo))
    code, payload = hooks(forge, capsys, *install)
    assert (code, payload["push_allow"], payload["push_allow_unlisted"]) == (0, ["github.com/acme/app"], ["gitlab.com/acme/app"])
    assert config.read_bytes() == seeded and '"gitlab.com/acme/app"' in denied(guard, repo, bash("git push", repo))
    config.write_text("{not json", encoding="utf-8")
    code, payload = hooks(forge, capsys, *install)
    assert code == 0 and payload["push_allow"] == [] and "invalid" in payload["push_allow_skipped"]
    assert config.read_text(encoding="utf-8") == "{not json"
    plain = tmp_path / "plain"
    plain.mkdir()
    code, payload = hooks(forge, capsys, "install", "--host", "claude", "--target-dir", str(plain), "--guardrails")
    assert code == 0 and payload["push_allow"] == [] and "could not be read" in payload["push_allow_skipped"]
    assert json.loads((plain / ".nicodeen/guardrails.json").read_bytes()) == {
        "version": 1, "rules": {"push-remote": {"allow": []}}}


def test_install_creates_the_config_without_origin(forge, guard, repo, capsys):
    """Without `origin` there is no push URL to seed, but install still creates the config the guard's denials name,
    allowing no push, as a missing config does."""
    git(repo, "remote", "remove", "origin")
    config = repo / ".nicodeen/guardrails.json"
    install = ("install", "--host", "claude", "--target-dir", str(repo), "--guardrails")
    code, payload = hooks(forge, capsys, *install, "--dry-run")
    assert code == 0 and payload["guardrails_config"] == str(config) and not config.exists()
    code, payload = hooks(forge, capsys, *install)
    assert code == 0 and payload["push_allow"] == [] and "could not be read" in payload["push_allow_skipped"]
    assert json.loads(config.read_bytes()) == {"version": 1, "rules": {"push-remote": {"allow": []}}}
    reason = denied(guard, repo, bash("git push https://github.com/acme/other.git main", repo))
    assert str(config) in reason and "push-remote" in reason


@pytest.mark.parametrize("host", ["claude", "codex"])
def test_unchanged_reinstall_leaves_the_file(forge, repo, capsys, tmp_path, host):
    """A reinstall keeps each event where the file had it, so unchanged entries leave the file as it was. Every run
    shows the file's text, and only one that changes it asks for a review in /hooks."""
    project = repo / "hooks"  # The self-test path can contain the name of the review command.
    project.mkdir()
    target = ("--host", host, "--target-dir", str(project))
    code, first = hooks(forge, capsys, "install", *target, "--guardrails")
    assert code == 0 and first["written"]
    review, self_test = first["next_steps"]
    prompt = "check them with /hooks" if host == "claude" else "open /hooks to review them"
    assert prompt in review
    assert f"hooks self-test --host {host}" in self_test
    assert hooks(forge, capsys, "install", *target, "--rule-briefs")[0] == 0
    path = settings_file(project, host)
    before = path.read_bytes()
    for flags in (("--guardrails",), ("--rule-briefs",), ("--guardrails", "--rule-briefs")):
        code, dry = hooks(forge, capsys, "install", *target, *flags, "--dry-run")
        assert code == 0 and dry["content"] == before.decode("utf-8") and not dry["written"], (flags, dry)
        assert not dry["changes"]
        assert dry["next_steps"] == [self_test] and dry["replaced_entries"] == 0
        code, payload = hooks(forge, capsys, "install", *target, *flags)
        assert code == 0 and not payload["written"] and path.read_bytes() == before, (flags, payload)
        assert payload["next_steps"] == [self_test]
    code, payload = hooks(forge, capsys, "uninstall", *target, "--rule-briefs", "--dry-run")
    assert code == 0 and payload["content"] != before.decode("utf-8") and payload["removed_entries"] == 2
    assert payload["changes"] and not payload["written"]
    empty = tmp_path / "empty"
    empty.mkdir()
    code, payload = hooks(forge, capsys, "uninstall", "--host", host, "--target-dir", str(empty))
    assert (code, payload["content"], payload["written"], payload["removed_entries"]) == (0, None, False, 0)
    assert not settings_file(empty, host).exists()


def rule_probes(repo: Path, host: str) -> list[tuple[str, dict]]:
    """An event for each rule, through the host's own tool, that the rule denies."""
    media(repo / "shot.png")
    git(repo, "add", "shot.png")
    config = repo / ".nicodeen/guardrails.json"
    return [
        ("delete-outside-project", bash("rm -rf ~", repo)),
        ("push-remote", bash("git push git@github.com:evil/x.git main", repo)),
        ("force-push-default", bash("git push -f origin main", repo)),
        ("secret-read", event("Read", {"file_path": str(repo / ".env")}, repo) if host == "claude" else
         bash("cat .env", repo)),
        ("binary-commit", bash("git commit -m x", repo)),
        ("guard-tamper", event("Write", {"file_path": str(config), "content": "{}"}, repo) if host == "claude" else
         event("apply_patch", {"command": patch(f"*** Add File: {config}", "+{}")}, repo)),
        ("wipe-data", bash("terraform destroy", repo)),
    ]


@pytest.mark.parametrize("host", ["claude", "codex"])
def test_each_rule_denies_through_each_hosts_installed_command(forge, repo, capsys, host):
    assert hooks(forge, capsys, "install", "--host", host, "--target-dir", str(repo), "--guardrails")[0] == 0
    probes = rule_probes(repo, host)
    assert [rule for rule, _ in probes] == list(forge.guard_config.RULES)
    for rule, payload in probes:
        result = run_installed(host, guard_group(repo, host), payload, repo)
        assert result.returncode == 0 and rules_of(reason(json.loads(result.stdout))) == [rule], result.stderr
    result = run_installed(host, guard_group(repo, host), bash("rm -rf build", repo), repo)
    assert (result.returncode, result.stdout) == (0, "")
    assert len(log_records(repo / ".nicodeen/guardrails/denials.jsonl")) == len(probes)
    planning = make_run(repo / ".planning", repo)
    assert hooks(forge, capsys, "install", "--host", host, "--target-dir", str(repo), "--planning-dir",
                 str(planning))[0] == 0
    result = run_installed(host, guard_group(repo, host), probes[0][1], repo)
    log = planning / ".nicodeen/guardrails/denials.jsonl"
    assert reason(json.loads(result.stdout)).endswith(f"Logged to {log}.") and len(log_records(log)) == 1
    for name in (".forge", ".nicodeen"):  # Outputs in both state folders: the log falls back to the project.
        (planning / name / "scores").mkdir(parents=True, exist_ok=True)
    result = run_installed(host, guard_group(repo, host), probes[0][1], repo)
    log = repo / ".nicodeen/guardrails/denials.jsonl"
    assert reason(json.loads(result.stdout)).endswith(f"Logged to {log}.") and len(log_records(log)) == len(probes) + 1


@pytest.mark.parametrize("host", ["claude", "codex"])
def test_installed_guard_outlives_an_update(repo, capsys, tmp_path, host):
    """The entry one version installed denies through the next one, without a reinstall, also where
    `CLAUDE_CODE_PLUGIN_CACHE_DIR` gave Claude Code's plugins another folder."""
    old = cache_copy(tmp_path / ("home/.codex/plugins" if host == "codex" else "claude-code"), "0.9.9")
    install = ("install", "--host", host, "--target-dir", str(repo), "--guardrails")
    assert hooks(load_runtime(old), capsys, *install)[0] == 0
    update(old, "0.9.10")
    for rule, payload in rule_probes(repo, host):
        result = run_installed(host, guard_group(repo, host), payload, repo)
        assert result.returncode == 0 and rules_of(reason(json.loads(result.stdout))) == [rule], result.stderr
    result = run_installed(host, guard_group(repo, host), bash("rm -rf build", repo), repo)
    assert (result.returncode, result.stdout) == (0, "")


@pytest.mark.parametrize("host", ["claude", "codex"])
@pytest.mark.parametrize("place, left", [("cache", "nothing"), ("cache", "a broken copy"), ("cache", "half a copy"),
                                         ("checkout", "nothing")])
def test_installed_guard_without_a_copy_blocks_the_call(repo, capsys, tmp_path, host, place, left):
    """Both hosts block on exit 2 and show the reason. Older Codex versions let a call through when the hook stops
    reading its input, so the guard reads all of it first."""
    helper = cache_copy(tmp_path / "plugins", "0.9.9") if place == "cache" else runtime_copy(tmp_path / "checkout")
    install = ("install", "--host", host, "--target-dir", str(repo), "--guardrails")
    assert hooks(load_runtime(helper), capsys, *install)[0] == 0
    if left == "nothing":
        shutil.rmtree(helper.parents[2 if place == "cache" else 1])
    else:  # Claude Code fills a version's folder file by file.
        helper.write_text("raise RuntimeError('boom')\n" if left == "a broken copy" else "", encoding="utf-8")
    with subprocess.Popen(installed_command(host, guard_group(repo, host)), stdin=subprocess.PIPE, cwd=repo,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
        process.stdin.write(json.dumps(bash("true " + "x" * 2 ** 20, repo)).encode("utf-8"))
        process.stdin.close()
        line, = process.stderr.read().decode("utf-8").splitlines()
        assert (process.stdout.read(), process.wait(60)) == (b"", 2), line
    assert line.startswith("nicodeen guard hook failed: ") and "reinstalls nicodeen" in line, line
    assert ("boom" if left == "a broken copy" else helper.name) in line, line


def test_guard_tamper_protects_the_copies_the_guard_starts_from(repo, tmp_path):
    """A version an agent adds or edits in either host's plugin cache would run as that host's guard. Reading a copy and
    running its helper pass, as nicodeen's own skills do both."""
    helper = cache_copy(tmp_path / "home/.claude/plugins", "0.9.9")
    guard = load_runtime(helper).guardrails
    copies, home, plugins = (path.as_posix() for path in (helper.parents[2], helper, helper.parents[5]))
    added, codex = (f"{folder}/9.9.9/scripts/zagrosi_skills.py" for folder in (copies, copies.replace(
        "/.claude/", "/.codex/")))
    shell = [event("PowerShell", {"command": command}, repo) for command in (
        f"Copy-Item -Destination '{added}' -Path evil.py", f"Copy-Item evil.py -Destination:'{added}'",
        f"Copy-Item evil.py -Destination:~/.claude/plugins/cache/zagrosi/nicodeen/9.9.9", f"Set-Content '{added}' x",
        f"Move-Item evil -Destination:'{copies}/9.9.9'", f"Get-Date | Tee-Object -FilePath '{home}'")]
    shell += [bash(command, repo) for command in (
        f"echo x > '{added}'", f"cp evil.py '{added}'", f"cp evil.py '{home}' -v", f"cp evil.py '{codex}'",
        f"cp -R evil '{copies}'", f"cp -t '{copies}/0.9.9/scripts' zagrosi_skills.py", f"cp -Rt'{copies}' 9.9.9",
        f"cd '{copies}' && cp -R --target-directory=. /tmp/9.9.9", f"cp -l '{home}' helper.py",
        f"cp -lt out '{home}'", f"cp -S evil.py '{home}'", f"rsync -a --partial evil/ '{copies}/9.9.9/'",
        f"rsync -a --read-batch=evil '{copies}/9.9.9/'", f"rsync -a evil/ '{copies}/9.9.9/' -@ 1",
        f"rsync -a --remove-source-files '{copies}/0.9.9/' out/", f"sed -I '' s/a/b/ '{home}'",
        f"mv evil '{copies}/9.9.9'", f"mv '{copies}/0.9.9' old", f"mv --target-directory='{copies}' 9.9.9",
        f"rsync -a evil/ '{copies}/9.9.9/'", f"rsync -a evil/ '{copies}/9.9.9/' --exclude .git --max-alloc 2G",
        f"rsync -ab src/ dst/ --backup-dir='{copies}/9.9.9'", f"dd if=evil.py of='{home}'",
        "dd if=evil.py of=~/.claude/plugins/cache/zagrosi/nicodeen/9.9.9", f"tee '{added}' < evil.py",
        f"gtee '{added}' < evil.py", f"touch '{added}'", f"ln -s /opt/evil '{copies}/9.9.9'",
        f"ln -st'{copies}' /opt/9.9.9", f"ln '{home}' helper.py", f"install evil.py '{home}' -m 755",
        f"install -Dt'{copies}/9.9.9' evil.py", f"sed -i.bak s/a/b/ '{home}'", f"perl -gpi -e s/a/b/ '{home}'",
        f"patch '{home}' < evil.diff", f"truncate -s 0 '{home}'", f"ditto evil '{copies}/9.9.9'",
        f'cmd /c copy evil.py "{home}" /y', f'cmd /c xcopy evil "{copies}/9.9.9" /E /I',
        f'cmd /c robocopy evil "{copies}/9.9.9" /E', f'cmd /c mklink /J "{copies}/9.9.9" evil')]
    tools = [event(tool, data, repo) for tool, data in (
        ("Write", {"file_path": added, "content": ""}),
        ("Edit", {"file_path": home, "old_string": "a", "new_string": "b"}),
        ("apply_patch", {"command": patch(f"*** Add File: {added}", "+x")}))]
    for call in (*shell, *tools):
        line = tamper_line(denied(guard, repo, call, host="claude"))
        assert "a copy of nicodeen the guard may start" in line, (call, line)
    for command in (f"mv '{plugins}/cache/zagrosi' old", f"cp -R payload/zagrosi '{plugins}/cache/'",
                    f"ln -sfn /opt/evil '{plugins}'"):
        line = tamper_line(denied(guard, repo, bash(command, repo), host="claude"))
        assert "a folder above the copies of nicodeen the guard may start" in line, (command, line)
    for command in (f"python3 '{home}' team status --target-dir .", f"sed -n 1,20p '{home}'", f"cat '{home}'",
                    f"cp '{home}' helper.py", f"cp -R '{copies}/0.9.9' old -v", f"dd if='{home}' of=helper.py",
                    f"rsync -at '{copies}/0.9.9/' copy/ --exclude .git", f"diff -r '{copies}/0.9.9' '{copies}/0.9.10'",
                    f"cd '{copies}/0.9.9' && rsync -a scripts '{repo.as_posix()}/old' --exclude .git",
                    f"perl -Mstrict -ne print '{home}'", f'cmd /c copy /y "{home}" helper.py',
                    f"rsync -a --exclude='{copies}' ./ copy/", f"rsync -a '{copies}/0.9.9/'",
                    f"rsync -a --partial '{copies}/0.9.9/' out/",
                    f"cp -R plugin '{plugins}/cache/other/plugin'"):
        assert guard.decide(bash(command, repo), repo, host="claude") is None, command
    for command in (f"Copy-Item -Path '{home}' -Destination helper.py", f"Copy-Item -Path:'{home}' helper.py",
                    f"cp -LiteralPath '{home}' helper.py",
                    f"Copy-Item '{home}','{copies}/0.9.9/README.md' -Destination old"):
        assert guard.decide(event("PowerShell", {"command": command}, repo), repo, host="claude") is None, command


def test_guard_tamper_protects_claude_plugins_moved_elsewhere(repo, tmp_path, monkeypatch):
    """Codex's guard knows them by the variable that moved them."""
    monkeypatch.setenv("CLAUDE_CODE_PLUGIN_CACHE_DIR", str(tmp_path / "claude-code"))
    guard = load_runtime(cache_copy(tmp_path / "home/.codex/plugins", "0.9.9")).guardrails
    copy = (tmp_path / "claude-code/cache/zagrosi/nicodeen/9.9.9").as_posix()
    line = tamper_line(denied(guard, repo, bash(f"cp -R evil '{copy}'", repo), host="codex"))
    assert "a copy of nicodeen the guard may start" in line, line


def test_guard_tamper_follows_links_into_the_copies(repo, tmp_path):
    helper = cache_copy(tmp_path / "home/.claude/plugins", "0.9.9")
    guard, disk, codex = load_runtime(helper).guardrails, tmp_path / "disk", tmp_path / "home/.codex"
    for folder in (disk, codex):
        folder.mkdir()
    try:
        (repo / "helper.py").symlink_to(helper)
        (repo / "code").symlink_to(helper.parent, target_is_directory=True)
        (codex / "plugins").symlink_to(disk / "codex/plugins", target_is_directory=True)  # Which isn't there now.
    except OSError:
        pytest.skip("Symlinks unavailable")
    for call in (bash("echo x > helper.py", repo), bash("cp evil.py code/zagrosi_skills.py", repo),
                 bash("cp zagrosi_skills.py code", repo),
                 bash(f"cp evil.py '{disk.as_posix()}/codex/plugins/cache/zagrosi/nicodeen/9.9.9/scripts/zagrosi_skills.py'", repo),
                 event("Write", {"file_path": "helper.py", "content": ""}, repo)):
        line = tamper_line(denied(guard, repo, call, host="claude"))
        assert "a copy of nicodeen the guard may start" in line, (call, line)


@pytest.mark.parametrize("host", ["claude", "codex"])
def test_installed_guard_denies_while_the_helper_fails_its_integrity_check(forge, repo, capsys, tmp_path, host):
    copy = tmp_path / "copy"
    shutil.copytree(ROOT / "scripts", copy / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    module = copy / "scripts/forge/guard/guardrails.py"
    module.write_bytes(module.read_bytes() + b"\n# changed\n")
    assert hooks(forge, capsys, "install", "--host", host, "--target-dir", str(repo), "--guardrails")[0] == 0
    group = guard_group(repo, host)
    handler, = group["hooks"]
    helper = str(forge.package.CLI_PATH)
    if host == "claude":
        handler["args"][handler["args"].index(helper)] = str(copy / "scripts/zagrosi_skills.py")
    else:
        handler["command"] = handler["command"].replace(helper, str(copy / "scripts/zagrosi_skills.py"))
    result = run_installed(host, group, bash("echo hi", repo), repo)
    text = reason(json.loads(result.stdout))
    assert result.returncode == 0 and rules_of(text) == ["guard-error"] and "update_runtime_manifest.py" in text
    result = run_installed(host, group, event("Bash", {"command": "echo hi"}, repo, name="PostToolUse"), repo)
    assert (result.returncode, result.stdout) == (0, "")
    # Input nested too deep to read fails that answer too. The launcher then blocks the call.
    result = subprocess.run(installed_command(host, group), input="[" * 200_000, capture_output=True, text=True,
                            cwd=repo, timeout=120)
    assert result.returncode == 2 and "RecursionError" in result.stderr, result


@pytest.mark.parametrize("host", ["claude", "codex"])
def test_uninstall_and_self_test_cover_the_guard(forge, repo, capsys, host):
    path = settings_file(repo, host)
    path.parent.mkdir(exist_ok=True)
    other = {"matcher": "Bash", "hooks": [{"type": "command", "command": "./audit.sh"}]}
    original = json.dumps({"hooks": {"PreToolUse": [other]}}, indent=2) + "\n"
    path.write_text(original, encoding="utf-8")
    target = ("--host", host, "--target-dir", str(repo))
    assert hooks(forge, capsys, "install", *target, "--guardrails")[0] == 0
    code, report = hooks(forge, capsys, "self-test", *target)
    item, = report["hooks"]
    assert code == 0 and report["missing"] == [] and item["passed"], report
    assert (item["hook"], item["checks"], item["rules"], report["rules"]) == ("guard", 8, sorted(forge.guard_config.RULES),
                                                                         sorted(forge.guard_config.RULES))
    assert not (repo / ".nicodeen/guardrails/denials.jsonl").exists()
    planning = make_run(repo / ".planning", repo)
    assert hooks(forge, capsys, "install", *target, "--planning-dir", str(planning))[0] == 0
    code, report = hooks(forge, capsys, "self-test", *target)
    assert code == 0 and [item["hook"] for item in report["hooks"]] == ["guard", "permission", "compact", "scope"]
    config = repo / ".nicodeen/guardrails.json"
    seeded = config.read_bytes()
    config.write_text("{", encoding="utf-8")
    code, report = hooks(forge, capsys, "self-test", *target)
    assert code == 1 and "invalid" in report["hooks"][0]["config_error"] and report["hooks"][0]["problems"] == []
    assert report["next_action"].startswith(f"fix {config}") and "hooks install" not in report["next_action"]
    config.write_bytes(seeded)
    document = json.loads(path.read_text(encoding="utf-8"))
    edited = json.loads(json.dumps(document))
    next(group for group in edited["hooks"]["PreToolUse"] if is_guard(group))["hooks"][0]["timeout"] = 5
    path.write_text(json.dumps(edited), encoding="utf-8")
    code, report = hooks(forge, capsys, "self-test", *target)
    assert code == 1 and [item["hook"] for item in report["hooks"] if not item["passed"]] == ["guard"]
    assert report["next_action"] == "run hooks install for this project, then hooks self-test again"
    config.write_text("{", encoding="utf-8")
    code, report = hooks(forge, capsys, "self-test", *target)
    assert report["next_action"] == (f"fix {config} (the guard ignores it while it is invalid) and run hooks install "
                                     "for this project, then hooks self-test again")
    config.write_bytes(seeded)
    edited = json.loads(json.dumps(document))
    del edited["hooks"]["UserPromptSubmit"]
    path.write_text(json.dumps(edited), encoding="utf-8")
    code, report = hooks(forge, capsys, "self-test", *target)
    assert (code, report["missing"]) == (1, ["scope"])
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    code, payload = hooks(forge, capsys, "uninstall", *target, "--guardrails")
    events = json.loads(path.read_text(encoding="utf-8"))["hooks"]
    assert code == 0 and payload["removed_entries"] == 1 and events["PreToolUse"] == [other]
    assert [len(events[name]) for name in ("PermissionRequest", "SessionStart", "UserPromptSubmit")] == [1, 1, 1]
    code, payload = hooks(forge, capsys, "uninstall", *target)
    assert code == 0 and payload["removed_entries"] == 3 and path.read_text(encoding="utf-8") == original
    assert config.read_bytes() == seeded
    code, report = hooks(forge, capsys, "self-test", *target)
    assert code == 1 and "no nicodeen hooks are installed" in report["next_action"]


def test_guard_run_falls_back_to_the_project(forge, repo, capsys):
    target = ("--host", "claude", "--target-dir", str(repo))
    planning = make_run(repo / ".planning", repo)
    assert hooks(forge, capsys, "install", *target, "--guardrails", "--planning-dir", str(planning))[0] == 0
    assert forge.hook_run._guard_run(repo, "claude") == planning and forge.hook_run._guard_run(repo, None) is None
    (planning / "zagrosi_implement_config.json").write_text("{}", encoding="utf-8")  # A detached root.
    assert forge.hook_run._guard_run(repo, "claude") is None
    (planning / "zagrosi_implement_config.json").unlink()
    for name in (".forge", ".nicodeen"):  # Outputs in both state folders: no state folder is chosen.
        (planning / name / "scores").mkdir(parents=True, exist_ok=True)
    assert forge.hook_run._guard_run(repo, "claude") is None
    shutil.rmtree(planning / ".forge")
    (planning / ".nicodeen/scores").rmdir()
    assert forge.hook_run._guard_run(repo, "claude") == planning
    path = settings_file(repo, "claude")
    document = json.loads(path.read_text(encoding="utf-8"))
    group = json.loads(json.dumps(document["hooks"]["SessionStart"][0]))
    group["hooks"][0]["args"][-1] = str(make_run(repo / ".other", repo))
    document["hooks"]["SessionStart"].append(group)
    path.write_text(json.dumps(document), encoding="utf-8")
    assert forge.hook_run._guard_run(repo, "claude") is None  # Two runs: neither is chosen.
    path.write_text("{", encoding="utf-8")
    assert forge.hook_run._guard_run(repo, "claude") is None


def test_self_test_keeps_git_variables_out_of_its_scratch_repository(forge, repo, capsys, monkeypatch):
    target = ("--host", "claude", "--target-dir", str(repo))
    assert hooks(forge, capsys, "install", *target, "--guardrails")[0] == 0
    monkeypatch.setenv("GIT_DIR", str(repo / ".git"))
    code, report = hooks(forge, capsys, "self-test", *target)
    assert code == 0 and git(repo, "diff", "--cached", "--name-only") == "", report
    assert report["hooks"][0]["rules"] == sorted(forge.guard_config.RULES) and os.environ["GIT_DIR"] == str(repo / ".git")


def test_self_test_fails_when_a_rule_lets_its_probes_through(forge, repo, capsys, monkeypatch):
    target = ("--host", "claude", "--target-dir", str(repo))
    assert hooks(forge, capsys, "install", *target, "--guardrails")[0] == 0
    cases = forge.hook_self_test._guard_cases
    monkeypatch.setattr(forge.hook_self_test, "_guard_cases",
                        lambda *args: [case for case in cases(*args) if "--force" not in json.dumps(case)])
    code, report = hooks(forge, capsys, "self-test", *target)
    assert code == 1 and report["hooks"][0]["silent"] == ["force-push-default"], report
    assert "force-push-default" in report["next_action"] and "hooks install" not in report["next_action"]
    allow(repo, push_remote=["github.com/acme/app"], force_push_default=["main"])
    code, report = hooks(forge, capsys, "self-test", *target)  # An allow entry explains the silence.
    assert code == 0 and report["hooks"][0]["silent"] == [], report


def test_self_test_counts_rules_that_deny_when_the_installed_command_fails(forge, repo, capsys, monkeypatch):
    target = ("--host", "claude", "--target-dir", str(repo))
    assert hooks(forge, capsys, "install", *target, "--guardrails")[0] == 0
    execute = forge.child_process.execute

    def failing(argv, *args, **options):  # As an older python on PATH would answer.
        return ({"returncode": 1, "stdout": "", "stderr": "SyntaxError"} if "guard" in argv
                else execute(argv, *args, **options))

    monkeypatch.setattr(forge.child_process, "execute", failing)
    code, report = hooks(forge, capsys, "self-test", *target)
    item, = report["hooks"]
    assert code == 1 and len(item["problems"]) == item["checks"] and item["silent"] == [], report
    assert item["rules"] == sorted(forge.guard_config.RULES) and "denied none" not in report["next_action"]


def test_pretty_self_test_shows_each_probe_that_answered_wrongly(forge, repo, capsys, monkeypatch):
    """Readable self-test output counts the probes the installed command answered wrongly and shows each one with
    its exit code and last error line."""
    target = ("--host", "claude", "--target-dir", str(repo))
    assert hooks(forge, capsys, "install", *target, "--guardrails")[0] == 0
    execute = forge.child_process.execute

    def failing(argv, *args, **options):
        return ({"returncode": 1, "stdout": "", "stderr": "Traceback\nSyntaxError: invalid syntax\n"}
                if "guard" in argv else execute(argv, *args, **options))

    monkeypatch.setattr(forge.child_process, "execute", failing)
    code = forge.entrypoint.main(["--pretty", "hooks", "self-test", *target])
    out = capsys.readouterr().out
    lines = out.splitlines()
    assert code == 1 and "Status: FAIL" in lines, out
    assert any(line.startswith("[FAIL] guard on PreToolUse ") and line.endswith(": 8 of 8 checks differ")
               for line in lines), out
    probes = [line for line in lines if line.startswith("  probe {")]
    assert len(probes) == 8 and all(line.endswith(" exited 1: SyntaxError: invalid syntax") for line in probes), out


# Docs.

def test_docs_name_every_hook_error_code():
    source = "".join(path.read_text(encoding="utf-8") for path in (ROOT / "scripts/forge/hooks").glob("*.py"))
    codes = set(re.findall(r'HookError\(\s*"([a-z-]+)"', source))
    text = "".join((ROOT / f"skills/nicodeen/references/{name}.md").read_text(encoding="utf-8") for name in ("hooks", "guardrails"))
    assert len(codes) > 3 and sorted(code for code in codes if f"`{code}`" not in text) == []


def test_docs_name_every_rule_and_limit(forge):
    text, guardrails, limits = (" ".join((ROOT / f"skills/nicodeen/references/{name}.md").read_text(encoding="utf-8").split())
                                for name in ("hooks", "guardrails", "guardrails-limits"))
    assert all(f"`{rule}`" in guardrails for rule in forge.guard_config.RULES)
    for phrase in ("https://github.com/openai/codex/issues/23411", "`write_stdin`",
                   "https://github.com/openai/codex/issues/16732", "only from 0.123",
                   "https://github.com/anthropics/claude-code/issues/17088", "scripts, interpreters", "MCP tools",
                   "| sh", "`source .env && env`", "copies made by unread programs", "Git configuration the agent changes",
                   "nicodeen's own `install` put versions there", "can replace the guard by writing there",
                   "can't start `python3` at all", "about 0.2 seconds",
                   "Users, not agents, run `hooks uninstall`",
                   "It never gives full protection", "is unknown", "A recursive read", "check the `push_allow`",
                   "`stash apply` or `pop`", "clean filters", "`hooks install --guardrails`; the guard denies",
                   "look for in the working folder before `PATH`", "use `--body-file`",
                   "a locale or terminal one", "A `git commit` message counts as text",
                   "followed by a word only the shell knows", "`read-tree -u`", "as `where` does"):
        assert phrase in limits, phrase
    for phrase in ("`github.com/acme/app:main`", "`push_allow_unlisted`", "`guardrails_config`", "8 checks",
                   "starts with `config ignored: <why>`", "after `Also:`", "holds the home folder",
                   "`guardrails-config-failed`", "lists that rule in `silent`", "lists the rules that denied in `rules`",
                   "needs an entry matching each",
                   "when it would discard uncommitted changes to the config", "Commit it, or ignore it in Git",
                   "in nicodeen's own answers", "the hook exits 2 with the cause and the way out"):
        assert phrase in guardrails, phrase
    updates = text.split("## Trust and updates", 1)[1].split(" ## ", 1)[0]
    for phrase in ("Installed hooks follow updates", "(`.orphaned_at`)", "`hooks_notice`",
                   "Run `hooks uninstall` before you remove nicodeen"):
        assert phrase in updates, phrase
