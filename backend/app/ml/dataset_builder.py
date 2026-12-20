"""Time-aware multi-window rolling feature builder for ML training & inference."""

from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Match, PitchProfile, Player, ProcessedPlayerMatchStat, ScoringRuleset
from app.scoring.dream11_scorer import score_batting_innings, score_bowling_innings

ROLE_TO_INT = {"WK": 0, "BAT": 1, "AR": 2, "BOWL": 3}

FEATURE_COLUMNS = [
    "matches_played_prior",
    "last3_avg_pts",
    "last5_avg_pts",
    "last10_avg_pts",
    "last20_avg_pts",
    "weighted_recent_pts",
    "pts_volatility_10",
    "last5_avg_runs",
    "last5_sr",
    "last5_avg_balls_faced",
    "last5_avg_wkts",
    "last5_econ",
    "last5_avg_balls_bowled",
    "avg_batting_pos",
    "role_encoded",
    "venue_avg_1st_inn",
    "venue_dew_bias",
    "player_venue_avg_pts",
    "player_opp_avg_pts",
]


def compute_stat_fantasy_points(stat: ProcessedPlayerMatchStat, rules: dict[str, Any], role: str) -> float:
    """Compute actual Dream11 fantasy points for a historical ProcessedPlayerMatchStat row."""
    bat = score_batting_innings(
        runs=stat.runs_scored,
        balls=stat.balls_faced,
        fours=stat.fours,
        sixes=stat.sixes,
        out=(stat.balls_faced > 0 and stat.runs_scored == 0),
        rules=rules,
        is_bowler=(role == "BOWL"),
    )
    bowl = score_bowling_innings(
        wickets=stat.wickets_taken,
        lbw_bowled=0,
        rules=rules,
        balls_bowled=stat.balls_bowled,
        runs_conceded=stat.runs_conceded,
    )
    f_rules = rules.get("fielding", {})
    field = (
        stat.catches * float(f_rules.get("catch", 8))
        + stat.stumpings * float(f_rules.get("stumping", 12))
        + stat.run_outs * float(f_rules.get("run_out_direct", 12))
    )
    if stat.catches >= 3:
        field += float(f_rules.get("three_catch_bonus", 4))
    return float(bat + bowl + field)


def compute_rolling_features_from_history(
    prior_history: list[dict[str, Any]],
    role: str,
    venue_avg_1st_inn: float | None,
    venue_dew_bias: float | None,
    target_venue_id: int | None = None,
    target_opp_ids: tuple[int, int] | None = None,
) -> dict[str, float]:
    """Compute shared rolling features from strictly prior player match records (newest first or last)."""
    # Assume prior_history is ordered oldest -> newest
    n = len(prior_history)
    if n == 0:
        return {
            "matches_played_prior": 0.0,
            "last3_avg_pts": 25.0,
            "last5_avg_pts": 25.0,
            "last10_avg_pts": 25.0,
            "last20_avg_pts": 25.0,
            "weighted_recent_pts": 25.0,
            "pts_volatility_10": 15.0,
            "last5_avg_runs": 12.0,
            "last5_sr": 120.0,
            "last5_avg_balls_faced": 10.0,
            "last5_avg_wkts": 0.5,
            "last5_econ": 8.0,
            "last5_avg_balls_bowled": 8.0,
            "avg_batting_pos": 6.0,
            "role_encoded": float(ROLE_TO_INT.get(role, 1)),
            "venue_avg_1st_inn": float(venue_avg_1st_inn or 170.0),
            "venue_dew_bias": float(venue_dew_bias if venue_dew_bias is not None else 0.5),
            "player_venue_avg_pts": 25.0,
            "player_opp_avg_pts": 25.0,
        }

    pts = [r["pts"] for r in prior_history]
    last3 = pts[-3:]
    last5 = pts[-5:]
    last10 = pts[-10:]
    last20 = pts[-20:]

    weights = np.exp(np.linspace(-1.0, 0.0, len(last10)))
    weights /= weights.sum()
    weighted_pts = float(np.dot(np.array(last10, dtype=np.float64), weights))

    recent5 = prior_history[-5:]
    bf5 = sum(r["balls_faced"] for r in recent5)
    runs5 = sum(r["runs_scored"] for r in recent5)
    bb5 = sum(r["balls_bowled"] for r in recent5)
    rc5 = sum(r["runs_conceded"] for r in recent5)
    wkts5 = sum(r["wickets_taken"] for r in recent5)
    pos_list = [r["batting_position"] for r in prior_history[-10:] if r["batting_position"]]
    venue_pts = [r["pts"] for r in prior_history if target_venue_id and r.get("venue_id") == target_venue_id]
    opp_pts = [
        r["pts"]
        for r in prior_history
        if target_opp_ids and (r.get("home_team_id") in target_opp_ids or r.get("away_team_id") in target_opp_ids)
    ]

    return {
        "matches_played_prior": float(n),
        "last3_avg_pts": float(np.mean(last3)),
        "last5_avg_pts": float(np.mean(last5)),
        "last10_avg_pts": float(np.mean(last10)),
        "last20_avg_pts": float(np.mean(last20)),
        "weighted_recent_pts": weighted_pts,
        "pts_volatility_10": float(np.std(last10)) if len(last10) > 1 else 15.0,
        "last5_avg_runs": float(runs5 / len(recent5)),
        "last5_sr": float((runs5 / bf5) * 100.0) if bf5 > 0 else 115.0,
        "last5_avg_balls_faced": float(bf5 / len(recent5)),
        "last5_avg_wkts": float(wkts5 / len(recent5)),
        "last5_econ": float((rc5 / bb5) * 6.0) if bb5 > 0 else 8.2,
        "last5_avg_balls_bowled": float(bb5 / len(recent5)),
        "avg_batting_pos": float(np.mean(pos_list)) if pos_list else 6.5,
        "role_encoded": float(ROLE_TO_INT.get(role, 1)),
        "venue_avg_1st_inn": float(venue_avg_1st_inn or 170.0),
        "venue_dew_bias": float(venue_dew_bias if venue_dew_bias is not None else 0.5),
        "player_venue_avg_pts": float(np.mean(venue_pts)) if venue_pts else float(np.mean(last10)),
        "player_opp_avg_pts": float(np.mean(opp_pts)) if opp_pts else float(np.mean(last10)),
    }


def build_training_dataframe(db: Session) -> pd.DataFrame:
    """Build strictly chronological training DataFrame (zero future leakage)."""
    ruleset = db.scalar(
        select(ScoringRuleset).where(ScoringRuleset.code == "DREAM11_MEGA_GL")
    ) or db.scalar(select(ScoringRuleset).where(ScoringRuleset.is_default.is_(True)))
    rules = ruleset.rules_json if ruleset else {}

    players = {p.id: p for p in db.scalars(select(Player))}
    pitches = {p.venue_id: p for p in db.scalars(select(PitchProfile))}

    stmt = (
        select(ProcessedPlayerMatchStat, Match)
        .join(Match, ProcessedPlayerMatchStat.match_id == Match.id)
        .order_by(Match.match_date_utc.asc(), Match.id.asc())
    )
    rows = list(db.execute(stmt).all())

    player_histories: dict[int, list[dict[str, Any]]] = {}
    records: list[dict[str, Any]] = []

    for stat, match in rows:
        player = players.get(stat.player_id)
        role = player.primary_role if player else "BAT"
        pitch = pitches.get(match.venue_id) if match.venue_id else None
        prior = player_histories.get(stat.player_id, [])

        actual_pts = compute_stat_fantasy_points(stat, rules, role)
        if len(prior) >= 1:
            feats = compute_rolling_features_from_history(
                prior_history=prior,
                role=role,
                venue_avg_1st_inn=pitch.avg_first_innings_score if pitch else None,
                venue_dew_bias=pitch.dew_chasing_bias if pitch else None,
                target_venue_id=match.venue_id,
                target_opp_ids=(match.home_team_id, match.away_team_id),
            )
            feats["match_id"] = match.id
            feats["player_id"] = stat.player_id
            feats["match_date_utc"] = match.match_date_utc
            feats["actual_fantasy_points"] = actual_pts
            feats["is_high_score"] = 1 if actual_pts >= 60.0 else 0
            records.append(feats)

        player_histories.setdefault(stat.player_id, []).append(
            {
                "pts": actual_pts,
                "runs_scored": stat.runs_scored,
                "balls_faced": stat.balls_faced,
                "balls_bowled": stat.balls_bowled,
                "runs_conceded": stat.runs_conceded,
                "wickets_taken": stat.wickets_taken,
                "batting_position": stat.batting_position,
                "venue_id": match.venue_id,
                "home_team_id": match.home_team_id,
                "away_team_id": match.away_team_id,
            }
        )

    return pd.DataFrame(records)


def build_player_inference_features(
    db: Session,
    player_id: int,
    cutoff_timestamp: datetime,
    venue_id: int | None,
) -> dict[str, float]:
    """Compute ML inference features for a player strictly before cutoff_timestamp."""
    ruleset = db.scalar(
        select(ScoringRuleset).where(ScoringRuleset.code == "DREAM11_MEGA_GL")
    ) or db.scalar(select(ScoringRuleset).where(ScoringRuleset.is_default.is_(True)))
    rules = ruleset.rules_json if ruleset else {}

    player = db.get(Player, player_id)
    role = player.primary_role if player else "BAT"
    pitch = db.scalar(select(PitchProfile).where(PitchProfile.venue_id == venue_id)) if venue_id else None

    stmt = (
        select(ProcessedPlayerMatchStat, Match)
        .join(Match, ProcessedPlayerMatchStat.match_id == Match.id)
        .where(
            ProcessedPlayerMatchStat.player_id == player_id,
            Match.match_date_utc < cutoff_timestamp,
        )
        .order_by(Match.match_date_utc.asc())
    )
    rows = list(db.execute(stmt).all())
    prior = [
        {
            "pts": compute_stat_fantasy_points(stat, rules, role),
            "runs_scored": stat.runs_scored,
            "balls_faced": stat.balls_faced,
            "balls_bowled": stat.balls_bowled,
            "runs_conceded": stat.runs_conceded,
            "wickets_taken": stat.wickets_taken,
            "batting_position": stat.batting_position,
            "venue_id": m.venue_id,
            "home_team_id": m.home_team_id,
            "away_team_id": m.away_team_id,
        }
        for stat, m in rows
    ]
    return compute_rolling_features_from_history(
        prior_history=prior,
        role=role,
        venue_avg_1st_inn=pitch.avg_first_innings_score if pitch else None,
        venue_dew_bias=pitch.dew_chasing_bias if pitch else None,
        target_venue_id=venue_id,
    )
