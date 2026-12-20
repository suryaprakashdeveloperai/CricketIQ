"""Phase 1 unit and API integration tests."""

from fastapi.testclient import TestClient


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database_connected"] is True
    assert payload["app_name"] == "CRICKET IQ"


def test_leagues_include_ipl_and_the_hundred(client: TestClient) -> None:
    response = client.get("/api/v1/leagues")
    assert response.status_code == 200
    codes = {league["code"]: league for league in response.json()}
    assert {"IPL", "T20I", "BBL", "PSL", "SA20", "THE_HUNDRED"}.issubset(codes.keys())
    assert codes["THE_HUNDRED"]["innings_balls"] == 100
    assert codes["THE_HUNDRED"]["balls_per_over"] == 5
    assert codes["IPL"]["supports_impact_player"] is True


def test_rulesets_versioning(client: TestClient) -> None:
    initial = client.get("/api/v1/rulesets")
    assert initial.status_code == 200
    assert len(initial.json()) >= 2

    new_payload = {
        "code": "CUSTOM_GL_TEST",
        "name": "Custom Grand League Test",
        "platform_name": "Custom",
        "format_type": "T20",
        "is_default": False,
        "rules_json": {
            "batting": {"run": 1, "four": 1, "six": 2},
            "bowling": {"wicket": 25},
            "fielding": {"catch": 8},
            "multipliers": {"captain": 2.0, "vice_captain": 1.5},
            "eligibility": {"team_size": 11, "max_from_one_team": 7, "credit_cap": 100.0},
        },
    }
    first = client.post("/api/v1/rulesets", json=new_payload)
    assert first.status_code == 201
    assert first.json()["version"] == 1

    second = client.post("/api/v1/rulesets", json=new_payload)
    assert second.status_code == 201
    assert second.json()["version"] == 2


def test_overview_lists_all_18_modules(client: TestClient) -> None:
    response = client.get("/api/v1/overview")
    assert response.status_code == 200
    data = response.json()
    assert data["leagues_count"] >= 6
    assert data["rulesets_count"] >= 2
    assert len(data["modules"]) == 18
