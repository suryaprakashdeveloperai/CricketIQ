"""Temporal-safe multi-factor player feature builder (zero post-match leakage)."""

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    Match,
    PitchProfile,
    Player,
    PlayingXIEntry,
    ProcessedPlayerMatchStat,
    RawDelivery,
    Team,
    WeatherObservation,
)


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _aggregate_stats(rows: list[tuple[ProcessedPlayerMatchStat, Match]]) -> dict[str, Any]:
    """Compute batting, bowling, and fielding aggregates from processed match rows."""
    if not rows:
        return {
            "matches": 0,
            "runs": 0,
            "balls_faced": 0,
            "batting_avg": None,
            "strike_rate": None,
            "wickets": 0,
            "balls_bowled": 0,
            "economy": None,
            "avg_batting_pos": None,
            "expected_overs": 0.0,
        }

    total_runs = sum(r.runs_scored for r, _ in rows)
    total_bf = sum(r.balls_faced for r, _ in rows)
    total_wkts = sum(r.wickets_taken for r, _ in rows)
    total_bb = sum(r.balls_bowled for r, _ in rows)
    total_rc = sum(r.runs_conceded for r, _ in rows)
    positions = [r.batting_position for r, _ in rows if r.batting_position is not None]

    # Weight Impact Player era (2023+) slightly higher for expected bowling overs
    weighted_balls = 0.0
    weight_sum = 0.0
    for stat, match in rows:
        w = 1.35 if _ensure_utc(match.match_date_utc).year >= 2023 else 1.0
        weighted_balls += stat.balls_bowled * w
        weight_sum += w

    return {
        "matches": len(rows),
        "runs": total_runs,
        "balls_faced": total_bf,
        "batting_avg": round(total_runs / len(rows), 2),
        "strike_rate": round((total_runs / total_bf) * 100, 1) if total_bf > 0 else None,
        "wickets": total_wkts,
        "balls_bowled": total_bb,
        "economy": round((total_rc / total_bb) * 6, 2) if total_bb > 0 else None,
        "avg_batting_pos": round(sum(positions) / len(positions), 1) if positions else None,
        "expected_overs": round((weighted_balls / weight_sum) / 6, 2) if weight_sum > 0 else 0.0,
    }


def build_player_intelligence(
    db: Session,
    player_id: int,
    cutoff_timestamp: Optional[datetime] = None,
    target_match_id: Optional[int] = None,
) -> dict[str, Any]:
    """Compute 5-year, recent form, venue, opponent, phase, and context features strictly < cutoff."""
    player = db.get(Player, player_id)
    if not player:
        raise ValueError("Player not found")

    target_match = db.get(Match, target_match_id) if target_match_id else None
    if cutoff_timestamp is not None:
        cutoff = _ensure_utc(cutoff_timestamp)
    elif target_match is not None:
        cutoff = _ensure_utc(target_match.match_date_utc)
    else:
        cutoff = datetime.now(timezone.utc)

    five_years_ago = cutoff - timedelta(days=5 * 365)

    # Strict temporal filter: only matches strictly BEFORE cutoff_timestamp
    stmt = (
        select(ProcessedPlayerMatchStat, Match)
        .join(Match, ProcessedPlayerMatchStat.match_id == Match.id)
        .where(
            ProcessedPlayerMatchStat.player_id == player_id,
            Match.match_date_utc < cutoff,
            Match.match_date_utc >= five_years_ago,
        )
        .order_by(Match.match_date_utc.desc())
    )
    history_rows = list(db.execute(stmt).all())

    five_year_agg = _aggregate_stats(history_rows)
    recent_agg = _aggregate_stats(history_rows[:5])

    venue_rows = (
        [(s, m) for s, m in history_rows if target_match and m.venue_id == target_match.venue_id]
        if target_match and target_match.venue_id
        else []
    )
    venue_agg = _aggregate_stats(venue_rows)

    opponent_rows = []
    if target_match:
        opponent_rows = [
            (s, m)
            for s, m in history_rows
            if m.home_team_id in (target_match.home_team_id, target_match.away_team_id)
            or m.away_team_id in (target_match.home_team_id, target_match.away_team_id)
        ]
    opponent_agg = _aggregate_stats(opponent_rows)

    # Phase breakdown from RawDelivery strictly before cutoff
    hist_match_ids = [m.id for _, m in history_rows]
    phase_bowling = {"Powerplay": 0, "Middle": 0, "Death": 0}
    if hist_match_ids:
        bowled_dels = list(
            db.scalars(
                select(RawDelivery).where(
                    RawDelivery.match_id.in_(hist_match_ids),
                    RawDelivery.bowler_id == player_id,
                )
            )
        )
        for d in bowled_dels:
            if d.over_number <= 5:
                phase_bowling["Powerplay"] += 1
            elif d.over_number <= 14:
                phase_bowling["Middle"] += 1
            else:
                phase_bowling["Death"] += 1

    # Context: pitch, weather, toss, availability/XI probability
    pitch_context = None
    weather_context = None
    toss_context = None
    xi_prob = None
    if target_match:
        if target_match.venue_id:
            pitch = db.scalar(select(PitchProfile).where(PitchProfile.venue_id == target_match.venue_id))
            if pitch:
                pitch_context = {
                    "avg_first_innings_score": pitch.avg_first_innings_score,
                    "dew_chasing_bias": pitch.dew_chasing_bias,
                }
            weather = db.scalar(
                select(WeatherObservation)
                .where(WeatherObservation.venue_id == target_match.venue_id)
                .order_by(WeatherObservation.observed_at_utc.desc())
                .limit(1)
            )
            if weather:
                weather_context = {
                    "temperature_c": weather.temperature_c,
                    "dew_point_c": weather.dew_point_c,
                    "humidity_pct": weather.humidity_pct,
                }
        if target_match.toss_winner_id:
            tw = db.get(Team, target_match.toss_winner_id)
            toss_context = {
                "toss_winner": tw.name if tw else None,
                "toss_decision": target_match.toss_decision,
            }
        xi_entry = db.scalar(
            select(PlayingXIEntry)
            .where(PlayingXIEntry.match_id == target_match.id, PlayingXIEntry.player_id == player_id)
            .order_by(PlayingXIEntry.xi_status.asc())
        )
        if xi_entry:
            xi_prob = xi_entry.xi_probability

    n_matches = five_year_agg["matches"]
    if n_matches >= 15:
        data_quality = "HIGH"
        confidence = "HIGH"
    elif n_matches >= 5:
        data_quality = "MEDIUM"
        confidence = "MEDIUM"
    elif n_matches >= 1:
        data_quality = "LOW_SAMPLE"
        confidence = "LOW (Early-sample / Opener variance)"
    else:
        data_quality = "NO_DATA"
        confidence = "LOW (No pre-cutoff history)"

    return {
        "player": {
            "id": player.id,
            "stable_player_id": player.stable_player_id,
            "cricsheet_id": player.cricsheet_id,
            "full_name": player.full_name,
            "primary_role": player.primary_role,
            "batting_style": player.batting_style,
            "bowling_style": player.bowling_style,
        },
        "cutoff_timestamp": cutoff.isoformat(),
        "five_year_history": five_year_agg,
        "recent_form_5": recent_agg,
        "venue_split": venue_agg,
        "opponent_split": opponent_agg,
        "bowling_phase_balls": phase_bowling,
        "context": {
            "pitch": pitch_context,
            "weather": weather_context,
            "toss": toss_context,
            "xi_probability": xi_prob,
        },
        "confidence_level": confidence,
        "data_quality": data_quality,
    }
