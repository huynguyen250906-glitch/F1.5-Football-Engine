"""F1.5 Milestone M01 — Dixon-Coles Joint Scoreline & 1X2 / Draw / O2.5 Calibration (900 Holdout EPL Matches).

Evaluates Dixon-Coles (1997) low-score dependence parameter rho in {0.00, -0.05, -0.08, -0.10, -0.13}
on top of the M01 decoupled Empirical Bayes G-Model across 3 strictly prior-date, season-isolated
EPL seasons (2023-24, 2024-25, 2025-26; 900 holdout matches).

Measures 3-way 1X2 multiclass Brier score, 1X2 multiclass Log-Loss, Draw calibration gap,
and Over 2.5 Brier/Log-Loss/ECE.

Status: REVIEW_ONLY benchmark; Grade U active, weights_changed = false, primary_count_added = 0.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

from engine.f10_chronological_eval import (
    brier_score,
    expected_calibration_error,
    log_loss,
)
from engine.f15_diagnostics_v2 import empirical_bayes_shrink
from engine.gmodel_m01_ablation import _extract_ft


DEFAULT_SEASONS = [
    Path("data/backfill-review/football.json/2023-24/en.1.json"),
    Path("data/backfill-review/football.json/2024-25/en.1.json"),
    Path("data/backfill-review/football.json/2025-26/en.1.json"),
]


def _pois(k: int, lam: float) -> float:
    if k < 0 or lam <= 0:
        return 0.0
    return math.exp(k * math.log(lam) - lam - math.lgamma(k + 1))


def dixon_coles_tau(hg: int, ag: int, lam_h: float, lam_a: float, rho: float) -> float:
    if hg == 0 and ag == 0:
        return max(1.0 - lam_h * lam_a * rho, 1e-6)
    if hg == 0 and ag == 1:
        return max(1.0 + lam_h * rho, 1e-6)
    if hg == 1 and ag == 0:
        return max(1.0 + lam_a * rho, 1e-6)
    if hg == 1 and ag == 1:
        return max(1.0 - rho, 1e-6)
    return 1.0


def scoreline_probs(
    lam_h: float,
    lam_a: float,
    rho: float = 0.0,
    max_goals: int = 10,
) -> Dict[str, float]:
    """Return normalized 1X2 (p_home, p_draw, p_away) and p_over_2_5 under Dixon-Coles."""
    p_h_vec = [_pois(i, lam_h) for i in range(max_goals + 1)]
    p_a_vec = [_pois(j, lam_a) for j in range(max_goals + 1)]

    total = 0.0
    p_home = 0.0
    p_draw = 0.0
    p_away = 0.0
    p_o25 = 0.0

    for i in range(max_goals + 1):
        for j in range(max_goals + 1):
            p = p_h_vec[i] * p_a_vec[j]
            if i <= 1 and j <= 1 and rho != 0.0:
                p *= dixon_coles_tau(i, j, lam_h, lam_a, rho)
            total += p
            if i > j:
                p_home += p
            elif i == j:
                p_draw += p
            else:
                p_away += p
            if i + j >= 3:
                p_o25 += p

    total = max(total, 1e-12)
    return {
        "p_home": min(max(p_home / total, 1e-6), 1.0 - 1e-6),
        "p_draw": min(max(p_draw / total, 1e-6), 1.0 - 1e-6),
        "p_away": min(max(p_away / total, 1e-6), 1.0 - 1e-6),
        "p_over_2_5": min(max(p_o25 / total, 1e-6), 1.0 - 1e-6),
    }


def multiclass_1x2_brier(preds: Sequence[Tuple[float, float, float]], outcomes: Sequence[int]) -> float:
    """Mean squared error over 3-class 1X2 vector (0=Home, 1=Draw, 2=Away)."""
    total = 0.0
    for (ph, pd, pa), y in zip(preds, outcomes):
        yh = 1.0 if y == 0 else 0.0
        yd = 1.0 if y == 1 else 0.0
        ya = 1.0 if y == 2 else 0.0
        total += (ph - yh) ** 2 + (pd - yd) ** 2 + (pa - ya) ** 2
    return round(total / len(outcomes), 6)


def multiclass_1x2_log_loss(preds: Sequence[Tuple[float, float, float]], outcomes: Sequence[int]) -> float:
    total = 0.0
    for p_vec, y in zip(preds, outcomes):
        p = min(max(p_vec[y], 1e-6), 1.0 - 1e-6)
        total -= math.log(p)
    return round(total / len(outcomes), 6)


def run_dixon_coles_900_benchmark(
    season_paths: Sequence[Path] = DEFAULT_SEASONS,
    warmup_matches: int = 80,
    k_total: float = 10.0,
    k_margin: float = 4.0,
    rho_grid: Sequence[float] = (0.0, -0.05, -0.08, -0.10, -0.13),
) -> Dict[str, Any]:
    # Collect strictly prior-date (lam_h, lam_a) pairs across all 3 seasons
    raw_pairs: List[Tuple[float, float]] = []
    dec_pairs: List[Tuple[float, float]] = []
    outcomes_1x2: List[int] = []
    outcomes_o25: List[int] = []

    for sp in season_paths:
        raw = json.loads(sp.read_text(encoding="utf-8"))
        matches = []
        for m in raw.get("matches", []):
            ft = _extract_ft(m)
            if ft is not None:
                matches.append({**m, "_ft": ft})
        matches.sort(key=lambda m: (str(m.get("date", "")), str(m.get("time", "")), str(m.get("team1", ""))))

        for idx in range(warmup_matches, len(matches)):
            m = matches[idx]
            m_date = str(m["date"])
            home = str(m["team1"])
            away = str(m["team2"])
            hg, ag = m["_ft"]

            prior = [p for p in matches[:idx] if str(p["date"]) < m_date]
            if len(prior) < 30:
                continue
            h_games = [p for p in prior if p["team1"] == home]
            a_games = [p for p in prior if p["team2"] == away]
            if not h_games or not a_games:
                continue

            lg_h = max(sum(p["_ft"][0] for p in prior) / len(prior), 0.1)
            lg_a = max(sum(p["_ft"][1] for p in prior) / len(prior), 0.1)
            nh, na = len(h_games), len(a_games)
            h_gf = sum(p["_ft"][0] for p in h_games) / nh
            h_ga = sum(p["_ft"][1] for p in h_games) / nh
            a_gf = sum(p["_ft"][1] for p in a_games) / na
            a_ga = sum(p["_ft"][0] for p in a_games) / na

            lh_raw = max(0.5 * (h_gf + a_ga), 0.05)
            la_raw = max(0.5 * (a_gf + h_ga), 0.05)

            lh_u = 0.5 * (
                empirical_bayes_shrink(h_gf, nh, lg_h, k_total)
                + empirical_bayes_shrink(a_ga, na, lg_h, k_total)
            )
            la_u = 0.5 * (
                empirical_bayes_shrink(a_gf, na, lg_a, k_total)
                + empirical_bayes_shrink(h_ga, nh, lg_a, k_total)
            )
            h_att_m = empirical_bayes_shrink(h_gf, nh, lg_h, k_margin) / lg_h
            h_def_m = empirical_bayes_shrink(h_ga, nh, lg_a, k_margin) / lg_a
            a_att_m = empirical_bayes_shrink(a_gf, na, lg_a, k_margin) / lg_a
            a_def_m = empirical_bayes_shrink(a_ga, na, lg_h, k_margin) / lg_h
            lh_mul = lg_h * h_att_m * a_def_m
            la_mul = lg_a * a_att_m * h_def_m
            tot_target = lh_u + la_u
            mul_sum = max(lh_mul + la_mul, 1e-6)
            lh_dec = max(tot_target * (lh_mul / mul_sum), 0.05)
            la_dec = max(tot_target * (la_mul / mul_sum), 0.05)

            raw_pairs.append((lh_raw, la_raw))
            dec_pairs.append((lh_dec, la_dec))
            outcomes_1x2.append(0 if hg > ag else (1 if hg == ag else 2))
            outcomes_o25.append(1 if (hg + ag) >= 3 else 0)

    n = len(outcomes_1x2)
    actual_draw_rate = round(sum(1 for y in outcomes_1x2 if y == 1) / n, 4)

    def _eval_pairs(pairs: Sequence[Tuple[float, float]], rho: float) -> Dict[str, Any]:
        preds_1x2 = []
        preds_o25 = []
        for lh, la in pairs:
            sp_out = scoreline_probs(lh, la, rho=rho)
            preds_1x2.append((sp_out["p_home"], sp_out["p_draw"], sp_out["p_away"]))
            preds_o25.append(sp_out["p_over_2_5"])
        pred_draw_rate = round(sum(p[1] for p in preds_1x2) / n, 4)
        return {
            "rho": rho,
            "brier_1x2": multiclass_1x2_brier(preds_1x2, outcomes_1x2),
            "log_loss_1x2": multiclass_1x2_log_loss(preds_1x2, outcomes_1x2),
            "pred_draw_rate": pred_draw_rate,
            "actual_draw_rate": actual_draw_rate,
            "draw_cal_gap": round(pred_draw_rate - actual_draw_rate, 4),
            "brier_o25": brier_score(preds_o25, outcomes_o25),
            "log_loss_o25": log_loss(preds_o25, outcomes_o25),
            "ece_o25": expected_calibration_error(preds_o25, outcomes_o25),
        }

    baseline_metrics = _eval_pairs(raw_pairs, rho=0.0)
    dc_sweep = [_eval_pairs(dec_pairs, rho=r) for r in rho_grid]
    best_by_1x2_ll = min(dc_sweep, key=lambda x: x["log_loss_1x2"])

    return {
        "schema": 1,
        "engine": "F1.5",
        "milestone": "M01",
        "scope": "REVIEW_ONLY_DIXON_COLES_900_BENCHMARK",
        "grade": "U",
        "weights_changed": False,
        "primary_count_added": 0,
        "total_holdout_matches": n,
        "actual_draw_rate": actual_draw_rate,
        "baseline_unshrunk_poisson": baseline_metrics,
        "m01_decoupled_dixon_coles_sweep": dc_sweep,
        "best_rho_by_1x2_log_loss": best_by_1x2_ll["rho"],
        "m01_beats_baseline_1x2_log_loss": best_by_1x2_ll["log_loss_1x2"] < baseline_metrics["log_loss_1x2"],
        "m01_beats_baseline_1x2_brier": best_by_1x2_ll["brier_1x2"] < baseline_metrics["brier_1x2"],
    }


if __name__ == "__main__":
    report = run_dixon_coles_900_benchmark()
    out_path = Path("data/quality-review/2027-01-02-gmodel-m01-dixon-coles-900.json")
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
