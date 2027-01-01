import unittest
from pathlib import Path

from engine.f00_market_guard import (
    check_handicap_sign_anomaly,
    is_valid_quarter_line,
    validate_prelock_batch,
)
from engine.f02_xi_and_settlement_gate import (
    evaluate_prelock_xi_gate,
    evaluate_settlement_rule_gate,
)
from engine.f15_diagnostics_v2 import (
    classify_yellow_card_cohort,
    empirical_bayes_shrink,
    evaluate_corner_margin_quarantine,
    evaluate_corner_under_volatility,
    recency_weighted_mean,
)
from engine.f15_m01_pipeline import run_m01_batch_audit


class F00MarketGuardTest(unittest.TestCase):
    def test_quarter_line_validation(self):
        self.assertTrue(is_valid_quarter_line(2.5))
        self.assertTrue(is_valid_quarter_line(-0.75))
        self.assertFalse(is_valid_quarter_line(2.375))  # Batch 2026-12-30 defect

    def test_r31_01_fulham_card_sign_inversion_flagged(self):
        # Fulham +0.75 yellows implies home margin -0.75, while ref y_mgn_all is +1.05 (gap 1.80)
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
                "kickoff_iso": "2026-12-31T01:00:00+07:00",  # before lock!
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
        self.assertEqual(rep["not_ready_count"], 1)  # 2.375 line
        self.assertEqual(rep["flagged_or_blocked_count"], 2)  # R31-01 sign + fixture 02 retroactive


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


class F02XIAndSettlementGateTest(unittest.TestCase):
    def test_provisional_and_off_xi_blocked_from_primary(self):
        prov = evaluate_prelock_xi_gate(
            "01", None, None, "PROVISIONAL_WHOSCORED", None,
            "2026-12-31T01:31:04+07:00", "2026-12-31T02:30:00+07:00",
        )
        self.assertFalse(prov.eligible_for_primary)
        self.assertEqual(prov.xi_gate_status, "PROVISIONAL_BLOCKED")

        off = evaluate_prelock_xi_gate(
            "02", None, None, "OFF", None,
            "2026-12-31T01:31:04+07:00", "2026-12-31T02:30:00+07:00",
        )
        self.assertFalse(off.eligible_for_primary)
        self.assertEqual(off.xi_gate_status, "MISSING_BLOCKED")

    def test_official_xi_passes_when_valid_and_before_lock(self):
        home_xi = [f"H{i}" for i in range(1, 12)]
        away_xi = [f"A{i}" for i in range(1, 12)]
        ok = evaluate_prelock_xi_gate(
            "01", home_xi, away_xi, "OFFICIAL",
            "2026-12-31T01:20:00+07:00",
            "2026-12-31T01:31:04+07:00",
            "2026-12-31T02:30:00+07:00",
        )
        self.assertTrue(ok.eligible_for_primary)
        self.assertEqual(ok.xi_gate_status, "OFFICIAL_VERIFIED")

    def test_official_xi_blocked_on_timeline_or_overlap(self):
        home_xi = [f"H{i}" for i in range(1, 12)]
        away_xi = ["H1"] + [f"A{i}" for i in range(2, 12)]
        bad = evaluate_prelock_xi_gate(
            "01", home_xi, away_xi, "OFFICIAL",
            "2026-12-31T02:00:00+07:00",  # published AFTER lock!
            "2026-12-31T01:31:04+07:00",
            "2026-12-31T02:30:00+07:00",
        )
        self.assertFalse(bad.eligible_for_primary)
        self.assertEqual(bad.xi_gate_status, "INVALID_BLOCKED")
        self.assertIn("XI_PLAYER_OVERLAP_ACROSS_TEAMS", bad.reasons)

    def test_settlement_rule_gate_blocks_unverified_2nd_yellow(self):
        blocked = evaluate_settlement_rule_gate(
            "02", "y_tot", bookmaker_rule_id=None,
            second_yellow_occurred=True, official_provider_verified=False,
        )
        self.assertFalse(blocked["can_settle_official"])
        self.assertIn("SECOND_YELLOW_DISPUTE_BLOCKED", blocked["flags"])

        ok = evaluate_settlement_rule_gate(
            "02", "y_tot", bookmaker_rule_id="PURE_YELLOW_2ND_COUNTS_1",
            second_yellow_occurred=True, official_provider_verified=True,
        )
        self.assertTrue(ok["can_settle_official"])
        self.assertEqual(ok["settlement_status"], "VERIFIED_SETTLEMENT")

    def test_m01_end_to_end_replay_on_real_batch_2026_12_31(self):
        diag_path = Path("data/quality-review/2026-12-31-mixed-manual-O1-diagnostic.json")
        rep = run_m01_batch_audit(diag_path)
        self.assertEqual(rep["f00_summary"]["total_markets_checked"], 46)
        self.assertEqual(rep["f00_summary"]["flagged_or_blocked_count"], 3)
        self.assertFalse(rep["f00_summary"]["can_auto_lock_all"])
        self.assertTrue(rep["lr08_corner_margin_quarantine"]["corner_margin_quarantined"])


if __name__ == "__main__":
    unittest.main()
