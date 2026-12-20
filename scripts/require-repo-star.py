#!/usr/bin/env python3
"""Publish the repository-star merge gate on open pull request head commits.

The workflow that runs this script uses ``pull_request_target`` and checks out
only the default branch. It never executes pull-request code; it reads pull
request metadata and public star state, then writes one trusted commit status.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

API_ROOT = "https://api.github.com"
STATUS_CONTEXT = "Repository Star Requirement"
USER_AGENT = "repository-star-gate"
REQUEST_TIMEOUT_SECONDS = 30
MAX_STAR_PAGES = 100
MAX_PULL_REQUEST_PAGES = 20
REPOSITORY_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")
USER_LOGIN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,99}$")
BOT_LOGIN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,99}\[bot\]$")


class GitHubApiError(RuntimeError):
    """A bounded GitHub API failure."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class StargazerAccessError(RuntimeError):
    """The repository stargazer list is unavailable or redacted."""


@dataclass(frozen=True)
class StarCheckState:
    database_id: int | None
    status: str | None
    conclusion: str | None


@dataclass(frozen=True)
class StargazerListing:
    logins: frozenset[str]
    total_count: int

    def complete(self) -> bool:
        return len(self.logins) >= self.total_count


@dataclass(frozen=True)
class PullRequest:
    number: int
    title: str
    author_login: str
    head_sha: str
    star_check: StarCheckState | None = None
    author_is_bot: bool = False

    def is_automation_author(self) -> bool:
        return self.author_is_bot or is_bot_login(self.author_login)


OPEN_PULL_REQUESTS_QUERY = """
query($owner: String!, $name: String!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequests(first: 50, states: OPEN, after: $cursor) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number
        title
        headRefOid
        author { __typename login }
        commits(last: 1) {
          nodes {
            commit {
              statusCheckRollup {
                contexts(first: 100) {
                  totalCount
                  nodes {
                    __typename
                    ... on StatusContext {
                      context
                      state
                      createdAt
                    }
                  }
                }
              }
            }
          }
        }
      }
    }
  }
}
"""


def valid_login(login: str) -> bool:
    return bool(USER_LOGIN_RE.fullmatch(login) or BOT_LOGIN_RE.fullmatch(login))


def is_bot_login(login: str) -> bool:
    return bool(BOT_LOGIN_RE.fullmatch(login))


def github_api(path: str, token: str, *, method: str = "GET", payload: object | None = None) -> object:
    """Call the GitHub REST API with a bounded, JSON-only request."""

    if not path.startswith("/"):
        raise ValueError("GitHub API paths must be absolute")
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "User-Agent": USER_AGENT,
    }
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    request = Request(
        f"{API_ROOT}{path}",
        headers=headers,
        method=method,
        data=data,
    )
    try:
        with urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace").strip()
        suffix = f": {detail}" if detail else ""
        raise GitHubApiError(f"GitHub API {method} {path} failed: HTTP {error.code}{suffix}", error.code) from error
    except (URLError, TimeoutError, OSError, json.JSONDecodeError) as error:
        raise GitHubApiError(f"GitHub API {method} {path} failed: {error}") from error


def github_graphql(query: str, variables: dict[str, object], token: str) -> dict[str, object]:
    """Run a bounded GitHub GraphQL query and surface API errors."""

    payload = github_api(
        "/graphql",
        token,
        method="POST",
        payload={"query": query, "variables": variables},
    )
    if not isinstance(payload, dict):
        raise RuntimeError("GitHub GraphQL returned a non-object response")
    errors = payload.get("errors")
    if isinstance(errors, list) and errors:
        messages = []
        for error in errors[:3]:
            message = error.get("message") if isinstance(error, dict) else None
            if isinstance(message, str):
                messages.append(message[:200])
        detail = "; ".join(messages) or "unknown GraphQL error"
        raise RuntimeError(f"GitHub GraphQL failed: {detail}")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise RuntimeError("GitHub GraphQL returned no data object")
    return data


def repository_path(repository: str, suffix: str = "") -> str:
    owner, name = repository.split("/", 1)
    return f"/repos/{quote(owner, safe='')}/{quote(name, safe='')}{suffix}"


def parse_pull_request(payload: object) -> PullRequest | None:
    """Validate one REST pull-request payload, returning None when closed."""

    if not isinstance(payload, dict) or payload.get("state", "open") != "open":
        return None
    number = payload.get("number")
    title = payload.get("title")
    user = payload.get("user")
    head = payload.get("head")
    author = user.get("login") if isinstance(user, dict) else None
    author_type = user.get("type") if isinstance(user, dict) else None
    head_sha = head.get("sha") if isinstance(head, dict) else None
    if not isinstance(number, int) or isinstance(number, bool) or number < 1:
        raise RuntimeError("pull request payload has an invalid number")
    if not isinstance(title, str):
        raise RuntimeError(f"pull request #{number} has an invalid title")
    if not isinstance(author, str) or not valid_login(author):
        raise RuntimeError(f"pull request #{number} has an invalid author login")
    if not isinstance(head_sha, str) or not SHA_RE.fullmatch(head_sha):
        raise RuntimeError(f"pull request #{number} has an invalid head SHA")
    return PullRequest(
        number=number,
        title=title,
        author_login=author,
        head_sha=head_sha.lower(),
        author_is_bot=author_type == "Bot",
    )


def graphql_enum(value: object) -> str | None:
    return value.lower() if isinstance(value, str) else None


def star_check_state_from_contexts(nodes: object) -> StarCheckState:
    """Extract the current repository-star commit status from GraphQL rollup nodes."""

    if nodes is None:
        return StarCheckState(None, None, None)
    if not isinstance(nodes, list):
        raise RuntimeError("GitHub GraphQL returned invalid status context nodes")
    matching: list[tuple[str, StarCheckState]] = []
    for node in nodes:
        if not isinstance(node, dict):
            continue
        if node.get("__typename") != "StatusContext" or node.get("context") != STATUS_CONTEXT:
            continue
        state = graphql_enum(node.get("state"))
        created_at = node.get("createdAt")
        if state not in {"error", "expected", "failure", "pending", "success"}:
            raise RuntimeError(f"GitHub GraphQL returned an invalid {STATUS_CONTEXT} state")
        if not isinstance(created_at, str):
            raise RuntimeError(f"GitHub GraphQL returned an invalid {STATUS_CONTEXT} creation time")
        matching.append((
            created_at,
            StarCheckState(
                database_id=None,
                status="completed" if state in {"error", "failure", "success"} else state,
                conclusion=state if state in {"error", "failure", "success"} else None,
            ),
        ))
    if not matching:
        return StarCheckState(None, None, None)
    return max(matching, key=lambda item: item[0])[1]


def parse_graphql_pull_request(node: object) -> PullRequest:
    """Validate one open pull request and its current star-gate check state."""

    if not isinstance(node, dict):
        raise RuntimeError("GitHub GraphQL returned a non-object pull request")
    number = node.get("number")
    title = node.get("title")
    author = node.get("author")
    author_login = author.get("login") if isinstance(author, dict) else None
    author_type = author.get("__typename") if isinstance(author, dict) else None
    head_sha = node.get("headRefOid")
    if not isinstance(number, int) or isinstance(number, bool) or number < 1:
        raise RuntimeError("GitHub GraphQL returned an invalid pull request number")
    if not isinstance(title, str):
        raise RuntimeError(f"pull request #{number} has an invalid title")
    if not isinstance(author_login, str) or not valid_login(author_login):
        raise RuntimeError(f"pull request #{number} has an invalid author login")
    if not isinstance(head_sha, str) or not SHA_RE.fullmatch(head_sha):
        raise RuntimeError(f"pull request #{number} has an invalid head SHA")

    context_nodes: object = None
    contexts_truncated = False
    commits = node.get("commits")
    commit_nodes = commits.get("nodes") if isinstance(commits, dict) else None
    if not isinstance(commit_nodes, list) or not commit_nodes:
        raise RuntimeError(f"pull request #{number} has no head commit status payload")
    first_commit = commit_nodes[0]
    commit = first_commit.get("commit") if isinstance(first_commit, dict) else None
    if not isinstance(commit, dict):
        raise RuntimeError(f"pull request #{number} has an invalid head commit status payload")
    rollup = commit.get("statusCheckRollup")
    contexts = rollup.get("contexts") if isinstance(rollup, dict) else None
    if isinstance(contexts, dict):
        context_nodes = contexts.get("nodes")
        total_count = contexts.get("totalCount")
        if not isinstance(context_nodes, list):
            raise RuntimeError(f"pull request #{number} has invalid status context nodes")
        if not isinstance(total_count, int) or isinstance(total_count, bool) or total_count < 0:
            raise RuntimeError(f"pull request #{number} has an invalid status context count")
        contexts_truncated = total_count > len(context_nodes)
    star_check = None if contexts_truncated else star_check_state_from_contexts(context_nodes)
    return PullRequest(
        number=number,
        title=title,
        author_login=author_login,
        head_sha=head_sha.lower(),
        star_check=star_check,
        author_is_bot=author_type == "Bot",
    )


def list_open_pull_requests_graphql(repository: str, token: str) -> list[PullRequest]:
    """List open pull requests and current gate state in batched GraphQL queries."""

    owner, name = repository.split("/", 1)
    pulls: list[PullRequest] = []
    cursor: str | None = None
    for _page in range(MAX_PULL_REQUEST_PAGES):
        data = github_graphql(
            OPEN_PULL_REQUESTS_QUERY,
            {"owner": owner, "name": name, "cursor": cursor},
            token,
        )
        repository_data = data.get("repository")
        connection = repository_data.get("pullRequests") if isinstance(repository_data, dict) else None
        if not isinstance(connection, dict):
            raise RuntimeError("GitHub GraphQL returned no pull request connection")
        nodes = connection.get("nodes")
        if not isinstance(nodes, list):
            raise RuntimeError("GitHub GraphQL returned invalid pull request nodes")
        pulls.extend(parse_graphql_pull_request(node) for node in nodes if node is not None)
        page_info = connection.get("pageInfo")
        if not isinstance(page_info, dict):
            raise RuntimeError("GitHub GraphQL returned invalid pull request pagination")
        if page_info.get("hasNextPage") is not True:
            return pulls
        end_cursor = page_info.get("endCursor")
        if not isinstance(end_cursor, str) or not end_cursor:
            raise RuntimeError("GitHub GraphQL returned no pull request page cursor")
        cursor = end_cursor
    raise RuntimeError(f"pull request pagination exceeded {MAX_PULL_REQUEST_PAGES} GraphQL pages")


def list_open_pull_requests(repository: str, token: str, pr_number: int | None = None) -> list[PullRequest]:
    """Return open pull requests without checking out untrusted code."""

    if pr_number is not None:
        payload = github_api(repository_path(repository, f"/pulls/{pr_number}"), token)
        pull = parse_pull_request(payload)
        return [pull] if pull is not None else []
    return list_open_pull_requests_graphql(repository, token)


def pull_request_still_open(repository: str, pull: PullRequest, token: str) -> bool:
    """Re-read a pull request just before publishing during long sweeps."""

    try:
        current = parse_pull_request(github_api(repository_path(repository, f"/pulls/{pull.number}"), token))
    except GitHubApiError as error:
        print(f"Could not re-check PR #{pull.number}; publishing anyway: {error}", file=sys.stderr)
        return True
    if current is None:
        print(f"Skipped PR #{pull.number}: closed before the star gate was published")
        return False
    if current.head_sha != pull.head_sha:
        print(f"Skipped PR #{pull.number}: head changed before the star gate was published")
        return False
    return True


def repository_star_count(repository: str, token: str) -> int:
    payload = github_api(repository_path(repository), token)
    if not isinstance(payload, dict):
        raise RuntimeError("GitHub returned invalid repository metadata")
    count = payload.get("stargazers_count")
    if not isinstance(count, int) or isinstance(count, bool) or count < 0:
        raise RuntimeError("GitHub returned an invalid repository star count")
    return count


def list_repository_stargazers(repository: str, token: str) -> StargazerListing:
    """Return visible repository stargazer logins and the total star count."""

    expected_count = repository_star_count(repository, token)
    stargazers: set[str] = set()
    for page in range(1, MAX_STAR_PAGES + 1):
        query = urlencode({"per_page": 100, "page": page})
        payload = github_api(repository_path(repository, f"/stargazers?{query}"), token)
        if not isinstance(payload, list):
            raise RuntimeError("GitHub returned an invalid stargazer list")
        for item in payload:
            user = item.get("user") if isinstance(item, dict) and isinstance(item.get("user"), dict) else item
            login = user.get("login") if isinstance(user, dict) else None
            if isinstance(login, str) and valid_login(login):
                stargazers.add(login.lower())
        if len(payload) < 100:
            break
    else:
        raise RuntimeError(f"stargazer pagination exceeded {MAX_STAR_PAGES} pages")

    if expected_count > 0 and not stargazers:
        raise StargazerAccessError("repository stargazer list is empty even though the repository has stars")
    return StargazerListing(frozenset(stargazers), expected_count)


def user_starred_repository(repository: str, author_login: str, token: str) -> bool:
    """Fallback check through the author's public starred-repository list."""

    target = repository.lower()
    for page in range(1, MAX_STAR_PAGES + 1):
        query = urlencode({"sort": "created", "direction": "desc", "per_page": 100, "page": page})
        payload = github_api(f"/users/{quote(author_login, safe='')}/starred?{query}", token)
        if not isinstance(payload, list):
            raise RuntimeError(f"GitHub returned an invalid starred-repository list for {author_login}")
        for item in payload:
            full_name = item.get("full_name") if isinstance(item, dict) else None
            if isinstance(full_name, str) and full_name.lower() == target:
                return True
        if len(payload) < 100:
            return False
    raise RuntimeError(f"starred-repository pagination for {author_login} exceeded {MAX_STAR_PAGES} pages")


class StarResolver:
    """Resolve author star state once per run.

    The complete repository stargazer list is authoritative when the
    installation token can read it. Public per-user star lists are only a
    fallback for restricted or partial stargazer-list responses.
    """

    def __init__(self, repository: str, token: str):
        self.repository = repository
        self.token = token
        self._repository_stargazers: StargazerListing | None = None
        self._repository_listing_failed = False
        self._user_cache: dict[str, bool] = {}

    def _use_user_fallback(self, reason: str) -> None:
        if not self._repository_listing_failed:
            print(f"Repository stargazer list unavailable ({reason}); using public per-user starred lists")
        self._repository_listing_failed = True

    def author_starred(self, author_login: str) -> bool:
        normalized = author_login.lower()
        if not self._repository_listing_failed:
            try:
                if self._repository_stargazers is None:
                    self._repository_stargazers = list_repository_stargazers(self.repository, self.token)
                    print(
                        "Loaded "
                        f"{len(self._repository_stargazers.logins)} of {self._repository_stargazers.total_count} "
                        "visible repository stargazer entries"
                    )
                if normalized in self._repository_stargazers.logins:
                    return True
                if self._repository_stargazers.complete():
                    return False
            except StargazerAccessError as error:
                self._use_user_fallback(str(error))
            except GitHubApiError as error:
                if error.status not in {401, 403, 404}:
                    raise
                self._use_user_fallback(f"HTTP {error.status}")

        if normalized not in self._user_cache:
            self._user_cache[normalized] = user_starred_repository(self.repository, author_login, self.token)
        return self._user_cache[normalized]


def star_check_result(starred: bool, *, bot_exempt: bool = False) -> tuple[str, str]:
    """Return the commit-status conclusion and contributor-facing description."""

    if bot_exempt:
        return "success", "Automation account exempt from repository star requirement"
    if starred:
        return "success", "Pull request author stars this repository"
    return "failure", "Pull request author must star this repository"


def fetch_star_check_state(repository: str, head_sha: str, token: str) -> StarCheckState:
    """Read the newest repository-star commit status for one commit through REST."""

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
            return StarCheckState(
                database_id=None,
                status="completed" if completed else state,
                conclusion=state if completed else None,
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
) -> str:
    """Publish the trusted commit status."""

    conclusion, description = star_check_result(starred, bot_exempt=bot_exempt)
    state = pull.star_check if pull.star_check is not None else fetch_star_check_state(repository, pull.head_sha, token)
    if state.status == "completed" and state.conclusion == conclusion:
        print(f"Unchanged {STATUS_CONTEXT} for PR #{pull.number}: {conclusion}")
        return conclusion

    if dry_run:
        print(f"Dry run: would publish {STATUS_CONTEXT} for PR #{pull.number}: {conclusion}")
        return conclusion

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
    return state is None or state.status != "completed" or state.conclusion != desired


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
        pulls = list_open_pull_requests(repository, token, args.pr_number)
        if args.author:
            author = args.author.lower()
            pulls = [pull for pull in pulls if pull.author_login.lower() == author]
        if not pulls:
            print("No matching open pull requests found.")
            return 0

        resolver = StarResolver(repository, token)
        for pull in pulls:
            bot_exempt = pull.is_automation_author()
            starred = bot_exempt or resolver.author_starred(pull.author_login)
            should_publish = not star_check_needs_update(pull, starred) or pull_request_still_open(
                repository,
                pull,
                token,
            )
            if should_publish:
                publish_star_check(
                    repository,
                    pull,
                    starred,
                    args.run_url,
                    token,
                    dry_run=args.dry_run,
                    bot_exempt=bot_exempt,
                )
    except (RuntimeError, GitHubApiError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
