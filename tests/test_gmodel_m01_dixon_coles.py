import unittest

from engine.gmodel_m01_dixon_coles import (
    run_dixon_coles_900_benchmark,
    scoreline_probs,
)


class GModelM01DixonColesTest(unittest.TestCase):
    def test_scoreline_probs_normalized_and_negative_rho_increases_draw(self):
        p0 = scoreline_probs(1.4, 1.2, rho=0.0)
        p_dc = scoreline_probs(1.4, 1.2, rho=-0.10)
        self.assertAlmostEqual(p0["p_home"] + p0["p_draw"] + p0["p_away"], 1.0, places=5)
        self.assertAlmostEqual(p_dc["p_home"] + p_dc["p_draw"] + p_dc["p_away"], 1.0, places=5)
        # Negative rho increases 0-0 and 1-1 probabilities (draws)
        self.assertGreater(p_dc["p_draw"], p0["p_draw"])

    def test_dixon_coles_900_holdout_beats_unshrunk_baseline_on_1x2(self):
        report = run_dixon_coles_900_benchmark()
        self.assertEqual(report["grade"], "U")
        self.assertFalse(report["weights_changed"])
        self.assertEqual(report["primary_count_added"], 0)
        self.assertEqual(report["total_holdout_matches"], 900)
        self.assertTrue(report["m01_beats_baseline_1x2_log_loss"])
        self.assertTrue(report["m01_beats_baseline_1x2_brier"])


if __name__ == "__main__":
    unittest.main()
