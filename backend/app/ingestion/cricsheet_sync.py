"""Official Cricsheet.org ZIP downloader and local ZIP importer for 5-year historical data."""

import argparse
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
from typing import Any, BinaryIO
import zipfile

import httpx
from sqlalchemy.orm import Session

from app.db.seed import seed_reference_data
from app.db.session import SessionLocal
from app.ingestion.cricsheet_importer import ingest_cricsheet_match

CRICSHEET_ZIP_URLS: dict[str, str] = {
    "IPL": "https://cricsheet.org/downloads/ipl_json.zip",
    "T20I": "https://cricsheet.org/downloads/t20s_json.zip",
    "BBL": "https://cricsheet.org/downloads/bbl_json.zip",
    "PSL": "https://cricsheet.org/downloads/psl_json.zip",
    "SA20": "https://cricsheet.org/downloads/sa20_json.zip",
    "THE_HUNDRED": "https://cricsheet.org/downloads/hnd_json.zip",
}

ALLOWED_SHORT_FORMATS = {"T20", "IT20", "MDM"}  # Cricsheet marks The Hundred as T20/MDM or T20


def _ingest_zip_stream(
    db: Session,
    file_obj: BinaryIO,
    source_label: str,
    league_code: str | None = None,
    years: int = 5,
    max_matches: int = 500,
    allowed_formats: tuple[str, ...] | None = ("T20", "IT20"),
    team_filter: list[str] | None = None,
) -> dict[str, Any]:
    """Shared ZIP ingestion loop filtering by N-year window and short-format matches."""
    cutoff_date = (datetime.now(timezone.utc) - timedelta(days=years * 365)).date().isoformat()
    ingested = 0
    skipped_existing = 0
    skipped_old = 0
    skipped_format = 0
    total_deliveries = 0

    with zipfile.ZipFile(file_obj) as zf:
        json_names = sorted(
            [n for n in zf.namelist() if n.endswith(".json")],
            reverse=True,
        )
        for name in json_names:
            if ingested >= max_matches:
                break
            with zf.open(name) as f:
                payload = json.load(f)

            info = payload.get("info", {})
            match_type = str(info.get("match_type", "")).upper()
            if allowed_formats and match_type and match_type not in allowed_formats:
                skipped_format += 1
                continue

            if team_filter:
                teams_lower = {str(t).lower() for t in info.get("teams", [])}
                if not any(tf.lower() in teams_lower for tf in team_filter):
                    continue

            dates = info.get("dates", [])
            match_date_str = str(dates[0]) if dates else ""
            if match_date_str and match_date_str < cutoff_date:
                skipped_old += 1
                continue

            prefix = (league_code or match_type or "cricsheet").lower()
            ext_id = f"cricsheet_{prefix}_{name.rsplit('/', 1)[-1].replace('.json', '')}"
            res = ingest_cricsheet_match(
                db=db,
                payload=payload,
                external_match_id=ext_id,
                league_code_override=league_code,
                data_source=source_label,
            )
            if res["status"] == "ingested":
                ingested += 1
                total_deliveries += res["deliveries_inserted"]
            else:
                skipped_existing += 1

    return {
        "league_code": league_code or "AUTO",
        "years_window": years,
        "matches_ingested": ingested,
        "matches_skipped_existing": skipped_existing,
        "matches_skipped_older_than_window": skipped_old,
        "matches_skipped_non_t20": skipped_format,
        "deliveries_inserted": total_deliveries,
        "source": source_label,
    }


async def sync_cricsheet_league(
    db: Session,
    league_code: str = "IPL",
    years: int = 5,
    max_matches: int = 60,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, Any]:
    """Download official Cricsheet ZIP for a league and ingest matches from the last N years."""
    code = league_code.upper()
    url = CRICSHEET_ZIP_URLS.get(code)
    if not url:
        raise ValueError(f"No official Cricsheet ZIP URL configured for '{code}'.")

    async with httpx.AsyncClient(timeout=60.0, follow_redirects=True, transport=transport) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        zip_bytes = resp.content

    return _ingest_zip_stream(
        db=db,
        file_obj=io.BytesIO(zip_bytes),
        source_label=url,
        league_code=code,
        years=years,
        max_matches=max_matches,
        allowed_formats=("T20", "IT20"),
    )


def ingest_local_cricsheet_zip(
    db: Session,
    zip_path: str,
    league_code: str | None = None,
    years: int = 5,
    max_matches: int = 500,
    allowed_formats: tuple[str, ...] | None = ("T20", "IT20", "ODI", "ODM"),
    team_filter: list[str] | None = None,
) -> dict[str, Any]:
    """Ingest matches from a local Cricsheet JSON ZIP archive."""
    path = Path(zip_path)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"ZIP file not found: {zip_path}")

    with path.open("rb") as f:
        return _ingest_zip_stream(
            db=db,
            file_obj=f,
            source_label=f"local_zip:{path.name}",
            league_code=league_code.upper() if league_code else None,
            years=years,
            max_matches=max_matches,
            allowed_formats=allowed_formats,
            team_filter=team_filter,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest local Cricsheet ZIP into CRICKET IQ.")
    parser.add_argument("--zip", required=True, help="Path to Cricsheet JSON ZIP file")
    parser.add_argument("--league", default=None, help="Optional league override (IPL, BBL, T20I, ODI)")
    parser.add_argument("--years", type=int, default=5, help="Rolling year window (default: 5)")
    parser.add_argument("--max-matches", type=int, default=500, help="Max matches to ingest")
    parser.add_argument("--formats", default="T20,IT20,ODI,ODM", help="Comma-separated match_type filter")
    parser.add_argument("--teams", default="", help="Optional comma-separated team filter")
    args = parser.parse_args()

    fmt_tuple = tuple(f.strip().upper() for f in args.formats.split(",") if f.strip())
    team_list = [t.strip() for t in args.teams.split(",") if t.strip()] or None

    with SessionLocal() as db:
        seed_reference_data(db)
        result = ingest_local_cricsheet_zip(
            db=db,
            zip_path=args.zip,
            league_code=args.league,
            years=args.years,
            max_matches=args.max_matches,
            allowed_formats=fmt_tuple,
            team_filter=team_list,
        )
        print(json.dumps(result))


if __name__ == "__main__":
    main()
