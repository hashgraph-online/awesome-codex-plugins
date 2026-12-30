"""A green CI run alone cannot prove that a release reached the people who use it."""
from hashlib import sha256
import json
import subprocess
from types import SimpleNamespace

import pytest

from forge_test_helpers import ROOT

HERE = "a" * 40


@pytest.fixture
def tool(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    import release_status
    return release_status


@pytest.fixture
def released(tool, monkeypatch):
    """A release that everybody has, as the outside world answers for it. Returns what a test may change, and the report."""
    version = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["version"]
    world = {"main": HERE, "tag": HERE, "release": {"tag_name": f"v{version}", "published_at": "2026-12-24", "draft": False, "prerelease": False, "html_url": "release"},
             "npm": {"name": "nicodeen", "version": version, "dist": {"integrity": "sha512"}}, "guide": f"These guides describe nicodeen release {version}."}

    def api(path):
        if path.startswith("/releases/"):
            if isinstance(world["release"], str):
                raise subprocess.CalledProcessError(1, "gh", output=world["release"])
            return world["release"]
        return {"sha": world["main" if path == "/commits/main" else "tag"]}

    monkeypatch.setattr(tool, "run", lambda *args: HERE)
    monkeypatch.setattr(tool, "api", api)
    monkeypatch.setattr(tool, "validated", lambda sha: {"html_url": "green"})
    monkeypatch.setattr(tool, "_text", lambda url: json.dumps(world["npm"]) if "npmjs" in url else world["guide"])
    monkeypatch.setattr(tool.common, "release_files", lambda commit, folder: ({version}, {"SKILL.md": sha256(b"released").digest()}))

    def states(**roots):
        args = SimpleNamespace(**{"context7": None, "codex_root": None, "claude_root": None} | roots)
        world["checks"] = tool.inspect(args)["checks"]
        return {name: row["state"] for name, row in world["checks"].items()}
    return world, states


def test_everything_has_to_be_verified_and_one_outage_hides_nothing_else(tool):
    checks = {name: lambda: "evidence" for name in tool.SURFACES}
    assert tool.collect(checks)["complete"]
    for name in tool.SURFACES:
        assert not tool.collect(checks | {name: lambda: None})["complete"]
    checks["npm"] = lambda: (_ for _ in ()).throw(OSError("offline"))
    report = tool.collect(checks)
    assert not report["complete"] and report["checks"]["npm"]["state"] == "unavailable"
    assert report["checks"]["docs7"]["state"] == "verified"


@pytest.mark.parametrize(("surface", "part", "change"), [
    ("main", "main", "b" * 40), ("github", "tag", "b" * 40), ("github", "release", {"draft": True}), ("github", "release", {"prerelease": True}),
    ("github", "release", {"tag_name": "v0.0.1"}), ("github", "release", '{"message": "Not Found", "status": "404"}'), ("npm", "npm", {"version": "0.0.1"}), ("npm", "npm", {"dist": {"integrity": ""}}),
    ("docs7", "guide", "These guides describe nicodeen release 0.0.1.")])
def test_what_is_not_this_release_is_pending(released, surface, part, change):
    world, states = released
    assert states()[surface] == "verified"
    world[part] = world[part] | change if isinstance(change, dict) else change
    assert states()[surface] == "pending"


def test_a_look_that_fails_says_what_was_answered(released):
    world, states = released
    world["release"] = '{"message": "Bad credentials", "status": "401"}'
    assert states()["github"] == "unavailable" and "Bad credentials" in world["checks"]["github"]["error"]


def test_an_installation_is_compared_file_by_file_and_never_with_this_checkout(released, monkeypatch, tmp_path):
    world, states = released
    copy = tmp_path / world["npm"]["version"]
    copy.mkdir()
    (copy / "SKILL.md").write_bytes(b"released")
    assert states(codex_root=str(copy))["codex"] == "verified" and states()["claude"] == "pending"
    (copy / "SKILL.md").write_bytes(b"changed")
    assert states(codex_root=str(copy))["codex"] == "unavailable"
    monkeypatch.chdir(ROOT)
    monkeypatch.setattr("release_status.common.verify_package", lambda root, release: None)  # The checkout has every file of its own.
    assert [states(claude_root=root)["claude"] for root in ("", ".", str(ROOT))] == ["unavailable"] * 3


def test_an_excerpt_must_name_this_release_and_come_from_the_guide(tool, tmp_path):
    path = tmp_path / "context.json"
    data = {"library": "/zagrosi-code/nicodeen", "text": "These guides describe nicodeen release 0.12.0. Compare it.", "source": "https://github.com/zagrosi-code/nicodeen/blob/main/docs7/index.mdx"}
    path.write_text(json.dumps(data))
    assert tool.indexed(path, "0.12.0")
    for change in ({"text": "nicodeen release 0.12.01"}, {"text": "nicodeen release 0.12.0.1"}, {"text": "nicodeen release 0.12.0-rc.1"}, {"source": "https://example.org"}, {"library": "/other/nicodeen"}):
        path.write_text(json.dumps(data | change))
        assert not tool.indexed(path, "0.12.0")


def test_market_requires_both_the_listing_and_host_version(tool):
    def read(path):
        return json.loads((ROOT / path).read_text(encoding="utf-8"))
    for host in ("codex", "claude"):
        assert tool.market(host, read("package.json")["version"], read)
        assert not tool.market(host, "0.0.1", read)
        assert not tool.market(host, "0.0.1", lambda _: {"plugins": []})


def test_the_guide_that_is_asked_for_names_the_release_and_answers_a_named_client(tool, monkeypatch):
    version = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["version"]
    assert tool._mentions((ROOT / "docs7/index.mdx").read_text(encoding="utf-8"), version)
    asked = []

    def answer(request, timeout):
        asked.append(request)
        raise OSError("offline")

    monkeypatch.setattr(tool, "urlopen", answer)
    with pytest.raises(OSError, match="offline"):
        tool._text(tool.DOCS)
    assert asked[0].full_url == tool.DOCS and "Python" not in asked[0].get_header("User-agent", "Python")
