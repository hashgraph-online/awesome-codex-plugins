"""Whether a written plan may be built: the gates it has to pass, run once and reused while its files stay the same."""

from __future__ import annotations

import argparse
from contextlib import nullcontext
from pathlib import Path
from typing import Any

from ..core import policy as _policy
from ..core import session as _session
from . import artifacts as _artifacts
from . import gates as _gates
from . import scoring as _scoring


def plan_gate_jobs(planning_dir: Path, args: argparse.Namespace) -> list[tuple[str, list[str], bool]]:
    mode = _gates.effective_flight_mode(args)
    depth = _artifacts.planning_depth(planning_dir, getattr(args, "depth", _policy.DEFAULT_DEPTH) or _policy.DEFAULT_DEPTH)
    profile = getattr(args, "profile", "solo")
    compact = _policy.is_lean_depth(depth)
    jobs: list[tuple[str, list[str], bool]] = []
    if _artifacts.interview_artifact(planning_dir, "plan"):
        jobs.append(("lint-interview", _gates.append_strict(["lint-interview", "--phase", "plan", "--planning-dir", str(planning_dir), "--profile", profile], mode), True))
    jobs.append(("lint-plan", _gates.append_strict(["lint-plan", "--planning-dir", str(planning_dir), "--depth", depth, "--profile", profile], mode), True))
    jobs.append(("lint-plan-artifacts", _gates.append_strict(["lint-plan-artifacts", "--planning-dir", str(planning_dir), "--profile", profile], mode), True))
    if not compact:
        jobs.extend(
            [
                ("lint-evidence", _gates.append_strict(["lint-evidence", "--planning-dir", str(planning_dir), "--profile", profile], mode), True),
                ("lint-artifact-schema", _gates.append_strict(["lint-artifact-schema", "--planning-dir", str(planning_dir), "--profile", profile], mode), True),
            ]
        )
    if (planning_dir / "sections" / "index.md").exists():
        jobs.extend(
            [
                ("lint-sections", _gates.append_strict(["lint-sections", "--planning-dir", str(planning_dir), "--depth", depth, "--profile", profile], mode), True),
                ("traceability", _gates.append_strict(["traceability", "--planning-dir", str(planning_dir), "--profile", profile], mode), True),
                ("lint-implementation-readiness", _gates.append_strict(["lint-implementation-readiness", "--planning-dir", str(planning_dir), "--profile", profile], mode), True),
            ]
        )
        if not compact:
            jobs.append(("forge-score", _gates.append_strict(["forge-score", "--planning-dir", str(planning_dir), "--depth", depth, "--profile", profile], mode), True))
        if getattr(args, "write_report", False):
            jobs.append(("report", ["report", "--planning-dir", str(planning_dir), "--depth", depth, "--profile", profile], False))
    return jobs


def run_plan_gates(planning_dir: Path, args: argparse.Namespace, jobs) -> list[dict[str, Any]]:
    depth = _artifacts.planning_depth(planning_dir, getattr(args, "depth", None) or _policy.DEFAULT_DEPTH)
    context = _session._CLI_CONTEXT.get()
    previous_inputs = context.get("score_inputs") if context is not None else None
    reuse = (
        not _policy.is_lean_depth(depth) and not getattr(args, "write_report", False)
        and context is not None and context["texts"] is not None
        and _gates.local_gate_available("forge-score", ["forge-score", "--planning-dir", str(planning_dir)])
    )
    if reuse:
        context["score_inputs"] = _scoring.FlightScoreInputs(planning_dir, depth, context["texts"])
    try:
        gates = _gates.run_internal_gate_batch(jobs)
    finally:
        if reuse:
            context["score_inputs"] = previous_inputs
    return gates


def _integration_command_gate(planning_dir: Path) -> dict[str, Any] | None:
    from . import sections
    from ..checks import verification

    if sections.check_section_progress(planning_dir).get("state") in {"invalid_index", "no_index"}:
        return None  # lint-sections reports an unreadable index; it declares no command to bind.
    try:
        environment, argv = verification.integration_command(planning_dir)
        return _gates.direct_gate("integration-command", True, {"argv": argv, "environment": environment})
    except ValueError as exc:
        return _gates.direct_gate("integration-command", False, {"error": str(exc)})


def plan_postflight_report(planning_dir: Path, args: argparse.Namespace, *, standalone: bool = False) -> dict[str, Any]:
    """Plan gates. Standalone plan postflight also checks that an integration receipt can bind the declared
    test_command, while changing it is cheap; admission omits that check, so a started plan meets it at Finish."""
    from ..testing import sealed

    mode = _gates.effective_flight_mode(args)
    gates = [] if mode == "off" else run_plan_gates(planning_dir, args, plan_gate_jobs(planning_dir, args))
    if mode != "off" and (seal_gate := sealed.gate(planning_dir, getattr(args, "target_dir", None), final=False)):
        gates.append(seal_gate)
    if standalone and mode != "off" and (command_gate := _integration_command_gate(planning_dir)):
        gates.append(command_gate)
    return _gates.flight_payload(phase="plan", stage="postflight", mode=mode, gates=gates, extras={"planning_dir": str(planning_dir),
                "depth_mode": _artifacts.planning_depth(planning_dir, getattr(args, "depth", None) or _policy.DEFAULT_DEPTH)})


def plan_admission_report(planning_dir: Path, *, depth: str | None = None, profile: str = "solo",
                          target_dir: Path | None = None) -> dict[str, Any]:
    """Reuse complete selected-depth admission while all observed inputs stay current."""
    depth = _artifacts.planning_depth(planning_dir, depth or _policy.DEFAULT_DEPTH)
    args = argparse.Namespace(depth=depth, profile=profile, strict=True, flight_mode="strict", write_report=False,
                              target_dir=target_dir)

    def analyze(observe):
        for path in (planning_dir, planning_dir / "sections", planning_dir / "reviews", planning_dir / "implementation"):
            observe(path)
        return {**plan_postflight_report(planning_dir, args), "depth_mode": depth}

    context = _session._CLI_CONTEXT.get()
    with nullcontext() if context and context.get("local_gates") and context.get("texts") is not None else _session.read_phase():
        # A child worker cannot contribute file observations to its parent cache.
        if not _gates.local_gate_available("lint-plan", ["lint-plan", "--planning-dir", str(planning_dir)]):
            return analyze(lambda path: path)
        return _session.cached_analysis("plan_admission", (planning_dir, depth, profile, target_dir), analyze)
