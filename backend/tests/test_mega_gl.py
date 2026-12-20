"""Tests for Dream11 Mega GL Studio, Player.image_url, and XI-scoped H2H."""

from fastapi.testclient import TestClient


def test_mega_gl_brief_and_player_image(client: TestClient) -> None:
    # Verify DREAM11_MEGA_GL ruleset is seeded
    rulesets = {r["code"]: r for r in client.get("/api/v1/rulesets").json()}
    assert "DREAM11_MEGA_GL" in rulesets
    assert rulesets["DREAM11_MEGA_GL"]["rules_json"]["eligibility"]["max_from_one_team"] == 10

    client.post("/api/v1/ingestion/sample-demo")
    matches = client.get("/api/v1/matches").json()
    mid = matches[0]["id"]

    # Attach image_url to a player
    players = client.get("/api/v1/players").json()
    pid = players[0]["id"]
    img_res = client.patch(
        f"/api/v1/players/{pid}/image",
        json={"image_url": "https://example.com/player.png"},
    )
    assert img_res.status_code == 200
    assert img_res.json()["image_url"] == "https://example.com/player.png"

    # Fetch Mega GL brief
    brief = client.get(f"/api/v1/mega-gl/{mid}/brief")
    assert brief.status_code == 200
    data = brief.json()
    assert len(data["playing_xi"]) >= 2
    assert "venue_favorites" in data
    assert "weather_favorites" in data
    assert "xi_head_to_head" in data
    assert "past_patterns" in data

    # Test Paste Confirmed XI by names
    paste_res = client.post(
        f"/api/v1/mega-gl/{mid}/paste-xi",
        json={"home_names": ["RD Gaikwad", "RA Jadeja"], "away_names": ["V Kohli", "F du Plessis"]},
    )
    assert paste_res.status_code == 200
    assert paste_res.json()["confirmed_players_saved"] == 4

    # Test Smart Matchday Search + LMArena Prompt
    search_res = client.get("/api/v1/mega-gl/search?q=Chennai+Super+Kings+vs+Royal+Challengers+ODI")
    assert search_res.status_code == 200
    s_data = search_res.json()
    assert s_data["detected_league"] == "ODI"
    assert "lmarena_prompt" in s_data

    # Test Smart Cricket Name Matcher ("Virat Kohli" -> "V Kohli") + T20I detection
    ind_sl_search = client.get("/api/v1/mega-gl/search?q=India+vs+srilanka")
    assert ind_sl_search.status_code == 200
    assert ind_sl_search.json()["detected_league"] == "T20I"

    # Test Placeholder Guard (must return 422, not create fake players)
    bad_prompt = """{
      "league_code": "T20I",
      "home_team": "India",
      "away_team": "Sri Lanka",
      "home_xi": ["Player 1", "Player 2", "...11 names"],
      "away_xi": ["Player 1"]
    }"""
    bad_res = client.post("/api/v1/mega-gl/import-ai-brief", json={"raw_text": bad_prompt})
    assert bad_res.status_code == 422

    # Test Import AI Brief (markdown-fenced JSON) with full name 'Virat Kohli' matching 'V Kohli'
    fenced_json = """```json
    {
      "league_code": "T20I",
      "home_team": "India",
      "away_team": "Sri Lanka",
      "venue": "Chepauk",
      "toss_winner": "India",
      "toss_decision": "bat",
      "home_xi": ["RG Sharma", "Virat Kohli"],
      "away_xi": ["P Nissanka", "K Mendis"]
    }
    ```"""
    imp_res = client.post("/api/v1/mega-gl/import-ai-brief", json={"raw_text": fenced_json})
    assert imp_res.status_code == 201
    assert imp_res.json()["confirmed_players_saved"] == 4
    brief_after = client.get(f"/api/v1/mega-gl/{imp_res.json()['match_id']}/brief").json()
    xi_names = {p["player_name"] for p in brief_after["playing_xi"]}
    assert "V Kohli" in xi_names
