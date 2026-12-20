"""Phase 2 tests: Cricsheet ingestion, idempotency, venue/pitch, H2H, and Open-Meteo."""

import asyncio
import io
import json
import zipfile

import httpx
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models import Venue
from app.ingestion.cricsheet_sync import sync_cricsheet_league
from app.ingestion.weather_client import sync_venue_weather


def test_sample_demo_ingestion_and_idempotency(client: TestClient) -> None:
    first = client.post("/api/v1/ingestion/sample-demo")
    assert first.status_code == 201
    data = first.json()
    assert data["label"] == "SAMPLE_DEMO_DATA"
    assert data["matches_processed"] == 2
    assert data["results"][0]["status"] in ("ingested", "already_exists")

    # Re-running must be idempotent (no duplicate deliveries)
    second = client.post("/api/v1/ingestion/sample-demo")
    assert second.status_code == 201
    assert second.json()["results"][0]["status"] == "already_exists"


def test_match_centre_historical_venue_and_h2h(client: TestClient) -> None:
    client.post("/api/v1/ingestion/sample-demo")

    matches = client.get("/api/v1/matches").json()
    assert len(matches) >= 2
    assert any(m["data_source"] == "sample_demo_ipl" for m in matches)

    deliveries = client.get("/api/v1/historical/deliveries?batter=Kohli").json()
    assert len(deliveries) >= 1
    assert all("Kohli" in d["batter"] for d in deliveries)

    venues = client.get("/api/v1/venues").json()
    assert len(venues) >= 1
    venue_id = venues[0]["id"]

    intel = client.get(f"/api/v1/venues/{venue_id}/intelligence").json()
    assert intel["sample_matches"] >= 2
    assert len(intel["phase_splits"]) == 3
    assert [p["phase"] for p in intel["phase_splits"]] == ["Powerplay", "Middle", "Death"]

    h2h = client.get("/api/v1/h2h").json()
    assert len(h2h["matchups"]) >= 1


def test_open_meteo_weather_sync_mocked(db_session: Session) -> None:
    venue = Venue(
        name="Test Chepauk",
        city="Chennai",
        latitude=13.0629,
        longitude=80.2793,
        data_source="test",
    )
    db_session.add(venue)
    db_session.commit()
    db_session.refresh(venue)

    mock_payload = {
        "hourly": {
            "time": ["2026-12-12T14:00", "2026-12-12T15:00"],
            "temperature_2m": [29.5, 28.2],
            "relative_humidity_2m": [76.0, 81.0],
            "dew_point_2m": [24.8, 24.5],
            "wind_speed_10m": [11.2, 9.8],
            "precipitation_probability": [5.0, 10.0],
        }
    }

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=json.dumps(mock_payload).encode())

    transport = httpx.MockTransport(handler)
    result = asyncio.run(sync_venue_weather(db=db_session, venue=venue, transport=transport))
    assert result["observations_synced"] == 2
    assert result["observations_inserted"] == 2


def test_cricsheet_zip_sync_filters_5_years(db_session: Session) -> None:
    recent_match = {
        "info": {
            "event": {"name": "Indian Premier League"},
            "season": "2025",
            "dates": ["2025-04-01"],
            "venue": "Wankhede Stadium, Mumbai",
            "teams": ["Mumbai Indians", "Chennai Super Kings"],
            "registry": {"people": {"RG Sharma": "a1b2c3d4"}},
        },
        "innings": [
            {
                "team": "Mumbai Indians",
                "overs": [
                    {
                        "over": 0,
                        "deliveries": [
                            {"batter": "RG Sharma", "bowler": "DL Chahar", "non_striker": "Ishan Kishan", "runs": {"batter": 4, "extras": 0, "total": 4}}
                        ],
                    }
                ],
            }
        ],
    }
    old_match = {
        "info": {
            "event": {"name": "Indian Premier League"},
            "season": "2012",
            "dates": ["2012-04-04"],
            "venue": "Wankhede Stadium, Mumbai",
            "teams": ["Mumbai Indians", "Chennai Super Kings"],
        },
        "innings": [],
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("1426001.json", json.dumps(recent_match))
        zf.writestr("548306.json", json.dumps(old_match))

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=buf.getvalue())

    res = asyncio.run(
        sync_cricsheet_league(
            db=db_session,
            league_code="IPL",
            years=5,
            max_matches=10,
            transport=httpx.MockTransport(handler),
        )
    )
    assert res["matches_ingested"] == 1
    assert res["matches_skipped_older_than_window"] == 1
    assert res["deliveries_inserted"] == 1
