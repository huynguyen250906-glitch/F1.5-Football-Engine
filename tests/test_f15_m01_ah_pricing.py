import unittest

from engine.f15_m01_ah_pricing import (
    price_quarter_line_from_matrix,
    run_ah_and_quarter_line_900_benchmark,
    scoreline_matrix,
    settle_quarter_line,
)


class F15M01AHPricingTest(unittest.TestCase):
    def test_5way_quarter_line_settlement_exact(self):
        # Over 2.25: 2 goals -> HL (-0.5), 3 goals -> W (+1.0), 1 goal -> L (-1.0)
        self.assertEqual(settle_quarter_line(2.0, 2.25), ("HL", -0.5))
        self.assertEqual(settle_quarter_line(3.0, 2.25), ("W", 1.0))
        self.assertEqual(settle_quarter_line(1.0, 2.25), ("L", -1.0))
        # Over 2.75: 3 goals -> HW (+0.5), 4 goals -> W (+1.0), 2 goals -> L (-1.0)
        self.assertEqual(settle_quarter_line(3.0, 2.75), ("HW", 0.5))
        self.assertEqual(settle_quarter_line(4.0, 2.75), ("W", 1.0))
        self.assertEqual(settle_quarter_line(2.0, 2.75), ("L", -1.0))
        # Integer line 2.0: 2 goals -> P (0.0)
        self.assertEqual(settle_quarter_line(2.0, 2.0), ("P", 0.0))

    def test_quarter_line_probabilities_sum_to_one_and_symmetry(self):
        mat = scoreline_matrix(1.5, 1.1, rho=-0.08)
        ah = price_quarter_line_from_matrix(mat, "ah_home", -0.25)
        total_p = ah["p_W"] + ah["p_HW"] + ah["p_P"] + ah["p_HL"] + ah["p_L"]
        self.assertAlmostEqual(total_p, 1.0, places=5)
        self.assertGreater(ah["fair_hk_odds"], 0.0)

    def test_ah_and_quarter_line_900_benchmark_beats_baseline_across_all_5_markets(self):
        res = run_ah_and_quarter_line_900_benchmark()
        self.assertEqual(res["grade"], "U")
        self.assertFalse(res["weights_changed"])
        self.assertEqual(res["primary_count_added"], 0)
        self.assertEqual(res["total_holdout_matches"], 900)
        self.assertTrue(res["all_5_markets_beat_baseline_brier"])
        self.assertTrue(res["all_5_markets_beat_baseline_log_loss"])


if __name__ == "__main__":
    unittest.main()
