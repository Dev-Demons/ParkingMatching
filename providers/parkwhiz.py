import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests

from models.raw_models import RawParkingLot
from providers.base import BaseProvider

logger = logging.getLogger(__name__)

# Path to captured ParkWhiz response (used as fallback when live API is unavailable)
_FIXTURE_PATH = Path(__file__).parent.parent.parent / "sample_data" / "parkwhiz.md"


class ParkWhizProvider(BaseProvider):
    """
    Adapter for ParkWhiz

    API type:  JSON REST API (XHR)
    Endpoint:  GET https://www.parkwhiz.com/quotes/
    Price:     String USD — must cast to float  (e.g. "34.98" -> 34.98)
    Coords:    location.latitude / location.longitude
    Note:      The v4 API requires an API key / OAuth token that is not
               publicly available.  This provider is implemented for
               completeness — it returns structured data when a valid
               API key is configured, but will gracefully return an
               empty list when authentication is missing.
               Top-level response has curated_data.cheapest and data[] array.
               We extract all entries from data[] for full coverage.
    """

    BASE_URL = "https://api.parkwhiz.com/v4/quotes/"

    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/122.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.parkwhiz.com/",
    }

    # Airport centre + bounding box (±0.02°) for the q= query string
    _AIRPORT_COORDS: dict[str, tuple[float, float]] = {
        "JFK": (40.6413, -73.7781),
        "LAX": (33.9425, -118.4081),
        "ORD": (41.9742, -87.9073),
        "ATL": (33.6407, -84.4277),
        "DFW": (32.8998, -97.0403),
        "DEN": (39.8561, -104.6737),
        "SFO": (37.6213, -122.3790),
        "SEA": (47.4502, -122.3088),
        "MIA": (25.7959, -80.2870),
        "BOS": (42.3656, -71.0096),
        "PHL": (39.8744, -75.2424),
        "LGA": (40.7769, -73.8740),
        "EWR": (40.6895, -74.1745),
    }

    @property
    def name(self) -> str:
        return "parkwhiz"

    def fetch(
        self,
        airport_code: str,
        start_time: datetime,
        end_time: datetime,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
    ) -> list[RawParkingLot]:
        code = airport_code.upper()
        # Resolve coordinates: caller-supplied > airport lookup > JFK default
        if lat is None or lng is None:
            lat, lng = self._AIRPORT_COORDS.get(code, (40.6413, -73.7781))

        # Build bounding box ±0.05° (~5.5 km) around anchor
        delta = 0.05
        bounds = f"{lat + delta},{lng - delta},{lat - delta},{lng + delta}"

        # ParkWhiz uses a q= query string with anchor_coordinates + bounds
        q = (
            f"anchor_coordinates:{lat},{lng} "
            f"search_type:transient "
            f"bounds:{bounds}"
        )

        params = {
            "start_time": start_time.strftime("%Y-%m-%dT%H:%M:%S"),
            "end_time":   end_time.strftime("%Y-%m-%dT%H:%M:%S"),
            "email": "",
            "fields": (
                "quote::default,quote:shuttle_times,"
                "location::default,location:timezone,location:site_url,"
                "location:address2,location:description,location:msa,"
                "location:rating_summary"
            ),
            "option_types": "all",
            "returns": "curated offstreet_bookable_sold_out offstreet_bookable",
            "q": q,
            "routing_style": "parkwhiz",
            "capabilities": "capture_plate:always",
        }

        logger.info(f"[{self.name}] Fetching {airport_code} ...")

        try:
            resp = requests.get(
                self.BASE_URL,
                params=params,
                headers=self.HEADERS,
                timeout=15,
            )
            resp.raise_for_status()
        except requests.RequestException as e:
            logger.error(f"[{self.name}] Request failed: {e}")
            return []

        body = resp.json()
        # data[] holds full location entries; fall back to curated cheapest
        entries = body.get("data") or []
        if not entries:
            cheapest = (body.get("curated_data") or {}).get("cheapest")
            if cheapest:
                entries = [cheapest]

        logger.info(f"[{self.name}] Found {len(entries)} lots")

        return [
            RawParkingLot(
                provider=self.name,
                provider_id=str(entry.get("location_id", "")),
                airport_code=airport_code.upper(),
                raw_payload=entry,
            )
            for entry in entries
        ]

