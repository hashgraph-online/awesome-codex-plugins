"""nicodeen's own names and the names it writes into repositories, with the patterns, plan files and depths every module shares."""

from __future__ import annotations

import re

FEATURE_MAP = ".nicodeen/features.json"

STATUS_FILE = "status.json"

PLAN_CONFIGS = ("zagrosi_plan_config.json", "deep_plan_config.json")

SPLIT_RE = re.compile(r"^\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*$")

SECTION_RE = re.compile(r"^section-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*$")

REQ_ID_RE = re.compile(r"\bREQ-[A-Z0-9][A-Z0-9-]*\b")

FILE_PATH_RE = re.compile(
    r"`?[\w./-]+\.(?:avif|css|gif|go|htm|html|ico|java|jpeg|jpg|js|json|jsx|less|md|php|png|py|rb|rs|sass|scss|sh|sql|svg|toml|ts|tsx|webp|yaml|yml)(?:`|\b)"
)

OWNED_PATH_RE = re.compile(r"^(?!/)(?!.*(?:^|/)\.{1,2}(?:/|$))(?!.*//)[\w.-]+(?:/[\w.-]+)*$")

# DEC-003: names written into users' repositories, current name first. Forge-era names stay
# readable and writable: existing state keeps receiving writes under the name it already has.
META_BLOCKS = (("NICODEEN_META", "END_NICODEEN_META"), ("FORGE_META", "END_FORGE_META"))

LEGACY_META_BLOCK = ("DEEP_META", "END_DEEP_META")

SCAFFOLD_MARKERS = ("<!-- NICODEEN_SCAFFOLD -->", "<!-- FORGE_SCAFFOLD -->")

STATE_DIRS = (".nicodeen", ".forge")

# attest-build writes statements under the first; Forge-era statements under the other still verify.
EVIDENCE_DIRS = tuple(f"{name}/evidence" for name in STATE_DIRS)

# What plan commands write under a state directory. A plan at a repository root shares its state directories
# with repository markers such as team.json, so only these decide which name holds the plan's outputs.
PLAN_OUTPUTS = ("packets", "tdd-skeletons", "scores", "report.html", "trials")

# Folders inside a state folder that hooks write at any time: the guard's log, the briefs' records and the lock on the
# lessons, when each hook was last called and, in a project without Git, the saved states. Receipts and team plans skip them.
HOOK_FOLDERS = ("guardrails", "briefs", "hooks", "undo")

PROGRESS_FILES = ("nicodeen-progress.json", "forge-progress.json")

# The lock files a plan keeps, relative to its implementation folder. A .gitignore there names exactly these, so
# `git add -A` leaves them out of commits.
PLAN_LOCKS = (".mutable-state.lock", *(f"{name}.lock" for name in PROGRESS_FILES), "debug.json.lock",
              "code_review/integrity.json.lock", "code_review/exhibits.json.lock", "code_review/rules.json.lock")
# A findings record's lock sits beside its saved review, in code_review or a folder below it, and is named for the
# review, so the .gitignore names those locks by this ending.
FINDINGS_LOCK_SUFFIX = ".findings.json.lock"

TEAM_REFS = ("refs/heads/nicodeen/team", "refs/heads/forge/team")

REF_NAMESPACES = ("refs/nicodeen/", "refs/forge/")

# Sealed tests: new seals write the current form; Forge-era seals keep theirs and still verify.
SEALED_REFS = tuple(f"{namespace}sealed/" for namespace in REF_NAMESPACES)

REQUIREMENT_MARKERS = ("nicodeen-req:", "forge-req:")

CANARY_PREFIXES = ("nicodeen-canary-", "forge-canary-")

# Mutation and coverage commands receive each variable under every prefix.
ENV_PREFIXES = ("NICODEEN", "FORGE")

# Product identity: plugin, marketplace, repository and skill names live only here.
PRODUCT = "nicodeen"
SELF_TEST_SESSION = f"{PRODUCT}-self-test"  # Hook probes in this session leave no record.

PLUGIN = "nicodeen"

MARKETPLACE = "zagrosi"

PLUGIN_ID = f"{PLUGIN}@{MARKETPLACE}"

# DEC-004: the Forge-era install that doctor and update-check report and install disables.
LEGACY_PLUGIN_ID = "zagrosi-forge@zagrosi"

REPOSITORY = "zagrosi-code/nicodeen"

REPOSITORY_URL = f"https://github.com/{REPOSITORY}"

SKILLS = {"entry": "nicodeen", "project": "project", "plan": "plan", "implement": "implement",
          "cleanup": "cleanup", "usertest": "user-testing", "debug": "debug", "help": "help", "review": "review",
          "design": "design", "undo": "undo", "guardrails": "guardrails",
          "pull_request": "pull-request", "explain": "explain-code", "agents_md": "agents-md", "security": "security-check",
          "tests": "write-tests", "issues": "issues", "packages": "packages", "agent_ready": "agent-ready", "adopt": "adopt"}

LOCAL_TOOL_NAMES = ["gh", "codex", "claude", "gemini", "grok", "opencode", "qwen", "kimi", "copilot", "vibe", "ollama", "agy"]

LEGACY_PLAN_FILES = ("codex-plan.md", "claude-plan.md")

# Legacy host-prefixed names win; plan.md is the host-neutral name.
PLAN_FILES = (*LEGACY_PLAN_FILES, "plan.md")

DEFAULT_DEPTH = "lean"

DEPTH_MODES = {"lean", "fast", "standard", "deep"}

# The section review status of a lean plan with several sections: Finish's whole-change review replaces each
# fresh section review, and the final postflight needs rulings from a review that ran declaring every such section.
DEFERRED_REVIEW = "deferred"

PROJECT_CONTRACT_VERSION = "compact-v1"

LOCAL_GATE_COMMANDS = frozenset({
    "doctor", "status", "codebase-evidence", "lint-interview", "lint-project-manifest", "lint-plan",
    "lint-sections", "traceability", "lint-evidence", "lint-artifact-schema",
    "lint-review-integration", "lint-plan-artifacts", "lint-implementation-readiness", "forge-score", "score",
})

INTERVIEW_FILES = {
    "project": ["zagrosi_project_interview.md", "deep_project_interview.md"],
    "plan": ["codex-interview.md", "claude-interview.md"],
}


def skill_ref(role: str) -> str:
    """A skill's plugin-scoped name, as messages cite it."""
    return f"{PLUGIN}:{SKILLS[role]}"


SKILL_REFS = tuple(skill_ref(role) for role in SKILLS)

# A split's next command may name the plan skill the way earlier releases did.
PLAN_INVOCATIONS = (skill_ref("plan"), "zagrosi-plan")


# The next command of an area that is taken over as it is, where a unit to build has the plan skill's.
ADOPT_INVOCATIONS = (skill_ref("adopt"),)


def is_lean_depth(depth: str | None) -> bool:
    return depth in {"lean", "fast"}
