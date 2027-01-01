"""F1.5 Milestone M01 — F00 Pre-Lock Market & Sign Integrity Guard.

Addresses recurring operational/workflow defects observed through Batch 2026-12-31:
- F00 / E01: Asian Handicap sign-inversion anomalies (e.g., R31-01 Fulham +0.75 yellows, Batch 010 Lecce +2.5 corners).
- Unsupported non-quarter lines (e.g., 2.375 in Batch 2026-12-30).
- Retroactive locks (kickoff <= lock timestamp), duplicate fixture/market entries, and prohibited sources.

Status: REVIEW_ONLY candidate gate; does not alter STATE.json grade U or activate live betting.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple


PROHIBITED_SOURCES = ("the_odds_api", "theoddsapi", "b1.4", "b1.4.4", "basketball")
MIN_HK_ODDS = 0.50
MAX_HK_ODDS = 2.50


@dataclass
class MarketCheckResult:
    fixture_id: str
    market: str
    status: str  # OK | NOT_READY | F00_SIGN_UNVERIFIED | BLOCKED
    flags: List[str] = field(default_factory=list)
    detail: str = ""


def is_valid_quarter_line(line: float) -> bool:
    """Asian lines must be exact multiples of 0.25 (e.g., 0, 0.25, 0.5, 0.75, 2.5)."""
    scaled = round(line * 4.0)
    return abs(line * 4.0 - scaled) < 1e-9


def check_handicap_sign_anomaly(
    home_hcp: float,
    expected_home_margin: Optional[float],
    market: str,
    threshold: float = 0.75,
) -> Tuple[bool, str]:
    """Detect likely sign inversion on Asian Handicap lines."""
    if expected_home_margin is None or abs(home_hcp) < 1e-9:
        return False, ""
    implied_home_margin = -home_hcp
    opposite_sign = (expected_home_margin * implied_home_margin) < 0
    gap = abs(expected_home_margin - implied_home_margin)
    if opposite_sign and gap >= threshold:
        return (
            True,
            f"F00_SIGN_UNVERIFIED on {market}: supplied H({home_hcp:+.2f}) implies home margin "
            f"{implied_home_margin:+.2f}, contradicting reference margin {expected_home_margin:+.2f} "
            f"(gap={gap:.2f} >= {threshold:.2f}). Confirm bookmaker sign convention before locking.",
        )
    return False, ""


def validate_prelock_batch(
    fixtures: List[Dict[str, Any]],
    lock_time_iso: str,
    sources: Optional[List[str]] = None,
    sign_threshold: float = 0.75,
) -> Dict[str, Any]:
    """Run F00 pre-lock integrity checks across a candidate batch."""
    lock_dt = datetime.fromisoformat(lock_time_iso)
    batch_flags: List[str] = []
    market_results: List[MarketCheckResult] = []
    seen_fixture_ids = set()

    for src in (sources or []):
        low = src.lower()
        if any(bad in low for bad in PROHIBITED_SOURCES):
            batch_flags.append(f"PROHIBITED_SOURCE:{src}")

    for fx in fixtures:
        fid = str(fx.get("id", "UNKNOWN"))
        if fid in seen_fixture_ids:
            batch_flags.append(f"DUPLICATE_FIXTURE:{fid}")
        seen_fixture_ids.add(fid)

        kickoff_iso = fx.get("kickoff_iso")
        if kickoff_iso:
            ko_dt = datetime.fromisoformat(kickoff_iso)
            if ko_dt <= lock_dt:
                market_results.append(
                    MarketCheckResult(
                        fixture_id=fid,
                        market="ALL",
                        status="BLOCKED",
                        flags=["RETROACTIVE_LOCK_FORBIDDEN"],
                        detail=f"Kickoff {kickoff_iso} <= lock {lock_time_iso}",
                    )
                )
                continue

        o1 = fx.get("o1") or {}
        ref = fx.get("ref") or {}

        for m_key, ref_mgn_key, is_hcp in [
            ("g_tot", None, False),
            ("g_hcp_h", "g_mgn_s", True),
            ("c_tot", None, False),
            ("c_hcp_h", "c_mgn_s", True),
            ("y_tot", None, False),
            ("y_hcp_h", "y_mgn_all", True),
        ]:
            val = o1.get(m_key)
            if val is None:
                continue
            flags: List[str] = []
            status = "OK"
            detail = ""

            if not is_valid_quarter_line(float(val)):
                status = "NOT_READY"
                flags.append("UNSUPPORTED_NON_QUARTER_LINE")
                detail = f"Line {val} is not a multiple of 0.25"

            odds_key = f"{m_key}_odds"
            if odds_key in o1 and o1[odds_key] is not None:
                od = float(o1[odds_key])
                if not (MIN_HK_ODDS <= od <= MAX_HK_ODDS):
                    status = "NOT_READY"
                    flags.append("HK_ODDS_OUT_OF_BOUNDS")

            if is_hcp and status == "OK":
                exp_mgn = ref.get(ref_mgn_key)
                is_anom, msg = check_handicap_sign_anomaly(
                    float(val), exp_mgn, m_key, threshold=sign_threshold
                )
                if is_anom:
                    status = "F00_SIGN_UNVERIFIED"
                    flags.append("F00_SIGN_UNVERIFIED")
                    detail = msg

            market_results.append(
                MarketCheckResult(
                    fixture_id=fid,
                    market=m_key,
                    status=status,
                    flags=flags,
                    detail=detail,
                )
            )

    blocked = [r for r in market_results if r.status in ("BLOCKED", "F00_SIGN_UNVERIFIED")]
    not_ready = [r for r in market_results if r.status == "NOT_READY"]
    return {
        "schema": 1,
        "module": "F00_MARKET_GUARD_M01",
        "lock_time_iso": lock_time_iso,
        "batch_flags": batch_flags,
        "total_markets_checked": len(market_results),
        "ok_count": sum(1 for r in market_results if r.status == "OK"),
        "not_ready_count": len(not_ready),
        "flagged_or_blocked_count": len(blocked),
        "can_auto_lock_all": (len(batch_flags) == 0 and len(blocked) == 0),
        "results": [r.__dict__ for r in market_results],
    }
