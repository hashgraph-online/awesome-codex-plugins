"""Both hosts use the same declared package and portable workflow runtime."""

import json
import os
from pathlib import Path
import shutil
import sys

import pytest

from forge_test_helpers import CLI_TIMEOUT_SECONDS, ROOT, run_process
from test_compact_plan import SECTION, make_plan

MANIFEST = ".codex-plugin/package-files.json"
CLAUDE_FILES = {f".claude-plugin/{name}.json" for name in ("plugin", "marketplace")}


@pytest.fixture
def package(tmp_path):
    package = tmp_path / "plugin cache with spaces"
    members = json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))
    assert CLAUDE_FILES <= set(members)
    for name in members:
        destination = package / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, destination)
    return package


def run(command, cwd, *, success=True, timeout=CLI_TIMEOUT_SECONDS):
    result = run_process(command, cwd=cwd, timeout=timeout)
    assert (result.returncode == 0) is success, result.stdout + result.stderr
    assert "Traceback" not in result.stderr and not result.stdout.startswith("Traceback")
    return json.loads(result.stdout)


def helper(package, *args):
    return [sys.executable, str(package / "scripts/zagrosi_skills.py"), *map(str, args)]


def returned(package, command):
    """Returned argv carry the prefix hosts pre-approve; run them with this interpreter."""
    assert command[:2] == ["python" if os.name == "nt" else "python3", helper(package)[1]]
    return [sys.executable, *command[1:]]


@pytest.mark.parametrize("name", ["plugin", "marketplace"])
@pytest.mark.parametrize("contents", [None, "{", "[]", '"not an object"'])
def test_doctor_reports_missing_or_invalid_claude_metadata(package, name, contents):
    path = package / ".claude-plugin" / f"{name}.json"
    if contents is None:
        path.unlink()
    else:
        path.write_text(contents, encoding="utf-8")
    result = run(helper(package, "doctor", "--plugin-root", package, "--strict"), package, success=False)
    code = "missing-package-file" if contents is None else f"invalid-claude-{name}-json"
    assert any(item["code"] == code and Path(item["path"]) == path for item in result["findings"])


@pytest.mark.parametrize("name,change,code", [
    ("plugin", {"name": "other"}, "claude-plugin-name"),
    ("plugin", {"skills": "./other-skills/"}, "claude-skill-root"),
    ("marketplace", {"name": "other"}, "claude-marketplace-name"),
    ("marketplace", {"plugins": []}, "claude-marketplace-plugin"),
    ("marketplace", {"plugins": [{"name": "nicodeen", "source": "./other"}]}, "claude-marketplace-source"),
])
def test_doctor_rejects_claude_metadata_that_cannot_load_shared_skills(package, name, change, code):
    path = package / ".claude-plugin" / f"{name}.json"
    metadata = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**metadata, **change}), encoding="utf-8")
    result = run(helper(package, "doctor", "--plugin-root", package, "--strict"), package, success=False)
    assert code in {item["code"] for item in result["findings"]}


def test_release_check_validates_both_claude_files(package):
    for name in CLAUDE_FILES:
        (package / name).write_text("{", encoding="utf-8")
    result = run(helper(package, "release-check", "--plugin-root", package), package, success=False)
    assert {"validate-claude-plugin", "validate-claude-marketplace"} <= set(result["failed_checks"])


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
def test_copied_package_runs_shared_workflows_and_resumes(package, tmp_path, depth):
    target = tmp_path / "separate target with spaces"
    target.mkdir()
    # Standard and deep plans in Git seal acceptance tests by default; lean plans never do.
    sealing = depth != "lean"
    if sealing:
        (target / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
        assert run_process(["git", "init", "-q"], cwd=target).returncode == 0
    project = target / "project planning"
    setup = run(helper(package, "project-setup", "--brief", "REQ-001: Trim label edges; preserve internal whitespace and case.",
                       "--planning-dir", project, "--depth", depth), target)
    assert setup["depth_mode"] == depth
    assert Path(setup["initial_file"]).is_file()
    planning = project / "01-normalize"
    planning.mkdir()
    spec = planning / "spec.md"
    spec.write_text("REQ-001: Strip label edge whitespace; preserve internal whitespace and case.\n", encoding="utf-8")
    original_spec = spec.read_bytes()
    plan = run(helper(package, "plan-setup", "--file", spec, "--plugin-root", package,
                      "--target-dir", target, "--depth", depth), target)
    assert plan["depth_mode"] == depth and plan["scaffold"]["created"]
    assert plan["sealed_tests"]["policy"] == ("required" if sealing else "off")

    # Supply a reviewed contract in place of the generated unfinished draft.
    shutil.rmtree(planning / "sections")
    make_plan(planning, depth)
    test_command = "python -m unittest discover -s tests"
    for path in (planning / "sections").glob("*.md"):
        path.write_text(path.read_text(encoding="utf-8").replace("uv run pytest tests/test_labels.py", test_command), encoding="utf-8")
    section = planning / "sections" / f"{SECTION}.md"
    compatibility = {"version": 1, "mode": "required", "source_paths": ["src/labels.py"],
                     "check_paths": ["tests/test_labels_compatibility.py"],
                     "check_provenance": {"source": "writer", "author": "Copied-package fixture author"}}
    section.write_text(section.read_text(encoding="utf-8").replace(
        "tests/test_labels.py\n", "tests/test_labels.py\ntests/test_labels_compatibility.py\n",
    ) + "\n## Compatibility\n```json\n" + json.dumps(compatibility) + "\n```\n", encoding="utf-8")
    for name in ("src", "tests"):
        (target / name).mkdir()
    source = target / "src/labels.py"
    source.write_text("def normalize(value):\n    return value\n", encoding="utf-8")
    (target / "tests/test_labels.py").write_text(
        "import unittest\nfrom src.labels import normalize\n\n"
        "class LabelTests(unittest.TestCase):\n"
        "    def test_trim_edges(self):\n"
        "        self.assertEqual(normalize(' Ada  Lovelace '), 'Ada  Lovelace')\n", encoding="utf-8")
    (target / "tests/test_labels_compatibility.py").write_text(
        "import unittest\nfrom src.labels import normalize\n\n"
        "class CallerTests(unittest.TestCase):\n"
        "    def test_preserved_string_calls(self):\n"
        "        for value in ('Ada  Lovelace', 'aDA', ''):\n"
        "            with self.subTest(value=value):\n"
        "                self.assertEqual(normalize(value=value), value)\n", encoding="utf-8")

    def follow(command):
        return run(returned(package, command), target)

    def forge(command, *args):
        return run(helper(package, *command.split(), "--planning-dir", planning, "--target-dir", target, *args), target)

    test_argv = [sys.executable, "-m", "unittest", "discover", "-s", "tests"]
    if sealing:
        # Commit the starting code so the seal's base is a real commit.
        identity = ["-c", "user.email=t@example.com", "-c", "user.name=T", "-c", "commit.gpgsign=false"]
        for command in (["add", "-A"], [*identity, "commit", "-qm", "base"]):
            assert run_process(["git", *command], cwd=target).returncode == 0
        stage = tmp_path / "author stage"
        (stage / "tests/sealed").mkdir(parents=True)
        (stage / "tests/sealed/test_labels_sealed.py").write_text(
            "import unittest\nfrom src.labels import normalize\n\n"
            "class SealedLabels(unittest.TestCase):\n"
            "    def test_edges_and_case(self):  # nicodeen-req: REQ-001\n"
            "        self.assertEqual(normalize('  aDA  b '), 'aDA  b')\n", encoding="utf-8")
        sealed_argv = [sys.executable, "-m", "unittest", "discover", "-s", "tests/sealed"]
        seal = forge("sealed-tests seal", "--from", stage, "--author", "fixture:author", "--", *sealed_argv)
        assert seal["tests"] == 1 and seal["tests_per_requirement"] == {"REQ-001": 1} and not stage.exists()
    follow(plan["commands"]["verify_plan"])
    entry = follow(plan["commands"]["implement_after_pass"])
    assert entry["next_section"] == SECTION
    compatibility_argv = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_labels_compatibility.py"]
    baseline_command = entry["commands"]["verify_baseline"]
    baseline = follow([*baseline_command[:baseline_command.index("--") + 1], *compatibility_argv])
    assert baseline["outcome"] == "passed"
    # The new test fails first: the captured red run its green reruns.
    red = run(helper(package, "implement-verify", "--planning-dir", planning, "--target-dir", target,
                     "--section", SECTION, "--", *test_argv), target, success=False)
    assert red["outcome"] == "failed"
    source.write_text("def normalize(value):\n    return value.strip()\n", encoding="utf-8")
    candidate = run(helper(package, "implement-verify", "--planning-dir", planning, "--target-dir", target,
                           "--section", SECTION, "--stage", "candidate", "--", *compatibility_argv), target)
    assert candidate["outcome"] == "passed"
    verified = run(helper(package, "implement-verify", "--planning-dir", planning, "--target-dir", target,
                          "--section", SECTION, "--integration", "--", *test_argv), target)
    assert verified["outcome"] == "passed"
    values = {"<review-status>": "pass", "<verification>": test_command, "<changed-file>": "src/labels.py",
              "<model>": "claude-opus-5-5", "<review-model>": "host default"}
    record_command = [values.get(value, value) for value in entry["commands"]["record"]]
    record = follow(record_command)
    assert record["recorded"] is True
    pair = record["record"]["compatibility"]
    assert pair["baseline"]["outcome"] == pair["candidate"]["outcome"] == "passed"
    assert pair["baseline"]["checks"] == pair["candidate"]["checks"]
    assert pair["baseline"]["command"] == pair["candidate"]["command"] == compatibility_argv
    assert pair["baseline"]["protected_source"] != pair["candidate"]["protected_source"]
    if sealing:
        # Finish order: reveal, sealed run, integration capture, then the mutation gate.
        assert forge("sealed-tests reveal")["files"] == ["tests/sealed/__init__.py", "tests/sealed/test_labels_sealed.py"]
        assert forge("sealed-tests run")["outcome"] == "passed"
        assert forge("implement-verify", "--", *test_argv)["outcome"] == "passed"
        mutation = forge("mutation-gate", "--", *test_argv)
        assert mutation["outcome"] == "unscored" and set(mutation["counts"]) == {"killed"}
    final = follow(record["commands"]["postflight"])
    gates = {gate["name"] for gate in final["gates"] if gate["success"]}
    assert {"sealed-tests", "mutation-score"} <= gates if sealing else not {"sealed-tests", "mutation-score"} & gates
    resumed = run(helper(package, "status", "--path", planning), target)
    assert resumed["remaining_sections"] == []
    assert spec.read_bytes() == original_spec
    assert not (package / "project planning").exists()


def test_copied_package_runs_state_first_workflow(package, tmp_path):
    target = tmp_path / "state target with spaces"
    planning = target / ".planning"
    for path in (planning, target / "src", target / "tests"):
        path.mkdir(parents=True)
    spec = planning / "spec.md"
    spec.write_text("# Labels\n\nTrim label edges; keep internal spaces and case.\n", encoding="utf-8")
    source = target / "src/labels.py"
    source.write_text("def normalize(value):\n    return value\n", encoding="utf-8")
    (target / "tests/test_labels.py").write_text(
        "import unittest\nfrom src.labels import normalize\n\n"
        "class LabelTests(unittest.TestCase):\n"
        "    def test_trim_edges(self):\n"
        "        self.assertEqual(normalize(' Ada  Lovelace '), 'Ada  Lovelace')\n", encoding="utf-8")
    setup = helper(package, "plan-setup", "--file", spec, "--target-dir", target, "--state-first")
    draft = run(setup, target, success=False)
    assert draft["created"] == ["plan.md", "status.json", "notes.md"]
    (planning / "plan.md").write_text(
        "# Plan: labels\n\n## Goal\nTrim label edges.\n\n## Acceptance\n- Internal spaces and case stay.\n\n"
        "## Sections\n| Section | Files | Done when |\n|---|---|---|\n"
        "| section-01-trim | src/labels.py | `python -m unittest discover -s tests` passes |\n"
        "| section-02-docs | README.md | README shows trimming |\n", encoding="utf-8")
    plan = run(setup, target)
    suite = [sys.executable, "-m", "unittest", "discover", "-s", "tests"]

    def follow(command, values):
        argv = [values.get(value, value) for value in returned(package, command)]
        if "<check>" in values:
            argv = argv[:argv.index("--") + 1] + values["<check>"]
        return run(argv, target)

    follow(plan["commands"]["start"], {})
    source.write_text("def normalize(value):\n    return value.strip()\n", encoding="utf-8")
    note = "Trimmed with str.strip; the user wants case kept."
    done = follow(plan["commands"]["done"], {"<what changed, decisions, next step>": note, "<check>": suite})
    assert done["entry"]["files"] == ["src/labels.py"] and done["next_section"] == "section-02-docs"

    resumed = run(helper(package, "status", "--path", planning), target)
    assert [item["state"] for item in resumed["sections"]] == ["done", "pending"]
    assert resumed["notes"][-1]["text"] == note and resumed["last_verification"]["fresh"] is True
    pretty = run_process(helper(package, "status", "--path", planning, "--pretty"), cwd=target).stdout
    assert all(text in pretty for text in ("Goal: Trim label edges.", "section-01-trim: done", note))
    (target / "README.md").write_text("Labels are trimmed.\n", encoding="utf-8")
    run(helper(package, "implement-progress", "--planning-dir", planning, "--section", "section-02-docs",
               "--stage", "done", "--notes", "Documented trimming."), target)
    finish = follow(resumed["commands"]["finish"], {"<check>": suite})
    assert finish["final"]["outcome"] == "passed" and finish["postflight"]["success"]
    assert run(helper(package, "postflight", "--phase", "implement", "--planning-dir", planning), target)["success"]
    assert not (package / ".planning").exists() and not (target / "sections").exists()


def test_copied_package_preserves_codex_configuration_and_is_idempotent(package, tmp_path):
    config = tmp_path / "codex home with spaces" / "config.toml"
    config.parent.mkdir()
    unrelated = b'# keep user settings\r\n[plugins."other@example"]\r\nenabled = true\r\n'
    config.write_bytes(unrelated)
    command = helper(package, "install", "--plugin-root", package, "--config", config, "--no-verify-codex")
    installed = run(command, tmp_path)
    assert unrelated in config.read_bytes()
    cache = Path(installed["cache"]["path"])
    for name in [*CLAUDE_FILES, ".codex-plugin/plugin.json", ".agents/plugins/marketplace.json",
                 *(path.relative_to(package).as_posix() for path in (package / "skills").glob("*/SKILL.md"))]:
        assert (cache / name).read_bytes() == (package / name).read_bytes()
    before = config.read_bytes()
    assert run(command, tmp_path)["changed"] is False
    assert config.read_bytes() == before
    assert run(helper(cache, "doctor", "--plugin-root", cache, "--strict"), tmp_path)["success"]


def test_package_inventory_admits_only_staged_claude_files(tmp_path):
    root = tmp_path / "package source with spaces"
    root.mkdir()
    run_process(["git", "init", str(root)], timeout=30).check_returncode()
    (root / ".codex-plugin").mkdir()
    (root / MANIFEST).write_text("[]\n", encoding="utf-8")
    (root / ".claude-plugin").mkdir()
    for name in [*CLAUDE_FILES, ".claude-plugin/local-settings.json"]:
        (root / name).write_text("{}\n", encoding="utf-8")
    run_process(["git", "add", MANIFEST, *sorted(CLAUDE_FILES)], cwd=root, timeout=30).check_returncode()
    command = [sys.executable, str(ROOT / "tools/update_package_manifest.py"), "--root", str(root)]
    run_process(command, timeout=30).check_returncode()
    assert set(json.loads((root / MANIFEST).read_text(encoding="utf-8"))) == {MANIFEST, *CLAUDE_FILES}
    run_process([*command, "--check"], timeout=30).check_returncode()
