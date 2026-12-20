"""Explicitly labeled demonstration IPL dataset for Phase 2 testing (never used as production truth)."""

from typing import Any

from sqlalchemy.orm import Session

from app.ingestion.cricsheet_importer import ingest_cricsheet_match


def _build_demo_matches() -> list[tuple[str, dict[str, Any]]]:
    """Return 2 compact Cricsheet-formatted demo matches (explicitly labeled sample_demo_ipl)."""
    match_1 = {
        "info": {
            "event": {"name": "Indian Premier League"},
            "season": "2024",
            "dates": ["2024-03-22"],
            "venue": "MA Chidambaram Stadium, Chepauk, Chennai",
            "city": "Chennai",
            "teams": ["Chennai Super Kings", "Royal Challengers Bengaluru"],
            "toss": {"winner": "Royal Challengers Bengaluru", "decision": "bat"},
            "outcome": {"winner": "Chennai Super Kings"},
            "registry": {
                "people": {
                    "V Kohli": "ba607b88",
                    "F du Plessis": "3464b7f8",
                    "RD Gaikwad": "91a4a398",
                    "R Ravindra": "b43428f1",
                    "S Dube": "84852d5c",
                    "RA Jadeja": "9438f95e",
                    "DL Chahar": "3e24e333",
                    "Mohammed Siraj": "2f28dc94",
                    "Mustafizur Rahman": "86b4204e",
                    "KV Sharma": "1b976b7c",
                }
            },
        },
        "innings": [
            {
                "team": "Royal Challengers Bengaluru",
                "overs": [
                    {
                        "over": 0,
                        "deliveries": [
                            {"batter": "V Kohli", "bowler": "DL Chahar", "non_striker": "F du Plessis", "runs": {"batter": 1, "extras": 0, "total": 1}},
                            {"batter": "F du Plessis", "bowler": "DL Chahar", "non_striker": "V Kohli", "runs": {"batter": 4, "extras": 0, "total": 4}},
                            {"batter": "F du Plessis", "bowler": "DL Chahar", "non_striker": "V Kohli", "runs": {"batter": 4, "extras": 0, "total": 4}},
                            {"batter": "F du Plessis", "bowler": "DL Chahar", "non_striker": "V Kohli", "runs": {"batter": 0, "extras": 0, "total": 0}},
                            {"batter": "F du Plessis", "bowler": "DL Chahar", "non_striker": "V Kohli", "runs": {"batter": 6, "extras": 0, "total": 6}},
                            {"batter": "F du Plessis", "bowler": "DL Chahar", "non_striker": "V Kohli", "runs": {"batter": 1, "extras": 0, "total": 1}},
                        ],
                    },
                    {
                        "over": 4,
                        "deliveries": [
                            {"batter": "F du Plessis", "bowler": "Mustafizur Rahman", "non_striker": "V Kohli", "runs": {"batter": 0, "extras": 0, "total": 0}, "wickets": [{"kind": "caught", "player_out": "F du Plessis", "fielders": [{"name": "R Ravindra"}]}]},
                            {"batter": "V Kohli", "bowler": "Mustafizur Rahman", "non_striker": "R Ravindra", "runs": {"batter": 4, "extras": 0, "total": 4}},
                            {"batter": "V Kohli", "bowler": "Mustafizur Rahman", "non_striker": "R Ravindra", "runs": {"batter": 2, "extras": 0, "total": 2}},
                        ],
                    },
                    {
                        "over": 11,
                        "deliveries": [
                            {"batter": "V Kohli", "bowler": "Mustafizur Rahman", "non_striker": "F du Plessis", "runs": {"batter": 0, "extras": 0, "total": 0}, "wickets": [{"kind": "caught", "player_out": "V Kohli", "fielders": [{"name": "RD Gaikwad"}]}]},
                        ],
                    },
                    {
                        "over": 18,
                        "deliveries": [
                            {"batter": "F du Plessis", "bowler": "RA Jadeja", "non_striker": "V Kohli", "runs": {"batter": 6, "extras": 0, "total": 6}},
                            {"batter": "F du Plessis", "bowler": "RA Jadeja", "non_striker": "V Kohli", "runs": {"batter": 4, "extras": 0, "total": 4}},
                        ],
                    },
                ],
            },
            {
                "team": "Chennai Super Kings",
                "overs": [
                    {
                        "over": 0,
                        "deliveries": [
                            {"batter": "RD Gaikwad", "bowler": "Mohammed Siraj", "non_striker": "R Ravindra", "runs": {"batter": 4, "extras": 0, "total": 4}},
                            {"batter": "RD Gaikwad", "bowler": "Mohammed Siraj", "non_striker": "R Ravindra", "runs": {"batter": 1, "extras": 0, "total": 1}},
                            {"batter": "R Ravindra", "bowler": "Mohammed Siraj", "non_striker": "RD Gaikwad", "runs": {"batter": 6, "extras": 0, "total": 6}},
                        ],
                    },
                    {
                        "over": 7,
                        "deliveries": [
                            {"batter": "R Ravindra", "bowler": "KV Sharma", "non_striker": "S Dube", "runs": {"batter": 6, "extras": 0, "total": 6}},
                            {"batter": "R Ravindra", "bowler": "KV Sharma", "non_striker": "S Dube", "runs": {"batter": 0, "extras": 0, "total": 0}, "wickets": [{"kind": "caught", "player_out": "R Ravindra", "fielders": [{"name": "V Kohli"}]}]},
                        ],
                    },
                    {
                        "over": 16,
                        "deliveries": [
                            {"batter": "S Dube", "bowler": "Mohammed Siraj", "non_striker": "RA Jadeja", "runs": {"batter": 6, "extras": 0, "total": 6}},
                            {"batter": "RA Jadeja", "bowler": "Mohammed Siraj", "non_striker": "S Dube", "runs": {"batter": 4, "extras": 0, "total": 4}},
                        ],
                    },
                ],
            },
        ],
    }

    match_2 = {
        "info": {
            "event": {"name": "Indian Premier League"},
            "season": "2023",
            "dates": ["2023-04-03"],
            "venue": "MA Chidambaram Stadium, Chepauk, Chennai",
            "city": "Chennai",
            "teams": ["Chennai Super Kings", "Lucknow Super Giants"],
            "toss": {"winner": "Lucknow Super Giants", "decision": "field"},
            "outcome": {"winner": "Chennai Super Kings"},
            "registry": match_1["info"]["registry"],
        },
        "innings": [
            {
                "team": "Chennai Super Kings",
                "overs": [
                    {
                        "over": 1,
                        "deliveries": [
                            {"batter": "RD Gaikwad", "bowler": "Mohammed Siraj", "non_striker": "S Dube", "runs": {"batter": 6, "extras": 0, "total": 6}},
                            {"batter": "RD Gaikwad", "bowler": "Mohammed Siraj", "non_striker": "S Dube", "runs": {"batter": 4, "extras": 0, "total": 4}},
                        ],
                    },
                    {
                        "over": 14,
                        "deliveries": [
                            {"batter": "S Dube", "bowler": "KV Sharma", "non_striker": "RA Jadeja", "runs": {"batter": 6, "extras": 0, "total": 6}},
                        ],
                    },
                ],
            },
            {
                "team": "Lucknow Super Giants",
                "overs": [
                    {
                        "over": 10,
                        "deliveries": [
                            {"batter": "V Kohli", "bowler": "RA Jadeja", "non_striker": "F du Plessis", "runs": {"batter": 1, "extras": 0, "total": 1}},
                        ],
                    }
                ],
            },
        ],
    }

    return [("demo_ipl_2024_m1", match_1), ("demo_ipl_2023_chepauk", match_2)]


def load_sample_demo_dataset(db: Session) -> dict[str, Any]:
    """Ingest explicitly labeled demonstration matches for Phase 2 exploration."""
    results = []
    for ext_id, payload in _build_demo_matches():
        res = ingest_cricsheet_match(
            db=db,
            payload=payload,
            external_match_id=ext_id,
            league_code_override="IPL",
            data_source="sample_demo_ipl",
        )
        results.append(res)
    return {
        "label": "SAMPLE_DEMO_DATA",
        "matches_processed": len(results),
        "results": results,
    }
