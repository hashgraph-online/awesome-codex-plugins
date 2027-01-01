"""The prompts for agents: a section writer's, one for each kind of reviewer, and the review board's passes."""

from __future__ import annotations

REVIEW_BOARD_PASSES = [
    "architecture",
    "test-strategy",
    "security-privacy",
    "migration-data",
    "product-ambiguity",
    "implementation-feasibility",
]

SECTION_DEPENDENCY_EVIDENCE = (
    "For dependencies the change uses, cite the plan's verified latest stable release and relevant "
    "migration or compatibility constraints. Return missing registry or upstream evidence to the planner "
    "before choosing a version."
)

PROMPT_TYPES = {
    "codebase-researcher": "Research the existing codebase for relevant files, patterns, tests, risks, and commands. Return concise findings only.",
    "spec-reviewer": "Review the normalized spec for missing requirements, ambiguous acceptance criteria, scope drift, and unverified assumptions.",
    "security-reviewer": "Review the plan or implementation for auth, privacy, data exposure, injection, secrets, and abuse cases. Return severity-ranked findings.",
    "test-strategist": "Review test strategy. Identify missing tests, brittle fixtures, untestable design, and the smallest useful red/green path.",
    "section-writer": (
        "Write one bounded implementation section: IDs, dependencies, exact owned paths, tests first, "
        "contracts, risks, rollback, and acceptance. Reference the plan; do not copy it. "
        + SECTION_DEPENDENCY_EVIDENCE
    ),
    "release-reviewer": "Review final readiness for rollout, rollback, docs, observability, migration safety, and residual risks.",
    "implementation-reviewer": "Review changed code against the original source requirements and section file. Reject assumptions that narrow the source promise. Check caller-level regressions against the unchanged baseline, concrete cleanup gains and justified deferrals. Prioritize correctness, security, scope drift, and missing tests. Respect exclusions and retiring components. Name the downstream assumption most at risk and a distinguishing check.",
}

SECTION_PROMPT = """Write ONLY `{section}.md` as raw Markdown.

Read the index `{index_path}` and section format `{format_path}`.
Apply `{depth}` investigation/review depth: `{depth_path}`.
Follow `{engineering_path}`. Use shared contracts from `{plan_path}` if it is
another existing file. Clarify only from `{source_path}`.
{dependency_evidence}

{max_words} words max. Do not copy context. Cite REQ/DEC/RISK IDs.
Canonical compact sections require ## Contract, ## Owned files, ## Evidence and ## Review.
Map each ### REQ-* to Source, Behavior, Expected, Command. Preserve source IDs; never add IDs to the brief.
Specify inputs/outputs/errors, exact ownership, expected test failure, verification and rollback.
Reserve ## Decisions and ## Risks for material details; put other facts in evidence.
Other sections link shared contracts and record local changes. Detached sections use the physical format.
Include literal `Verdict: pass` or `Verdict: fixed` and `Reviewed: <concrete scope and result>`.
Write implementation decisions only. No production code.
"""
