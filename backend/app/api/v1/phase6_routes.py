"""Phase 6 API routes: Accuracy Laboratory backtesting & PDF/CSV exports."""

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.backtesting.accuracy_lab import run_chronological_backtest
from app.db import PredictionRun, ScoringRuleset, get_db
from app.optimization.portfolio_optimizer import generate_team_portfolio
from app.reporting.exporter import (
    generate_portfolio_csv,
    generate_projections_csv,
    generate_simulation_pdf,
)

router = APIRouter()


class PortfolioExportRequest(BaseModel):
    run_uuid: str
    num_teams: int = Field(default=10, ge=1, le=100)
    strategy: str = Field(default="BALANCED")


@router.get("/accuracy/backtest", tags=["Accuracy Lab"])
def accuracy_backtest(match_id: Optional[int] = None, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Run chronological backtest comparing PredictionRuns to actual completed match stats."""
    return run_chronological_backtest(db=db, match_id=match_id)


@router.get("/reports/simulations/{run_uuid}/projections.csv", tags=["Reports"])
def export_projections_csv(run_uuid: str, db: Session = Depends(get_db)) -> Response:
    run = db.scalar(select(PredictionRun).where(PredictionRun.run_uuid == run_uuid))
    if not run or not run.summary_json:
        raise HTTPException(status_code=404, detail="Simulation run not found")

    csv_text = generate_projections_csv(run.summary_json, run_uuid)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="projections_{run_uuid[:8]}.csv"'},
    )


@router.get("/reports/simulations/{run_uuid}/report.pdf", tags=["Reports"])
def export_simulation_pdf(run_uuid: str, db: Session = Depends(get_db)) -> Response:
    run = db.scalar(select(PredictionRun).where(PredictionRun.run_uuid == run_uuid))
    if not run or not run.summary_json:
        raise HTTPException(status_code=404, detail="Simulation run not found")

    pdf_bytes = generate_simulation_pdf(run.summary_json, run_uuid)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="cricket_iq_report_{run_uuid[:8]}.pdf"'},
    )


@router.post("/reports/portfolios/export.csv", tags=["Reports"])
def export_portfolio_csv(payload: PortfolioExportRequest, db: Session = Depends(get_db)) -> Response:
    run = db.scalar(select(PredictionRun).where(PredictionRun.run_uuid == payload.run_uuid))
    if not run or not run.summary_json:
        raise HTTPException(status_code=404, detail="Simulation run not found")

    ruleset = db.get(ScoringRuleset, run.ruleset_id)
    if not ruleset:
        raise HTTPException(status_code=404, detail="Scoring ruleset not found")

    try:
        portfolio = generate_team_portfolio(
            projections=run.summary_json.get("player_projections", []),
            rules_json=ruleset.rules_json,
            num_teams=payload.num_teams,
            strategy=payload.strategy,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    csv_text = generate_portfolio_csv(portfolio)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="portfolio_{payload.run_uuid[:8]}.csv"'},
    )
