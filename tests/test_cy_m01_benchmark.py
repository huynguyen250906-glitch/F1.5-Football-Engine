import unittest
from pathlib import Path

from engine.cy_m01_benchmark import (
    nb2_pmf,
    poisson_pmf,
    prob_over_line,
    run_cy_m01_benchmark,
)


class CYM01BenchmarkTest(unittest.TestCase):
    def test_nb2_converges_to_poisson_when_alpha_zero(self):
        for k in range(6):
            self.assertAlmostEqual(nb2_pmf(k, 9.5, 0.0), poisson_pmf(k, 9.5), places=9)

    def test_nb2_overdispersion_flattens_extreme_tail_confidence(self):
        # When mu is well below line, NB2 has fatter upper tail than Poisson
        p_pois = prob_over_line(8.0, 10.5, alpha=0.0)
        p_nb2 = prob_over_line(8.0, 10.5, alpha=0.10)
        self.assertGreater(p_nb2, p_pois)

    def test_cy_benchmark_on_batch_2026_12_31_confirms_pure_y_superiority(self):
        res = run_cy_m01_benchmark(
            Path("data/quality-review/2026-12-31-mixed-manual-O1-diagnostic.json"),
            Path("data/quality-review/2026-12-31-mixed-manual-O1-full-update.json"),
        )
        self.assertEqual(res["grade"], "U")
        self.assertFalse(res["weights_changed"])
        self.assertTrue(res["y_model_yellow_cards"]["pure_y_beats_all_cards_mae"])
        self.assertLess(
            res["y_model_yellow_cards"]["mae_fotmob_pure_y"],
            res["y_model_yellow_cards"]["mae_o1_market"],
        )


if __name__ == "__main__":
    unittest.main()
