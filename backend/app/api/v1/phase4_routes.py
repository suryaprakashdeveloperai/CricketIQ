"""Phase 4 API routes: Monte Carlo simulation & Player Fantasy Projections."""

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import PredictionRun, get_db
from app.simulation.monte_carlo import run_match_simulation

router = APIRouter()


class SimulationRunRequest(BaseModel):
    match_id: int
    ruleset_id: Optional[int] = None
    batches: int = Field(default=1000, ge=100, le=10000)
    xi_mode: str = Field(default="PREDICTED")
    seed: Optional[int] = None


@router.post("/simulations/run", status_code=status.HTTP_201_CREATED, tags=["Simulation"])
def trigger_simulation(payload: SimulationRunRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Run an innings-level Monte Carlo simulation and store an immutable PredictionRun."""
    try:
        return run_match_simulation(
            db=db,
            match_id=payload.match_id,
            ruleset_id=payload.ruleset_id,
            batches=payload.batches,
            xi_mode=payload.xi_mode,
            seed=payload.seed,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.get("/simulations/runs", tags=["Simulation"])
def list_simulation_runs(match_id: Optional[int] = None, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """List saved immutable simulation runs."""
    stmt = select(PredictionRun).order_by(PredictionRun.id.desc()).limit(25)
    if match_id is not None:
        stmt = stmt.where(PredictionRun.match_id == match_id)
    runs = list(db.scalars(stmt))
    return [
        {
            "id": r.id,
            "run_uuid": r.run_uuid,
            "match_id": r.match_id,
            "ruleset_id": r.ruleset_id,
            "model_version": r.model_version,
            "simulation_batches": r.simulation_batches,
            "xi_mode": r.xi_mode,
            "cutoff_timestamp": r.cutoff_timestamp.isoformat(),
            "retrieved_at": r.retrieved_at.isoformat(),
        }
        for r in runs
    ]


@router.get("/simulations/runs/{run_uuid}", tags=["Simulation"])
def get_simulation_run(run_uuid: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Retrieve a full saved simulation run including player projections and score distributions."""
    run = db.scalar(select(PredictionRun).where(PredictionRun.run_uuid == run_uuid))
    if not run:
        raise HTTPException(status_code=404, detail="Simulation run not found")
    return {
        "run_uuid": run.run_uuid,
        "match_id": run.match_id,
        "ruleset_id": run.ruleset_id,
        "model_version": run.model_version,
        "xi_mode": run.xi_mode,
        "created_at": run.retrieved_at.isoformat(),
        **(run.summary_json or {}),
    }
