import logging
from datetime import datetime, timezone
from typing import Optional

from models.normalized_models import NormalizedParkingLot
from models.raw_models import RawParkingLot

logger = logging.getLogger(__name__)


def normalize(raw: RawParkingLot) -> Optional[NormalizedParkingLot]:
    """
    Dispatch normalization to the correct provider handler.
    Returns None if normalization fails — caller should skip and log.
    """
    handlers = {
        "airportparking":     _normalize_airportparking,
        "spothero":           _normalize_spothero,
        "parkwhiz":           _normalize_parkwhiz,
        "cheapairportparking": _normalize_cheapairportparking,
    }

    handler = handlers.get(raw.provider)
    if not handler:
        logger.warning(f"No normalizer for provider: {raw.provider}")
        return None

    try:
        return handler(raw)
    except Exception as e:
        logger.error(f"[{raw.provider}] Normalization failed for {raw.provider_id}: {e}")
        return None


def normalize_all(raws: list[RawParkingLot]) -> list[NormalizedParkingLot]:
    """
    Normalize a list of raw lots, silently dropping any that fail.
    """
    results = []
    for raw in raws:
        normalized = normalize(raw)
        if normalized is not None:
            results.append(normalized)
    return results


# ---------------------------------------------------------------------------
# Per-provider normalizers
# ---------------------------------------------------------------------------

def _normalize_airportparking(raw: RawParkingLot) -> Optional[NormalizedParkingLot]:
    """
    airportparking.com — embedded JSON from <script> tag
    Price:   float USD directly
    Coords:  geo.latitude / geo.longitude
    Address: address.street / city / state / postal_code
    """
    p = raw.raw_payload

    geo = p.get("geo") or {}
    address = p.get("address") or {}

    # Price: first available product rate_total
    price = None
    products = p.get("products") or {}
    data = products.get("data") or []
    if data:
        price = _to_float(data[0].get("rate_total"))

    if price is None:
        logger.warning(f"[airportparking] No price for {raw.provider_id}")
        return None

    return NormalizedParkingLot(
        provider=raw.provider,
        provider_location_id=raw.provider_id,
        airport_code=raw.airport_code,
        name=p.get("name", "").strip(),
        latitude=_to_float(geo.get("latitude")),
        longitude=_to_float(geo.get("longitude")),
        address=address.get("street", "").strip(),
        city=address.get("city", "").strip(),
        state=address.get("state", "").strip(),
        postal_code=address.get("postal_code", "").strip(),
        price_total=price,
        currency="USD",
        amenities=[],
        fetched_at=datetime.now(timezone.utc),
    )


def _normalize_spothero(raw: RawParkingLot) -> Optional[NormalizedParkingLot]:
    """
    SpotHero — clean JSON API
    Price:   integer cents -> divide by 100
             e.g. 39453 -> $394.53
    Coords:  facility.common.addresses[0].latitude / longitude
    """
    p = raw.raw_payload

    facility = p.get("facility") or {}
    common = facility.get("common") or {}
    addresses = common.get("addresses") or []
    addr = addresses[0] if addresses else {}

    rates = p.get("rates") or []
    rate = rates[0] if rates else {}
    quote = rate.get("quote") or {}
    total_price = quote.get("total_price") or {}

    # Price in integer cents
    price_cents = total_price.get("value")
    if price_cents is None:
        logger.warning(f"[spothero] No price for {raw.provider_id}")
        return None
    price = price_cents / 100.0

    # Amenities from transient block
    transient = rate.get("transient") or {}
    amenities = [
        a.get("type", "") for a in (transient.get("amenities") or [])
    ]

    return NormalizedParkingLot(
        provider=raw.provider,
        provider_location_id=raw.provider_id,
        airport_code=raw.airport_code,
        name=common.get("title", "").strip(),
        latitude=_to_float(addr.get("latitude")),
        longitude=_to_float(addr.get("longitude")),
        address=addr.get("street_address", "").strip(),
        city=addr.get("city", "").strip(),
        state=addr.get("state", "").strip(),
        postal_code=addr.get("zipcode", "").strip(),
        price_total=price,
        currency="USD",
        amenities=amenities,
        fetched_at=datetime.now(timezone.utc),
    )


def _normalize_parkwhiz(raw: RawParkingLot) -> Optional[NormalizedParkingLot]:
    """
    ParkWhiz — JSON API, data[] array
    Price:   string USD -> float
             e.g. "34.98" -> 34.98
    Coords:  location.latitude / location.longitude
    """
    p = raw.raw_payload

    # Location data lives under _embedded["pw:location"]
    loc = (p.get("_embedded") or {}).get("pw:location") or {}
    purchase_options = p.get("purchase_options") or []
    option = purchase_options[0] if purchase_options else {}
    price_block = option.get("price") or {}

    price_str = price_block.get("USD")
    if price_str is None:
        logger.warning(f"[parkwhiz] No price for {raw.provider_id}")
        return None
    price = _to_float(price_str)
    if price is None or price == 0.0:
        logger.warning(f"[parkwhiz] Invalid price ({price_str}) for {raw.provider_id}, skipping")
        return None

    # Name: top-level "name" field (display name), fall back to loc["name"]
    name = (p.get("name") or loc.get("name") or "").strip()

    # Address fields are directly on pw:location
    address_str = loc.get("address1", "")
    city = loc.get("city", "")
    state = loc.get("state", "")
    postal_code = loc.get("postal_code", "")

    # Coordinates are in pw:location["entrances"][0]["coordinates"] = [lat, lng]
    lat, lng = None, None
    entrances = loc.get("entrances") or []
    if entrances:
        coords = entrances[0].get("coordinates") or []
        if len(coords) >= 2:
            lat = _to_float(coords[0])
            lng = _to_float(coords[1])

    return NormalizedParkingLot(
        provider=raw.provider,
        provider_location_id=raw.provider_id,
        airport_code=raw.airport_code,
        name=name,
        latitude=lat,
        longitude=lng,
        address=address_str.strip(),
        city=city.strip(),
        state=state.strip(),
        postal_code=postal_code.strip(),
        price_total=price,
        currency="USD",
        amenities=[],
        fetched_at=datetime.now(timezone.utc),
    )


def _normalize_cheapairportparking(raw: RawParkingLot) -> Optional[NormalizedParkingLot]:
    """
    cheapairportparking.com — pure HTML scrape
    Price:   float (already cleaned by scraper)
    Coords:  None — not available from this provider
             Matching falls back to name-only at higher threshold (90%)
    """
    p = raw.raw_payload

    price = _to_float(p.get("price"))
    if price is None:
        logger.warning(f"[cheapairportparking] No price for {raw.provider_id}")
        return None

    return NormalizedParkingLot(
        provider=raw.provider,
        provider_location_id=raw.provider_id,
        airport_code=raw.airport_code,
        name=p.get("name", "").strip(),
        latitude=None,   # Not available — fallback matching applies
        longitude=None,
        address=p.get("address", "").strip(),
        city="",
        state="",
        postal_code="",
        price_total=price,
        currency="USD",
        amenities=[],
        fetched_at=datetime.now(timezone.utc),
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _to_float(value) -> Optional[float]:
    """Safely cast any value to float. Returns None on failure."""
    if value is None:
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None
