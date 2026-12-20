"""Open-Meteo API client for venue hourly weather forecasts and historical conditions."""

from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import Venue, WeatherObservation


async def sync_venue_weather(
    db: Session,
    venue: Venue,
    match_id: int | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, Any]:
    """Fetch hourly forecast from Open-Meteo and store WeatherObservation records."""
    if venue.latitude is None or venue.longitude is None:
        raise ValueError(f"Venue '{venue.name}' has no latitude/longitude configured.")

    settings = get_settings()
    url = f"{settings.open_meteo_base_url}/forecast"
    params = {
        "latitude": venue.latitude,
        "longitude": venue.longitude,
        "hourly": "temperature_2m,relative_humidity_2m,dew_point_2m,wind_speed_10m,precipitation_probability",
        "forecast_days": 2,
        "timezone": "UTC",
    }

    async with httpx.AsyncClient(timeout=15.0, transport=transport) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()

    hourly = data.get("hourly", {})
    times = hourly.get("time", [])
    temps = hourly.get("temperature_2m", [])
    humids = hourly.get("relative_humidity_2m", [])
    dews = hourly.get("dew_point_2m", [])
    winds = hourly.get("wind_speed_10m", [])
    precips = hourly.get("precipitation_probability", [])

    inserted = 0
    for idx, ts_str in enumerate(times[:24]):
        obs_dt = datetime.fromisoformat(ts_str).replace(tzinfo=timezone.utc)
        existing = db.scalar(
            select(WeatherObservation).where(
                WeatherObservation.venue_id == venue.id,
                WeatherObservation.observed_at_utc == obs_dt,
            )
        )
        if existing:
            existing.temperature_c = temps[idx] if idx < len(temps) else None
            existing.humidity_pct = humids[idx] if idx < len(humids) else None
            existing.dew_point_c = dews[idx] if idx < len(dews) else None
            existing.wind_speed_kmh = winds[idx] if idx < len(winds) else None
            existing.precipitation_prob_pct = precips[idx] if idx < len(precips) else None
            existing.data_source = "open_meteo_forecast"
        else:
            db.add(
                WeatherObservation(
                    venue_id=venue.id,
                    match_id=match_id,
                    observed_at_utc=obs_dt,
                    is_forecast=True,
                    temperature_c=temps[idx] if idx < len(temps) else None,
                    humidity_pct=humids[idx] if idx < len(humids) else None,
                    dew_point_c=dews[idx] if idx < len(dews) else None,
                    wind_speed_kmh=winds[idx] if idx < len(winds) else None,
                    precipitation_prob_pct=precips[idx] if idx < len(precips) else None,
                    data_source="open_meteo_forecast",
                )
            )
            inserted += 1

    db.commit()
    return {
        "venue_id": venue.id,
        "venue_name": venue.name,
        "observations_synced": len(times[:24]),
        "observations_inserted": inserted,
        "source": "open_meteo_forecast",
    }


async def sync_historical_match_weather(
    db: Session,
    venue: Venue,
    match_date_iso: str,
    match_id: int | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, Any]:
    """Backfill historical hourly weather from Open-Meteo Archive API for a past match date."""
    if venue.latitude is None or venue.longitude is None:
        raise ValueError(f"Venue '{venue.name}' has no latitude/longitude configured.")

    date_only = match_date_iso[:10]
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": venue.latitude,
        "longitude": venue.longitude,
        "start_date": date_only,
        "end_date": date_only,
        "hourly": "temperature_2m,relative_humidity_2m,dew_point_2m,wind_speed_10m",
        "timezone": "UTC",
    }
    async with httpx.AsyncClient(timeout=15.0, transport=transport) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()

    hourly = data.get("hourly", {})
    times = hourly.get("time", [])
    temps = hourly.get("temperature_2m", [])
    humids = hourly.get("relative_humidity_2m", [])
    dews = hourly.get("dew_point_2m", [])
    winds = hourly.get("wind_speed_10m", [])

    inserted = 0
    for idx, ts_str in enumerate(times):
        obs_dt = datetime.fromisoformat(ts_str).replace(tzinfo=timezone.utc)
        existing = db.scalar(
            select(WeatherObservation).where(
                WeatherObservation.venue_id == venue.id,
                WeatherObservation.observed_at_utc == obs_dt,
            )
        )
        if not existing:
            db.add(
                WeatherObservation(
                    venue_id=venue.id,
                    match_id=match_id,
                    observed_at_utc=obs_dt,
                    is_forecast=False,
                    temperature_c=temps[idx] if idx < len(temps) else None,
                    humidity_pct=humids[idx] if idx < len(humids) else None,
                    dew_point_c=dews[idx] if idx < len(dews) else None,
                    wind_speed_kmh=winds[idx] if idx < len(winds) else None,
                    precipitation_prob_pct=None,
                    data_source="open_meteo_archive",
                )
            )
            inserted += 1
    db.commit()
    return {
        "venue_id": venue.id,
        "date": date_only,
        "observations_inserted": inserted,
        "source": "open_meteo_archive",
    }
