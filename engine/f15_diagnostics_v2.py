"""F1.5 Milestone M01 — Candidate Analytical Upgrades (REVIEW_ONLY).

Directly targets longitudinal errors LR-01, LR-04, LR-06, LR-08, LR-10 identified across
13 batches (Batches 008-015 + 5 manual O1 diagnostic batches through 2026-12-31):
- LR-01: Empirical Bayes shrinkage of small-sample venue splits toward season mean.
- LR-04: Exponential recency-decay estimator for recent form shifts.
- LR-06: Game-state volatility guard restricting fragile Corner Unders from priority groups.
- LR-08: Corner margin allocation quarantine while margin MAE > 1.5x total MAE.
- LR-10: Strict FotMob pure-Y cohort isolation & 2nd-yellow rule dispute tagging.

Status: CANDIDATE_REVIEW_ONLY (Grade U remains active; no fitted weights claimed).
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence


def empirical_bayes_shrink(
    venue_mean: float,
    venue_n: int,
    season_mean: float,
    prior_strength_k: float = 10.0,
) -> float:
    """Shrink noisy venue mean toward season mean (fixes LR-01 small-sample venue overfitting)."""
    if venue_n < 0 or prior_strength_k <= 0:
        raise ValueError("venue_n must be >= 0 and prior_strength_k > 0")
    weight = venue_n / (venue_n + prior_strength_k)
    return round(weight * venue_mean + (1.0 - weight) * season_mean, 4)


def recency_weighted_mean(
    values_newest_first: Sequence[float],
    decay_lambda: float = 0.15,
) -> float:
    """Compute exponentially time-decayed mean (addresses LR-04 static-window lag)."""
    if not values_newest_first:
        raise ValueError("values_newest_first cannot be empty")
    if decay_lambda < 0:
        raise ValueError("decay_lambda must be >= 0")
    weights = [math.exp(-decay_lambda * idx) for idx in range(len(values_newest_first))]
    total_w = sum(weights)
    return round(sum(v * w for v, w in zip(values_newest_first, weights)) / total_w, 4)


def evaluate_corner_under_volatility(
    goal_hcp_abs: float,
    ref_corner_total: float,
    o1_corner_total: float,
    expected_shots_total: Optional[float] = None,
) -> Dict[str, Any]:
    """Game-state sensitivity guard for Corner Unders (addresses LR-06)."""
    reasons: List[str] = []
    gap = round(o1_corner_total - ref_corner_total, 3)
    if goal_hcp_abs >= 0.75:
        reasons.append(f"HIGH_HANDICAP_IMBALANCE(|g_hcp|={goal_hcp_abs:.2f})")
    if gap < 0.75:
        reasons.append(f"THIN_CORNER_UNDER_MARGIN(gap={gap:.2f})")
    if expected_shots_total is not None and expected_shots_total >= 26.0:
        reasons.append(f"HIGH_SHOT_VOLUME({expected_shots_total:.1f})")

    high_risk = len(reasons) > 0
    return {
        "eligible_for_priority_group": not high_risk,
        "risk_level": "HIGH_VOLATILITY_CORNER_UNDER" if high_risk else "STANDARD",
        "gap_below_o1": gap,
        "reasons": reasons,
    }


def evaluate_corner_margin_quarantine(
    historical_corner_margin_mae: float,
    historical_corner_total_mae: float,
    ratio_limit: float = 1.5,
) -> Dict[str, Any]:
    """Quarantine Corner Handicap picks while margin MAE exceeds 1.5x total MAE (LR-08)."""
    if historical_corner_total_mae <= 0:
        raise ValueError("historical_corner_total_mae must be > 0")
    ratio = round(historical_corner_margin_mae / historical_corner_total_mae, 3)
    quarantined = ratio > ratio_limit
    return {
        "corner_margin_quarantined": quarantined,
        "margin_to_total_mae_ratio": ratio,
        "ratio_limit": ratio_limit,
        "policy_action": "EXCLUDE_FROM_PRIORITY_GROUPS" if quarantined else "ALLOW_DIAGNOSTIC_TEST",
    }


def classify_yellow_card_cohort(
    source_definition: str,
    second_yellow_red_occurred: bool = False,
) -> Dict[str, Any]:
    """Enforce LR-10 strict cohort separation (pure_yellow vs all_cards) and 2nd-yellow dispute tagging."""
    norm = source_definition.strip().lower()
    if norm in ("fotmob_pure_y", "pure_yellow", "yellow_only"):
        cohort = "PURE_YELLOW_COHORT"
    elif norm in ("all_cards", "yellow_plus_red", "card_points"):
        cohort = "ALL_CARDS_COHORT"
    else:
        cohort = "UNCLASSIFIED_DO_NOT_POOL"

    settlement_status = (
        "CARD_RULE_DISPUTE_PENDING" if second_yellow_red_occurred else "PENDING_BOOKMAKER_RULE"
    )
    return {
        "cohort": cohort,
        "poolable_with_other_cohorts": False,
        "settlement_status": settlement_status,
        "second_yellow_flag": second_yellow_red_occurred,
    }
