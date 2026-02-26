import math
from typing import Optional


# Earth's mean radius in meters
_EARTH_RADIUS_M = 6_371_000.0


def haversine_distance(
    lat1: float, lng1: float,
    lat2: float, lng2: float,
) -> float:
    """
    Calculate the great-circle distance between two points
    on Earth using the Haversine formula.

    Returns distance in meters.

    This is the primary spatial blocking mechanism:
    - If distance < 100m  -> candidate pair for matching
    - Reduces matching complexity from O(n^2) to manageable

    Args:
        lat1, lng1: Coordinates of point A (degrees)
        lat2, lng2: Coordinates of point B (degrees)

    Returns:
        Distance in meters (float)
    """
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)

    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return _EARTH_RADIUS_M * c


def within_radius(
    lat1: float, lng1: float,
    lat2: float, lng2: float,
    radius_meters: float = 100.0,
) -> bool:
    """
    Returns True if two points are within the given radius (default 100m).
    Used as the primary geo blocking filter before name scoring.
    """
    return haversine_distance(lat1, lng1, lat2, lng2) <= radius_meters


def geo_score(
    lat1: Optional[float], lng1: Optional[float],
    lat2: Optional[float], lng2: Optional[float],
    max_distance_meters: float = 500.0,
) -> Optional[float]:
    """
    Convert distance between two points into a 0.0-1.0 score.
    Returns None if either point is missing coordinates.

    Score = 1.0 at distance 0m
    Score = 0.0 at distance >= max_distance_meters
    Linear decay between.

    Args:
        lat1, lng1: Coordinates of lot A (can be None)
        lat2, lng2: Coordinates of lot B (can be None)
        max_distance_meters: Distance at which score reaches 0.0

    Returns:
        Float 0.0-1.0 or None if coords unavailable
    """
    if any(v is None for v in [lat1, lng1, lat2, lng2]):
        return None

    distance = haversine_distance(lat1, lng1, lat2, lng2)
    score = max(0.0, 1.0 - (distance / max_distance_meters))
    return round(score, 4)
