"""Captain & Vice-Captain scenario evaluation engine."""

from typing import Any


def rank_captain_candidates(
    projections: list[dict[str, Any]],
    captain_mult: float = 2.0,
    vc_mult: float = 1.5,
) -> dict[str, Any]:
    """Score players for C/VC suitability and generate scenario-based C/VC combinations."""
    if len(projections) < 2:
        return {"candidates": [], "combinations": []}

    candidates: list[dict[str, Any]] = []
    for p in projections:
        exp_pts = float(p["expected_points"])
        p90 = float(p["p90_points"])
        p10 = float(p["p10_points"])
        spread = max(p90 - p10, 0.0)
        high_prob = float(p["high_score_probability"])
        fail_prob = float(p["failure_probability"])

        # Grand League Captaincy Score blends expected value, ceiling (P90), and high-score prob
        gl_score = (exp_pts * 0.50) + (p90 * 0.35) + (high_prob * 35.0) - (fail_prob * 10.0)
        safe_score = (exp_pts * 0.70) + (float(p["consistency"]) * 0.20) - (fail_prob * 15.0)

        candidates.append(
            {
                "player_id": p["player_id"],
                "player_name": p["player_name"],
                "team_side": p["team_side"],
                "role": p["role"],
                "expected_points": exp_pts,
                "p90_points": p90,
                "spread": round(spread, 2),
                "high_score_probability": high_prob,
                "failure_probability": fail_prob,
                "captain_expected_pts": round(exp_pts * captain_mult, 2),
                "captain_p90_pts": round(p90 * captain_mult, 2),
                "vc_expected_pts": round(exp_pts * vc_mult, 2),
                "gl_captain_score": round(gl_score, 2),
                "safe_captain_score": round(safe_score, 2),
            }
        )

    by_safe = sorted(candidates, key=lambda c: c["safe_captain_score"], reverse=True)
    by_gl = sorted(candidates, key=lambda c: c["gl_captain_score"], reverse=True)
    home_cands = [c for c in by_gl if c["team_side"] == "HOME"] or by_gl
    away_cands = [c for c in by_gl if c["team_side"] == "AWAY"] or by_gl
    bowl_cands = [c for c in by_gl if c["role"] == "BOWL"] or by_gl
    ar_cands = [c for c in by_gl if c["role"] == "AR"] or by_gl

    def make_combo(scenario: str, cap: dict[str, Any], vc_pool: list[dict[str, Any]], rationale: str):
        vc = next((x for x in vc_pool if x["player_id"] != cap["player_id"]), by_gl[1])
        return {
            "scenario": scenario,
            "captain_id": cap["player_id"],
            "captain_name": cap["player_name"],
            "captain_side": cap["team_side"],
            "vice_captain_id": vc["player_id"],
            "vice_captain_name": vc["player_name"],
            "vice_captain_side": vc["team_side"],
            "combined_expected_bonus": round(
                (cap["expected_points"] * (captain_mult - 1.0))
                + (vc["expected_points"] * (vc_mult - 1.0)),
                2,
            ),
            "combined_p90_bonus": round(
                (cap["p90_points"] * (captain_mult - 1.0))
                + (vc["p90_points"] * (vc_mult - 1.0)),
                2,
            ),
            "rationale": rationale,
        }

    combinations = [
        make_combo(
            "BALANCED_CORE",
            by_safe[0],
            by_safe,
            "Highest expected points & consistency core pairing.",
        ),
        make_combo(
            "HIGH_UPSIDE_GL",
            by_gl[0],
            by_gl,
            "Maximum P90 ceiling & high-score probability for Grand League differentiation.",
        ),
        make_combo(
            "BOWLING_COLLAPSE",
            bowl_cands[0],
            bowl_cands if len(bowl_cands) > 1 else by_gl,
            "Targets 3-4+ wicket haul upside from strike/death bowlers.",
        ),
        make_combo(
            "ALL_ROUNDER_CEILING",
            ar_cands[0],
            by_gl,
            "Dual batting + bowling opportunity for highest floor-plus-ceiling Captaincy.",
        ),
        make_combo(
            "HOME_DOMINANCE",
            home_cands[0],
            home_cands if len(home_cands) > 1 else by_gl,
            "Assumes home side controls powerplay/death phases.",
        ),
        make_combo(
            "AWAY_CHASE_UPSIDE",
            away_cands[0],
            away_cands if len(away_cands) > 1 else by_gl,
            "Targets away-side ceiling in chasing or dew-assisted conditions.",
        ),
    ]

    return {"candidates": by_gl, "combinations": combinations}
