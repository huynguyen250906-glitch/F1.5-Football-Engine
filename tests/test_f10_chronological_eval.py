import unittest

from engine.f10_chronological_eval import (
    brier_score,
    evaluate_holdout_report,
    expected_calibration_error,
    log_loss,
    split_chronological_non_overlapping,
)


class F10ChronologicalEvalTest(unittest.TestCase):
    def test_proper_scores_exact_and_calibration(self):
        probs = [0.8, 0.2, 0.9, 0.1]
        outcomes = [1, 0, 1, 0]
        self.assertAlmostEqual(brier_score(probs, outcomes), 0.025, places=6)
        self.assertLess(log_loss(probs, outcomes), 0.20)
        self.assertGreaterEqual(expected_calibration_error(probs, outcomes, n_bins=5), 0.0)

    def test_chronological_split_prevents_same_timestamp_leakage(self):
        records = [
            {"id": "A", "date_iso": "2026-12-26"},
            {"id": "B", "date_iso": "2026-12-27"},
            {"id": "C", "date_iso": "2026-12-29"},
            {"id": "D", "date_iso": "2026-12-29"},  # same boundary date as C
            {"id": "E", "date_iso": "2026-12-31"},
        ]
        train, holdout = split_chronological_non_overlapping(records, train_ratio=0.6)
        train_dates = {r["date_iso"] for r in train}
        holdout_dates = {r["date_iso"] for r in holdout}
        self.assertTrue(train_dates.isdisjoint(holdout_dates))
        self.assertEqual([r["id"] for r in holdout], ["E"])

    def test_holdout_report_keeps_grade_promotion_locked(self):
        rep = evaluate_holdout_report([0.6, 0.4, 0.7, 0.3], [1, 0, 1, 0])
        self.assertEqual(rep["n_samples"], 4)
        self.assertFalse(rep["grade_promotion_allowed"])


if __name__ == "__main__":
    unittest.main()
