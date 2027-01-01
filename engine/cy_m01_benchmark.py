"""F1.5 Milestone M01 — C-Model (Corners NB2 vs Poisson) & Y-Model (pure-Y vs all-cards) Benchmark.

Evaluates Negative Binomial (NB2, capturing overdispersion var = mu + alpha*mu^2) vs Poisson
on Corners (C-Model, LR-06) and compares FotMob pure-Y vs all-cards cohort isolation on
Yellow Cards (Y-Model, LR-10) using archived Batch 2026-12-31 pre-lock + post-match records.

Status: REVIEW_ONLY diagnostic benchmark; Grade U remains active, weights_changed = false.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List

from engine.f10_chronological_eval import brier_score, log_loss


def poisson_pmf(k: int, lam: float) -> float:
    if k < 0 or lam <= 0:
        return 0.0
    return math.exp(k * math.log(lam) - lam - math.lgamma(k + 1))


def nb2_pmf(k: int, mu: float, alpha: float) -> float:
    """Negative Binomial (NB2) PMF with mean mu and variance mu + alpha * mu^2."""
    if k < 0 or mu <= 0:
        return 0.0
    if alpha <= 1e-9:
        return poisson_pmf(k, mu)
    r = 1.0 / alpha
    p = r / (r + mu)
    log_prob = (
        math.lgamma(k + r)
        - math.lgamma(r)
        - math.lgamma(k + 1)
        + r * math.log(p)
        + k * math.log(1.0 - p)
    )
    return math.exp(log_prob)


def prob_over_line(mu: float, line: float, alpha: float = 0.0) -> float:
    """Compute P(X > line) for count variable X under Poisson (alpha=0) or NB2 (alpha>0).

    For half/quarter lines, evaluates strict integer threshold floor(line) + 1.
    """
    k_max = int(math.floor(line))
    cdf = sum(nb2_pmf(k, mu, alpha) for k in range(k_max + 1))
    return min(max(1.0 - cdf, 1e-6), 1.0 - 1e-6)


def run_cy_m01_benchmark(
    diag_path: Path,
    update_path: Path,
    corner_alpha: float = 0.08,
    yellow_alpha: float = 0.12,
) -> Dict[str, Any]:
    diag = json.loads(diag_path.read_text(encoding="utf-8"))
    upd = json.loads(update_path.read_text(encoding="utf-8"))

    res_by_id = {str(r["id"]): r for r in upd.get("results", [])}

    c_pois_probs: List[float] = []
    c_nb2_probs: List[float] = []
    c_outcomes: List[int] = []
    c_abs_err_s: List[float] = []
    c_abs_err_o1: List[float] = []

    y_fm_probs_nb2: List[float] = []
    y_all_probs_nb2: List[float] = []
    y_outcomes: List[int] = []
    y_err_fm: List[float] = []
    y_err_all: List[float] = []
    y_err_o1: List[float] = []

    for fx in diag.get("fixtures", []):
        fid = str(fx["id"])
        res = res_by_id.get(fid)
        if not res:
            continue
        ref = fx.get("ref") or {}
        o1 = fx.get("o1") or {}

        # C-Model (Corners)
        if "corners" in res and "c_tot" in o1 and "c_tot_s" in ref:
            act_c = int(res["corners"][0]) + int(res["corners"][1])
            line_c = float(o1["c_tot"])
            mu_c = float(ref["c_tot_s"])
            c_abs_err_s.append(abs(mu_c - act_c))
            c_abs_err_o1.append(abs(line_c - act_c))
            # Binary over check on non-push matches
            if act_c != line_c:
                c_outcomes.append(1 if act_c > line_c else 0)
                c_pois_probs.append(prob_over_line(mu_c, line_c, alpha=0.0))
                c_nb2_probs.append(prob_over_line(mu_c, line_c, alpha=corner_alpha))

        # Y-Model (Yellow Cards — pure-Y vs all-cards cohort isolation)
        if "yellows" in res and "y_tot" in o1 and "y_tot_fm" in ref and "y_tot_all" in ref:
            act_y = int(res["yellows"][0]) + int(res["yellows"][1])
            line_y = float(o1["y_tot"])
            mu_fm = float(ref["y_tot_fm"])
            mu_all = float(ref["y_tot_all"])
            y_err_fm.append(abs(mu_fm - act_y))
            y_err_all.append(abs(mu_all - act_y))
            y_err_o1.append(abs(line_y - act_y))
            if act_y != line_y:
                y_outcomes.append(1 if act_y > line_y else 0)
                y_fm_probs_nb2.append(prob_over_line(mu_fm, line_y, alpha=yellow_alpha))
                y_all_probs_nb2.append(prob_over_line(mu_all, line_y, alpha=yellow_alpha))

    return {
        "schema": 1,
        "engine": "F1.5",
        "milestone": "M01",
        "scope": "REVIEW_ONLY_CY_DIAGNOSTIC_BENCHMARK",
        "grade": "U",
        "weights_changed": False,
        "batch_id": diag.get("batch_id"),
        "c_model_corners": {
            "n_fixtures": len(c_abs_err_s),
            "n_non_push_binary": len(c_outcomes),
            "corner_alpha_nb2": corner_alpha,
            "mae_season_ref": round(sum(c_abs_err_s) / len(c_abs_err_s), 4),
            "mae_o1_market": round(sum(c_abs_err_o1) / len(c_abs_err_o1), 4),
            "poisson_brier": brier_score(c_pois_probs, c_outcomes),
            "nb2_brier": brier_score(c_nb2_probs, c_outcomes),
            "poisson_log_loss": log_loss(c_pois_probs, c_outcomes),
            "nb2_log_loss": log_loss(c_nb2_probs, c_outcomes),
            "nb2_beats_poisson_log_loss": log_loss(c_nb2_probs, c_outcomes) < log_loss(c_pois_probs, c_outcomes),
        },
        "y_model_yellow_cards": {
            "n_fixtures": len(y_err_fm),
            "n_non_push_binary": len(y_outcomes),
            "yellow_alpha_nb2": yellow_alpha,
            "mae_fotmob_pure_y": round(sum(y_err_fm) / len(y_err_fm), 4),
            "mae_o1_market": round(sum(y_err_o1) / len(y_err_o1), 4),
            "mae_all_cards": round(sum(y_err_all) / len(y_err_all), 4),
            "pure_y_nb2_brier": brier_score(y_fm_probs_nb2, y_outcomes),
            "all_cards_nb2_brier": brier_score(y_all_probs_nb2, y_outcomes),
            "pure_y_nb2_log_loss": log_loss(y_fm_probs_nb2, y_outcomes),
            "all_cards_nb2_log_loss": log_loss(y_all_probs_nb2, y_outcomes),
            "pure_y_beats_all_cards_mae": (sum(y_err_fm) / len(y_err_fm)) < (sum(y_err_all) / len(y_err_all)),
        },
        "note": "Small-sample diagnostic check (n=7-8); descriptive only, not out-of-sample validation.",
    }


if __name__ == "__main__":
    out = run_cy_m01_benchmark(
        Path("data/quality-review/2026-12-31-mixed-manual-O1-diagnostic.json"),
        Path("data/quality-review/2026-12-31-mixed-manual-O1-full-update.json"),
    )
    out_path = Path("data/quality-review/2027-01-02-cy-m01-benchmark.json")
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))
