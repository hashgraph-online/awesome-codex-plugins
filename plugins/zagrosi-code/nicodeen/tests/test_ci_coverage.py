"""Check full PR coverage on Linux and exhaustive release coverage on every supported runtime."""
from collections import Counter
from functools import cache
import json
import os
import re
import shlex
import subprocess
import sys

import pytest

from forge_test_helpers import ROOT

WORKFLOW = ROOT / ".github/workflows/validate.yml"
MATRIX = ROOT / "tools/ci_matrix.py"
# Modules that only Linux can run; a step that only a Linux shard runs lists them.
LINUX_ONLY: dict[str, str] = {}
# Modules that cannot run on Windows; macOS and Linux run them in POSIX_STEP.
_SEALED_POSIX = ("Sealed acceptance tests: they run python3, split Codex hook commands as POSIX shells do and make "
                 "symbolic links, and a sealed test never gains a Windows skip.")
POSIX_ONLY: dict[str, str] = {
    "tests/sealed_briefs/test_rule_briefs_helper_sealed.py": _SEALED_POSIX,
    "tests/sealed_briefs/test_rule_briefs_sealed.py": _SEALED_POSIX,
}
NATIVE = "tests/test_native_process.py"
NATIVE_STEP = "Check native processes"
NATIVE_CONDITION = "contains(matrix.suites, 'native')"
POSIX_CONDITION = "contains(matrix.suites, 'posix')"
POSIX_STEP = "Check POSIX-only modules"
RUNNER_OS = {"ubuntu-latest": "Linux", "macos-latest": "macOS", "windows-latest": "Windows"}
REPORTING = ("--durations=20", "--durations-min=1")
# Scheduling options never narrow the selection; each accepts only its vetted value.
SCHEDULING = {"-n": "auto", "--dist": "loadgroup"}
CONDITION = re.compile(r"(runner\.os == 'Linux' && )?contains\(matrix\.suites, '([a-z0-9-]+)'\)")
COMPATIBILITY_PREFIX = "python -m pytest -q"
CHECKS_PREFIX = "uv run --with pytest python -m pytest -q"
# The modules a step can select: test_*.py, at most one folder below tests/.
MODULE = re.compile(r"tests/(?:[A-Za-z0-9_]+/)?test_[A-Za-z0-9_]+\.py")


def job_names(text):
    return re.findall(r"^  ([A-Za-z0-9_-]+):\n", text.split("\njobs:\n", 1)[1], re.M)


def job(text, name):
    """Slice one top-level job, ending before the next job or at the end of the workflow."""
    return re.split(r"^  (?=\S)", text.split(f"\n  {name}:\n", 1)[1], maxsplit=1, flags=re.M)[0]


def job_steps(text):
    """The job's steps, without comment lines."""
    steps = re.sub(r"^ *#.*\n", "", text.split("    steps:\n", 1)[1], flags=re.M)
    return re.split(r"^      - ", steps, flags=re.M)[1:]


def pytest_steps(text, prefix):
    """Map each named pytest step to its condition and literal module selectors."""
    steps = {}
    for step in job_steps(text):
        if "pytest" not in step or "pip install" in step:
            continue
        lines = step.rstrip().splitlines()
        assert lines[0].startswith("name: "), "Name every pytest step"
        name = lines[0].removeprefix("name: ")
        condition = lines.pop(1).removeprefix("        if: ") if lines[1].startswith("        if: ") else None
        assert len(lines) == 2 and lines[1].startswith("        run: "), (
            f"{name}: preserve the condition and single-line command")
        assert name not in steps, f"{name}: duplicate pytest step"
        steps[name] = condition, pytest_selectors(name, lines[1].removeprefix("        run: "), prefix)
    return steps


def pytest_selectors(name, command, prefix):
    assert command == prefix or command.startswith(prefix + " "), f"{name}: expected command prefix {prefix!r}"
    try:
        arguments = iter(shlex.split(command[len(prefix):]))
    except ValueError as error:
        raise AssertionError(f"{name}: malformed command quoting: {error}") from error
    options, selectors = Counter(), []
    for argument in arguments:
        if argument in SCHEDULING:
            assert next(arguments, None) == SCHEDULING[argument], f"{name}: {argument} accepts only {SCHEDULING[argument]}"
            options[argument] += 1
        elif argument in REPORTING:
            options[argument] += 1
        else:
            selectors.append(argument)
    assert all(count == 1 for count in options.values()), f"{name}: pass each option once"
    assert ("-n" in options) == ("--dist" in options), f"{name}: parallel runs must keep xdist groups"
    assert sum(argument in options for argument in REPORTING) in (0, 2), (
        f"{name}: use the exact reporting pair once each")
    assert all(map(MODULE.fullmatch, selectors)), f"{name}: unsupported pytest argument; select whole test modules literally"
    return selectors


@cache
def matrix_rows(event):
    """Execute the same producer as checks, including the single-line GitHub output format."""
    result = subprocess.run([sys.executable, str(MATRIX)], cwd=MATRIX.parent.parent,
                            env={**os.environ, "GITHUB_EVENT_NAME": event},
                            text=True, capture_output=True, check=True, timeout=30)
    line, = result.stdout.splitlines()
    assert line.startswith("matrix=")
    matrix = json.loads(line.removeprefix("matrix="))
    assert matrix.keys() == {"include"}
    return matrix["include"]


def scheduled_modules(steps, rows, expected_runners):
    assert Counter((row["os"], row["python"]) for row in rows) == expected_runners, "Lose no shard or runtime"
    selected = {key: Counter() for key in expected_runners}
    for row in rows:
        suites = row["suites"]
        # contains() on a string would match substrings. Keep whole, distinct names.
        assert isinstance(suites, list) and suites and len(set(suites)) == len(suites), row
        running = set()
        for condition, selectors in steps.values():
            match = CONDITION.fullmatch(condition or "")
            assert match and selectors, f"Expected a named suite with explicit modules: {condition!r}"
            linux_only, suite = match.groups()
            if suite in suites and (not linux_only or row["os"] == "ubuntu-latest"):
                running.add(suite)
                selected[row["os"], row["python"]].update(selectors)
        assert running == set(suites), f"No pytest step for {set(suites) - running}"
    return selected


def test_matrix_drives_compatibility():
    text = WORKFLOW.read_text()
    assert "on:\n  pull_request:\n  push:\n    branches: [main]\n" in text
    assert "  workflow_dispatch:\n" in text, "Keep the full release matrix available before merge"
    checks = job(text, "checks")
    assert "    outputs:\n      matrix: ${{ steps.schedule.outputs.matrix }}\n" in checks
    assert [step.splitlines()[1:] for step in job_steps(checks) if "ci_matrix.py" in step] == [
        ["        id: schedule", '        run: python tools/ci_matrix.py >> "$GITHUB_OUTPUT"']]
    compatibility = job(text, "compatibility")
    assert "    strategy:\n      fail-fast: false\n      matrix: ${{ fromJSON(needs.checks.outputs.matrix) }}\n" in compatibility


def test_held_pages_use_one_browser_at_a_time():
    """The page clock and slowdown tests need an otherwise idle browser runner."""
    module = "tests/test_held_page.py"
    step, = (item for item in job_steps(job(WORKFLOW.read_text(), "compatibility")) if module in item)
    command = step.split("run: ", 1)[1].strip()
    assert pytest_selectors("Held pages", command, COMPATIBILITY_PREFIX) == [module]
    assert "-n" not in shlex.split(command)


def test_every_test_module_runs_once_on_each_platform():
    text = WORKFLOW.read_text()
    assert pytest_steps(job(text, "checks"), CHECKS_PREFIX) == {"Check CI coverage": (None, ["tests/test_ci_coverage.py"])}, (
        "checks runs this module and no other, so a shard that drops it still fails")
    others = [name for name in job_names(text) if name not in ("checks", "compatibility") and "pytest" in job(text, name)]
    assert not others, "Only the compatibility shards run the suite, or a module runs twice on one Python"
    assert "continue-on-error" not in text and "PYTEST_ADDOPTS" not in text, "A test run could fail or narrow unseen"
    compatibility = job(text, "compatibility")
    assert dict(re.findall(r"^    ([a-z-]+):(.*)$", compatibility, re.M)) == {
        "name": " compatibility (${{ matrix.os }}, ${{ matrix.python }}, ${{ join(matrix.suites, ' + ') }})",
        "needs": " checks", "timeout-minutes": " 30", "strategy": "", "runs-on": " ${{ matrix.os }}", "steps": ""}, (
        "Shards run as their rows say, so the job takes no `if` or `env`; near the limit, add a shard and keep the limit")
    steps = pytest_steps(compatibility, COMPATIBILITY_PREFIX)
    assert steps[NATIVE_STEP] == (NATIVE_CONDITION, [NATIVE]), "Native process coverage must select its test module exactly once"
    modules = all_modules()
    condition, selectors = steps[POSIX_STEP]
    assert (condition, sorted(selectors)) == (POSIX_CONDITION, sorted(POSIX_ONLY)), (
        "macOS and Linux run POSIX-only modules in their step")
    expected = {("ubuntu-latest", "3.11"): 4, ("ubuntu-latest", "3.12"): 4, ("ubuntu-latest", "3.x"): 4,
                ("macos-latest", "3.12"): 9, ("windows-latest", "3.12"): 16}
    assert matrix_rows("workflow_dispatch") == matrix_rows("push"), "Manual runs must use the release matrix"
    selected = scheduled_modules(steps, matrix_rows("push"), expected)
    excused = {"Linux": set(), "macOS": {*LINUX_ONLY}, "Windows": {*LINUX_ONLY, *POSIX_ONLY, NATIVE}}
    for (system, python), counts in selected.items():
        platform = RUNNER_OS[system]
        assert counts.keys() == modules - excused[platform], (
            f"Run every module on {platform} {python}; LINUX_ONLY and POSIX_ONLY explain the ones macOS or Windows cannot run")
        assert set(counts.values()) == {1}, f"Run each module once per platform and Python, not twice on {platform} {python}"


def all_modules():
    # Test packages such as tests/sealed_rules count too: pytest collects both name patterns from tests/.
    modules = {path.relative_to(ROOT).as_posix()
               for pattern in ("test_*.py", "*_test.py") for path in (ROOT / "tests").rglob(pattern)}
    assert all(map(MODULE.fullmatch, modules)), "Name every module test_*.py, at most one folder below tests/"
    assert len({module.rsplit("/", 1)[1] for module in modules}) == len(modules), (
        "Give every module its own file name: pytest cannot import two of one name, and no job collects the whole suite")
    assert LINUX_ONLY.keys() <= modules and all(reason.strip() for reason in LINUX_ONLY.values()), (
        "LINUX_ONLY names existing modules with a reason")
    assert POSIX_ONLY.keys() <= modules - LINUX_ONLY.keys(), "POSIX_ONLY names existing modules outside LINUX_ONLY"
    assert all(reason.strip() for reason in POSIX_ONLY.values()), "POSIX_ONLY gives each module a reason"
    return modules


def test_pr_covers_every_module_and_platform_smokes():
    steps = pytest_steps(job(WORKFLOW.read_text(), "compatibility"), COMPATIBILITY_PREFIX)
    expected = {("ubuntu-latest", "3.11"): 1, ("ubuntu-latest", "3.12"): 10, ("ubuntu-latest", "3.x"): 1,
                ("macos-latest", "3.12"): 2, ("windows-latest", "3.12"): 5}
    selected = scheduled_modules(steps, matrix_rows("pull_request"), expected)
    assert selected["ubuntu-latest", "3.12"] == Counter(all_modules()), "Run every module once on PRs"
    # Pin the checks off the primary platform, even if a file moves between shards.
    platform = Counter(f"tests/test_{name}.py" for name in (
        "providers", "automatic_updates", "stable_update", "helper_termination",
        "lock_files", "throwaway", "install_config_safety", "repository_paths", "native_host_selection", "design_kit",
        "undo", "lost_files", "finish_check", "hook_calls", "handover", "parallel_workers", "policy", "questions", "answers", "headless",
        "overnight_start", "overnight_run", "overnight_units", "overnight_tree", "overnight_branch", "overnight_guard",
        "overnight_report", "overnight_guide"))
    windows = Counter(f"tests/test_{name}.py" for name in (
        "attestation_records", "verification_history", "rule_briefs", "workflow_efficiency"))
    aliases = Counter(f"tests/test_{name}.py" for name in (
        "guard_answers", "guard_binary_commit", "guard_checkouts", "guard_delete", "guard_install", "guard_push", "guard_secrets", "guard_shell",
        "guard_shell_state", "guard_tamper", "guard_time", "guard_wipe_data",
        "certificates", "external_plans", "review_packet", "detached_recording", "routing", "runtime_binding"))
    assert selected["windows-latest", "3.12"] == platform + windows
    assert selected["macos-latest", "3.12"] == platform + aliases + Counter([NATIVE])
    runtime = Counter(f"tests/test_{name}.py" for name in (
        "runtime_loading", "runtime_performance", "typescript_contract", "cross_host_resume",
        "installation_contract", "compatibility_checks"))
    for python in ("3.11", "3.x"):
        assert selected["ubuntu-latest", python] == runtime


def test_jobs_are_bounded_and_superseded_pull_requests_cancel():
    text = WORKFLOW.read_text()
    jobs = job_names(text)
    assert jobs == ["checks", "compatibility", "native-plugins", "validate"]
    for name in jobs:
        assert re.search(r"^    timeout-minutes: \d+$", job(text, name), re.M), f"{name} needs timeout-minutes"
    assert ("concurrency:\n"
            "  group: ${{ github.workflow }}-${{ github.event.pull_request.number || github.run_id }}\n"
            "  cancel-in-progress: ${{ github.event_name == 'pull_request' }}\n") in text


def test_validate_gate_needs_every_job():
    """Branch protection requires only `validate`, so it needs every other job and fails unless each passed. It runs
    after a failure or cancellation too: GitHub counts a skipped required check as passing."""
    text = WORKFLOW.read_text()
    others = [name for name in job_names(text) if name != "validate"]
    gate = job(text, "validate")
    assert re.findall(r"^    needs: \[(.*)\]$", gate, re.M) == [", ".join(others)]
    assert re.findall(r"^    if: (.*)$", gate, re.M) == ["always()"]
    step, = job_steps(gate)
    assert "          NEEDS: ${{ toJSON(needs) }}\n" in step
    lines = step.splitlines()
    start = lines.index("          python3 - <<'EOF'") + 1
    script = "\n".join(line.removeprefix(" " * 10) for line in lines[start:lines.index("          EOF", start)])

    def gate_run(results: list[str]) -> subprocess.CompletedProcess:
        needs = {name: {"result": result, "outputs": {}} for name, result in zip(others, results, strict=True)}
        return subprocess.run([sys.executable, "-I", "-c", script], env={**os.environ, "NEEDS": json.dumps(needs)},
                              capture_output=True, text=True, timeout=60)

    passed = gate_run(["success"] * len(others))
    assert passed.returncode == 0, passed.stdout + passed.stderr
    for result in ("failure", "cancelled", "skipped"):
        failed = gate_run(["success"] * (len(others) - 1) + [result])
        assert failed.returncode == 1 and f"::error::{others[-1]} finished as {result}." in failed.stdout, (
            failed.stdout + failed.stderr)


def test_native_ci_pins_component_validating_claude():
    pins = re.findall(r"@anthropic-ai/claude-code@(\d+)\.(\d+)\.(\d+)\b", WORKFLOW.read_text())
    assert len(pins) == 1, "Pin exactly one Claude Code release for native smoke"
    assert tuple(map(int, pins[0])) >= (2, 1, 289), "Claude Code 2.1.289+ validates plugin components"


def test_type_contract_compiler_is_installed_before_the_tests():
    body = job(WORKFLOW.read_text(), "compatibility")
    install = re.search(r"^      - name: Install trial compiler\n        run: npm ci --prefix tools$", body, re.M)
    assert install, "Install the pinned compiler without a partition guard"
    assert install.start() < body.index("-m pytest")


def requires_inputs(action, *inputs):
    """The compatibility job uses the action in one step, for every row, with exactly these inputs."""
    steps = [step for step in job_steps(job(WORKFLOW.read_text(), "compatibility")) if f"uses: actions/{action}@" in step]
    lines = [[line.strip() for line in step.splitlines()[1:]] for step in steps]
    assert lines == [["with:", *inputs]], (
        f"{action}: keep one step of `uses:` and `with:` with the inputs its test names, and name a harmless new input there")


def test_latest_runtimes_run_the_full_suite():
    """The `3.x` rows, whose shards run every module, take the newest stable Python and Node on each run."""
    latest = "check-latest: ${{ matrix.python == '3.x' }}"
    requires_inputs("setup-python", "python-version: ${{ matrix.python }}", latest, "allow-prereleases: false")
    requires_inputs("setup-node", "node-version: ${{ matrix.python == '3.x' && '*' || '24' }}", latest)


def test_compatibility_checks_out_the_release_tags():
    """The Forge 0.6.0 client test in tests/test_team_state.py skips itself in a clone without its tag."""
    requires_inputs("checkout", "fetch-depth: 0")


_REPORT_PAIR = " --durations=20 --durations-min=1"
_SHARED = "Check shared shard 1"
_PORTABLE = "Check portable shard 2"


def _ci_step(text, step):
    """Split the workflow around one named step so edits stay inside it."""
    marker = f"      - name: {step}\n"
    assert text.count(marker) == 1, f"Fixture needs exactly one {step!r} step"
    head, rest = text.split(marker, 1)
    body, separator, tail = rest.partition("\n      - ")
    return head + marker, body, separator + tail


def _ci_run_line(text, step):
    lines = [line for line in _ci_step(text, step)[1].splitlines() if line.startswith("        run: ")]
    assert len(lines) == 1, f"Fixture needs one run line for {step!r}"
    return lines[0]


def _ci_replace_run(text, step, replacement):
    head, body, tail = _ci_step(text, step)
    return head + body.replace(_ci_run_line(text, step), replacement, 1) + tail


def _ci_append(text, step, suffix):
    return _ci_replace_run(text, step, _ci_run_line(text, step) + suffix)


def _ci_test_steps(text):
    return [line.removeprefix("      - name: ") for line in text.splitlines()
            if line.startswith("      - name: ") and "-m pytest" in text.split(line + "\n", 1)[1].split("\n      - ", 1)[0]]


@pytest.fixture
def ci_guard_workflow(tmp_path, monkeypatch):
    original = WORKFLOW.read_text()
    # Keep the counter-inputs identical before and after reporting is installed.
    # Only the literal approved suffix is removed; unexpected flags are not erased.
    for step in _ci_test_steps(original):
        line = _ci_run_line(original, step)
        original = _ci_replace_run(original, step, line.removesuffix(_REPORT_PAIR))
    fixture = tmp_path / "validate.yml"

    def check(text):
        fixture.write_text(text)
        monkeypatch.setitem(globals(), "WORKFLOW", fixture)
        test_matrix_drives_compatibility()
        test_every_test_module_runs_once_on_each_platform()
        test_pr_covers_every_module_and_platform_smokes()
        test_jobs_are_bounded_and_superseded_pull_requests_cancel()
        test_latest_runtimes_run_the_full_suite()
        test_compatibility_checks_out_the_release_tags()

    check(original)  # Every negative starts from a genuinely accepted workflow.
    return original, check


def _ci_rejects(guard, old, new, message=".+"):
    original, check = guard
    assert original.count(old) == 1, f"Point this counter-example at the workflow as it is now: {old!r}"
    with pytest.raises(AssertionError, match=message):
        check(original.replace(old, new, 1))


def test_ci_reporting_pair_keeps_current_commands_and_selectors(ci_guard_workflow):
    original, check = ci_guard_workflow
    reported = original
    for step in _ci_test_steps(original):
        reported = _ci_append(reported, step, _REPORT_PAIR)
    # This proves the fixture is a reporting-only edit, not a changed selection.
    assert reported.replace(_REPORT_PAIR, "") == original
    check(reported)


@pytest.mark.parametrize(("step", "suffix"), [
    (_SHARED, " -k test_cross_host_resume"),
    (_SHARED, " --deselect=tests/test_cross_host_resume.py"),
    (_SHARED, " -p no:xdist"),
    (_SHARED, " tests/test_installation.py::test_update_check_invalid_package_returns_json_without_mutation"),
    (_PORTABLE, " -k test_hooks"),
    (NATIVE_STEP, " -k test_native_process"),
    (POSIX_STEP, " -k test_rule_briefs_sealed"),
])
def test_ci_guard_rejects_selection_options(ci_guard_workflow, step, suffix):
    original, check = ci_guard_workflow
    with pytest.raises(AssertionError, match=".+"):
        check(_ci_append(original, step, suffix))


@pytest.mark.parametrize("suffix", [
    " --durations=0 --durations-min=1",
    _REPORT_PAIR + " --durations=20",
    " --durations 20 --durations-min=1",
    " --durations=20",
    " -n 2",
    " -n auto",
    " --dist load",
])
def test_ci_guard_rejects_malformed_options(ci_guard_workflow, suffix):
    original, check = ci_guard_workflow
    line = _ci_run_line(original, _PORTABLE)
    bare = line.replace(" -n auto --dist loadgroup", "")
    assert bare != line, "Fixture expects the shard to run in parallel"
    with pytest.raises(AssertionError, match=".+"):
        check(_ci_replace_run(original, _PORTABLE, bare + suffix))


@pytest.mark.parametrize("suffix", [" unexpected-operand", " && echo skipped", " '"])
def test_ci_guard_rejects_nonselector_tokens(ci_guard_workflow, suffix):
    original, check = ci_guard_workflow
    with pytest.raises(AssertionError, match=".+"):
        check(_ci_append(original, _SHARED, suffix))


def test_ci_guard_rejects_a_module_selected_twice_on_one_platform(ci_guard_workflow):
    original, check = ci_guard_workflow
    duplicate = _ci_run_line(original, _PORTABLE).rsplit(" ", 1)[1]
    with pytest.raises(AssertionError, match="once per platform"):
        check(_ci_append(original, _SHARED, " " + duplicate))


def test_ci_guard_rejects_an_unlisted_module(ci_guard_workflow):
    original, check = ci_guard_workflow
    line = _ci_run_line(original, _SHARED)
    module = line.rsplit(" ", 1)[1]
    with pytest.raises(AssertionError, match="Run every module on Linux 3.11"):
        check(_ci_replace_run(original, _SHARED, line.removesuffix(" " + module)))


@pytest.mark.parametrize(("old", "new", "message"), [
    pytest.param('python tools/ci_matrix.py >> "$GITHUB_OUTPUT"', 'echo matrix=none', ".*", id="no producer"),
    pytest.param('matrix: ${{ fromJSON(needs.checks.outputs.matrix) }}', 'matrix: {}', ".*", id="no consumer"),
    pytest.param("  workflow_dispatch:\n", "", "full release matrix", id="no manual run"),
    pytest.param("    runs-on: ${{ matrix.os }}\n", "    runs-on: ubuntu-latest\n", "as their rows say", id="one system"),
    pytest.param("python -m pytest -q tests/test_ci_coverage.py\n", "python -m pytest -q\n", "this module and no other",
                 id="suite in checks"),
    pytest.param("      - name: Check CI coverage\n        run: uv run --with pytest python -m pytest -q tests/test_ci_coverage.py\n",
                 "", "this module and no other", id="no coverage test in checks"),
    pytest.param("        run: python tools/native_plugin_smoke.py --require --upgrade\n",
                 "        run: python -m pytest -q\n", "Only the compatibility shards", id="suite in another job"),
    pytest.param("      - name: Run strict example gates\n",
                 "      - name: Run tests\n        run: uv run --with pytest --with pytest-xdist pytest -n auto\n"
                 "      - name: Run strict example gates\n", "Run tests: expected command prefix", id="suite in checks without -m"),
    pytest.param("      - name: Check shared shard 1\n",
                 "      - run: pytest -q tests/test_hooks.py\n      - name: Check shared shard 1\n", "Name every pytest step",
                 id="module beside the shards"),
    pytest.param("  checks:\n", "  checks:\n    continue-on-error: true\n", "could fail or narrow unseen",
                 id="excused job"),
    pytest.param("jobs:\n", "env:\n  PYTEST_ADDOPTS: --ignore=tests/test_hooks.py\njobs:\n", "could fail or narrow unseen",
                 id="hidden options"),
])
def test_ci_guard_rejects_a_module_lost_or_repeated(ci_guard_workflow, old, new, message):
    _ci_rejects(ci_guard_workflow, old, new, message)


@pytest.mark.parametrize(("module", "message"), [
    ("tests/late_test.py", r"Name every module test_\*\.py"),
    ("tests/sealed_rules/test_ci_coverage.py", "its own file name"),
])
def test_ci_guard_sees_every_file_pytest_collects(ci_guard_workflow, tmp_path, monkeypatch, module, message):
    original, check = ci_guard_workflow
    for path in [*(ROOT / "tests").rglob("test_*.py"), ROOT / module]:
        copy = tmp_path / path.relative_to(ROOT)
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.touch()
    monkeypatch.setitem(globals(), "ROOT", tmp_path)
    with pytest.raises(AssertionError, match=message):
        check(original)


@pytest.mark.parametrize(("old", "new"), [
    pytest.param("python-version: ${{ matrix.python }}\n", 'python-version: "3.12"\n', id="one Python"),
    pytest.param("allow-prereleases: false\n", "allow-prereleases: true\n", id="prerelease Python"),
    pytest.param("      - name: Show resolved runtimes\n",
                 '      - name: Pin Python\n        uses: actions/setup-python@v7\n        with:\n          python-version: "3.12"\n'
                 "      - name: Show resolved runtimes\n", id="second Python"),
    pytest.param("'*' || '24'", "'24' || '24'", id="one Node"),
    pytest.param("        with:\n          # A SemVer wildcard",
                 "        if: runner.os != 'Linux'\n        with:\n          # A SemVer wildcard", id="Node of the image"),
    pytest.param("without it.\n          fetch-depth: 0\n", "without it.\n          fetch-depth: 1\n", id="shallow clone"),
    pytest.param("        with:\n          # tests/test_team_state.py runs a client built from the v0.6.0 tag, and skips that test "
                 "without it.\n          fetch-depth: 0\n", "", id="default clone"),
])
def test_ci_guard_rejects_older_runtimes_and_missing_tags(ci_guard_workflow, old, new):
    _ci_rejects(ci_guard_workflow, old, new)


def test_linux_only_entries_must_be_real_explained_and_run_only_on_linux(ci_guard_workflow, monkeypatch):
    original, check = ci_guard_workflow
    monkeypatch.setitem(LINUX_ONLY, "tests/test_missing_module.py", "Removed module")
    with pytest.raises(AssertionError, match="LINUX_ONLY names existing modules"):
        check(original)
    monkeypatch.delitem(LINUX_ONLY, "tests/test_missing_module.py")
    line = _ci_run_line(original, _SHARED)
    selection, module = line.rsplit(" ", 1)
    monkeypatch.setitem(LINUX_ONLY, module, " ")
    with pytest.raises(AssertionError, match="LINUX_ONLY names existing modules"):
        check(original)
    monkeypatch.setitem(LINUX_ONLY, module, "Listed and excused at once")
    with pytest.raises(AssertionError, match="Run every module on macOS"):
        check(original)
    unlisted = _ci_replace_run(original, _SHARED, selection)
    with pytest.raises(AssertionError, match="Run every module on Linux 3.11"):
        check(unlisted)
    step = f"      - name: {NATIVE_STEP}\n"
    check(unlisted.replace(step, "      - name: Counter-example's own step\n        if: runner.os == 'Linux' && contains(matrix.suites, 'shared-1')\n"
                                 f"        run: python -m pytest -q {module}\n" + step, 1))


def test_posix_only_entries_must_be_real_explained_and_run_on_macos_and_linux(ci_guard_workflow, monkeypatch):
    original, check = ci_guard_workflow
    monkeypatch.setitem(POSIX_ONLY, "tests/test_missing_module.py", "Removed module")
    with pytest.raises(AssertionError, match="POSIX_ONLY names existing modules"):
        check(original)
    monkeypatch.delitem(POSIX_ONLY, "tests/test_missing_module.py")
    module, reason = next(iter(POSIX_ONLY.items()))
    monkeypatch.setitem(POSIX_ONLY, module, " ")
    with pytest.raises(AssertionError, match="POSIX_ONLY gives each module a reason"):
        check(original)
    monkeypatch.setitem(POSIX_ONLY, module, reason)
    line = _ci_run_line(original, POSIX_STEP)
    *_, first, second = line.split()
    swapped = line.replace(f"{first} {second}", f"{second} {first}", 1)
    assert swapped != line
    check(_ci_replace_run(original, POSIX_STEP, swapped))
    monkeypatch.setitem(POSIX_ONLY, "tests/test_ci_coverage.py", "Listed for Windows too")
    with pytest.raises(AssertionError, match="macOS and Linux run POSIX-only modules"):
        check(original)


def test_ci_guard_cannot_ignore_a_multiline_pytest_step(ci_guard_workflow):
    original, check = ci_guard_workflow
    changed = _ci_replace_run(original, NATIVE_STEP,
        "        run: |\n          python -m pytest -q tests/test_native_process.py")
    with pytest.raises(AssertionError, match=".+"):
        check(changed)


def test_ci_guard_requires_native_process_selection(ci_guard_workflow):
    original, check = ci_guard_workflow
    line = _ci_run_line(original, NATIVE_STEP)
    assert line.count(NATIVE) == 1
    changed = _ci_replace_run(original, NATIVE_STEP, line.replace(NATIVE, "tests/test_ci_coverage.py", 1))
    with pytest.raises(AssertionError, match="Native process coverage"):
        check(changed)


@pytest.mark.parametrize(("old", "new"), [
    (f"        if: {NATIVE_CONDITION}", "        if: runner.os == 'macOS'"),
    (f"        if: {POSIX_CONDITION}", "        if: runner.os == 'macOS'"),
    ("if: contains(matrix.suites, 'shared-1')", "if: !contains(matrix.suites, 'shared-1')"),
    ("if: contains(matrix.suites, 'shared-1')", "if: contains(matrix.suites, 'shared')"),
])
def test_ci_guard_evaluates_step_conditions(ci_guard_workflow, old, new):
    _ci_rejects(ci_guard_workflow, old, new)


@pytest.mark.parametrize(("old", "new"), [
    ("    timeout-minutes: 10\n", ""),
    ("  cancel-in-progress: ${{ github.event_name == 'pull_request' }}\n", "  cancel-in-progress: true\n"),
])
def test_ci_guard_requires_bounds_and_pull_request_only_cancellation(ci_guard_workflow, old, new):
    _ci_rejects(ci_guard_workflow, old, new)


@pytest.mark.parametrize("event", ["pull_request", "push"])
@pytest.mark.parametrize("defect", ["missing job", "repeated job", "missing suite", "extra suite", "string"])
def test_ci_guard_rejects_broken_schedules(monkeypatch, event, defect):
    rows = matrix_rows(event)
    # Mutate a copy so the next test sees the real schedule. Keep dispatch in sync with push.
    broken = [{**row, "suites": row["suites"].copy()} for row in rows]
    primary = [row for row in broken if row["os"] == "ubuntu-latest" and row["python"] == "3.12"]
    first, second = primary[:2]
    if defect == "missing job":
        broken.remove(first)
    elif defect == "repeated job":
        second["suites"] = first["suites"]
    elif defect == "missing suite":
        first["suites"].pop()
    elif defect == "extra suite":
        second["suites"].append(first["suites"][0])
    else:
        first["suites"] = " ".join(first["suites"])
    actual = matrix_rows
    monkeypatch.setitem(globals(), "matrix_rows", lambda trigger: broken if actual(trigger) == rows else actual(trigger))
    with pytest.raises(AssertionError):
        if event == "push":
            test_every_test_module_runs_once_on_each_platform()
        else:
            test_pr_covers_every_module_and_platform_smokes()
