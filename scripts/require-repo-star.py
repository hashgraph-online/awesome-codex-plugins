#!/usr/bin/env python3
"""Publish the HOL Guard star merge gate on open pull request head commits.

The workflow that runs this script uses ``pull_request_target`` and checks out
only the default branch. It never executes pull-request code; it reads pull
request metadata and public HOL Guard star state, then writes one trusted commit status.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from urllib.parse import quote, urlencode

from require_repo_star_api import (
    ACTIONS_BOT_ID,
    HOL_GUARD_REPOSITORY,
    REPOSITORY_RE,
    STATUS_CONTEXT,
    GitHubApiError,
    PullRequest,
    StarCheckState,
    StarResolver,
    fetch_rollout_activation_time,
    github_api,
    list_open_pull_requests,
    pull_request_still_open,
    repository_path,
    valid_login,
)


def star_check_result(starred: bool, *, bot_exempt: bool = False, legacy_exempt: bool = False) -> tuple[str, str]:
    """Return the commit-status conclusion and contributor-facing description."""

    if bot_exempt:
        return "success", "Automation account exempt from the HOL Guard star requirement"
    if legacy_exempt:
        return "success", "Pull request opened before the HOL Guard star requirement"
    if starred:
        return "success", "Pull request author stars HOL Guard"
    return "failure", "Author's HOL Guard star is not visible to GitHub's API"


def fetch_star_check_state(repository: str, head_sha: str, token: str) -> StarCheckState:
    """Read the newest HOL Guard star commit status for one commit through REST."""

    for page in range(1, 11):
        payload = github_api(
            repository_path(
                repository,
                f"/commits/{quote(head_sha, safe='')}/statuses?{urlencode({'per_page': 100, 'page': page})}",
            ),
            token,
        )
        if not isinstance(payload, list):
            raise RuntimeError("GitHub returned invalid commit statuses")
        for item in payload:
            if not isinstance(item, dict) or item.get("context") != STATUS_CONTEXT:
                continue
            state = item.get("state")
            if not isinstance(state, str):
                raise RuntimeError(f"GitHub returned an invalid {STATUS_CONTEXT} state")
            state = state.lower()
            if state not in {"error", "failure", "pending", "success"}:
                raise RuntimeError(f"GitHub returned an invalid {STATUS_CONTEXT} state")
            completed = state in {"error", "failure", "success"}
            creator = item.get("creator")
            return StarCheckState(
                database_id=None,
                status="completed" if completed else state,
                conclusion=state if completed else None,
                from_actions=isinstance(creator, dict) and creator.get("id") == ACTIONS_BOT_ID,
            )
        if len(payload) < 100:
            break
    return StarCheckState(None, None, None)


def publish_star_check(
    repository: str,
    pull: PullRequest,
    starred: bool,
    run_url: str,
    token: str,
    *,
    dry_run: bool = False,
    bot_exempt: bool = False,
    legacy_exempt: bool = False,
) -> str:
    """Publish the trusted commit status."""

    conclusion, description = star_check_result(starred, bot_exempt=bot_exempt, legacy_exempt=legacy_exempt)
    state = pull.star_check if pull.star_check is not None else fetch_star_check_state(repository, pull.head_sha, token)
    if state.matches(conclusion):
        print(f"Unchanged {STATUS_CONTEXT} for PR #{pull.number}: {conclusion}")
        return conclusion

    if dry_run:
        print(f"Dry run: would publish {STATUS_CONTEXT} for PR #{pull.number}: {conclusion}")
        return conclusion

    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Use --dry-run locally or dispatch the Require HOL Guard Star workflow to publish")

    status_payload = {
        "state": conclusion,
        "target_url": run_url,
        "description": description,
        "context": STATUS_CONTEXT,
    }
    github_api(
        repository_path(repository, f"/statuses/{quote(pull.head_sha, safe='')}"),
        token,
        method="POST",
        payload=status_payload,
    )
    print(f"Published {STATUS_CONTEXT} for PR #{pull.number}: {conclusion}")
    return conclusion


def positive_int(value: str) -> int:
    try:
        number = int(value, 10)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be a positive integer") from error
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def login_argument(value: str) -> str:
    if not valid_login(value):
        raise argparse.ArgumentTypeError("must be a valid GitHub login")
    return value


def star_check_needs_update(pull: PullRequest, starred: bool) -> bool:
    desired = "success" if starred else "failure"
    state = pull.star_check
    return state is None or not state.matches(desired)


def group_pull_requests_by_head(pulls: list[PullRequest]) -> list[list[PullRequest]]:
    groups: dict[str, list[PullRequest]] = {}
    for pull in pulls:
        groups.setdefault(pull.head_sha, []).append(pull)
    return list(groups.values())


def pull_group_starred(pulls: list[PullRequest], resolver: StarResolver) -> tuple[bool, bool]:
    human_authors: list[str] = []
    seen: set[str] = set()
    for pull in pulls:
        if pull.is_automation_author():
            continue
        normalized = pull.author_login.lower()
        if normalized in seen:
            continue
        seen.add(normalized)
        human_authors.append(pull.author_login)
    if not human_authors:
        return True, True
    return all(resolver.author_starred(author) for author in human_authors), False


def pull_group_requires_hol_guard_star(pulls: list[PullRequest], activates_at: datetime) -> bool:
    """Return whether any pull request in a shared-head group postdates the rollout."""

    return any(pull.created_at >= activates_at for pull in pulls)


def pull_group_still_open(repository: str, pulls: list[PullRequest], token: str) -> bool:
    return any(pull_request_still_open(repository, pull, token) for pull in pulls)


def parse_args(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--pr-number", type=positive_int)
    parser.add_argument("--author", type=login_argument)
    parser.add_argument("--run-url", default=os.environ.get("STAR_GATE_RUN_URL", ""))
    parser.add_argument("--dry-run", action="store_true", help="evaluate PRs without writing statuses")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repository = args.repository.strip()
    token = os.environ.get("GITHUB_TOKEN", "").strip() or os.environ.get("GH_TOKEN", "").strip()
    if not REPOSITORY_RE.fullmatch(repository):
        print("ERROR: repository must be an owner/repository pair", file=sys.stderr)
        return 1
    if not token:
        print("ERROR: GITHUB_TOKEN or GH_TOKEN is required", file=sys.stderr)
        return 1
    if not args.run_url:
        print("ERROR: --run-url or STAR_GATE_RUN_URL is required", file=sys.stderr)
        return 1

    try:
        pulls = list_open_pull_requests(repository, token)
        pull_groups = group_pull_requests_by_head(pulls)
        if args.pr_number:
            pull_groups = [group for group in pull_groups if any(pull.number == args.pr_number for pull in group)]
        if args.author:
            author = args.author.lower()
            pull_groups = [group for group in pull_groups if any(pull.author_login.lower() == author for pull in group)]
        if not pull_groups:
            print("No matching open pull requests found.")
            return 0
        rollout_activation_at = fetch_rollout_activation_time(repository, token)
    except (RuntimeError, GitHubApiError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    resolver = StarResolver(HOL_GUARD_REPOSITORY, token)
    errors: list[str] = []
    for group in pull_groups:
        primary = group[0]
        label = "/".join(f"#{pull.number}" for pull in group)
        try:
            legacy_exempt = not pull_group_requires_hol_guard_star(group, rollout_activation_at)
            if legacy_exempt:
                starred, bot_exempt = True, False
            else:
                enforced_pulls = [pull for pull in group if pull.created_at >= rollout_activation_at]
                starred, bot_exempt = pull_group_starred(enforced_pulls, resolver)
            should_publish = not star_check_needs_update(primary, starred) or pull_group_still_open(
                repository,
                group,
                token,
            )
            if should_publish:
                publish_star_check(
                    repository,
                    primary,
                    starred,
                    args.run_url,
                    token,
                    dry_run=args.dry_run,
                    bot_exempt=bot_exempt,
                    legacy_exempt=legacy_exempt,
                )
        except (RuntimeError, GitHubApiError) as error:
            errors.append(label)
            print(f"ERROR: could not update pull request {label}: {error}", file=sys.stderr)

    if errors:
        print(f"ERROR: HOL Guard star gate failed for {len(errors)} pull request group(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
