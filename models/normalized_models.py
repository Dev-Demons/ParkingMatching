from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class NormalizedParkingLot:
    """
    Canonical internal schema.
    All provider-specific formats are resolved before reaching this model:
    - SpotHero cents    → divided by 100 → float USD
    - ParkWhiz string   → float()
    - AirportParking    → already float
    - CheapAirportParking → stripped "$" → float
    - Datetimes         → ISO 8601 UTC
    - lat/lng           → Optional[float] (cheapairportparking may be None)
    """
    provider: str                       # "airportparking" | "spothero" | "parkwhiz" | "cheapairportparking"
    provider_location_id: str           # original provider ID (always str)
    airport_code: str                   # "JFK"
    name: str                           # facility name (raw, pre-normalization)
    latitude: Optional[float]           # None if provider does not supply coords
    longitude: Optional[float]          # None if provider does not supply coords
    address: str                        # full address string
    city: str
    state: str
    postal_code: str
    price_total: float                  # normalized USD float
    currency: str = "USD"
    amenities: list[str] = field(default_factory=list)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    fetched_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class MatchResult:
    """
    Represents a matched pair of facilities across two providers.
    Includes a confidence score rather than a boolean match flag —
    allows downstream consumers to apply their own threshold.
    """
    lot_a: NormalizedParkingLot
    lot_b: NormalizedParkingLot
    score: float                        # 0.0 – 1.0 composite confidence
    geo_distance_meters: Optional[float]  # None if either lot missing coords
    name_similarity: float              # 0.0 – 1.0 fuzzy name score
    match_method: str                   # "geo+name" | "name_only"


@dataclass
class AggregatedFacility:
    """
    Final output — one canonical facility with prices from all providers.
    """
    canonical_name: str
    latitude: Optional[float]
    longitude: Optional[float]
    airport_code: str
    providers: dict[str, float]         # {"spothero": 394.53, "parkwhiz": 389.99, ...}
    cheapest_provider: str
    confidence_score: float             # highest match score used to build this group
