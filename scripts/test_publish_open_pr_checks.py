"""Regression tests for the centralized catalog gate and contributor comments."""

from __future__ import annotations

import importlib.util
import io
import json
import re
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch


SCRIPTS = Path(__file__).parent
SPEC = importlib.util.spec_from_file_location(
    "awesome_codex_centralized_publisher",
    SCRIPTS / "publish-open-pr-checks-centralized.py",
)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("could not load centralized publisher")
PUBLISHER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = PUBLISHER
SPEC.loader.exec_module(PUBLISHER)


class CentralizedPublisherTests(unittest.TestCase):
    def test_each_reason_is_a_sentence_and_names_keep_their_spelling(self) -> None:
        comment = PUBLISHER.remediation_comment(
            {"state": "failure", "failure_reasons": ["the entry has no link", "sample-org/sample-plugin: is listed twice."]},
            "failure", "Catalog validation failed", "unused", "https://example.com/run",
        )
        self.assertIn("**Check failed.** The entry has no link. sample-org/sample-plugin: is listed twice. [See", comment)

    def test_centralized_scans_use_the_inclusive_75_point_minimum(self) -> None:
        root = SCRIPTS.parent
        for workflow in ("sweep-open-prs.yml", "validate-contribution.yml"):
            with self.subTest(workflow=workflow):
                text = (root / ".github/workflows" / workflow).read_text()
                self.assertIn("min_score: 75", text)
                self.assertIn("fail_on_severity: none", text)
                self.assertNotIn("min_score: 80", text)

    def setUp(self) -> None:
        self.scan_result = {
            "pr_number": 12,
            "head_sha": "a" * 40,
            "title": "Example plugin",
            "author_login": "contributor",
            "state": "scan",
            "failure_reasons": [],
            "contributions": [{"owner": "example", "repo": "plugin"}],
        }

    def test_completed_scan_meeting_score_gate_passes_with_advisories(self) -> None:
        conclusion, title, summary = PUBLISHER.check_summary(
            self.scan_result, {12: ["success"]}
        )
        self.assertEqual(conclusion, "success")
        self.assertIn("threshold passed", title)
        self.assertIn("severities are advisory", summary)

    def test_scan_comment_surfaces_advisory_guard_opportunity(self) -> None:
        comment = PUBLISHER.remediation_comment(
            self.scan_result,
            "success",
            "Contribution scan passed",
            "score passed",
            "https://example.test/run",
            guard_candidates=[{"owner": "example", "repo": "plugin", "signals": ("receipts",)}],
        )
        self.assertIn("\n\n**Optional:** HOL Guard asks people", comment)
        self.assertIn("commands of `example/plugin`", comment)
        self.assertIn("does not affect the score or the review", comment)

    def test_guard_detector_reads_only_public_readme_signals(self) -> None:
        encoded = PUBLISHER.PUBLISHER.base64.b64encode(b"Writes use reconciliation and produce signed receipts.").decode()
        with patch.object(PUBLISHER.PUBLISHER, "github_api", return_value={"content": encoded}) as api:
            candidates = PUBLISHER.PUBLISHER.guard_candidates_for_items([{"owner": "example", "repo": "plugin"}], "token")
        self.assertEqual(candidates[0]["signals"], ("receipts", "reconciliation"))
        self.assertEqual(api.call_args.args[:2], ("example/plugin", "/readme"))

    def test_missing_or_failed_scan_does_not_pass(self) -> None:
        for jobs in ({}, {12: ["failure"]}, {12: ["success", "failure"]}):
            with self.subTest(jobs=jobs):
                conclusion, title, summary = PUBLISHER.check_summary(self.scan_result, jobs)
                self.assertEqual(conclusion, "failure")
                self.assertEqual("Plugin check failed", title)
                self.assertIn("did not finish", summary)
                comment = PUBLISHER.remediation_comment(self.scan_result, conclusion, title, summary, "https://example.test/run")
                self.assertIn("wait for the next check", comment)

    def test_failed_scan_comment_names_the_reason_and_the_next_step(self) -> None:
        for step, words in (
            ("Check out contributed repository", "could not download the repository"),
            ("Prepare delivered catalog bundle", "`.codex-plugin/plugin.json`"),
            ("Run HOL AI Plugin Scanner", "scan of the repository did not reach 75 out of 100"),
            ("Scan delivered catalog bundle", "scan of the plugin files did not reach 75 out of 100"),
        ):
            with self.subTest(step=step):
                jobs = {12: ["success", f"failure: {step}"]}
                conclusion, title, summary = PUBLISHER.check_summary(self.scan_result, jobs)
                comment = PUBLISHER.remediation_comment(
                    self.scan_result, conclusion, title, summary, "https://example.test/run"
                )
                verdict, fix = comment.split("\n\n")
                self.assertTrue(verdict.startswith("❌ **Check failed.** "))
                self.assertIn(words, verdict)
                self.assertIn("[See the run](https://example.test/run)", verdict)
                self.assertTrue(fix.startswith("**What to do:** "))
                self.assertIn(f"[scanner guide]({PUBLISHER.PUBLISHER.SCANNER_GUIDE_URL})", fix)
                self.assertTrue(comment.endswith(" " + PUBLISHER.PUBLISHER.COMMENT_MARKER))

    def test_scan_problems_match_the_steps_of_the_sweep(self) -> None:
        sweep = (SCRIPTS.parent / ".github/workflows/sweep-open-prs.yml").read_text(encoding="utf-8")
        for step, _ in PUBLISHER.SCAN_PROBLEMS:
            self.assertIn(f"- name: {step}\n", sweep)

    def test_scan_conclusion_carries_the_failed_step(self) -> None:
        steps = [{"name": "Set up job", "conclusion": "success"}, {"name": "Scan", "conclusion": "failure"}]
        jobs = [
            {"name": "Scan PR #12 source", "conclusion": "failure", "steps": steps},
            {"name": "Scan PR #13 source", "conclusion": "success", "steps": steps[:1]},
            {"name": "Scan PR #14 source", "conclusion": "cancelled"},
        ]
        with patch.object(PUBLISHER.PUBLISHER, "github_api", return_value={"jobs": jobs}):
            found = PUBLISHER.PUBLISHER.scan_conclusions("example/list", "1", "token")
        self.assertEqual({12: ["failure: Scan"], 13: ["success"], 14: ["cancelled"]}, found)

    def test_no_new_entry_success_comment_does_not_claim_a_score(self) -> None:
        result = {**self.scan_result, "state": "success"}
        comment = PUBLISHER.remediation_comment(
            result,
            "success",
            "Contribution requirements passed",
            "No new Community Plugins entries require validation.",
            "https://example.test/run",
        )
        self.assertNotIn("\n", comment)
        self.assertTrue(comment.endswith(" " + PUBLISHER.PUBLISHER.COMMENT_MARKER))
        self.assertFalse(comment.startswith("<!--"))
        self.assertIn("adds no new plugin entries", comment)
        self.assertNotIn("score threshold", comment)

    def test_catalog_failure_comment_gives_the_reasons_then_the_fix(self) -> None:
        result = {
            **self.scan_result,
            "state": "failure",
            "failure_reasons": ["README entry is not alphabetical", "Missing repository metadata"],
        }
        comment = PUBLISHER.remediation_comment(
            result,
            "failure",
            "Catalog validation failed",
            "Catalog validation failed: README entry is not alphabetical",
            "https://example.test/run",
        )
        self.assertEqual(2, len(comment.split("\n\n")))
        self.assertTrue(comment.endswith(" " + PUBLISHER.PUBLISHER.COMMENT_MARKER))
        self.assertFalse(comment.startswith("<!--"))
        self.assertIn("README entry is not alphabetical. Missing repository metadata.", comment)

    def test_base_publisher_keeps_scanner_failure_separate_from_catalog_failure(self) -> None:
        base = PUBLISHER.PUBLISHER
        conclusion, title, summary = base.check_summary(self.scan_result, {12: ["failure"]})
        self.assertEqual(conclusion, "failure")
        self.assertEqual("Plugin check failed", title)
        self.assertNotIn("Required scanner CI is missing", summary)
        comment = base.remediation_comment(
            self.scan_result, conclusion, title, summary, "https://example.test/run"
        )
        self.assertEqual(2, len(comment.split("\n\n")))


class OwnerHandoffTests(unittest.TestCase):
    def setUp(self) -> None:
        self.base = PUBLISHER.PUBLISHER
        self.scan_result = {
            "pr_number": 12,
            "head_sha": "a" * 40,
            "title": "Example plugin",
            "author_login": "contributor",
            "state": "scan",
            "failure_reasons": [],
            "contributions": [{"owner": "example", "repo": "plugin"}],
        }

    def fake_api(self, calls, comments=None):
        def fake(_repository, path, _token, *, method="GET", payload=None):
            calls.append((method, path, payload))
            if "/comments?" in path:
                return comments or []
            if path.startswith("/commits/"):
                return {"check_runs": []}
            return {}
        return fake

    def test_listing_comment_keeps_single_paragraph_verdict_then_handoff(self) -> None:
        calls = []
        with patch.object(self.base, "github_api", side_effect=self.fake_api(calls)):
            self.base.upsert_remediation_comment(
                "example/repo", self.scan_result, "success", "t", "s", "https://example.test/run", "token")

        posts = [payload["body"] for method, path, payload in calls if method == "POST"]
        self.assertEqual(len(posts), 1)
        body = posts[0]
        verdict = body.split("\n\n", 1)[0]
        self.assertNotIn("\n", verdict)
        self.assertIn(self.base.HANDOFF_HEADING, body)
        self.assertIn("https://hol.org/guard/plugins?claim=example%2Fplugin&utm_source=github&utm_medium=pr_comment"
                      "&utm_campaign=agent_handoff&utm_content=pr_open", body)
        self.assertNotIn("guard/download", body)
        self.assertNotIn("HOL Gold", body)
        self.assertTrue(body.endswith("\n\n" + self.base.COMMENT_MARKER))

    def test_only_the_contributors_own_project_can_be_claimed_now(self) -> None:
        def section(author):
            return self.base.owner_handoff_section({**self.scan_result, "author_login": author})

        self.assertIn("- **Get a head start on your owner badge and project page**: [verify ownership of `example/plugin`]", section("Example"))
        for author in ("someone", None):
            self.assertIn("- **Your team's project?** Claim it after the merge: [verify ownership of `example/plugin`]", section(author))
            self.assertNotIn("head start", section(author))

    def test_passing_pr_without_new_listing_stays_quiet(self) -> None:
        calls = []
        with patch.object(self.base, "github_api", side_effect=self.fake_api(calls)):
            self.base.upsert_remediation_comment(
                "example/repo", {**self.scan_result, "state": "success"}, "success", "t", "s",
                "https://example.test/run", "token")

        self.assertFalse([path for method, path, _ in calls if method == "POST"])

    def test_catalog_failure_has_no_handoff(self) -> None:
        self.assertEqual(self.base.owner_handoff_section({**self.scan_result, "state": "failure"}), "")
        self.assertEqual(self.base.owner_handoff_section({**self.scan_result, "contributions": [{"owner": "a b", "repo": "x"}]}), "")

    def test_check_summary_carries_handoff_tagged_as_check_run(self) -> None:
        calls = []
        with patch.object(self.base, "github_api", side_effect=self.fake_api(calls)), \
                patch.object(self.base, "upsert_remediation_comment"):
            self.base.publish_check("example/repo", self.scan_result, {12: ["success"]}, "https://example.test/run", "token")

        summary = next(payload for method, path, payload in calls if path == "/check-runs")["output"]["summary"]
        self.assertIn(self.base.HANDOFF_HEADING, summary)
        self.assertIn("utm_medium=check_run&utm_campaign=agent_handoff&utm_content=check_summary", summary)

    def test_contributor_docs_carry_the_same_handoff(self) -> None:
        for name in ("AGENTS.md", "CONTRIBUTING.md", ".agents/skills/list-my-plugin/SKILL.md"):
            with self.subTest(name=name):
                text = (SCRIPTS.parent / name).read_text(encoding="utf-8")
                self.assertIn(self.base.HANDOFF_HEADING, text)
                self.assertIn("Installing Guard does not change trust score or ranking.", text)
                self.assertIn("utm_campaign=agent_handoff", text)

    def test_skill_pins_the_scanner_release_from_contributing(self) -> None:
        pin = re.compile(r'plugin-scanner==([0-9][0-9A-Za-z.]*)')
        contributing = set(pin.findall((SCRIPTS.parent / "CONTRIBUTING.md").read_text(encoding="utf-8")))
        skill_text = (SCRIPTS.parent / ".agents/skills/list-my-plugin/SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(len(contributing), 1)
        self.assertEqual(set(pin.findall(skill_text)), contributing)
        self.assertNotIn("pipx run plugin-scanner", skill_text)


class PullRequestStillOpenTests(unittest.TestCase):
    def setUp(self) -> None:
        self.base = PUBLISHER.PUBLISHER

    def check(self, pull: object) -> bool:
        side_effect = pull if isinstance(pull, Exception) else None
        with patch.object(self.base, "github_api", return_value=pull, side_effect=side_effect), \
                redirect_stdout(io.StringIO()):
            return self.base.pull_request_still_open("example/repo", {"pr_number": 12}, "token")

    def test_open_pull_request_is_published(self) -> None:
        self.assertTrue(self.check({"state": "open"}))

    def test_pull_request_closed_or_merged_during_the_sweep_is_skipped(self) -> None:
        for pull in (
            {"state": "closed", "merged": False, "merged_at": None},
            {"state": "closed", "merged": True, "merged_at": "2026-11-04T17:55:42Z"},
        ):
            with self.subTest(pull=pull):
                self.assertFalse(self.check(pull))

    def test_failed_lookup_keeps_publishing_and_says_so(self) -> None:
        with redirect_stderr(io.StringIO()) as errors:
            self.assertTrue(self.check(RuntimeError("GitHub API GET failed")))
        self.assertIn("Could not re-check PR #12", errors.getvalue())

    def test_main_does_not_publish_a_pull_request_closed_during_the_sweep(self) -> None:
        env = {
            "GITHUB_REPOSITORY": "example/repo",
            "GITHUB_TOKEN": "test-token",
            "GITHUB_RUN_ID": "1",
            "SWEEP_RUN_URL": "https://github.com/example/repo/actions/runs/1",
            "OPEN_PR_RESULTS": json.dumps([{"pr_number": 12, "state": "success", "contributions": []}]),
        }
        responses = [{"jobs": []}, {"state": "closed", "merged": False, "merged_at": None}]
        with patch.dict(self.base.os.environ, env, clear=True), \
                patch.object(self.base, "github_api", side_effect=responses), \
                patch.object(self.base, "publish_check") as publish, \
                redirect_stdout(io.StringIO()) as output:
            self.assertEqual(self.base.main(), 0)
        publish.assert_not_called()
        self.assertIn("Skipped PR #12", output.getvalue())


if __name__ == "__main__":
    unittest.main()
