import logging
from datetime import datetime
from typing import Optional

import requests

from models.raw_models import RawParkingLot
from providers.base import BaseProvider

logger = logging.getLogger(__name__)


class SpotHeroProvider(BaseProvider):
    """
    Adapter for SpotHero

    API type:  Clean JSON REST API (XHR)
    Endpoint:  GET https://api.spothero.com/v2/search/transient
    Price:     Integer cents — must divide by 100
                 e.g. 39453 -> $394.53
    Coords:    facility.common.addresses[0].latitude / longitude
    Params:    iata (airport code), starts (ISO8601), ends (ISO8601)
               No lat/lng required — airport code is sufficient
    """

    BASE_URL = "https://api.spothero.com/v2/search/airport"

    HEADERS = {
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Connection": "keep-alive",
        "Origin": "https://spothero.com",
        "Referer": "https://spothero.com/",
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-site",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/143.0.0.0 Safari/537.36"
        ),
        "sec-ch-ua": '"Google Chrome";v="143", "Chromium";v="143", "Not A(Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
    }

    @property
    def name(self) -> str:
        return "spothero"

    def fetch(
        self,
        airport_code: str,
        start_time: datetime,
        end_time: datetime,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
    ) -> list[RawParkingLot]:
        # SpotHero expects ISO 8601 without microseconds, e.g. 2026-02-26T12:00:00
        def _iso(dt: datetime) -> str:
            return dt.strftime("%Y-%m-%dT%H:%M:%S")

        # Use /airport endpoint with IATA code — no lat/lng needed
        # Returns all airport parking lots directly
        params = {
            "iata": airport_code.upper(),
            "starts": _iso(start_time),
            "ends": _iso(end_time),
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

        results = resp.json().get("results", [])
        logger.info(f"[{self.name}] Found {len(results)} lots")

        return [
            RawParkingLot(
                provider=self.name,
                provider_id=str(
                    result.get("facility", {}).get("common", {}).get("id", "")
                ),
                airport_code=airport_code.upper(),
                raw_payload=result,
            )
            for result in results
        ]

