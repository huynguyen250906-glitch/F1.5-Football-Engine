import unittest
from pathlib import Path

from engine.f15_m01_multibatch_replay import run_5batch_longitudinal_replay


class F15M01MultiBatchReplayTest(unittest.TestCase):
    def test_5batch_longitudinal_replay_covers_all_27_fixtures_and_preserves_invariants(self):
        report = run_5batch_longitudinal_replay(Path("."))
        self.assertEqual(report["grade"], "U")
        self.assertFalse(report["weights_changed"])
        self.assertEqual(report["primary_count_added"], 0)
        self.assertEqual(report["batches_included"], 5)
        self.assertEqual(report["total_fixtures"], 27)

        g = report["pooled_g_model_goals"]
        c = report["pooled_c_model_corners"]
        y = report["pooled_y_model_yellow_cards"]

        self.assertGreaterEqual(g["n_paired"], 25)
        self.assertGreaterEqual(c["n_paired"], 25)
        self.assertGreaterEqual(y["n_paired"], 18)
        self.assertIsNotNone(c["nb2_log_loss"])
        self.assertIsNotNone(y["nb2_log_loss"])


if __name__ == "__main__":
    unittest.main()
