"""Release metadata fails explicitly; native checks retain missing-byte evidence."""
from functools import cache
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tomllib

import pytest

from forge_test_helpers import ROOT, run_raw

sys.path.insert(0, str(ROOT / "tools"))  # Tools import their siblings, as they do when run as scripts.


def tool(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def metadata(tmp_path):
    for name in (".codex-plugin/plugin.json", ".agents/plugins/marketplace.json",
                 ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json", "package.json", "gemini-extension.json",
                 "pyproject.toml"):
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    return tmp_path


@pytest.mark.parametrize("name", [".codex-plugin/plugin.json", ".agents/plugins/marketplace.json"])
@pytest.mark.parametrize("contents", ["{", "[]", '"text"', "7", "null", "{}"])
def test_doctor_reports_bad_codex_metadata_without_traceback(metadata, name, contents):
    (metadata / name).write_text(contents)
    result = run_raw("doctor", "--plugin-root", str(metadata), "--strict")
    assert result.returncode == 1 and "Traceback" not in result.stdout + result.stderr
    report = json.loads(result.stdout)
    assert any(item.get("path") == str(metadata / name) for item in report["findings"])


@pytest.mark.parametrize("name", [".codex-plugin/plugin.json", ".claude-plugin/plugin.json", "package.json",
                                  "gemini-extension.json"])
def test_release_version_check_and_sync_preserve_other_metadata(metadata, name):
    release = tool("sync_release")
    path = metadata / name
    original = json.loads(path.read_text())
    path.write_text(json.dumps({**original, "version": "0.0.1"}))
    before = path.read_bytes()
    assert release.synchronize(metadata, check=True) == [name]
    assert path.read_bytes() == before
    assert release.synchronize(metadata) == [name]
    assert json.loads(path.read_text()) == original
    assert release.synchronize(metadata, check=True) == []


def test_the_first_page_of_the_guides_names_the_release_once(metadata):
    release, page = tool("sync_release"), metadata / "docs7/index.mdx"
    page.parent.mkdir()
    page.write_text("These guides describe nicodeen release 0.0.1.\n")
    assert release.synchronize(metadata, check=True) == release.synchronize(metadata) == ["docs7/index.mdx"]
    assert page.read_text() == f"These guides describe nicodeen release {json.loads((metadata / 'package.json').read_text())['version']}.\n"
    for text in ("", page.read_text() * 2):
        page.write_text(text)
        with pytest.raises(ValueError, match="single release marker"):
            release.synchronize(metadata, check=True)


def test_gemini_extension_is_the_same_plugin_and_adds_nothing_to_a_session():
    extension, plugin = (json.loads((ROOT / name).read_text(encoding="utf-8"))
                         for name in ("gemini-extension.json", ".claude-plugin/plugin.json"))
    # Gemini CLI finds `skills/` by itself. A context file or a server would load into every session.
    assert sorted(extension) == ["description", "name", "version"] and extension["name"] == plugin["name"]
    assert not (ROOT / "GEMINI.md").exists() and not (ROOT / "hooks").exists()


def test_doctor_flags_release_drift(metadata):
    path = metadata / ".claude-plugin/plugin.json"
    content = json.loads(path.read_text()); content["version"] = "0.0.1"
    path.write_text(json.dumps(content))
    result = run_raw("doctor", "--plugin-root", str(metadata), "--strict")
    assert "release-version-drift" in {row["code"] for row in json.loads(result.stdout)["findings"]}


def test_native_smoke_detects_same_version_stale_content_and_missing_references(tmp_path):
    native = tool("native_plugin_smoke")
    source, installed = tmp_path / "source", tmp_path / "installed"
    for directory in (source, installed):
        (directory / "skills/example").mkdir(parents=True)
        (directory / "README.md").write_text("old")
        (directory / "skills/example/SKILL.md").write_text("[reference](references/missing.md)")
    (source / "README.md").write_text("new, same release")
    assert native.mismatches(source, installed, ["README.md"]) == ["README.md"]
    assert native.check_references(installed) == ["skills/example/SKILL.md: references/missing.md"]


# Forge as a word or name part (`zagrosi-forge`, `FORGE_META`), never "forget" or "forged", and every old skill name.
BRAND = re.compile(r"(?i)(?<![a-z])forge(?![a-z])|zagrosi-(forge|project|plan|implement|cleanup|usertest|debug)\b")
# DEC-001: the brand is lowercase except in `NICODEEN_*` markers.
CASED = re.compile(r"(?i)(?<!\w)nicodeen(?!\w)")
# REQ-001's scope: tracked files only. DEC-002 keeps docs/proposals, past release notes and examples/evals but
# its README; release notes still get the casing check.
BRAND_PATHS = ("README.md", "NOTICE.md", "AGENTS.md", ".claude/CLAUDE.md", "context7.json", "package.json", "pyproject.toml",
               "gemini-extension.json", ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json", ".codex-plugin/plugin.json",
               ".agents/plugins/marketplace.json", ".github/workflows", ".github/ISSUE_TEMPLATE",
               ".github/pull_request_template.md", "docs", "skills", "agents", "assets", "examples")
BRAND_KEPT = ("docs/proposals/", "docs/releases.md", "examples/evals/")
# (file or "*", Forge-era span, reason): every other match fails, and every entry must still match.
BRAND_ALLOWED = [
    ("examples/properties/schedule.json", r"scripts/forge/stable_update/update\.py", "DEC-002: runtime path in model mapping"),
    ("examples/properties/driver.py", r"scripts\.forge\.stable_update", "DEC-002: import of runtime updater"),
    ("*", r"Forge-era", "DEC-003: introduces a Forge-era name that still loads"),
    ("*", r"\.forge/[\w./-]*", "DEC-003: Forge-era state directory, still read"),
    ("*", r"FORGE_META", "DEC-003: Forge-era plan marker, still read"),
    ("*", r"forge-progress\.json", "DEC-003: Forge-era progress file, still read"),
    ("*", r"refs/heads/forge/team", "DEC-003: Forge-era team board, still read"),
    ("skills/implement/references/sealed-tests.md", r"refs/forge/sealed/\*", "DEC-003: Forge-era seals, still verified"),
    ("skills/implement/references/review-map.md", r"forge-mutation-results", "DEC-002: kept mutation results kind"),
    ("docs/attestations.md", r"https://github\.com/zagrosi-code/zagrosi-forge/attestations/evidence/v[12]",
     "DEC-002: kept predicate type, which statements name"),
    ("docs/attestations.md", r"scripts/forge/schemas/forge-evidence-v[12]\.schema\.json", "DEC-002: kept schema files"),
    ("docs/intent-blame.md", r"\.git/forge-plans", "DEC-002: kept .git internals for team plans"),
    ("skills/nicodeen/references/hooks.md", r"no-forge-run", "DEC-002: kept error code"),
    ("docs/collaboration.md", r"forge-team-", "DEC-002: kept push alias"),
    ("docs/delivery.md", r"forge-delivery\.json", "DEC-002: kept delivery evidence file"),
    ("docs/project-ledger.md", r"\.zagrosi-project/brief\.json", "DEC-002: kept project state folder"),
    (".github/workflows/validate.yml", r"test_benchmark_forge\.py", "DEC-002: tools/benchmark_forge.py's test"),
    ("AGENTS.md", r"scripts/forge/[\w./*]*", "DEC-002: kept runtime package directory"),
    ("README.md", r"Coming from Forge\?", "migration note: replacing a Forge-era install"),
    ("docs/upgrading.md", r"(?i)(?<![a-z])forge(?![a-z])|zagrosi-(forge|project|plan|implement|cleanup|usertest|debug)\b",
     "migration note: the upgrade guide maps every Forge-era name to its new one"),
    ("docs/collaboration.md", r"A board Forge created|Forge clients halt", "migration note: moving a Forge-era board"),
    (".claude-plugin/marketplace.json", r'"zagrosi-forge": "nicodeen"', "migration note: the marketplace renames the old plugin"),
]


def brand_files():
    listed = subprocess.run(["git", "ls-files", "-z", "--", *BRAND_PATHS], cwd=ROOT, capture_output=True)
    if listed.returncode:
        pytest.skip(f"The brand guard reads tracked files and needs a Git checkout: {listed.stderr.decode().strip()}")
    names = sorted(filter(None, listed.stdout.decode("utf-8").split("\0")))
    assert [path for path in BRAND_PATHS if not any(name == path or name.startswith(path + "/") for name in names)] == []
    for name in names:
        data = (ROOT / name).read_bytes()
        if b"\0" not in data:  # Binary files carry no prose.
            yield name, data


@cache
def brand_scan():
    """Lines naming Forge, an old skill or a capitalised brand outside the allowlist, and the allowlist entries used."""
    allowed = [(scope, re.compile(span)) for scope, span, _ in BRAND_ALLOWED]
    leftovers, used = [], set()
    for name, data in brand_files():
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            leftovers.append(f"{name}: not UTF-8")
            continue
        kept = name.startswith(BRAND_KEPT) and name != "examples/evals/README.md"
        for number, line in enumerate(text.splitlines(), 1):
            rest = "" if kept else line
            for index, (scope, span) in enumerate(allowed):
                if rest and scope in ("*", name):
                    rest, count = span.subn("", rest)
                    used.update([index] if count else [])
            if BRAND.search(rest) or any(found != "nicodeen" for found in CASED.findall(line)):
                leftovers.append(f"{name}:{number}: {line.strip()}")
    return leftovers, used


def test_brand_text_says_nicodeen_outside_cited_forge_era_names():
    assert brand_scan()[0] == []


def test_brand_allowlist_entries_cite_a_decision_and_still_match():
    assert all(re.match(r"(DEC-00[23]|migration note):", reason) for *_, reason in BRAND_ALLOWED)
    assert [entry for index, entry in enumerate(BRAND_ALLOWED) if index not in brand_scan()[1]] == []

def test_brand_manifests_share_one_name_and_description():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    claude = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    assert project["name"] == claude["name"] == "nicodeen"
    assert project["description"] == claude["description"]
