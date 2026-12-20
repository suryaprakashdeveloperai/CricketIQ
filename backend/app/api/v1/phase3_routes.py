"""Phase 3 API routes: Player Intelligence and Predicted/Confirmed Playing XI."""

from datetime import datetime
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Player, get_db
from app.features.player_features import build_player_intelligence
from app.features.playing_xi import generate_predicted_xi, get_match_xi, save_confirmed_xi
from app.features.role_classifier import infer_and_update_player_roles

router = APIRouter()


class PlayerOut(BaseModel):
    id: int
    stable_player_id: str
    cricsheet_id: Optional[str]
    full_name: str
    primary_role: str
    batting_style: Optional[str]
    bowling_style: Optional[str]


class ConfirmedXIItem(BaseModel):
    team_id: int
    player_id: int
    is_impact_player: bool = False
    expected_batting_order: Optional[int] = None


class ConfirmedXIRequest(BaseModel):
    players: List[ConfirmedXIItem]


@router.get("/players", response_model=list[PlayerOut], tags=["Player Intelligence"])
def list_players(
    q: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[Player]:
    """List indexed players with stable identifiers."""
    stmt = select(Player).order_by(Player.full_name.asc())
    if q:
        stmt = stmt.where(Player.full_name.ilike(f"%{q}%"))
    return list(db.scalars(stmt))


@router.post("/players/infer-roles", tags=["Player Intelligence"])
def infer_player_roles_endpoint(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Infer WK/BAT/AR/BOWL roles from historical ball-by-ball statistics."""
    return infer_and_update_player_roles(db)


@router.get("/players/{player_id}/intelligence", tags=["Player Intelligence"])
def player_intelligence(
    player_id: int,
    match_id: int | None = None,
    cutoff_utc: datetime | None = None,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Compute multi-factor player intelligence strictly prior to cutoff_utc."""
    try:
        return build_player_intelligence(
            db=db,
            player_id=player_id,
            cutoff_timestamp=cutoff_utc,
            target_match_id=match_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/matches/{match_id}/xi", tags=["Playing XI"])
def get_match_xi_endpoint(match_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return Predicted and Confirmed Playing XI entries for a match."""
    return get_match_xi(db=db, match_id=match_id)


@router.post("/matches/{match_id}/xi/predict", tags=["Playing XI"])
def predict_match_xi_endpoint(match_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Generate pre-match Predicted Playing XI probabilities."""
    try:
        generate_predicted_xi(db=db, match_id=match_id)
        return get_match_xi(db=db, match_id=match_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/matches/{match_id}/xi/confirm", tags=["Playing XI"])
def confirm_match_xi_endpoint(
    match_id: int,
    payload: ConfirmedXIRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Save official post-toss Confirmed Playing XI & Impact Player designations."""
    try:
        save_confirmed_xi(
            db=db,
            match_id=match_id,
            players_payload=[item.model_dump() for item in payload.players],
        )
        return get_match_xi(db=db, match_id=match_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
