"""Exercise the distributed examples with synthetic SQP rows, without network access."""
import unittest
from pathlib import Path

REFERENCES = Path(__file__).resolve().parents[1] / "references"


def example(name):
    path = REFERENCES / (name + ".md")
    code = path.read_text(encoding="utf-8").split("```python\n", 1)[1].split("```", 1)[0]
    namespace = {}
    exec(compile(code, str(path), "exec"), namespace)
    return namespace


def row(query, impressions, clicks, purchases):
    return {
        "searchQueryData": {"searchQuery": query},
        "impressionData": {"asinImpressionCount": impressions, "totalQueryImpressionCount": 250,
                           "asinImpressionShare": 100 * impressions / 250},
        "clickData": {"asinClickCount": clicks, "totalClickCount": 50},
        "cartAddData": {"asinCartAddCount": 1, "totalCartAddCount": 10},
        "purchaseData": {"asinPurchaseCount": purchases, "totalPurchaseCount": 5},
    }


class AcquisitionTests(unittest.TestCase):
    def test_batch_boundaries_and_order(self):
        batch = example("report-acquisition")["sqp_batches"]
        ids = [f"B{i:09d}" for i in range(37)]
        groups = batch(ids + [ids[0]])
        self.assertEqual([len(g) for g in groups], [197, 197, 10])
        self.assertEqual(" ".join(groups).split(), ids)
        self.assertEqual(batch([]), [])
        for bad in ("short", "B000 00001", None):
            with self.assertRaises(ValueError):
                batch([ids[0], bad])


class CountsOnlyTests(unittest.TestCase):
    def setUp(self):
        code = example("theme-analysis")
        self.funnel = code["funnel"]
        self.phrases = code["phrases"]

    def test_raw_counts_and_missing_values(self):
        item = row("storage hooks", 1, 1, 0)
        item["purchaseData"]["totalPurchaseCount"] = 0
        item["purchaseData"]["asinPurchaseShare"] = None
        result = self.funnel([item])
        self.assertEqual(result["counts_and_share"]["Impression"], (1, 250, .004))
        self.assertEqual(result["counts_and_share"]["CartAdd"], (1, 10, .1))
        self.assertEqual(result["counts_and_share"]["Purchase"], (0, 0, None))
        self.assertEqual(result["asin"]["purchases_per_click"], 0)
        del item["clickData"]["asinClickCount"]
        result = self.funnel([item, row("garage hooks", 80, 9, 1)])
        self.assertIsNone(result["asin"]["ctr"])
        self.assertIsNone(result["asin_purchase_per_click_95"])
        self.assertEqual(result["market"]["ctr"], .2)

    def test_overlap_and_pooled_ratios_without_labels(self):
        rows = [row("Garage hooks hooks", 100, 9, 0), row("ladder hooks", 25, 1, 0)]
        groups = self.phrases(rows)
        self.assertEqual(groups["hooks"], self.funnel(rows))
        self.assertEqual(groups["hooks"]["asin"]["ctr"], 10 / 125)
        self.assertEqual(groups["garage hooks"], groups["garage hooks hooks"])
        self.assertEqual(groups["hooks"]["counts_and_share"]["Click"], (10, 100, .1))
        low, high = groups["hooks"]["asin_purchase_per_click_95"]
        self.assertAlmostEqual(low, 0)
        self.assertAlmostEqual(high, .27753, places=4)
        for clicks, purchases in [(0, 0), (2, 3)]:
            result = self.funnel([row("hooks", 90, clicks, purchases)])
            self.assertIsNone(result["asin_purchase_per_click_95"])
