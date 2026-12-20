"""Predicted vs. Confirmed Playing XI & IPL Impact Player management."""

from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.models import Match, Player, PlayingXIEntry, ProcessedPlayerMatchStat, RawDelivery, Team


def generate_predicted_xi(db: Session, match_id: int) -> list[PlayingXIEntry]:
    """Predict Playing XI probabilities strictly from pre-match deliveries/stats."""
    match = db.get(Match, match_id)
    if not match:
        raise ValueError("Match not found")

    # Remove prior PREDICTED entries for idempotency
    db.execute(
        delete(PlayingXIEntry).where(
            PlayingXIEntry.match_id == match_id,
            PlayingXIEntry.xi_status == "PREDICTED",
        )
    )

    entries: list[PlayingXIEntry] = []
    assigned_players: set[int] = set()
    for team_id in (match.home_team_id, match.away_team_id):
        # Find players who appeared for this team in matches strictly before match_date_utc
        prior_match_ids = list(
            db.scalars(
                select(Match.id).where(
                    Match.match_date_utc <= match.match_date_utc,
                    Match.league_id == match.league_id,
                    (Match.home_team_id == team_id) | (Match.away_team_id == team_id),
                )
            )
        )
        if not prior_match_ids:
            prior_match_ids = list(
                db.scalars(
                    select(Match.id).where(
                        Match.match_date_utc <= match.match_date_utc,
                        (Match.home_team_id == team_id) | (Match.away_team_id == team_id),
                    )
                )
            )
        player_counts: dict[int, int] = {}
        if prior_match_ids:
            dels = list(
                db.scalars(
                    select(RawDelivery).where(
                        RawDelivery.match_id.in_(prior_match_ids),
                        (RawDelivery.batting_team_id == team_id) | (RawDelivery.bowling_team_id == team_id),
                    )
                )
            )
            seen_per_match: dict[int, set[int]] = {}
            for d in dels:
                s = seen_per_match.setdefault(d.match_id, set())
                if d.batting_team_id == team_id:
                    s.add(d.batter_id)
                    if d.non_striker_id:
                        s.add(d.non_striker_id)
                if d.bowling_team_id == team_id:
                    s.add(d.bowler_id)
            for pids in seen_per_match.values():
                for pid in pids:
                    player_counts[pid] = player_counts.get(pid, 0) + 1

        ranked = [
            (pid, cnt)
            for pid, cnt in sorted(player_counts.items(), key=lambda x: x[1], reverse=True)
            if pid not in assigned_players
        ][:12]
        total_m = max(len(prior_match_ids), 1)
        for idx, (pid, appearances) in enumerate(ranked, start=1):
            assigned_players.add(pid)
            prob = round(min(0.98, max(0.55, appearances / total_m)), 2)
            stat = db.scalar(
                select(ProcessedPlayerMatchStat)
                .where(ProcessedPlayerMatchStat.player_id == pid)
                .order_by(ProcessedPlayerMatchStat.id.desc())
                .limit(1)
            )
            entry = PlayingXIEntry(
                match_id=match_id,
                team_id=team_id,
                player_id=pid,
                xi_status="PREDICTED",
                xi_probability=prob,
                is_impact_player=(idx == 12),
                expected_batting_order=stat.batting_position if stat and stat.batting_position else idx,
                data_source="xi_predictor_v1",
            )
            db.add(entry)
            entries.append(entry)

    db.commit()
    return entries


def save_confirmed_xi(
    db: Session,
    match_id: int,
    players_payload: list[dict[str, Any]],
) -> list[PlayingXIEntry]:
    """Store official post-toss Confirmed Playing XI & Impact Player designations."""
    match = db.get(Match, match_id)
    if not match:
        raise ValueError("Match not found")

    db.execute(
        delete(PlayingXIEntry).where(
            PlayingXIEntry.match_id == match_id,
            PlayingXIEntry.xi_status == "CONFIRMED",
        )
    )

    entries: list[PlayingXIEntry] = []
    for item in players_payload:
        entry = PlayingXIEntry(
            match_id=match_id,
            team_id=item["team_id"],
            player_id=item["player_id"],
            xi_status="CONFIRMED",
            xi_probability=1.0,
            is_impact_player=bool(item.get("is_impact_player", False)),
            expected_batting_order=item.get("expected_batting_order"),
            data_source="confirmed_toss_xi",
        )
        db.add(entry)
        entries.append(entry)

    db.commit()
    return entries


def get_match_xi(db: Session, match_id: int) -> dict[str, list[dict[str, Any]]]:
    """Return both PREDICTED and CONFIRMED Playing XI entries enriched with player/team names."""
    rows = list(
        db.scalars(
            select(PlayingXIEntry)
            .where(PlayingXIEntry.match_id == match_id)
            .order_by(PlayingXIEntry.team_id.asc(), PlayingXIEntry.expected_batting_order.asc())
        )
    )
    players = {p.id: p for p in db.scalars(select(Player))}
    teams = {t.id: t.name for t in db.scalars(select(Team))}

    result: dict[str, list[dict[str, Any]]] = {"predicted": [], "confirmed": []}
    for r in rows:
        p = players.get(r.player_id)
        item = {
            "id": r.id,
            "player_id": r.player_id,
            "player_name": p.full_name if p else "Unknown",
            "primary_role": p.primary_role if p else "BAT",
            "team_id": r.team_id,
            "team_name": teams.get(r.team_id, "Unknown"),
            "xi_status": r.xi_status,
            "xi_probability": r.xi_probability,
            "is_impact_player": r.is_impact_player,
            "expected_batting_order": r.expected_batting_order,
        }
        if r.xi_status == "CONFIRMED":
            result["confirmed"].append(item)
        else:
            result["predicted"].append(item)
    return result
