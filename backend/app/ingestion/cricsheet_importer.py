"""Cricsheet JSON ball-by-ball importer with raw/processed separation and provenance."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, insert, select
from sqlalchemy.orm import Session

from app.db.models import (
    League,
    Match,
    PitchProfile,
    Player,
    ProcessedPlayerMatchStat,
    RawDelivery,
    Team,
    Venue,
)
from app.ingestion.venue_registry import lookup_venue_coords

EVENT_TO_LEAGUE_CODE: dict[str, str] = {
    "indian premier league": "IPL",
    "big bash league": "BBL",
    "pakistan super league": "PSL",
    "sa20": "SA20",
    "the hundred": "THE_HUNDRED",
}


def _infer_league_code(info: dict[str, Any], override: str | None) -> str:
    if override:
        return override.upper()
    event_name = str(info.get("event", {}).get("name", "")).lower()
    for key, code in EVENT_TO_LEAGUE_CODE.items():
        if key in event_name:
            return code
    match_type = str(info.get("match_type", "")).upper()
    if match_type in ("T20", "IT20"):
        return "T20I"
    if match_type in ("ODI", "ODM"):
        return "ODI"
    return "IPL"


def _make_team_code(name: str) -> str:
    words = [w for w in name.replace("-", " ").split() if w]
    if len(words) >= 2:
        return "".join(w[0] for w in words)[:6].upper()
    return name[:6].upper()


def _get_or_create_team(db: Session, name: str, league_id: int, data_source: str) -> Team:
    existing = db.scalar(select(Team).where(Team.name == name))
    if existing:
        return existing
    base_code = _make_team_code(name)
    code = base_code
    suffix = 1
    while db.scalar(select(Team).where(Team.code == code)):
        suffix += 1
        code = f"{base_code[:4]}{suffix}"
    team = Team(code=code, name=name, league_id=league_id, data_source=data_source)
    db.add(team)
    db.flush()
    return team


def _get_or_create_venue(db: Session, venue_name: str, city: str | None, data_source: str) -> Venue:
    existing = db.scalar(select(Venue).where(Venue.name == venue_name))
    if existing:
        return existing
    coords = lookup_venue_coords(venue_name)
    lat, lon, tz = coords if coords else (None, None, None)
    venue = Venue(
        name=venue_name,
        city=city,
        latitude=lat,
        longitude=lon,
        timezone_name=tz,
        data_source=data_source,
    )
    db.add(venue)
    db.flush()
    return venue


def _get_or_create_player(
    db: Session,
    player_name: str,
    registry: dict[str, str],
    data_source: str,
) -> Player:
    cricsheet_id = registry.get(player_name)
    if cricsheet_id:
        existing = db.scalar(select(Player).where(Player.cricsheet_id == cricsheet_id))
        if existing:
            return existing
    stable_id = cricsheet_id or f"name:{player_name.lower().replace(' ', '_')}"
    existing = db.scalar(select(Player).where(Player.stable_player_id == stable_id))
    if existing:
        return existing

    player = Player(
        stable_player_id=stable_id,
        cricsheet_id=cricsheet_id,
        full_name=player_name,
        primary_role="BAT",
        data_source=data_source,
    )
    db.add(player)
    db.flush()
    return player


def _recompute_pitch_profile(db: Session, venue_id: int, data_source: str) -> None:
    """Recompute venue-level aggregate pitch profile from completed matches."""
    matches = list(db.scalars(select(Match).where(Match.venue_id == venue_id)))
    if not matches:
        return

    first_innings_totals: list[int] = []
    chasing_wins = 0
    decided_matches = 0

    for m in matches:
        inn1_runs = db.scalar(
            select(func.sum(RawDelivery.runs_off_bat + RawDelivery.extras)).where(
                RawDelivery.match_id == m.id,
                RawDelivery.innings == 1,
            )
        )
        if inn1_runs is not None:
            first_innings_totals.append(int(inn1_runs))

        inn2_batting_team = db.scalar(
            select(RawDelivery.batting_team_id).where(
                RawDelivery.match_id == m.id,
                RawDelivery.innings == 2,
            ).limit(1)
        )
        if m.winner_team_id is not None and inn2_batting_team is not None:
            decided_matches += 1
            if m.winner_team_id == inn2_batting_team:
                chasing_wins += 1

    profile = db.scalar(select(PitchProfile).where(PitchProfile.venue_id == venue_id))
    if not profile:
        profile = PitchProfile(venue_id=venue_id, data_source=data_source)
        db.add(profile)

    profile.sample_matches = len(matches)
    profile.avg_first_innings_score = (
        round(sum(first_innings_totals) / len(first_innings_totals), 1)
        if first_innings_totals
        else None
    )
    profile.dew_chasing_bias = (
        round(chasing_wins / decided_matches, 3) if decided_matches > 0 else None
    )
    profile.data_source = data_source
    db.flush()


def ingest_cricsheet_match(
    db: Session,
    payload: dict[str, Any],
    external_match_id: str,
    league_code_override: str | None = None,
    data_source: str = "cricsheet_json",
) -> dict[str, Any]:
    """Ingest a single Cricsheet JSON match into raw and processed tables idempotently."""
    existing_match = db.scalar(
        select(Match).where(Match.external_match_id == external_match_id)
    )
    if existing_match:
        return {
            "status": "already_exists",
            "match_id": existing_match.id,
            "external_match_id": external_match_id,
            "deliveries_inserted": 0,
        }

    info = payload.get("info", {})
    league_code = _infer_league_code(info, league_code_override)
    league = db.scalar(select(League).where(League.code == league_code))
    if not league:
        league = db.scalar(select(League).where(League.code == "IPL"))
    if not league:
        raise ValueError(f"League '{league_code}' not found. Run seed_reference_data first.")

    teams_list: list[str] = info.get("teams", [])
    if len(teams_list) < 2:
        raise ValueError("Cricsheet info.teams must contain at least 2 teams.")

    home_team = _get_or_create_team(db, teams_list[0], league.id, data_source)
    away_team = _get_or_create_team(db, teams_list[1], league.id, data_source)
    team_map = {teams_list[0]: home_team, teams_list[1]: away_team}

    venue_name = info.get("venue") or "Unknown Venue"
    venue = _get_or_create_venue(db, venue_name, info.get("city"), data_source)

    dates = info.get("dates", [])
    date_str = str(dates[0]) if dates else datetime.now(timezone.utc).date().isoformat()
    match_dt = datetime.fromisoformat(date_str).replace(tzinfo=timezone.utc)
    if len(date_str) == 10:
        # Standard evening T20 start proxy (14:00 UTC / 19:30 IST) when only date is provided.
        match_dt = match_dt.replace(hour=14, minute=0, second=0)

    toss = info.get("toss", {})
    toss_winner_name = toss.get("winner")
    toss_winner_id = team_map[toss_winner_name].id if toss_winner_name in team_map else None

    outcome = info.get("outcome", {})
    winner_name = outcome.get("winner")
    winner_team_id = team_map[winner_name].id if winner_name in team_map else None

    match = Match(
        external_match_id=external_match_id,
        league_id=league.id,
        venue_id=venue.id,
        home_team_id=home_team.id,
        away_team_id=away_team.id,
        season=str(info.get("season", match_dt.year)),
        match_date_utc=match_dt,
        status="COMPLETED" if payload.get("innings") else "SCHEDULED",
        toss_winner_id=toss_winner_id,
        toss_decision=toss.get("decision"),
        winner_team_id=winner_team_id,
        data_source=data_source,
    )
    db.add(match)
    db.flush()

    registry: dict[str, str] = info.get("registry", {}).get("people", {})
    player_cache: dict[str, Player] = {}

    def resolve_player(name: str | None) -> Player | None:
        if not name:
            return None
        if name not in player_cache:
            player_cache[name] = _get_or_create_player(db, name, registry, data_source)
        return player_cache[name]

    # Pre-register squad players if provided in info.players
    for squad in info.get("players", {}).values():
        for pname in squad:
            resolve_player(pname)

    deliveries_inserted = 0
    delivery_dicts: list[dict[str, Any]] = []
    player_stats: dict[int, dict[str, int]] = {}

    def ensure_stat(pid: int) -> dict[str, int]:
        if pid not in player_stats:
            player_stats[pid] = {
                "batting_position": 0,
                "runs_scored": 0,
                "balls_faced": 0,
                "fours": 0,
                "sixes": 0,
                "balls_bowled": 0,
                "runs_conceded": 0,
                "wickets_taken": 0,
                "catches": 0,
                "stumpings": 0,
                "run_outs": 0,
            }
        return player_stats[pid]

    for inn_idx, inn in enumerate(payload.get("innings", []), start=1):
        batting_team_name = inn.get("team")
        batting_team = team_map.get(batting_team_name) or home_team
        bowling_team = away_team if batting_team.id == home_team.id else home_team
        batting_order_counter = 0
        seen_batters: set[int] = set()

        for over_obj in inn.get("overs", []):
            over_num = int(over_obj.get("over", 0))
            for ball_idx, delivery in enumerate(over_obj.get("deliveries", []), start=1):
                batter = resolve_player(delivery.get("batter"))
                non_striker = resolve_player(delivery.get("non_striker"))
                bowler = resolve_player(delivery.get("bowler"))
                if not batter or not bowler:
                    continue

                if batter.id not in seen_batters:
                    seen_batters.add(batter.id)
                    batting_order_counter += 1
                    ensure_stat(batter.id)["batting_position"] = batting_order_counter

                runs = delivery.get("runs", {})
                runs_batter = int(runs.get("batter", 0))
                runs_extras = int(runs.get("extras", 0))
                extras_dict = delivery.get("extras", {})
                extra_type = next(iter(extras_dict.keys()), None) if extras_dict else None

                wickets = delivery.get("wickets", [])
                wicket_kind = None
                dismissed_player = None
                fielder = None
                if wickets:
                    w = wickets[0]
                    wicket_kind = w.get("kind")
                    dismissed_player = resolve_player(w.get("player_out"))
                    fielders = w.get("fielders", [])
                    if fielders:
                        fielder = resolve_player(fielders[0].get("name"))

                delivery_dicts.append(
                    {
                        "match_id": match.id,
                        "innings": inn_idx,
                        "over_number": over_num,
                        "ball_number": ball_idx,
                        "batting_team_id": batting_team.id,
                        "bowling_team_id": bowling_team.id,
                        "batter_id": batter.id,
                        "non_striker_id": non_striker.id if non_striker else None,
                        "bowler_id": bowler.id,
                        "runs_off_bat": runs_batter,
                        "extras": runs_extras,
                        "extra_type": extra_type,
                        "wicket_kind": wicket_kind,
                        "dismissed_player_id": dismissed_player.id if dismissed_player else None,
                        "fielder_id": fielder.id if fielder else None,
                        "data_source": data_source,
                    }
                )
                deliveries_inserted += 1

                # Aggregate processed stats
                b_stat = ensure_stat(batter.id)
                b_stat["runs_scored"] += runs_batter
                if extra_type != "wides":
                    b_stat["balls_faced"] += 1
                if runs_batter == 4:
                    b_stat["fours"] += 1
                elif runs_batter == 6:
                    b_stat["sixes"] += 1

                bw_stat = ensure_stat(bowler.id)
                if extra_type not in ("wides", "noballs"):
                    bw_stat["balls_bowled"] += 1
                if extra_type not in ("byes", "legbyes"):
                    bw_stat["runs_conceded"] += runs_batter + runs_extras

                if wicket_kind and wicket_kind != "run out":
                    bw_stat["wickets_taken"] += 1
                if fielder:
                    f_stat = ensure_stat(fielder.id)
                    if wicket_kind == "caught":
                        f_stat["catches"] += 1
                    elif wicket_kind == "stumped":
                        f_stat["stumpings"] += 1
                    elif wicket_kind == "run out":
                        f_stat["run_outs"] += 1

    if delivery_dicts:
        db.execute(insert(RawDelivery), delivery_dicts)

    stat_dicts = [
        {
            "match_id": match.id,
            "player_id": pid,
            "feature_version": "v1",
            "cutoff_timestamp": match_dt,
            "batting_position": st["batting_position"] or None,
            "runs_scored": st["runs_scored"],
            "balls_faced": st["balls_faced"],
            "fours": st["fours"],
            "sixes": st["sixes"],
            "balls_bowled": st["balls_bowled"],
            "runs_conceded": st["runs_conceded"],
            "wickets_taken": st["wickets_taken"],
            "catches": st["catches"],
            "stumpings": st["stumpings"],
            "run_outs": st["run_outs"],
            "data_source": data_source,
        }
        for pid, st in player_stats.items()
    ]
    if stat_dicts:
        db.execute(insert(ProcessedPlayerMatchStat), stat_dicts)

    _recompute_pitch_profile(db, venue.id, data_source)
    db.commit()

    return {
        "status": "ingested",
        "match_id": match.id,
        "external_match_id": external_match_id,
        "league_code": league.code,
        "deliveries_inserted": deliveries_inserted,
        "players_indexed": len(player_cache),
    }
