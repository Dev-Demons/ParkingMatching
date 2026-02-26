"""Tests for the normalization service.

Verifies that each provider's raw payload is correctly converted
into the canonical NormalizedParkingLot schema.
"""
from datetime import datetime

import pytest

from models.normalized_models import NormalizedParkingLot
from models.raw_models import RawParkingLot
from services.normalization import normalize, normalize_all


# ---------------------------------------------------------------------------
# Fixtures — minimal raw payloads that mirror real provider responses
# ---------------------------------------------------------------------------

AIRPORTPARKING_PAYLOAD = {
    "id": 2224,
    "name": "PARK AC JFK",
    "rate": 38.45,
    "geo": {"latitude": "40.663825", "longitude": "-73.814223"},
    "address": {
        "street": "126-20, 152ND AVE",
        "city": "SOUTH OZONE PARK",
        "state": "New York",
        "state_code": "NY",
        "country": "US",
        "zipcode": "11420",
    },
    "products": {
        "data": [{
            "rate": "38.45",
            "rate_total": 38.45,
            "name": "Valet Uncovered",
        }]
    },
}

SPOTHERO_PAYLOAD = {
    "rates": [{
        "quote": {
            "total_price": {"currency_code": "USD", "value": 39453},
        },
        "transient": {
            "amenities": [
                {"type": "valet", "display_name": "Valet"},
                {"type": "shuttle", "display_name": "Airport Shuttle"},
            ]
        },
    }],
    "facility": {
        "common": {
            "id": "129512",
            "title": "Fairfield Inn New York JFK Airport - Uncovered Valet",
            "addresses": [{
                "id": "149053",
                "street_address": "156-08 Rockaway Blvd",
                "city": "New York",
                "state": "NY",
                "postal_code": "11434",
                "latitude": 40.66635600000001,
                "longitude": -73.78011999999998,
            }],
        }
    },
}

PARKWHIZ_PAYLOAD = {
    "location_id": "8727",
    "name": "JFK Valet Parking",
    "purchase_options": [{
        "price": {"USD": "34.98"},
        "base_price": {"USD": "33.00"},
    }],
    "_embedded": {
        "pw:location": {
            "name": "JFK Valet Parking",
            "address1": "123 Airport Blvd",
            "city": "Jamaica",
            "state": "NY",
            "postal_code": "11430",
            "entrances": [
                {"coordinates": [40.6413, -73.7781]}
            ],
        }
    },
}

CHEAPAIRPORTPARKING_PAYLOAD = {
    "name": "WallyPark Premier Airport Parking",
    "price": 16.68,
    "address": "",
    "latitude": None,
    "longitude": None,
}


def _make_raw(provider: str, payload: dict, provider_id: str = "test-id") -> RawParkingLot:
    return RawParkingLot(
        provider=provider,
        provider_id=provider_id,
        airport_code="JFK",
        raw_payload=payload,
    )


# ---------------------------------------------------------------------------
# airportparking normalizer
# ---------------------------------------------------------------------------

class TestNormalizeAirportParking:
    def test_returns_normalized_lot(self):
        raw = _make_raw("airportparking", AIRPORTPARKING_PAYLOAD, "2224")
        result = normalize(raw)
        assert result is not None
        assert isinstance(result, NormalizedParkingLot)

    def test_price_is_float(self):
        raw = _make_raw("airportparking", AIRPORTPARKING_PAYLOAD, "2224")
        result = normalize(raw)
        assert result.price_total == 38.45
        assert isinstance(result.price_total, float)

    def test_coordinates_parsed(self):
        raw = _make_raw("airportparking", AIRPORTPARKING_PAYLOAD, "2224")
        result = normalize(raw)
        assert result.latitude == pytest.approx(40.663825)
        assert result.longitude == pytest.approx(-73.814223)

    def test_name_preserved(self):
        raw = _make_raw("airportparking", AIRPORTPARKING_PAYLOAD, "2224")
        result = normalize(raw)
        assert result.name == "PARK AC JFK"

    def test_missing_products_returns_none(self):
        bad_payload = {"id": 1, "name": "Test", "geo": {}, "address": {}}
        raw = _make_raw("airportparking", bad_payload)
        result = normalize(raw)
        assert result is None


# ---------------------------------------------------------------------------
# SpotHero normalizer
# ---------------------------------------------------------------------------

class TestNormalizeSpotHero:
    def test_returns_normalized_lot(self):
        raw = _make_raw("spothero", SPOTHERO_PAYLOAD, "129512")
        result = normalize(raw)
        assert result is not None

    def test_cents_converted_to_usd(self):
        """39453 cents == $394.53."""
        raw = _make_raw("spothero", SPOTHERO_PAYLOAD, "129512")
        result = normalize(raw)
        assert result.price_total == pytest.approx(394.53)

    def test_coordinates_from_addresses(self):
        raw = _make_raw("spothero", SPOTHERO_PAYLOAD, "129512")
        result = normalize(raw)
        assert result.latitude == pytest.approx(40.66635600000001)
        assert result.longitude == pytest.approx(-73.78011999999998)

    def test_amenities_extracted(self):
        raw = _make_raw("spothero", SPOTHERO_PAYLOAD, "129512")
        result = normalize(raw)
        assert "valet" in result.amenities
        assert "shuttle" in result.amenities

    def test_missing_price_returns_none(self):
        bad = {"rates": [{"quote": {"total_price": {}}, "transient": {}}],
               "facility": {"common": {"id": "1", "title": "Test", "addresses": []}}}
        raw = _make_raw("spothero", bad)
        result = normalize(raw)
        assert result is None


# ---------------------------------------------------------------------------
# ParkWhiz normalizer
# ---------------------------------------------------------------------------

class TestNormalizeParkWhiz:
    def test_returns_normalized_lot(self):
        raw = _make_raw("parkwhiz", PARKWHIZ_PAYLOAD, "8727")
        result = normalize(raw)
        assert result is not None

    def test_price_string_cast_to_float(self):
        raw = _make_raw("parkwhiz", PARKWHIZ_PAYLOAD, "8727")
        result = normalize(raw)
        assert result.price_total == pytest.approx(34.98)

    def test_coordinates_from_location(self):
        raw = _make_raw("parkwhiz", PARKWHIZ_PAYLOAD, "8727")
        result = normalize(raw)
        assert result.latitude == pytest.approx(40.6413)
        assert result.longitude == pytest.approx(-73.7781)

    def test_missing_price_returns_none(self):
        bad = {"location_id": "1", "purchase_options": [], "location": {}}
        raw = _make_raw("parkwhiz", bad)
        result = normalize(raw)
        assert result is None


# ---------------------------------------------------------------------------
# CheapAirportParking normalizer
# ---------------------------------------------------------------------------

class TestNormalizeCheapAirportParking:
    def test_returns_normalized_lot(self):
        raw = _make_raw("cheapairportparking", CHEAPAIRPORTPARKING_PAYLOAD, "wallypark")
        result = normalize(raw)
        assert result is not None

    def test_price_preserved(self):
        raw = _make_raw("cheapairportparking", CHEAPAIRPORTPARKING_PAYLOAD, "wallypark")
        result = normalize(raw)
        assert result.price_total == pytest.approx(16.68)

    def test_coordinates_are_none(self):
        """CheapAirportParking never provides coordinates."""
        raw = _make_raw("cheapairportparking", CHEAPAIRPORTPARKING_PAYLOAD, "wallypark")
        result = normalize(raw)
        assert result.latitude is None
        assert result.longitude is None

    def test_missing_price_returns_none(self):
        bad = {"name": "Test Lot", "price": None, "address": ""}
        raw = _make_raw("cheapairportparking", bad)
        result = normalize(raw)
        assert result is None


# ---------------------------------------------------------------------------
# normalize_all batch helper
# ---------------------------------------------------------------------------

class TestNormalizeAll:
    def test_returns_only_successful(self):
        raws = [
            _make_raw("airportparking", AIRPORTPARKING_PAYLOAD, "2224"),
            _make_raw("spothero", SPOTHERO_PAYLOAD, "129512"),
            _make_raw("airportparking", {"id": 99, "name": "Bad"}, "99"),  # no price
        ]
        results = normalize_all(raws)
        assert len(results) == 2

    def test_unknown_provider_skipped(self):
        raw = RawParkingLot(
            provider="unknown_provider",
            provider_id="1",
            airport_code="JFK",
            raw_payload={},
        )
        results = normalize_all([raw])
        assert results == []

    def test_empty_input_returns_empty(self):
        assert normalize_all([]) == []
