import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "report_request.py"
SQP = "GET_BRAND_ANALYTICS_SEARCH_QUERY_PERFORMANCE_REPORT"
SCP = "GET_BRAND_ANALYTICS_SEARCH_CATALOG_PERFORMANCE_REPORT"
SALES = "GET_SALES_AND_TRAFFIC_REPORT"
WEEK = ["--start", "2026-12-06", "--end", "2026-12-12", "--option", "reportPeriod=WEEK"]


def run(*args, expect=0):
    result = subprocess.run(
        [sys.executable, str(SCRIPT), *args], text=True, capture_output=True, timeout=10
    )
    if result.returncode != expect:
        raise AssertionError((result.stdout, result.stderr))
    return json.loads(result.stdout)


def build(report, *args, expect=0):
    result = run(
        "build",
        report,
        "--marketplace",
        "ATVPDKIKX0DER",
        "--today",
        "2026-12-20",
        *args,
        expect=expect,
    )
    if expect and (result.get("bodies") or not result.get("errors")):
        raise AssertionError(result)
    return result


class ReportRequestTests(unittest.TestCase):
    def test_catalog_entries_match_readable_index(self):
        catalog = json.loads((ROOT / "references/report_types.json").read_text())
        rows = re.findall(
            r"^\| `([A-Z0-9_]+)` \|", (ROOT / "references/catalog.md").read_text(), re.M
        )
        self.assertEqual(len(rows), catalog["_meta"]["count"])
        self.assertCountEqual(rows, list(catalog["report_types"]))

    def test_silent_store_and_request_limits_are_recorded(self):
        types = json.loads((ROOT / "references/report_types.json").read_text())["report_types"]
        first_only = {k for k, v in types.items() if any("only the first" in n for n in v["notes"])}
        self.assertEqual(len(first_only), 9)
        self.assertIn("GET_MERCHANT_LISTINGS_INACTIVE_DATA", first_only)
        shipments = " ".join(types["GET_AMAZON_FULFILLED_SHIPMENTS_DATA_GENERAL"]["notes"])
        self.assertIn("12 requests per 8 hours", shipments)
        self.assertIn("Seller Central", shipments)
        for suffix in ("INVOICING", "SHIPPING", "TAX"):
            for prefix in ("GET_ORDER_REPORT_DATA_", "GET_FLAT_FILE_ORDER_REPORT_DATA_"):
                notes = types[prefix + suffix]["notes"]
                self.assertTrue(any("schedule at a time" in n for n in notes))

    def test_rejects_several_marketplaces_in_one_request(self):
        result = run(
            "build",
            "GET_MERCHANT_LISTINGS_INACTIVE_DATA",
            "--marketplace",
            "ATVPDKIKX0DER,A2EUQ1WTGCTBG2",
            expect=2,
        )
        self.assertIn("one request per store", str(result).lower())

    def test_open_ended_window_is_checked_up_to_now(self):
        orders = "GET_FLAT_FILE_ALL_ORDERS_DATA_BY_ORDER_DATE_GENERAL"
        result = build(orders, "--start", "2026-01-01", "--today", "2026-12-20", expect=2)
        self.assertIn("Window exceeds 30 days", result["errors"])
        self.assertEqual(result["bodies"], [])
        self.assertEqual(
            build(orders, "--start", "2026-12-01", "--today", "2026-12-20")["errors"], []
        )

    def test_period_boundaries(self):
        week = run("period", "WEEK", "--last-complete", "--today", "2026-12-19")
        self.assertEqual([week["start"], week["end"]], ["2026-12-06", "2026-12-12"])
        self.assertEqual(run("period", "MONTH", "--date", "2024-02-09")["end"], "2024-02-29")
        self.assertEqual(run("period", "QUARTER", "--date", "2024-02-09")["end"], "2024-03-31")

    def test_analytics_batching_and_options(self):
        asins = [f"B{i:09d}" for i in range(37)]
        batches = build(SQP, *WEEK, "--asins", ",".join(asins + [asins[0]]))["bodies"]
        groups = [b["reportOptions"]["asin"] for b in batches]
        self.assertEqual([len(v) for v in groups], [197, 197, 10])
        self.assertEqual(" ".join(groups).split(), asins)
        scp = build(SCP, *WEEK)["bodies"][0]
        self.assertEqual(scp["reportOptions"], {"reportPeriod": "WEEK"})
        self.assertIn("asins", build(SCP, *WEEK, "--asins", asins[0])["bodies"][0]["reportOptions"])
        for invalid in [
            [],
            ["--asins", ", "],
            ["--asins", "BAD"],
            ["--option", "asins=" + asins[0]],
        ]:
            build(SQP, *WEEK, *invalid, expect=2)

    def test_split_windows_and_fail_closed(self):
        rt = "GET_FLAT_FILE_ALL_ORDERS_DATA_BY_ORDER_DATE_GENERAL"
        result = build(rt, "--split", "--start", "2026-01-01", "--end", "2026-03-31")
        self.assertEqual(
            result["windows"],
            [
                ["2026-01-01", "2026-01-30"],
                ["2026-01-31", "2026-03-01"],
                ["2026-03-02", "2026-03-31"],
            ],
        )
        for start, end in [("2026-12-02", "2026-12-01"), ("2026-01-01", "2026-12-25")]:
            build(rt, "--split", "--start", start, "--end", end, expect=2)
        args = [
            "--split",
            "--end",
            "2026-12-12",
            "--option",
            "reportPeriod=WEEK",
            "--asins",
            "B012345678",
        ]
        self.assertEqual(len(build(SQP, "--start", "2026-11-29", *args)["bodies"]), 2)
        build(SQP, "--start", "2026-11-30", *args, expect=2)

    def test_default_ledger_month_and_bad_period(self):
        build(
            "GET_LEDGER_SUMMARY_VIEW_DATA", "--start", "2026-11-02", "--end", "2026-11-30", expect=2
        )
        build(
            SCP,
            "--start",
            "2026-11-01",
            "--end",
            "2026-11-30",
            "--option",
            "reportPeriod=BAD",
            expect=2,
        )
        build(SALES, "--start", "2026-01-09T16:00:00Z", expect=2)
        build(SALES, "--start", "2026-12-21", expect=2)
        self.assertNotIn("dataEndTime", build(SALES, "--end", "2026-12-20")["bodies"][0])

    def test_delivery_and_schedule_rules(self):
        for report in [
            "GET_V2_SETTLEMENT_REPORT_DATA_FLAT_FILE_V2",
            "GET_FLAT_FILE_SALES_TAX_DATA",
            "GET_ORDER_REPORT_DATA_SHIPPING",
        ]:
            self.assertEqual(build(report, expect=2)["route"], "getReports")
        build(SALES, "--schedule", "P6D", expect=2)
        build(SALES, "--schedule", "P1D", "--start", "2026-12-01", expect=2)
        build(SCP, "--schedule", "P1D", *WEEK, expect=2)
        self.assertEqual(
            build(SALES, "--schedule", "P1D")["bodies"],
            [{"reportType": SALES, "period": "P1D", "marketplaceIds": ["ATVPDKIKX0DER"]}],
        )

    def test_conditional_and_mutually_exclusive_options(self):
        dates = [
            "--option",
            "couponStartDateFrom=2026-11-01T00:00:00Z",
            "--option",
            "couponStartDateTo=2026-11-30T23:59:59Z",
        ]
        build("GET_COUPON_PERFORMANCE_REPORT", "--account", "seller", *dates)
        build("GET_COUPON_PERFORMANCE_REPORT", "--account", "vendor", *dates, expect=2)
        build(
            "FBA_BULK_INVOICE",
            "--option",
            "orderIds=EXAMPLE",
            "--option",
            "shipmentIds=EXAMPLE",
            expect=2,
        )
        build(SALES, "--account", "vendor", expect=2)
        build("GET_MERCHANT_LISTINGS_ALL_DATA", "--option", "custom=maybe", expect=2)

    def test_vendor_span_and_fee_preview(self):
        result = build(
            "GET_VENDOR_TRAFFIC_REPORT",
            "--account",
            "vendor",
            "--start",
            "2026-11-01",
            "--end",
            "2026-11-30",
            "--option",
            "reportPeriod=DAY",
            "--split",
        )
        self.assertEqual(len(result["bodies"]), 2)
        build("GET_FBA_ESTIMATED_FBA_FEES_TXT_DATA", "--start", "2026-12-19", expect=2)
        build("GET_FBA_ESTIMATED_FBA_FEES_TXT_DATA", "--start", "2026-12-17")
