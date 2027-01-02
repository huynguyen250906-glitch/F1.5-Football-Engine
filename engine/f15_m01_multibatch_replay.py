"""F1.5 Milestone M01 — 5-Batch (27-Match) Longitudinal G/C/Y Replay & Pooled Diagnostic Audit.

Pools all 5 archived manual O1 batches (2026-12-26, 2026-12-27/28, 2026-12-29, 2026-12-30,
2026-12-31; 27 total fixtures) to evaluate Goals (G), Corners (C: NB2 vs Poisson), and
Yellow Cards (Y: NB2 vs Poisson) against O1 market lines on a unified longitudinal cohort.

Status: REVIEW_ONLY diagnostic replay; Grade U active, weights_changed = false, primary_count = 0.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from engine.cy_m01_benchmark import prob_over_line
from engine.f10_chronological_eval import brier_score, log_loss


STANDARD_BATCH_FILES = [
    ("2026-12-26-boxing-day", "data/quality-review/2026-12-26-boxing-day-full-postmatch.json"),
    ("2026-12-27-manual-O1", "data/quality-review/2026-12-28-manual-O1-full-update.json"),
    ("2026-12-29-primeira-liga", "data/quality-review/2026-12-29-primeira-liga-full-update.json"),
    ("2026-12-30-mixed-manual-O1", "data/quality-review/2026-12-30-mixed-manual-O1-full-update.json"),
]


def _to_float(val: Any) -> Optional[float]:
    if val is None or val == "":
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _extract_market_line(markets: List[Dict[str, Any]], suffix: str) -> Optional[float]:
    for m in markets:
        code = str(m.get("market_code") or m.get("code") or m.get("key") or "")
        if code.endswith(suffix) or code == suffix:
            raw = m.get("original_line")
            if raw is None and isinstance(m.get("original_input"), dict):
                raw = m["original_input"].get("line")
            return _to_float(raw)
    return None


def _extract_ref_sum(ref: Dict[str, Any], key: str) -> Optional[float]:
    val = ref.get(key)
    if isinstance(val, list) and len(val) == 2:
        a, b = _to_float(val[0]), _to_float(val[1])
        if a is not None and b is not None:
            return a + b
    return None


def _extract_actual_sum(actual: Dict[str, Any], key: str) -> Optional[int]:
    val = actual.get(key)
    if isinstance(val, list) and len(val) == 2 and val[0] is not None and val[1] is not None:
        return int(val[0]) + int(val[1])
    return None


def _load_all_5_batch_records(repo_root: Path) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    records: List[Dict[str, Any]] = []
    per_batch_counts: Dict[str, int] = {}

    for batch_id, rel_path in STANDARD_BATCH_FILES:
        data = json.loads((repo_root / rel_path).read_text(encoding="utf-8"))
        fixtures = data.get("fixtures", [])
        per_batch_counts[batch_id] = len(fixtures)
        for fx in fixtures:
            actual = fx.get("actual") or {}
            ref = fx.get("reference") or {}
            markets = fx.get("markets") or []
            records.append(
                {
                    "batch_id": batch_id,
                    "fixture_id": str(fx.get("fixture_id") or fx.get("id")),
                    "g_actual": _extract_actual_sum(actual, "goals"),
                    "g_ref": _extract_ref_sum(ref, "goals"),
                    "g_line": _extract_market_line(markets, "goals_total"),
                    "c_actual": _extract_actual_sum(actual, "corners"),
                    "c_ref": _extract_ref_sum(ref, "corners"),
                    "c_line": _extract_market_line(markets, "corners_total"),
                    "y_actual": _extract_actual_sum(actual, "yellow_cards"),
                    "y_ref": _extract_ref_sum(ref, "yellow_cards"),
                    "y_line": _extract_market_line(markets, "yellow_cards_total"),
                }
            )

    # Batch 5: 2026-12-31 (paired diagnostic + full-update)
    diag31 = json.loads(
        (repo_root / "data/quality-review/2026-12-31-mixed-manual-O1-diagnostic.json").read_text(
            encoding="utf-8"
        )
    )
    upd31 = json.loads(
        (repo_root / "data/quality-review/2026-12-31-mixed-manual-O1-full-update.json").read_text(
            encoding="utf-8"
        )
    )
    res31 = {str(r["id"]): r for r in upd31.get("results", [])}
    fixtures31 = diag31.get("fixtures", [])
    per_batch_counts["2026-12-31-mixed-manual-O1"] = len(fixtures31)
    for fx in fixtures31:
        fid = str(fx["id"])
        r = res31.get(fid) or {}
        ref = fx.get("ref") or {}
        o1 = fx.get("o1") or {}
        records.append(
            {
                "batch_id": "2026-12-31-mixed-manual-O1",
                "fixture_id": fid,
                "g_actual": _extract_actual_sum(r, "ft"),
                "g_ref": _to_float(ref.get("g_tot_s")),
                "g_line": _to_float(o1.get("g_tot")),
                "c_actual": _extract_actual_sum(r, "corners"),
                "c_ref": _to_float(ref.get("c_tot_s")),
                "c_line": _to_float(o1.get("c_tot")),
                "y_actual": _extract_actual_sum(r, "yellows"),
                "y_ref": _to_float(ref.get("y_tot_fm")),
                "y_line": _to_float(o1.get("y_tot")),
            }
        )

    return records, per_batch_counts


def _evaluate_market(
    records: List[Dict[str, Any]],
    prefix: str,
    nb2_alpha: float,
) -> Dict[str, Any]:
    abs_err_ref: List[float] = []
    abs_err_line: List[float] = []
    pois_probs: List[float] = []
    nb2_probs: List[float] = []
    outcomes: List[int] = []

    for rec in records:
        act = rec.get(f"{prefix}_actual")
        mu = rec.get(f"{prefix}_ref")
        line = rec.get(f"{prefix}_line")
        if act is None or mu is None or line is None:
            continue
        abs_err_ref.append(abs(mu - act))
        abs_err_line.append(abs(line - act))
        if act != line:
            outcomes.append(1 if act > line else 0)
            pois_probs.append(prob_over_line(mu, line, alpha=0.0))
            nb2_probs.append(prob_over_line(mu, line, alpha=nb2_alpha))

    n = len(abs_err_ref)
    p_brier = brier_score(pois_probs, outcomes) if outcomes else None
    n_brier = brier_score(nb2_probs, outcomes) if outcomes else None
    p_ll = log_loss(pois_probs, outcomes) if outcomes else None
    n_ll = log_loss(nb2_probs, outcomes) if outcomes else None

    return {
        "n_paired": n,
        "n_non_push_binary": len(outcomes),
        "nb2_alpha": nb2_alpha,
        "mae_reference": round(sum(abs_err_ref) / n, 4) if n else None,
        "mae_o1_market": round(sum(abs_err_line) / n, 4) if n else None,
        "poisson_brier": p_brier,
        "nb2_brier": n_brier,
        "poisson_log_loss": p_ll,
        "nb2_log_loss": n_ll,
        "nb2_beats_poisson_log_loss": (n_ll < p_ll) if (n_ll is not None and p_ll is not None) else None,
    }


def run_5batch_longitudinal_replay(
    repo_root: Path,
    corner_alpha: float = 0.08,
    yellow_alpha: float = 0.12,
) -> Dict[str, Any]:
    records, per_batch_counts = _load_all_5_batch_records(repo_root)
    return {
        "schema": 1,
        "engine": "F1.5",
        "milestone": "M01",
        "scope": "REVIEW_ONLY_5BATCH_LONGITUDINAL_REPLAY",
        "grade": "U",
        "weights_changed": False,
        "primary_count_added": 0,
        "batches_included": len(per_batch_counts),
        "total_fixtures": len(records),
        "per_batch_fixture_counts": per_batch_counts,
        "pooled_g_model_goals": _evaluate_market(records, "g", nb2_alpha=0.0),
        "pooled_c_model_corners": _evaluate_market(records, "c", nb2_alpha=corner_alpha),
        "pooled_y_model_yellow_cards": _evaluate_market(records, "y", nb2_alpha=yellow_alpha),
        "note": "Pooled 5-batch (27-match) REVIEW_ONLY diagnostic replay across manual O1 cohorts; descriptive audit only, not Grade promotion.",
    }


if __name__ == "__main__":
    root = Path(".")
    out = run_5batch_longitudinal_replay(root)
    out_path = root / "data/quality-review/2027-01-02-m01-5batch-longitudinal-replay.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))
