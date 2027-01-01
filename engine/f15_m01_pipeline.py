"""F1.5 Milestone M01 — End-to-End Diagnostic Replay Runner (REVIEW_ONLY).

Executes F00 pre-lock market guard and M01 diagnostic guards (LR-01, LR-06, LR-08, LR-10)
against archived batch JSON files and outputs a deterministic audit report.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

from engine.f00_market_guard import validate_prelock_batch
from engine.f15_diagnostics_v2 import (
    classify_yellow_card_cohort,
    empirical_bayes_shrink,
    evaluate_corner_margin_quarantine,
    evaluate_corner_under_volatility,
)


def run_m01_batch_audit(diagnostic_path: Path) -> Dict[str, Any]:
    data = json.loads(diagnostic_path.read_text(encoding="utf-8"))
    fixtures = data.get("fixtures", [])
    lock_iso = data.get("lock_timestamp_ict", "2026-12-31T01:31:04+07:00")

    f00_report = validate_prelock_batch(
        fixtures=fixtures,
        lock_time_iso=lock_iso,
        sources=["USER_O1", "OFFICIAL_MANUAL"],
    )

    lr01_shrunk = []
    lr06_corner_under_checks = []
    for fx in fixtures:
        ref = fx.get("ref") or {}
        o1 = fx.get("o1") or {}
        fid = fx.get("id")
        if "g_tot_v" in ref and "g_tot_s" in ref:
            lr01_shrunk.append(
                {
                    "fixture_id": fid,
                    "g_tot_venue_raw": ref["g_tot_v"],
                    "g_tot_season": ref["g_tot_s"],
                    "g_tot_m01_shrunk": empirical_bayes_shrink(
                        ref["g_tot_v"], 9, ref["g_tot_s"], prior_strength_k=10.0
                    ),
                }
            )
        if "c_tot" in o1 and "c_tot_s" in ref and "g_hcp_h" in o1:
            if ref["c_tot_s"] < o1["c_tot"]:
                lr06_corner_under_checks.append(
                    {
                        "fixture_id": fid,
                        "match": f"{fx.get('home')} vs {fx.get('away')}",
                        **evaluate_corner_under_volatility(
                            goal_hcp_abs=abs(float(o1["g_hcp_h"])),
                            ref_corner_total=float(ref["c_tot_s"]),
                            o1_corner_total=float(o1["c_tot"]),
                        ),
                    }
                )

    lr08_status = evaluate_corner_margin_quarantine(
        historical_corner_margin_mae=3.763,
        historical_corner_total_mae=2.163,
        ratio_limit=1.5,
    )
    lr10_pure_y = classify_yellow_card_cohort("fotmob_pure_y", second_yellow_red_occurred=True)

    return {
        "batch_id": data.get("batch_id"),
        "milestone": "M01",
        "grade": "U",
        "f00_summary": {
            "total_markets_checked": f00_report["total_markets_checked"],
            "ok_count": f00_report["ok_count"],
            "not_ready_count": f00_report["not_ready_count"],
            "flagged_or_blocked_count": f00_report["flagged_or_blocked_count"],
            "can_auto_lock_all": f00_report["can_auto_lock_all"],
            "flagged_markets": [
                r for r in f00_report["results"] if r["status"] != "OK"
            ],
        },
        "lr01_venue_shrinkage_sample": lr01_shrunk,
        "lr06_corner_under_guard": lr06_corner_under_checks,
        "lr08_corner_margin_quarantine": lr08_status,
        "lr10_yellow_cohort_check": lr10_pure_y,
    }


if __name__ == "__main__":
    target = Path(
        sys.argv[1]
        if len(sys.argv) > 1
        else "data/quality-review/2026-12-31-mixed-manual-O1-diagnostic.json"
    )
    print(json.dumps(run_m01_batch_audit(target), indent=2, ensure_ascii=False))
