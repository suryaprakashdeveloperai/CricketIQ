"""API routes for the all-in-one Dream11 Mega GL Studio & Matchday Cockpit."""

from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Player, Team, get_db
from app.features.mega_gl import (
    build_mega_gl_brief,
    import_ai_match_brief,
    paste_confirmed_xi_by_names,
    schedule_today_match,
    smart_matchday_search,
)

router = APIRouter()


class ScheduleTodayRequest(BaseModel):
    league_code: str = "IPL"
    home_team_id: int
    away_team_id: int
    venue_id: Optional[int] = None
    home_player_ids: List[int] = []
    away_player_ids: List[int] = []


class PlayerImageUpdate(BaseModel):
    image_url: str


class PasteXIRequest(BaseModel):
    home_names: List[str]
    away_names: List[str]


class AIBriefImportRequest(BaseModel):
    raw_text: str


@router.get("/teams", tags=["Reference"])
def list_teams(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    return [
        {"id": t.id, "code": t.code, "name": t.name}
        for t in db.scalars(select(Team).order_by(Team.name.asc()))
    ]


@router.get("/mega-gl/{match_id}/brief", tags=["Mega GL Studio"])
def get_mega_gl_brief(match_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return complete Matchday Cockpit: weather, venue, Playing XI, XI-scoped H2H, and patterns."""
    try:
        return build_mega_gl_brief(db=db, match_id=match_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/mega-gl/search", tags=["Mega GL Studio"])
def search_matchday_endpoint(q: str = "", db: Session = Depends(get_db)) -> dict[str, Any]:
    """Parse a natural-language matchday query and generate an LMArena JSON prompt."""
    return smart_matchday_search(db=db, query=q)


@router.post("/mega-gl/import-ai-brief", status_code=status.HTTP_201_CREATED, tags=["Mega GL Studio"])
def import_ai_brief_endpoint(
    payload: AIBriefImportRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Validate and import JSON from LMArena/AI into a scheduled match with Confirmed XI."""
    try:
        return import_ai_match_brief(db=db, raw_text=payload.raw_text)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/mega-gl/schedule-today", status_code=status.HTTP_201_CREATED, tags=["Mega GL Studio"])
def create_today_match(payload: ScheduleTodayRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Schedule a Match Today fixture with custom 11+11 squads for Mega GL analysis."""
    try:
        match = schedule_today_match(
            db=db,
            league_code=payload.league_code,
            home_team_id=payload.home_team_id,
            away_team_id=payload.away_team_id,
            venue_id=payload.venue_id,
            home_player_ids=payload.home_player_ids,
            away_player_ids=payload.away_player_ids,
        )
        return {"match_id": match.id, "external_match_id": match.external_match_id}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.patch("/players/{player_id}/image", tags=["Player Intelligence"])
def update_player_image(
    player_id: int,
    payload: PlayerImageUpdate,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Attach an image URL to a player record."""
    player = db.get(Player, player_id)
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    player.image_url = payload.image_url
    db.commit()
    return {"player_id": player.id, "image_url": player.image_url}


@router.post("/mega-gl/{match_id}/paste-xi", tags=["Mega GL Studio"])
def paste_xi_endpoint(match_id: int, payload: PasteXIRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Save pasted Home & Away Confirmed XI names for an upcoming/live match."""
    try:
        return paste_confirmed_xi_by_names(
            db=db,
            match_id=match_id,
            home_names=payload.home_names,
            away_names=payload.away_names,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/mega-gl/search", tags=["Mega GL Studio"])
def search_matchday_endpoint(q: str = "", db: Session = Depends(get_db)) -> dict[str, Any]:
    """Parse a natural-language matchday query and generate an LMArena JSON prompt."""
    return smart_matchday_search(db=db, query=q)


@router.post("/mega-gl/import-ai-brief", status_code=status.HTTP_201_CREATED, tags=["Mega GL Studio"])
def import_ai_brief_endpoint(
    payload: AIBriefImportRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Validate and import JSON from LMArena/AI into a scheduled match with Confirmed XI."""
    try:
        return import_ai_match_brief(db=db, raw_text=payload.raw_text)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
