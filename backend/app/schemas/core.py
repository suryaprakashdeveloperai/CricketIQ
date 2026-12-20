"""Pydantic v2 request and response schemas for Phase 1 core endpoints."""

from datetime import datetime
from typing import Any, Dict, List

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    status: str
    app_name: str
    app_version: str
    environment: str
    database_connected: bool
    database_dialect: str
    timestamp_utc: datetime


class LeagueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    format_type: str
    innings_balls: int
    balls_per_over: int
    max_balls_per_bowler: int
    powerplay_balls: int
    supports_impact_player: bool
    is_active: bool


class ScoringRulesetCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=48)
    name: str = Field(..., min_length=3, max_length=120)
    platform_name: str = Field(default="Custom Platform", max_length=64)
    format_type: str = Field(default="T20", max_length=32)
    rules_json: Dict[str, Any]
    is_default: bool = False


class ScoringRulesetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    version: int
    name: str
    platform_name: str
    format_type: str
    rules_json: Dict[str, Any]
    is_default: bool
    data_source: str
    updated_at: datetime


class ModuleStatusOut(BaseModel):
    id: int
    slug: str
    name: str
    phase: int
    status: str
    description: str


class SystemOverviewOut(BaseModel):
    leagues_count: int
    rulesets_count: int
    matches_count: int
    players_count: int
    deliveries_count: int
    modules: List[ModuleStatusOut]
