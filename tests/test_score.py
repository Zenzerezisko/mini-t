import json
import unittest
from pathlib import Path

from scripts.score import score, validate_rubric


def test_rubric():
    return {
        "version": "test",
        "categories": [
            {"id":"one","name":"First","criteria":[
                {"id":"a","points":50,"rule":"A"},
                {"id":"b","points":50,"rule":"B"},
            ]}
        ],
        "wallet_specific": {"MetaMask":[{"id":"MM01","name":"Security"}]}
    }


def run(observations, custom=None, eligible=True):
    return {
        "rubric_version":"test","eligible":eligible,"wallet":"MetaMask",
        "observations":observations,"wallet_specific_tests":custom or {}
    }


class RatingScoreTests(unittest.TestCase):
    def test_rating_one_is_zero_and_five_is_full_score(self):
        for rating, expected in [(1,0),(5,100)]:
            result = score(test_rubric(), run({
                "a":{"outcome":"rated","rating":rating},
                "b":{"outcome":"rated","rating":rating}
            }))
            self.assertEqual(result["final_score"], expected)

    def test_midpoint_rating_three_is_fifty(self):
        result = score(test_rubric(), run({
            "a":{"outcome":"rated","rating":3},
            "b":{"outcome":"rated","rating":3}
        }))
        self.assertEqual(result["final_score"], 50)

    def test_weighted_average_and_incomplete_range(self):
        result = score(test_rubric(), run({
            "a":{"outcome":"rated","rating":5},
            "b":{"outcome":"blocked","rating":None}
        }))
        self.assertEqual(result["earned_points"], 50)
        self.assertEqual(result["unresolved_points"], 50)
        self.assertEqual(result["possible_range"], [50,100])
        self.assertEqual(result["coverage_percent"], 50)
        self.assertIsNone(result["final_score"])

    def test_optional_remarks_and_wallet_specific_are_separate(self):
        result = score(test_rubric(), run(
            {"a":{"outcome":"rated","rating":4,"remark":"Clear"},
             "b":{"outcome":"rated","rating":4,"remark":""}},
            {"MM01":{"outcome":"rated","rating":5,"remark":"Found settings"}}
        ))
        self.assertEqual(result["final_score"], 75)
        self.assertEqual(result["wallet_specific"]["MM01"]["rating"], 5)

    def test_reject_invalid_ratings_and_unknown_ids(self):
        for rating in (0,6,2.5,"5",True):
            with self.subTest(rating=rating), self.assertRaises(ValueError):
                score(test_rubric(), run({
                    "a":{"outcome":"rated","rating":rating}
                }))
        with self.assertRaises(ValueError):
            score(test_rubric(), run({"wrong":{"outcome":"unverified","rating":None}}))

    def test_out_of_scope_has_no_score(self):
        result = score(test_rubric(), run({}, eligible=False))
        self.assertEqual(result["status"], "out_of_scope")
        self.assertIsNone(result["final_score"])

    def test_real_rubric_and_template_match(self):
        root = Path(__file__).resolve().parents[1]
        rubric = json.loads((root / "rubric.json").read_text(encoding="utf-8"))
        template = json.loads((root / "templates" / "run.json").read_text(encoding="utf-8"))
        criteria = [c for category in rubric["categories"] for c in category["criteria"]]
        self.assertEqual(len(criteria), 15)
        self.assertEqual({c["id"] for c in criteria}, set(template["observations"]))
        self.assertEqual(validate_rubric(rubric) and len(criteria), 15)
        result = score(rubric, template)
        self.assertEqual(result["coverage_percent"], 0)
        self.assertIsNone(result["final_score"])


if __name__ == "__main__":
    unittest.main()
