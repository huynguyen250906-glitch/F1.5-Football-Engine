import unittest
from pathlib import Path

from engine.gmodel_m01_ablation import run_multiseason_ablation


class GModelM01AblationTest(unittest.TestCase):
    def test_multiseason_ablation_beats_unshrunk_and_fixes_margin_compression(self):
        paths = [
            Path("data/backfill-review/football.json/2023-24/en.1.json"),
            Path("data/backfill-review/football.json/2024-25/en.1.json"),
            Path("data/backfill-review/football.json/2025-26/en.1.json"),
        ]
        res = run_multiseason_ablation(paths, warmup_matches=80, k_total=10.0, k_margin=4.0)
        self.assertEqual(res["grade"], "U")
        self.assertFalse(res["weights_changed"])
        self.assertTrue(res["strict_prior_date_only"])
        self.assertTrue(res["season_isolated"])
        self.assertGreaterEqual(res["total_holdout_matches"], 500)

        pooled = res["pooled_epl_metrics"]
        # Decoupled attack*defense improves Margin MAE vs uniform k=10 (fixes favorite compression)
        self.assertLess(
            pooled["m01_decoupled_att_def"]["mae_margin"],
            pooled["m01_uniform_eb_k10"]["mae_margin"],
        )
        # And preserves Total MAE & Brier improvement over unshrunk venue
        self.assertLess(
            pooled["m01_decoupled_att_def"]["mae_total"],
            pooled["baseline_unshrunk_venue"]["mae_total"],
        )
        self.assertLess(
            pooled["m01_decoupled_att_def"]["brier_o25"],
            pooled["baseline_unshrunk_venue"]["brier_o25"],
        )


if __name__ == "__main__":
    unittest.main()
