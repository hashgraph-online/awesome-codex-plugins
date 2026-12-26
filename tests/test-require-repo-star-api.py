from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from require_repo_star_support import (  # noqa: E402
    API_MODULE,
    graphql_page,
    graphql_pr_node,
    pull_payload,
    stargazer_listing,
)


class RequireRepoStarTests(unittest.TestCase):
    def test_parse_pull_request_accepts_user_and_bot_authors(self) -> None:
        user_pull = API_MODULE.parse_pull_request(pull_payload())
        bot_pull = API_MODULE.parse_pull_request(pull_payload(author="dependabot[bot]", author_type="Bot"))
        self.assertEqual(user_pull.author_login, "octocat")
        self.assertEqual(user_pull.created_at.isoformat(), "2099-01-01T00:00:00+00:00")
        self.assertFalse(user_pull.is_automation_author())
        legacy_hyphen_pull = API_MODULE.parse_pull_request(pull_payload(author="escott-"))
        self.assertEqual(legacy_hyphen_pull.author_login, "escott-")
        self.assertEqual(bot_pull.author_login, "dependabot[bot]")
        self.assertTrue(bot_pull.is_automation_author())

    def test_parse_pull_request_rejects_missing_or_invalid_creation_time(self) -> None:
        payload = pull_payload()
        del payload["created_at"]
        with self.assertRaisesRegex(RuntimeError, "creation time"):
            API_MODULE.parse_pull_request(payload)
        with self.assertRaisesRegex(RuntimeError, "creation time"):
            API_MODULE.parse_pull_request(pull_payload(created_at="not-a-time"))

    def test_parse_pull_request_rejects_unsafe_or_missing_identities(self) -> None:
        for author in ("bad/login", "", "octocat[bot]extra"):
            with self.subTest(author=author), self.assertRaisesRegex(RuntimeError, "author login"):
                API_MODULE.parse_pull_request(pull_payload(author=author))
        with self.assertRaisesRegex(RuntimeError, "head SHA"):
            API_MODULE.parse_pull_request(pull_payload(head_sha="not-a-sha"))

    def test_manual_pull_request_number_skips_closed_pull_requests(self) -> None:
        for state, expected in (("open", 1), ("closed", 0)):
            with (
                self.subTest(state=state),
                patch.object(
                    API_MODULE,
                    "github_api",
                    return_value=pull_payload(state=state),
                ),
            ):
                pulls = API_MODULE.list_open_pull_requests("example/repo", "test-token", 7)
            self.assertEqual(len(pulls), expected)

    def test_graphql_pull_parser_extracts_gate_commit_status_state(self) -> None:
        node = graphql_pr_node(
            contexts=[
                {
                    "__typename": "StatusContext",
                    "context": API_MODULE.STATUS_CONTEXT,
                    "state": "FAILURE",
                    "createdAt": "2026-01-01T00:00:00Z",
                },
                {
                    "__typename": "StatusContext",
                    "context": "Unrelated",
                    "state": "SUCCESS",
                    "createdAt": "2026-01-01T00:02:00Z",
                },
                {
                    "__typename": "StatusContext",
                    "context": API_MODULE.STATUS_CONTEXT,
                    "state": "SUCCESS",
                    "creator": {"databaseId": API_MODULE.ACTIONS_BOT_ID},
                    "createdAt": "2026-01-01T00:01:00Z",
                },
            ]
        )
        parsed = API_MODULE.parse_graphql_pull_request(node)
        self.assertEqual(parsed.number, 7)
        self.assertEqual(parsed.created_at.isoformat(), "2099-01-01T00:00:00+00:00")
        self.assertIsNone(parsed.star_check.database_id)
        self.assertEqual(parsed.star_check.status, "completed")
        self.assertEqual(parsed.star_check.conclusion, "success")
        self.assertTrue(parsed.star_check.matches("success"))

    def test_newer_foreign_success_requires_refresh(self) -> None:
        status = {
            "__typename": "StatusContext",
            "context": API_MODULE.STATUS_CONTEXT,
            "state": "SUCCESS",
            "createdAt": "2026-01-01T00:00:00Z",
            "creator": {"databaseId": API_MODULE.ACTIONS_BOT_ID},
        }
        for creator in (None, {}, {"databaseId": 42}):
            latest = dict(status, creator=creator, createdAt="2026-01-01T00:01:00Z")
            parsed = API_MODULE.parse_graphql_pull_request(graphql_pr_node(contexts=[status, latest]))
            self.assertFalse(parsed.star_check.matches("success"))

    def test_graphql_pull_parser_rejects_missing_creation_time(self) -> None:
        node = graphql_pr_node()
        del node["createdAt"]
        with self.assertRaisesRegex(RuntimeError, "creation time"):
            API_MODULE.parse_graphql_pull_request(node)

    def test_graphql_pull_parser_marks_truncated_contexts_unknown(self) -> None:
        parsed = API_MODULE.parse_graphql_pull_request(graphql_pr_node(contexts=[], total_count=101))
        self.assertIsNone(parsed.star_check)

    def test_graphql_pull_parser_uses_bot_actor_type(self) -> None:
        parsed = API_MODULE.parse_graphql_pull_request(graphql_pr_node(author="dependabot", author_type="Bot"))
        self.assertEqual(parsed.author_login, "dependabot")
        self.assertTrue(parsed.is_automation_author())

    def test_fetch_rollout_activation_time_reads_the_marker_commit_time(self) -> None:
        payload = [{"commit": {"committer": {"date": "2026-12-26T16:45:00Z"}}}]
        with patch.object(API_MODULE, "github_api", return_value=payload) as api:
            activation = API_MODULE.fetch_rollout_activation_time("example/repo", "test-token")
        self.assertEqual(activation.isoformat(), "2026-12-26T16:45:00+00:00")
        self.assertEqual(
            api.call_args.args[0],
            "/repos/example/repo/commits?path=.github%2Fhol-guard-star-gate-activation&per_page=1",
        )

    def test_fetch_rollout_activation_time_fails_closed_when_marker_is_missing(self) -> None:
        for payload in ([], {}, [{"commit": {"committer": {}}}]):
            with (
                self.subTest(payload=payload),
                patch.object(API_MODULE, "github_api", return_value=payload),
                self.assertRaisesRegex(RuntimeError, "activation"),
            ):
                API_MODULE.fetch_rollout_activation_time("example/repo", "test-token")

    def test_open_pull_request_query_requests_author_type(self) -> None:
        self.assertIn("createdAt", API_MODULE.OPEN_PULL_REQUESTS_QUERY)
        self.assertIn("author { __typename login }", API_MODULE.OPEN_PULL_REQUESTS_QUERY)
        self.assertIn("... on StatusContext", API_MODULE.OPEN_PULL_REQUESTS_QUERY)
        self.assertIn("creator { ... on Bot { databaseId } }", API_MODULE.OPEN_PULL_REQUESTS_QUERY)

    def test_graphql_open_pull_requests_paginates_with_cursor(self) -> None:
        responses = [
            graphql_page([graphql_pr_node(7, "octocat")], has_next=True, cursor="cursor-2"),
            graphql_page([graphql_pr_node(8, "other-user")], has_next=False),
        ]
        with patch.object(API_MODULE, "github_graphql", side_effect=responses) as graphql:
            pulls = API_MODULE.list_open_pull_requests_graphql("example/repo", "test-token")
        self.assertEqual([item.number for item in pulls], [7, 8])
        self.assertEqual(graphql.call_args_list[0].args[1]["cursor"], None)
        self.assertEqual(graphql.call_args_list[1].args[1]["cursor"], "cursor-2")
        self.assertEqual(graphql.call_args_list[0].args[1]["owner"], "example")
        self.assertEqual(graphql.call_args_list[0].args[1]["name"], "repo")

    def test_graphql_open_pull_requests_keep_the_newest_duplicate_occurrence(self) -> None:
        responses = [
            graphql_page(
                [graphql_pr_node(7, "octocat", head_sha="a" * 40)],
                has_next=True,
                cursor="cursor-2",
            ),
            graphql_page([graphql_pr_node(7, "octocat", head_sha="b" * 40)], has_next=False),
        ]
        with patch.object(API_MODULE, "github_graphql", side_effect=responses):
            pulls = API_MODULE.list_open_pull_requests_graphql("example/repo", "test-token")
        self.assertEqual(len(pulls), 1)
        self.assertEqual(pulls[0].head_sha, "b" * 40)

    def test_graphql_open_pull_requests_reject_a_repeated_cursor(self) -> None:
        responses = [
            graphql_page([graphql_pr_node(7, "octocat")], has_next=True, cursor="cursor-2"),
            graphql_page([graphql_pr_node(8, "other-user")], has_next=True, cursor="cursor-2"),
        ]
        with (
            patch.object(API_MODULE, "github_graphql", side_effect=responses),
            self.assertRaisesRegex(RuntimeError, "repeated a pull request page cursor"),
        ):
            API_MODULE.list_open_pull_requests_graphql("example/repo", "test-token")

    def test_graphql_errors_fail_closed(self) -> None:
        with (
            patch.object(API_MODULE, "github_api", return_value={"errors": [{"message": "bad query"}]}),
            self.assertRaisesRegex(
                RuntimeError,
                "bad query",
            ),
        ):
            API_MODULE.github_graphql("query { viewer { login } }", {}, "test-token")

    def test_list_repository_stargazers_paginates_and_normalizes_logins(self) -> None:
        first_page = [{"login": f"user{index}"} for index in range(99)]
        first_page.append({"login": "OctoCat"})
        responses = [
            {"stargazers_count": 101},
            first_page,
            [{"user": {"login": "Second-User"}}],
            {"stargazers_count": 101},
        ]
        with patch.object(API_MODULE, "github_api", side_effect=responses) as api:
            stargazers = API_MODULE.list_repository_stargazers("example/repo", "test-token")
        self.assertIn("octocat", stargazers.logins)
        self.assertIn("second-user", stargazers.logins)
        self.assertEqual(stargazers.total_count, 101)
        self.assertEqual(api.call_args_list[0].args[0], "/repos/example/repo")
        self.assertIn("page=1", api.call_args_list[1].args[0])
        self.assertIn("page=2", api.call_args_list[2].args[0])

    def test_stargazer_count_change_during_pagination_uses_user_fallback(self) -> None:
        responses = [
            {"stargazers_count": 1},
            [{"login": "octocat"}],
            {"stargazers_count": 2},
        ]
        with (
            patch.object(API_MODULE, "github_api", side_effect=responses),
            self.assertRaisesRegex(API_MODULE.StargazerAccessError, "star count changed"),
        ):
            API_MODULE.list_repository_stargazers("example/repo", "test-token")

    def test_empty_stargazer_page_is_treated_as_access_redaction_when_stars_exist(self) -> None:
        with (
            patch.object(
                API_MODULE,
                "github_api",
                side_effect=[{"stargazers_count": 3}, []],
            ),
            self.assertRaises(API_MODULE.StargazerAccessError),
        ):
            API_MODULE.list_repository_stargazers("example/repo", "test-token")

    def test_stargazer_page_ceiling_uses_user_fallback(self) -> None:
        full_page = [{"login": "octocat"}] * 100
        responses = [{"stargazers_count": 10000}] + [full_page] * 100
        with (
            patch.object(API_MODULE, "github_api", side_effect=responses),
            self.assertRaises(API_MODULE.StargazerAccessError),
        ):
            API_MODULE.list_repository_stargazers("example/repo", "test-token")

    def test_user_starred_repository_paginates_until_case_insensitive_match(self) -> None:
        first_page = [{"full_name": f"example/project-{index}"} for index in range(100)]
        responses = [first_page, [{"full_name": "Example/Repo"}]]
        with patch.object(API_MODULE, "github_api", side_effect=responses) as api:
            self.assertTrue(API_MODULE.user_starred_repository("example/repo", "octocat", "test-token"))
        self.assertEqual(api.call_count, 2)
        self.assertIn("sort=created", api.call_args_list[0].args[0])

    def test_user_starred_repository_returns_false_on_short_page_without_match(self) -> None:
        with patch.object(API_MODULE, "github_api", return_value=[{"full_name": "example/other"}]):
            self.assertFalse(API_MODULE.user_starred_repository("example/repo", "octocat", "test-token"))

    def test_resolver_uses_repository_membership_without_user_fallback(self) -> None:
        resolver = API_MODULE.StarResolver("example/repo", "test-token")
        with (
            patch.object(API_MODULE, "list_repository_stargazers", return_value=stargazer_listing("octocat")),
            patch.object(
                API_MODULE,
                "user_starred_repository",
                side_effect=AssertionError("fallback must not be used for a repository-list positive"),
            ),
        ):
            self.assertTrue(resolver.author_starred("OctoCat"))

    def test_resolver_uses_negative_repository_membership_without_user_fallback(self) -> None:
        resolver = API_MODULE.StarResolver("example/repo", "test-token")
        with (
            patch.object(API_MODULE, "list_repository_stargazers", return_value=stargazer_listing()),
            patch.object(
                API_MODULE,
                "user_starred_repository",
                side_effect=AssertionError("fallback is only for unavailable repository listings"),
            ),
        ):
            self.assertFalse(resolver.author_starred("octocat"))

    def test_resolver_uses_user_fallback_for_author_missing_from_partial_listing(self) -> None:
        resolver = API_MODULE.StarResolver("example/repo", "test-token")
        listing = stargazer_listing("visible-user", total_count=2)
        with (
            patch.object(API_MODULE, "list_repository_stargazers", return_value=listing),
            patch.object(
                API_MODULE,
                "user_starred_repository",
                return_value=True,
            ) as user_lookup,
        ):
            self.assertTrue(resolver.author_starred("octocat"))
        user_lookup.assert_called_once_with("example/repo", "octocat", "test-token")

    def test_resolver_does_not_use_user_fallback_for_partial_listing_positive(self) -> None:
        resolver = API_MODULE.StarResolver("example/repo", "test-token")
        listing = stargazer_listing("visible-user", total_count=2)
        with (
            patch.object(API_MODULE, "list_repository_stargazers", return_value=listing),
            patch.object(
                API_MODULE,
                "user_starred_repository",
                side_effect=AssertionError("repository-list positives remain authoritative"),
            ),
        ):
            self.assertTrue(resolver.author_starred("Visible-User"))

    def test_resolver_falls_back_when_repository_listing_is_restricted(self) -> None:
        for status in (401, 403, 404):
            with self.subTest(status=status):
                resolver = API_MODULE.StarResolver("example/repo", "test-token")
                with (
                    patch.object(
                        API_MODULE,
                        "list_repository_stargazers",
                        side_effect=API_MODULE.GitHubApiError("denied", status),
                    ),
                    patch.object(API_MODULE, "user_starred_repository", return_value=False),
                ):
                    self.assertFalse(resolver.author_starred("octocat"))

    def test_resolver_uses_user_fallback_after_transient_repository_listing_failure(self) -> None:
        resolver = API_MODULE.StarResolver("example/repo", "test-token")
        with (
            patch.object(
                API_MODULE,
                "list_repository_stargazers",
                side_effect=API_MODULE.GitHubApiError("server error", 500),
            ) as listing,
            patch.object(API_MODULE, "user_starred_repository", return_value=True) as user_lookup,
        ):
            self.assertTrue(resolver.author_starred("octocat"))
            self.assertTrue(resolver.author_starred("other-user"))
        self.assertEqual(listing.call_count, 1)
        self.assertEqual(user_lookup.call_count, 2)


if __name__ == "__main__":
    unittest.main()
