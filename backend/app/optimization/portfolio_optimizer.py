"""Google OR-Tools CP-SAT multi-team portfolio optimization engine."""

from typing import Any

from ortools.sat.python import cp_model

from app.optimization.captain_engine import rank_captain_candidates

VALID_STRATEGIES = {
    "BALANCED",
    "ALTERNATIVE_BALANCED",
    "HIGH_RISK_DIFFERENTIAL",
    "SCENARIO_BASED",
    "ALL_FOUR_MIX",
}


def generate_team_portfolio(
    projections: list[dict[str, Any]],
    rules_json: dict[str, Any],
    num_teams: int = 10,
    strategy: str = "BALANCED",
) -> dict[str, Any]:
    """Generate unique, constraint-compliant fantasy teams using OR-Tools CP-SAT."""
    strat = strategy.upper()
    if strat not in VALID_STRATEGIES:
        raise ValueError(f"Unsupported strategy '{strategy}'. Choose from {sorted(VALID_STRATEGIES)}.")

    n_players = len(projections)
    elig = rules_json.get("eligibility", {})
    target_team_size = int(elig.get("team_size", 11))
    if n_players < target_team_size:
        raise ValueError(
            f"Player pool has {n_players} players, fewer than required team_size={target_team_size}."
        )

    max_per_side = int(elig.get("max_from_one_team", 7))
    mults = rules_json.get("multipliers", {})
    cap_mult = float(mults.get("captain", 2.0))
    vc_mult = float(mults.get("vice_captain", 1.5))

    cvc_info = rank_captain_candidates(projections, captain_mult=cap_mult, vc_mult=vc_mult)
    cap_combos = cvc_info["combinations"]

    # Scale float scores to integers (x100) for CP-SAT
    teams_out: list[dict[str, Any]] = []
    seen_sets: list[list[int]] = []
    exposure_counts: dict[int, int] = {p["player_id"]: 0 for p in projections}
    cap_counts: dict[int, int] = {}
    vc_counts: dict[int, int] = {}

    home_indices = [i for i, p in enumerate(projections) if p["team_side"] == "HOME"]
    away_indices = [i for i, p in enumerate(projections) if p["team_side"] == "AWAY"]
    role_indices = {
        role: [i for i, p in enumerate(projections) if p.get("role") == role]
        for role in ("WK", "BAT", "AR", "BOWL")
    }
    min_roles = {
        "WK": min(int(elig.get("min_wk", 1)), len(role_indices["WK"])),
        "BAT": min(int(elig.get("min_bat", 3)), len(role_indices["BAT"])),
        "AR": min(int(elig.get("min_ar", 1)), len(role_indices["AR"])),
        "BOWL": min(int(elig.get("min_bowl", 3)), len(role_indices["BOWL"])),
    }

    for t_idx in range(num_teams):
        model = cp_model.CpModel()
        x = [model.NewBoolVar(f"p_{i}") for i in range(n_players)]

        # Team size constraint
        model.Add(sum(x) == target_team_size)

        # Role composition constraints (only if total min <= target_team_size)
        if sum(min_roles.values()) <= target_team_size:
            for role, req_min in min_roles.items():
                if req_min > 0 and role_indices[role]:
                    model.Add(sum(x[i] for i in role_indices[role]) >= req_min)

        # Max from one side constraint (only if both sides have players)
        if home_indices and away_indices:
            model.Add(sum(x[i] for i in home_indices) <= max_per_side)
            model.Add(sum(x[i] for i in away_indices) <= max_per_side)

        # Uniqueness nogood cuts: forbid exact duplicate of any previously generated team
        for prev_indices in seen_sets:
            model.Add(sum(x[i] for i in prev_indices) <= target_team_size - 1)

        # Build strategy-specific objective with gentle exposure balancing
        team_strat = (
            ("BALANCED", "ALTERNATIVE_BALANCED", "HIGH_RISK_DIFFERENTIAL", "SCENARIO_BASED")[t_idx % 4]
            if strat == "ALL_FOUR_MIX"
            else strat
        )
        obj_terms = []
        scenario_bias = "BALANCED"
        if team_strat == "SCENARIO_BASED":
            scenario_bias = ("HOME_BIAS", "AWAY_BIAS", "CEILING_BIAS")[t_idx % 3]

        for i, p in enumerate(projections):
            exp_pts = float(p["expected_points"])
            p90_pts = float(p["p90_points"])
            high_p = float(p["high_score_probability"])
            pid = p["player_id"]

            if team_strat == "BALANCED":
                base_val = exp_pts * 0.80 + p90_pts * 0.20
            elif team_strat == "ALTERNATIVE_BALANCED":
                base_val = exp_pts * 0.65 + p90_pts * 0.35
            elif team_strat == "HIGH_RISK_DIFFERENTIAL":
                base_val = exp_pts * 0.30 + p90_pts * 0.50 + high_p * 40.0
            else:  # SCENARIO_BASED
                base_val = exp_pts * 0.55 + p90_pts * 0.45
                if scenario_bias == "HOME_BIAS" and p["team_side"] == "HOME":
                    base_val *= 1.15
                elif scenario_bias == "AWAY_BIAS" and p["team_side"] == "AWAY":
                    base_val *= 1.15

            # Soft exposure penalty so portfolio diversifies naturally without forcing weak picks
            prior_exp_ratio = exposure_counts[pid] / max(t_idx, 1)
            penalty = prior_exp_ratio * (6.0 if team_strat == "HIGH_RISK_DIFFERENTIAL" else 3.0)
            score_int = int(round((base_val - penalty) * 100))
            obj_terms.append(score_int * x[i])

        model.Maximize(sum(obj_terms))

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 2.0
        status = solver.Solve(model)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            break

        chosen_indices = [i for i in range(n_players) if solver.Value(x[i]) == 1]
        seen_sets.append(chosen_indices)
        chosen_players = [projections[i] for i in chosen_indices]

        for p in chosen_players:
            exposure_counts[p["player_id"]] += 1

        # Select C and VC from chosen_players, rotating across BAT / AR / BOWL / WK scripts
        if team_strat == "HIGH_RISK_DIFFERENTIAL":
            ranked_cvc = sorted(
                chosen_players,
                key=lambda p: (
                    p["p90_points"] * 0.65
                    + max(p["p90_points"] - p["expected_points"], 0.0) * 0.35
                ),
                reverse=True,
            )
        else:
            ranked_cvc = sorted(
                chosen_players,
                key=lambda p: (p["expected_points"] * 0.6 + p["p90_points"] * 0.4),
                reverse=True,
            )

        max_cap_per_player = max(1, (num_teams + 4) // 5)  # max 20% Captain exposure (2 in 10 teams)
        role_cycle = ("BAT", "AR", "BOWL", "WK", "BAT", "AR", "BOWL", "BAT", "WK", "AR")
        if num_teams >= 4 and (strat == "ALL_FOUR_MIX" or team_strat in ("SCENARIO_BASED", "HIGH_RISK_DIFFERENTIAL")):
            target_role = role_cycle[t_idx % len(role_cycle)]
            role_pool = [p for p in ranked_cvc if p.get("role") == target_role] or ranked_cvc
            fresh_pool = [p for p in role_pool if cap_counts.get(p["player_id"], 0) < max_cap_per_player]
            captain = (fresh_pool or sorted(role_pool, key=lambda p: cap_counts.get(p["player_id"], 0)))[0]
        else:
            fresh_pool = [p for p in ranked_cvc if cap_counts.get(p["player_id"], 0) < max_cap_per_player]
            captain = (fresh_pool or ranked_cvc)[0]

        vc_pool = [p for p in ranked_cvc if p["player_id"] != captain["player_id"]]
        # Prefer complementary role & lower prior VC count for balanced slate coverage
        vc_ranked = sorted(
            vc_pool,
            key=lambda p: (
                vc_counts.get(p["player_id"], 0),
                0 if p.get("role") != captain.get("role") else 1,
                -p["p90_points"],
            ),
        )
        vice_captain = vc_ranked[0]

        cap_counts[captain["player_id"]] = cap_counts.get(captain["player_id"], 0) + 1
        vc_counts[vice_captain["player_id"]] = vc_counts.get(vice_captain["player_id"], 0) + 1

        base_exp = sum(p["expected_points"] for p in chosen_players)
        base_p90 = sum(p["p90_points"] for p in chosen_players)
        proj_score = (
            base_exp
            + captain["expected_points"] * (cap_mult - 1.0)
            + vice_captain["expected_points"] * (vc_mult - 1.0)
        )
        ceil_score = (
            base_p90
            + captain["p90_points"] * (cap_mult - 1.0)
            + vice_captain["p90_points"] * (vc_mult - 1.0)
        )

        home_cnt = sum(1 for p in chosen_players if p["team_side"] == "HOME")
        away_cnt = len(chosen_players) - home_cnt
        explanation = (
            f"{team_strat} team ({home_cnt} HOME / {away_cnt} AWAY"
            f"{f', {scenario_bias}' if team_strat == 'SCENARIO_BASED' else ''}). "
            f"Captain {captain['player_name']} ({cap_mult}x) + VC {vice_captain['player_name']} ({vc_mult}x) "
            f"target {round(proj_score, 1)} expected pts (P90 ceiling {round(ceil_score, 1)})."
        )

        teams_out.append(
            {
                "team_number": t_idx + 1,
                "strategy": team_strat,
                "scenario_tag": scenario_bias,
                "captain_id": captain["player_id"],
                "captain_name": captain["player_name"],
                "vice_captain_id": vice_captain["player_id"],
                "vice_captain_name": vice_captain["player_name"],
                "projected_score": round(proj_score, 2),
                "ceiling_score": round(ceil_score, 2),
                "home_count": home_cnt,
                "away_count": away_cnt,
                "explanation": explanation,
                "players": [
                    {
                        "player_id": p["player_id"],
                        "player_name": p["player_name"],
                        "team_side": p["team_side"],
                        "role": p["role"],
                        "expected_points": p["expected_points"],
                        "p90_points": p["p90_points"],
                        "is_captain": p["player_id"] == captain["player_id"],
                        "is_vice_captain": p["player_id"] == vice_captain["player_id"],
                    }
                    for p in chosen_players
                ],
            }
        )

    total_gen = len(teams_out)
    exposure_summary = [
        {
            "player_id": p["player_id"],
            "player_name": p["player_name"],
            "team_side": p["team_side"],
            "teams_selected": exposure_counts[p["player_id"]],
            "exposure_pct": round((exposure_counts[p["player_id"]] / max(total_gen, 1)) * 100, 1),
            "captain_count": cap_counts.get(p["player_id"], 0),
            "vc_count": vc_counts.get(p["player_id"], 0),
        }
        for p in sorted(projections, key=lambda x: exposure_counts[x["player_id"]], reverse=True)
    ]

    return {
        "strategy": strat,
        "requested_teams": num_teams,
        "generated_teams": total_gen,
        "unique_captains": len(cap_counts),
        "unique_vice_captains": len(vc_counts),
        "avg_projected_score": round(
            sum(t["projected_score"] for t in teams_out) / max(total_gen, 1), 2
        ),
        "max_ceiling_score": round(max((t["ceiling_score"] for t in teams_out), default=0.0), 2),
        "captain_combinations": cap_combos,
        "player_exposure": exposure_summary,
        "teams": teams_out,
    }
