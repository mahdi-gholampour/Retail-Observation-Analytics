"""Domain contracts, edge cases and deterministic accounting."""

from copy import deepcopy
import json
from pathlib import Path
import random
import unittest

from inventory_analytics import Settings, analyze
from inventory_analytics.core import intersection_over_union, MAX_ROWS

ROOT = Path(__file__).resolve().parents[1]


def fixture():
    return json.loads((ROOT / "examples/observation.json").read_text(encoding="utf-8"))


def detection(identifier="d01", product="snack", category="snacks", score=.9, box=None):
    return dict(detection_id=identifier, product=product, category=category,
                confidence=score, box=[0, 0, 10, 10] if box is None else box)


class AnalyticsTests(unittest.TestCase):
    def test_exact_example_report(self):
        expected = json.loads((ROOT / "examples/expected-report.json").read_text(encoding="utf-8"))
        self.assertEqual(analyze(fixture()), expected)

    def test_iou_geometry(self):
        a = (0, 0, 10, 10)
        self.assertEqual(intersection_over_union(a, a), 1)
        self.assertEqual(intersection_over_union(a, (10, 0, 20, 10)), 0)
        self.assertAlmostEqual(intersection_over_union(a, (5, 0, 15, 10)), 1/3)

    def test_same_product_overlap_and_audit(self):
        result = analyze(fixture())
        duplicate = result["detection_audit"][1]
        self.assertEqual(duplicate["decision"], "overlap_suppressed")
        self.assertEqual(duplicate["duplicate_of"], "d01")

    def test_distinct_classes_retained_by_default(self):
        p = fixture()
        p["detections"] = [detection(), detection("d02", "drink", "drinks")]
        self.assertEqual(analyze(p)["summary"]["retained_detections"], 2)

    def test_explicit_class_agnostic_mode(self):
        p = fixture()
        p["detections"] = [detection(), detection("d02", "drink", "drinks")]
        result = analyze(p, Settings(overlap_mode="class-agnostic"))
        self.assertEqual(result["summary"]["retained_detections"], 1)
        self.assertEqual(result["detection_audit"][1]["duplicate_of"], "d01")

    def test_overlap_off(self):
        self.assertEqual(analyze(fixture(), Settings(overlap_mode="off"))["summary"]["retained_detections"], 5)

    def test_exact_thresholds_are_inclusive(self):
        p = fixture()
        p["detections"] = [detection(score=.25), detection("d02", score=.25)]
        result = analyze(p, Settings(iou_threshold=1))
        self.assertEqual(result["summary"]["retained_detections"], 1)
        self.assertEqual(result["summary"]["below_confidence"], 0)

    def test_empty_observation(self):
        p = fixture()
        p["detections"] = []
        report = analyze(p)
        self.assertEqual(report["product_counts"], {})
        self.assertTrue(all(r["status"] == "not_observed" for r in report["inventory_review"]))

    def test_zero_target_not_observed_no_review(self):
        p = fixture()
        p["detections"] = []
        p["inventory"] = [dict(product="snack", category="snacks", expected=0, minimum=0)]
        result = analyze(p)["inventory_review"][0]
        self.assertEqual(result["status"], "not_observed")
        self.assertFalse(result["review_required"])

    def test_unlisted_product_review(self):
        r = analyze(fixture())["inventory_review"][-1]
        self.assertEqual((r["product"], r["status"], r["expected"]), ("unlisted-item", "unlisted_observed", None))

    def test_above_reference_requires_review(self):
        p = fixture()
        p["inventory"][0]["expected"] = 1
        p["inventory"][0]["minimum"] = 1
        r = next(r for r in analyze(p)["inventory_review"] if r["product"] == "snack")
        self.assertEqual(r["status"], "above_reference_observed")
        self.assertTrue(r["review_required"])

    def test_invalid_thresholds(self):
        for kwargs in ({"confidence": True}, {"confidence": float("nan")},
                       {"iou_threshold": 0}, {"iou_threshold": float("inf")},
                       {"overlap_mode": "unknown"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                Settings(**kwargs)

    def test_invalid_boxes_and_scores(self):
        for change in ({"box": [-1, 0, 10, 10]}, {"box": [0, 0, 641, 10]},
                       {"box": [0, 0, .1, 10]}, {"box": [0, 5, 10, 4]},
                       {"box": [False, 0, 10, 10]}, {"confidence": float("inf")},
                       {"confidence": 10**400}, {"confidence": True}):
            p = fixture()
            p["detections"][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                analyze(p)

    def test_invalid_identifier_and_csv_formula(self):
        p = fixture()
        p["detections"][0]["product"] = "=1+1"
        with self.assertRaises(ValueError):
            analyze(p)

    def test_duplicate_detection_ids(self):
        p = fixture()
        p["detections"][1]["detection_id"] = "d01"
        with self.assertRaisesRegex(ValueError, "duplicate detection"):
            analyze(p)

    def test_duplicate_inventory(self):
        p = fixture()
        p["inventory"].append(p["inventory"][0].copy())
        with self.assertRaisesRegex(ValueError, "duplicate inventory"):
            analyze(p)

    def test_category_mismatch_rejected_even_below_threshold(self):
        p = fixture()
        p["detections"][0].update(category="wrong", confidence=.01)
        with self.assertRaisesRegex(ValueError, "inconsistent product category"):
            analyze(p)

    def test_unknown_product_category_consistency(self):
        p = fixture()
        p["detections"].append(detection("d07", "unlisted-item", "wrong"))
        with self.assertRaisesRegex(ValueError, "inconsistent product category"):
            analyze(p)

    def test_invalid_inventory_quantities(self):
        for change in ({"expected": True}, {"expected": -1}, {"minimum": 11},
                       {"minimum": .5}, {"expected": 1_000_001}):
            p = fixture()
            p["inventory"][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                analyze(p)

    def test_invalid_document_structure(self):
        cases = []
        p = fixture()
        p["schema_version"] = True
        cases.append(p)
        p = fixture()
        p["frame"]["width"] = 0
        cases.append(p)
        p = fixture()
        p["detections"][0]["extra"] = "unrecognized"
        cases.append(p)
        p = fixture()
        p["inventory"] = {}
        cases.append(p)
        for payload in cases:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                analyze(payload)

    def test_row_limit(self):
        p = fixture()
        p["detections"] = [None] * (MAX_ROWS + 1)
        with self.assertRaisesRegex(ValueError, "at most"):
            analyze(p)

    def test_deterministic_order_and_unchanged_input(self):
        p = fixture()
        before = deepcopy(p)
        expected = analyze(p)
        self.assertEqual(p, before)
        rng = random.Random(42)
        for _ in range(25):
            rng.shuffle(p["detections"])
            rng.shuffle(p["inventory"])
            self.assertEqual(analyze(p), expected)

    def test_accounting_invariants_on_randomized_fixtures(self):
        rng = random.Random(2026)
        for _ in range(50):
            p = fixture()
            p["detections"] = []
            for i in range(rng.randrange(0, 30)):
                x, y = rng.randrange(0, 5) * 10, rng.randrange(0, 5) * 10
                p["detections"].append(detection(f"d{i:03}", score=rng.random(), box=[x, y, x+10, y+10]))
            for mode in ("same-product", "class-agnostic", "off"):
                report = analyze(p, Settings(overlap_mode=mode))
                s = report["summary"]
                self.assertEqual(s["input_detections"], s["retained_detections"] + s["below_confidence"] + s["overlap_suppressed"])
                self.assertEqual(sum(report["product_counts"].values()), s["retained_detections"])
                self.assertEqual(sum(report["category_counts"].values()), s["retained_detections"])
                retained = {r["detection_id"] for r in report["detection_audit"] if r["decision"] == "retained"}
                self.assertTrue(all(r["duplicate_of"] in retained for r in report["detection_audit"] if r["decision"] == "overlap_suppressed"))


if __name__ == "__main__":
    unittest.main()
