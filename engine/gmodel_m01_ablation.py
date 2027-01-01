"""F1.5 Milestone M01 — Multi-Season Strictly As-Of G-Model Ablation (LR-01 / LR-08 / LR-09).

Compares 3 strictly prior-date (zero leakage) G-Model candidates across archived EPL seasons
(2023-24, 2024-25, 2025-26, season-isolated):
1. baseline_unshrunk_venue: raw venue averages
2. m01_uniform_eb_k10: uniform Empirical Bayes shrinkage (k=10)
3. m01_decoupled_att_def: decoupled shrinkage (k_total=10 for total intensity, lighter k_margin=4
   with multiplicative attack*defense ratio to avoid strong-favorite compression from LR-08)

Status: REVIEW_ONLY ablation; Grade U remains active, weights_changed = false.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from engine.f10_chronological_eval import (
    brier_score,
    expected_calibration_error,
    log_loss,
)
from engine.f15_diagnostics_v2 import empirical_bayes_shrink
from engine.gmodel_m01_benchmark import poisson_over_2_5


def _extract_ft(match: Dict[str, Any]) -> Optional[Tuple[int, int]]:
    sc = match.get("score")
    if isinstance(sc, dict):
        ft = sc.get("ft")
        if isinstance(ft, list) and len(ft) == 2 and all(isinstance(x, int) for x in ft):
            return ft[0], ft[1]
    elif isinstance(sc, list) and len(sc) == 2 and all(isinstance(x, int) for x in sc):
        return sc[0], sc[1]
    return None


def _eval_season(
    archive_path: Path,
    warmup_matches: int = 80,
    k_total: float = 10.0,
    k_margin: float = 4.0,
) -> Dict[str, Any]:
    raw = json.loads(archive_path.read_text(encoding="utf-8"))
    matches = []
    for m in raw.get("matches", []):
        ft = _extract_ft(m)
        if ft is not None:
            matches.append({**m, "_ft": ft})
    matches.sort(key=lambda m: (str(m.get("date", "")), str(m.get("time", "")), str(m.get("team1", ""))))

    models = ("baseline_unshrunk_venue", "m01_uniform_eb_k10", "m01_decoupled_att_def")
    probs: Dict[str, List[float]] = {k: [] for k in models}
    tot_err: Dict[str, List[float]] = {k: [] for k in models}
    mgn_err: Dict[str, List[float]] = {k: [] for k in models}
    outcomes_o25: List[int] = []

    for idx in range(warmup_matches, len(matches)):
        m = matches[idx]
        m_date = str(m["date"])
        home = str(m["team1"])
        away = str(m["team2"])
        hg, ag = m["_ft"]

        prior = [p for p in matches[:idx] if str(p["date"]) < m_date]
        if len(prior) < 30:
            continue

        lg_h = max(sum(p["_ft"][0] for p in prior) / len(prior), 0.1)
        lg_a = max(sum(p["_ft"][1] for p in prior) / len(prior), 0.1)

        h_games = [p for p in prior if p["team1"] == home]
        a_games = [p for p in prior if p["team2"] == away]
        if not h_games or not a_games:
            continue

        nh, na = len(h_games), len(a_games)
        h_gf = sum(p["_ft"][0] for p in h_games) / nh
        h_ga = sum(p["_ft"][1] for p in h_games) / nh
        a_gf = sum(p["_ft"][1] for p in a_games) / na
        a_ga = sum(p["_ft"][0] for p in a_games) / na

        # 1) Unshrunk venue
        lh_raw = 0.5 * (h_gf + a_ga)
        la_raw = 0.5 * (a_gf + h_ga)

        # 2) Uniform EB k=10
        lh_u = 0.5 * (
            empirical_bayes_shrink(h_gf, nh, lg_h, k_total)
            + empirical_bayes_shrink(a_ga, na, lg_h, k_total)
        )
        la_u = 0.5 * (
            empirical_bayes_shrink(a_gf, na, lg_a, k_total)
            + empirical_bayes_shrink(h_ga, nh, lg_a, k_total)
        )

        # 3) Decoupled Attack*Defense multiplicative (k_total for total, lighter k_margin for margin)
        h_att_m = empirical_bayes_shrink(h_gf, nh, lg_h, k_margin) / lg_h
        h_def_m = empirical_bayes_shrink(h_ga, nh, lg_a, k_margin) / lg_a
        a_att_m = empirical_bayes_shrink(a_gf, na, lg_a, k_margin) / lg_a
        a_def_m = empirical_bayes_shrink(a_ga, na, lg_h, k_margin) / lg_h

        lh_mul = lg_h * h_att_m * a_def_m
        la_mul = lg_a * a_att_m * h_def_m
        tot_target = lh_u + la_u
        mul_sum = max(lh_mul + la_mul, 1e-6)
        lh_dec = tot_target * (lh_mul / mul_sum)
        la_dec = tot_target * (la_mul / mul_sum)

        act_tot = hg + ag
        act_mgn = hg - ag
        outcomes_o25.append(1 if act_tot >= 3 else 0)

        for name, (lh, la) in (
            ("baseline_unshrunk_venue", (lh_raw, la_raw)),
            ("m01_uniform_eb_k10", (lh_u, la_u)),
            ("m01_decoupled_att_def", (lh_dec, la_dec)),
        ):
            probs[name].append(poisson_over_2_5(lh + la))
            tot_err[name].append(abs((lh + la) - act_tot))
            mgn_err[name].append(abs((lh - la) - act_mgn))

    n = len(outcomes_o25)
    if n == 0:
        return {"dataset": raw.get("name", str(archive_path)), "holdout_matches": 0, "metrics": {}}

    metrics = {}
    for name in models:
        metrics[name] = {
            "mae_total": round(sum(tot_err[name]) / n, 4),
            "mae_margin": round(sum(mgn_err[name]) / n, 4),
            "brier_o25": brier_score(probs[name], outcomes_o25),
            "log_loss_o25": log_loss(probs[name], outcomes_o25),
            "ece_o25": expected_calibration_error(probs[name], outcomes_o25, n_bins=5),
        }
    return {
        "dataset": raw.get("name", str(archive_path)),
        "holdout_matches": n,
        "metrics": metrics,
        "_raw": {"outcomes": outcomes_o25, "probs": probs, "tot_err": tot_err, "mgn_err": mgn_err},
    }


def run_multiseason_ablation(
    season_paths: Sequence[Path],
    warmup_matches: int = 80,
    k_total: float = 10.0,
    k_margin: float = 4.0,
) -> Dict[str, Any]:
    per_season = []
    models = ("baseline_unshrunk_venue", "m01_uniform_eb_k10", "m01_decoupled_att_def")
    all_out: List[int] = []
    all_probs: Dict[str, List[float]] = {k: [] for k in models}
    all_tot: Dict[str, List[float]] = {k: [] for k in models}
    all_mgn: Dict[str, List[float]] = {k: [] for k in models}

    for sp in season_paths:
        res = _eval_season(sp, warmup_matches=warmup_matches, k_total=k_total, k_margin=k_margin)
        raw_d = res.pop("_raw", None)
        per_season.append(res)
        if raw_d:
            all_out.extend(raw_d["outcomes"])
            for k in models:
                all_probs[k].extend(raw_d["probs"][k])
                all_tot[k].extend(raw_d["tot_err"][k])
                all_mgn[k].extend(raw_d["mgn_err"][k])

    n_total = len(all_out)
    pooled = {}
    for k in models:
        pooled[k] = {
            "mae_total": round(sum(all_tot[k]) / n_total, 4),
            "mae_margin": round(sum(all_mgn[k]) / n_total, 4),
            "brier_o25": brier_score(all_probs[k], all_out),
            "log_loss_o25": log_loss(all_probs[k], all_out),
            "ece_o25": expected_calibration_error(all_probs[k], all_out, n_bins=5),
        }

    return {
        "schema": 1,
        "engine": "F1.5",
        "milestone": "M01",
        "scope": "REVIEW_ONLY_MULTISEASON_ABLATION",
        "grade": "U",
        "weights_changed": False,
        "strict_prior_date_only": True,
        "season_isolated": True,
        "params": {"warmup_matches": warmup_matches, "k_total": k_total, "k_margin": k_margin},
        "total_holdout_matches": n_total,
        "per_season": per_season,
        "pooled_epl_metrics": pooled,
    }


if __name__ == "__main__":
    paths = [
        Path("data/backfill-review/football.json/2023-24/en.1.json"),
        Path("data/backfill-review/football.json/2024-25/en.1.json"),
        Path("data/backfill-review/football.json/2025-26/en.1.json"),
    ]
    out = run_multiseason_ablation(paths)
    out_path = Path("data/quality-review/2027-01-02-gmodel-m01-multiseason-ablation.json")
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))
