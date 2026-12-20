"""Automatic player role inference (WK / BAT / AR / BOWL) from historical match stats."""

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Player, ProcessedPlayerMatchStat


def infer_and_update_player_roles(db: Session) -> dict[str, Any]:
    """Classify players into WK, BOWL, AR, or BAT from empirical match history."""
    agg_rows = db.execute(
        select(
            ProcessedPlayerMatchStat.player_id,
            func.count(ProcessedPlayerMatchStat.id).label("matches"),
            func.sum(ProcessedPlayerMatchStat.stumpings).label("stumpings"),
            func.avg(ProcessedPlayerMatchStat.catches).label("avg_catches"),
            func.avg(ProcessedPlayerMatchStat.balls_bowled).label("avg_balls_bowled"),
            func.avg(ProcessedPlayerMatchStat.batting_position).label("avg_bat_pos"),
        ).group_by(ProcessedPlayerMatchStat.player_id)
    ).all()

    role_map: dict[int, str] = {}
    counts = {"WK": 0, "BOWL": 0, "AR": 0, "BAT": 0}
    for row in agg_rows:
        stumpings = int(row.stumpings or 0)
        avg_catches = float(row.avg_catches or 0.0)
        avg_bb = float(row.avg_balls_bowled or 0.0)
        avg_pos = float(row.avg_bat_pos) if row.avg_bat_pos is not None else None

        if stumpings > 0 or (avg_catches >= 0.75 and avg_bb < 2.0):
            role = "WK"
        elif avg_bb >= 12.0 and (avg_pos is None or avg_pos >= 6.8):
            role = "BOWL"
        elif avg_bb >= 6.0 and avg_pos is not None and avg_pos < 6.8:
            role = "AR"
        else:
            role = "BAT"

        role_map[row.player_id] = role
        counts[role] += 1

    players = list(db.scalars(select(Player).where(Player.id.in_(list(role_map.keys()))))) if role_map else []
    updated = 0
    for p in players:
        new_role = role_map[p.id]
        if p.primary_role != new_role:
            p.primary_role = new_role
            updated += 1

    db.commit()
    return {"players_evaluated": len(role_map), "roles_updated": updated, "distribution": counts}
