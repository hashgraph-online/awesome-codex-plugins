from __future__ import annotations

import ast
import errno
import hashlib
import json
from functools import cache
import os
import re
import shlex
import subprocess
import sys
import venv
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]


def limits_on_main(test: str) -> dict[str, Any]:
    """The limits a test module lists, by the name it gives them, at the commit this branch left main at."""
    def git(*args):
        result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True)
        return result.stdout.decode("utf-8") if result.returncode == 0 else ""

    base = git("merge-base", "HEAD", "origin/main").strip()
    earlier = base and git("show", f"{base}:{test}")
    if not earlier:
        pytest.skip(f"Needs a Git checkout whose origin/main has {test}")
    return {node.targets[0].id: ast.literal_eval(node.value) for node in ast.parse(earlier).body
            if isinstance(node, ast.Assign) and node.targets[0].id in ("LIMIT", "CEILINGS", "CYCLES")}


def expanded_section_prompt(prompt: Path) -> str:
    """Follow the prompt's sibling input map when the absolute paths exceed its budget."""
    text = prompt.read_text(encoding="utf-8")
    first, _, body = text.partition("\n\n")
    reference = re.search(r"`(section-inputs-[0-9a-f]+\.json)`", first)
    if reference is None:
        return text
    paths = json.loads((prompt.parent / reference[1]).read_text(encoding="utf-8"))
    for key, path in paths.items():
        body = body.replace(f"`{key}`", f"`{path}`")
    return body


SCRIPT = ROOT / "scripts" / "zagrosi_skills.py"


PLUGIN_VERSION = json.loads((ROOT / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]


IMPLEMENTATION_SOURCE_RELATIVE_PATHS = {
    "tool": Path("scripts/zagrosi_skills.py"),
    "skill": Path("skills/implement/SKILL.md"),
    "test": Path("tests/test_zagrosi_skills.py"),
}


DETACHED_CONTRACT_RELATIVE_PATH = Path("skills/implement/references/detached-frozen.md")

# The runtime reads this private global-lock anchor; conftest sets one per test.
DETACHED_LOCK_ANCHOR_ENV = "ZAGROSI_TEST_DETACHED_LOCK_ANCHOR"
# Detached execution locks with POSIX fcntl, which Windows lacks.
DETACHED_POSIX_ONLY = pytest.mark.skipif(os.name != "posix", reason="Detached execution requires POSIX fcntl locks, descriptor-relative I/O and file ownership")


def simulate_detached_host(monkeypatch: pytest.MonkeyPatch, forge, os_name: str) -> None:
    """Show only the detached platform gate this os.name; changing the real one breaks pathlib on Python 3.11."""
    monkeypatch.setattr(forge.detached_contract, "os", SimpleNamespace(**(vars(os) | {"name": os_name})))

# Leave room for the runtime's 120-second gate deadline and its cleanup.
CLI_TIMEOUT_SECONDS = 180


@cache
def _command_executor():
    return load_zagrosi_module().child_process.execute


def run_process(command: list[str], *, cwd: Path = ROOT, env: dict[str, str] | None = None,
                timeout: float = CLI_TIMEOUT_SECONDS) -> subprocess.CompletedProcess[str]:
    result = _command_executor()(command, cwd, env=env, inherit_env=False,
                                 timeout=timeout, output_limit=2 * 1024 * 1024)
    if result["timed_out"] or any(result.get(key) for key in (
            "stdout_truncated", "stderr_truncated", "termination_error")):
        raise AssertionError(
            f"Command did not complete within its bounds ({timeout}s): {command!r}\n"
            f"timed_out={result['timed_out']}; cleanup={result.get('termination_error')}; "
            f"truncated={bool(result.get('stdout_truncated') or result.get('stderr_truncated'))}\n"
            f"stdout:\n{result['stdout'][-4000:]}\nstderr:\n{result['stderr'][-4000:]}")
    # Preserve subprocess.run(text=True)'s universal-newline behavior on Windows.
    stdout, stderr = (result[name].replace("\r\n", "\n").replace("\r", "\n") for name in ("stdout", "stderr"))
    return subprocess.CompletedProcess(command, result["returncode"], stdout, stderr)


def run_cmd(*args: str, cwd: Path | None = None, env: dict[str, str] | None = None,
            timeout: float = CLI_TIMEOUT_SECONDS) -> dict:
    result = run_raw(*args, cwd=cwd, env=env, timeout=timeout)
    assert result.returncode == 0, result.stderr + result.stdout
    return json.loads(result.stdout)


def run_raw(*args: str, cwd: Path | None = None, env: dict[str, str] | None = None,
            timeout: float = CLI_TIMEOUT_SECONDS) -> subprocess.CompletedProcess[str]:
    return run_process([sys.executable, str(SCRIPT), *args], cwd=cwd or ROOT, env=env, timeout=timeout)


def run_script_raw(
    script: Path,
    *args: str,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    timeout: float = CLI_TIMEOUT_SECONDS,
) -> subprocess.CompletedProcess[str]:
    return run_process([sys.executable, str(script), *args], cwd=cwd or script.parents[1], env=env, timeout=timeout)


def run_text(*args: str, cwd: Path | None = None, timeout: float = CLI_TIMEOUT_SECONDS) -> str:
    result = run_raw(*args, cwd=cwd, timeout=timeout)
    assert result.returncode == 0, result.stderr + result.stdout
    return result.stdout


def git_out(root: Path, *args: str, stdin: str | None = None) -> str:
    """Run git in root and return its stripped stdout. Input goes as UTF-8 bytes: a text-mode pipe turns
    LF into CRLF on Windows, which would end a name such as a tree's `board.json` with CR."""
    result = subprocess.run(["git", "-C", str(root), *args], input=None if stdin is None else stdin.encode(),
                            capture_output=True, timeout=30)
    assert result.returncode == 0, result.stderr.decode(errors="replace")
    return result.stdout.decode().strip()


def broken_links(doc: Path) -> list[str]:
    """Relative Markdown links in `doc` whose file, or heading for an anchor, does not exist."""
    broken = []
    for link, anchor in re.findall(r"\]\((?![a-z]+:)([^)#\s]+\.md)(?:#([^)\s]+))?\)", doc.read_text(encoding="utf-8")):
        linked = (doc.parent / link).resolve()
        headings = re.findall(r"^#+ (.+)$", linked.read_text(encoding="utf-8"), re.M) if linked.is_file() else None
        if headings is None or anchor and anchor not in {re.sub(r"[^a-z0-9 -]", "", head.lower()).replace(" ", "-")
                                                         for head in headings}:
            broken.append(f"{link}#{anchor}" if anchor else link)
    return broken


def home_env(home: Path, codex_home: Path | None = None) -> dict[str, str]:
    # Windows reads the home directory from USERPROFILE, not HOME.
    env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)}
    env.pop("CODEX_HOME", None)
    if codex_home:
        env["CODEX_HOME"] = str(codex_home)
    return env


def without_user_excludes(repo: Path) -> None:
    """Point Git in `repo` at an empty excludes file, so only the repository's own rules ignore files."""
    excludes = repo / ".git" / "no-excludes"
    excludes.write_bytes(b"")  # Not the null device, which Windows Git refuses as an excludes file.
    subprocess.run(["git", "-C", str(repo), "config", "core.excludesFile", excludes.as_posix()], check=True,
                   capture_output=True, timeout=10)


# What setuptools installs for a project whose packages don't fill a folder of their own.
FINDER = """import sys
from importlib.machinery import ModuleSpec
from importlib.util import spec_from_file_location
MAPPING = {{{0!r}: {1!r}}}


class Finder:
    @classmethod
    def find_spec(cls, name, path=None, target=None):
        if name in MAPPING:
            return spec_from_file_location(name, MAPPING[name] + "/__init__.py")
        return ModuleSpec(name, None, is_package=True) if any(known.startswith(name + ".") for known in MAPPING) else None


def install():
    sys.meta_path.append(Finder)
"""


def install_editable(repo: Path, folder: str, *, finder: str = "", environment: Path | None = None) -> tuple[str, Path]:
    """Give the project a `.venv`, or an environment elsewhere, with an editable install of the package in one of its folders, which a finder
    knows by the name that is given. Return its Python as a command of the project names it, and the file that leads to the package."""
    place = environment or repo / ".venv"
    venv.create(place, symlinks=os.name != "nt")
    installed = [*place.glob("lib/python*/site-packages"), place / "Lib/site-packages"][0]
    source = repo / folder
    link, name = installed / f"_{source.name}.pth", f"__editable___{source.name}_1_0_finder"
    if finder:
        (installed / f"{name}.py").write_text(FINDER.format(finder, str(source)), encoding="utf-8")
    link.write_text(f"import {name}; {name}.install()\n" if finder else f"{source.parent}\n", encoding="utf-8")
    python = place / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    return str(python if environment else python.relative_to(repo)), link


def installing(folder: Path, monkeypatch) -> list[str]:
    """Activate an environment, and return a command that installs the folder it runs in there, as `uv run --active` and `pip install -e .` do."""
    (folder / "lib/python3/site-packages").mkdir(parents=True)
    monkeypatch.setenv("VIRTUAL_ENV", str(folder))
    place = "pathlib.Path(os.environ['VIRTUAL_ENV'], 'lib/python3/site-packages/_shop.pth')"
    return [sys.executable, "-c", f"import os, pathlib; {place}.write_text(os.getcwd())"]


# A Python that starts the program which its arguments name.
STARTS = "import subprocess, sys; sys.exit(subprocess.run(sys.argv[1:]).returncode)"


def unproven(*copies: str) -> str:
    """What is said of a command where nothing shows that these copies ran their own code."""
    return (f"None of the Python files that differ was seen to load from the {' or '.join(copies)} copy: the command may not run them, or may have run "
            "the project's own.")


def write_program(folder: Path, name: str, code: str) -> None:
    """Give a folder that PATH can name a program, which runs the Python file beside it."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.py").write_text(code, encoding="utf-8")
    if os.name == "nt":
        (folder / f"{name}.cmd").write_text(f'@"{sys.executable}" "%~dp0{name}.py" %*\n', encoding="utf-8")
    else:
        (folder / name).write_text(f'#!/bin/sh\nexec "{sys.executable}" "$(dirname "$0")/{name}.py" "$@"\n', encoding="utf-8")
        (folder / name).chmod(0o755)


def load_zagrosi_module(script: Path = SCRIPT):
    from runtime_support import load_runtime
    return load_runtime(script)


def hold_lock_for(monkeypatch, storage, seconds: float) -> list[float]:
    """Report every OS lock busy for `seconds` on a fake clock that only waiting advances."""
    elapsed = [0.0]
    monkeypatch.setattr(storage, "time", SimpleNamespace(
        monotonic=lambda: elapsed[0], sleep=lambda delay: elapsed.__setitem__(0, elapsed[0] + delay)))
    if os.name == "nt":
        import msvcrt
        module, name, acquire = msvcrt, "locking", msvcrt.LK_NBLCK
    else:
        import fcntl
        module, name, acquire = fcntl, "flock", fcntl.LOCK_EX | fcntl.LOCK_NB
    original = getattr(module, name)

    def busy_until_peer_finishes(fd, operation, *rest):
        if operation == acquire and elapsed[0] < seconds:
            raise OSError(errno.EAGAIN, "Simulated peer command")
        return original(fd, operation, *rest)

    monkeypatch.setattr(module, name, busy_until_peer_finishes)
    return elapsed


def save_run(folder: Path) -> Path:
    """Write the least record `status` reads as a run, for a test that only needs the command to succeed."""
    folder.mkdir(exist_ok=True)
    (folder / "zagrosi_plan_config.json").write_text("{}")
    return folder


def write_test_command(planning_dir: Path, declared: str) -> None:
    """Make declared, as a planner types it, the plan's test_command."""
    index = planning_dir / "sections" / "index.md"
    # Forge reads the index as UTF-8, and a command may hold any character; Windows defaults to cp1252.
    text, count = re.subn(r"(?m)^test_command:.*$", lambda _: f"test_command: {declared}", index.read_text(encoding="utf-8"))
    assert count == 1, index
    index.write_text(text, encoding="utf-8")


def declare_test_command(planning_dir: Path, *argv: str) -> None:
    """Make argv the plan's declared test_command, the only command an integration receipt may run."""
    write_test_command(planning_dir, shlex.join(argv))


# A manual green (attestation or inspection) has no captured red run, so its record states why.
MANUAL_WAIVER = ("--red-waiver", "manual", "Fixture behavior checked by hand")
# What a started section does before a red run pairs with its green.
CAPTURE_FIRST = "capture its check failing first, or record a --red-waiver with a green taken after the last edit"


def seed_red(planning_dir: Path, section: str, argv: list[str]) -> Path:
    """Archive a captured failing run of argv on an earlier tree: the red run a captured green reruns."""
    raw = json.dumps({"version": 1, "source": "captured", "outcome": "failed", "exit_code": 1, "command": argv,
                      "started_at": "2000-01-01T00:00:00+00:00", "finished_at": "2000-01-01T00:00:00+00:00",
                      "snapshot": {"planning_dir": str(planning_dir.resolve()), "source_digest": "0" * 64}}).encode()
    path = planning_dir / "implementation/verification/history" / section / f"{hashlib.sha256(raw).hexdigest()}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


def write_required_plan_artifacts(planning_dir: Path) -> None:
    def write_missing(relative: str, content: str) -> None:
        path = planning_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_text(content)

    write_missing(
        "codex-research.md",
        "# Research\n\nVerified current state with `rg` and `uv run pytest`. Existing files include `scripts/zagrosi_skills.py`, "
        "`tests/test_zagrosi_skills.py`, and `skills/implement/SKILL.md`.\n",
    )
    write_missing(
        "codex-evidence.md",
        "# Codebase Evidence\n\nRuntime: `pyproject.toml`. Source files: `scripts/zagrosi_skills.py`. "
        "Tests: `tests/test_zagrosi_skills.py`. Commands: `uv run pytest`.\n",
    )
    write_missing(
        "codex-interview.md",
        "interview_mode: skipped_with_reason\n"
        "skip_reason: Test fixture has complete approved requirements and no product ambiguity.\n",
    )
    write_missing(
        "codex-spec.md",
        "# Spec\n\nREQ-001: Implement the planned Forge behavior with tests, traceability, and documentation.\n",
    )
    write_missing(
        "codex-plan.md",
        "# Plan\n\nGoal: REQ-001 updates `scripts/zagrosi_skills.py`. "
        "Current-state evidence: existing tests in `tests/test_zagrosi_skills.py` cover the CLI. "
        "Runtime: Python from `pyproject.toml`; test command: `uv run pytest`. "
        "Design contract: preserve CLI arguments and result fields. Rationale: reuse the existing helper, avoiding duplicate policy. "
        "Tests first: `test_implement_setup_and_record` fails before implementation. "
        "Risk/security/privacy: missing records must not bypass verification. Rollback: revert the helper change. "
        "Migration: preserve backward compatibility. Assumptions: the existing local fixture owns all inputs. "
        "Acceptance: recording and traceability tests pass without changing unrelated behavior.\n",
    )
    write_missing(
        "codex-integration-notes.md",
        "# Review Integration\n\nAccepted review: enforce process completeness before implementation and keep traceability explicit.\n",
    )
    write_missing(
        "codex-plan-tdd.md",
        "# TDD Plan\n\nREQ-001: `test_implement_setup_and_record` verifies implementation recording with `uv run pytest`.\n",
    )
    write_missing(
        "decisions.md",
        "# Decision Log\n\n"
        "| ID | Date | Decision | Alternatives | Rationale | Impact |\n"
        "|----|------|----------|--------------|-----------|--------|\n"
        "| DEC-001 | Test | Enforce Forge process artifacts. | Rely on operator memory. | Durable records are required. | Implementation waits for planning artifacts. |\n",
    )
    write_missing(
        "risk-register.md",
        "# Risk Register\n\n"
        "| ID | Risk | Severity | Likelihood | Mitigation | Section | Verification |\n"
        "|----|------|----------|------------|------------|---------|--------------|\n"
        "| RISK-001 | Process artifacts are missing. | High | Medium | Gate implementation setup. | section-01-foundation | `uv run pytest`. |\n",
    )
    write_missing(
        "traceability.md",
        "# Traceability Matrix\n\n"
        "| Requirement | Plan Coverage | Section Coverage | Test Coverage | Status |\n"
        "|-------------|---------------|------------------|---------------|--------|\n"
        "| REQ-001 | `codex-plan.md` | `section-01-foundation.md` | `test_implement_setup_and_record` | Planned |\n",
    )
    write_missing("quality-gates.md", "# Quality Gates\n\nRun `uv run pytest`, `lint-plan-artifacts`, and `traceability`.\n")
    write_missing("reviews/process.md", "# Process Review\n\nNo blocking findings. The plan names files, tests, risks, and verification.\n")


def write_single_section_fixture(planning_dir: Path, section: str = "section-01-foundation") -> Path:
    sections = planning_dir / "sections"
    sections.mkdir(parents=True, exist_ok=True)
    (sections / "index.md").write_text(
        "<!-- PROJECT_CONFIG\n"
        "runtime: python-uv\n"
        "test_command: uv run pytest\n"
        "END_PROJECT_CONFIG -->\n\n"
        "<!-- SECTION_MANIFEST\n"
        f"{section}\n"
        "END_MANIFEST -->\n\n"
        f"Dependencies: none. Execution order: {section}. Parallel: no.\n"
    )
    (sections / f"{section}.md").write_text(
        "# Section\n\nGoal: implement REQ-001. Dependencies: none.\n"
        "Ownership: modify `scripts/zagrosi_skills.py` and `tests/test_zagrosi_skills.py`.\n"
        "Tests first: `test_implement_setup_and_record`; expected failure: no record is saved.\n"
        "Implementation contract: preserve CLI results while recording verified work.\n"
        "Risk: missing records. Rollback: revert the helper change.\n"
        "Acceptance and verification: run `uv run pytest`; expect recording and traceability tests to pass.\n"
    )
    write_required_plan_artifacts(planning_dir)
    review_dir = planning_dir / "implementation" / "code_review"
    review_dir.mkdir(parents=True, exist_ok=True)
    (review_dir / f"{section}-diff.md").write_text("# Diff\n\nChanged helper and tests.\n")
    (review_dir / f"{section}-review.md").write_text("# Review\n\nNo blocking findings.\n")
    return sections


def write_non_topological_section_fixture(planning_dir: Path) -> Path:
    sections = planning_dir / "sections"
    sections.mkdir(parents=True, exist_ok=True)
    (sections / "index.md").write_text(
        "<!-- PROJECT_CONFIG\n"
        "runtime: python-uv\n"
        "test_command: uv run pytest\n"
        "END_PROJECT_CONFIG -->\n\n"
        "<!-- SECTION_MANIFEST\n"
        "section-01-foundation\n"
        "section-02-endpoints\n"
        "section-03-storage\n"
        "END_MANIFEST -->\n\n"
        "# Sections\n\n"
        "## Dependency Graph\n\n"
        "| Section | Depends on |\n"
        "|---|---|\n"
        "| section-01-foundation | section-03-storage |\n"
        "| section-02-endpoints | section-01-foundation |\n"
        "| section-03-storage | none |\n"
        "\nExecution order: section-03-storage, section-01-foundation, section-02-endpoints. Parallel: no.\n"
    )
    for section in ("section-01-foundation", "section-02-endpoints", "section-03-storage"):
        (sections / f"{section}.md").write_text(
            f"# {section}\n\nGoal: implement REQ-001. Dependencies: follow the index dependency graph.\n"
            f"Ownership: modify `src/{section}.py` and `tests/test_{section}.py`.\n"
            "Tests first: `test_dependency_order`; expected failure: dependent work starts early.\n"
            "Implementation contract: preserve dependency readiness. Risk: invalid ordering. Rollback: revert the change.\n"
            "Acceptance and verification: run `uv run pytest`; expect dependency tests to pass.\n"
        )
    write_required_plan_artifacts(planning_dir)
    return sections


def write_implementation_drift_fixture(
    planning: Path,
    manifest: tuple[str, ...],
    section_bodies: dict[str, str],
) -> None:
    sections = planning / "sections"
    sections.mkdir(parents=True)
    (sections / "index.md").write_text(
        "<!-- PROJECT_CONFIG\n"
        "runtime: python-uv\n"
        "test_command: uv run pytest\n"
        "END_PROJECT_CONFIG -->\n\n"
        "<!-- SECTION_MANIFEST\n"
        + "".join(f"{section}\n" for section in manifest)
        + "END_MANIFEST -->\n"
    )
    for section, body in section_bodies.items():
        (sections / f"{section}.md").write_text(body)


def write_quality_plan_fixture(tmp_path: Path) -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    spec = tmp_path / "codex-spec.md"
    spec.write_text(
        "<!-- FORGE_META\n"
        "{\n"
        '  "artifact_type": "normalized_spec",\n'
        '  "workflow": "zagrosi-plan",\n'
        '  "depth_mode": "standard",\n'
        '  "requirement_ids": ["REQ-001"]\n'
        "}\n"
        "END_FORGE_META -->\n\n"
        "# Spec\n\n"
        "## Reader Note\n"
        "This normalized spec is self-contained for a fresh implementer.\n\n"
        "## Current System Context\n"
        "REQ-001: Add an authenticated OAuth callback flow. The existing system has auth modules, session helpers, "
        "provider configuration, and pytest coverage. The implementation must preserve current password login and "
        "session behavior while introducing OAuth callback support.\n\n"
        "## Requirements\n"
        "- REQ-001: Valid OAuth callbacks create authenticated local sessions after state validation.\n"
        "- REQ-001: Invalid state, provider denial, and duplicate-account ambiguity fail without creating sessions.\n\n"
        "## Contracts And Constraints\n"
        "The contract spans `src/auth/oauth.py`, `src/auth/session.py`, `src/auth/config.py`, and "
        "`tests/auth/test_oauth.py`. Session creation remains owned by `src/auth/session.py`; OAuth handling delegates "
        "to that module. Provider secrets are never logged.\n\n"
        "## Testing And Risks\n"
        "Tests cover valid callback, invalid state, provider denial, duplicate email handling, and configuration errors. "
        "The main risks are account-link ambiguity, token leakage, and route-level duplication of session policy.\n\n"
        + "Additional context for the implementer: OAuth callback behavior must be deterministic, observable, "
        "security reviewed, and compatible with existing auth routes. " * 34
    )
    (tmp_path / "codex-interview.md").write_text(
        "user_interviewed: true\n\n"
        "# Planning Interview\n\n"
        "Q: Should OAuth callback work create sessions directly in the route handler?\n"
        "A: No. Session creation should remain in `src/auth/session.py` so existing cookie policy is preserved.\n\n"
        "Q: Which failure cases must be planned before implementation?\n"
        "A: Invalid state, provider denial, duplicate accounts, missing config, and token leakage must be covered.\n"
    )
    (tmp_path / "codex-plan.md").write_text(
        "<!-- FORGE_META\n"
        "{\n"
        '  "artifact_type": "implementation_plan",\n'
        '  "workflow": "zagrosi-plan",\n'
        '  "depth_mode": "standard",\n'
        '  "requirement_ids": ["REQ-001"]\n'
        "}\n"
        "END_FORGE_META -->\n\n"
        "# Plan\n\n"
        "## Reader Note\nThis plan is self-contained for a fresh implementer with no prior context.\n\n"
        "## Current State Evidence\nVerified existing auth ownership through current state review: `src/auth/oauth.py`, "
        "`src/auth/session.py`, `src/auth/config.py`, and `tests/auth/test_oauth.py` are the files in scope. "
        "Inspected runtime `pyproject.toml` with `rg --files`. A grep for auth callback routes should happen before implementation.\n\n"
        "## Goal and Non-Goals\nREQ-001 adds OAuth callback handling and excludes billing.\n\n"
        "## Architecture\nUse `src/auth/oauth.py`, `src/auth/session.py`, and `src/auth/config.py`.\n\n"
        "## Architecture Rationale\nThe rationale is to keep callback-specific provider behavior in OAuth code while preserving session policy in "
        "the existing session module. The rejected alternative is duplicating cookie/session creation inside the callback route.\n\n"
        "## Contracts\nThe callback contract accepts provider payload, state, and configuration, then returns a typed result shape for success, "
        "provider denial, invalid state, or ambiguous account linking.\n\n"
        "## File Tree\n```\nsrc/auth/oauth.py\nsrc/auth/session.py\nsrc/auth/config.py\ntests/auth/test_oauth.py\n```\n\n"
        "## Phase Plan\nBatch 1 writes tests and config validation. Batch 2 implements callback state validation. Batch 3 wires session creation "
        "and executes verification.\n\n"
        "## File Plan\nModify `src/auth/oauth.py` and create `tests/auth/test_oauth.py`.\n\n"
        "## Test Matrix\nUnit tests cover valid callback, invalid state, provider denial, duplicate email, config missing fields, and no token leakage. "
        "Write pytest cases first and run `uv run pytest tests/auth/test_oauth.py`.\n\n"
        "## Security and Privacy\nValidate callback state, protect tokens, and enforce auth permissions.\n\n"
        "## Risks and Edge Cases\nHandle provider denial, duplicate accounts, and invalid state failure.\n\n"
        "## Rollout\nShip behind configuration with backward compatibility and rollback by disabling provider config.\n\n"
        "## Review Integration\nReview integration confirms account-link ambiguity and token logging are the stop-line risks. Accepted review edits "
        "must keep provider secrets out of logs and require explicit user confirmation for ambiguous linking.\n\n"
        "## Acceptance\nREQ-001 is complete when tests pass and valid callbacks create sessions.\n\n"
        + "Detailed implementation context with current-state evidence, contracts, phase sequencing, test matrix, rollback, "
        "review integration, and implementation rationale. " * 80
    )
    (tmp_path / "codex-plan-tdd.md").write_text(
        "# TDD\n\n"
        "REQ-001: `tests/auth/test_oauth.py::test_valid_callback_creates_session` "
        "expects failure before implementation. Run `uv run pytest`.\n\n"
        "## Test Matrix\n"
        "- `test_valid_callback_creates_session`: expected failure until OAuth callback maps a provider identity to a local session.\n"
        "- `test_invalid_state_rejects_callback`: expected failure until state validation rejects tampered values.\n"
        "- `test_provider_denial_does_not_create_session`: expected failure until provider errors short-circuit before session creation.\n"
        "- `test_duplicate_email_requires_explicit_policy`: expected failure until ambiguous account linking stops safely.\n"
        "- `test_provider_config_missing_fields_fails_startup`: expected failure until config validation is centralized.\n\n"
        + "Fixture context: provider payloads, signed state values, invalid state values, duplicate local users, and log capture "
        "must be available to every test. " * 32
    )
    (tmp_path / "decisions.md").write_text(
        "# Decision Log\n\n"
        "| ID | Date | Decision | Alternatives | Rationale | Impact |\n"
        "|----|------|----------|--------------|-----------|--------|\n"
        "| DEC-001 | Test | Keep OAuth callback orchestration in auth service. | Put all callback logic in a route. | Service ownership keeps REQ-001 testable. | `src/auth/oauth.py` owns callback policy. |\n"
    )
    (tmp_path / "risk-register.md").write_text(
        "# Risk Register\n\n"
        "| ID | Risk | Severity | Likelihood | Mitigation | Section | Verification |\n"
        "|----|------|----------|------------|------------|---------|--------------|\n"
        "| RISK-001 | Invalid state creates a session. | High | Medium | Validate state before provider work. | section-01-auth | `test_invalid_state_rejects_callback`. |\n"
    )
    (tmp_path / "traceability.md").write_text(
        "# Traceability Matrix\n\n"
        "| Requirement | Plan Coverage | Section Coverage | Test Coverage | Status |\n"
        "|-------------|---------------|------------------|---------------|--------|\n"
        "| REQ-001 | `codex-plan.md`, `codex-plan-tdd.md` | `section-01-auth.md` | `tests/auth/test_oauth.py` | Covered |\n"
    )
    (tmp_path / "quality-gates.md").write_text("# Quality Gates\n\nREQ-001 covered by pytest and traceability.\n")
    sections = tmp_path / "sections"
    sections.mkdir()
    (sections / "index.md").write_text(
        "<!-- PROJECT_CONFIG\n"
        "runtime: python-uv\n"
        "test_command: uv run pytest\n"
        "END_PROJECT_CONFIG -->\n\n"
        "<!-- SECTION_MANIFEST\n"
        "section-01-auth\n"
        "END_MANIFEST -->\n\n"
        "# Sections\n\n"
        "## Project Notes\n"
        "Runtime is python-uv and tests run through pytest. This index is self-contained enough for an implementer to "
        "understand the build order, dependency boundary, and verification command. The auth section owns OAuth callback "
        "tests, provider configuration validation, session creation wiring, and token logging safety. No billing or dashboard "
        "work belongs in this section.\n\n"
        "## Dependency Graph\n"
        "| Section | Depends On | Blocks | Parallelizable |\n"
        "|---------|------------|--------|----------------|\n"
        "| section-01-auth | - | - | No |\n\n"
        "## Execution Order\n"
        "1. Batch 1: section-01-auth. Write tests first, implement the callback flow, run `uv run pytest`, then update "
        "implementation notes.\n\n"
        "## Section Summaries\n"
        "### section-01-auth\n"
        "Implements REQ-001 by validating OAuth callback state, handling provider denial, delegating session creation to "
        "`src/auth/session.py`, and verifying behavior in `tests/auth/test_oauth.py`. It can be implemented alone because "
        "it has no dependency on other sections.\n"
    )
    (sections / "section-01-auth.md").write_text(
        "# section-01-auth\n\n"
        "## Purpose\nImplement REQ-001 OAuth callback behavior.\n\n"
        "## Tests First\nCreate `tests/auth/test_oauth.py` with failing tests for valid callback, invalid state, and provider error.\n"
        "Case: `test_valid_callback_creates_session`\nExpected: valid credentials return a valid session.\nCommand: `uv run pytest tests/auth/test_oauth.py`\n\n"
        "## Implementation\nModify `src/auth/oauth.py`, `src/auth/session.py`, and `src/auth/config.py` to validate state, handle provider errors, and create sessions.\n\n"
        "## Acceptance\nREQ-001 is complete when verification passes with `uv run pytest` and invalid callbacks do not create sessions.\n\n"
        "## Background Context\nThis section is self-contained and copies the OAuth ownership, security rationale, session contract, and route boundaries "
        "from the plan. It depends on no prior sections.\n\n"
        "## File Tree\n```\nsrc/auth/oauth.py\nsrc/auth/session.py\nsrc/auth/config.py\ntests/auth/test_oauth.py\n```\n\n"
        "## Risks\nInvalid state, provider denial, duplicate accounts, and token leakage are the main risks. Rollback: revert the auth files.\n\n"
        + "The section is self-contained and includes enough implementation context, expected failures, file paths, contracts, "
        "verification, risks, and acceptance details. " * 12
    )
    return tmp_path


def write_lean_plan_fixture(planning_dir: Path) -> Path:
    planning_dir.mkdir(parents=True, exist_ok=True)
    source_spec = planning_dir / "spec.md"
    source_spec.write_text(
        "# Spec\n\n"
        "REQ-001: Add compact Forge planning with semantic checks and bounded output.\n"
    )
    (planning_dir / "zagrosi_plan_config.json").write_text(
        json.dumps(
            {
                "initial_file": str(source_spec),
                "planning_dir": str(planning_dir),
                "review_mode": "codex_review",
                "depth_mode": "lean",
                "workflow": "zagrosi-plan",
            }
        )
    )
    (planning_dir / "codex-plan.md").write_text(
        '<!-- FORGE_META\n{"artifact_type":"implementation_plan","workflow":"zagrosi-plan",'
        '"depth_mode":"lean","source":"spec.md","requirement_ids":["REQ-001"]}\nEND_FORGE_META -->\n\n'
        "# Plan\n\n"
        "Goal: REQ-001 makes Forge concise. Non-goal: weaken safety gates.\n\n"
        "Current-state evidence: `scripts/zagrosi_skills.py` duplicates checks; "
        "`tests/test_zagrosi_skills.py` covers CLI behavior.\n\n"
        "Design and contract: add lean defaults in `scripts/zagrosi_skills.py`; retain explicit standard/deep modes. "
        "Tests first: `test_workflow_options_defaults_to_lean_without_routine_interview`.\n\n"
        "Risk/security: compact output could omit a required invariant. Mitigate with semantic lint, exact path ownership, "
        "traceability, adversarial review, and final verification. Rollback: revert lean mode.\n\n"
        "Acceptance: default setup selects lean; required tests pass.\n"
    )
    reviews = planning_dir / "reviews"
    reviews.mkdir()
    (reviews / "codex.md").write_text(
        "# Review\n\nPASS — semantic checks, TDD, ownership, traceability, and rollback remain required.\n",
        encoding="utf-8",
    )
    sections = planning_dir / "sections"
    sections.mkdir()
    (sections / "index.md").write_text(
        "<!-- PROJECT_CONFIG\n"
        "runtime: python-uv\n"
        "test_command: uv run pytest tests/test_zagrosi_skills.py -q\n"
        "END_PROJECT_CONFIG -->\n\n"
        "<!-- SECTION_MANIFEST\n"
        "section-01-lean-default\n"
        "END_MANIFEST -->\n\n"
        "Dependencies: none. Execution order: section-01-lean-default. Parallel: no.\n"
    )
    (sections / "section-01-lean-default.md").write_text(
        "# section-01-lean-default\n\n"
        "Goal: implement REQ-001. Dependencies: none.\n\n"
        "## Exact Path Ownership\n\n"
        "- `scripts/zagrosi_skills.py`\n"
        "- `tests/test_zagrosi_skills.py`\n\n"
        "## Tests First\n\n"
        "Add `test_workflow_options_defaults_to_lean_without_routine_interview`; expected failure: default is standard/deep.\n\n"
        "## Implementation\n\nModify default selection and compact artifact validation. Contract: explicit deep remains explicit.\n\n"
        "## Risks And Rollback\n\nRisk: missing safety coverage. Keep semantic gates. Rollback: revert lean default.\n\n"
        "## Acceptance And Verification\n\nREQ-001 done when `uv run pytest tests/test_zagrosi_skills.py -q` passes.\n"
    )
    return planning_dir


def write_compact_project_fixture(planning_dir: Path) -> Path:
    planning_dir.mkdir(parents=True, exist_ok=True)
    (planning_dir / "requirements.md").write_text(
        "# Requirements\n\nREQ-001: Add auth.\nREQ-002: Add billing.\n"
    )
    (planning_dir / "project-manifest.md").write_text(
        '<!-- FORGE_META\n'
        '{"artifact_type":"project_manifest","depth_mode":"lean","source":"requirements.md"}\n'
        'END_FORGE_META -->\n\n'
        '<!-- SPLIT_MANIFEST\n01-auth\n02-billing\nEND_MANIFEST -->\n\n'
        "# Project Manifest\n\n"
        "| Split | REQ | Depends on | Owns/boundary | Next command |\n"
        "|---|---|---|---|---|\n"
        "| 01-auth | REQ-001 | none | `src/auth.py` | `$zagrosi-plan 01-auth/spec.md` |\n"
        "| 02-billing | REQ-002 | 01-auth | `src/billing.py` | `$zagrosi-plan 02-billing/spec.md` |\n\n"
        "Execution order: 01-auth then 02-billing. Dependencies are listed above. "
        "Parallel work is blocked by the dependency. Shared concerns: tests only.\n"
    )
    specs = {
        "01-auth": ("REQ-001", "src/auth.py", "none"),
        "02-billing": ("REQ-002", "src/billing.py", "01-auth"),
    }
    for split, (req_id, path, dependency) in specs.items():
        split_dir = planning_dir / split
        split_dir.mkdir()
        (split_dir / "spec.md").write_text(
            f"# {split}\n\nDependencies: {dependency}\nBoundary: `{path}`\n\n"
            f"In scope: {req_id}. Out of scope: other splits. "
            "Tests verify behavior. Risk: boundary drift. Acceptance criteria: done when tests pass.\n"
        )
    return planning_dir


def project_manifest_codes(planning_dir: Path) -> set[str]:
    result = run_raw("lint-project-manifest", "--planning-dir", str(planning_dir), "--strict")
    assert result.returncode != 0, result.stderr + result.stdout
    return {item["code"] for item in json.loads(result.stdout)["findings"]}
