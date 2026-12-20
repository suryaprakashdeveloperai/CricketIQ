"""Phase 3 tests: temporal leakage prevention, player intelligence, and Playing XI."""

from fastapi.testclient import TestClient


def test_player_intelligence_temporal_isolation(client: TestClient) -> None:
    """Verify features strictly before a cutoff exclude future matches."""
    client.post("/api/v1/ingestion/sample-demo")

    players = client.get("/api/v1/players?q=Kohli").json()
    assert len(players) >= 1
    kohli_id = players[0]["id"]

    # Cutoff BEFORE 2023-04-03 demo match -> must see 0 matches (NO_DATA)
    before_all = client.get(
        f"/api/v1/players/{kohli_id}/intelligence?cutoff_utc=2023-01-01T00:00:00Z"
    ).json()
    assert before_all["five_year_history"]["matches"] == 0
    assert before_all["data_quality"] == "NO_DATA"

    # Cutoff BETWEEN 2023-04-03 and 2024-03-22 -> must see exactly 1 match (zero 2024 leakage)
    mid_cutoff = client.get(
        f"/api/v1/players/{kohli_id}/intelligence?cutoff_utc=2024-03-01T00:00:00Z"
    ).json()
    assert mid_cutoff["five_year_history"]["matches"] == 1

    # Cutoff AFTER 2024-03-22 -> sees both matches
    after_all = client.get(
        f"/api/v1/players/{kohli_id}/intelligence?cutoff_utc=2024-04-01T00:00:00Z"
    ).json()
    assert after_all["five_year_history"]["matches"] == 2


def test_predicted_and_confirmed_playing_xi(client: TestClient) -> None:
    client.post("/api/v1/ingestion/sample-demo")
    matches = client.get("/api/v1/matches").json()
    match_id = next(m["id"] for m in matches if m["external_match_id"] == "demo_ipl_2023_chepauk")

    predicted = client.post(f"/api/v1/matches/{match_id}/xi/predict")
    assert predicted.status_code == 200
    data = predicted.json()
    assert len(data["predicted"]) >= 2
    assert len(data["confirmed"]) == 0

    first = data["predicted"][0]
    confirmed = client.post(
        f"/api/v1/matches/{match_id}/xi/confirm",
        json={
            "players": [
                {
                    "team_id": first["team_id"],
                    "player_id": first["player_id"],
                    "is_impact_player": True,
                    "expected_batting_order": 1,
                }
            ]
        },
    )
    assert confirmed.status_code == 200
    c_data = confirmed.json()
    assert len(c_data["confirmed"]) == 1
    assert c_data["confirmed"][0]["is_impact_player"] is True
    assert c_data["confirmed"][0]["xi_probability"] == 1.0
