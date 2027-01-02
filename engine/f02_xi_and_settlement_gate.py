"""F1.5 Milestone M01 — F02 Pre-Lock Official XI Gate (LR-03) & Settlement Rule Gate (LR-10).

Addresses the two remaining operational blockers from Checkpoint CP-M01-2027-01-02:
- LR-03: Enforces strict OFFICIAL pre-lock starting XI verification (11+11 unique players,
  published_at < lock_time < kickoff_time) before any fixture can be considered for PRIMARY.
- LR-10: Enforces explicit bookmaker settlement rule verification (pure_yellow vs all_cards vs
  card_points) and blocks silent adjudication when a 2nd-yellow red card occurs without a
  verified rule ID.

Status: REVIEW_ONLY gate module; Grade U remains active, primary_count unchanged.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence


VALID_SETTLEMENT_RULES = {
    "PURE_YELLOW_2ND_COUNTS_1": "Only yellow cards counted; 2nd yellow counts as 1 yellow, resulting red excluded.",
    "PURE_YELLOW_2ND_EXCLUDED": "Only standalone yellow cards counted; 2nd yellow + red excluded.",
    "ALL_CARDS_2ND_COUNTS_2": "Yellow=1, Red=1; 2nd yellow + red counts as 2 cards (1Y + 1R).",
    "CARD_POINTS_Y10_R25_MAX35": "Yellow=10 pts, Direct Red=25 pts, 2nd Yellow+Red=35 pts max per player.",
}


@dataclass
class XIGateResult:
    fixture_id: str
    xi_gate_status: str  # OFFICIAL_VERIFIED | PROVISIONAL_BLOCKED | MISSING_BLOCKED | INVALID_BLOCKED
    eligible_for_primary: bool
    reasons: List[str] = field(default_factory=list)


def evaluate_prelock_xi_gate(
    fixture_id: str,
    home_xi: Optional[Sequence[str]],
    away_xi: Optional[Sequence[str]],
    xi_status: str,
    published_at_iso: Optional[str],
    lock_time_iso: str,
    kickoff_iso: str,
) -> XIGateResult:
    """Verify LR-03 pre-lock official XI gate."""
    reasons: List[str] = []
    norm_status = (xi_status or "OFF").strip().upper()

    if norm_status != "OFFICIAL":
        gate = "PROVISIONAL_BLOCKED" if "PROVISIONAL" in norm_status else "MISSING_BLOCKED"
        reasons.append(f"XI_NOT_OFFICIAL(status={norm_status})")
        return XIGateResult(fixture_id, gate, False, reasons)

    if not home_xi or not away_xi:
        reasons.append("XI_PLAYER_LIST_MISSING")
        return XIGateResult(fixture_id, "MISSING_BLOCKED", False, reasons)

    home_clean = [p.strip() for p in home_xi if isinstance(p, str) and p.strip()]
    away_clean = [p.strip() for p in away_xi if isinstance(p, str) and p.strip()]
    if len(home_clean) != 11 or len(set(home_clean)) != 11:
        reasons.append(f"HOME_XI_INVALID_COUNT({len(set(home_clean))})")
    if len(away_clean) != 11 or len(set(away_clean)) != 11:
        reasons.append(f"AWAY_XI_INVALID_COUNT({len(set(away_clean))})")
    if set(home_clean) & set(away_clean):
        reasons.append("XI_PLAYER_OVERLAP_ACROSS_TEAMS")

    if not published_at_iso:
        reasons.append("XI_PUBLISHED_TIMESTAMP_MISSING")
    else:
        pub_dt = datetime.fromisoformat(published_at_iso)
        lock_dt = datetime.fromisoformat(lock_time_iso)
        ko_dt = datetime.fromisoformat(kickoff_iso)
        if not (pub_dt < lock_dt < ko_dt):
            reasons.append("XI_TIMELINE_VIOLATION(require published_at < lock_time < kickoff)")

    if reasons:
        return XIGateResult(fixture_id, "INVALID_BLOCKED", False, reasons)
    return XIGateResult(fixture_id, "OFFICIAL_VERIFIED", True, [])


def evaluate_settlement_rule_gate(
    fixture_id: str,
    market: str,
    bookmaker_rule_id: Optional[str],
    second_yellow_occurred: bool = False,
    official_provider_verified: bool = False,
) -> Dict[str, Any]:
    """Verify LR-10 settlement rule & 2nd-yellow dispute control."""
    flags: List[str] = []
    rule_valid = bookmaker_rule_id in VALID_SETTLEMENT_RULES

    if not rule_valid:
        flags.append("UNVERIFIED_BOOKMAKER_RULE_ID")
    if not official_provider_verified:
        flags.append("OFFICIAL_SETTLEMENT_UNVERIFIED")
    if market.startswith("y_") and second_yellow_occurred and not rule_valid:
        flags.append("SECOND_YELLOW_DISPUTE_BLOCKED")

    can_settle_official = rule_valid and official_provider_verified
    return {
        "fixture_id": fixture_id,
        "market": market,
        "bookmaker_rule_id": bookmaker_rule_id,
        "can_settle_official": can_settle_official,
        "settlement_status": "VERIFIED_SETTLEMENT" if can_settle_official else "PENDING_ADJUDICATION",
        "flags": flags,
    }
