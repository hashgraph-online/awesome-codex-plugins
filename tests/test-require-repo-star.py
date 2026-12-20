from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts/require-repo-star.py"
SPEC = importlib.util.spec_from_file_location("require_repo_star", SCRIPT_PATH)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def pull_payload(
    number: int = 7,
    author: str = "octocat",
    head_sha: str = "a" * 40,
    state: str = "open",
    author_type: str = "User",
) -> dict[str, object]:
    return {
        "number": number,
        "state": state,
        "title": "Add example plugin",
        "user": {"login": author, "type": author_type},
        "head": {"sha": head_sha},
    }


def stargazer_listing(*logins: str, total_count: int | None = None) -> MODULE.StargazerListing:
    return MODULE.StargazerListing(
        frozenset(login.lower() for login in logins),
        len(logins) if total_count is None else total_count,
    )


def pull(number: int = 7, author: str = "octocat") -> MODULE.PullRequest:
    return MODULE.PullRequest(
        number=number,
        title="Add example plugin",
        author_login=author,
        head_sha="a" * 40,
    )


def graphql_pr_node(
    number: int = 7,
    author: str = "octocat",
    contexts: list[dict[str, object]] | None = None,
    total_count: int | None = None,
    author_type: str = "User",
) -> dict[str, object]:
    context_nodes = contexts if contexts is not None else []
    return {
        "number": number,
        "title": "Add example plugin",
        "headRefOid": "a" * 40,
        "author": {"__typename": author_type, "login": author},
        "commits": {
            "nodes": [
                {
                    "commit": {
                        "statusCheckRollup": {
                            "contexts": {
                                "totalCount": len(context_nodes) if total_count is None else total_count,
                                "nodes": context_nodes,
                            }
                        }
                    }
                }
            ]
        },
    }


def graphql_page(nodes: list[dict[str, object]], *, has_next: bool = False, cursor: str | None = None) -> dict[str, object]:
    return {
        "repository": {
            "pullRequests": {
                "nodes": nodes,
                "pageInfo": {"hasNextPage": has_next, "endCursor": cursor},
            }
        }
    }


class RequireRepoStarTests(unittest.TestCase):
    def test_parse_pull_request_accepts_user_and_bot_authors(self) -> None:
        user_pull = MODULE.parse_pull_request(pull_payload())
        bot_pull = MODULE.parse_pull_request(pull_payload(author="dependabot[bot]", author_type="Bot"))
        self.assertEqual(user_pull.author_login, "octocat")
        self.assertFalse(user_pull.is_automation_author())
        legacy_hyphen_pull = MODULE.parse_pull_request(pull_payload(author="escott-"))
        self.assertEqual(legacy_hyphen_pull.author_login, "escott-")
        self.assertEqual(bot_pull.author_login, "dependabot[bot]")
        self.assertTrue(bot_pull.is_automation_author())

    def test_parse_pull_request_rejects_unsafe_or_missing_identities(self) -> None:
        for author in ("bad/login", "", "octocat[bot]extra"):
            with self.subTest(author=author), self.assertRaisesRegex(RuntimeError, "author login"):
                MODULE.parse_pull_request(pull_payload(author=author))
        with self.assertRaisesRegex(RuntimeError, "head SHA"):
            MODULE.parse_pull_request(pull_payload(head_sha="not-a-sha"))

    def test_manual_pull_request_number_skips_closed_pull_requests(self) -> None:
        for state, expected in (("open", 1), ("closed", 0)):
            with self.subTest(state=state), patch.object(
                MODULE,
                "github_api",
                return_value=pull_payload(state=state),
            ):
                pulls = MODULE.list_open_pull_requests("example/repo", "test-token", 7)
            self.assertEqual(len(pulls), expected)

    def test_graphql_pull_parser_extracts_gate_commit_status_state(self) -> None:
        node = graphql_pr_node(contexts=[
            {"__typename": "StatusContext", "context": MODULE.STATUS_CONTEXT, "state": "FAILURE", "createdAt": "2026-01-01T00:00:00Z"},
            {"__typename": "StatusContext", "context": "Unrelated", "state": "SUCCESS", "createdAt": "2026-01-01T00:02:00Z"},
            {"__typename": "StatusContext", "context": MODULE.STATUS_CONTEXT, "state": "SUCCESS", "createdAt": "2026-01-01T00:01:00Z"},
        ])
        parsed = MODULE.parse_graphql_pull_request(node)
        self.assertEqual(parsed.number, 7)
        self.assertIsNone(parsed.star_check.database_id)
        self.assertEqual(parsed.star_check.status, "completed")
        self.assertEqual(parsed.star_check.conclusion, "success")

    def test_graphql_pull_parser_marks_truncated_contexts_unknown(self) -> None:
        parsed = MODULE.parse_graphql_pull_request(graphql_pr_node(contexts=[], total_count=101))
        self.assertIsNone(parsed.star_check)

    def test_graphql_pull_parser_uses_bot_actor_type(self) -> None:
        parsed = MODULE.parse_graphql_pull_request(graphql_pr_node(author="dependabot", author_type="Bot"))
        self.assertEqual(parsed.author_login, "dependabot")
        self.assertTrue(parsed.is_automation_author())

    def test_open_pull_request_query_requests_author_type(self) -> None:
        self.assertIn("author { __typename login }", MODULE.OPEN_PULL_REQUESTS_QUERY)
        self.assertIn("... on StatusContext", MODULE.OPEN_PULL_REQUESTS_QUERY)

    def test_graphql_open_pull_requests_paginates_with_cursor(self) -> None:
        responses = [
            graphql_page([graphql_pr_node(7, "octocat")], has_next=True, cursor="cursor-2"),
            graphql_page([graphql_pr_node(8, "other-user")], has_next=False),
        ]
        with patch.object(MODULE, "github_graphql", side_effect=responses) as graphql:
            pulls = MODULE.list_open_pull_requests_graphql("example/repo", "test-token")
        self.assertEqual([item.number for item in pulls], [7, 8])
        self.assertEqual(graphql.call_args_list[0].args[1]["cursor"], None)
        self.assertEqual(graphql.call_args_list[1].args[1]["cursor"], "cursor-2")
        self.assertEqual(graphql.call_args_list[0].args[1]["owner"], "example")
        self.assertEqual(graphql.call_args_list[0].args[1]["name"], "repo")

    def test_graphql_errors_fail_closed(self) -> None:
        with patch.object(MODULE, "github_api", return_value={"errors": [{"message": "bad query"}]}), self.assertRaisesRegex(
            RuntimeError,
            "bad query",
        ):
            MODULE.github_graphql("query { viewer { login } }", {}, "test-token")

    def test_list_repository_stargazers_paginates_and_normalizes_logins(self) -> None:
        first_page = [{"login": f"user{index}"} for index in range(99)]
        first_page.append({"login": "OctoCat"})
        responses = [
            {"stargazers_count": 101},
            first_page,
            [{"user": {"login": "Second-User"}}],
        ]
        with patch.object(MODULE, "github_api", side_effect=responses) as api:
            stargazers = MODULE.list_repository_stargazers("example/repo", "test-token")
        self.assertIn("octocat", stargazers.logins)
        self.assertIn("second-user", stargazers.logins)
        self.assertEqual(stargazers.total_count, 101)
        self.assertEqual(api.call_args_list[0].args[0], "/repos/example/repo")
        self.assertIn("page=1", api.call_args_list[1].args[0])
        self.assertIn("page=2", api.call_args_list[2].args[0])

    def test_empty_stargazer_page_is_treated_as_access_redaction_when_stars_exist(self) -> None:
        with patch.object(
            MODULE,
            "github_api",
            side_effect=[{"stargazers_count": 3}, []],
        ), self.assertRaises(MODULE.StargazerAccessError):
            MODULE.list_repository_stargazers("example/repo", "test-token")

    def test_user_starred_repository_paginates_until_case_insensitive_match(self) -> None:
        first_page = [{"full_name": f"example/project-{index}"} for index in range(100)]
        responses = [first_page, [{"full_name": "Example/Repo"}]]
        with patch.object(MODULE, "github_api", side_effect=responses) as api:
            self.assertTrue(MODULE.user_starred_repository("example/repo", "octocat", "test-token"))
        self.assertEqual(api.call_count, 2)
        self.assertIn("sort=created", api.call_args_list[0].args[0])

    def test_user_starred_repository_returns_false_on_short_page_without_match(self) -> None:
        with patch.object(MODULE, "github_api", return_value=[{"full_name": "example/other"}]):
            self.assertFalse(MODULE.user_starred_repository("example/repo", "octocat", "test-token"))

    def test_resolver_uses_repository_membership_without_user_fallback(self) -> None:
        resolver = MODULE.StarResolver("example/repo", "test-token")
        with patch.object(MODULE, "list_repository_stargazers", return_value=stargazer_listing("octocat")), patch.object(
            MODULE,
            "user_starred_repository",
            side_effect=AssertionError("fallback must not be used for a repository-list positive"),
        ):
            self.assertTrue(resolver.author_starred("OctoCat"))

    def test_resolver_uses_negative_repository_membership_without_user_fallback(self) -> None:
        resolver = MODULE.StarResolver("example/repo", "test-token")
        with patch.object(MODULE, "list_repository_stargazers", return_value=stargazer_listing()), patch.object(
            MODULE,
            "user_starred_repository",
            side_effect=AssertionError("fallback is only for unavailable repository listings"),
        ):
            self.assertFalse(resolver.author_starred("octocat"))

    def test_resolver_uses_user_fallback_for_author_missing_from_partial_listing(self) -> None:
        resolver = MODULE.StarResolver("example/repo", "test-token")
        listing = stargazer_listing("visible-user", total_count=2)
        with patch.object(MODULE, "list_repository_stargazers", return_value=listing), patch.object(
            MODULE,
            "user_starred_repository",
            return_value=True,
        ) as user_lookup:
            self.assertTrue(resolver.author_starred("octocat"))
        user_lookup.assert_called_once_with("example/repo", "octocat", "test-token")

    def test_resolver_does_not_use_user_fallback_for_partial_listing_positive(self) -> None:
        resolver = MODULE.StarResolver("example/repo", "test-token")
        listing = stargazer_listing("visible-user", total_count=2)
        with patch.object(MODULE, "list_repository_stargazers", return_value=listing), patch.object(
            MODULE,
            "user_starred_repository",
            side_effect=AssertionError("repository-list positives remain authoritative"),
        ):
            self.assertTrue(resolver.author_starred("Visible-User"))

    def test_resolver_falls_back_when_repository_listing_is_restricted(self) -> None:
        for status in (401, 403, 404):
            with self.subTest(status=status):
                resolver = MODULE.StarResolver("example/repo", "test-token")
                with patch.object(
                    MODULE,
                    "list_repository_stargazers",
                    side_effect=MODULE.GitHubApiError("denied", status),
                ), patch.object(MODULE, "user_starred_repository", return_value=False):
                    self.assertFalse(resolver.author_starred("octocat"))

    def test_resolver_preserves_transient_repository_api_failures(self) -> None:
        resolver = MODULE.StarResolver("example/repo", "test-token")
        with patch.object(
            MODULE,
            "list_repository_stargazers",
            side_effect=MODULE.GitHubApiError("server error", 500),
        ), self.assertRaisesRegex(MODULE.GitHubApiError, "server error"):
            resolver.author_starred("octocat")

    def test_failure_status_result_describes_the_requirement(self) -> None:
        conclusion, description = MODULE.star_check_result(False)
        self.assertEqual(conclusion, "failure")
        self.assertEqual(description, "Pull request author must star this repository")

    def test_bot_status_result_succeeds_with_automation_exemption(self) -> None:
        conclusion, description = MODULE.star_check_result(True, bot_exempt=True)
        self.assertEqual(conclusion, "success")
        self.assertEqual(description, "Automation account exempt from repository star requirement")

    def test_publish_star_check_skips_unchanged_graphql_state_without_rest(self) -> None:
        up_to_date = MODULE.PullRequest(
            number=7,
            title="Add example plugin",
            author_login="octocat",
            head_sha="a" * 40,
            star_check=MODULE.StarCheckState(database_id=11, status="completed", conclusion="failure"),
        )
        with patch.object(MODULE, "github_api", side_effect=AssertionError("unchanged checks must not call REST")):
            conclusion = MODULE.publish_star_check(
                "example/repo",
                up_to_date,
                False,
                "https://example.test/run",
                "test-token",
            )
        self.assertEqual(conclusion, "failure")

    def test_publish_star_check_dry_run_does_not_write(self) -> None:
        missing = MODULE.PullRequest(
            number=7,
            title="Add example plugin",
            author_login="octocat",
            head_sha="a" * 40,
            star_check=MODULE.StarCheckState(database_id=None, status=None, conclusion=None),
        )
        with patch.object(MODULE, "github_api", side_effect=AssertionError("dry run must not write")):
            conclusion = MODULE.publish_star_check(
                "example/repo",
                missing,
                False,
                "https://example.test/run",
                "test-token",
                dry_run=True,
            )
        self.assertEqual(conclusion, "failure")

    def test_fetch_star_check_state_uses_newest_matching_commit_status(self) -> None:
        payload = [
            {"id": 11, "context": MODULE.STATUS_CONTEXT, "state": "success"},
            {"id": 10, "context": "Unrelated", "state": "failure"},
            {"id": 9, "context": MODULE.STATUS_CONTEXT, "state": "failure"},
        ]
        with patch.object(MODULE, "github_api", return_value=payload) as api:
            state = MODULE.fetch_star_check_state("example/repo", "a" * 40, "test-token")
        self.assertEqual(api.call_args_list[0].args[0], "/repos/example/repo/commits/" + "a" * 40 + "/statuses?per_page=100&page=1")
        self.assertEqual(state.status, "completed")
        self.assertEqual(state.conclusion, "success")

    def test_publish_star_check_posts_commit_status(self) -> None:
        responses = [
            [],
            {"id": 20},
        ]
        with patch.object(MODULE, "github_api", side_effect=responses) as api:
            conclusion = MODULE.publish_star_check(
                "example/repo",
                pull(),
                False,
                "https://example.test/run",
                "test-token",
            )
        self.assertEqual(conclusion, "failure")
        self.assertEqual(len(api.call_args_list), 2)
        self.assertFalse(any("/check-runs" in call.args[0] for call in api.call_args_list))

        status_create = api.call_args_list[1]
        self.assertEqual(status_create.args[0], "/repos/example/repo/statuses/" + "a" * 40)
        self.assertEqual(status_create.kwargs["method"], "POST")
        status_payload = status_create.kwargs["payload"]
        self.assertEqual(status_payload["context"], MODULE.STATUS_CONTEXT)
        self.assertEqual(status_payload["state"], "failure")
        self.assertEqual(status_payload["target_url"], "https://example.test/run")
        self.assertEqual(status_payload["description"], "Pull request author must star this repository")

    def test_main_marks_bot_success_without_resolving_user_stars(self) -> None:
        bot_pull = MODULE.PullRequest(
            number=9,
            title="Bump scanner action",
            author_login="dependabot",
            head_sha="a" * 40,
            author_is_bot=True,
        )
        with patch.dict(MODULE.os.environ, {"GITHUB_TOKEN": "test-token"}, clear=True), patch.object(
            MODULE,
            "list_open_pull_requests",
            return_value=[bot_pull],
        ), patch.object(MODULE, "StarResolver") as resolver_class, patch.object(
            MODULE,
            "pull_request_still_open",
            return_value=True,
        ), patch.object(MODULE, "publish_star_check", return_value="success") as publish:
            result = MODULE.main([
                "--repository",
                "example/repo",
                "--run-url",
                "https://example.test/run",
            ])
        self.assertEqual(result, 0)
        resolver_class.return_value.author_starred.assert_not_called()
        publish.assert_called_once()
        self.assertTrue(publish.call_args.kwargs["bot_exempt"])

    def test_main_filters_author_before_resolving_or_publishing(self) -> None:
        pulls = [pull(7, "octocat"), pull(8, "other-user")]
        with patch.dict(MODULE.os.environ, {"GITHUB_TOKEN": "test-token"}, clear=True), patch.object(
            MODULE,
            "list_open_pull_requests",
            return_value=pulls,
        ), patch.object(MODULE, "StarResolver") as resolver_class, patch.object(
            MODULE,
            "pull_request_still_open",
            return_value=True,
        ), patch.object(MODULE, "publish_star_check", return_value="success") as publish:
            resolver_class.return_value.author_starred.return_value = True
            result = MODULE.main([
                "--repository",
                "example/repo",
                "--author",
                "octocat",
                "--run-url",
                "https://example.test/run",
            ])
        self.assertEqual(result, 0)
        resolver_class.return_value.author_starred.assert_called_once_with("octocat")
        publish.assert_called_once()
        self.assertEqual(publish.call_args.args[1].number, 7)

    def test_main_does_not_recheck_open_state_when_graphql_result_is_already_current(self) -> None:
        current = MODULE.PullRequest(
            number=7,
            title="Add example plugin",
            author_login="octocat",
            head_sha="a" * 40,
            star_check=MODULE.StarCheckState(database_id=11, status="completed", conclusion="success"),
        )
        with patch.dict(MODULE.os.environ, {"GITHUB_TOKEN": "test-token"}, clear=True), patch.object(
            MODULE,
            "list_open_pull_requests",
            return_value=[current],
        ), patch.object(MODULE, "StarResolver") as resolver_class, patch.object(
            MODULE,
            "pull_request_still_open",
            side_effect=AssertionError("current checks do not need a second open-state read"),
        ), patch.object(MODULE, "publish_star_check", return_value="success") as publish:
            resolver_class.return_value.author_starred.return_value = True
            result = MODULE.main([
                "--repository",
                "example/repo",
                "--run-url",
                "https://example.test/run",
            ])
        self.assertEqual(result, 0)
        publish.assert_called_once()

    def test_main_skips_pull_request_closed_before_publish(self) -> None:
        with patch.dict(MODULE.os.environ, {"GITHUB_TOKEN": "test-token"}, clear=True), patch.object(
            MODULE,
            "list_open_pull_requests",
            return_value=[pull()],
        ), patch.object(MODULE, "StarResolver"), patch.object(
            MODULE,
            "pull_request_still_open",
            return_value=False,
        ), patch.object(MODULE, "publish_star_check") as publish:
            result = MODULE.main([
                "--repository",
                "example/repo",
                "--run-url",
                "https://example.test/run",
            ])
        self.assertEqual(result, 0)
        publish.assert_not_called()

    def test_workflow_is_trusted_and_expression_safe(self) -> None:
        root = Path(__file__).resolve().parents[1]
        workflow_path = root / ".github/workflows/require-repo-star.yml"
        workflow = yaml.safe_load(workflow_path.read_text(encoding="utf-8"))
        triggers = workflow.get("on", workflow.get(True))
        self.assertIn("pull_request_target", triggers)
        self.assertEqual(triggers["watch"]["types"], ["started"])
        self.assertIn("workflow_dispatch", triggers)
        self.assertEqual(workflow["permissions"], {})
        self.assertFalse(workflow["concurrency"]["cancel-in-progress"])

        job = workflow["jobs"]["publish"]
        self.assertEqual(
            job["permissions"],
            {"contents": "write", "pull-requests": "read", "statuses": "write"},
        )
        checkout = job["steps"][0]
        self.assertTrue(checkout["uses"].startswith("actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683"))
        self.assertEqual(checkout["with"]["ref"], "${{ github.event.repository.default_branch }}")
        self.assertFalse(checkout["with"]["persist-credentials"])
        run_steps = [step["run"] for step in job["steps"] if "run" in step]
        self.assertTrue(run_steps)
        for script in run_steps:
            self.assertNotIn("${{", script)
        self.assertIn('python3 scripts/require-repo-star.py "${gate_args[@]}"', run_steps[-1])


if __name__ == "__main__":
    unittest.main()
