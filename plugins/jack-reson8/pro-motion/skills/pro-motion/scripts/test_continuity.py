import json
import unittest
from pathlib import Path

from continuity import check


class ContinuityTest(unittest.TestCase):
    def setUp(self):
        example = Path(__file__).resolve().parents[1] / "assets/template/continuity.json"
        self.doc = json.loads(example.read_text(encoding="utf8"))
        self.second = self.doc["shots"][1]["continuity"]

    def test_intentional_cut(self):
        self.assertEqual(check(self.doc), [])

    def test_wrong_subject(self):
        self.second["in"]["subject"] = "note-04"
        self.assertIn("subject", check(self.doc)[0])

    def test_unexplained_camera(self):
        self.second["cut"].clear()
        self.assertIn("camera", check(self.doc)[0])

    def test_stale_reason(self):
        self.second["in"]["camera"] = "wide"
        self.assertIn("stale", check(self.doc)[0])

    def test_missing_field(self):
        del self.second["out"]["form"]
        self.assertTrue(check(self.doc))

    def test_duplicate(self):
        self.doc["shots"][1]["id"] = 1
        self.assertTrue(check(self.doc))

    def test_empty(self):
        self.assertTrue(check({"shots": []}))


if __name__ == "__main__":
    unittest.main()
