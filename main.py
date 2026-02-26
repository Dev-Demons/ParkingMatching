"""
Parking Quote Aggregation — Entry Point

Usage:
    python -m parking_matching.main
    python -m parking_matching.main --airports JFK LAX
    python -m parking_matching.main --airports JFK --start 2026-02-25 --end 2026-02-26
    python -m parking_matching.main --airports JFK --clear

Pipeline:
    1. Fetch raw lots from all providers
    2. Normalize to canonical schema
    3. Store normalized lots
    4. Run matching engine
    5. Store match results
    6. Aggregate into canonical facilities
    7. Export output/matches.json
"""

import argparse
import json
import logging
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from config import (
    AIRPORT_COORDS,
    DB_PATH,
    DEFAULT_AIRPORTS,
    DEFAULT_END_TIME,
    DEFAULT_START_TIME,
    OUTPUT_DIR,
)
from providers.airportparking import AirportParkingProvider
from providers.cheap_airport_parking import CheapAirportParkingProvider
from providers.parkwhiz import ParkWhizProvider
from providers.spothero import SpotHeroProvider
from services.matcher import aggregate, find_matches
from services.normalization import normalize_all
from storage.database import Database

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Providers registry
# ---------------------------------------------------------------------------

PROVIDERS = [
    AirportParkingProvider(),
    SpotHeroProvider(),
    ParkWhizProvider(),
    CheapAirportParkingProvider(),
]


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

def run(
    airports: list[str],
    start_time: datetime,
    end_time: datetime,
    clear_db: bool = False,
) -> None:
    db = Database(DB_PATH)

    if clear_db:
        db.clear()
        logger.info("Database cleared")

    all_normalized = []

    # Step 1 + 2: Fetch and normalize
    for airport_code in airports:
        coords = AIRPORT_COORDS.get(airport_code.upper())
        if not coords:
            logger.warning(f"No coordinates configured for {airport_code} — skipping lat/lng providers")

        lat = coords["lat"] if coords else None
        lng = coords["lng"] if coords else None

        logger.info(f"=== Fetching {airport_code} ===")

        for provider in PROVIDERS:
            logger.info(f"  [{provider.name}] fetching ...")
            try:
                raw_lots = provider.fetch(
                    airport_code=airport_code,
                    start_time=start_time,
                    end_time=end_time,
                    lat=lat,
                    lng=lng,
                )
            except Exception as e:
                logger.error(f"  [{provider.name}] fetch error: {e}")
                continue

            normalized = normalize_all(raw_lots)
            logger.info(f"  [{provider.name}] {len(raw_lots)} raw -> {len(normalized)} normalized")
            all_normalized.extend(normalized)

    if not all_normalized:
        logger.error("No lots fetched. Exiting.")
        sys.exit(1)

    # Step 3: Store normalized lots
    db.insert_lots(all_normalized)

    # Step 4: Match
    logger.info("=== Running matcher ===")
    matches = find_matches(all_normalized)
    logger.info(f"Found {len(matches)} matches")

    # Step 5: Store matches
    if matches:
        db.insert_matches(matches)

    # Step 6: Aggregate
    logger.info("=== Aggregating ===")
    facilities = aggregate(all_normalized, matches)
    logger.info(f"Aggregated into {len(facilities)} canonical facilities")

    if facilities:
        db.insert_aggregated(facilities)

    # Step 7: Export JSON output
    _export_output(all_normalized, matches, facilities)

    logger.info("=== Done ===")


def _export_output(normalized, matches, facilities) -> None:
    """Write normalized data and matches to output/ as JSON files."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # normalized_data.json
    norm_path = OUTPUT_DIR / "normalized_data.json"
    with open(norm_path, "w") as f:
        json.dump(
            [_lot_to_dict(lot) for lot in normalized],
            f, indent=2, default=str,
        )
    logger.info(f"Exported {len(normalized)} normalized lots -> {norm_path}")

    # matches.json
    matches_path = OUTPUT_DIR / "matches.json"
    with open(matches_path, "w") as f:
        json.dump(
            [
                {
                    "lot_a": f"{m.lot_a.provider}:{m.lot_a.name}",
                    "lot_b": f"{m.lot_b.provider}:{m.lot_b.name}",
                    "score": m.score,
                    "geo_distance_meters": m.geo_distance_meters,
                    "name_similarity": m.name_similarity,
                    "match_method": m.match_method,
                }
                for m in matches
            ],
            f, indent=2,
        )
    logger.info(f"Exported {len(matches)} matches -> {matches_path}")

    # aggregated.json
    agg_path = OUTPUT_DIR / "aggregated.json"
    with open(agg_path, "w") as f:
        json.dump(
            [
                {
                    "canonical_name": fac.canonical_name,
                    "airport_code": fac.airport_code,
                    "latitude": fac.latitude,
                    "longitude": fac.longitude,
                    "providers": fac.providers,
                    "cheapest_provider": fac.cheapest_provider,
                    "confidence_score": fac.confidence_score,
                }
                for fac in facilities
            ],
            f, indent=2,
        )
    logger.info(f"Exported {len(facilities)} aggregated facilities -> {agg_path}")


def _lot_to_dict(lot) -> dict:
    return {
        "provider": lot.provider,
        "provider_location_id": lot.provider_location_id,
        "airport_code": lot.airport_code,
        "name": lot.name,
        "latitude": lot.latitude,
        "longitude": lot.longitude,
        "address": lot.address,
        "city": lot.city,
        "state": lot.state,
        "postal_code": lot.postal_code,
        "price_total": lot.price_total,
        "currency": lot.currency,
        "amenities": lot.amenities,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch, normalize, and match airport parking quotes across providers."
    )
    parser.add_argument(
        "--airports",
        nargs="+",
        default=DEFAULT_AIRPORTS,
        help=f"Airport codes to fetch (default: {DEFAULT_AIRPORTS})",
    )
    parser.add_argument(
        "--start",
        type=lambda s: datetime.strptime(s, "%Y-%m-%d").replace(hour=14),
        default=DEFAULT_START_TIME,
        help="Start datetime YYYY-MM-DD (default: today 14:00)",
    )
    parser.add_argument(
        "--end",
        type=lambda s: datetime.strptime(s, "%Y-%m-%d").replace(hour=14),
        default=DEFAULT_END_TIME,
        help="End datetime YYYY-MM-DD (default: tomorrow 14:00)",
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Clear the database before running",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    run(
        airports=args.airports,
        start_time=args.start,
        end_time=args.end,
        clear_db=args.clear,
    )
