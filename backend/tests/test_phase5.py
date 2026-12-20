"""Phase 5 tests: Captain/VC scenarios and OR-Tools unique multi-team portfolio."""

from fastapi.testclient import TestClient

from app.optimization.captain_engine import rank_captain_candidates
from app.optimization.portfolio_optimizer import generate_team_portfolio


def _make_sample_projections() -> list[dict]:
    players = []
    for i in range(1, 15):
        side = "HOME" if i <= 7 else "AWAY"
        players.append(
            {
                "player_id": i,
                "player_name": f"Player_{i}",
                "role": "BAT" if i % 2 else "BOWL",
                "team_side": side,
                "expected_points": 30.0 + (15 - i) * 2.1,
                "median_points": 28.0 + (15 - i) * 2.0,
                "p10_points": 10.0 + (15 - i) * 0.8,
                "p90_points": 55.0 + (15 - i) * 3.0,
                "consistency": 50.0 + i,
                "failure_probability": 0.15,
                "high_score_probability": 0.25 + (15 - i) * 0.02,
            }
        )
    return players


def test_captain_engine_scenarios() -> None:
    projs = _make_sample_projections()
    res = rank_captain_candidates(projs)
    assert len(res["candidates"]) == 14
    assert len(res["combinations"]) == 6
    scenarios = {c["scenario"] for c in res["combinations"]}
    assert {
        "BALANCED_CORE",
        "HIGH_UPSIDE_GL",
        "BOWLING_COLLAPSE",
        "ALL_ROUNDER_CEILING",
        "HOME_DOMINANCE",
        "AWAY_CHASE_UPSIDE",
    } == scenarios
    for combo in res["combinations"]:
        assert combo["captain_id"] != combo["vice_captain_id"]


def test_ortools_portfolio_uniqueness_and_constraints() -> None:
    projs = _make_sample_projections()
    rules = {
        "multipliers": {"captain": 2.0, "vice_captain": 1.5},
        "eligibility": {"team_size": 11, "max_from_one_team": 7},
    }
    portfolio = generate_team_portfolio(projs, rules, num_teams=10, strategy="HIGH_RISK_DIFFERENTIAL")
    assert portfolio["generated_teams"] == 10
    assert portfolio["unique_captains"] >= 2

    seen_rosters = set()
    for team in portfolio["teams"]:
        assert len(team["players"]) == 11
        assert team["home_count"] <= 7
        assert team["away_count"] <= 7
        assert team["captain_id"] != team["vice_captain_id"]
        assert len(team["explanation"]) > 10
        roster_key = tuple(sorted(p["player_id"] for p in team["players"]))
        assert roster_key not in seen_rosters, "Duplicate team detected!"
        seen_rosters.add(roster_key)


def test_phase5_captain_endpoint(client: TestClient) -> None:
    client.post("/api/v1/ingestion/sample-demo")
    matches = client.get("/api/v1/matches").json()
    mid = matches[0]["id"]
    client.post(f"/api/v1/matches/{mid}/xi/predict")
    sim = client.post(
        "/api/v1/simulations/run",
        json={"match_id": mid, "batches": 200, "xi_mode": "PREDICTED", "seed": 7},
    ).json()

    cap_res = client.get(f"/api/v1/simulations/runs/{sim['run_uuid']}/captains")
    assert cap_res.status_code == 200
    assert len(cap_res.json()["combinations"]) == 6
