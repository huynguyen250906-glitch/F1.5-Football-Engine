"""F1.5 Milestone M01 — Exact Quarter-Line Asian Handicap & Total Pricing + 5-Way Settlement (W/HW/P/HL/L).

Computes exact 5-way settlement outcomes (W, HW, P, HL, L), quarter-line probabilities,
and fair no-vig HK odds directly from the Dixon-Coles bivariate scoreline matrix.
Benchmarks M01 decoupled EB + Dixon-Coles (rho=-0.08) vs unshrunk Poisson baseline across
900 strictly prior-date holdout EPL matches (2023/24, 2024/25, 2025/26) on AH 0.0 (DNB),
AH -0.5, Over 2.25, Over 2.5, and Over 2.75.

Status: REVIEW_ONLY pricing & calibration benchmark; Grade U active, weights_changed = false.
No betting advice, no stake sizing, no ROI claims.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

from engine.f10_chronological_eval import brier_score, log_loss
from engine.f15_diagnostics_v2 import empirical_bayes_shrink
from engine.gmodel_m01_ablation import _extract_ft
from engine.gmodel_m01_dixon_coles import DEFAULT_SEASONS, _pois, dixon_coles_tau


def _validate_quarter_line(line: float) -> float:
    scaled = round(line * 4.0)
    if abs(line * 4.0 - scaled) > 1e-9:
        raise ValueError(f"Unsupported non-quarter line: {line}")
    return scaled / 4.0


def settle_single_line(value: float, line: float) -> str:
    """Settle a half/integer line (W / P / L) for side > line."""
    diff = value - line
    if diff > 1e-9:
        return "W"
    if diff < -1e-9:
        return "L"
    return "P"


def settle_quarter_line(value: float, line: float) -> Tuple[str, float]:
    """Return exact F1.5 5-way settlement code (W, HW, P, HL, L) and unit net score in [-1, +1].

    For Asian Handicap on home side with line `h_line`, pass `value = (hg - ag) + h_line` and `line = 0.0`,
    or equivalently pass `value = (hg - ag)` and `line = -h_line`.
    For Over on total `T` with line `t_line`, pass `value = T` and `line = t_line`.
    """
    q = _validate_quarter_line(line)
    frac = round((q - math.floor(q)) * 4) % 4
    if frac in (0, 2):
        code = settle_single_line(value, q)
        score = 1.0 if code == "W" else (-1.0 if code == "L" else 0.0)
        return code, score

    low_code = settle_single_line(value, q - 0.25)
    high_code = settle_single_line(value, q + 0.25)
    s_map = {"W": 1.0, "P": 0.0, "L": -1.0}
    avg = 0.5 * (s_map[low_code] + s_map[high_code])
    if avg == 1.0:
        return "W", 1.0
    if avg == 0.5:
        return "HW", 0.5
    if avg == 0.0:
        return "P", 0.0
    if avg == -0.5:
        return "HL", -0.5
    return "L", -1.0


def scoreline_matrix(
    lam_h: float,
    lam_a: float,
    rho: float = -0.08,
    max_goals: int = 10,
) -> List[List[float]]:
    ph = [_pois(i, lam_h) for i in range(max_goals + 1)]
    pa = [_pois(j, lam_a) for j in range(max_goals + 1)]
    mat = [[0.0] * (max_goals + 1) for _ in range(max_goals + 1)]
    total = 0.0
    for i in range(max_goals + 1):
        for j in range(max_goals + 1):
            p = ph[i] * pa[j]
            if i <= 1 and j <= 1 and rho != 0.0:
                p *= dixon_coles_tau(i, j, lam_h, lam_a, rho)
            mat[i][j] = p
            total += p
    total = max(total, 1e-12)
    for i in range(max_goals + 1):
        for j in range(max_goals + 1):
            mat[i][j] /= total
    return mat


def price_quarter_line_from_matrix(
    mat: List[List[float]],
    market: str,
    line: float,
) -> Dict[str, float]:
    """Compute exact 5-way probabilities and fair no-vig HK odds for 'ah_home' or 'total_over'."""
    q = _validate_quarter_line(line)
    counts = {"W": 0.0, "HW": 0.0, "P": 0.0, "HL": 0.0, "L": 0.0}
    n = len(mat)
    for i in range(n):
        for j in range(n):
            p = mat[i][j]
            if market == "ah_home":
                # Home side wins when (i - j) + q > 0  <=>  (i - j) > -q
                code, _ = settle_quarter_line(float(i - j), -q)
            elif market == "total_over":
                code, _ = settle_quarter_line(float(i + j), q)
            else:
                raise ValueError(f"Unsupported market: {market}")
            counts[code] += p

    eff_win = counts["W"] + 0.5 * counts["HW"]
    eff_loss = counts["L"] + 0.5 * counts["HL"]
    p_non_push_win = eff_win / max(eff_win + eff_loss, 1e-12)
    fair_hk_odds = eff_loss / max(eff_win, 1e-12)

    return {
        "p_W": round(counts["W"], 6),
        "p_HW": round(counts["HW"], 6),
        "p_P": round(counts["P"], 6),
        "p_HL": round(counts["HL"], 6),
        "p_L": round(counts["L"], 6),
        "p_effective_win": round(min(max(p_non_push_win, 1e-6), 1.0 - 1e-6), 6),
        "fair_hk_odds": round(fair_hk_odds, 4),
    }


def run_ah_and_quarter_line_900_benchmark(
    season_paths: Sequence[Path] = DEFAULT_SEASONS,
    warmup_matches: int = 80,
    k_total: float = 10.0,
    k_margin: float = 4.0,
    rho_dc: float = -0.08,
) -> Dict[str, Any]:
    raw_rows: List[Tuple[float, float, int, int]] = []
    dec_rows: List[Tuple[float, float, int, int]] = []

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

            raw_rows.append((lh_raw, la_raw, hg, ag))
            dec_rows.append((lh_dec, la_dec, hg, ag))

    lines_to_eval = [
        ("ah_home_0.0_dnb", "ah_home", 0.0),
        ("ah_home_-0.5", "ah_home", -0.5),
        ("total_over_2.25", "total_over", 2.25),
        ("total_over_2.5", "total_over", 2.5),
        ("total_over_2.75", "total_over", 2.75),
    ]

    results: Dict[str, Any] = {}
    for label, market, line in lines_to_eval:
        base_probs: List[float] = []
        m01_probs: List[float] = []
        targets: List[float] = []
        bin_outcomes: List[int] = []
        bin_base_probs: List[float] = []
        bin_m01_probs: List[float] = []

        for (lh_r, la_r, hg, ag), (lh_d, la_d, _, _) in zip(raw_rows, dec_rows):
            val = float(hg - ag) if market == "ah_home" else float(hg + ag)
            eff_line = -line if market == "ah_home" else line
            code, score = settle_quarter_line(val, eff_line)
            if code == "P":
                continue

            p_base = price_quarter_line_from_matrix(scoreline_matrix(lh_r, la_r, rho=0.0), market, line)["p_effective_win"]
            p_m01 = price_quarter_line_from_matrix(scoreline_matrix(lh_d, la_d, rho=rho_dc), market, line)["p_effective_win"]

            # Fractional target in [0, 1]: W=1.0, HW=0.75, HL=0.25, L=0.0
            y_frac = 0.5 * (score + 1.0)
            targets.append(y_frac)
            base_probs.append(p_base)
            m01_probs.append(p_m01)

            if code in ("W", "L"):
                bin_outcomes.append(1 if code == "W" else 0)
                bin_base_probs.append(p_base)
                bin_m01_probs.append(p_m01)

        # Generalized Brier MSE on fractional quarter-line outcomes
        brier_base = round(sum((p - y) ** 2 for p, y in zip(base_probs, targets)) / len(targets), 6)
        brier_m01 = round(sum((p - y) ** 2 for p, y in zip(m01_probs, targets)) / len(targets), 6)
        ll_base = log_loss(bin_base_probs, bin_outcomes)
        ll_m01 = log_loss(bin_m01_probs, bin_outcomes)

        results[label] = {
            "n_non_push": len(targets),
            "baseline_brier": brier_base,
            "m01_dc_brier": brier_m01,
            "brier_delta": round(brier_m01 - brier_base, 6),
            "baseline_binary_log_loss": ll_base,
            "m01_dc_binary_log_loss": ll_m01,
            "log_loss_delta": round(ll_m01 - ll_base, 6),
            "m01_beats_baseline_brier": brier_m01 < brier_base,
            "m01_beats_baseline_log_loss": ll_m01 < ll_base,
        }

    return {
        "schema": 1,
        "engine": "F1.5",
        "milestone": "M01",
        "scope": "REVIEW_ONLY_AH_QUARTER_LINE_900_BENCHMARK",
        "grade": "U",
        "weights_changed": False,
        "primary_count_added": 0,
        "total_holdout_matches": len(raw_rows),
        "rho_dc": rho_dc,
        "markets": results,
        "all_5_markets_beat_baseline_brier": all(v["m01_beats_baseline_brier"] for v in results.values()),
        "all_5_markets_beat_baseline_log_loss": all(v["m01_beats_baseline_log_loss"] for v in results.values()),
    }


if __name__ == "__main__":
    out = run_ah_and_quarter_line_900_benchmark()
    out_path = Path("data/quality-review/2027-01-02-m01-ah-quarter-line-900.json")
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))
