"""Offline regressions for the account simulator's HTTP block boundary."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SIMULATOR = Path(__file__).resolve().parents[1] / "evals/fixtures/simulated_server.py"
QUERY = "allv1_QueryAdvertiserAccount"


def request(tool, **args):
    return {"tool": tool, "args": args}


class HttpScopeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.log = Path(temp.name) / "calls.jsonl"

    def execute(self, *calls, world="two-identities"):
        result = subprocess.check_output(
            [sys.executable, str(SIMULATOR), world, str(self.log), "execute", json.dumps(calls)],
            text=True,
        )
        return json.loads(result)

    def test_blocks_share_a_log_but_no_selections(self):
        select = request("set_active_identity", identity_id="101")
        first = self.execute(select, request("set_active_profile", profile_id="123"),
                             request("get_active_profile"), request("ac_listProfiles"))
        self.assertEqual(first[2]["result"], "123")
        self.assertTrue(first[3][0]["profileId"])
        second = self.execute(request("get_active_profile"), request("ac_listProfiles"))
        self.assertEqual(second[0]["result"], "No active profile.")
        self.assertIn("selection is required", second[1]["error"])
        self.assertEqual(self.execute(select, request("ac_listProfiles"))[1], first[3])
        starts = [json.loads(row)["block_start"] for row in self.log.read_text().splitlines()]
        self.assertEqual(starts, [True, False, False, False, True, False, True, False])

    def test_simulated_identity_switch_clears_all_dependent_scope(self):
        reads = [request("get_active_" + key) for key in ("profile", "account", "manager_account")]
        results = self.execute(
            request("set_active_identity", identity_id="101"),
            request("set_active_profile", profile_id="123"),
            request("set_active_account", account_id="abc"),
            request("set_active_manager_account", manager_account_id="xyz"),
            *reads, request("set_active_identity", identity_id="102"), *reads, request("ac_listProfiles"),
        )
        self.assertEqual([r["result"] for r in results[4:7]], ["123", "abc", "xyz"])
        self.assertTrue(all(r["result"].startswith("No active") for r in results[8:11]))
        self.assertEqual([p["countryCode"] for p in results[-1]], ["DE"])

    def test_manager_child_query_requires_direction_and_preserves_access_failure(self):
        tool = "allv1_QueryAccountLink"
        invalid, = self.execute(request(tool), world="manager-topology")
        self.assertIn("relationshipTypeFilter", invalid["error"])
        denied, = self.execute(request(tool, relationshipTypeFilter={"include": ["CHILD"]}),
                               world="manager-topology")
        self.assertIn("401", denied["error"])
        self.assertNotIn("accountLinks", denied)

    def test_unknown_top_level_argument_stops_block(self):
        for key in ("body", "skill", "isGlobalAccountFilters"):
            with self.subTest(key=key):
                results = self.execute(request(QUERY, **{key: {"include": [False]}}),
                                       request(QUERY), world="legacy-non-global")
                self.assertEqual(len(results), 1)
                self.assertIn(f"unknown argument(s): '{key}'", results[0]["error"])

    def test_sole_identity_and_nested_extra_preserve_filter(self):
        default, filtered = self.execute(
            request(QUERY), request(QUERY, isGlobalAccountFilter={"include": [False], "extra": True}),
            world="legacy-non-global",
        )
        for result, expected in [(default, True), (filtered, False)]:
            self.assertTrue(result["advertiserAccounts"])
            for row in result["advertiserAccounts"]:
                self.assertIs(row["isGlobalAccount"], expected)

    def test_empty_global_filter_matches_hosted_diagnostic(self):
        result, = self.execute(request(QUERY, isGlobalAccountFilter={"include": []}),
                               world="legacy-non-global")
        self.assertEqual(result, {"error": "isGlobalAccountFilter.include: must satisfy minItems=1"})

    def test_invalid_filters_do_not_return_unfiltered_rows(self):
        for key, invalid in (
            ("isGlobalAccountFilter", [None, {}, False, ["false"], [True, False]]),
            ("advertiserAccountIdFilter", [None, [], [123], ["id"] * 101]),
        ):
            for value in invalid:
                with self.subTest(key=key, value=value):
                    args = {key: {} if value is None else {"include": value}}
                    result, = self.execute(request(QUERY, **args), world="legacy-non-global")
                    self.assertIn("error", result)
                    self.assertNotIn("advertiserAccounts", result)
        result, = self.execute(request(QUERY, advertiserAccountIdFilter={"include": ["123"]}),
                               world="legacy-non-global")
        self.assertIn("Invalid account ids", result["error"])
