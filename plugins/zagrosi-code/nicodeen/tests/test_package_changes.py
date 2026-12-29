"""`packages check --changed`: what a branch brings into a project, whatever file it stands in, and never good news about what nobody could read."""

import json
import subprocess

import pytest
from forge_test_helpers import SCRIPT
from package_fixtures import Desk, files_of, flaw, made, npm_lock
from runtime_support import load_runtime
from test_undo import git

MANIFEST = {"name": "shop", "license": "MIT", "engines": {"node": ">=20"}, "dependencies": {"react": "^18.2.0", "@acme/ui": "^1.0.0"}}


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def desk(forge, tmp_path, monkeypatch, capsys):
    made = Desk(forge, tmp_path, monkeypatch, capsys)
    made.write({"package.json": MANIFEST})
    return made


def lock(packages, manifest=MANIFEST):
    return npm_lock(manifest, packages)


@pytest.fixture
def repo(desk):
    desk.write({"package-lock.json": lock({"react": "18.2.0", "helper": "1.0.3"}), ".gitignore": "node_modules/\n"})
    git(desk.root, "init", "-q", "-b", "main")
    git(desk.root, "add", "-A")
    git(desk.root, "commit", "-qm", "first")
    git(desk.root, "switch", "-qc", "work")
    return desk


def test_a_change_without_packages(repo):
    report = repo("check", "--changed")
    assert report["success"] and report["packages"] == [] and repo.asked == [] and report["next_action"] == "No package changed."


def test_malware_that_came_along_is_stopped(repo):
    repo.write({"package-lock.json": lock({"react": "18.3.1", "helper": "1.0.3", "event-stream": "3.3.6"})})
    report = repo("check", "--changed")
    assert report["verdict"] == "stop" and [(row["package"], row["verdict"]) for row in report["packages"]] == [("npm:event-stream", "stop"), ("npm:react", "fine")]
    row = report["packages"][0]
    assert row["came_along"] and "malware (GHSA-mh6f-8j2x-4483)" in "; ".join(row["reasons"]) and "facts" not in row
    assert report["packages"][1]["before"] == ["18.2.0"] and "npm helper" not in repo.asked  # What did not move is not asked about.


def test_what_came_along_is_judged_by_the_serious_reasons_alone(repo):
    repo.write({"package-lock.json": lock({"react": "18.2.0", "helper": "1.0.3", "left-pad": "1.3.0", "is-odd": "3.0.1"})})
    report = repo("check", "--changed", answers={"osv npm left-pad": {}, "osv npm is-odd": {}})
    assert report["success"] and report["packages"] == [] and report["not_shown"] == 2
    young = made("tiny", {"1.0.0": ("2026-12-10", {"scripts": {"postinstall": "node x.js"}})})
    repo.write({"package-lock.json": lock({"react": "18.2.0", "helper": "1.0.3", "tiny": "1.0.0"})})
    row, = repo("check", "--changed", answers=young)["packages"]
    assert row["verdict"] == "look first" and any("it is new" in reason for reason in row["reasons"]) and any("runs a script" in reason for reason in row["reasons"])


def test_a_flaw_that_was_there_before_stops_nothing(repo):
    repo.write({"package-lock.json": lock({"react": "18.2.0", "helper": "1.0.5"})})
    row, = repo("check", "--changed", answers=made(records=flaw("helper", "1.0.0", "1.0.9")))["packages"]
    assert row["verdict"] == "look first" and row["reasons"] == ["1.0.5 still has a known vulnerability, high (GHSA-aaaa-bbbb-cccc), mended in 1.0.9"]
    row, = repo("check", "--changed", "--fresh", answers=made(records=flaw("helper", "1.0.4", "1.0.9")))["packages"]
    assert row["verdict"] == "stop" and "1.0.5 has a known vulnerability" in row["reasons"][0] and row["instead"] == "1.1.0"


def test_what_is_offered_instead_of_a_version_that_came_along_is_no_older_line(repo):
    """Whoever brought it in asks for the new line; only a package that the project moved itself may stop at an older one."""
    versions = {"1.0.3": "2020-01-01", "6.2.0": "2020-06-01", "10.2.6": "2025-02-01"}
    answers, moved = made(versions=versions, records=flaw("helper", "7.0.0", weight="MODERATE")), lock({"react": "18.2.0", "helper": "10.2.6"})
    repo.write({"package-lock.json": moved})
    row, = repo("check", "--changed", answers=answers)["packages"]
    assert row["came_along"] and row["verdict"] == "look first" and "instead" not in row
    manifest = {**MANIFEST, "dependencies": {**MANIFEST["dependencies"], "helper": "^10.0.0"}}
    repo.write({"package.json": manifest, "package-lock.json": lock({"react": "18.2.0", "helper": "10.2.6"}, manifest)})
    row, = repo("check", "--changed", answers=answers)["packages"]
    assert row["instead"] == "6.2.0"


def test_a_manifest_that_no_lockfile_follows_yet(repo):
    repo.write({"package.json": {**MANIFEST, "dependencies": {**MANIFEST["dependencies"], "crossenv": "^7.0.0", "chart": "github:acme/chart"}}})
    report = repo("check", "--changed")
    assert [(row["package"], row["verdict"]) for row in report["packages"]] == [("npm:crossenv", "stop"), ("npm:chart", "look first")]
    assert "a Git repository (package.json)" in report["packages"][1]["reasons"][0]


def test_commits_of_the_branch_count_and_a_base_can_be_named(repo):
    repo.write({"package-lock.json": lock({"react": "18.3.1", "helper": "1.0.3"})})
    git(repo.root, "commit", "-qam", "upgrade")
    assert [row["package"] for row in repo("check", "--changed")["packages"]] == ["npm:react"]
    assert repo("check", "--changed", "--base", "HEAD")["packages"] == []
    assert "names no commit" in repo("check", "--changed", "--base", "nowhere")["error"]


def test_a_lockfile_that_cannot_be_read_is_not_fine(repo):
    (repo.root / "package-lock.json").write_text("<<<<<<< HEAD\n{}\n=======\n{}\n>>>>>>> work\n")
    report = repo("check", "--changed")
    assert report["verdict"] == "not checked" and not report["success"] and any("package-lock.json" in gap for gap in report["gaps"])
    git(repo.root, "commit", "-qam", "half a merge")
    report = repo("check", "--changed", "--base", "HEAD")  # It is the same as in that commit, so it brings nothing in.
    assert report["success"] and len(report["gaps"]) == 1 and report["next_action"].startswith("No package changed in what was read, but not all of it was")
    report = repo("check", "next")
    assert report["verdict"] == "fine" and report["gaps"][0].startswith("package-lock.json was not read")


def test_a_lockfile_that_git_ignores_is_named(repo):
    repo.write({".gitignore": "node_modules/\nweb/package-lock.json\n", "web/package.json": {"dependencies": {"next": "^16.0.0"}}, "web/package-lock.json": lock({"next": "16.5.3"})})
    report = repo("check", "--changed")
    assert [row["package"] for row in report["packages"]] == ["npm:next"] and any("web/package-lock.json is ignored by Git" in gap for gap in report["gaps"])


def test_a_real_lockfile_of_every_tool_against_an_empty_project(forge, tmp_path):
    """Every package that a tool locked is seen as new, each once."""
    for tool in ("npm", "pnpm", "yarn1", "berry", "bun", "uv", "poetry"):
        root = tmp_path / tool
        root.mkdir()
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        git(root, "commit", "-q", "--allow-empty", "-m", "first")
        for name, body in files_of(tool).items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(body, encoding="utf-8")
        now = forge.package_projects.read(root)
        rows, _, unseen, _ = forge.package_changes.compare(now, forge.package_projects.read(root, git(root, "rev-parse", "HEAD").strip()))
        supplied = {(held.name, held.version) for held in now.held if not held.local}
        assert supplied and supplied <= {(row.name, row.version) for row in rows} and len(rows) == len(set(rows)) and not unseen, (tool, unseen)


def verdicts(report):
    return {row["package"]: row["verdict"] for row in report["packages"]}


def entry(name, version, **rest):
    return {f"node_modules/{name}": {"version": version, "resolved": f"https://registry.npmjs.org/{name}/-/{name}-{version}.tgz", **rest}}


@pytest.mark.parametrize("address,words", [
    ("https://evil.example/helper/-/helper-1.0.3.tgz", "evil.example supplies it now, and registry.npmjs.org did before"),
    ("https://registry.npmjs.org/evil/-/evil-1.0.0.tgz", "leads to the archive of another package or version"),
    ("git+ssh://git@github.com/evil/helper.git#abc", "comes from a Git repository"), ("https://evil.example/any.tgz", "comes from a plain address")])
def test_a_package_that_changes_its_supplier_alone(repo, address, words):
    """The name and the version stay the same, and the code is another one."""
    changed = lock({"react": "18.2.0", "helper": "1.0.3"})
    changed["packages"]["node_modules/helper"]["resolved"] = address
    repo.write({"package-lock.json": changed})
    report = repo("check", "--changed", answers=made())
    row, = report["packages"]
    assert not report["success"] and row["package"] == "npm:helper" and words in "; ".join(row["reasons"]), report


def test_an_archive_of_another_package_under_a_new_name(repo):
    changed = lock({"react": "18.2.0", "helper": "1.0.3", "left-pad": "1.3.0"})
    changed["packages"]["node_modules/left-pad"]["resolved"] = "https://registry.npmjs.org/evil/-/evil-1.0.0.tgz"
    repo.write({"package-lock.json": changed})
    assert verdicts(repo("check", "--changed", answers={"osv npm left-pad": {}})) == {"npm:left-pad": "stop"}


def test_another_repository_or_commit_behind_the_same_name(repo):
    def asks(address):
        return {**MANIFEST, "dependencies": {**MANIFEST["dependencies"], "chart": address}}

    repo.write({"package.json": asks("github:acme/chart#v1")})
    git(repo.root, "commit", "-qam", "chart")
    repo.write({"package.json": asks("github:evil/chart#v1")})
    row, = repo("check", "--changed", "--base", "HEAD")["packages"]
    assert (row["package"], row["verdict"]) == ("npm:chart", "look first")


@pytest.mark.parametrize("change", [
    {"dependencies": {**MANIFEST["dependencies"], "event-stream": "3.3.6"}}, {"dependencies": {**MANIFEST["dependencies"], "event-stream": "^3.3.4"}, "overrides": {"event-stream": "3.3.6"}}])
def test_a_range_that_the_lockfile_does_not_follow(repo, change):
    """The next install brings the other version, whatever the lockfile still holds."""
    before = {**MANIFEST, "dependencies": {**MANIFEST["dependencies"], "event-stream": "^3.3.4"}}
    repo.write({"package.json": before, "package-lock.json": lock({"react": "18.2.0", "helper": "1.0.3", "event-stream": "3.3.4"}, before)})
    git(repo.root, "commit", "-qam", "streams")
    repo.write({"package.json": {**MANIFEST, **change}})
    report = repo("check", "--changed", "--base", "HEAD")
    assert report["verdict"] == "stop" and verdicts(report)["npm:event-stream"] == "stop"


def test_a_branch_that_deletes_its_lockfile(repo):
    (repo.root / "package-lock.json").unlink()
    report = repo("check", "--changed")
    assert not report["success"] and "package-lock.json is gone" in "; ".join(report["gaps"]) and "not checked" in report["next_action"]


@pytest.mark.parametrize("line,verdict", [("git+https://github.com/evil/tool.git", "look first"), ("https://evil.example/tool-1.0-py3-none-any.whl", "look first"),
                                          ("-e git+https://github.com/evil/tool.git#egg=tool", "look first"), ("tool @ https://evil.example/tool.zip", "look first")])
def test_an_address_in_a_requirements_file(repo, line, verdict):
    repo.write({"requirements.txt": f"{line}\n"})
    report = repo("check", "--changed")
    assert not report["success"] and list(verdicts(report).values()) == [verdict], report


def test_what_a_package_brings_inside_itself_is_judged(repo):
    changed = lock({"react": "18.2.0", "helper": "1.0.3"})
    changed["packages"] |= {"node_modules/helper/node_modules/event-stream": {"version": "3.3.6", "inBundle": True}}
    repo.write({"package-lock.json": changed})
    assert verdicts(repo("check", "--changed")) == {"npm:event-stream": "stop"}


def test_an_archive_inside_the_project_is_looked_at(repo):
    repo.write({"package.json": {**MANIFEST, "dependencies": {**MANIFEST["dependencies"], "evil": "file:vendor/evil-1.0.0.tgz"}}})
    assert verdicts(repo("check", "--changed")) == {"npm:evil": "look first"}


def test_what_pnpm_installs_before_everything_else(repo):
    repo.write({"pnpm-workspace.yaml": "configDependencies:\n  crossenv: 7.0.0+sha512-abc\n"})
    assert verdicts(repo("check", "--changed")) == {"npm:crossenv": "stop"}


def test_a_repository_inside_this_one_brings_nothing_in(repo, tmp_path):
    inner = tmp_path / "inner"
    inner.mkdir()
    git(inner, "init", "-q", "-b", "main")
    (inner / "package-lock.json").write_text(json.dumps(lock({"left-pad": "1.3.0"})), encoding="utf-8")
    git(inner, "add", "-A")
    git(inner, "commit", "-qm", "inner")
    git(repo.root, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(inner), "libs/inner")
    git(repo.root, "worktree", "add", "-q", ".claude/worktrees/x", "main")  # And one that Git does not ignore.
    git(repo.root, "commit", "-qam", "a submodule")
    report = repo("check", "--changed", "--base", "HEAD")
    assert report["success"] and report["packages"] == report["gaps"] == []
    git(repo.root / "libs/inner", "commit", "-q", "--allow-empty", "-m", "further")
    report = repo("check", "--changed", "--base", "HEAD")
    assert not report["success"] and "stands at another commit now" in "; ".join(report["gaps"])


def test_a_base_that_cannot_be_read_is_told(repo):
    """Everything that takes its place counts as new, and the reader has to know why."""
    (repo.root / "package-lock.json").unlink()
    (repo.root / "bun.lockb").write_bytes(b"binary")
    git(repo.root, "add", "-A")
    git(repo.root, "commit", "-qm", "bun")
    (repo.root / "bun.lockb").unlink()
    repo.write({"bun.lock": {"lockfileVersion": 1, "workspaces": {"": MANIFEST}, "packages": {"react": ["react@18.2.0", "", {}, "x"]}}})
    report = repo("check", "--changed", "--base", "HEAD")
    assert any(gap.startswith("bun.lockb could not be read as it was before") and "counts as new" in gap for gap in report["gaps"])
    git(repo.root, "add", "-A")
    git(repo.root, "commit", "-qm", "text")
    blob = git(repo.root, "rev-parse", "HEAD:bun.lock").strip()
    stored = repo.root / ".git/objects" / blob[:2] / blob[2:]
    stored.chmod(0o600)  # Git writes it read-only, and Windows then keeps it.
    stored.unlink()  # As in a clone that left the files of older commits out.
    repo.write({"bun.lock": {"lockfileVersion": 1, "workspaces": {"": MANIFEST}, "packages": {"react": ["react@18.3.1", "", {}, "x"]}}})
    report = repo("check", "--changed", "--base", "HEAD")
    assert any(gap.startswith("bun.lock could not be read as it was before") for gap in report.get("gaps", ())), report


def test_a_lockfile_that_did_not_change_is_read_once(repo, forge, monkeypatch):
    repo.write({"web/package.json": {"dependencies": {"next": "^16.0.0"}}, "web/package-lock.json": lock({"next": "16.5.3"})})
    git(repo.root, "add", "-A")
    git(repo.root, "commit", "-qm", "web")
    repo.write({"package-lock.json": lock({"react": "18.3.1", "helper": "1.0.3"})})
    read, seen = forge.package_locks.read_lock, []
    monkeypatch.setattr(forge.package_locks, "read_lock", lambda file, data: seen.append(file) or read(file, data))
    repo("check", "--changed", "--base", "HEAD")
    assert sorted(seen) == ["package-lock.json", "package-lock.json", "web/package-lock.json"]


@pytest.mark.parametrize("file,body,tool", [("Cargo.lock", '[[package]]\nname = "serde"\n', "Cargo"), ("services/go.mod", "module a\n", "Go"), ("Gemfile", "gem 'rails'\n", "Bundler")])
def test_files_of_other_package_managers_are_named(repo, file, body, tool):
    repo.write({file: body})
    git(repo.root, "add", "-A")
    report = repo("check", "--changed")
    assert not report["success"] and f"only packages from npm and PyPI are looked up, and these files changed too: {file} ({tool})" in report["gaps"]
    git(repo.root, "commit", "-qm", "more")
    assert repo("check", "--changed", "--base", "HEAD")["success"]


def test_a_shallow_clone_has_nothing_to_compare_with(repo, tmp_path, monkeypatch):
    """What a CI job gets by default: one commit, and no main."""
    repo.write({"package-lock.json": lock({"react": "18.2.0", "helper": "1.0.3", "event-stream": "3.3.6"})})
    git(repo.root, "commit", "-qam", "malware")
    clone = tmp_path / "clone"
    clone.mkdir()
    git(clone, "init", "-q")
    git(clone, "remote", "add", "origin", repo.root.as_uri())
    git(clone, "fetch", "-q", "--depth", "1", "origin", "work:refs/remotes/pull/1/merge")
    git(clone, "checkout", "-q", "refs/remotes/pull/1/merge")
    repo.root = clone
    monkeypatch.chdir(clone)
    report = repo("check", "--changed")
    assert not report["success"] and report["verdict"] == "not checked" and "fetch-depth: 0" in "; ".join(report["gaps"]), report


def test_a_member_of_a_workspace_sees_what_its_root_says(desk, monkeypatch):
    """An agent works in `apps/web`, while the settings, the lockfile and the other members stand above it."""
    root = {"name": "root", "private": True, "workspaces": ["apps/*", "packages/*"]}
    desk.write({"package.json": root, ".npmrc": "@acme:registry=https://npm.acme.example/\n", "packages/ui/package.json": {"name": "@shop/ui", "version": "1.0.0"}, "apps/web/package.json": {"name": "web"},
                "package-lock.json": lock({"react": "18.2.0"}, root)})
    git(desk.root, "init", "-q", "-b", "main")
    git(desk.root, "add", "-A")
    git(desk.root, "commit", "-qm", "first")
    desk.write({"apps/web/package.json": {"name": "web", "dependencies": {"@acme/ui": "^1.0.0", "@shop/ui": "*", "react": "^18.2.0"}},
                "package-lock.json": lock({"react": "18.2.0", "@acme/ui": "1.0.0", "event-stream": "3.3.6"}, root)})
    monkeypatch.chdir(desk.root / "apps/web")
    report = desk("check", "--changed", folder="apps/web")
    assert verdicts(report) == {"npm:event-stream": "stop", "npm:@acme/ui": "not checked"} and report["project"] == str(desk.root)
    assert "acme" not in desk.sent and "shop" not in desk.sent
    text = desk("check", "--changed", folder="apps/web", text=True)
    assert str(desk.root) in text.splitlines()[0]
    report = desk("check", "@shop/ui", "@acme/ui", folder="apps/web")
    assert {row["verdict"] for row in report["packages"]} == {"not checked"} and desk.asked == []
    # A lockfile of its tests below it, a folder without a manifest, and one that only another tool's files lie in.
    desk.write({"apps/web/test/fixtures/app/package.json": {"name": "fixture"}, "apps/web/test/fixtures/app/package-lock.json": lock({}, {"name": "fixture"}),
                "apps/web/src/index.js": "1\n", "apps/mobile/android/build.gradle": "plugins {}\n"})
    for folder in ("apps/web", "apps/web/src", "apps/mobile/android"):
        report = desk("check", "--changed", folder=folder)
        assert verdicts(report) == {"npm:event-stream": "stop", "npm:@acme/ui": "not checked"} and report["project"] == str(desk.root), folder
        assert "acme" not in desk.sent and "shop" not in desk.sent


def test_the_word_of_the_user_reaches_no_name_that_was_not_typed(desk):
    """`--public` is said about the names in the command. What else the project asks for stays unasked."""
    manifest = {"name": "shop", "license": "MIT", "dependencies": {"next": "14.2.30", "@acme/ui": "^1.0.0", "acme-billing": "^1.0.0"}}
    desk.write({"package.json": manifest, ".npmrc": "registry=https://npm.acme.example/\n", "package-lock.json": {"lockfileVersion": 3, "packages": {
        "": manifest, "node_modules/next": {"version": "14.2.30"}, "node_modules/@acme/ui": {"version": "1.0.0"}, "node_modules/acme-billing": {"version": "1.0.0"}}}})
    assert desk("upgrade", "next", "--public")["steps"] and "acme" not in desk.sent
    git(desk.root, "init", "-q", "-b", "main")
    git(desk.root, "commit", "-q", "--allow-empty", "-m", "first")
    report = desk("check", "next", "--changed", "--public")
    assert {name: verdict for name, verdict in verdicts(report).items() if "acme" in name} == {"npm:@acme/ui": "not checked", "npm:acme-billing": "not checked"} and "acme" not in desk.sent
    assert not report["success"] and [row["package"] for row in desk("outdated", "--public")["not_checked"]] == ["npm:@acme/ui", "npm:acme-billing"] and "acme" not in desk.sent


@pytest.mark.parametrize("files,words", [
    ({"pyproject.toml": '[project]\nname = "shop"\nlicense = "MIT"\ndependencies = ["requests>=2.31"]\n'}, "no lockfile holds it"),
    ({".gitignore": "package-lock.json\n", "web/package.json": {"dependencies": {"next": "^16.0.0"}}, "web/package-lock.json": npm_lock({}, {"next": "16.5.3"})}, "Git ignores web/package-lock.json")])
def test_what_a_package_brings_along_is_unknown_without_a_lockfile(repo, files, words):
    repo.write(files)
    git(repo.root, "add", "-A")
    git(repo.root, "rm", "-q", "--cached", "--ignore-unmatch", "web/package-lock.json")
    report = repo("check", "--changed")
    assert set(verdicts(report).values()) == {"fine"} and report["verdict"] == "not checked" and not report["success"]
    assert any("along was not checked" in gap and words in gap for gap in report["gaps"]), report
    assert "is fine" not in report["next_action"] and "does not mean fine" in report["next_action"]


def test_a_question_that_half_failed_is_no_good_news(repo):
    """The large question about all versions fails, or the one about a single package after it."""
    repo.write({"package-lock.json": lock({"react": "18.3.1", "helper": "1.0.5"})})
    answers = made(records=flaw("helper", "1.0.4", "1.0.9"))
    assert verdicts(repo("check", "--changed", answers=answers))["npm:helper"] == "stop"
    report = repo("check", "--changed", "--fresh", answers=answers | {"osv npm helper": "api.osv.dev answered 503"})
    assert not report["success"] and report["verdict"] == "not checked" and any("helper" in row["package"] and "503" in "; ".join(row["reasons"]) for row in report["packages"])
