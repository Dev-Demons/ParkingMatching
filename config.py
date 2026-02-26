from datetime import datetime, timedelta
from pathlib import Path

# ---------------------------------------------------------------------------
# Project paths
# ---------------------------------------------------------------------------

ROOT_DIR   = Path(__file__).parent
OUTPUT_DIR = ROOT_DIR / "output"
DB_PATH    = OUTPUT_DIR / "parking.db"

# ---------------------------------------------------------------------------
# Airport coordinates
# Lat/lng required by SpotHero and ParkWhiz (search by coordinates)
# ---------------------------------------------------------------------------

AIRPORT_COORDS: dict[str, dict[str, float]] = {
    "JFK": {"lat": 40.6413,  "lng": -73.7781},
    "LAX": {"lat": 33.9425,  "lng": -118.4081},
    "ORD": {"lat": 41.9742,  "lng": -87.9073},
    "ATL": {"lat": 33.6407,  "lng": -84.4277},
    "DFW": {"lat": 32.8998,  "lng": -97.0403},
    "LGA": {"lat": 40.7769,  "lng": -73.8740},
    "EWR": {"lat": 40.6895,  "lng": -74.1745},
    "MIA": {"lat": 25.7959,  "lng": -80.2870},
    "SFO": {"lat": 37.6213,  "lng": -122.3790},
    "BOS": {"lat": 42.3656,  "lng": -71.0096},
}

# ---------------------------------------------------------------------------
# Default search window
# Used when no CLI args are provided
# ---------------------------------------------------------------------------

_now = datetime.now().replace(hour=14, minute=0, second=0, microsecond=0)

DEFAULT_START_TIME: datetime = _now
DEFAULT_END_TIME:   datetime = _now + timedelta(days=1)

# ---------------------------------------------------------------------------
# Default airports to fetch
# ---------------------------------------------------------------------------

DEFAULT_AIRPORTS: list[str] = ["JFK", "ORD"]

# ---------------------------------------------------------------------------
# Matching thresholds (mirrors utils/scoring.py — single source of truth)
# ---------------------------------------------------------------------------

GEO_BLOCK_RADIUS_METERS: float = 100.0
MATCH_THRESHOLD_GEO_AND_NAME: float = 0.75
MATCH_THRESHOLD_NAME_ONLY: float = 0.90

# ---------------------------------------------------------------------------
# HTTP request settings
# ---------------------------------------------------------------------------

REQUEST_TIMEOUT_SECONDS: int = 15
RETRY_MAX_ATTEMPTS: int = 3
RETRY_BACKOFF_SECONDS: float = 1.5  # exponential backoff base
