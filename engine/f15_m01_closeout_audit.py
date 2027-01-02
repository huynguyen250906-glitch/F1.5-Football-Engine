"""F1.5 Milestone M01 — Final Closeout & Governance Readiness Audit (REVIEW_ONLY).

Verifies cryptographic integrity of hash-pinned files (manifest.json SHA-256 & STATE.json
git blob SHA-1), confirms F1.5 invariants (Grade U, weights_changed=false, primary_count=0,
no_paid_odds_api=true), and consolidates all 11 M01 modules and 7 M01 benchmark/audit
artifacts (G -> C -> Y, 5-batch 27-match replay, Dixon-Coles 900, AH/Quarter-Line 900)
into a single machine-verifiable closeout report.

Status: REVIEW_ONLY; never mutates STATE.json, MASTER.md, OPERATING_PROTOCOL.md, or main.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List


REQUIRED_M01_MODULES = [
    "engine/f00_market_guard.py",
    "engine/f02_xi_and_settlement_gate.py",
    "engine/f15_diagnostics_v2.py",
    "engine/f10_chronological_eval.py",
    "engine/f15_m01_pipeline.py",
    "engine/gmodel_m01_benchmark.py",
    "engine/gmodel_m01_ablation.py",
    "engine/cy_m01_benchmark.py",
    "engine/f15_m01_multibatch_replay.py",
    "engine/gmodel_m01_dixon_coles.py",
    "engine/f15_m01_ah_pricing.py",
]

REQUIRED_M01_ARTIFACTS = [
    "config/f15-milestone-policy.json",
    "data/quality-review/2027-01-02-gmodel-m01-chronological-benchmark.json",
    "data/quality-review/2027-01-02-gmodel-m01-multiseason-ablation.json",
    "data/quality-review/2027-01-02-cy-m01-benchmark.json",
    "data/quality-review/2027-01-02-m01-5batch-longitudinal-replay.json",
    "data/quality-review/2027-01-02-gmodel-m01-dixon-coles-900.json",
    "data/quality-review/2027-01-02-m01-ah-quarter-line-900.json",
]


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_blob_sha1(path: Path) -> str:
    data = path.read_bytes()
    header = f"blob {len(data)}\0".encode("utf-8")
    return hashlib.sha1(header + data).hexdigest()


def verify_manifest_hashes(repo_root: Path) -> Dict[str, Any]:
    manifest = json.loads((repo_root / "manifest.json").read_text(encoding="utf-8"))
    results: List[Dict[str, Any]] = []
    all_match = True
    for entry in manifest.get("files", []):
        p = repo_root / entry["name"]
        actual = _sha256_file(p) if p.exists() else None
        ok = actual == entry["sha256"]
        if not ok:
            all_match = False
        results.append(
            {
                "name": entry["name"],
                "expected_sha256": entry["sha256"],
                "actual_sha256": actual,
                "matched": ok,
            }
        )
    return {
        "total_pinned": len(results),
        "matched_count": sum(1 for r in results if r["matched"]),
        "all_matched": all_match,
        "files": results,
    }


def verify_state_references(repo_root: Path) -> Dict[str, Any]:
    state = json.loads((repo_root / "STATE.json").read_text(encoding="utf-8"))
    results: List[Dict[str, Any]] = []
    all_match = True
    for ref in state.get("references", []):
        p = repo_root / ref["path"]
        actual = _git_blob_sha1(p) if p.exists() else None
        ok = actual == ref["blob_sha"]
        if not ok:
            all_match = False
        results.append(
            {
                "path": ref["path"],
                "expected_blob_sha": ref["blob_sha"],
                "actual_blob_sha": actual,
                "matched": ok,
            }
        )
    invariants = {
        "grade_is_U": state.get("grade") == "U",
        "weights_changed_false": state.get("model", {}).get("weights_changed") is False,
        "no_paid_odds_api_true": state.get("rules", {}).get("no_paid_odds_api") is True,
    }
    return {
        "total_references": len(results),
        "matched_count": sum(1 for r in results if r["matched"]),
        "all_matched": all_match,
        "invariants": invariants,
        "all_invariants_valid": all(invariants.values()),
    }


def run_m01_closeout_audit(repo_root: Path) -> Dict[str, Any]:
    manifest_check = verify_manifest_hashes(repo_root)
    state_check = verify_state_references(repo_root)

    modules_present = {m: (repo_root / m).exists() for m in REQUIRED_M01_MODULES}
    artifacts_present = {a: (repo_root / a).exists() for a in REQUIRED_M01_ARTIFACTS}

    policy = json.loads((repo_root / "config/f15-milestone-policy.json").read_text(encoding="utf-8"))
    g_bench = json.loads(
        (repo_root / "data/quality-review/2027-01-02-gmodel-m01-chronological-benchmark.json").read_text(
            encoding="utf-8"
        )
    )
    g_ablation = json.loads(
        (repo_root / "data/quality-review/2027-01-02-gmodel-m01-multiseason-ablation.json").read_text(
            encoding="utf-8"
        )
    )
    cy_bench = json.loads(
        (repo_root / "data/quality-review/2027-01-02-cy-m01-benchmark.json").read_text(encoding="utf-8")
    )
    mb_replay = json.loads(
        (repo_root / "data/quality-review/2027-01-02-m01-5batch-longitudinal-replay.json").read_text(
            encoding="utf-8"
        )
    )
    dc_900 = json.loads(
        (repo_root / "data/quality-review/2027-01-02-gmodel-m01-dixon-coles-900.json").read_text(
            encoding="utf-8"
        )
    )
    ah_900 = json.loads(
        (repo_root / "data/quality-review/2027-01-02-m01-ah-quarter-line-900.json").read_text(encoding="utf-8")
    )

    artifact_invariants = {
        "policy_grade_U": policy.get("active_grade") == "U",
        "policy_weights_changed_false": policy.get("invariants_preserved", {}).get("weights_changed") is False,
        "policy_primary_count_zero": policy.get("invariants_preserved", {}).get("primary_count_added") == 0,
        "g_bench_grade_U": g_bench.get("grade") == "U" and g_bench.get("weights_changed") is False,
        "g_ablation_grade_U": g_ablation.get("grade") == "U" and g_ablation.get("weights_changed") is False,
        "cy_bench_grade_U": cy_bench.get("grade") == "U" and cy_bench.get("weights_changed") is False,
        "multibatch_replay_grade_U": mb_replay.get("grade") == "U" and mb_replay.get("weights_changed") is False,
        "dixon_coles_900_grade_U": dc_900.get("grade") == "U" and dc_900.get("weights_changed") is False,
        "ah_quarter_line_900_grade_U": ah_900.get("grade") == "U" and ah_900.get("weights_changed") is False,
    }

    all_gates_passed = (
        manifest_check["all_matched"]
        and state_check["all_matched"]
        and state_check["all_invariants_valid"]
        and all(modules_present.values())
        and all(artifacts_present.values())
        and all(artifact_invariants.values())
    )

    pooled = g_ablation.get("pooled_epl_metrics", {})
    c_metrics = cy_bench.get("c_model_corners", {})
    y_metrics = cy_bench.get("y_model_yellow_cards", {})

    return {
        "schema": 1,
        "engine": "F1.5",
        "milestone": "M01",
        "scope": "REVIEW_ONLY_M01_FINAL_CLOSEOUT_AUDIT",
        "grade": "U",
        "weights_changed": False,
        "primary_count_added": 0,
        "auto_merge_forbidden": True,
        "requires_explicit_owner_merge": True,
        "manifest_integrity": {
            "total_pinned": manifest_check["total_pinned"],
            "matched_count": manifest_check["matched_count"],
            "all_matched": manifest_check["all_matched"],
        },
        "state_integrity": {
            "total_references": state_check["total_references"],
            "matched_count": state_check["matched_count"],
            "all_matched": state_check["all_matched"],
            "all_invariants_valid": state_check["all_invariants_valid"],
        },
        "modules_verified": {
            "count": sum(1 for v in modules_present.values() if v),
            "total": len(modules_present),
            "all_present": all(modules_present.values()),
        },
        "artifacts_verified": {
            "count": sum(1 for v in artifacts_present.values() if v),
            "total": len(artifacts_present),
            "all_present": all(artifacts_present.values()),
        },
        "artifact_invariants": artifact_invariants,
        "g_c_y_summary": {
            "g_model_multiseason_holdout_n": g_ablation.get("total_holdout_matches"),
            "g_model_baseline_ece": pooled.get("baseline_unshrunk_venue", {}).get("ece_o25"),
            "g_model_m01_decoupled_ece": pooled.get("m01_decoupled_att_def", {}).get("ece_o25"),
            "g_model_m01_decoupled_brier": pooled.get("m01_decoupled_att_def", {}).get("brier_o25"),
            "dixon_coles_best_rho": dc_900.get("best_rho_by_1x2_log_loss"),
            "dixon_coles_beats_baseline_1x2": dc_900.get("m01_beats_baseline_1x2_log_loss"),
            "ah_quarter_line_all_5_beat_baseline": ah_900.get("all_5_markets_beat_baseline_log_loss"),
            "five_batch_replay_fixtures": mb_replay.get("total_fixtures"),
            "five_batch_c_nb2_beats_poisson": mb_replay.get("pooled_c_model_corners", {}).get(
                "nb2_beats_poisson_log_loss"
            ),
            "five_batch_y_nb2_beats_poisson": mb_replay.get("pooled_y_model_yellow_cards", {}).get(
                "nb2_beats_poisson_log_loss"
            ),
            "c_model_n": c_metrics.get("n_fixtures"),
            "c_model_nb2_beats_poisson_log_loss": c_metrics.get("nb2_beats_poisson_log_loss"),
            "y_model_n": y_metrics.get("n_fixtures"),
            "y_model_pure_y_beats_all_cards_mae": y_metrics.get("pure_y_beats_all_cards_mae"),
        },
        "all_gates_passed": all_gates_passed,
        "ready_for_owner_merge_review": all_gates_passed,
    }


if __name__ == "__main__":
    root = Path(".")
    report = run_m01_closeout_audit(root)
    out_path = root / "data/quality-review/2027-01-02-m01-closeout-audit.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
