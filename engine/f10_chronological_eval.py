"""F1.5 Milestone M01 — F10 Non-Overlapping Chronological Holdout & Proper-Score Evaluator (LR-07).

Addresses LR-07 (overlapping window double-counting) and prepares preregistered out-of-sample
evaluation metrics required by MASTER.md (Brier Score, Log-Loss, ECE, MAE) before any future
G -> C -> Y model fitting.

Status: REVIEW_ONLY evaluation utility; Grade U remains active, no fitted weights claimed.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Sequence, Tuple


EPS = 1e-12


def brier_score(probs: Sequence[float], outcomes: Sequence[int]) -> float:
    """Compute binary Brier Score: mean((p - y)^2)."""
    if not probs or len(probs) != len(outcomes):
        raise ValueError("probs and outcomes must be non-empty and equal length")
    for p, y in zip(probs, outcomes):
        if not (0.0 <= p <= 1.0) or y not in (0, 1):
            raise ValueError("probs must be in [0, 1] and outcomes in {0, 1}")
    return round(sum((p - y) ** 2 for p, y in zip(probs, outcomes)) / len(probs), 6)


def log_loss(probs: Sequence[float], outcomes: Sequence[int]) -> float:
    """Compute binary Log-Loss with numerical clipping."""
    if not probs or len(probs) != len(outcomes):
        raise ValueError("probs and outcomes must be non-empty and equal length")
    total = 0.0
    for p, y in zip(probs, outcomes):
        if not (0.0 <= p <= 1.0) or y not in (0, 1):
            raise ValueError("probs must be in [0, 1] and outcomes in {0, 1}")
        pc = min(max(p, EPS), 1.0 - EPS)
        total += -(y * math.log(pc) + (1 - y) * math.log(1.0 - pc))
    return round(total / len(probs), 6)


def expected_calibration_error(
    probs: Sequence[float],
    outcomes: Sequence[int],
    n_bins: int = 5,
) -> float:
    """Compute Expected Calibration Error (ECE) over equal-width probability bins."""
    if not probs or len(probs) != len(outcomes) or n_bins <= 0:
        raise ValueError("Invalid inputs for ECE")
    n = len(probs)
    ece = 0.0
    for b in range(n_bins):
        lo = b / n_bins
        hi = (b + 1) / n_bins
        bucket = [
            (p, y)
            for p, y in zip(probs, outcomes)
            if (lo <= p < hi) or (b == n_bins - 1 and lo <= p <= hi)
        ]
        if not bucket:
            continue
        avg_p = sum(p for p, _ in bucket) / len(bucket)
        avg_y = sum(y for _, y in bucket) / len(bucket)
        ece += (len(bucket) / n) * abs(avg_p - avg_y)
    return round(ece, 6)


def split_chronological_non_overlapping(
    records: Sequence[Dict[str, Any]],
    date_key: str = "date_iso",
    train_ratio: float = 0.7,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Strictly sort by timestamp and split without date-boundary leakage (fixes LR-07).

    Any records sharing the exact boundary timestamp with the last training record are kept
    in the training partition so the holdout set contains strictly later timestamps only.
    """
    if not records or not (0.0 < train_ratio < 1.0):
        raise ValueError("records must be non-empty and train_ratio in (0, 1)")
    ordered = sorted(records, key=lambda r: str(r[date_key]))
    cut = max(1, int(len(ordered) * train_ratio))
    boundary_ts = str(ordered[cut - 1][date_key])

    train = [r for r in ordered if str(r[date_key]) <= boundary_ts]
    holdout = [r for r in ordered if str(r[date_key]) > boundary_ts]
    return train, holdout


def evaluate_holdout_report(
    probs: Sequence[float],
    outcomes: Sequence[int],
    n_bins: int = 5,
) -> Dict[str, Any]:
    """Produce a standardized out-of-sample proper-scoring evaluation report."""
    return {
        "n_samples": len(probs),
        "brier_score": brier_score(probs, outcomes),
        "log_loss": log_loss(probs, outcomes),
        "ece": expected_calibration_error(probs, outcomes, n_bins=n_bins),
        "grade_promotion_allowed": False,
        "note": "Descriptive out-of-sample proper-score check; Grade U remains active until full preregistered sample.",
    }
