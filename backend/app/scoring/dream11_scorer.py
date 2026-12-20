"""Shared Dream11 / Fantasy scoring engine with milestone, strike-rate, and economy adjustments."""

from typing import Any


def score_batting_innings(
    runs: int,
    balls: int,
    fours: int,
    sixes: int,
    out: bool,
    rules: dict[str, Any],
    is_bowler: bool = False,
) -> float:
    """Calculate batting fantasy points including milestone and strike-rate bonuses/penalties."""
    b = rules.get("batting", {})
    pts = (
        runs * float(b.get("run", 1))
        + fours * float(b.get("four", 1))
        + sixes * float(b.get("six", 2))
    )
    if runs >= 100:
        pts += float(b.get("century_bonus", 16))
    elif runs >= 50:
        pts += float(b.get("fifty_bonus", 8))
    elif runs >= 30:
        pts += float(b.get("thirty_bonus", 4))

    if out and runs == 0 and balls > 0 and not is_bowler:
        pts += float(b.get("duck", -2))

    # Strike-rate adjustment (T20 min 10 balls, ODI min 20 balls)
    min_sr_balls = int(b.get("sr_min_balls", 10))
    if balls >= min_sr_balls and not is_bowler:
        sr = (runs / balls) * 100.0
        if sr >= 170.0:
            pts += float(b.get("sr_above_170", 6))
        elif sr >= 150.0:
            pts += float(b.get("sr_150_170", 4))
        elif sr >= 130.0:
            pts += float(b.get("sr_130_150", 2))
        elif sr < 50.0:
            pts += float(b.get("sr_below_50", -6))
        elif sr < 60.0:
            pts += float(b.get("sr_50_60", -4))
        elif sr < 70.0:
            pts += float(b.get("sr_60_70", -2))

    return pts


def score_bowling_innings(
    wickets: int,
    lbw_bowled: int,
    rules: dict[str, Any],
    balls_bowled: int = 0,
    runs_conceded: int = 0,
    maidens: int = 0,
) -> float:
    """Calculate bowling fantasy points including haul, maiden, and economy adjustments."""
    bw = rules.get("bowling", {})
    pts = (
        wickets * float(bw.get("wicket", 25))
        + lbw_bowled * float(bw.get("lbw_bowled_bonus", 8))
        + maidens * float(bw.get("maiden", 12))
    )
    if wickets >= 5:
        pts += float(bw.get("five_wkt_bonus", 16))
    elif wickets >= 4:
        pts += float(bw.get("four_wkt_bonus", 8))
    elif wickets >= 3:
        pts += float(bw.get("three_wkt_bonus", 4))

    # Economy-rate adjustment (T20 min 12 balls / 2 overs, ODI min 30 balls / 5 overs)
    min_econ_balls = int(bw.get("econ_min_balls", 12))
    if balls_bowled >= min_econ_balls:
        econ = (runs_conceded / balls_bowled) * 6.0
        if econ < 5.0:
            pts += float(bw.get("econ_below_5", 6))
        elif econ < 6.0:
            pts += float(bw.get("econ_5_6", 4))
        elif econ <= 7.0:
            pts += float(bw.get("econ_6_7", 2))
        elif econ > 12.0:
            pts += float(bw.get("econ_above_12", -6))
        elif econ >= 11.0:
            pts += float(bw.get("econ_11_12", -4))
        elif econ >= 10.0:
            pts += float(bw.get("econ_10_11", -2))

    return pts
