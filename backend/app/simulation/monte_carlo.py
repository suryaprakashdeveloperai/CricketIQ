"""Innings-level NumPy Monte Carlo cricket simulation & fantasy projection engine."""

from datetime import datetime, timezone
from typing import Any, Optional
import uuid

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    League,
    Match,
    PitchProfile,
    Player,
    PlayingXIEntry,
    PredictionRun,
    ProcessedPlayerMatchStat,
    ScoringRuleset,
    Team,
    WeatherObservation,
)
from app.ml.dataset_builder import (
    compute_rolling_features_from_history,
    compute_stat_fantasy_points,
)
from app.ml.ensemble_trainer import predict_player_ml
from app.scoring.dream11_scorer import score_batting_innings, score_bowling_innings


def _build_player_priors(
    db: Session,
    player_ids: list[int],
    match: Match,
    rules: dict[str, Any],
) -> dict[int, dict[str, Any]]:
    """Batch-load strictly pre-cutoff skill priors for all players in 3 SQL queries."""
    players = {
        p.id: p
        for p in db.scalars(select(Player).where(Player.id.in_(player_ids)))
    }
    pitch = (
        db.scalar(select(PitchProfile).where(PitchProfile.venue_id == match.venue_id))
        if match.venue_id
        else None
    )
    stat_rows = list(
        db.execute(
            select(ProcessedPlayerMatchStat, Match)
            .join(Match, ProcessedPlayerMatchStat.match_id == Match.id)
            .where(
                ProcessedPlayerMatchStat.player_id.in_(player_ids),
                Match.match_date_utc < match.match_date_utc,
            )
            .order_by(Match.match_date_utc.asc())
        ).all()
    )

    by_player: dict[int, list[tuple[ProcessedPlayerMatchStat, Match]]] = {}
    for st, m in stat_rows:
        by_player.setdefault(st.player_id, []).append((st, m))

    priors: dict[int, dict[str, Any]] = {}
    for pid in player_ids:
        p = players.get(pid)
        role = p.primary_role if p else "BAT"
        name = p.full_name if p else f"Player {pid}"
        rows = by_player.get(pid, [])
        n_matches = len(rows)

        total_runs = sum(s.runs_scored for s, _ in rows)
        total_bf = sum(s.balls_faced for s, _ in rows)
        total_bb = sum(s.balls_bowled for s, _ in rows)
        total_rc = sum(s.runs_conceded for s, _ in rows)
        sr = (total_runs / total_bf) * 100.0 if total_bf > 0 else 125.0
        econ = (total_rc / total_bb) * 6.0 if total_bb > 0 else 8.2
        exp_overs = round((total_bb / max(n_matches, 1)) / 6.0, 2) if n_matches > 0 else 0.0

        bat_skill = float(np.clip(sr / 128.0, 0.78, 1.32))
        bowl_skill = float(np.clip(8.2 / max(econ, 4.5), 0.78, 1.30))

        prior_hist = [
            {
                "pts": compute_stat_fantasy_points(st, rules, role),
                "runs_scored": st.runs_scored,
                "balls_faced": st.balls_faced,
                "balls_bowled": st.balls_bowled,
                "runs_conceded": st.runs_conceded,
                "wickets_taken": st.wickets_taken,
                "batting_position": st.batting_position,
                "venue_id": m.venue_id,
                "home_team_id": m.home_team_id,
                "away_team_id": m.away_team_id,
            }
            for st, m in rows
        ]
        feats = compute_rolling_features_from_history(
            prior_history=prior_hist,
            role=role,
            venue_avg_1st_inn=pitch.avg_first_innings_score if pitch else None,
            venue_dew_bias=pitch.dew_chasing_bias if pitch else None,
            target_venue_id=match.venue_id,
            target_opp_ids=(match.home_team_id, match.away_team_id),
        )
        ml_pred = predict_player_ml(feats)
        if ml_pred:
            ml_scale = float(np.clip(ml_pred["ml_expected_points"] / 40.0, 0.85, 1.25))
            if role in ("BAT", "WK"):
                bat_skill = float(np.clip((bat_skill * 0.65) + (ml_scale * 0.35), 0.78, 1.35))
            elif role == "BOWL":
                bowl_skill = float(np.clip((bowl_skill * 0.65) + (ml_scale * 0.35), 0.78, 1.35))
            else:
                bat_skill = float(np.clip((bat_skill * 0.75) + (ml_scale * 0.25), 0.78, 1.35))
                bowl_skill = float(np.clip((bowl_skill * 0.75) + (ml_scale * 0.25), 0.78, 1.35))

        data_quality = "HIGH" if n_matches >= 15 else "MEDIUM" if n_matches >= 5 else "LOW_SAMPLE" if n_matches >= 1 else "NO_DATA"
        confidence = "HIGH" if n_matches >= 15 else "MEDIUM" if n_matches >= 5 else "LOW"

        priors[pid] = {
            "name": name,
            "role": role,
            "bat_skill": bat_skill,
            "bowl_skill": bowl_skill,
            "expected_overs": exp_overs,
            "data_quality": data_quality,
            "confidence_level": confidence,
            "ml_pred": ml_pred,
        }
    return priors


def _simulate_single_innings(
    rng: np.random.Generator,
    bat_lineup: list[int],
    bowl_lineup: list[int],
    priors: dict[int, dict[str, Any]],
    innings_balls: int,
    balls_per_over: int,
    max_balls_per_bowler: int,
    powerplay_balls: int,
    dew_boost: float,
    target_to_chase: Optional[int],
    rules: dict[str, Any],
) -> tuple[int, int, int, dict[int, float]]:
    """Simulate one full innings delivery-by-delivery and return (runs, wickets, legal_balls, fantasy_pts)."""
    n_bat = len(bat_lineup)
    n_bowl = len(bowl_lineup)
    if n_bat == 0 or n_bowl == 0:
        return 0, 0, 0, {}

    bat_runs = [0] * n_bat
    bat_balls = [0] * n_bat
    bat_fours = [0] * n_bat
    bat_sixes = [0] * n_bat
    bat_out = [False] * n_bat

    bowl_balls = [0] * n_bowl
    bowl_runs = [0] * n_bowl
    bowl_wkts = [0] * n_bowl
    bowl_lbw_b = [0] * n_bowl
    field_catches = {pid: 0 for pid in bowl_lineup}

    striker = 0
    non_striker = 1 if n_bat > 1 else 0
    next_batter = 2

    total_runs = 0
    wickets = 0
    legal_balls = 0
    bowler_idx = 0
    balls_in_set = 0

    # Base outcome probabilities: [0, 1, 2, 3, 4, 6, WICKET, EXTRA]
    while legal_balls < innings_balls and wickets < min(10, n_bat - 1):
        if target_to_chase is not None and total_runs > target_to_chase:
            break

        # Rotate bowler at end of over/set respecting max_balls_per_bowler
        if balls_in_set >= balls_per_over:
            balls_in_set = 0
            for offset in range(1, n_bowl + 1):
                cand = (bowler_idx + offset) % n_bowl
                if bowl_balls[cand] < max_balls_per_bowler:
                    bowler_idx = cand
                    break

        if legal_balls < powerplay_balls:
            phase_run_mult, phase_wkt_mult = 1.08, 0.95
        elif legal_balls < int(innings_balls * 0.75):
            phase_run_mult, phase_wkt_mult = 0.96, 0.92
        else:
            phase_run_mult, phase_wkt_mult = 1.20, 1.35

        b_pid = bat_lineup[striker]
        bw_pid = bowl_lineup[bowler_idx]
        bat_factor = priors[b_pid]["bat_skill"] * dew_boost
        wkt_factor = priors[bw_pid]["bowl_skill"] * phase_wkt_mult

        is_odi = innings_balls >= 240
        if is_odi:
            w_prob = float(np.clip(0.031 * wkt_factor / max(bat_factor, 0.8), 0.014, 0.085))
            extra_prob = 0.038
            four_prob = float(np.clip(0.075 * bat_factor * phase_run_mult, 0.035, 0.16))
            six_prob = float(np.clip(0.018 * bat_factor * phase_run_mult, 0.005, 0.06))
            one_prob = 0.31
            two_prob = 0.075
            three_prob = 0.012
        else:
            w_prob = float(np.clip(0.056 * wkt_factor / max(bat_factor, 0.8), 0.022, 0.15))
            extra_prob = 0.045
            four_prob = float(np.clip(0.115 * bat_factor * phase_run_mult, 0.05, 0.24))
            six_prob = float(np.clip(0.055 * bat_factor * phase_run_mult, 0.02, 0.16))
            one_prob = 0.34
            two_prob = 0.08
            three_prob = 0.01
        dot_prob = max(0.05, 1.0 - (w_prob + extra_prob + four_prob + six_prob + one_prob + two_prob + three_prob))

        probs = np.array([dot_prob, one_prob, two_prob, three_prob, four_prob, six_prob, w_prob, extra_prob])
        probs /= probs.sum()
        outcome = int(rng.choice(8, p=probs))

        if outcome == 7:  # Wide/No-ball extra: +1 run, ball does not count as legal delivery
            total_runs += 1
            continue

        legal_balls += 1
        balls_in_set += 1
        bat_balls[striker] += 1
        bowl_balls[bowler_idx] += 1

        if outcome in (0, 1, 2, 3, 4, 5):
            runs_scored = (0, 1, 2, 3, 4, 6)[outcome]
            total_runs += runs_scored
            bat_runs[striker] += runs_scored
            bowl_runs[bowler_idx] += runs_scored
            if runs_scored == 4:
                bat_fours[striker] += 1
            elif runs_scored == 6:
                bat_sixes[striker] += 1
            if runs_scored % 2 == 1:
                striker, non_striker = non_striker, striker
        elif outcome == 6:  # Wicket
            wickets += 1
            bat_out[striker] = True
            dismissal_roll = rng.random()
            if dismissal_roll < 0.30:  # Bowled / LBW
                bowl_wkts[bowler_idx] += 1
                bowl_lbw_b[bowler_idx] += 1
            elif dismissal_roll < 0.92:  # Caught
                bowl_wkts[bowler_idx] += 1
                catcher = bowl_lineup[int(rng.integers(0, n_bowl))]
                field_catches[catcher] += 1
            # else run out (no bowler credit)
            if next_batter < n_bat:
                striker = next_batter
                next_batter += 1

        if balls_in_set == balls_per_over:
            striker, non_striker = non_striker, striker

    pts: dict[int, float] = {}
    for i, pid in enumerate(bat_lineup):
        is_bowl = priors[pid].get("role") == "BOWL"
        pts[pid] = pts.get(pid, 0.0) + score_batting_innings(
            bat_runs[i], bat_balls[i], bat_fours[i], bat_sixes[i], bat_out[i], rules, is_bowler=is_bowl
        )
    f_rules = rules.get("fielding", {})
    for i, pid in enumerate(bowl_lineup):
        pts[pid] = pts.get(pid, 0.0) + score_bowling_innings(
            bowl_wkts[i],
            bowl_lbw_b[i],
            rules,
            balls_bowled=bowl_balls[i],
            runs_conceded=bowl_runs[i],
        )
        catches = field_catches[pid]
        pts[pid] += catches * float(f_rules.get("catch", 8))
        if catches >= 3:
            pts[pid] += float(f_rules.get("three_catch_bonus", 4))

    return total_runs, wickets, legal_balls, pts


def run_match_simulation(
    db: Session,
    match_id: int,
    ruleset_id: Optional[int] = None,
    batches: int = 1000,
    xi_mode: str = "PREDICTED",
    seed: Optional[int] = None,
) -> dict[str, Any]:
    """Run innings-level Monte Carlo simulation and persist an immutable PredictionRun."""
    match = db.get(Match, match_id)
    if not match:
        raise ValueError("Match not found")

    league = db.get(League, match.league_id)
    if not league:
        raise ValueError("Match league not found")

    if ruleset_id:
        ruleset = db.get(ScoringRuleset, ruleset_id)
    else:
        ruleset = db.scalar(
            select(ScoringRuleset).where(
                ScoringRuleset.format_type == league.format_type,
                ScoringRuleset.is_default.is_(True),
            )
        ) or db.scalar(select(ScoringRuleset).order_by(ScoringRuleset.id.asc()).limit(1))
    if not ruleset:
        raise ValueError("No scoring ruleset available")

    # Resolve squads from PlayingXIEntry (or fallback to all players in match team history)
    xi_rows = list(
        db.scalars(
            select(PlayingXIEntry)
            .where(PlayingXIEntry.match_id == match_id, PlayingXIEntry.xi_status == xi_mode.upper())
            .order_by(PlayingXIEntry.expected_batting_order.asc())
        )
    )
    if not xi_rows:
        xi_rows = list(
            db.scalars(
                select(PlayingXIEntry)
                .where(PlayingXIEntry.match_id == match_id)
                .order_by(PlayingXIEntry.expected_batting_order.asc())
            )
        )

    team_a_ids = [r.player_id for r in xi_rows if r.team_id == match.home_team_id][:11]
    team_b_ids = [r.player_id for r in xi_rows if r.team_id == match.away_team_id][:11]

    if not team_a_ids or not team_b_ids:
        all_players = list(db.scalars(select(Player.id).order_by(Player.id.asc()).limit(22)))
        half = max(len(all_players) // 2, 1)
        team_a_ids = team_a_ids or all_players[:half]
        team_b_ids = team_b_ids or all_players[half:]

    if not team_a_ids or not team_b_ids:
        raise ValueError("Insufficient players to simulate match. Ingest match data and predict XI first.")

    all_pids = list(dict.fromkeys(team_a_ids + team_b_ids))
    priors = _build_player_priors(db, all_pids, match, ruleset.rules_json)
    home_team = db.get(Team, match.home_team_id)
    away_team = db.get(Team, match.away_team_id)
    home_team_name = home_team.name if home_team else "Home"
    away_team_name = away_team.name if away_team else "Away"

    # Select top 5 bowlers per side by expected_overs (or last 5 in lineup)
    bowlers_a = sorted(team_a_ids, key=lambda pid: priors[pid]["expected_overs"], reverse=True)[:5]
    bowlers_b = sorted(team_b_ids, key=lambda pid: priors[pid]["expected_overs"], reverse=True)[:5]

    # Dew boost for 2nd innings from WeatherObservation / PitchProfile
    dew_boost = 1.0
    if match.venue_id:
        weather = db.scalar(
            select(WeatherObservation)
            .where(WeatherObservation.venue_id == match.venue_id)
            .order_by(WeatherObservation.observed_at_utc.desc())
            .limit(1)
        )
        if weather and weather.dew_point_c is not None and weather.dew_point_c >= 18.0:
            dew_boost = 1.06

    rng = np.random.default_rng(seed)
    inn1_scores = np.zeros(batches, dtype=np.int32)
    inn2_scores = np.zeros(batches, dtype=np.int32)
    team_a_wins = 0
    player_sim_points: dict[int, list[float]] = {pid: [] for pid in all_pids}

    for i in range(batches):
        s1, _w1, _b1, pts1 = _simulate_single_innings(
            rng=rng,
            bat_lineup=team_a_ids,
            bowl_lineup=bowlers_b,
            priors=priors,
            innings_balls=league.innings_balls,
            balls_per_over=league.balls_per_over,
            max_balls_per_bowler=league.max_balls_per_bowler,
            powerplay_balls=league.powerplay_balls,
            dew_boost=1.0,
            target_to_chase=None,
            rules=ruleset.rules_json,
        )
        s2, _w2, _b2, pts2 = _simulate_single_innings(
            rng=rng,
            bat_lineup=team_b_ids,
            bowl_lineup=bowlers_a,
            priors=priors,
            innings_balls=league.innings_balls,
            balls_per_over=league.balls_per_over,
            max_balls_per_bowler=league.max_balls_per_bowler,
            powerplay_balls=league.powerplay_balls,
            dew_boost=dew_boost,
            target_to_chase=s1,
            rules=ruleset.rules_json,
        )
        inn1_scores[i] = s1
        inn2_scores[i] = s2
        if s1 > s2:
            team_a_wins += 1

        combined = {}
        for pid in all_pids:
            combined[pid] = pts1.get(pid, 0.0) + pts2.get(pid, 0.0)
            player_sim_points[pid].append(combined[pid])

    # Build histogram buckets for Recharts
    min_s = int(min(inn1_scores.min(), inn2_scores.min()))
    max_s = int(max(inn1_scores.max(), inn2_scores.max()))
    bins = np.linspace(max(0, min_s - 5), max_s + 5, 11)
    h1, edges = np.histogram(inn1_scores, bins=bins)
    h2, _ = np.histogram(inn2_scores, bins=bins)
    score_histogram = [
        {
            "bucket": f"{int(edges[idx])}-{int(edges[idx + 1])}",
            "innings_1_freq": int(h1[idx]),
            "innings_2_freq": int(h2[idx]),
        }
        for idx in range(len(h1))
    ]

    projections = []
    for pid in all_pids:
        arr = np.array(player_sim_points[pid], dtype=np.float64)
        mean_pts = float(np.mean(arr))
        p10, p50, p90 = np.percentile(arr, [10, 50, 90])
        spread = max(float(p90 - p10), 1.0)
        consistency = float(np.clip((p50 / spread) * 50.0, 0.0, 100.0))
        fail_prob = float(np.mean(arr < 15.0))
        high_prob = float(np.mean(arr >= 60.0))
        ml_pred = priors[pid].get("ml_pred")
        if ml_pred:
            mean_pts = (mean_pts * 0.70) + (ml_pred["ml_expected_points"] * 0.30)
            p90 = max(float(p90), (float(p90) * 0.70) + (ml_pred["ml_p90"] * 0.30))
            high_prob = (high_prob * 0.65) + (ml_pred["ml_high_score_prob"] * 0.35)

        # Differential score: rewards high ceiling + high_score_prob relative to baseline popularity proxy
        diff_score = round(float(p90) * 0.55 + high_prob * 45.0 - min(mean_pts * 0.15, 12.0), 2)

        projections.append(
            {
                "player_id": pid,
                "player_name": priors[pid]["name"],
                "role": priors[pid]["role"],
                "team_side": "HOME" if pid in team_a_ids else "AWAY",
                "expected_points": round(mean_pts, 2),
                "median_points": round(float(p50), 2),
                "p10_points": round(float(p10), 2),
                "p90_points": round(float(p90), 2),
                "consistency": round(consistency, 1),
                "failure_probability": round(fail_prob, 3),
                "high_score_probability": round(high_prob, 3),
                "differential_score": diff_score,
                "ml_expected_points": ml_pred["ml_expected_points"] if ml_pred else None,
                "confidence_level": priors[pid]["confidence_level"],
                "data_quality": priors[pid]["data_quality"],
            }
        )

    projections.sort(key=lambda x: x["expected_points"], reverse=True)

    summary = {
        "match_id": match.id,
        "home_team": home_team_name,
        "away_team": away_team_name,
        "league_code": league.code,
        "innings_balls": league.innings_balls,
        "batches": batches,
        "xi_mode": xi_mode.upper(),
        "home_win_probability": round(team_a_wins / batches, 3),
        "away_win_probability": round(1.0 - (team_a_wins / batches), 3),
        "innings_1_summary": {
            "mean": round(float(np.mean(inn1_scores)), 1),
            "p10": round(float(np.percentile(inn1_scores, 10)), 1),
            "p50": round(float(np.percentile(inn1_scores, 50)), 1),
            "p90": round(float(np.percentile(inn1_scores, 90)), 1),
        },
        "innings_2_summary": {
            "mean": round(float(np.mean(inn2_scores)), 1),
            "p10": round(float(np.percentile(inn2_scores, 10)), 1),
            "p50": round(float(np.percentile(inn2_scores, 50)), 1),
            "p90": round(float(np.percentile(inn2_scores, 90)), 1),
        },
        "score_histogram": score_histogram,
        "player_projections": projections,
    }

    run_uuid = str(uuid.uuid4())
    run_record = PredictionRun(
        run_uuid=run_uuid,
        match_id=match.id,
        ruleset_id=ruleset.id,
        model_version="mc-sim-v1",
        cutoff_timestamp=match.match_date_utc,
        simulation_batches=batches,
        xi_mode=xi_mode.upper(),
        summary_json=summary,
        data_source="monte_carlo_engine",
    )
    db.add(run_record)
    db.commit()

    return {
        "run_uuid": run_uuid,
        "ruleset_code": f"{ruleset.code} v{ruleset.version}",
        "created_at": datetime.now(timezone.utc).isoformat(),
        **summary,
    }
