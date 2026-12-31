"""The npm package holds the packaged files alone, repeats the plugin's listing and publishes each release once."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import textwrap

import pytest

from forge_test_helpers import ROOT

NPM = shutil.which("npm")
WORKFLOW = ROOT / ".github/workflows/publish.yml"
# A working checkout keeps these beside its tracked files; publishing from one must leave them out.
PRIVATE = ("docs/development/report.md", "examples/evals/coding/local.json", "tests/__pycache__/test_x.cpython-312.pyc",
           "scripts/.env", ".env", "planning/spec.md")


def read(name: str) -> dict:
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


@pytest.mark.skipif(NPM is None, reason="npm is needed to pack the package")
def test_npm_packs_exactly_the_package_manifest(tmp_path):
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True)
    if listed.returncode:
        pytest.skip(f"The packed files are compared with tracked ones: {listed.stderr.decode().strip()}")
    checkout = tmp_path / "checkout"
    for name in filter(None, listed.stdout.decode("utf-8").split("\0")):
        (checkout / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, checkout / name, follow_symlinks=False)
    for name in PRIVATE:
        (checkout / name).parent.mkdir(parents=True, exist_ok=True)
        (checkout / name).write_text("private\n")
    packed = subprocess.run([NPM, "pack", "--ignore-scripts", "--pack-destination", str(tmp_path)], cwd=checkout,
                            capture_output=True, text=True, timeout=120)
    assert packed.returncode == 0, packed.stdout + packed.stderr
    tarball, = tmp_path.glob("*.tgz")
    with tarfile.open(tarball) as archive:
        names = sorted(member.name.removeprefix("package/") for member in archive if member.isfile())
    assert names == read(".codex-plugin/package-files.json")


def test_npm_listing_repeats_the_plugin_listing():
    listing, plugin = read("package.json"), read(".claude-plugin/plugin.json")
    shared = ("name", "version", "description", "author", "homepage", "license", "keywords")
    assert {key: listing.get(key) for key in shared} == {key: plugin[key] for key in shared}
    # npm refuses provenance from any repository but this one.
    assert listing["repository"] == {"type": "git", "url": f"git+{plugin['repository']}.git"}
    # npm would run scripts and hosts would install dependencies; `type` would change how Node loads the examples.
    assert not [key for key in listing if key in ("bin", "scripts", "type") or key.lower().endswith("dependencies")]
    assert f"(https://www.npmjs.com/package/{listing['name']})" in (ROOT / "README.md").read_text(encoding="utf-8")


def test_publish_workflow_stores_no_token():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "\non:\n  release:\n    types: [released]\n\npermissions:\n" in text, "only a stable release publishes"
    assert re.findall(r"permissions:\n((?: +[\w-]+: \w+\n)+)", text) == ["  actions: read\n  contents: read\n  id-token: write\n"]
    assert "secrets." not in text and "AUTH_TOKEN" not in text
    assert not re.search(r"npm (?:ci|i|install|exec)\b|npx", text), "no third-party code runs beside the npm identity"
    assert "    timeout-minutes: " in text


@pytest.mark.skipif(os.name == "nt" or shutil.which("node") is None, reason="The workflow runs its script on Linux with Node")
@pytest.mark.parametrize("tag, published, refusal, code, says, publishes", [
    ("v1.2.3", "", 0, 0, "", True),
    ("v1.2.3", "", 7, 1, "::error::npm did not publish nicodeen 1.2.3.", True),
    ("v1.2.3", "1.2.3", 0, 0, "nicodeen 1.2.3 is already on npm.", False),
    ("v1.2.4", "", 0, 1, "::error::Release v1.2.4 does not match package version 1.2.3.", False),
    ("1.2.3", "", 0, 1, "::error::Release 1.2.3 does not match package version 1.2.3.", False),
], ids=["new", "refused", "already-published", "other-version", "no-v"])
def test_publish_script_publishes_each_release_once(tmp_path, tag, published, refusal, code, says, publishes):
    (tmp_path / "package.json").write_text('{"name": "nicodeen", "version": "1.2.3"}\n')
    commands, calls = tmp_path / "bin", tmp_path / "calls"
    commands.mkdir()
    # Like npm's registry: `view` prints a version it has and fails for one it lacks.
    (commands / "npm").write_text('#!/bin/sh\necho "$@" >> "$CALLS"\ncase $1 in\n'
                                  'view) [ "$2" = "nicodeen@$PUBLISHED" ] && echo "$PUBLISHED" ;;\n'
                                  'publish) exit "$REFUSAL" ;;\nesac\n')
    (commands / "npm").chmod(0o755)
    # Where the stub cannot run, the real npm must not reach its registry: it would publish this version for good.
    offline = {"BASH_ENV": "", "npm_config_registry": "http://127.0.0.1:9"}
    script = textwrap.dedent(WORKFLOW.read_text(encoding="utf-8").split("        run: |\n", 1)[1])
    result = subprocess.run(["bash", "-e", "-c", script], cwd=tmp_path, capture_output=True, text=True, timeout=60,
                            env={**os.environ, **offline, "PATH": f"{commands}{os.pathsep}{os.environ['PATH']}", "TAG": tag,
                                 "PUBLISHED": published, "REFUSAL": str(refusal), "CALLS": str(calls)})
    assert result.returncode == code and says in result.stdout, result.stdout + result.stderr
    ran = calls.read_text().splitlines() if calls.exists() else []
    assert [call for call in ran if not call.startswith("view ")] == (["publish"] if publishes else [])


SHA = "a" * 40
PASSED = dict(id=17, path=".github/workflows/validate.yml", head_branch="main", head_sha=SHA, event="push",
              run_attempt=2, status="completed", conclusion="success")


def gate():
    import runpy
    assert "python3 tools/release_gate.py --verify-tag" in WORKFLOW.read_text(encoding="utf-8").split("npm publish")[0]
    return runpy.run_path(str(ROOT / "tools/release_gate.py"))


@pytest.mark.parametrize("different", [
    {"path": "elsewhere.yml"}, {"head_branch": "dev"}, {"head_sha": "b" * 40},
    {"event": "pull_request"}, {"event": "workflow_dispatch"}, {"status": "queued"},
    {"conclusion": "failure"}, {"conclusion": "skipped"}, {"conclusion": "cancelled"},
    {"conclusion": None}, {"status": "in_progress"},
])
def test_stable_release_gate_rejects_incomplete_or_other_run(different):
    with pytest.raises(ValueError, match="validate"):
        gate()["validated"](SHA, lambda _: {"workflow_runs": [PASSED, PASSED | dict(id=18) | different]})


def test_stable_release_gate_binds_the_latest_attempt_to_its_final_job():
    validated = gate()["validated"]
    jobs = "/actions/runs/17/attempts/2/jobs"
    def read_api(path):
        if path.startswith(jobs):
            return {"jobs": [{"name": "validate", "status": "completed", "conclusion": "success"}]}
        assert path.startswith("/actions/workflows/validate.yml/runs?") and f"head_sha={SHA}" in path
        return {"workflow_runs": [PASSED]}
    assert validated(SHA, read_api) == PASSED
    for invalid in ([], [{"name": "validate", "status": "completed", "conclusion": "skipped"}]):
        with pytest.raises(ValueError, match="validate"):
            validated(SHA, lambda path: {"jobs": invalid} if path.startswith(jobs) else read_api(path))
    with pytest.raises(ValueError, match="validate"):
        validated(SHA, lambda _: {"workflow_runs": []})


def test_stable_release_gate_rejects_moved_tag_and_non_main_checkout():
    verify = gate()["verify"]
    def wrong_commit(path):
        assert path in ("/commits/main", "/commits/refs/tags/v1.2.3")
        return {"sha": "b" * 40}
    for published in (True, False):
        with pytest.raises(ValueError, match="commit"):
            verify("v1.2.3", SHA, published, wrong_commit)


def test_release_retries_after_tag_creation_without_moving_a_ref(monkeypatch, tmp_path):
    main = gate()["main"]
    calls, tags = [], {}
    tag = "v" + json.loads((ROOT / "package.json").read_text())["version"]
    ref = "refs/tags/" + tag
    def run(*args):
        if args[:2] == ("git", "rev-parse"):
            return SHA
        if args[:2] == ("git", "status"):
            return ""
        calls.append(args)
        if args[:2] == ("gh", "api"):
            if ref in tags:
                raise subprocess.CalledProcessError(1, args)
            tags[ref] = SHA
        return ""
    def read(path):
        assert path == f"/git/matching-refs/tags/{tag}"
        return [{"ref": key} for key in [ref + "0", *tags]]
    def verify(name, sha, published):
        if published:
            if len(calls) == 1 and not verifications:
                verifications.append(name)
                raise TimeoutError("interrupted after tagging")
            if tags[ref] != sha:
                raise ValueError("wrong tag")
        return {"html_url": "https://example.org/validate", "run_attempt": 1}
    verifications = []
    notes = tmp_path / "notes.md"
    monkeypatch.setattr("sys.argv", ["release_gate.py", "--create", "--notes-file", str(notes)])
    main.__globals__.update(run=run, api=read, verify=verify)
    with pytest.raises(FileNotFoundError):
        main()
    assert calls == [] and tags == {}, "a missing text is noticed before there is a tag"
    notes.write_text("What changed for you.", encoding="utf-8")
    with pytest.raises(TimeoutError):
        main()
    main()
    tags[ref] = "b" * 40
    with pytest.raises(ValueError, match="wrong tag"):
        main()
    assert [args[:2] for args in calls] == [("gh", "api"), ("gh", "release")]
    assert calls[1][-4:] == ("--title", f"nicodeen {tag[1:]}", "--notes-file", str(notes.resolve()))
