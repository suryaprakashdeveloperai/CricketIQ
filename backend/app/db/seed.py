"""Idempotent seed helpers for supported leagues and versioned scoring rulesets."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import League, ScoringRuleset

DEFAULT_LEAGUES = [
    {
        "code": "IPL",
        "name": "Indian Premier League",
        "format_type": "T20",
        "innings_balls": 120,
        "balls_per_over": 6,
        "max_balls_per_bowler": 24,
        "powerplay_balls": 36,
        "supports_impact_player": True,
    },
    {
        "code": "T20I",
        "name": "International T20",
        "format_type": "T20",
        "innings_balls": 120,
        "balls_per_over": 6,
        "max_balls_per_bowler": 24,
        "powerplay_balls": 36,
        "supports_impact_player": False,
    },
    {
        "code": "BBL",
        "name": "Big Bash League",
        "format_type": "T20",
        "innings_balls": 120,
        "balls_per_over": 6,
        "max_balls_per_bowler": 24,
        "powerplay_balls": 24,
        "supports_impact_player": False,
    },
    {
        "code": "PSL",
        "name": "Pakistan Super League",
        "format_type": "T20",
        "innings_balls": 120,
        "balls_per_over": 6,
        "max_balls_per_bowler": 24,
        "powerplay_balls": 36,
        "supports_impact_player": False,
    },
    {
        "code": "SA20",
        "name": "SA20",
        "format_type": "T20",
        "innings_balls": 120,
        "balls_per_over": 6,
        "max_balls_per_bowler": 24,
        "powerplay_balls": 36,
        "supports_impact_player": False,
    },
    {
        "code": "THE_HUNDRED",
        "name": "The Hundred",
        "format_type": "HUNDRED",
        "innings_balls": 100,
        "balls_per_over": 5,
        "max_balls_per_bowler": 20,
        "powerplay_balls": 25,
        "supports_impact_player": False,
    },
    {
        "code": "ODI",
        "name": "One Day International",
        "format_type": "ODI",
        "innings_balls": 300,
        "balls_per_over": 6,
        "max_balls_per_bowler": 60,
        "powerplay_balls": 60,
        "supports_impact_player": False,
    },
]

DEFAULT_RULESETS = [
    {
        "code": "T20_GL_STANDARD",
        "version": 1,
        "name": "T20 Grand League Standard v1",
        "platform_name": "Standard T20",
        "format_type": "T20",
        "is_default": True,
        "rules_json": {
            "batting": {"run": 1, "four": 1, "six": 2, "thirty_bonus": 4, "fifty_bonus": 8, "century_bonus": 16, "duck": -2},
            "bowling": {"wicket": 25, "lbw_bowled_bonus": 8, "three_wkt_bonus": 4, "four_wkt_bonus": 8, "five_wkt_bonus": 16, "maiden": 12},
            "fielding": {"catch": 8, "three_catch_bonus": 4, "stumping": 12, "run_out_direct": 12, "run_out_indirect": 6},
            "multipliers": {"captain": 2.0, "vice_captain": 1.5},
            "eligibility": {"team_size": 11, "max_from_one_team": 7, "credit_cap": 100.0, "roles": {"WK": [1, 4], "BAT": [1, 6], "AR": [1, 6], "BOWL": [1, 6]}},
        },
    },
    {
        "code": "DREAM11_MEGA_GL",
        "version": 1,
        "name": "Dream11 Mega GL Ruleset v1",
        "platform_name": "Dream11",
        "format_type": "T20",
        "is_default": False,
        "rules_json": {
            "batting": {"run": 1, "four": 1, "six": 2, "thirty_bonus": 4, "fifty_bonus": 8, "century_bonus": 16, "duck": -2},
            "bowling": {"wicket": 25, "lbw_bowled_bonus": 8, "three_wkt_bonus": 4, "four_wkt_bonus": 8, "five_wkt_bonus": 16, "maiden": 12},
            "fielding": {"catch": 8, "three_catch_bonus": 4, "stumping": 12, "run_out_direct": 12, "run_out_indirect": 6},
            "multipliers": {"captain": 2.0, "vice_captain": 1.5},
            "eligibility": {"team_size": 11, "max_from_one_team": 10, "credit_cap": 100.0, "roles": {"WK": [1, 8], "BAT": [1, 8], "AR": [1, 8], "BOWL": [1, 8]}},
        },
    },
    {
        "code": "THE_HUNDRED_STANDARD",
        "version": 1,
        "name": "The Hundred 100-Ball Ruleset v1",
        "platform_name": "Standard Hundred",
        "format_type": "HUNDRED",
        "is_default": False,
        "rules_json": {
            "batting": {"run": 1, "four": 1, "six": 2, "thirty_bonus": 4, "fifty_bonus": 8, "century_bonus": 16, "duck": -2},
            "bowling": {"wicket": 25, "lbw_bowled_bonus": 8, "two_wkt_bonus": 4, "three_wkt_bonus": 8, "four_wkt_bonus": 12, "five_wkt_bonus": 16},
            "fielding": {"catch": 8, "three_catch_bonus": 4, "stumping": 12, "run_out_direct": 12, "run_out_indirect": 6},
            "multipliers": {"captain": 2.0, "vice_captain": 1.5},
            "eligibility": {"team_size": 11, "max_from_one_team": 7, "credit_cap": 100.0, "roles": {"WK": [1, 4], "BAT": [1, 6], "AR": [1, 6], "BOWL": [1, 6]}},
        },
    },
    {
        "code": "DREAM11_ODI_GL",
        "version": 1,
        "name": "Dream11 ODI Grand League v1",
        "platform_name": "Dream11",
        "format_type": "ODI",
        "is_default": False,
        "rules_json": {
            "batting": {"run": 1, "four": 1, "six": 2, "fifty_bonus": 4, "century_bonus": 8, "duck": -3, "sr_min_balls": 20},
            "bowling": {"wicket": 25, "lbw_bowled_bonus": 8, "four_wkt_bonus": 4, "five_wkt_bonus": 8, "maiden": 4, "econ_min_balls": 30},
            "fielding": {"catch": 8, "three_catch_bonus": 4, "stumping": 12, "run_out_direct": 12, "run_out_indirect": 6},
            "multipliers": {"captain": 2.0, "vice_captain": 1.5},
            "eligibility": {"team_size": 11, "max_from_one_team": 10, "credit_cap": 100.0, "roles": {"WK": [1, 8], "BAT": [1, 8], "AR": [1, 8], "BOWL": [1, 8]}},
        },
    },
]


def seed_reference_data(db: Session) -> dict[str, int]:
    """Insert default leagues and scoring rulesets if missing."""
    leagues_added = 0
    for item in DEFAULT_LEAGUES:
        exists = db.scalar(select(League).where(League.code == item["code"]))
        if not exists:
            db.add(League(**item, data_source="system_seed"))
            leagues_added += 1

    rulesets_added = 0
    for item in DEFAULT_RULESETS:
        exists = db.scalar(
            select(ScoringRuleset).where(
                ScoringRuleset.code == item["code"],
                ScoringRuleset.version == item["version"],
            )
        )
        if not exists:
            db.add(ScoringRuleset(**item, data_source="system_seed"))
            rulesets_added += 1

    if leagues_added or rulesets_added:
        db.commit()

    return {"leagues_added": leagues_added, "rulesets_added": rulesets_added}
