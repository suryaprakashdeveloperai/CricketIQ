"""Step A tests: Dream11 SR/Economy scoring, ODI format, and auto-role inference."""

from fastapi.testclient import TestClient

from app.scoring.dream11_scorer import score_batting_innings, score_bowling_innings


def test_dream11_sr_and_economy_scoring() -> None:
    rules = {
        "batting": {"run": 1, "four": 1, "six": 2, "thirty_bonus": 4, "sr_min_balls": 10},
        "bowling": {"wicket": 25, "lbw_bowled_bonus": 8, "econ_min_balls": 12},
    }
    # 36 off 15 balls (SR 240 -> +6 bonus), 4x4, 2x6 -> 36 + 4 + 4 + 4(30+) + 6(SR>170) = 54
    bat_pts = score_batting_innings(runs=36, balls=15, fours=4, sixes=2, out=False, rules=rules)
    assert bat_pts == 54.0

    # 2 wickets (1 lbw/bowled), 24 balls (4 overs), 16 runs (Econ 4.0 -> +6 bonus) -> 50 + 8 + 6 = 64
    bowl_pts = score_bowling_innings(
        wickets=2, lbw_bowled=1, rules=rules, balls_bowled=24, runs_conceded=16
    )
    assert bowl_pts == 64.0


def test_odi_league_and_role_inference(client: TestClient) -> None:
    leagues = {l["code"]: l for l in client.get("/api/v1/leagues").json()}
    assert "ODI" in leagues
    assert leagues["ODI"]["innings_balls"] == 300

    client.post("/api/v1/ingestion/sample-demo")
    res = client.post("/api/v1/players/infer-roles")
    assert res.status_code == 200
    data = res.json()
    assert data["players_evaluated"] >= 5
    assert sum(data["distribution"].values()) == data["players_evaluated"]
