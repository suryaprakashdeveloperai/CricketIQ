"""Phase 4 tests: Monte Carlo simulation invariants, T20 & The Hundred, and projections."""

from fastapi.testclient import TestClient
import numpy as np

from app.simulation.monte_carlo import _simulate_single_innings


def test_monte_carlo_simulation_and_persistence(client: TestClient) -> None:
    client.post("/api/v1/ingestion/sample-demo")
    matches = client.get("/api/v1/matches").json()
    match_id = matches[0]["id"]
    client.post(f"/api/v1/matches/{match_id}/xi/predict")

    res = client.post(
        "/api/v1/simulations/run",
        json={"match_id": match_id, "batches": 200, "xi_mode": "PREDICTED", "seed": 42},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["batches"] == 200
    assert abs((data["home_win_probability"] + data["away_win_probability"]) - 1.0) <= 0.01
    assert data["innings_1_summary"]["p10"] <= data["innings_1_summary"]["p50"] <= data["innings_1_summary"]["p90"]
    assert len(data["score_histogram"]) == 10
    assert len(data["player_projections"]) >= 2

    first_proj = data["player_projections"][0]
    assert first_proj["p10_points"] <= first_proj["median_points"] <= first_proj["p90_points"]
    assert 0.0 <= first_proj["failure_probability"] <= 1.0
    assert 0.0 <= first_proj["high_score_probability"] <= 1.0

    # Verify immutable run retrieval
    saved = client.get(f"/api/v1/simulations/runs/{data['run_uuid']}")
    assert saved.status_code == 200
    assert saved.json()["run_uuid"] == data["run_uuid"]


def test_the_hundred_format_invariants() -> None:
    rng = np.random.default_rng(123)
    bat_lineup = list(range(1, 12))
    bowl_lineup = list(range(12, 17))
    priors = {
        pid: {"bat_skill": 1.0, "bowl_skill": 1.0}
        for pid in bat_lineup + bowl_lineup
    }
    rules = {
        "batting": {"run": 1, "four": 1, "six": 2, "thirty_bonus": 4, "fifty_bonus": 8, "century_bonus": 16, "duck": -2},
        "bowling": {"wicket": 25, "lbw_bowled_bonus": 8, "three_wkt_bonus": 4, "four_wkt_bonus": 8, "five_wkt_bonus": 16},
        "fielding": {"catch": 8, "three_catch_bonus": 4},
    }
    runs, wickets, legal_balls, pts = _simulate_single_innings(
        rng=rng,
        bat_lineup=bat_lineup,
        bowl_lineup=bowl_lineup,
        priors=priors,
        innings_balls=100,
        balls_per_over=5,
        max_balls_per_bowler=20,
        powerplay_balls=25,
        dew_boost=1.0,
        target_to_chase=None,
        rules=rules,
    )
    assert 0 < legal_balls <= 100
    assert 0 <= wickets <= 10
    assert runs >= 0
    assert len(pts) > 0
