"""Phase 2 API routes: ingestion, match centre, historical DB, venue/pitch, weather, H2H."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import (
    League,
    Match,
    PitchProfile,
    Player,
    RawDelivery,
    Team,
    Venue,
    WeatherObservation,
    get_db,
)
from app.ingestion.cricsheet_importer import ingest_cricsheet_match
from app.ingestion.cricsheet_sync import ingest_local_cricsheet_zip, sync_cricsheet_league
from app.ingestion.sample_ipl_match1 import load_sample_demo_dataset
from app.ingestion.weather_client import sync_venue_weather
from app.schemas.phase2 import (
    BatterBowlerMatchupOut,
    CricsheetIngestRequest,
    DeliveryOut,
    MatchSummaryOut,
    PhaseSplitOut,
    TeamH2HOut,
    VenueIntelligenceOut,
    VenueOut,
    WeatherAnalysisOut,
)

router = APIRouter()


def _team_name_map(db: Session) -> dict[int, str]:
    return {t.id: t.name for t in db.scalars(select(Team))}


def _league_code_map(db: Session) -> dict[int, str]:
    return {l.id: l.code for l in db.scalars(select(League))}


def _venue_name_map(db: Session) -> dict[int, str]:
    return {v.id: v.name for v in db.scalars(select(Venue))}


@router.post("/ingestion/cricsheet", status_code=status.HTTP_201_CREATED, tags=["Ingestion"])
def ingest_cricsheet_endpoint(payload: CricsheetIngestRequest, db: Session = Depends(get_db)):
    """Ingest a Cricsheet-formatted JSON match file into raw & processed tables."""
    try:
        return ingest_cricsheet_match(
            db=db,
            payload=payload.payload,
            external_match_id=payload.external_match_id,
            league_code_override=payload.league_code,
            data_source="cricsheet_upload",
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/ingestion/sample-demo", status_code=status.HTTP_201_CREATED, tags=["Ingestion"])
def ingest_sample_demo_endpoint(db: Session = Depends(get_db)):
    """Load explicitly labeled demonstration IPL matches for exploration."""
    return load_sample_demo_dataset(db)


@router.post("/ingestion/cricsheet-sync", status_code=status.HTTP_201_CREATED, tags=["Ingestion"])
async def sync_cricsheet_online_endpoint(
    league_code: str = Query(default="IPL"),
    years: int = Query(default=5, ge=1, le=10),
    max_matches: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Download official Cricsheet.org ZIP archive and ingest matches from the last N years."""
    try:
        return await sync_cricsheet_league(
            db=db,
            league_code=league_code,
            years=years,
            max_matches=max_matches,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Cricsheet download failed: {exc}") from exc


@router.post("/ingestion/local-zip", status_code=status.HTTP_201_CREATED, tags=["Ingestion"])
def ingest_local_zip_endpoint(
    zip_path: str = Query(..., description="Absolute path to local Cricsheet JSON ZIP"),
    league_code: str | None = Query(default=None),
    years: int = Query(default=5, ge=1, le=10),
    max_matches: int = Query(default=500, ge=1, le=2000),
    db: Session = Depends(get_db),
):
    """Ingest T20/IT20/Hundred matches from a local Cricsheet JSON ZIP file."""
    try:
        return ingest_local_cricsheet_zip(
            db=db,
            zip_path=zip_path,
            league_code=league_code,
            years=years,
            max_matches=max_matches,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/matches", response_model=list[MatchSummaryOut], tags=["Match Centre"])
def list_matches(
    league_code: str | None = None,
    season: str | None = None,
    db: Session = Depends(get_db),
) -> list[MatchSummaryOut]:
    """List ingested or scheduled matches with format, toss, and delivery counts."""
    stmt = select(Match).order_by(Match.match_date_utc.desc())
    if league_code:
        lg = db.scalar(select(League).where(League.code == league_code.upper()))
        if lg:
            stmt = stmt.where(Match.league_id == lg.id)
        else:
            return []
    if season:
        stmt = stmt.where(Match.season == season)

    matches = list(db.scalars(stmt))
    teams = _team_name_map(db)
    leagues = _league_code_map(db)
    venues = _venue_name_map(db)

    delivery_counts = dict(
        db.execute(
            select(RawDelivery.match_id, func.count(RawDelivery.id)).group_by(RawDelivery.match_id)
        ).all()
    )

    return [
        MatchSummaryOut(
            id=m.id,
            external_match_id=m.external_match_id,
            league_code=leagues.get(m.league_id, "UNKNOWN"),
            season=m.season,
            match_date_utc=m.match_date_utc,
            status=m.status,
            home_team=teams.get(m.home_team_id, "TBD"),
            away_team=teams.get(m.away_team_id, "TBD"),
            venue_name=venues.get(m.venue_id) if m.venue_id else None,
            toss_winner=teams.get(m.toss_winner_id) if m.toss_winner_id else None,
            toss_decision=m.toss_decision,
            winner=teams.get(m.winner_team_id) if m.winner_team_id else None,
            deliveries_count=int(delivery_counts.get(m.id, 0)),
            data_source=m.data_source,
        )
        for m in matches
    ]


@router.get("/historical/deliveries", response_model=list[DeliveryOut], tags=["Historical DB"])
def list_historical_deliveries(
    match_id: int | None = None,
    batter: str | None = None,
    bowler: str | None = None,
    limit: int = Query(default=50, ge=1, le=250),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[DeliveryOut]:
    """Query raw ball-by-ball records with provenance."""
    stmt = select(RawDelivery).order_by(RawDelivery.match_id.desc(), RawDelivery.innings.asc(), RawDelivery.over_number.asc(), RawDelivery.ball_number.asc())
    if match_id is not None:
        stmt = stmt.where(RawDelivery.match_id == match_id)
    if batter:
        b_ids = list(db.scalars(select(Player.id).where(Player.full_name.ilike(f"%{batter}%"))))
        if not b_ids:
            return []
        stmt = stmt.where(RawDelivery.batter_id.in_(b_ids))
    if bowler:
        bw_ids = list(db.scalars(select(Player.id).where(Player.full_name.ilike(f"%{bowler}%"))))
        if not bw_ids:
            return []
        stmt = stmt.where(RawDelivery.bowler_id.in_(bw_ids))

    rows = list(db.scalars(stmt.offset(offset).limit(limit)))
    player_names = {p.id: p.full_name for p in db.scalars(select(Player))}
    match_ext_ids = {m.id: m.external_match_id for m in db.scalars(select(Match))}

    return [
        DeliveryOut(
            id=r.id,
            match_id=r.match_id,
            external_match_id=match_ext_ids.get(r.match_id, str(r.match_id)),
            innings=r.innings,
            over_number=r.over_number,
            ball_number=r.ball_number,
            batter=player_names.get(r.batter_id, "Unknown"),
            bowler=player_names.get(r.bowler_id, "Unknown"),
            runs_off_bat=r.runs_off_bat,
            extras=r.extras,
            extra_type=r.extra_type,
            wicket_kind=r.wicket_kind,
            data_source=r.data_source,
        )
        for r in rows
    ]


@router.get("/venues", response_model=list[VenueOut], tags=["Venue & Pitch"])
def list_venues(db: Session = Depends(get_db)) -> list[Venue]:
    return list(db.scalars(select(Venue).order_by(Venue.name.asc())))


@router.get("/venues/{venue_id}/intelligence", response_model=VenueIntelligenceOut, tags=["Venue & Pitch"])
def venue_intelligence(venue_id: int, db: Session = Depends(get_db)) -> VenueIntelligenceOut:
    """Compute Powerplay/Middle/Death scoring curves and pitch profile for a venue."""
    venue = db.get(Venue, venue_id)
    if not venue:
        raise HTTPException(status_code=404, detail="Venue not found")

    profile = db.scalar(select(PitchProfile).where(PitchProfile.venue_id == venue_id))
    match_ids = list(db.scalars(select(Match.id).where(Match.venue_id == venue_id)))

    deliveries = (
        list(db.scalars(select(RawDelivery).where(RawDelivery.match_id.in_(match_ids))))
        if match_ids
        else []
    )

    phases = [
        ("Powerplay", "Overs 1-6", lambda o: 0 <= o <= 5),
        ("Middle", "Overs 7-15", lambda o: 6 <= o <= 14),
        ("Death", "Overs 16-20", lambda o: o >= 15),
    ]
    phase_splits: list[PhaseSplitOut] = []
    for name, label, pred in phases:
        p_dels = [d for d in deliveries if pred(d.over_number)]
        count = len(p_dels)
        runs = sum(d.runs_off_bat + d.extras for d in p_dels)
        wkts = sum(1 for d in p_dels if d.wicket_kind is not None)
        boundaries = sum(1 for d in p_dels if d.runs_off_bat in (4, 6))
        rr = round((runs / count) * 6, 2) if count > 0 else 0.0
        bpct = round((boundaries / count) * 100, 1) if count > 0 else 0.0
        phase_splits.append(
            PhaseSplitOut(
                phase=name,
                overs_label=label,
                deliveries=count,
                runs=runs,
                wickets=wkts,
                run_rate=rr,
                boundary_pct=bpct,
            )
        )

    sample_matches = profile.sample_matches if profile else len(match_ids)
    quality = "HIGH" if sample_matches >= 10 else "MEDIUM" if sample_matches >= 3 else "LOW_SAMPLE"

    return VenueIntelligenceOut(
        venue=VenueOut.model_validate(venue),
        sample_matches=sample_matches,
        avg_first_innings_score=profile.avg_first_innings_score if profile else None,
        dew_chasing_bias=profile.dew_chasing_bias if profile else None,
        phase_splits=phase_splits,
        data_quality=quality,
    )


@router.get("/weather/{venue_id}", response_model=WeatherAnalysisOut, tags=["Weather"])
def get_venue_weather(venue_id: int, db: Session = Depends(get_db)) -> WeatherAnalysisOut:
    """Return stored Open-Meteo weather observations and dew risk classification."""
    venue = db.get(Venue, venue_id)
    if not venue:
        raise HTTPException(status_code=404, detail="Venue not found")

    obs = list(
        db.scalars(
            select(WeatherObservation)
            .where(WeatherObservation.venue_id == venue_id)
            .order_by(WeatherObservation.observed_at_utc.asc())
            .limit(24)
        )
    )
    dew_points = [o.dew_point_c for o in obs if o.dew_point_c is not None]
    avg_dew = sum(dew_points) / len(dew_points) if dew_points else None
    if avg_dew is None:
        dew_risk = "UNKNOWN (Sync Open-Meteo)"
    elif avg_dew >= 20.0:
        dew_risk = "HIGH (Heavy evening dew likely)"
    elif avg_dew >= 15.0:
        dew_risk = "MODERATE"
    else:
        dew_risk = "LOW"

    return WeatherAnalysisOut(
        venue=VenueOut.model_validate(venue),
        observations=obs,
        dew_risk=dew_risk,
    )


@router.post("/weather/{venue_id}/sync", tags=["Weather"])
async def sync_venue_weather_endpoint(venue_id: int, db: Session = Depends(get_db)):
    """Fetch live hourly forecast from Open-Meteo for the specified venue."""
    venue = db.get(Venue, venue_id)
    if not venue:
        raise HTTPException(status_code=404, detail="Venue not found")
    try:
        return await sync_venue_weather(db=db, venue=venue)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Open-Meteo request failed: {exc}") from exc


@router.get("/h2h", response_model=TeamH2HOut, tags=["Head-to-Head"])
def head_to_head_analysis(
    team_a: str | None = None,
    team_b: str | None = None,
    db: Session = Depends(get_db),
) -> TeamH2HOut:
    """Return team-vs-team record and top batter-vs-bowler matchup splits."""
    teams = list(db.scalars(select(Team).order_by(Team.name.asc())))
    if len(teams) < 2:
        return TeamH2HOut(
            team_a=team_a or "TBD",
            team_b=team_b or "TBD",
            matches_played=0,
            team_a_wins=0,
            team_b_wins=0,
            matchups=[],
        )

    ta = next((t for t in teams if team_a and t.name.lower() == team_a.lower()), teams[0])
    tb = next((t for t in teams if team_b and t.name.lower() == team_b.lower()), teams[1] if teams[1].id != ta.id else teams[0])

    matches = list(
        db.scalars(
            select(Match).where(
                ((Match.home_team_id == ta.id) & (Match.away_team_id == tb.id))
                | ((Match.home_team_id == tb.id) & (Match.away_team_id == ta.id))
            )
        )
    )
    ta_wins = sum(1 for m in matches if m.winner_team_id == ta.id)
    tb_wins = sum(1 for m in matches if m.winner_team_id == tb.id)

    match_ids = [m.id for m in matches]
    deliveries = (
        list(db.scalars(select(RawDelivery).where(RawDelivery.match_id.in_(match_ids))))
        if match_ids
        else list(db.scalars(select(RawDelivery).limit(500)))
    )

    player_names = {p.id: p.full_name for p in db.scalars(select(Player))}
    pair_stats: dict[tuple[int, int], dict[str, int]] = {}
    for d in deliveries:
        key = (d.batter_id, d.bowler_id)
        if key not in pair_stats:
            pair_stats[key] = {"balls": 0, "runs": 0, "dismissals": 0, "dots": 0}
        st = pair_stats[key]
        if d.extra_type != "wides":
            st["balls"] += 1
        st["runs"] += d.runs_off_bat
        if d.runs_off_bat == 0 and d.extras == 0:
            st["dots"] += 1
        if d.wicket_kind and d.wicket_kind != "run out":
            st["dismissals"] += 1

    matchups = [
        BatterBowlerMatchupOut(
            batter=player_names.get(b_id, "Unknown"),
            bowler=player_names.get(bw_id, "Unknown"),
            balls=st["balls"],
            runs=st["runs"],
            dismissals=st["dismissals"],
            strike_rate=round((st["runs"] / st["balls"]) * 100, 1) if st["balls"] > 0 else 0.0,
            dot_pct=round((st["dots"] / st["balls"]) * 100, 1) if st["balls"] > 0 else 0.0,
        )
        for (b_id, bw_id), st in sorted(pair_stats.items(), key=lambda item: item[1]["balls"], reverse=True)[:15]
    ]

    return TeamH2HOut(
        team_a=ta.name,
        team_b=tb.name,
        matches_played=len(matches),
        team_a_wins=ta_wins,
        team_b_wins=tb_wins,
        matchups=matchups,
    )
