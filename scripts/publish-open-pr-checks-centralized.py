#!/usr/bin/env python3
"""Publish open-PR checks for the centralized catalog scanner policy.

Catalog-format and discovery failures remain blocking. Centralized scanner job
status is reported separately because the maintainer merge policy is based on
the numeric scanner score, not the action conclusion alone.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


PUBLISHER_PATH = Path(__file__).with_name("publish-open-pr-checks.py")
SPEC = importlib.util.spec_from_file_location("awesome_codex_publisher", PUBLISHER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"could not load {PUBLISHER_PATH}")
PUBLISHER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = PUBLISHER
SPEC.loader.exec_module(PUBLISHER)


# What went wrong, by the scan step that failed.
SCAN_PROBLEMS = (
    ("Check out contributed repository",
     "We could not download the repository. Check that the link is right and that the repository is public."),
    ("Prepare delivered catalog bundle",
     "We could not build the plugin for this entry. The most common reason: the repository has no valid "
     "`.codex-plugin/plugin.json` or portable `plugin.json`, or the name in it differs from the entry in the list."),
    ("Run HOL AI Plugin Scanner", "The scan of the repository did not reach 75 out of 100."),
    ("Scan delivered catalog bundle", "The scan of the plugin files did not reach 75 out of 100."),
)
SCAN_UNFINISHED = "The plugin scan did not finish, so there is no score yet."


def scan_problem(jobs: list[str]) -> str:
    """Say in plain words why the scan jobs of a pull request did not pass."""

    problems = [text for step, text in SCAN_PROBLEMS if f"failure: {step}" in jobs]
    return " ".join(problems) or SCAN_UNFINISHED


def sentence(reason: str) -> str:
    """Write one reason as a sentence. A project name or code at the start stays as it is."""

    reason = reason.strip().rstrip(".;")
    first = reason.split(" ", 1)[0]
    if first.isalpha() and first.islower():
        reason = reason[0].upper() + reason[1:]
    return f"{reason}."


def check_summary(result: dict[str, object], scanner_jobs: dict[int, list[str]]) -> tuple[str, str, str]:
    number = result.get("pr_number")
    state = result.get("state")
    reasons = result.get("failure_reasons")
    if not isinstance(number, int) or not isinstance(state, str):
        raise RuntimeError("validator returned an invalid PR result")

    if state == "success":
        return (
            "success",
            "Contribution requirements passed",
            "No new Community Plugins entries require validation in this pull request.",
        )

    if state == "failure":
        failure_lines = reasons if isinstance(reasons, list) else []
        details = "; ".join(item for item in failure_lines if isinstance(item, str))
        return (
            "failure",
            "Catalog validation failed",
            PUBLISHER.one_paragraph(
                f"Catalog validation failed: {details or 'the catalog change could not be validated against the pull request source.'}"
            ),
        )

    if state == "scan":
        jobs = scanner_jobs.get(number, [])
        if jobs and all(conclusion == "success" for conclusion in jobs):
            return (
                "success",
                "Centralized score threshold passed",
                f"All {len(jobs)} centralized scanner job(s) met the score threshold of 75/100; finding severities are advisory.",
            )
        return ("failure", "Plugin check failed", scan_problem(jobs))

    raise RuntimeError(f"unknown validator result state: {state}")


def remediation_comment(
    result: dict[str, object],
    conclusion: str,
    check_title: str,
    summary: str,
    run_url: str,
    guard_candidates: list[dict[str, object]] | None = None,
) -> str:
    if conclusion == "success":
        if result.get("state") == "scan":
            message = "✅ **Check passed.** The plugin scan scored at least 75 out of 100."
        else:
            message = "✅ **Check passed.** This pull request adds no new plugin entries to check."
        guard_note = PUBLISHER.guard_opportunity_sentence(guard_candidates)
        return PUBLISHER.with_marker(
            f"{message} You do not need to do anything. [See the run]({run_url}).",
            guard_note,
        )

    reasons = result.get("failure_reasons")
    failure_lines = [item for item in reasons if isinstance(item, str)] if isinstance(reasons, list) else []
    details = " ".join(sentence(item) for item in failure_lines if item.strip()) or summary
    requirements = "https://github.com/hashgraph-online/awesome-codex-plugins/blob/main/CONTRIBUTING.md"
    if details == SCAN_UNFINISHED:
        fix = "**What to do:** Look at the run. If it does not point to your repository, wait for the next check."
    elif result.get("state") == "scan":
        fix = (
            f"**What to do:** Fix this in your repository. The [requirements]({requirements}) show the files a plugin needs, "
            f"and the [scanner guide]({PUBLISHER.SCANNER_GUIDE_URL}) shows how to run the scan yourself. "
            "A listing needs at least 75 out of 100."
        )
    else:
        fix = f"**What to do:** Correct the entry in this pull request. The [requirements]({requirements}) show the format."
    return PUBLISHER.with_marker(
        f"❌ **Check failed.** {details} [See the run]({run_url}).",
        f"{fix} The check runs again after each push to this pull request, and once a day.",
        PUBLISHER.guard_opportunity_sentence(guard_candidates),
    )


PUBLISHER.check_summary = check_summary
PUBLISHER.remediation_comment = remediation_comment


if __name__ == "__main__":
    raise SystemExit(PUBLISHER.main())
