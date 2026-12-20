"""Core SQLAlchemy 2.x ORM models for CRICKET IQ."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ProvenanceMixin:
    """Tracks data source and retrieval/update timestamps for data integrity."""

    data_source: Mapped[str] = mapped_column(String(100), default="manual", nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


class League(Base, ProvenanceMixin):
    __tablename__ = "leagues"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    format_type: Mapped[str] = mapped_column(String(32), default="T20", nullable=False)
    innings_balls: Mapped[int] = mapped_column(Integer, default=120, nullable=False)
    balls_per_over: Mapped[int] = mapped_column(Integer, default=6, nullable=False)
    max_balls_per_bowler: Mapped[int] = mapped_column(Integer, default=24, nullable=False)
    powerplay_balls: Mapped[int] = mapped_column(Integer, default=36, nullable=False)
    supports_impact_player: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Team(Base, ProvenanceMixin):
    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(24), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    league_id: Mapped[Optional[int]] = mapped_column(ForeignKey("leagues.id"), nullable=True)


class Venue(Base, ProvenanceMixin):
    __tablename__ = "venues"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    country: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    timezone_name: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)


class Player(Base, ProvenanceMixin):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    stable_player_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    cricsheet_id: Mapped[Optional[str]] = mapped_column(String(64), unique=True, nullable=True, index=True)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    batting_style: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    bowling_style: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    primary_role: Mapped[str] = mapped_column(String(16), default="BAT", nullable=False)
    image_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)


class Match(Base, ProvenanceMixin):
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    external_match_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    league_id: Mapped[int] = mapped_column(ForeignKey("leagues.id"), nullable=False, index=True)
    venue_id: Mapped[Optional[int]] = mapped_column(ForeignKey("venues.id"), nullable=True, index=True)
    home_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)
    away_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)
    season: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    match_date_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(24), default="SCHEDULED", nullable=False)
    toss_winner_id: Mapped[Optional[int]] = mapped_column(ForeignKey("teams.id"), nullable=True)
    toss_decision: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    winner_team_id: Mapped[Optional[int]] = mapped_column(ForeignKey("teams.id"), nullable=True)

    league: Mapped["League"] = relationship()
    venue: Mapped[Optional["Venue"]] = relationship()


class RawDelivery(Base, ProvenanceMixin):
    """Unmodified ball-by-ball records separated from processed feature tables."""

    __tablename__ = "raw_deliveries"
    __table_args__ = (
        UniqueConstraint("match_id", "innings", "over_number", "ball_number", name="uq_raw_delivery_ball"),
        Index("ix_raw_deliveries_batter_bowler", "batter_id", "bowler_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True)
    innings: Mapped[int] = mapped_column(Integer, nullable=False)
    over_number: Mapped[int] = mapped_column(Integer, nullable=False)
    ball_number: Mapped[int] = mapped_column(Integer, nullable=False)
    batting_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)
    bowling_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)
    batter_id: Mapped[int] = mapped_column(ForeignKey("players.id"), nullable=False, index=True)
    non_striker_id: Mapped[Optional[int]] = mapped_column(ForeignKey("players.id"), nullable=True)
    bowler_id: Mapped[int] = mapped_column(ForeignKey("players.id"), nullable=False, index=True)
    runs_off_bat: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extras: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extra_type: Mapped[Optional[str]] = mapped_column(String(24), nullable=True)
    wicket_kind: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    dismissed_player_id: Mapped[Optional[int]] = mapped_column(ForeignKey("players.id"), nullable=True)
    fielder_id: Mapped[Optional[int]] = mapped_column(ForeignKey("players.id"), nullable=True)


class ProcessedPlayerMatchStat(Base, ProvenanceMixin):
    """Derived per-match player stats computed strictly up to match cutoff."""

    __tablename__ = "processed_player_match_stats"
    __table_args__ = (
        UniqueConstraint("match_id", "player_id", "feature_version", name="uq_proc_match_player_ver"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), nullable=False, index=True)
    feature_version: Mapped[str] = mapped_column(String(32), default="v1", nullable=False)
    cutoff_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    batting_position: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    runs_scored: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    balls_faced: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    fours: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sixes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    balls_bowled: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    runs_conceded: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    wickets_taken: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    catches: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    stumpings: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    run_outs: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class WeatherObservation(Base, ProvenanceMixin):
    __tablename__ = "weather_observations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    venue_id: Mapped[int] = mapped_column(ForeignKey("venues.id", ondelete="CASCADE"), nullable=False, index=True)
    match_id: Mapped[Optional[int]] = mapped_column(ForeignKey("matches.id", ondelete="SET NULL"), nullable=True)
    observed_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    is_forecast: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    temperature_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    humidity_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    dew_point_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    wind_speed_kmh: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    precipitation_prob_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)


class PitchProfile(Base, ProvenanceMixin):
    __tablename__ = "pitch_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    venue_id: Mapped[int] = mapped_column(ForeignKey("venues.id", ondelete="CASCADE"), unique=True, nullable=False)
    sample_matches: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    avg_first_innings_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pace_wicket_share: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    spin_wicket_share: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    dew_chasing_bias: Mapped[Optional[float]] = mapped_column(Float, nullable=True)


class PlayingXIEntry(Base, ProvenanceMixin):
    """Tracks Predicted vs Confirmed Playing XI & IPL Impact Player status."""

    __tablename__ = "playing_xi_entries"
    __table_args__ = (
        UniqueConstraint("match_id", "player_id", "xi_status", name="uq_playing_xi_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), nullable=False)
    xi_status: Mapped[str] = mapped_column(String(16), nullable=False)  # PREDICTED | CONFIRMED
    xi_probability: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    is_impact_player: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    expected_batting_order: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)


class ScoringRuleset(Base, ProvenanceMixin):
    """Versioned, immutable fantasy scoring & team eligibility ruleset."""

    __tablename__ = "scoring_rulesets"
    __table_args__ = (UniqueConstraint("code", "version", name="uq_ruleset_code_version"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    platform_name: Mapped[str] = mapped_column(String(64), default="Generic Grand League", nullable=False)
    format_type: Mapped[str] = mapped_column(String(32), default="T20", nullable=False)
    rules_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class PredictionRun(Base, ProvenanceMixin):
    """Versioned, immutable record of a pre-match simulation & projection run."""

    __tablename__ = "prediction_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_uuid: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True)
    ruleset_id: Mapped[int] = mapped_column(ForeignKey("scoring_rulesets.id"), nullable=False)
    model_version: Mapped[str] = mapped_column(String(32), default="sim-v1", nullable=False)
    cutoff_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    simulation_batches: Mapped[int] = mapped_column(Integer, default=5000, nullable=False)
    xi_mode: Mapped[str] = mapped_column(String(16), default="PREDICTED", nullable=False)
    summary_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
