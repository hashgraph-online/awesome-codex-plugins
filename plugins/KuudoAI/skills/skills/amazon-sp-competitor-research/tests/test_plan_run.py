import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "plan_run.py"


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], text=True, capture_output=True)


def plan(*args):
    result = run(*args)
    result.check_returncode()
    return json.loads(result.stdout)


class TestPlan(unittest.TestCase):
    def test_focused_offer_lookup(self):
        p = plan("--asins", "1", "--offers-only")
        self.assertEqual(p["calls_by_operation"], {"getItemOffersBatch": 1})
        self.assertNotIn("minimum_blocks", p)

    def test_keyword_default_prices_possible_leaders(self):
        p = plan("--keywords", "3", "--pages", "2")
        self.assertTrue(p["leaders_are_upper_bound"])
        self.assertEqual(p["additional_leaders"], 120)
        self.assertEqual(
            p["calls_by_operation"], {"searchCatalogItems": 6, "getItemOffersBatch": 6}
        )
        self.assertEqual(plan("--keywords", "3", "--leaders", "0")["data_calls"], 3)

    def test_pooled_products_share_pricing_batches(self):
        p = plan("--asins", "10", "--keywords", "3", "--leaders", "10", "--business", "--summary")
        self.assertFalse(p["leaders_are_upper_bound"])
        self.assertEqual(
            p["calls_by_operation"],
            {"searchCatalogItems": 4, "getItemOffersBatch": 2, "getCompetitiveSummary": 1},
        )
        waits = p["default_rate_wait_seconds_by_operation"]
        self.assertEqual(waits["getItemOffersBatch"], 10)
        self.assertEqual(waits["searchCatalogItems"], 1)

    def test_block_capacity_includes_repeated_setup(self):
        p = plan("--reviews", "49", "--block-limit", "50", "--setup-calls", "2")
        self.assertEqual(p["data_calls_per_block"], 48)
        self.assertEqual(p["minimum_blocks"], 2)
        self.assertEqual(p["calls_including_setup"], 53)

    def test_separate_feedback_buckets_and_entry_units(self):
        p = plan(
            "--reviews",
            "3",
            "--nodes",
            "2",
            "--trends",
            "--estimates",
            "21",
            "--prep",
            "50",
            "--restrictions",
            "4",
            "--inbound",
            "2",
        )
        self.assertEqual(p["data_calls"], 3 * 2 + 2 * 4 + 2 + 1 + 4 + 2)
        self.assertEqual(plan("--prep", "51")["data_calls"], 2)
        self.assertEqual(
            plan("--asins", "100", "--summary")["default_rate_wait_seconds_by_operation"][
                "getCompetitiveSummary"
            ],
            121.2,
        )

    def test_invalid_plans_fail_without_output(self):
        for args in [
            [],
            ["--asins", "-1"],
            ["--keywords", "2", "--pages", "51"],
            ["--keywords", "1", "--leaders", "21"],
            ["--prep", "1", "--block-limit", "5"],
            ["--reviews", "2", "--block-limit", "2", "--setup-calls", "2"],
        ]:
            with self.subTest(args=args):
                result = run(*args)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
