import importlib.util
import unittest
from pathlib import Path


spec = importlib.util.spec_from_file_location("score", Path(__file__).with_name("score.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ScoreTest(unittest.TestCase):
    def setUp(self):
        self.pairs = [
            {"id": "a", "a": "yes", "b": "no"},
            {"id": "b", "a": "source A", "b": "source B"},
            {"id": "c", "a": "same", "b": "same"},
        ]
        self.reference = {"a": ["exclusive", "opposite"], "b": ["exclude", "source"],
                          "c": ["equivalent", "equal"]}
        self.reviews = [
            {"reviewer": "A", "judgments": [
                {"id": "a", "label": "abstain", "anchor_a": "yes", "anchor_b": "no"},
                {"id": "b", "label": "exclusive", "anchor_a": "source A", "anchor_b": "source B"},
                {"id": "c", "label": "other", "anchor_a": "same", "anchor_b": "same"},
            ]},
            {"reviewer": "B", "judgments": [
                {"id": "a", "label": "exclusive", "anchor_a": "yes", "anchor_b": "no"},
                {"id": "b", "label": "exclude", "anchor_a": "source A", "anchor_b": "source B"},
                {"id": "c", "label": "equivalent", "anchor_a": "same", "anchor_b": "same"},
            ]},
        ]

    def test_scoring_and_abstention(self):
        result = module.score(self.pairs, self.reference, self.reviews)
        a = result["reviewers"]["A"]
        self.assertEqual(a["judged"], 2)
        self.assertEqual(a["targets"]["exclusive"],
                         {"reference_count": 1, "tp": 0, "fp": 1, "fn": 0, "abstained": 1})
        self.assertEqual(a["targets"]["equivalent"]["fn"], 1)
        self.assertEqual(result["disagreement"][0]["count"], 3)

    def test_invalid_anchor_and_incomplete_review_rejected(self):
        self.reviews[0]["judgments"][0]["anchor_a"] = "not in text"
        with self.assertRaises(ValueError):
            module.score(self.pairs, self.reference, self.reviews)
        self.reviews[0]["judgments"][0]["anchor_a"] = "yes"
        self.reviews[0]["judgments"].pop()
        with self.assertRaises(ValueError):
            module.score(self.pairs, self.reference, self.reviews)

    def test_duplicate_and_unknown_ids_rejected(self):
        self.reviews[0]["judgments"][1]["id"] = "a"
        with self.assertRaises(ValueError):
            module.score(self.pairs, self.reference, self.reviews)
        self.reviews[0]["judgments"][1]["id"] = "missing"
        with self.assertRaises(ValueError):
            module.score(self.pairs, self.reference, self.reviews)


if __name__ == "__main__":
    unittest.main()
