"""Unit tests for provider adapters.

All tests operate on real captured API responses stored in sample_data/*.md,
so they run entirely offline — no network calls needed.

File layout of each .md capture:
  Line 1:  metadata comment (dates / airport)
  Line 2:  URL used for capture  (or blank)
  Line 3+: raw HTML / JSON body
"""
from datetime import datetime
from pathlib import Path

import pytest

from providers.airportparking import AirportParkingProvider
from providers.cheap_airport_parking import CheapAirportParkingProvider
from providers.parkwhiz import ParkWhizProvider
from providers.spothero import SpotHeroProvider

# Root of the test capture directory
TEST_DIR = Path(__file__).parents[1] / "sample_data"


def _load_fixture(filename: str, skip_lines: int = 2) -> str:
    """Read a .md capture file, stripping the markdown header lines."""
    path = TEST_DIR / filename
    if not path.exists():
        pytest.skip(f"Fixture not found: {path}")
    lines = path.read_text(encoding="utf-8").splitlines()
    return "\n".join(lines[skip_lines:])


# ---------------------------------------------------------------------------
# airportparking.com
# ---------------------------------------------------------------------------

class TestAirportParkingProvider:
    def setup_method(self):
        self.provider = AirportParkingProvider()

    def test_name(self):
        assert self.provider.name == "airportparking"

    def test_extract_lots_returns_list(self):
        html = _load_fixture("airportparking.md")
        lots = self.provider._extract_lots(html)
        assert isinstance(lots, list)

    def test_extract_lots_finds_results(self):
        html = _load_fixture("airportparking.md")
        lots = self.provider._extract_lots(html)
        assert len(lots) > 0, "Should find at least one lot from real HTML"

    def test_lots_have_required_fields(self):
        html = _load_fixture("airportparking.md")
        lots = self.provider._extract_lots(html)
        for lot in lots:
            assert "id" in lot, f"Missing 'id' in lot: {lot.keys()}"
            assert "name" in lot, f"Missing 'name' in lot: {lot.keys()}"
            assert "geo" in lot, f"Missing 'geo' in lot: {lot.keys()}"

    def test_lots_have_price(self):
        html = _load_fixture("airportparking.md")
        lots = self.provider._extract_lots(html)
        priced = [
            lot for lot in lots
            if (lot.get("products") or {}).get("data") or lot.get("rate")
        ]
        assert len(priced) > 0, "No lots with price data found"

    def test_empty_html_returns_empty_list(self):
        assert self.provider._extract_lots("") == []

    def test_html_without_microsite_returns_empty_list(self):
        assert self.provider._extract_lots("<html><body>no data</body></html>") == []


# ---------------------------------------------------------------------------
# SpotHero
# ---------------------------------------------------------------------------

class TestSpotHeroProvider:
    def setup_method(self):
        self.provider = SpotHeroProvider()

    def _load_json(self):
        import json
        raw = _load_fixture("spothero.md")
        # The fixture has a small adapter-example JSON first, then the real
        # full API response which starts with {"tracking": ...}.
        # Find the block that contains the 'tracking' key.
        start = raw.find('{"tracking"')
        if start == -1:
            # fallback: try finding it after the first closing }
            first_end = raw.find("}")
            start = raw.find("{", first_end + 1)
        if start == -1:
            pytest.skip("Could not locate real API JSON in spothero.md fixture")
        return json.loads(raw[start:])

    def test_name(self):
        assert self.provider.name == "spothero"

    def test_fixture_has_results_key(self):
        data = self._load_json()
        assert "results" in data

    def test_results_have_facility(self):
        data = self._load_json()
        for result in data["results"]:
            assert "facility" in result
            assert "common" in result["facility"]

    def test_results_have_price_cents(self):
        data = self._load_json()
        for result in data["results"]:
            rates = result.get("rates") or []
            if rates:
                price = rates[0]["quote"]["total_price"]["value"]
                assert isinstance(price, int), "SpotHero price should be integer cents"
                assert price > 0

    def test_price_cents_to_usd(self):
        """Verify cents-to-USD conversion is correct."""
        data = self._load_json()
        result = data["results"][0]
        price_cents = result["rates"][0]["quote"]["total_price"]["value"]
        price_usd = price_cents / 100.0
        assert price_usd > 1.0, "USD price should be > $1"

    def test_facility_has_coordinates(self):
        data = self._load_json()
        result = data["results"][0]
        addresses = result["facility"]["common"]["addresses"]
        assert len(addresses) > 0
        addr = addresses[0]
        assert "latitude" in addr
        assert "longitude" in addr
        assert isinstance(addr["latitude"], float)


# ---------------------------------------------------------------------------
# ParkWhiz
# ---------------------------------------------------------------------------

class TestParkWhizProvider:
    def setup_method(self):
        self.provider = ParkWhizProvider()

    def _load_json(self):
        import json
        raw = _load_fixture("parkwhiz.md", skip_lines=0)
        start = raw.find("{")
        if start == -1:
            pytest.skip("Could not locate JSON in parkwhiz.md fixture")
        # Use brace-counting to extract the first complete JSON object,
        # ignoring any extra markdown/text that follows it.
        depth, end = 0, start
        for i, ch in enumerate(raw[start:], start):
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    end = i
                    break
        return json.loads(raw[start:end + 1])

    def test_name(self):
        assert self.provider.name == "parkwhiz"

    def test_fixture_has_data_key(self):
        data = self._load_json()
        # ParkWhiz response has either 'data' array or 'curated_data'
        assert "data" in data or "curated_data" in data

    def test_curated_cheapest_has_price(self):
        data = self._load_json()
        cheapest = data.get("curated_data", {}).get("cheapest", {})
        options = cheapest.get("purchase_options", [])
        if options:
            price_str = options[0]["price"]["USD"]
            assert float(price_str) > 0

    def test_price_is_string_usd(self):
        """ParkWhiz encodes price as a string — verify cast to float works."""
        data = self._load_json()
        cheapest = data.get("curated_data", {}).get("cheapest", {})
        options = cheapest.get("purchase_options", [])
        if not options:
            pytest.skip("No purchase_options in fixture")
        raw_price = options[0]["price"]["USD"]
        assert isinstance(raw_price, str)
        assert float(raw_price) > 0


# ---------------------------------------------------------------------------
# CheapAirportParking
# ---------------------------------------------------------------------------

class TestCheapAirportParkingProvider:
    def setup_method(self):
        self.provider = CheapAirportParkingProvider()

    def test_name(self):
        assert self.provider.name == "cheapairportparking"

    def test_scrape_lots_returns_list(self):
        html = _load_fixture("cheapairportparking.md")
        lots = self.provider._scrape_lots(html)
        assert isinstance(lots, list)

    def test_scrape_lots_finds_results(self):
        html = _load_fixture("cheapairportparking.md")
        lots = self.provider._scrape_lots(html)
        assert len(lots) > 0, "Should find at least one lot from real HTML"

    def test_lots_have_name_and_price(self):
        html = _load_fixture("cheapairportparking.md")
        lots = self.provider._scrape_lots(html)
        for lot in lots:
            assert lot.get("name"), f"Missing name: {lot}"
            assert lot.get("price") is not None, f"Missing price: {lot}"
            assert isinstance(lot["price"], float)

    def test_lots_have_no_coordinates(self):
        """CheapAirportParking does not provide lat/lng."""
        html = _load_fixture("cheapairportparking.md")
        lots = self.provider._scrape_lots(html)
        for lot in lots:
            assert lot.get("latitude") is None
            assert lot.get("longitude") is None

    def test_empty_html_returns_empty_list(self):
        assert self.provider._scrape_lots("") == []
