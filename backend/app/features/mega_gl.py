"""All-in-one Mega GL Matchday Cockpit: venue last-10, toss, weather, player venue/opp splits, XI-H2H & patterns."""

from datetime import datetime, timezone
import json
import re
from typing import Any
import uuid

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.models import (
    League,
    Match,
    PitchProfile,
    Player,
    PlayingXIEntry,
    ProcessedPlayerMatchStat,
    RawDelivery,
    Team,
    Venue,
    WeatherObservation,
)
from app.features.playing_xi import generate_predicted_xi


def _compute_split(rows: list[ProcessedPlayerMatchStat]) -> dict[str, Any]:
    if not rows:
        return {
            "matches": 0,
            "runs": 0,
            "avg": None,
            "sr": None,
            "wickets": 0,
            "econ": None,
        }
    runs = sum(r.runs_scored for r in rows)
    bf = sum(r.balls_faced for r in rows)
    wkts = sum(r.wickets_taken for r in rows)
    bb = sum(r.balls_bowled for r in rows)
    rc = sum(r.runs_conceded for r in rows)
    return {
        "matches": len(rows),
        "runs": runs,
        "avg": round(runs / len(rows), 1),
        "sr": round((runs / bf) * 100, 1) if bf > 0 else None,
        "wickets": wkts,
        "econ": round((rc / bb) * 6, 2) if bb > 0 else None,
    }


def build_mega_gl_brief(db: Session, match_id: int) -> dict[str, Any]:
    """Assemble Matchday Cockpit: pitch/toss/weather, venue last-10, player venue/opp splits, XI-H2H & patterns."""
    match = db.get(Match, match_id)
    if not match:
        raise ValueError("Match not found")

    league = db.get(League, match.league_id)
    venue = db.get(Venue, match.venue_id) if match.venue_id else None
    teams_map = {t.id: t for t in db.scalars(select(Team))}
    home_team = teams_map.get(match.home_team_id)
    away_team = teams_map.get(match.away_team_id)

    # Ensure Playing XI
    xi_rows = list(
        db.scalars(
            select(PlayingXIEntry)
            .where(PlayingXIEntry.match_id == match_id, PlayingXIEntry.xi_status == "CONFIRMED")
            .order_by(PlayingXIEntry.team_id.asc(), PlayingXIEntry.expected_batting_order.asc())
        )
    )
    xi_mode = "CONFIRMED"
    if not xi_rows:
        xi_mode = "PREDICTED"
        xi_rows = list(
            db.scalars(
                select(PlayingXIEntry)
                .where(PlayingXIEntry.match_id == match_id, PlayingXIEntry.xi_status == "PREDICTED")
                .order_by(PlayingXIEntry.team_id.asc(), PlayingXIEntry.expected_batting_order.asc())
            )
        )
        if not xi_rows:
            generate_predicted_xi(db, match_id)
            xi_rows = list(
                db.scalars(
                    select(PlayingXIEntry)
                    .where(PlayingXIEntry.match_id == match_id, PlayingXIEntry.xi_status == "PREDICTED")
                    .order_by(PlayingXIEntry.team_id.asc(), PlayingXIEntry.expected_batting_order.asc())
                )
            )

    player_map = {p.id: p for p in db.scalars(select(Player))}
    home_xi_ids: list[int] = []
    away_xi_ids: list[int] = []
    all_xi_ids: list[int] = []
    for r in xi_rows:
        if r.player_id not in player_map:
            continue
        all_xi_ids.append(r.player_id)
        if r.team_id == match.home_team_id:
            home_xi_ids.append(r.player_id)
        else:
            away_xi_ids.append(r.player_id)

    # Preload player stats strictly < match.match_date_utc for all XI players
    prior_stats = (
        list(
            db.execute(
                select(ProcessedPlayerMatchStat, Match)
                .join(Match, ProcessedPlayerMatchStat.match_id == Match.id)
                .where(
                    ProcessedPlayerMatchStat.player_id.in_(all_xi_ids),
                    Match.match_date_utc < match.match_date_utc,
                )
                .order_by(Match.match_date_utc.desc())
            ).all()
        )
        if all_xi_ids
        else []
    )

    stats_by_player: dict[int, list[tuple[ProcessedPlayerMatchStat, Match]]] = {}
    for st, m in prior_stats:
        stats_by_player.setdefault(st.player_id, []).append((st, m))

    xi_cards: list[dict[str, Any]] = []
    for r in xi_rows:
        p = player_map.get(r.player_id)
        if not p:
            continue
        side = "HOME" if r.team_id == match.home_team_id else "AWAY"
        opp_team_id = match.away_team_id if side == "HOME" else match.home_team_id
        p_hist = stats_by_player.get(p.id, [])
        venue_rows = [s for s, m in p_hist if match.venue_id and m.venue_id == match.venue_id]
        opp_rows = [
            s
            for s, m in p_hist
            if m.home_team_id == opp_team_id or m.away_team_id == opp_team_id
        ]
        recent10_rows = [s for s, _ in p_hist[:10]]

        xi_cards.append(
            {
                "player_id": p.id,
                "stable_player_id": p.stable_player_id,
                "player_name": p.full_name,
                "primary_role": p.primary_role,
                "image_url": p.image_url,
                "team_id": r.team_id,
                "team_name": home_team.name if side == "HOME" else (away_team.name if away_team else "Away"),
                "team_side": side,
                "xi_probability": r.xi_probability,
                "is_impact_player": r.is_impact_player,
                "expected_batting_order": r.expected_batting_order,
                "venue_stats": _compute_split(venue_rows),
                "opposition_stats": _compute_split(opp_rows),
                "recent10_stats": _compute_split(recent10_rows),
            }
        )

    # Venue & Pitch Favorites + Last 10 Matches at Venue + Toss Factor
    pitch = db.scalar(select(PitchProfile).where(PitchProfile.venue_id == match.venue_id)) if match.venue_id else None
    venue_matches = (
        list(
            db.scalars(
                select(Match)
                .where(
                    Match.venue_id == match.venue_id,
                    Match.match_date_utc < match.match_date_utc,
                    Match.status == "COMPLETED",
                )
                .order_by(Match.match_date_utc.desc())
            )
        )
        if match.venue_id
        else []
    )
    venue_match_ids = [m.id for m in venue_matches]
    venue_dels = (
        list(db.scalars(select(RawDelivery).where(RawDelivery.match_id.in_(venue_match_ids))))
        if venue_match_ids
        else []
    )

    # Per-match innings totals for Last 10 Matches at Venue & Toss analysis
    inn_totals: dict[tuple[int, int], dict[str, Any]] = {}
    for d in venue_dels:
        key = (d.match_id, d.innings)
        entry = inn_totals.setdefault(key, {"runs": 0, "wkts": 0, "team_id": d.batting_team_id})
        entry["runs"] += d.runs_off_bat + d.extras
        if d.wicket_kind is not None:
            entry["wkts"] += 1

    toss_field_count = sum(1 for m in venue_matches if m.toss_decision == "field")
    toss_bat_count = sum(1 for m in venue_matches if m.toss_decision == "bat")
    chase_wins = 0
    bat_first_wins = 0
    venue_last_10: list[dict[str, Any]] = []

    for m in venue_matches:
        inn1 = inn_totals.get((m.id, 1), {"runs": 0, "wkts": 0, "team_id": m.home_team_id})
        inn2 = inn_totals.get((m.id, 2), {"runs": 0, "wkts": 0, "team_id": m.away_team_id})
        if m.winner_team_id is not None:
            if m.winner_team_id == inn2["team_id"]:
                chase_wins += 1
            elif m.winner_team_id == inn1["team_id"]:
                bat_first_wins += 1

        if len(venue_last_10) < 10:
            ht = teams_map.get(m.home_team_id)
            at = teams_map.get(m.away_team_id)
            wt = teams_map.get(m.winner_team_id) if m.winner_team_id else None
            tw = teams_map.get(m.toss_winner_id) if m.toss_winner_id else None
            venue_last_10.append(
                {
                    "match_id": m.id,
                    "date": m.match_date_utc.date().isoformat(),
                    "fixture": f"{ht.code if ht else 'H'} vs {at.code if at else 'A'}",
                    "inn1_score": f"{inn1['runs']}/{inn1['wkts']}",
                    "inn2_score": f"{inn2['runs']}/{inn2['wkts']}",
                    "toss": f"{tw.code if tw else '—'} ({m.toss_decision or '—'})",
                    "winner": wt.code if wt else "—",
                }
            )

    phase_stats: dict[str, dict[str, Any]] = {}
    for label, pred in (
        ("powerplay", lambda o: 0 <= o <= 5),
        ("middle", lambda o: 6 <= o <= 14),
        ("death", lambda o: o >= 15),
    ):
        p_dels = [d for d in venue_dels if pred(d.over_number)]
        cnt = len(p_dels)
        runs = sum(d.runs_off_bat + d.extras for d in p_dels)
        wkts = sum(1 for d in p_dels if d.wicket_kind is not None)
        phase_stats[label] = {
            "deliveries": cnt,
            "run_rate": round((runs / cnt) * 6, 2) if cnt > 0 else None,
            "wickets_per_match": round(wkts / max(len(venue_match_ids), 1), 2) if cnt > 0 else None,
        }

    # Weather Favorites
    weather_obs = (
        db.scalar(
            select(WeatherObservation)
            .where(WeatherObservation.venue_id == match.venue_id)
            .order_by(WeatherObservation.observed_at_utc.desc())
            .limit(1)
        )
        if match.venue_id
        else None
    )
    dew_pt = weather_obs.dew_point_c if weather_obs else None
    dew_risk = (
        "HIGH"
        if dew_pt is not None and dew_pt >= 20.0
        else "MODERATE"
        if dew_pt is not None and dew_pt >= 15.0
        else "LOW"
        if dew_pt is not None
        else "UNKNOWN"
    )

    # Playing XI-Scoped Head-to-Head
    xi_h2h: list[dict[str, Any]] = []
    if home_xi_ids and away_xi_ids:
        prior_dels = list(
            db.scalars(
                select(RawDelivery)
                .join(Match, RawDelivery.match_id == Match.id)
                .where(
                    Match.match_date_utc < match.match_date_utc,
                    (
                        (RawDelivery.batter_id.in_(home_xi_ids) & RawDelivery.bowler_id.in_(away_xi_ids))
                        | (RawDelivery.batter_id.in_(away_xi_ids) & RawDelivery.bowler_id.in_(home_xi_ids))
                    ),
                )
            )
        )
        pair_map: dict[tuple[int, int], dict[str, int]] = {}
        for d in prior_dels:
            key = (d.batter_id, d.bowler_id)
            st = pair_map.setdefault(key, {"balls": 0, "runs": 0, "dismissals": 0, "dots": 0})
            if d.extra_type != "wides":
                st["balls"] += 1
            st["runs"] += d.runs_off_bat
            if d.runs_off_bat == 0 and d.extras == 0:
                st["dots"] += 1
            if d.wicket_kind and d.wicket_kind != "run out":
                st["dismissals"] += 1

        for (b_id, bw_id), st in sorted(
            pair_map.items(), key=lambda item: (item[1]["dismissals"], item[1]["balls"]), reverse=True
        )[:25]:
            b_player = player_map.get(b_id)
            bw_player = player_map.get(bw_id)
            if not b_player or not bw_player:
                continue
            balls = st["balls"]
            xi_h2h.append(
                {
                    "batter_id": b_id,
                    "batter_name": b_player.full_name,
                    "bowler_id": bw_id,
                    "bowler_name": bw_player.full_name,
                    "balls": balls,
                    "runs": st["runs"],
                    "dismissals": st["dismissals"],
                    "strike_rate": round((st["runs"] / balls) * 100, 1) if balls > 0 else 0.0,
                    "dot_pct": round((st["dots"] / balls) * 100, 1) if balls > 0 else 0.0,
                }
            )

    patterns: list[dict[str, str]] = []
    for m in xi_h2h:
        if m["dismissals"] >= 2 and m["balls"] <= 36:
            patterns.append(
                {
                    "category": "BUNNY_MATCHUP",
                    "severity": "HIGH",
                    "insight": f"{m['bowler_name']} has dismissed {m['batter_name']} {m['dismissals']} times in {m['balls']} balls (SR {m['strike_rate']}).",
                }
            )
        elif m["balls"] >= 12 and m["strike_rate"] >= 150.0 and m["dismissals"] == 0:
            patterns.append(
                {
                    "category": "DOMINANT_BATTER",
                    "severity": "MEDIUM",
                    "insight": f"{m['batter_name']} dominates {m['bowler_name']} at SR {m['strike_rate']} ({m['runs']} runs off {m['balls']} balls, 0 outs).",
                }
            )

    decided = chase_wins + bat_first_wins
    chase_pct = round((chase_wins / decided) * 100, 1) if decided > 0 else None
    if chase_pct is not None and len(venue_matches) >= 3:
        side_fav = "Chasing" if chase_pct >= 55 else "Defending" if chase_pct <= 45 else "Balanced"
        patterns.append(
            {
                "category": "TOSS_VENUE_BIAS",
                "severity": "HIGH" if abs(chase_pct - 50) >= 10 else "LOW",
                "insight": f"{venue.name if venue else 'Venue'}: Chasing won {chase_wins}/{decided} ({chase_pct}%) — {side_fav} lean.",
            }
        )

    if dew_risk == "HIGH":
        patterns.append(
            {
                "category": "DEW_ALERT",
                "severity": "HIGH",
                "insight": f"Dew point is {dew_pt}°C (HIGH) — 2nd-innings batting & chasing advantage likely.",
            }
        )

    toss_winner_team = teams_map.get(match.toss_winner_id) if match.toss_winner_id else None

    return {
        "match": {
            "id": match.id,
            "external_match_id": match.external_match_id,
            "league_code": league.code if league else "IPL",
            "season": match.season,
            "match_date_utc": match.match_date_utc.isoformat(),
            "status": match.status,
            "home_team": home_team.name if home_team else "Home",
            "away_team": away_team.name if away_team else "Away",
            "venue_id": venue.id if venue else None,
            "venue_name": venue.name if venue else "TBD",
            "toss_winner": toss_winner_team.name if toss_winner_team else None,
            "toss_decision": match.toss_decision,
        },
        "xi_mode": xi_mode,
        "playing_xi": xi_cards,
        "venue_favorites": {
            "sample_matches": len(venue_matches),
            "avg_first_innings_score": pitch.avg_first_innings_score if pitch else None,
            "dew_chasing_bias": pitch.dew_chasing_bias if pitch else None,
            "phases": phase_stats,
        },
        "toss_factor": {
            "venue_matches": len(venue_matches),
            "chose_field": toss_field_count,
            "chose_bat": toss_bat_count,
            "chase_wins": chase_wins,
            "bat_first_wins": bat_first_wins,
            "chase_win_pct": chase_pct,
        },
        "venue_last_10": venue_last_10,
        "weather_favorites": {
            "temperature_c": weather_obs.temperature_c if weather_obs else None,
            "humidity_pct": weather_obs.humidity_pct if weather_obs else None,
            "dew_point_c": dew_pt,
            "wind_speed_kmh": weather_obs.wind_speed_kmh if weather_obs else None,
            "dew_risk": dew_risk,
        },
        "xi_head_to_head": xi_h2h,
        "past_patterns": patterns[:10],
    }


def schedule_today_match(
    db: Session,
    league_code: str,
    home_team_id: int,
    away_team_id: int,
    venue_id: int | None,
    home_player_ids: list[int],
    away_player_ids: list[int],
) -> Match:
    """Create a scheduled 'Match Today' fixture with initial Playing XI entries."""
    league = db.scalar(select(League).where(League.code == league_code.upper()))
    if not league:
        raise ValueError(f"League '{league_code}' not found")

    now_utc = datetime.now(timezone.utc)
    ext_id = f"today_{league.code.lower()}_{uuid.uuid4().hex[:8]}"
    match = Match(
        external_match_id=ext_id,
        league_id=league.id,
        venue_id=venue_id,
        home_team_id=home_team_id,
        away_team_id=away_team_id,
        season=str(now_utc.year),
        match_date_utc=now_utc,
        status="SCHEDULED",
        data_source="matchday_scheduler",
    )
    db.add(match)
    db.flush()

    for order, pid in enumerate(home_player_ids[:11], start=1):
        db.add(
            PlayingXIEntry(
                match_id=match.id,
                team_id=home_team_id,
                player_id=pid,
                xi_status="PREDICTED",
                xi_probability=0.95,
                is_impact_player=False,
                expected_batting_order=order,
                data_source="matchday_scheduler",
            )
        )
    for order, pid in enumerate(away_player_ids[:11], start=1):
        db.add(
            PlayingXIEntry(
                match_id=match.id,
                team_id=away_team_id,
                player_id=pid,
                xi_status="PREDICTED",
                xi_probability=0.95,
                is_impact_player=False,
                expected_batting_order=order,
                data_source="matchday_scheduler",
            )
        )
    db.commit()
    db.refresh(match)
    return match


PLACEHOLDER_TOKENS = {"player 1", "player 2", "...11 names", "match venue", "home team", "away team"}

INTERNATIONAL_TEAMS = {
    "india", "sri lanka", "pakistan", "england", "australia", "new zealand",
    "south africa", "west indies", "bangladesh", "afghanistan", "zimbabwe",
    "ireland", "netherlands", "scotland", "nepal", "usa", "japan",
}


def _is_placeholder(val: str) -> bool:
    v = val.strip().lower()
    return not v or v in PLACEHOLDER_TOKENS or v.startswith("player ") and v[7:].isdigit()


CRICSHEET_NAME_ALIASES: dict[str, str] = {
    "rohit sharma": "rg sharma",
    "virat kohli": "v kohli",
    "ravindra jadeja": "ra jadeja",
    "jasprit bumrah": "jj bumrah",
    "nitish kumar reddy": "nithish kumar reddy",
    "nitish reddy": "nithish kumar reddy",
    "kusal mendis": "bkg mendis",
    "avishka fernando": "wia fernando",
    "pathum nissanka": "p nissanka",
    "dasun shanaka": "md shanaka",
    "asitha fernando": "am fernando",
    "dilshan madushanka": "d madushanka",
    "dushmantha chameera": "pvd chameera",
    "dunith wellalage": "dn wellalage",
    "janith liyanage": "j liyanage",
    "wanindu hasaranga": "pwh de silva",
    "pavan rathnayake": "p rathnayake",
    "kamindu mendis": "phkd mendis",
    "maheesh theekshana": "m theekshana",
}


def _strip_role_tags(raw_name: str) -> str:
    """Remove '(captain)', '(wk)', etc. from pasted player names."""
    return re.sub(r"\s*\([^)]*\)", "", raw_name).strip()


def _match_existing_player(raw_name: str, all_players: list[Player]) -> Player | None:
    """Match 'First Last' (e.g. 'Virat Kohli', 'Avishka Fernando') to Cricsheet initials."""
    cleaned = _strip_role_tags(raw_name).rstrip(".")
    lowered = cleaned.lower()

    # Prefer real Cricsheet players over manual placeholder rows
    ordered_players = sorted(
        all_players,
        key=lambda p: (1 if (p.stable_player_id or "").startswith("manual:") else 0, p.id),
    )

    alias_target = CRICSHEET_NAME_ALIASES.get(lowered)
    if alias_target:
        for p in ordered_players:
            if p.full_name.lower() == alias_target:
                return p

    for p in ordered_players:
        if p.full_name.lower().rstrip(".") == lowered:
            return p
    for p in ordered_players:
        p_low = p.full_name.lower().rstrip(".")
        if not (p.stable_player_id or "").startswith("manual:") and (lowered in p_low or p_low in lowered):
            return p

    tokens = [t for t in re.split(r"\s+", lowered) if t]
    if len(tokens) >= 2:
        first_init = tokens[0][0]
        last_name = tokens[-1]
        for p in ordered_players:
            p_tokens = [t for t in re.split(r"\s+", p.full_name.lower().rstrip(".")) if t]
            if len(p_tokens) >= 2 and p_tokens[-1] == last_name and p_tokens[0].startswith(first_init):
                return p

    return None


def paste_confirmed_xi_by_names(
    db: Session,
    match_id: int,
    home_names: list[str],
    away_names: list[str],
) -> dict[str, Any]:
    """Match pasted player names (case-insensitive) to DB players and store Confirmed XI."""
    match = db.get(Match, match_id)
    if not match:
        raise ValueError("Match not found")

    all_players = list(db.scalars(select(Player)))

    def resolve_or_create(raw_name: str, order: int = 1) -> Player:
        cleaned = _strip_role_tags(raw_name).rstrip(".")
        if _is_placeholder(cleaned):
            raise ValueError(
                "Placeholder name detected (e.g. 'Player 1'). Paste LMArena's actual JSON reply with real player names."
            )
        matched = _match_existing_player(cleaned, all_players)
        if matched:
            return matched
        lowered_raw = raw_name.lower()
        inferred_role = "BAT"
        if "wicketkeeper" in lowered_raw or "(wk)" in lowered_raw:
            inferred_role = "WK"
        elif "hasaranga" in lowered_raw:
            inferred_role = "AR"
        elif order >= 8:
            inferred_role = "BOWL"
        stable_id = f"manual:{cleaned.lower().replace(' ', '_')}"
        new_p = Player(
            stable_player_id=stable_id,
            full_name=cleaned,
            primary_role=inferred_role,
            data_source="manual_paste_xi",
        )
        db.add(new_p)
        db.flush()
        all_players.append(new_p)
        return new_p

    db.execute(
        delete(PlayingXIEntry).where(
            PlayingXIEntry.match_id == match_id,
            PlayingXIEntry.xi_status == "CONFIRMED",
        )
    )

    inserted = 0
    seen_pids: set[int] = set()
    for team_id, names in ((match.home_team_id, home_names), (match.away_team_id, away_names)):
        for order, name in enumerate(names[:11], start=1):
            if not name.strip():
                continue
            p = resolve_or_create(name, order)
            if p.id in seen_pids:
                continue
            seen_pids.add(p.id)
            db.add(
                PlayingXIEntry(
                    match_id=match_id,
                    team_id=team_id,
                    player_id=p.id,
                    xi_status="CONFIRMED",
                    xi_probability=1.0,
                    is_impact_player=False,
                    expected_batting_order=order,
                    data_source="manual_paste_xi",
                )
            )
            inserted += 1

    db.commit()
    return {"match_id": match_id, "confirmed_players_saved": inserted}


def _find_team_matches_in_query(query_lower: str, teams: list[Team]) -> list[Team]:
    found: list[Team] = []
    compact_q = query_lower.replace(" ", "")
    for t in teams:
        if (
            t.name.lower() in query_lower
            or t.name.lower().replace(" ", "") in compact_q
            or re.search(rf"\b{re.escape(t.code.lower())}\b", query_lower)
        ):
            if t not in found:
                found.append(t)
    return found


def smart_matchday_search(db: Session, query: str) -> dict[str, Any]:
    """Parse a natural-language match query against DB teams, venues, and leagues."""
    q = query.strip()
    ql = q.lower()
    teams = list(db.scalars(select(Team).order_by(Team.name.asc())))
    venues = list(db.scalars(select(Venue).order_by(Venue.name.asc())))

    matched_teams = _find_team_matches_in_query(ql, teams)
    matched_venue = next(
        (
            v
            for v in venues
            if v.name.lower() in ql or (v.city and v.city.lower() in ql)
        ),
        None,
    )

    league_code = "IPL"
    if "odi" in ql:
        league_code = "ODI"
    elif "t20i" in ql or "international" in ql:
        league_code = "T20I"
    elif "bbl" in ql:
        league_code = "BBL"
    elif "hundred" in ql:
        league_code = "THE_HUNDRED"
    elif "psl" in ql:
        league_code = "PSL"
    elif "sa20" in ql:
        league_code = "SA20"
    elif "ipl" not in ql and (
        any(t.name.lower() in INTERNATIONAL_TEAMS for t in matched_teams)
        or any(c.replace(" ", "") in ql.replace(" ", "") for c in INTERNATIONAL_TEAMS)
    ):
        league_code = "T20I"

    existing_matches: list[dict[str, Any]] = []
    if len(matched_teams) >= 2:
        t1, t2 = matched_teams[0], matched_teams[1]
        m_rows = list(
            db.scalars(
                select(Match)
                .where(
                    ((Match.home_team_id == t1.id) & (Match.away_team_id == t2.id))
                    | ((Match.home_team_id == t2.id) & (Match.away_team_id == t1.id))
                )
                .order_by(Match.match_date_utc.desc())
                .limit(5)
            )
        )
        existing_matches = [
            {"id": m.id, "external_match_id": m.external_match_id, "season": m.season, "status": m.status}
            for m in m_rows
        ]

    home_name = matched_teams[0].name if len(matched_teams) >= 1 else "Home Team"
    away_name = matched_teams[1].name if len(matched_teams) >= 2 else "Away Team"
    venue_name = matched_venue.name if matched_venue else "Match Venue"

    lmarena_prompt = (
        f"Provide the confirmed or latest probable Playing XI, stadium/venue, toss, pitch report, and weather for '{q or f'{home_name} vs {away_name}'}'. "
        "Return ONLY valid JSON with no extra text using this exact schema:\n"
        '{\n'
        f'  "league_code": "{league_code}",\n'
        f'  "home_team": "{home_name}",\n'
        f'  "away_team": "{away_name}",\n'
        f'  "venue": "{venue_name}",\n'
        '  "city": "City Name",\n'
        '  "toss_winner": null,\n'
        '  "toss_decision": null,\n'
        '  "pitch_report": {\n'
        '    "avg_first_innings_score": null,\n'
        '    "pace_wicket_share": null,\n'
        '    "spin_wicket_share": null,\n'
        '    "dew_chasing_bias": null,\n'
        '    "summary": "Short pitch & boundary note"\n'
        '  },\n'
        '  "weather": {\n'
        '    "temperature_c": null,\n'
        '    "humidity_pct": null,\n'
        '    "dew_point_c": null,\n'
        '    "wind_speed_kmh": null,\n'
        '    "rain_prob_pct": null\n'
        '  },\n'
        '  "home_xi": ["Player 1", "Player 2", "...11 names"],\n'
        '  "away_xi": ["Player 1", "Player 2", "...11 names"]\n'
        '}'
    )

    return {
        "query": q,
        "detected_league": league_code,
        "home_team": {"id": matched_teams[0].id, "name": matched_teams[0].name} if len(matched_teams) >= 1 else None,
        "away_team": {"id": matched_teams[1].id, "name": matched_teams[1].name} if len(matched_teams) >= 2 else None,
        "venue": {"id": matched_venue.id, "name": matched_venue.name} if matched_venue else None,
        "existing_matches": existing_matches,
        "lmarena_prompt": lmarena_prompt,
    }


def import_ai_match_brief(db: Session, raw_text: str) -> dict[str, Any]:
    """Parse JSON (including markdown-fenced JSON) from LMArena/AI and load match + Confirmed XI."""
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw_text, flags=re.DOTALL)
    json_str = fenced.group(1) if fenced else raw_text.strip()
    if not json_str.startswith("{"):
        brace_match = re.search(r"(\{.*\})", json_str, flags=re.DOTALL)
        if not brace_match:
            raise ValueError("No valid JSON object found in pasted AI response.")
        json_str = brace_match.group(1)

    data = json.loads(json_str)
    league_code = str(data.get("league_code") or "IPL").upper()
    league = db.scalar(select(League).where(League.code == league_code)) or db.scalar(
        select(League).where(League.code == "IPL")
    )
    if not league:
        raise ValueError("No leagues seeded in database.")

    def get_or_create_team(name: str) -> Team:
        cleaned = name.strip()
        t = db.scalar(select(Team).where(Team.name.ilike(cleaned)))
        if t:
            return t
        code = "".join(w[0] for w in cleaned.split() if w)[:6].upper() or cleaned[:4].upper()
        while db.scalar(select(Team).where(Team.code == code)):
            code = f"{code[:4]}{uuid.uuid4().hex[:2].upper()}"
        t = Team(code=code, name=cleaned, league_id=league.id, data_source="ai_brief_import")
        db.add(t)
        db.flush()
        return t

    home_name_raw = str(data.get("home_team") or "")
    away_name_raw = str(data.get("away_team") or "")
    if _is_placeholder(home_name_raw) or _is_placeholder(away_name_raw):
        raise ValueError(
            "Placeholder team detected ('Home Team' / 'Away Team'). Paste LMArena's actual JSON reply."
        )

    home_team = get_or_create_team(home_name_raw)
    away_team = get_or_create_team(away_name_raw)

    venue_id = None
    venue_name = data.get("venue")
    city_name = data.get("city")
    if venue_name and not _is_placeholder(str(venue_name)):
        v_clean = str(venue_name).strip()
        v = db.scalar(select(Venue).where(Venue.name.ilike(f"%{v_clean}%")))
        if not v:
            v = Venue(
                name=v_clean,
                city=str(city_name).strip() if city_name and not _is_placeholder(str(city_name)) else None,
                data_source="ai_brief_import",
            )
            db.add(v)
            db.flush()
        venue_id = v.id

    match = schedule_today_match(
        db=db,
        league_code=league.code,
        home_team_id=home_team.id,
        away_team_id=away_team.id,
        venue_id=venue_id,
        home_player_ids=[],
        away_player_ids=[],
    )

    toss_winner_name = data.get("toss_winner")
    if toss_winner_name:
        tw = str(toss_winner_name).strip().lower()
        if tw == home_team.name.lower() or tw == home_team.code.lower():
            match.toss_winner_id = home_team.id
        elif tw == away_team.name.lower() or tw == away_team.code.lower():
            match.toss_winner_id = away_team.id
    td = str(data.get("toss_decision") or "").strip().lower()
    if td in ("bat", "batting"):
        match.toss_decision = "bat"
    elif td in ("field", "bowl", "bowling", "fielding"):
        match.toss_decision = "field"

    # Persist AI-supplied PitchProfile & WeatherObservation when present
    pitch_data = data.get("pitch_report") or {}
    if venue_id and isinstance(pitch_data, dict) and any(
        pitch_data.get(k) is not None
        for k in ("avg_first_innings_score", "pace_wicket_share", "spin_wicket_share", "dew_chasing_bias")
    ):
        existing_pitch = db.scalar(select(PitchProfile).where(PitchProfile.venue_id == venue_id))
        if not existing_pitch:
            existing_pitch = PitchProfile(venue_id=venue_id, sample_matches=0, data_source="ai_brief_import")
            db.add(existing_pitch)
        if pitch_data.get("avg_first_innings_score") is not None:
            existing_pitch.avg_first_innings_score = float(pitch_data["avg_first_innings_score"])
        if pitch_data.get("pace_wicket_share") is not None:
            existing_pitch.pace_wicket_share = float(pitch_data["pace_wicket_share"])
        if pitch_data.get("spin_wicket_share") is not None:
            existing_pitch.spin_wicket_share = float(pitch_data["spin_wicket_share"])
        if pitch_data.get("dew_chasing_bias") is not None:
            existing_pitch.dew_chasing_bias = float(pitch_data["dew_chasing_bias"])

    weather_data = data.get("weather") or {}
    if venue_id and isinstance(weather_data, dict) and any(
        weather_data.get(k) is not None
        for k in ("temperature_c", "humidity_pct", "dew_point_c", "wind_speed_kmh", "rain_prob_pct")
    ):
        temp_c = float(weather_data["temperature_c"]) if weather_data.get("temperature_c") is not None else None
        hum_pct = float(weather_data["humidity_pct"]) if weather_data.get("humidity_pct") is not None else None
        dew_c = float(weather_data["dew_point_c"]) if weather_data.get("dew_point_c") is not None else None
        if dew_c is None and temp_c is not None and hum_pct is not None:
            dew_c = round(temp_c - ((100.0 - hum_pct) / 5.0), 1)
        db.add(
            WeatherObservation(
                venue_id=venue_id,
                match_id=match.id,
                observed_at_utc=datetime.now(timezone.utc),
                is_forecast=True,
                temperature_c=temp_c,
                humidity_pct=hum_pct,
                dew_point_c=dew_c,
                wind_speed_kmh=float(weather_data["wind_speed_kmh"]) if weather_data.get("wind_speed_kmh") is not None else None,
                precipitation_prob_pct=float(weather_data["rain_prob_pct"]) if weather_data.get("rain_prob_pct") is not None else None,
                data_source="ai_brief_import",
            )
        )
    db.commit()

    home_xi = [str(x) for x in data.get("home_xi", [])]
    away_xi = [str(x) for x in data.get("away_xi", [])]
    xi_res = {"confirmed_players_saved": 0}
    if home_xi or away_xi:
        xi_res = paste_confirmed_xi_by_names(db, match.id, home_xi, away_xi)

    return {
        "match_id": match.id,
        "external_match_id": match.external_match_id,
        "home_team": home_team.name,
        "away_team": away_team.name,
        "confirmed_players_saved": xi_res["confirmed_players_saved"],
    }
