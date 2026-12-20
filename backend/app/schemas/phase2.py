"""Pydantic v2 schemas for Phase 2 ingestion, match centre, venue, weather, and H2H endpoints."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class CricsheetIngestRequest(BaseModel):
    external_match_id: str = Field(..., min_length=2, max_length=64)
    league_code: Optional[str] = Field(default=None, max_length=32)
    payload: Dict[str, Any]


class MatchSummaryOut(BaseModel):
    id: int
    external_match_id: str
    league_code: str
    season: str
    match_date_utc: datetime
    status: str
    home_team: str
    away_team: str
    venue_name: Optional[str]
    toss_winner: Optional[str]
    toss_decision: Optional[str]
    winner: Optional[str]
    deliveries_count: int
    data_source: str


class DeliveryOut(BaseModel):
    id: int
    match_id: int
    external_match_id: str
    innings: int
    over_number: int
    ball_number: int
    batter: str
    bowler: str
    runs_off_bat: int
    extras: int
    extra_type: Optional[str]
    wicket_kind: Optional[str]
    data_source: str


class PhaseSplitOut(BaseModel):
    phase: str
    overs_label: str
    deliveries: int
    runs: int
    wickets: int
    run_rate: float
    boundary_pct: float


class VenueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    city: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    timezone_name: Optional[str]


class VenueIntelligenceOut(BaseModel):
    venue: VenueOut
    sample_matches: int
    avg_first_innings_score: Optional[float]
    dew_chasing_bias: Optional[float]
    phase_splits: List[PhaseSplitOut]
    data_quality: str


class WeatherObservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    observed_at_utc: datetime
    is_forecast: bool
    temperature_c: Optional[float]
    humidity_pct: Optional[float]
    dew_point_c: Optional[float]
    wind_speed_kmh: Optional[float]
    precipitation_prob_pct: Optional[float]
    data_source: str


class WeatherAnalysisOut(BaseModel):
    venue: VenueOut
    observations: List[WeatherObservationOut]
    dew_risk: str


class BatterBowlerMatchupOut(BaseModel):
    batter: str
    bowler: str
    balls: int
    runs: int
    dismissals: int
    strike_rate: float
    dot_pct: float


class TeamH2HOut(BaseModel):
    team_a: str
    team_b: str
    matches_played: int
    team_a_wins: int
    team_b_wins: int
    matchups: List[BatterBowlerMatchupOut]
