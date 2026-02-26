from typing import Optional


# ---------------------------------------------------------------------------
# Matching thresholds
# ---------------------------------------------------------------------------

# Geo blocking: candidate pairs must be within this distance
GEO_BLOCK_RADIUS_METERS = 100.0

# Final match decision thresholds
GEO_AND_NAME_THRESHOLD = 0.75   # when both geo + name scores available
NAME_ONLY_THRESHOLD    = 0.90   # when coords missing (e.g. cheapairportparking)

# Composite score weights (must sum to 1.0)
WEIGHT_NAME    = 0.45
WEIGHT_GEO     = 0.35
WEIGHT_ADDRESS = 0.20


def composite_score(
    name_sim: float,
    geo_score: Optional[float],
    address_sim: float,
) -> float:
    """
    Compute a weighted composite confidence score for a candidate pair.

    When geo_score is available (both lots have coordinates):
        score = 0.45 * name + 0.35 * geo + 0.20 * address

    When geo_score is None (one or both lots missing coords):
        Redistribute geo weight proportionally to name and address:
        score = 0.69 * name + 0.31 * address
        (maintains relative weighting of name vs address)

    Returns:
        Confidence score 0.0 - 1.0
    """
    if geo_score is not None:
        score = (
            WEIGHT_NAME    * name_sim
            + WEIGHT_GEO   * geo_score
            + WEIGHT_ADDRESS * address_sim
        )
    else:
        # Redistribute geo weight to name and address
        total_remaining = WEIGHT_NAME + WEIGHT_ADDRESS
        w_name    = WEIGHT_NAME    / total_remaining
        w_address = WEIGHT_ADDRESS / total_remaining
        score = w_name * name_sim + w_address * address_sim

    return round(score, 4)


def is_match(
    score: float,
    has_geo: bool,
) -> bool:
    """
    Determine if a composite score crosses the match threshold.

    Uses a higher threshold when geo data is unavailable
    to compensate for reduced confidence.

    Args:
        score:   Composite confidence score 0.0 - 1.0
        has_geo: Whether geo score contributed to the composite

    Returns:
        True if pair should be considered a match
    """
    threshold = GEO_AND_NAME_THRESHOLD if has_geo else NAME_ONLY_THRESHOLD
    return score >= threshold


def match_method(has_geo: bool) -> str:
    """Return a human-readable label for the match method used."""
    return "geo+name" if has_geo else "name_only"
