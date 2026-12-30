"""A plan kept outside its target gets a review packet that promises only what it can have, and no attestation."""

import json
from pathlib import Path

import pytest

import attestation_support
from attestation_support import (PLAN, STATEMENT, commit, finished_repository, forge as load_forge, git, new_repository,
                                 run)
from test_verification_symlinks import symlink


@pytest.fixture(scope="module")
def forge():
    return load_forge()


@pytest.fixture
def plan(tmp_path, monkeypatch) -> Path:
    """A plan folder beside the checkout, under a home folder of its own. The support helpers join it to the checkout,
    whose path an absolute one replaces."""
    folder = tmp_path / "plans/feature"
    monkeypatch.setattr(attestation_support, "PLAN", str(folder))
    for variable in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(variable, str(tmp_path))
    return folder


def helper(forge, name: str, plan: Path, repo: Path, *args: str) -> tuple[int, dict]:
    return run(forge, name, "--planning-dir", str(plan), "--target-dir", str(repo), *args)


@pytest.mark.parametrize(("home", "shown"), [(".", "~/plans/feature"), ("home", "feature")])
def test_a_plan_outside_the_target_gets_a_packet(forge, plan, tmp_path, monkeypatch, home, shown):
    for variable in ("HOME", "USERPROFILE"):  # Outside the home folder, a path may name an account.
        monkeypatch.setenv(variable, str(tmp_path / home))
    repo = finished_repository(forge, tmp_path / "repo")
    code, result = helper(forge, "review-map", plan, repo, "--base", "HEAD~1")
    assert code == 0, result
    path = plan / "implementation/code_review/review-packet.md"
    code, result = helper(forge, "review-packet", plan, repo)
    assert code == 0 and result["packet_path"] == str(path), result
    text = path.read_text(encoding="utf-8")
    built = git(repo, "rev-parse", "--short=12", "HEAD")
    assert f"Plan `{shown}` for `repo` at commit `{built}`: 1 requirement, 1 section (1 recorded)." in text
    assert text.split("## Evidence links\n\n", 1)[1].splitlines() == [
        "Paths are in the plan folder, outside the target.", "",
        f"- Review map: `{shown}/implementation/code_review/review-map.md`.",
        ("- Attestation statement and delivery certificate: none, as both reread the plan from below the target "
         "root."),
        ("- Requirement history: `why REQ-ID --planning-dir PLAN`, where PLAN is the plan folder, explains a "
         "requirement from these records.")]
    assert str(tmp_path) not in text and tmp_path.as_posix() not in text
    assert git(repo, "status", "--porcelain", "--untracked-files=all") == ""
    assert helper(forge, "review-packet", plan, repo)[0] == 0 and path.read_text(encoding="utf-8") == text


def test_a_packet_kept_elsewhere_names_the_repository_and_commit(forge, tmp_path):
    """The commit that holds the change may not hold such a packet, and a linked worktree's own folder need not name the
    repository."""
    api = new_repository(tmp_path / "api")
    built_for, at = forge.review_packet._built_for, f"at commit `{git(api, 'rev-parse', '--short=12', 'HEAD')}`"
    git(api, "worktree", "add", "-q", "--detach", str(tmp_path / "task-1"))
    target = tmp_path / "task-1/packages/app"
    target.mkdir(parents=True)
    (tmp_path / "task-1/notes.md").write_text("An edit elsewhere in the repository.\n")
    assert built_for(target) == f"`api/packages/app` {at}"
    (target / "new.py").write_text("value = 1\n")
    assert built_for(target) == f"`api/packages/app` {at} with uncommitted edits"
    git(tmp_path, "clone", "-q", "--bare", str(api), str(tmp_path / "web.git"))
    git(tmp_path / "web.git", "worktree", "add", "-q", "--detach", str(tmp_path / "task-2"))
    assert built_for(tmp_path / "task-2") == f"`web` {at}"
    git(tmp_path, "init", "-q", "new")
    (tmp_path / "plain").mkdir()
    assert (built_for(tmp_path / "new"), built_for(tmp_path / "plain")) == ("`new`", "`plain`")


def test_a_packet_calls_its_target_edited_as_attest_build_does(forge, tmp_path):
    """Bytecode a test run caches is no edit, and one hidden from Git status is."""
    repo = new_repository(tmp_path / "repo")
    edited = lambda: forge.review_packet._built_for(repo).endswith(" with uncommitted edits")
    (repo / "__pycache__").mkdir()
    (repo / "__pycache__/source.cpython-311.pyc").write_bytes(b"")
    assert not edited()
    git(repo, "update-index", "--assume-unchanged", "source.py")
    (repo / "source.py").write_text("value = 2\n")
    assert edited()


def test_a_packet_names_no_account_and_needs_no_git(forge, tmp_path, monkeypatch):
    """A home folder carries its account's name, and a line that only informs never stops the packet."""
    home, built_for = tmp_path / "alice", forge.review_packet._built_for
    (home / "bin").mkdir(parents=True)
    for variable in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(variable, str(home))
    assert built_for(home) == "`~`"
    git(home, "init", "-q")
    git(home, "init", "-q", "--bare", ".dotfiles")
    assert (built_for(home / "bin"), built_for(home / ".dotfiles")) == ("`~/bin`", "`.dotfiles`")
    monkeypatch.setenv("PATH", str(tmp_path / "none"))
    assert built_for(home / "bin") == "`bin`, whose commit Git could not read"


def test_a_bundle_stays_out_of_a_plan_kept_elsewhere(forge, plan, tmp_path):
    repo = finished_repository(forge, tmp_path / "repo")
    inside = lambda folder: helper(forge, "review-packet", plan, repo, "--bundle", str(folder))
    code, result = inside(plan / "share")
    assert code == 1 and result["error_code"] == "invalid-bundle", result
    git(plan.parent, "init", "-q")  # The plans' own repository could commit the copies, and so could another checkout.
    git(repo, "worktree", "add", "-q", "--detach", str(tmp_path / "task"))
    for folder in (plan.parent, tmp_path / "task"):
        code, result = inside(folder / "share")
        assert code == 1 and result["error_code"] == "invalid-bundle" and not (folder / "share").exists(), result
    assert inside(tmp_path / "share")[0] == 0


def test_a_link_out_of_the_plan_folder_stops_the_packet_before_it_is_written(forge, plan, tmp_path):
    repo = finished_repository(forge, tmp_path / "repo")
    symlink(plan / "notes.md", repo / "source.py", directory=False)
    code, result = helper(forge, "review-packet", plan, repo)
    assert code == 1 and result["error_code"] == "external-plan-file" and "notes.md" in result["error"], result
    assert not (plan / "implementation/code_review/review-packet.md").exists()


def test_attest_build_says_why_it_refuses_a_plan_outside_the_target(forge, plan, tmp_path):
    repo = new_repository(tmp_path / "repo")
    code, result = helper(forge, "attest-build", plan, repo)
    assert code == 1 and result["error_code"] == "external-plan-file", result
    assert "verifiers reread" in result["error"] and "review-packet" in result["error"], result
    assert git(repo, "status", "--porcelain", "--untracked-files=all") == ""


def test_verify_follows_no_planning_folder_out_of_the_checkout(forge, tmp_path):
    """A statement that names no records leaves recollection alone to keep a forged checkout from reading elsewhere."""
    repo = finished_repository(forge, tmp_path / "repo")
    code, built = helper(forge, "attest-build", repo / PLAN, repo)
    assert code == 0, built
    (repo / PLAN).rename(tmp_path / "elsewhere")
    symlink(repo / PLAN, tmp_path / "elsewhere")
    commit(repo)
    data = json.loads((repo / STATEMENT).read_text())
    data["predicate"]["records"] = {}
    tree = data["predicate"]["source"]["tree"] = forge.attestation.source_tree(repo)
    data["subject"][0]["digest"]["gitTree"] = tree
    (repo / STATEMENT).write_text(json.dumps(data))
    commit(repo)
    code, result = run(forge, "attest-verify", "--target-dir", str(repo), "--statement", str(repo / STATEMENT))
    [error] = result["statements"][0]["errors"]
    assert code == 1 and error.startswith("recollect-failed: The planning folder must lie below the target root"), result


@pytest.mark.parametrize("leaves", ["brief.md", "source.py", "linked-sections", "loop.md"])
def test_a_packet_reads_nothing_outside_the_plan_folder(forge, plan, tmp_path, leaves):
    repo = new_repository(tmp_path / "repo")
    if leaves == "brief.md":
        index = plan / "sections/index.md"
        (plan / "spec.md").rename(plan.parent / leaves)
        index.write_text(index.read_text().replace('"source": "spec.md"', f'"source": "../{leaves}"'))
    elif leaves == "source.py":  # A file of the target is no more the plan's than any other.
        symlink(plan / leaves, repo / leaves, directory=False)
    elif leaves == "loop.md":
        symlink(plan / leaves, plan / leaves, directory=False)
    else:  # Inside the plan folder, but a walk cannot vouch for what lies behind a folder link.
        symlink(plan / leaves, plan / "sections")
    with pytest.raises(forge.attestation_records.EvidenceError) as raised:
        forge.attestation_records.collect(plan, repo, external=True)
    assert raised.value.code == "external-plan-file" and leaves in str(raised.value)


@pytest.mark.parametrize("folder", ["repo", "."])
def test_a_plan_folder_is_never_the_target_root_or_around_it(forge, tmp_path, folder):
    repo = tmp_path / "repo"
    repo.mkdir()
    with pytest.raises(forge.attestation_records.EvidenceError) as raised:
        forge.attestation_records.collect(tmp_path / folder, repo, external=True)
    assert raised.value.code == "external-plan-file"


def test_a_plan_below_the_target_is_not_outside_it_in_another_letter_case(forge, tmp_path):
    """macOS keeps the letter case a path was given, so one folder can look like two."""
    (tmp_path / "repo/plan").mkdir(parents=True)
    respelled = tmp_path / "REPO"
    if not respelled.exists() or respelled.resolve() == (tmp_path / "repo").resolve():
        pytest.skip("this system tells folders apart by case, or spells them one way")
    for planning, target in ((respelled / "plan", tmp_path / "repo"), (respelled, tmp_path / "repo/plan")):
        with pytest.raises(forge.attestation_records.EvidenceError) as raised:
            forge.attestation_records.collect(planning, target, external=True)
        assert raised.value.code == "external-plan-file" and "spell" in str(raised.value)
    (tmp_path / "other").mkdir()
    with pytest.raises(forge.attestation_records.EvidenceError) as raised:
        forge.review_packet._bundle(respelled / "plan/share", tmp_path / "repo/plan", tmp_path / "other", {"exhibits": []})
    assert raised.value.code == "invalid-bundle"
