"""Phase 1 core API endpoints for CRICKET IQ."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.api.v1.mega_gl_routes import router as mega_gl_router
from app.api.v1.ml_routes import router as ml_router
from app.api.v1.phase2_routes import router as phase2_router
from app.api.v1.phase3_routes import router as phase3_router
from app.api.v1.phase4_routes import router as phase4_router
from app.api.v1.phase5_routes import router as phase5_router
from app.api.v1.phase6_routes import router as phase6_router
from app.core.config import get_settings
from app.db import (
    League,
    Match,
    Player,
    RawDelivery,
    ScoringRuleset,
    get_db,
)
from app.schemas.core import (
    HealthResponse,
    LeagueOut,
    ModuleStatusOut,
    ScoringRulesetCreate,
    ScoringRulesetOut,
    SystemOverviewOut,
)

router = APIRouter()

CORE_MODULES: list[dict] = [
    {"id": 1, "slug": "dashboard", "name": "Dashboard", "phase": 1, "status": "ACTIVE", "description": "System telemetry, DB health, and active simulation overview."},
    {"id": 2, "slug": "match-centre", "name": "Match Centre", "phase": 2, "status": "ACTIVE", "description": "Fixtures, format parameters, toss state, and pre/post-match cutoffs."},
    {"id": 3, "slug": "historical-db", "name": "Historical Cricket Database", "phase": 2, "status": "ACTIVE", "description": "5-year ball-by-ball records with raw/processed separation."},
    {"id": 4, "slug": "player-intelligence", "name": "Player Intelligence", "phase": 3, "status": "ACTIVE", "description": "Multi-factor player profiles, matchups, and data quality indicators."},
    {"id": 5, "slug": "venue-intelligence", "name": "Venue Intelligence", "phase": 2, "status": "ACTIVE", "description": "Phase scoring curves, par totals, and boundary dimensions."},
    {"id": 6, "slug": "weather-analysis", "name": "Weather Analysis", "phase": 2, "status": "ACTIVE", "description": "Open-Meteo hourly temperature, humidity, dew point, and rain risk."},
    {"id": 7, "slug": "pitch-analysis", "name": "Pitch Analysis", "phase": 2, "status": "ACTIVE", "description": "Pace vs. spin wicket shares and 2nd-innings dew chasing bias."},
    {"id": 8, "slug": "head-to-head", "name": "Head-to-Head Analysis", "phase": 2, "status": "ACTIVE", "description": "Team and batter-vs-bowler historical matchup splits."},
    {"id": 9, "slug": "predicted-xi", "name": "Predicted Playing XI", "phase": 3, "status": "ACTIVE", "description": "Pre-toss squad selection probabilities and batting order estimates."},
    {"id": 10, "slug": "confirmed-xi", "name": "Confirmed Playing XI", "phase": 3, "status": "ACTIVE", "description": "Official toss lineups and IPL Impact Player tracking."},
    {"id": 11, "slug": "simulation-engine", "name": "Match Simulation Engine", "phase": 4, "status": "ACTIVE", "description": "Vectorized NumPy innings-level Monte Carlo delivery simulator."},
    {"id": 12, "slug": "player-projections", "name": "Player Fantasy Projection Engine", "phase": 4, "status": "ACTIVE", "description": "Expected, median, P10/P90, consistency, and failure/ceiling probabilities."},
    {"id": 13, "slug": "captain-engine", "name": "Captain & Vice-Captain Engine", "phase": 5, "status": "ACTIVE", "description": "Scenario-based C/VC pairing by ceiling, variance, and multipliers."},
    {"id": 14, "slug": "team-generation", "name": "Multi-Team Generation Engine", "phase": 5, "status": "ACTIVE", "description": "Generate 5, 10, 20, 50, or custom Grand League portfolios."},
    {"id": 15, "slug": "portfolio-optimisation", "name": "Team Portfolio Optimisation", "phase": 5, "status": "ACTIVE", "description": "OR-Tools optimization for exposure, diversity, and eligibility."},
    {"id": 16, "slug": "accuracy-lab", "name": "Prediction Accuracy Laboratory", "phase": 6, "status": "ACTIVE", "description": "Chronological backtesting: MAE, calibration, and ranking metrics."},
    {"id": 17, "slug": "reports", "name": "PDF & CSV Report Generation", "phase": 6, "status": "ACTIVE", "description": "Exportable team portfolios, projections, and accuracy audits."},
    {"id": 18, "slug": "settings", "name": "User Settings", "phase": 1, "status": "ACTIVE", "description": "Platform rulesets, league formats, and simulation configuration."},
]


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    """Verify API and database connectivity (Neon DB or SQLite fallback)."""
    settings = get_settings()
    db_connected = False
    dialect = db.bind.dialect.name if db.bind is not None else "unknown"
    try:
        db.execute(text("SELECT 1"))
        db_connected = True
    except Exception:
        db_connected = False

    return HealthResponse(
        status="ok" if db_connected else "degraded",
        app_name=settings.app_name,
        app_version=settings.app_version,
        environment=settings.app_env,
        database_connected=db_connected,
        database_dialect=dialect,
        timestamp_utc=datetime.now(timezone.utc),
    )


@router.get("/leagues", response_model=list[LeagueOut], tags=["Reference"])
def list_leagues(db: Session = Depends(get_db)) -> list[League]:
    """Return all supported cricket leagues and their format parameters."""
    return list(db.scalars(select(League).order_by(League.code.asc())))


@router.get("/rulesets", response_model=list[ScoringRulesetOut], tags=["Rulesets"])
def list_rulesets(db: Session = Depends(get_db)) -> list[ScoringRuleset]:
    """Return all versioned fantasy scoring rulesets."""
    return list(db.scalars(select(ScoringRuleset).order_by(ScoringRuleset.code.asc(), ScoringRuleset.version.desc())))


@router.post("/rulesets", response_model=ScoringRulesetOut, status_code=status.HTTP_201_CREATED, tags=["Rulesets"])
def create_ruleset(payload: ScoringRulesetCreate, db: Session = Depends(get_db)) -> ScoringRuleset:
    """Create a new immutable version of a scoring ruleset."""
    latest_version = db.scalar(
        select(func.max(ScoringRuleset.version)).where(ScoringRuleset.code == payload.code)
    )
    next_version = (latest_version or 0) + 1

    if payload.is_default:
        existing_defaults = db.scalars(select(ScoringRuleset).where(ScoringRuleset.is_default.is_(True)))
        for ruleset in existing_defaults:
            ruleset.is_default = False

    if "eligibility" not in payload.rules_json:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="rules_json must include an 'eligibility' section.",
        )

    new_ruleset = ScoringRuleset(
        code=payload.code.upper(),
        version=next_version,
        name=payload.name,
        platform_name=payload.platform_name,
        format_type=payload.format_type.upper(),
        rules_json=payload.rules_json,
        is_default=payload.is_default,
        data_source="user_settings",
    )
    db.add(new_ruleset)
    db.commit()
    db.refresh(new_ruleset)
    return new_ruleset


@router.get("/overview", response_model=SystemOverviewOut, tags=["System"])
def system_overview(db: Session = Depends(get_db)) -> SystemOverviewOut:
    """Return live database entity counts and module readiness."""
    return SystemOverviewOut(
        leagues_count=db.scalar(select(func.count(League.id))) or 0,
        rulesets_count=db.scalar(select(func.count(ScoringRuleset.id))) or 0,
        matches_count=db.scalar(select(func.count(Match.id))) or 0,
        players_count=db.scalar(select(func.count(Player.id))) or 0,
        deliveries_count=db.scalar(select(func.count(RawDelivery.id))) or 0,
        modules=[ModuleStatusOut(**m) for m in CORE_MODULES],
    )


router.include_router(phase2_router)
router.include_router(phase3_router)
router.include_router(phase4_router)
router.include_router(phase5_router)
router.include_router(phase6_router)
router.include_router(mega_gl_router)
router.include_router(ml_router)
