import unittest

from engine.f00_market_guard import (
    check_handicap_sign_anomaly,
    is_valid_quarter_line,
    validate_prelock_batch,
)
from engine.f15_diagnostics_v2 import (
    classify_yellow_card_cohort,
    empirical_bayes_shrink,
    evaluate_corner_margin_quarantine,
    evaluate_corner_under_volatility,
    recency_weighted_mean,
)


class F00MarketGuardTest(unittest.TestCase):
    def test_quarter_line_validation(self):
        self.assertTrue(is_valid_quarter_line(2.5))
        self.assertTrue(is_valid_quarter_line(-0.75))
        self.assertFalse(is_valid_quarter_line(2.375))

    def test_r31_01_fulham_card_sign_inversion_flagged(self):
        flagged, msg = check_handicap_sign_anomaly(0.75, 1.05, "y_hcp_h")
        self.assertTrue(flagged)
        self.assertIn("F00_SIGN_UNVERIFIED", msg)

    def test_batch_validation_catches_sign_and_retroactive_and_prohibited(self):
        fixtures = [
            {
                "id": "01",
                "kickoff_iso": "2026-12-31T02:30:00+07:00",
                "ref": {"y_mgn_all": 1.05, "g_mgn_s": -0.765},
                "o1": {"y_hcp_h": 0.75, "g_hcp_h": 1.0, "g_tot": 2.375},
            },
            {
                "id": "02",
                "kickoff_iso": "2026-12-31T01:00:00+07:00",
                "ref": {"g_mgn_s": -0.5},
                "o1": {"g_tot": 2.5},
            },
        ]
        rep = validate_prelock_batch(
            fixtures,
            lock_time_iso="2026-12-31T01:31:04+07:00",
            sources=["the_odds_api"],
        )
        self.assertFalse(rep["can_auto_lock_all"])
        self.assertIn("PROHIBITED_SOURCE:the_odds_api", rep["batch_flags"])
        self.assertEqual(rep["not_ready_count"], 1)
        self.assertEqual(rep["flagged_or_blocked_count"], 2)


class F15DiagnosticsV2Test(unittest.TestCase):
    def test_empirical_bayes_shrinkage_pulls_small_venue_toward_season(self):
        shrunk = empirical_bayes_shrink(venue_mean=3.625, venue_n=8, season_mean=3.147, prior_strength_k=10.0)
        self.assertGreater(shrunk, 3.147)
        self.assertLess(shrunk, 3.625)

    def test_recency_weighted_mean_prioritizes_recent_matches(self):
        vals = [0.0, 0.0, 0.0, 0.0, 2.0, 2.0, 2.0, 2.0]
        simple_mean = sum(vals) / len(vals)
        decayed = recency_weighted_mean(vals, decay_lambda=0.25)
        self.assertLess(decayed, simple_mean)

    def test_corner_under_volatility_guard_blocks_r31_02_and_r31_04(self):
        r31_02 = evaluate_corner_under_volatility(goal_hcp_abs=0.75, ref_corner_total=9.10, o1_corner_total=10.0)
        self.assertFalse(r31_02["eligible_for_priority_group"])
        r31_04 = evaluate_corner_under_volatility(goal_hcp_abs=0.50, ref_corner_total=9.00, o1_corner_total=9.5)
        self.assertFalse(r31_04["eligible_for_priority_group"])

    def test_corner_margin_quarantine_lr08(self):
        res = evaluate_corner_margin_quarantine(3.763, 2.163)
        self.assertTrue(res["corner_margin_quarantined"])

    def test_yellow_cohort_isolation_lr10(self):
        res = classify_yellow_card_cohort("fotmob_pure_y", second_yellow_red_occurred=True)
        self.assertEqual(res["cohort"], "PURE_YELLOW_COHORT")
        self.assertFalse(res["poolable_with_other_cohorts"])
        self.assertEqual(res["settlement_status"], "CARD_RULE_DISPUTE_PENDING")


if __name__ == "__main__":
    unittest.main()
