"""The project probe and the mixed-language gate share package and tool selection."""

import json
from pathlib import Path

import pytest
import test_mutation_gate as checks
from test_project_commands import BOUND_BY_PERMISSIONS, unreadable
from test_sealed_tests import invoke

project = checks.project
forge = checks.forge


def manifest(folder, **data):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "package.json").write_text(json.dumps(data))


def tools(root, *, version="10.1.1", peer=">=2.0.0"):
    plugins = root / "node_modules" / "@stryker-mutator"
    manifest(plugins / "core", version=version, engines={"node": ">=22.0.0"})
    program = plugins / "core/bin/stryker.js"
    program.parent.mkdir(exist_ok=True)
    program.touch()
    manifest(plugins / "vitest-runner", version=version,
             peerDependencies={"vitest": peer, "@stryker-mutator/core": version})
    runner = plugins / "vitest-runner/dist/src/index.js"
    runner.parent.mkdir(parents=True, exist_ok=True)
    runner.touch()


def vitest(target):
    manifest(target / "web", devDependencies={"vitest": "^4"})
    manifest(target / "node_modules/vitest", version="4.1.0")
    (target / "web/fee.ts").write_text("export const fee = (n: number) => n > 10 ? n * 2 : 0;\n")
    (target / "web/fee.test.ts").write_text("// tests stay out of scope\n")
    (target / "package-lock.json").write_text("{}")


def test_probe_selects_the_planned_package_and_reports_prerequisites(forge, tmp_path, monkeypatch):
    monkeypatch.setattr(forge.mutation_plan.shutil, "which", lambda program: program)
    vitest(tmp_path)
    manifest(tmp_path / "other", devDependencies={"jest": "*"})
    (tmp_path / "other/lib.ts").touch()
    (tmp_path / "service.py").touch()
    manifest(tmp_path / "docs/development/old")
    (tmp_path / "docs/development/old/trial.ts").touch()
    manifest(tmp_path / "elsewhere")
    (tmp_path / "elsewhere/.git").touch()
    (tmp_path / "elsewhere/sibling.ts").touch()
    before = set(tmp_path.rglob("*"))
    report = forge.mutation_plan.inspect_project(tmp_path)
    assert {row["package"]: row["status"] for row in report["packages"]} == {
        ".": "ready", "web": "needs-approval", "other": "unsupported"}
    assert not report["ready"] and set(tmp_path.rglob("*")) == before
    files = ["web/fee.test.ts", "web/next.tsx"]
    [web] = forge.mutation_plan.inspect_project(tmp_path, files)["packages"]
    assert web["files"] == ["web/next.tsx"] and web["runner"] == "vitest"
    assert "--allow-download" in web["action"]
    tools(tmp_path, peer=">=5.0.0")
    assert not forge.mutation_plan.inspect_project(tmp_path, files)["ready"]
    tools(tmp_path)
    assert forge.mutation_plan.inspect_project(tmp_path, files)["ready"]


def test_probe_without_installed_vitest_cannot_offer_a_download(forge, capsys, tmp_path):
    manifest(tmp_path, scripts={"test": "vitest run"})
    code, report = invoke(forge, capsys, "mutation-plan", "--target-dir", tmp_path, "--file", "new.ts")
    assert code == 0 and not report["ready"]
    [row] = report["packages"]
    assert row["status"] == "unavailable" and "vitest" in row["action"].lower()
    assert "--allow-download" not in row["action"]
    code, report = invoke(forge, capsys, "mutation-plan", "--target-dir", tmp_path, "--file", "../outside.ts")
    assert code != 0 and "relative" in report["error"]


def test_nearest_runner_takes_precedence_over_workspace_vitest(forge, tmp_path, monkeypatch):
    monkeypatch.setattr(forge.mutation_plan.shutil, "which", lambda program: program)
    manifest(tmp_path, devDependencies={"vitest": "^4"}, scripts={"test": "vitest run"})
    manifest(tmp_path / "node_modules/vitest", version="4.1.0")
    tools(tmp_path)
    manifest(tmp_path / "api", devDependencies={"jest": "*"}, scripts={"test": "jest"})
    manifest(tmp_path / "web", scripts={"test": "vitest run"})
    report = forge.mutation_plan.inspect_project(tmp_path, ["api/fee.ts", "web/fee.ts"])
    api, web = report["packages"]
    assert api["status"] == "unsupported" and api["runner"] == "jest" and api["tool"] is None
    assert web["status"] == "ready" and web["runner"] == "vitest"


def test_mixed_missing_tools_never_silently_pass_on_python(forge, capsys, project, monkeypatch):
    checks.build(forge, capsys, project, checks.STRONG)
    vitest(project.target)
    monkeypatch.setattr(forge.mutation_plan.shutil, "which", lambda program: program)
    code, result = checks.gate(forge, capsys, project)
    assert code == 1 and result["error_code"] == "mutation-download-required", result
    assert "--allow-download" in result["error"] and not (project.planning / checks.RECEIPT).exists()
    code, result = checks.gate(forge, capsys, project, "--estimate", "--allow-download")
    assert code == 0 and result["estimate"] and not result["ready"]
    assert not (project.planning / checks.RECEIPT).exists()


@pytest.fixture
def harness(forge, capsys, project, monkeypatch):
    """Exercise the public gate with the real Python suite. Substitute only the node process boundary."""
    checks.build(forge, capsys, project, checks.STRONG)
    vitest(project.target)
    tools(project.target)
    (project.target / ".gitignore").write_text("node_modules/\n")
    monkeypatch.setattr(forge.mutation_plan.shutil, "which", lambda program: program)

    def read(command, *_):
        assert command == ["node", "--version"]  # local pairs must not touch the registry
        return "v24.0.0"

    # Also works where Windows disables directory symlinks.
    def expose(_target, copy, _packages):
        if not (copy / "node_modules").exists():
            tools(copy)

    monkeypatch.setattr(forge.mutation_stryker, "_read", read)
    monkeypatch.setattr(forge.mutation_stryker, "link_packages", expose)
    settings = {"statuses": ["Survived"] * 5, "returncode": 0, "timed_out": False}
    real = forge.project_copy.run_tests

    def run(command, directory, env, timeout):
        if command[0] != "node":
            return real(command, directory, env, timeout)
        assert directory != project.target / "web"
        assert Path(command[1]).name == "stryker.js"
        config = json.loads((directory / command[3]).read_text())
        files = {"fee.ts": settings["statuses"], **settings.get("other_files", {})}
        assert config["mutate"] == [f"{name}:1-1" for name in sorted(files)]
        assert config["testRunner"] == "vitest"
        assert config["plugins"] == ["@stryker-mutator/vitest-runner"]
        location = {"start": {"line": 1, "column": 1}, "end": {"line": 1, "column": 2}}
        report = {"files": {name: {"mutants": [{"status": status, "location": location,
                                                "mutatorName": "ConditionalExpression"} for status in statuses]}
                            for name, statuses in files.items()}}
        (directory / config["jsonReporter"]["fileName"]).write_text(json.dumps(report))
        return {"returncode": settings["returncode"], "timed_out": settings["timed_out"], "stdout": "", "stderr": ""}

    monkeypatch.setattr(forge.mutation_reports, "run_tests", run)
    return settings


def test_uncovered_file_blocks_a_passing_package_and_finish_rederives_it(forge, capsys, project, harness):
    (project.target / "web/cost.ts").write_text("export const cost = (n: number) => n * 2;\n")
    harness.update(statuses=["Killed"] * 10, other_files={"cost.ts": ["NoCoverage"]})
    code, result = checks.gate(forge, capsys, project)
    assert code == 1 and result["error_code"] == "mutation-untested", result
    package = result["packages"][1]
    assert package["score"] == 0.9091 and package["unmutated"] == []
    assert package["uncovered"] == ["web/cost.ts"]
    assert result["survivors"][0]["status"] == "no_coverage"
    saved = checks.receipt(project)
    assert checks.mutation_gate_error(forge, capsys, project, saved) == "mutation-untested"
    saved["packages"][1]["uncovered"] = []
    assert checks.mutation_gate_error(forge, capsys, project, saved) == "mutation-record-invalid"
    harness["other_files"]["cost.ts"].append("Survived")
    code, result = checks.gate(forge, capsys, project)
    assert code == 0 and result["packages"][1]["uncovered"] == []


def test_python_cannot_mask_a_failing_package_and_finish_rechecks_scores(forge, capsys, project, harness):
    code, result = checks.gate(forge, capsys, project)
    assert code == 1 and result["error_code"] == "mutation-score-low" and result["score"] > 0.6, result
    assert result["packages"][1]["outcome"] == "failed"
    assert {item["path"] for item in result["survivors"]} == {"web/fee.ts"}
    assert checks.mutation_gate_error(forge, capsys, project, checks.receipt(project)) == "mutation-score-low"
    harness["statuses"] = ["Killed"] * 5
    code, result = checks.gate(forge, capsys, project)
    assert code == 0 and result["score"] == 1 and not result["survivors"]
    assert result["stryker"][0]["source"] == "project" and result["tool"] == "python+stryker"
    saved = checks.receipt(project)
    assert len({item["id"] for item in saved["mutants"]}) == len(saved["mutants"])
    assert checks.mutation_gate_error(forge, capsys, project, saved) is None
    saved["packages"][1]["files"] = ["src/labels.py"]
    assert checks.mutation_gate_error(forge, capsys, project, saved) == "mutation-record-invalid"
    saved["packages"][1]["files"] = ["web/fee.ts"]
    (project.target / "web/fee.ts").write_text("export const fee = () => 99;\n")
    assert checks.mutation_gate_error(forge, capsys, project, saved) == "mutation-stale"
    assert (project.target / "package-lock.json").read_text() == "{}"
    assert not list((project.target / "web").glob("*.report.json"))


@pytest.mark.parametrize("status, expected", [
    ({"statuses": ["Ignored", "CompileError"]}, "mutation-untested"),
    ({"returncode": 1}, "mutation-tool-failed"),
    ({"timed_out": True}, "mutation-tool-timeout"),
])
def test_incomplete_tool_results_never_pass(forge, capsys, project, harness, status, expected):
    harness.update(status)
    code, result = checks.gate(forge, capsys, project)
    assert code == 1 and result["error_code"] == expected, result
    if expected == "mutation-untested":
        assert result["packages"][1]["unmutated"] == ["web/fee.ts"]
    else:
        assert result["package"] == "web" and not (project.planning / checks.RECEIPT).exists()


def test_only_the_latest_stable_compatible_pair_is_requested_in_an_isolated_prefix(forge, tmp_path, monkeypatch):
    prefix = tmp_path / "private"
    packages = forge.mutation_plan
    resolver = forge.mutation_stryker
    monkeypatch.setattr(packages.shutil, "which", lambda program: program)

    def release(v, engine=">=22.0.0", vitest=">=2.0.0"):
        return {"version": v, "engines": {"node": engine},
                "peerDependencies": {packages.CORE: v, "vitest": vitest}}

    def read(command, folder, env, timeout):
        assert folder == prefix and command[0] == "npm"
        if command[1] == "view":
            return json.dumps([release("10.0.0"), release("12.0.0", ">=26.0.0"), release("11.0.0", vitest=">=5.0.0"),
                               release("10.2.0-beta.1"), release("10.1.1")])
        assert command[1:4] == ["install", "--prefix", str(prefix)]
        assert {"--no-save", "--package-lock=false", "--engine-strict", "--ignore-scripts"} <= set(command)
        assert command[-3:] == [packages.CORE + "@10.1.1", packages.RUNNER + "@10.1.1", "vitest@4.1.0"]
        tools(folder)
        return ""

    monkeypatch.setattr(resolver, "_read", read)
    modules, core = resolver._download(prefix, {}, 30, "24.0.0", "4.1.0")
    assert core == "10.1.1" and modules == prefix / "node_modules"


@BOUND_BY_PERMISSIONS
def test_preflight_lists_the_packages_beside_a_folder_it_cannot_list(forge, capsys, tmp_path):
    """Its inventory is a hint: it goes on, and names what it did not inspect."""
    vitest(tmp_path)
    (tmp_path / "service.py").write_text("v = 1\n")
    brief = tmp_path / "plan/spec.md"
    brief.parent.mkdir()
    brief.write_text("Handle the rate boundary.\n")
    (tmp_path / "data").mkdir()
    with unreadable(tmp_path / "data"):
        _, result = invoke(forge, capsys, "preflight", "--phase", "plan", "--target-dir", tmp_path, "--file", brief)
    plan = result["mutation_plan"]
    assert [row["package"] for row in plan["packages"]] == [".", "web"] and not plan["ready"], plan
    assert plan["warnings"] == [f"Not inspected: [Errno 13] Permission denied: '{tmp_path / 'data'}'"], plan
    assert plan["warnings"][0] in forge.readable.format_pretty(result)
    # An agent sees a preflight only for what it asks of it, such as this, even where no package was found.
    flight = {"success": True, "preflight": {**result, "mutation_plan": {**plan, "packages": []}}}
    assert forge.agent_view.agent_view(flight)["preflight"]["mutation_plan"]["warnings"] == plan["warnings"]


def test_preflight_narrows_the_brief_to_declared_section_files_before_implementation(forge, capsys, tmp_path):
    vitest(tmp_path)
    manifest(tmp_path / "other", devDependencies={"jest": "*"})
    (tmp_path / "other/unrelated.ts").touch()
    brief = tmp_path / "plan/spec.md"
    sections = brief.parent / "sections"
    sections.mkdir(parents=True)
    brief.write_text("Handle the rate boundary in `web/fee.ts` and `service.py`.\n")
    _, result = invoke(forge, capsys, "preflight", "--phase", "plan", "--target-dir", tmp_path, "--file", brief)
    assert result["mutation_plan"]["scope"] == "planned"
    assert [row["package"] for row in result["mutation_plan"]["packages"]] == [".", "web"]
    section = sections / "section-01-fees.md"
    section.write_text("# Keep service.py callers working\n\n## Owned files\n- web/fee.ts\n")
    _, result = invoke(forge, capsys, "preflight", "--phase", "implement", "--sections-dir", sections,
                       "--target-dir", tmp_path)
    [row] = result["mutation_plan"]["packages"]
    assert row["files"] == ["web/fee.ts"] and row["runner"] == "vitest"
    assert not result["mutation_plan"]["ready"]
