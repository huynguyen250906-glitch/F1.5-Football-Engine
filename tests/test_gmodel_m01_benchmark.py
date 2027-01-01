import unittest
from pathlib import Path

from engine.gmodel_m01_benchmark import (
    poisson_over_2_5,
    run_gmodel_chronological_benchmark,
)


class GModelM01BenchmarkTest(unittest.TestCase):
    def test_poisson_over_2_5_bounds_and_monotonicity(self):
        p_low = poisson_over_2_5(1.8)
        p_high = poisson_over_2_5(3.4)
        self.assertGreater(p_high, p_low)
        self.assertTrue(0.0 < p_low < 1.0)
        self.assertTrue(0.0 < p_high < 1.0)

    def test_chronological_benchmark_runs_cleanly_on_epl_archive(self):
        archive = Path("data/backfill-review/football.json/2024-25/en.1.json")
        res = run_gmodel_chronological_benchmark(archive, warmup_matches=100, prior_strength_k=10.0)
        self.assertEqual(res["grade"], "U")
        self.assertFalse(res["weights_changed"])
        self.assertTrue(res["strict_prior_date_only"])
        self.assertGreaterEqual(res["holdout_matches_evaluated"], 200)
        # Verify M01 EB shrinkage improves out-of-sample Log-Loss & Brier vs raw unshrunk venue
        self.assertLess(
            res["m01_eb_shrunk_poisson"]["brier_o25"],
            res["unshrunk_venue_poisson"]["brier_o25"],
        )
        self.assertLess(
            res["m01_eb_shrunk_poisson"]["log_loss_o25"],
            res["unshrunk_venue_poisson"]["log_loss_o25"],
        )


if __name__ == "__main__":
    unittest.main()
