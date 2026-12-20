"""Chronological historical backtesting engine for the Prediction Accuracy Laboratory."""

from typing import Any, Optional

import numpy as np
import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    Match,
    PlayingXIEntry,
    PredictionRun,
    ProcessedPlayerMatchStat,
    RawDelivery,
    ScoringRuleset,
    Team,
)
from app.scoring.dream11_scorer import score_batting_innings, score_bowling_innings


def _score_actual_player(stat: ProcessedPlayerMatchStat, rules: dict[str, Any]) -> float:
    """Compute actual fantasy points from a ProcessedPlayerMatchStat using a versioned ruleset."""
    bat_pts = score_batting_innings(
        runs=stat.runs_scored,
        balls=stat.balls_faced,
        fours=stat.fours,
        sixes=stat.sixes,
        out=(stat.balls_faced > 0 and stat.runs_scored == 0),
        rules=rules,
    )
    bowl_pts = score_bowling_innings(
        wickets=stat.wickets_taken,
        lbw_bowled=0,
        rules=rules,
        balls_bowled=stat.balls_bowled,
        runs_conceded=stat.runs_conceded,
    )
    f_rules = rules.get("fielding", {})
    field_pts = (
        stat.catches * float(f_rules.get("catch", 8))
        + stat.stumpings * float(f_rules.get("stumping", 12))
        + stat.run_outs * float(f_rules.get("run_out_direct", 12))
    )
    if stat.catches >= 3:
        field_pts += float(f_rules.get("three_catch_bonus", 4))
    return round(bat_pts + bowl_pts + field_pts, 2)


def run_chronological_backtest(db: Session, match_id: Optional[int] = None) -> dict[str, Any]:
    """Compare stored PredictionRuns against actual completed match outcomes chronologically."""
    stmt = (
        select(PredictionRun, Match)
        .join(Match, PredictionRun.match_id == Match.id)
        .where(Match.status == "COMPLETED")
        .order_by(Match.match_date_utc.asc(), PredictionRun.id.desc())
    )
    if match_id is not None:
        stmt = stmt.where(Match.id == match_id)

    rows = list(db.execute(stmt).all())
    if not rows:
        return {
            "evaluated_matches": 0,
            "mae": None,
            "rmse": None,
            "p10_p90_coverage_pct": None,
            "spearman_rank_corr": None,
            "captain_hit_rate_pct": None,
            "xi_overlap_pct": None,
            "match_results": [],
            "player_comparisons": [],
        }

    # Keep latest run per match in chronological order
    seen_match_ids: set[int] = set()
    all_errors: list[float] = []
    all_in_interval: list[bool] = []
    captain_hits = 0
    xi_overlaps: list[float] = []
    match_results: list[dict[str, Any]] = []
    player_comparisons: list[dict[str, Any]] = []
    all_pred_ranks: list[float] = []
    all_actual_ranks: list[float] = []

    for run, match in rows:
        if match.id in seen_match_ids or not run.summary_json:
            continue
        seen_match_ids.add(match.id)

        ruleset = db.get(ScoringRuleset, run.ruleset_id)
        rules = ruleset.rules_json if ruleset else {}
        actual_stats = {
            s.player_id: s
            for s in db.scalars(
                select(ProcessedPlayerMatchStat).where(ProcessedPlayerMatchStat.match_id == match.id)
            )
        }
        if not actual_stats:
            continue

        projections = run.summary_json.get("player_projections", [])
        matched_pairs: list[tuple[dict[str, Any], float]] = []
        for proj in projections:
            pid = proj["player_id"]
            if pid in actual_stats:
                actual_pts = _score_actual_player(actual_stats[pid], rules)
                matched_pairs.append((proj, actual_pts))
                err = abs(float(proj["expected_points"]) - actual_pts)
                all_errors.append(err)
                in_ci = float(proj["p10_points"]) <= actual_pts <= float(proj["p90_points"])
                all_in_interval.append(in_ci)
                all_pred_ranks.append(float(proj["expected_points"]))
                all_actual_ranks.append(actual_pts)
                player_comparisons.append(
                    {
                        "match_id": match.id,
                        "external_match_id": match.external_match_id,
                        "player_name": proj["player_name"],
                        "predicted_points": proj["expected_points"],
                        "p10_points": proj["p10_points"],
                        "p90_points": proj["p90_points"],
                        "actual_points": actual_pts,
                        "abs_error": round(err, 2),
                        "within_p10_p90": in_ci,
                    }
                )

        if not matched_pairs:
            continue

        pred_cap = max(matched_pairs, key=lambda x: x[0]["expected_points"])[0]["player_name"]
        actual_best = max(matched_pairs, key=lambda x: x[1])[0]["player_name"]
        cap_hit = pred_cap == actual_best
        if cap_hit:
            captain_hits += 1

        # XI overlap if both PREDICTED and CONFIRMED exist
        xi_entries = list(db.scalars(select(PlayingXIEntry).where(PlayingXIEntry.match_id == match.id)))
        pred_xi = {e.player_id for e in xi_entries if e.xi_status == "PREDICTED"}
        conf_xi = {e.player_id for e in xi_entries if e.xi_status == "CONFIRMED"}
        xi_acc = None
        if pred_xi and conf_xi:
            xi_acc = round((len(pred_xi & conf_xi) / len(conf_xi)) * 100, 1)
            xi_overlaps.append(xi_acc)

        actual_inn1 = db.scalar(
            select(func.sum(RawDelivery.runs_off_bat + RawDelivery.extras)).where(
                RawDelivery.match_id == match.id, RawDelivery.innings == 1
            )
        )
        home_team = db.get(Team, match.home_team_id)
        away_team = db.get(Team, match.away_team_id)
        match_mae = round(
            sum(abs(float(p["expected_points"]) - a) for p, a in matched_pairs) / len(matched_pairs), 2
        )

        match_results.append(
            {
                "match_id": match.id,
                "external_match_id": match.external_match_id,
                "match_date_utc": match.match_date_utc.isoformat(),
                "fixture": f"{home_team.name if home_team else 'Home'} vs {away_team.name if away_team else 'Away'}",
                "predicted_inn1_p50": run.summary_json.get("innings_1_summary", {}).get("p50"),
                "actual_inn1_runs": int(actual_inn1) if actual_inn1 is not None else None,
                "predicted_top_captain": pred_cap,
                "actual_best_player": actual_best,
                "captain_hit": cap_hit,
                "xi_overlap_pct": xi_acc,
                "match_mae": match_mae,
            }
        )

    spearman = None
    if len(all_pred_ranks) >= 3:
        s = pd.Series(all_pred_ranks).rank().corr(pd.Series(all_actual_ranks).rank(), method="pearson")
        spearman = round(float(s), 3) if pd.notna(s) else None

    eval_count = len(match_results)
    mae = round(float(np.mean(all_errors)), 2) if all_errors else None
    rmse = round(float(np.sqrt(np.mean(np.square(all_errors)))), 2) if all_errors else None
    coverage = round((sum(all_in_interval) / len(all_in_interval)) * 100, 1) if all_in_interval else None
    cap_rate = round((captain_hits / eval_count) * 100, 1) if eval_count > 0 else None
    xi_avg = round(sum(xi_overlaps) / len(xi_overlaps), 1) if xi_overlaps else None

    return {
        "evaluated_matches": eval_count,
        "mae": mae,
        "rmse": rmse,
        "p10_p90_coverage_pct": coverage,
        "spearman_rank_corr": spearman,
        "captain_hit_rate_pct": cap_rate,
        "xi_overlap_pct": xi_avg,
        "match_results": match_results,
        "player_comparisons": player_comparisons,
    }
