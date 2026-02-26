import json
import logging
import re
import time
from datetime import datetime
from typing import Optional

import requests
from bs4 import BeautifulSoup

from models.raw_models import RawParkingLot
from providers.base import BaseProvider

logger = logging.getLogger(__name__)


class AirportParkingProvider(BaseProvider):
    """
    Adapter for airportparking.com

    API type:  Server-rendered HTML with structured JSON embedded
               inside a <script> tag as window.microsite.search
    Endpoint:  GET /search?checkindate=...&checkoutdate=...&airport=JFK
    Price:     Float USD (e.g. 153.86)
    Coords:    geo.latitude / geo.longitude
    """

    BASE_URL = "https://airportparking.com/search"

    # Browser-like headers required — server blocks bot-like requests
    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/122.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }

    @property
    def name(self) -> str:
        return "airportparking"

    def fetch(
        self,
        airport_code: str,
        start_time: datetime,
        end_time: datetime,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
    ) -> list[RawParkingLot]:
        # airportparking.com requires a 3-step flow (confirmed via live testing):
        #   1. GET /<airport> — acquires session cookie + CSRF token
        #   2. POST /search   — returns JSON {"redirect": "<url-with-token>"}
        #   3. GET <redirect>  — returns HTML with microsite.search data
        code_lower = airport_code.lower()
        session = requests.Session()
        session.headers.update(self.HEADERS)

        logger.info(f"[{self.name}] Fetching {airport_code} ...")

        # Step 1 — land on airport page to get session cookie + CSRF token
        try:
            landing = session.get(
                f"https://airportparking.com/{code_lower}",
                timeout=15,
            )
            landing.raise_for_status()
        except requests.RequestException as e:
            logger.error(f"[{self.name}] Step-1 landing page failed: {e}")
            return []

        csrf_match = re.search(r'"csrfToken"\s*:\s*"([^"]+)"', landing.text)
        csrf_token = csrf_match.group(1) if csrf_match else ""
        if not csrf_token:
            logger.warning(f"[{self.name}] Could not find CSRF token")

        # Step 2 — POST /search to get a redirect URL containing a one-time token
        try:
            post_resp = session.post(
                self.BASE_URL,
                data={
                    "_token": csrf_token,
                    "checkindate": start_time.strftime("%Y-%m-%d"),
                    "checkoutdate": end_time.strftime("%Y-%m-%d"),
                    "airport": code_lower,
                },
                headers={
                    "X-CSRF-TOKEN": csrf_token,
                    "X-Requested-With": "XMLHttpRequest",
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "application/json, text/javascript",
                    "Referer": f"https://airportparking.com/{code_lower}",
                },
                timeout=15,
            )
            post_resp.raise_for_status()
            redirect_url = post_resp.json().get("redirect")
        except (requests.RequestException, ValueError) as e:
            logger.error(f"[{self.name}] Step-2 POST /search failed: {e}")
            return []

        if not redirect_url:
            logger.error(f"[{self.name}] No redirect URL in POST response")
            return []

        # Step 3 — follow the redirect URL (which contains the token)
        try:
            session.headers.update({
                "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
                "Referer": f"https://airportparking.com/{code_lower}",
            })
            resp = session.get(redirect_url, timeout=15)
            resp.raise_for_status()
        except requests.RequestException as e:
            logger.error(f"[{self.name}] Step-3 redirect failed: {e}")
            return []

        lots = self._extract_lots(resp.text)
        logger.info(f"[{self.name}] Found {len(lots)} lots")
        return [
            RawParkingLot(
                provider=self.name,
                provider_id=str(lot.get("id", "")),
                airport_code=airport_code.upper(),
                raw_payload=lot,
            )
            for lot in lots
        ]

    def _extract_lots(self, html: str) -> list[dict]:
        """
        Extract the structured JSON from window.microsite.search
        embedded inside a <script> tag in the HTML response.

        Real HTML shape (from reconnaissance):
            microsite.search = { "meta": {...}, "airport": {...}, "results": [...] };
        Lots live in results[] with fields: id, name, rate, geo, address, products.
        """
        soup = BeautifulSoup(html, "html.parser")
        for script in soup.find_all("script"):
            src = script.string or ""
            if "microsite.search" not in src:
                continue

            # Find the opening brace of the assignment value
            m = re.search(r"microsite\.search\s*=\s*(\{)", src)
            if not m:
                continue

            # Use brace-counting to find the matching closing brace.
            # Regex lazy/greedy both fail on nested JSON — this is reliable.
            start = m.start(1)
            depth = 0
            end = start
            for i, ch in enumerate(src[start:]):
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                if depth == 0:
                    end = start + i + 1
                    break

            try:
                data = json.loads(src[start:end])
                results = data.get("results") or []
                logger.debug(
                    f"[{self.name}] microsite.search has {len(results)} results"
                )
                return results
            except json.JSONDecodeError as e:
                logger.error(f"[{self.name}] JSON parse error: {e}")
                return []

        logger.warning(f"[{self.name}] Could not find microsite.search in HTML")
        return []
