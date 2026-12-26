from __future__ import annotations

import sys
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import yaml

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from require_repo_star_support import (  # noqa: E402
    MODULE,
    pull,
)

ACTIVATION = datetime(2026, 12, 26, 17, 30, tzinfo=UTC)


def github_timestamp(moment) -> str:
    return moment.isoformat().replace("+00:00", "Z")


class RequireRepoStarTests(unittest.TestCase):
    def test_failure_status_result_describes_the_requirement(self) -> None:
        conclusion, description = MODULE.star_check_result(False)
        self.assertEqual(conclusion, "failure")
        self.assertEqual(description, "Author's HOL Guard star is not visible to GitHub's API")

    def test_bot_status_result_succeeds_with_automation_exemption(self) -> None:
        conclusion, description = MODULE.star_check_result(True, bot_exempt=True)
        self.assertEqual(conclusion, "success")
        self.assertEqual(description, "Automation account exempt from the HOL Guard star requirement")

    def test_legacy_status_result_succeeds_with_rollout_exemption(self) -> None:
        conclusion, description = MODULE.star_check_result(False, legacy_exempt=True)
        self.assertEqual(conclusion, "success")
        self.assertEqual(description, "Pull request opened before the HOL Guard star requirement")

    def test_cutoff_classifier_applies_only_at_or_after_activation(self) -> None:
        before = pull(created_at=github_timestamp(ACTIVATION - timedelta(seconds=1)))
        at = pull(created_at=github_timestamp(ACTIVATION))
        after = pull(created_at=github_timestamp(ACTIVATION + timedelta(seconds=1)))
        self.assertFalse(MODULE.pull_group_requires_hol_guard_star([before], ACTIVATION))
        self.assertTrue(MODULE.pull_group_requires_hol_guard_star([at], ACTIVATION))
        self.assertTrue(MODULE.pull_group_requires_hol_guard_star([after], ACTIVATION))

    def test_mixed_shared_head_group_requires_star_when_any_pull_is_new(self) -> None:
        before = pull(7, created_at=github_timestamp(ACTIVATION - timedelta(seconds=1)))
        at = pull(8, created_at=github_timestamp(ACTIVATION))
        self.assertTrue(MODULE.pull_group_requires_hol_guard_star([before, at], ACTIVATION))

    def test_publish_star_check_skips_unchanged_graphql_state_without_rest(self) -> None:
        up_to_date = MODULE.PullRequest(
            number=7,
            title="Add example plugin",
            author_login="octocat",
            head_sha="a" * 40,
            created_at=ACTIVATION,
            star_check=MODULE.StarCheckState(11, "completed", "failure", from_actions=True),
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
            created_at=ACTIVATION,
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
        self.assertEqual(
            api.call_args_list[0].args[0], "/repos/example/repo/commits/" + "a" * 40 + "/statuses?per_page=100&page=1"
        )
        self.assertEqual(state.status, "completed")
        self.assertEqual(state.conclusion, "success")

    def test_matching_result_requires_actions_publisher(self) -> None:
        for creator in (None, {"id": 123}, {"id": MODULE.ACTIONS_BOT_ID}):
            for starred in (True, False):
                with self.subTest(creator=creator, starred=starred):
                    desired = "success" if starred else "failure"
                    latest = {"context": MODULE.STATUS_CONTEXT, "state": desired, "creator": creator}
                    older = dict(latest, creator={"id": MODULE.ACTIONS_BOT_ID})
                    with (
                        patch.dict(MODULE.os.environ, {"GITHUB_ACTIONS": "true"}),
                        patch.object(MODULE, "github_api", side_effect=[[latest, older], {}]) as api,
                    ):
                        MODULE.publish_star_check("example/repo", pull(), starred, "run", "test-token")
                    if creator == older["creator"]:
                        api.assert_called_once()
                    else:
                        self.assertEqual(api.call_args.kwargs["method"], "POST")
                        self.assertEqual(api.call_args.kwargs["payload"]["state"], desired)

    def test_local_publication_requires_workflow(self) -> None:
        with (
            patch.dict(MODULE.os.environ, {}, clear=True),
            patch.object(MODULE, "github_api", return_value=[]) as api,
            self.assertRaisesRegex(RuntimeError, "--dry-run"),
        ):
            MODULE.publish_star_check("example/repo", pull(), True, "run", "test-token")
        api.assert_called_once()

    def test_publish_star_check_posts_commit_status(self) -> None:
        responses = [
            [],
            {"id": 20},
        ]
        with (
            patch.dict(MODULE.os.environ, {"GITHUB_ACTIONS": "true"}),
            patch.object(MODULE, "github_api", side_effect=responses) as api,
        ):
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
        self.assertEqual(status_payload["description"], "Author's HOL Guard star is not visible to GitHub's API")

    def test_main_marks_bot_success_without_resolving_user_stars(self) -> None:
        bot_pull = MODULE.PullRequest(
            number=9,
            title="Bump scanner action",
            author_login="dependabot",
            head_sha="a" * 40,
            created_at=ACTIVATION,
            author_is_bot=True,
        )
        with (
            patch.dict(MODULE.os.environ, {"GITHUB_TOKEN": "test-token"}, clear=True),
            patch.object(MODULE, "fetch_rollout_activation_time", return_value=ACTIVATION),
            patch.object(
                MODULE,
                "list_open_pull_requests",
                return_value=[bot_pull],
            ),
            patch.object(MODULE, "StarResolver") as resolver_class,
            patch.object(
                MODULE,
                "pull_request_still_open",
                return_value=True,
            ),
            patch.object(MODULE, "publish_star_check", return_value="success") as publish,
        ):
            result = MODULE.main(
                [
                    "--repository",
                    "example/repo",
                    "--run-url",
                    "https://example.test/run",
                ]
            )
        self.assertEqual(result, 0)
        resolver_class.return_value.author_starred.assert_not_called()
        publish.assert_called_once()
        self.assertTrue(publish.call_args.kwargs["bot_exempt"])

    def test_main_marks_legacy_pull_success_without_resolving_user_stars(self) -> None:
        activation = ACTIVATION
        legacy_pull = pull(created_at=github_timestamp(activation - timedelta(seconds=1)))
        with (
            patch.dict(MODULE.os.environ, {"GITHUB_TOKEN": "test-token"}, clear=True),
            patch.object(MODULE, "fetch_rollout_activation_time", return_value=ACTIVATION),
            patch.object(
                MODULE,
                "list_open_pull_requests",
                return_value=[legacy_pull],
            ),
            patch.object(MODULE, "StarResolver") as resolver_class,
            patch.object(
                MODULE,
                "pull_request_still_open",
                return_value=True,
            ),
            patch.object(MODULE, "publish_star_check", return_value="success") as publish,
        ):
            result = MODULE.main(
                [
                    "--repository",
                    "example/repo",
                    "--run-url",
                    "https://example.test/run",
                ]
            )
        self.assertEqual(result, 0)
        resolver_class.assert_called_once_with(MODULE.HOL_GUARD_REPOSITORY, "test-token")
        resolver_class.return_value.author_starred.assert_not_called()
        publish.assert_called_once()
        self.assertTrue(publish.call_args.kwargs["legacy_exempt"])

    def test_main_filters_author_before_resolving_or_publishing(self) -> None:
        pulls = [pull(7, "octocat", "a" * 40), pull(8, "other-user", "b" * 40)]
        with (
            patch.dict(MODULE.os.environ, {"GITHUB_TOKEN": "test-token"}, clear=True),
            patch.object(MODULE, "fetch_rollout_activation_time", return_value=ACTIVATION),
            patch.object(
                MODULE,
                "list_open_pull_requests",
                return_value=pulls,
            ),
            patch.object(MODULE, "StarResolver") as resolver_class,
            patch.object(
                MODULE,
                "pull_request_still_open",
                return_value=True,
            ),
            patch.object(MODULE, "publish_star_check", return_value="success") as publish,
        ):
            resolver_class.return_value.author_starred.return_value = True
            result = MODULE.main(
                [
                    "--repository",
                    "example/repo",
                    "--author",
                    "octocat",
                    "--run-url",
                    "https://example.test/run",
                ]
            )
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
            created_at=ACTIVATION,
            star_check=MODULE.StarCheckState(11, "completed", "success", from_actions=True),
        )
        with (
            patch.dict(MODULE.os.environ, {"GITHUB_TOKEN": "test-token"}, clear=True),
            patch.object(MODULE, "fetch_rollout_activation_time", return_value=ACTIVATION),
            patch.object(
                MODULE,
                "list_open_pull_requests",
                return_value=[current],
            ),
            patch.object(MODULE, "StarResolver") as resolver_class,
            patch.object(
                MODULE,
                "pull_request_still_open",
                side_effect=AssertionError("current checks do not need a second open-state read"),
            ),
            patch.object(MODULE, "publish_star_check", return_value="success") as publish,
        ):
            resolver_class.return_value.author_starred.return_value = True
            result = MODULE.main(
                [
                    "--repository",
                    "example/repo",
                    "--run-url",
                    "https://example.test/run",
                ]
            )
        self.assertEqual(result, 0)
        publish.assert_called_once()

    def test_main_skips_pull_request_closed_before_publish(self) -> None:
        with (
            patch.dict(MODULE.os.environ, {"GITHUB_TOKEN": "test-token"}, clear=True),
            patch.object(MODULE, "fetch_rollout_activation_time", return_value=ACTIVATION),
            patch.object(
                MODULE,
                "list_open_pull_requests",
                return_value=[pull()],
            ),
            patch.object(MODULE, "StarResolver"),
            patch.object(
                MODULE,
                "pull_request_still_open",
                return_value=False,
            ),
            patch.object(MODULE, "publish_star_check") as publish,
        ):
            result = MODULE.main(
                [
                    "--repository",
                    "example/repo",
                    "--run-url",
                    "https://example.test/run",
                ]
            )
        self.assertEqual(result, 0)
        publish.assert_not_called()

    def test_main_shared_head_requires_every_human_author(self) -> None:
        shared_sha = "a" * 40
        starred_pull = pull(7, "octocat", shared_sha)
        unstarred_pull = pull(8, "other-user", shared_sha)
        with (
            patch.dict(MODULE.os.environ, {"GITHUB_TOKEN": "test-token"}, clear=True),
            patch.object(MODULE, "fetch_rollout_activation_time", return_value=ACTIVATION),
            patch.object(
                MODULE,
                "list_open_pull_requests",
                return_value=[starred_pull, unstarred_pull],
            ),
            patch.object(MODULE, "StarResolver") as resolver_class,
            patch.object(
                MODULE,
                "pull_group_still_open",
                return_value=True,
            ),
            patch.object(MODULE, "publish_star_check", return_value="failure") as publish,
        ):
            resolver_class.return_value.author_starred.side_effect = lambda login: login == "octocat"
            result = MODULE.main(
                [
                    "--repository",
                    "example/repo",
                    "--pr-number",
                    "7",
                    "--run-url",
                    "https://example.test/run",
                ]
            )
        self.assertEqual(result, 0)
        publish.assert_called_once()
        self.assertEqual(publish.call_args.args[1].head_sha, shared_sha)
        self.assertFalse(publish.call_args.args[2])

    def test_main_shared_head_resolves_only_post_cutoff_human_authors(self) -> None:
        activation = ACTIVATION
        shared_sha = "a" * 40
        legacy_pull = pull(
            7,
            "legacy-user",
            shared_sha,
            created_at=github_timestamp(activation - timedelta(seconds=1)),
        )
        new_pull = pull(8, "octocat", shared_sha, created_at=github_timestamp(activation))
        with (
            patch.dict(MODULE.os.environ, {"GITHUB_TOKEN": "test-token"}, clear=True),
            patch.object(MODULE, "fetch_rollout_activation_time", return_value=ACTIVATION),
            patch.object(
                MODULE,
                "list_open_pull_requests",
                return_value=[legacy_pull, new_pull],
            ),
            patch.object(MODULE, "StarResolver") as resolver_class,
            patch.object(
                MODULE,
                "pull_group_still_open",
                return_value=True,
            ),
            patch.object(MODULE, "publish_star_check", return_value="success") as publish,
        ):
            resolver_class.return_value.author_starred.return_value = True
            result = MODULE.main(
                [
                    "--repository",
                    "example/repo",
                    "--run-url",
                    "https://example.test/run",
                ]
            )
        self.assertEqual(result, 0)
        resolver_class.return_value.author_starred.assert_called_once_with("octocat")
        publish.assert_called_once()
        self.assertFalse(publish.call_args.kwargs["legacy_exempt"])

    def test_main_continues_the_sweep_after_one_lookup_failure(self) -> None:
        broken_pull = pull(7, "broken-user", "a" * 40)
        later_pull = pull(8, "octocat", "b" * 40)
        with (
            patch.dict(MODULE.os.environ, {"GITHUB_TOKEN": "test-token"}, clear=True),
            patch.object(MODULE, "fetch_rollout_activation_time", return_value=ACTIVATION),
            patch.object(
                MODULE,
                "list_open_pull_requests",
                return_value=[broken_pull, later_pull],
            ),
            patch.object(MODULE, "StarResolver") as resolver_class,
            patch.object(
                MODULE,
                "pull_group_still_open",
                return_value=True,
            ),
            patch.object(MODULE, "publish_star_check", return_value="success") as publish,
        ):
            resolver_class.return_value.author_starred.side_effect = [RuntimeError("lookup failed"), True]
            result = MODULE.main(
                [
                    "--repository",
                    "example/repo",
                    "--run-url",
                    "https://example.test/run",
                ]
            )
        self.assertEqual(result, 1)
        publish.assert_called_once()
        self.assertEqual(publish.call_args.args[1].number, 8)

    def test_activation_marker_documents_the_rollout_boundary(self) -> None:
        root = Path(__file__).resolve().parents[1]
        marker = root / ".github/hol-guard-star-gate-activation"
        text = marker.read_text(encoding="utf-8")
        self.assertIn("default-branch commit", text)
        self.assertIn("legacy exemption", text)

    def test_workflow_is_trusted_and_expression_safe(self) -> None:
        root = Path(__file__).resolve().parents[1]
        workflow_path = root / ".github/workflows/require-repo-star.yml"
        workflow = yaml.safe_load(workflow_path.read_text(encoding="utf-8"))
        self.assertEqual(workflow["name"], "Require HOL Guard Star")
        triggers = workflow.get("on", workflow.get(True))
        self.assertIn("pull_request_target", triggers)
        self.assertNotIn("watch", triggers)
        self.assertIn("workflow_dispatch", triggers)
        self.assertEqual(workflow["permissions"], {})
        self.assertEqual(workflow["concurrency"]["group"], "hol-guard-star-gate")
        self.assertFalse(workflow["concurrency"]["cancel-in-progress"])
        self.assertEqual(workflow["concurrency"]["queue"], "max")

        job = workflow["jobs"]["publish"]
        self.assertEqual(
            job["permissions"],
            {"contents": "write", "pull-requests": "read", "statuses": "write"},
        )
        checkout = job["steps"][0]
        self.assertRegex(checkout["uses"], r"^actions/checkout@[0-9a-f]{40}$")
        self.assertEqual(checkout["with"]["ref"], "${{ github.event.repository.default_branch }}")
        self.assertFalse(checkout["with"]["persist-credentials"])
        run_steps = [step["run"] for step in job["steps"] if "run" in step]
        self.assertTrue(run_steps)
        for script in run_steps:
            self.assertNotIn("${{", script)
        self.assertIn('python3 scripts/require-repo-star.py "${gate_args[@]}"', run_steps[-1])


if __name__ == "__main__":
    unittest.main()
