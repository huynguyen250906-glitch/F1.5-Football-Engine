import unittest
from pathlib import Path

from engine.f15_m01_closeout_audit import (
    run_m01_closeout_audit,
    verify_manifest_hashes,
    verify_state_references,
)


class F15M01CloseoutAuditTest(unittest.TestCase):
    def setUp(self):
        self.repo_root = Path(".")

    def test_manifest_sha256_hashes_remain_unmodified(self):
        res = verify_manifest_hashes(self.repo_root)
        self.assertEqual(res["total_pinned"], 6)
        self.assertEqual(res["matched_count"], 6)
        self.assertTrue(res["all_matched"])

    def test_state_git_blob_references_and_invariants_remain_unmodified(self):
        res = verify_state_references(self.repo_root)
        self.assertEqual(res["total_references"], 5)
        self.assertEqual(res["matched_count"], 5)
        self.assertTrue(res["all_matched"])
        self.assertTrue(res["all_invariants_valid"])

    def test_full_m01_closeout_audit_passes_all_gates(self):
        report = run_m01_closeout_audit(self.repo_root)
        self.assertTrue(report["all_gates_passed"])
        self.assertTrue(report["ready_for_owner_merge_review"])
        self.assertTrue(report["auto_merge_forbidden"])
        self.assertEqual(report["grade"], "U")
        self.assertFalse(report["weights_changed"])
        self.assertEqual(report["primary_count_added"], 0)
        self.assertEqual(report["modules_verified"]["count"], 11)
        self.assertEqual(report["artifacts_verified"]["count"], 7)
        summary = report["g_c_y_summary"]
        self.assertEqual(summary["g_model_multiseason_holdout_n"], 900)
        self.assertIsNotNone(summary["g_model_baseline_ece"])
        self.assertIsNotNone(summary["g_model_m01_decoupled_ece"])
        self.assertLess(summary["g_model_m01_decoupled_ece"], summary["g_model_baseline_ece"])
        self.assertTrue(summary["dixon_coles_beats_baseline_1x2"])
        self.assertTrue(summary["ah_quarter_line_all_5_beat_baseline"])
        self.assertEqual(summary["five_batch_replay_fixtures"], 27)
        self.assertTrue(summary["five_batch_c_nb2_beats_poisson"])
        self.assertTrue(summary["five_batch_y_nb2_beats_poisson"])
        self.assertTrue(summary["c_model_nb2_beats_poisson_log_loss"])
        self.assertTrue(summary["y_model_pure_y_beats_all_cards_mae"])


if __name__ == "__main__":
    unittest.main()
