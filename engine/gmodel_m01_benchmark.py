"""F1.5 Milestone M01 — Strictly As-Of Chronological G-Model Benchmark (REVIEW_ONLY).

Evaluates unshrunk venue Poisson baseline vs M01 Empirical-Bayes shrunk Poisson G-Model
(LR-01) on strictly prior-date (zero future leakage) Premier League 2024/25 archived matches
using proper scoring rules from F10 (Brier Score, Log-Loss, ECE) and MAE (Total & Margin).

Status: REVIEW_ONLY benchmark; Grade U remains active, weights_changed = false.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

from engine.f10_chronological_eval import (
    brier_score,
    expected_calibration_error,
    log_loss,
)
from engine.f15_diagnostics_v2 import empirical_bayes_shrink


def poisson_over_2_5(lam_total: float) -> float:
    """Exact Poisson P(Goals >= 3) = 1 - e^-lam * (1 + lam + lam^2/2)."""
    lam = max(lam_total, 1e-6)
    p_le_2 = math.exp(-lam) * (1.0 + lam + (lam ** 2) / 2.0)
    return min(max(1.0 - p_le_2, 1e-6), 1.0 - 1e-6)


def run_gmodel_chronological_benchmark(
    archive_path: Path,
    warmup_matches: int = 100,
    prior_strength_k: float = 10.0,
) -> Dict[str, Any]:
    raw = json.loads(archive_path.read_text(encoding="utf-8"))
    matches = [
        m
        for m in raw.get("matches", [])
        if isinstance((m.get("score") or {}).get("ft"), list)
        and len(m["score"]["ft"]) == 2
    ]
    matches.sort(key=lambda m: (str(m.get("date", "")), str(m.get("time", "")), str(m.get("team1", ""))))

    unshrunk_probs: List[float] = []
    shrunk_probs: List[float] = []
    outcomes_o25: List[int] = []
    unshrunk_tot_err: List[float] = []
    shrunk_tot_err: List[float] = []
    unshrunk_mgn_err: List[float] = []
    shrunk_mgn_err: List[float] = []

    for idx in range(warmup_matches, len(matches)):
        m = matches[idx]
        m_date = str(m["date"])
        home = str(m["team1"])
        away = str(m["team2"])
        hg, ag = int(m["score"]["ft"][0]), int(m["score"]["ft"][1])

        # Strictly prior dates only (zero same-day or future leakage)
        prior = [p for p in matches[:idx] if str(p["date"]) < m_date]
        if len(prior) < 30:
            continue

        lg_home_gf = sum(int(p["score"]["ft"][0]) for p in prior) / len(prior)
        lg_away_gf = sum(int(p["score"]["ft"][1]) for p in prior) / len(prior)

        h_home_games = [p for p in prior if p["team1"] == home]
        a_away_games = [p for p in prior if p["team2"] == away]
        if not h_home_games or not a_away_games:
            continue

        h_gf_raw = sum(int(p["score"]["ft"][0]) for p in h_home_games) / len(h_home_games)
        h_ga_raw = sum(int(p["score"]["ft"][1]) for p in h_home_games) / len(h_home_games)
        a_gf_raw = sum(int(p["score"]["ft"][1]) for p in a_away_games) / len(a_away_games)
        a_ga_raw = sum(int(p["score"]["ft"][0]) for p in a_away_games) / len(a_away_games)

        # Unshrunk venue expected goals
        lam_h_raw = 0.5 * (h_gf_raw + a_ga_raw)
        lam_a_raw = 0.5 * (a_gf_raw + h_ga_raw)

        # M01 Empirical Bayes shrunk expected goals (LR-01)
        h_gf_eb = empirical_bayes_shrink(h_gf_raw, len(h_home_games), lg_home_gf, prior_strength_k)
        h_ga_eb = empirical_bayes_shrink(h_ga_raw, len(h_home_games), lg_away_gf, prior_strength_k)
        a_gf_eb = empirical_bayes_shrink(a_gf_raw, len(a_away_games), lg_away_gf, prior_strength_k)
        a_ga_eb = empirical_bayes_shrink(a_ga_raw, len(a_away_games), lg_home_gf, prior_strength_k)
        lam_h_eb = 0.5 * (h_gf_eb + a_ga_eb)
        lam_a_eb = 0.5 * (a_gf_eb + h_ga_eb)

        act_tot = hg + ag
        act_mgn = hg - ag
        outcomes_o25.append(1 if act_tot >= 3 else 0)

        unshrunk_probs.append(poisson_over_2_5(lam_h_raw + lam_a_raw))
        shrunk_probs.append(poisson_over_2_5(lam_h_eb + lam_a_eb))
        unshrunk_tot_err.append(abs((lam_h_raw + lam_a_raw) - act_tot))
        shrunk_tot_err.append(abs((lam_h_eb + lam_a_eb) - act_tot))
        unshrunk_mgn_err.append(abs((lam_h_raw - lam_a_raw) - act_mgn))
        shrunk_mgn_err.append(abs((lam_h_eb - lam_a_eb) - act_mgn))

    n = len(outcomes_o25)
    raw_metrics = {
        "mae_total": round(sum(unshrunk_tot_err) / n, 4),
        "mae_margin": round(sum(unshrunk_mgn_err) / n, 4),
        "brier_o25": brier_score(unshrunk_probs, outcomes_o25),
        "log_loss_o25": log_loss(unshrunk_probs, outcomes_o25),
        "ece_o25": expected_calibration_error(unshrunk_probs, outcomes_o25, n_bins=5),
    }
    eb_metrics = {
        "mae_total": round(sum(shrunk_tot_err) / n, 4),
        "mae_margin": round(sum(shrunk_mgn_err) / n, 4),
        "brier_o25": brier_score(shrunk_probs, outcomes_o25),
        "log_loss_o25": log_loss(shrunk_probs, outcomes_o25),
        "ece_o25": expected_calibration_error(shrunk_probs, outcomes_o25, n_bins=5),
    }
    return {
        "schema": 1,
        "engine": "F1.5",
        "milestone": "M01",
        "scope": "REVIEW_ONLY_CHRONOLOGICAL_BENCHMARK",
        "grade": "U",
        "weights_changed": False,
        "dataset": raw.get("name", str(archive_path)),
        "strict_prior_date_only": True,
        "warmup_matches": warmup_matches,
        "prior_strength_k": prior_strength_k,
        "holdout_matches_evaluated": n,
        "unshrunk_venue_poisson": raw_metrics,
        "m01_eb_shrunk_poisson": eb_metrics,
        "delta_m01_minus_unshrunk": {
            k: round(eb_metrics[k] - raw_metrics[k], 6) for k in raw_metrics
        },
        "m01_improves_all_five_metrics": all(
            eb_metrics[k] < raw_metrics[k] for k in raw_metrics
        ),
    }


if __name__ == "__main__":
    out = run_gmodel_chronological_benchmark(
        Path("data/backfill-review/football.json/2024-25/en.1.json")
    )
    out_path = Path("data/quality-review/2027-01-02-gmodel-m01-chronological-benchmark.json")
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))
