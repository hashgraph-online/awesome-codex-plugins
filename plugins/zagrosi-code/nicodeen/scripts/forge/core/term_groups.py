"""The words that plans, sections, splits and evidence must hold, group by group, and a line that satisfies each group."""

from __future__ import annotations

import re

from .policy import PLAN_INVOCATIONS, skill_ref

LEAN_PLAN_TERMS = {
    "goal": ["goal", "non-goal", "out of scope"],
    "evidence": ["current state", "current-state", "verified", "evidence"],
    "design-contract": ["design", "contract", "interface", "schema", "approach"],
    "testing": ["test", "expected failure", "verification"],
    "risk": ["risk", "security", "failure"],
    "rollback": ["rollback", "revert", "disable"],
    "acceptance": ["acceptance", "done when", "complete when"],
}

LEAN_SECTION_TERMS = {
    "goal": ["goal", "purpose"],
    "dependencies": ["dependencies", "depends on"],
    "tests-first": ["tests first", "expected failure", "red"],
    "implementation": ["implementation", "modify", "create"],
    "risks": ["risk", "failure", "rollback"],
    "acceptance": ["acceptance", "done when", "verification"],
}

STANDARD_PLAN_TERMS = {
    "rationale": ["why", "rationale", "tradeoff", "alternative"],
    "security-privacy": ["security", "privacy", "permission", "auth"],
    "migration": ["migration", "schema", "data migration", "backward", "compatibility"],
}

SECTION_INDEX_TERMS = {
    "dependencies": ["dependency", "dependencies", "depends on", "blocks"],
    "execution-order": ["execution order", "sequence", "run order"],
    "parallelization": ["parallel", "concurrent"],
}

SPLIT_SPEC_TERMS = {
    "acceptance-criteria": ["acceptance criteria", "done when", "success criteria"],
    "scope": ["in scope", "out of scope", "non-goals"],
    "testing": ["test", "tests", "verification"],
    "dependencies": ["dependency", "dependencies", "depends on", "input", "output"],
    "boundary": ["boundary", "owns", "ownership"],
    "risks-or-stops": ["risk", "open question", "unknown", "assumption", "stop"],
}

PROJECT_MANIFEST_TERMS = {
    **SECTION_INDEX_TERMS,
    "zagrosi-plan-commands": [f"${skill_ref('plan')}", *PLAN_INVOCATIONS, "$deep-plan", "deep-plan"],
    "cross-cutting-concerns": ["cross-cutting", "shared", "common"],
}

REVIEW_INTEGRATION_TERMS = {
    "accepted-review-items": ["accepted", "integrated", "changed", "updated"],
    "rejected-review-items": ["rejected", "deferred", "not accepted", "rationale"],
    "plan-edits": ["plan", "codex-plan.md", "section", "tdd"],
}

# A field left as a placeholder, such as `Risk: TODO` or `Security/privacy: TBD`, is unfinished and satisfies no term group.
UNFINISHED_FIELD_RE = re.compile(r"(?im)^[ \t]*(?:[-*+][ \t]+)?\w[\w /&().,'-]*:\s*(?:TBD|TODO|pending|<[^>]*>)\s*$")

RISK_EXAMPLE = "Risk: an empty label could raise; test_empty_label covers it."
TESTS_FIRST_EXAMPLE = "Tests first: test_trim_edges fails before the change."

# One line that satisfies every term group with the label; findings quote it.
TERM_EXAMPLES = {
    "goal": "Goal: trim label edges; non-goal: changing case.",
    "evidence": "Evidence: src/labels.py returns labels unchanged today.",
    "design-contract": "Design: trim inside the existing label helper; its interface stays the same.",
    "testing": "Test: test_trim_edges fails now and passes after the change.",
    "risk": RISK_EXAMPLE,
    "risks": RISK_EXAMPLE,
    "risks-or-stops": RISK_EXAMPLE,
    "rollback": "Rollback: revert src/labels.py and tests/test_labels.py.",
    "acceptance": "Acceptance: done when test_trim_edges passes.",
    "rationale": "Rationale: one helper serves every caller.",
    "security-privacy": "Security: labels carry no secrets or personal data.",
    "migration": "Migration: none; stored labels stay readable.",
    "dependencies": "Dependencies: none.",
    "tests-first": TESTS_FIRST_EXAMPLE,
    "tdd": TESTS_FIRST_EXAMPLE,
    "implementation": "Implementation: modify src/labels.py.",
    "execution-order": "Execution order: section-01-labels, then section-02-case.",
    "parallelization": "Parallel: none.",
    "contract": "Contract: label(text) returns text without edge spaces.",
    "commands": "Test command: uv run pytest tests/test_labels.py",
    "ownership": "This section owns src/labels.py and tests/test_labels.py.",
    "file-evidence": "Current state: src/labels.py returns labels unchanged.",
    "command-evidence": "Ran `uv run pytest tests/test_labels.py`: 3 passed.",
    "test-discovery": "Test discovery: tests/test_labels.py::test_trim_edges",
    "runtime-detection": "Runtime: Python 3.12 from pyproject.toml.",
    "assumption-ledger": "Assumption: labels are plain strings.",
    "acceptance-criteria": "Acceptance criteria: done when test_trim_edges passes.",
    "scope": "Out of scope: label case.",
    "boundary": "Boundary: this split owns src/labels.py.",
    "zagrosi-plan-commands": f"Next: run {skill_ref('plan')} on 01-labels/spec.md.",
    "cross-cutting-concerns": "Cross-cutting: both splits use the label helper.",
    "accepted-review-items": "Accepted: REQ-001 now names the empty-label case.",
    "rejected-review-items": "Rejected: a new label module; rationale: one helper suffices.",
    "plan-edits": "Plan edits: codex-plan.md adds the empty-label case.",
}

EVIDENCE_TERMS = {
    "file-evidence": ["current state", "existing", "verified", "found in", "file tree", "rg --files", "grep"],
    "command-evidence": ["rg ", "rg --files", "pytest", "unittest", "npm test", "npm run", "uv run", "cargo test", "go test", "pnpm", "yarn", "bun "],
    "test-discovery": ["existing test", "tests discovered", "test command", "test matrix", "fixtures"],
    "runtime-detection": ["package.json", "pyproject.toml", "go.mod", "cargo.toml", "runtime", "framework"],
    "assumption-ledger": ["assumption", "unknown", "open question", "stop-line", "stop line"],
}

READINESS_TERMS = {
    "tdd": ["tests first", "expected failure", "red", "fixture"],
    "contract": ["contract", "interface", "schema", "result", "shape", "public api"],
    "commands": ["test command", "verification", "npm test", "pytest", "cargo test", "go test"],
    "rollback": ["rollback", "disable", "revert", "back out"],
    "ownership": ["owns", "ownership", "file tree", "modify", "create"],
}
