import logging
import re
from datetime import datetime
from typing import Optional

import requests
from bs4 import BeautifulSoup

from models.raw_models import RawParkingLot
from providers.base import BaseProvider

logger = logging.getLogger(__name__)


class CheapAirportParkingProvider(BaseProvider):
    """
    Adapter for cheapairportparking.org  (note: .org not .com)

    API type:  Legacy PHP server-rendered HTML — pure DOM scraping
    Endpoint:  GET /parking/find.php?airport=JFK&FromDate=MM/DD/YYYY&ToDate=...
    Price:     Split across two <span> tags inside .dayrate div
    Coords:    Not available — lat/lng will always be None
    Risk:      HIGH — fragile to layout changes, no stable JSON contract

    Note: Because coordinates are unavailable, matching for this provider
          falls back to name-only fuzzy matching at a higher threshold (90%).
    """

    # Real domain is .org (confirmed from recon: window.open calls use .org)
    BASE_URL = "https://www.cheapairportparking.org/parking/find.php"
    INDEX_URL = "https://www.cheapairportparking.org/parking/index.php"

    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/143.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "same-origin",
        "Sec-Fetch-User": "?1",
        "sec-ch-ua": '"Google Chrome";v="143", "Chromium";v="143", "Not A(Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
    }

    @property
    def name(self) -> str:
        return "cheapairportparking"

    def fetch(
        self,
        airport_code: str,
        start_time: datetime,
        end_time: datetime,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
    ) -> list[RawParkingLot]:
        # Real URL params from recon capture:
        # /parking/find.php?airport=JFK
        #   &FromDateNice=Feb+25&FromDate=02%2F25%2F2026&from_time=12
        #   &ToDateNice=Feb+26&ToDate=02%2F26%2F2026&to_time=12
        def _nice_date(dt: datetime) -> str:
            return dt.strftime("%b") + " " + str(dt.day)

        params = {
            "airport": airport_code.upper(),
            "FromDateNice": _nice_date(start_time),
            "FromDate": start_time.strftime("%m/%d/%Y"),
            "from_time": 12,
            "ToDateNice": _nice_date(end_time),
            "ToDate": end_time.strftime("%m/%d/%Y"),
            "to_time": 12,
            "promo": "",
            "id_lot": "",
        }

        logger.info(f"[{self.name}] Fetching {airport_code} ...")

        # Site requires session cookies set from the index page first
        session = requests.Session()
        session.headers.update(self.HEADERS)
        try:
            session.get(self.INDEX_URL, timeout=15)
        except requests.RequestException:
            pass  # best-effort

        session.headers.update({"Referer": self.INDEX_URL})

        try:
            resp = session.get(
                self.BASE_URL,
                params=params,
                timeout=15,
            )
            resp.raise_for_status()
        except requests.RequestException as e:
            logger.error(f"[{self.name}] Request failed: {e}")
            return []

        lots = self._scrape_lots(resp.text)
        logger.info(f"[{self.name}] Found {len(lots)} lots")

        return [
            RawParkingLot(
                provider=self.name,
                # No stable ID — derive from slugified name
                provider_id=re.sub(r"\W+", "-", lot.get("name", "").lower()).strip("-"),
                airport_code=airport_code.upper(),
                raw_payload=lot,
            )
            for lot in lots
        ]

    def _scrape_lots(self, html: str) -> list[dict]:
        """
        Scrape parking lot listings from the HTML response.
        Extracts: name, price, address.
        Coordinates are not available from this provider.
        """
        soup = BeautifulSoup(html, "html.parser")
        lots = []

        # Real HTML structure (confirmed from recon):
        #   <div class="listing [coveredself|inself|...] available" ...>
        #     <div class="lot-name">WallyPark Premier Airport Parking</div>
        #     <div class="dayrate">
        #       <span style="font-size:24px;">$16</span>
        #       <span style="font-size:18px;">.68 total</span>
        #     </div>
        #   </div>
        # Note: select all div.listing (not just .available) to be resilient
        for container in soup.select("div.listing"):
            try:
                name_el = container.select_one(".lot-name")
                # Price is split across two <span> tags inside .dayrate
                dayrate_el = container.select_one(".dayrate")

                name = name_el.get_text(strip=True) if name_el else ""

                price_text = ""
                if dayrate_el:
                    # Concatenate all text nodes inside .dayrate to get e.g. "$16.68 total"
                    price_text = dayrate_el.get_text(separator="", strip=True)

                # Strip "$", letters, spaces — keep digits and dot
                price_clean = re.sub(r"[^\d.]", "", price_text)
                # Remove any trailing dots from partial matches
                price_clean = price_clean.strip(".")
                price = float(price_clean) if price_clean else None

                if name and price is not None:
                    lots.append({
                        "name": name,
                        "price": price,
                        "address": "",
                        "latitude": None,   # Not available from this provider
                        "longitude": None,
                    })
            except Exception as e:
                logger.warning(f"[{self.name}] Failed to parse lot: {e}")
                continue

        return lots
