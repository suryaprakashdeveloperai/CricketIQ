"""Phase 5 API routes: Captain/Vice-Captain Engine & OR-Tools Multi-Team Portfolio."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import PredictionRun, ScoringRuleset, get_db
from app.optimization.captain_engine import rank_captain_candidates
from app.optimization.portfolio_optimizer import generate_team_portfolio

router = APIRouter()


class PortfolioGenerateRequest(BaseModel):
    run_uuid: str
    num_teams: int = Field(default=10, ge=1, le=100)
    strategy: str = Field(default="BALANCED")


@router.get("/simulations/runs/{run_uuid}/captains", tags=["Captain & Portfolio"])
def get_captain_recommendations(run_uuid: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Evaluate C/VC candidates and scenario combinations for a simulation run."""
    run = db.scalar(select(PredictionRun).where(PredictionRun.run_uuid == run_uuid))
    if not run or not run.summary_json:
        raise HTTPException(status_code=404, detail="Simulation run not found")

    ruleset = db.get(ScoringRuleset, run.ruleset_id)
    mults = (ruleset.rules_json if ruleset else {}).get("multipliers", {})
    projections = run.summary_json.get("player_projections", [])
    return {
        "run_uuid": run_uuid,
        **rank_captain_candidates(
            projections=projections,
            captain_mult=float(mults.get("captain", 2.0)),
            vc_mult=float(mults.get("vice_captain", 1.5)),
        ),
    }


@router.post("/portfolios/generate", status_code=status.HTTP_201_CREATED, tags=["Captain & Portfolio"])
def generate_portfolio_endpoint(
    payload: PortfolioGenerateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Generate unique, constraint-compliant fantasy teams using OR-Tools."""
    run = db.scalar(select(PredictionRun).where(PredictionRun.run_uuid == payload.run_uuid))
    if not run or not run.summary_json:
        raise HTTPException(status_code=404, detail="Simulation run not found")

    ruleset = db.get(ScoringRuleset, run.ruleset_id)
    if not ruleset:
        raise HTTPException(status_code=404, detail="Scoring ruleset not found")

    projections = run.summary_json.get("player_projections", [])
    try:
        result = generate_team_portfolio(
            projections=projections,
            rules_json=ruleset.rules_json,
            num_teams=payload.num_teams,
            strategy=payload.strategy,
        )
        return {"run_uuid": payload.run_uuid, **result}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
