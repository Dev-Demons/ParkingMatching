import logging
from itertools import combinations

from models.normalized_models import (
    AggregatedFacility,
    MatchResult,
    NormalizedParkingLot,
)
from utils.geo import geo_score, within_radius
from utils.scoring import (
    GEO_BLOCK_RADIUS_METERS,
    composite_score,
    is_match,
    match_method,
)
from utils.text import address_similarity, name_similarity

logger = logging.getLogger(__name__)


def find_matches(lots: list[NormalizedParkingLot]) -> list[MatchResult]:
    """
    Find matching facilities across providers.

    This is pure logic — no DB calls, fully unit-testable in isolation.

    Algorithm:
    1. Group lots by airport code
    2. For each airport, compare all cross-provider pairs (no same-provider pairs)
    3. Geo block: skip pairs where both have coords but are > 100m apart
    4. Compute name + address + geo similarity scores
    5. Apply composite weighted score
    6. Return pairs that cross the match threshold

    Complexity:
        Naive O(n^2) within each airport group.
        Geo blocking dramatically reduces candidate pairs in practice.
        For production scale: use PostGIS spatial index for O(log n) blocking.

    Args:
        lots: All normalized lots across all providers

    Returns:
        List of MatchResult with confidence scores
    """
    # Group by airport code
    by_airport: dict[str, list[NormalizedParkingLot]] = {}
    for lot in lots:
        by_airport.setdefault(lot.airport_code, []).append(lot)

    matches: list[MatchResult] = []

    for airport_code, airport_lots in by_airport.items():
        logger.info(f"[matcher] Comparing {len(airport_lots)} lots for {airport_code}")
        airport_matches = _match_airport_lots(airport_lots)
        matches.extend(airport_matches)
        logger.info(f"[matcher] Found {len(airport_matches)} matches for {airport_code}")

    return matches


def _match_airport_lots(lots: list[NormalizedParkingLot]) -> list[MatchResult]:
    """
    Compare all cross-provider pairs within a single airport.
    Skips same-provider comparisons — we only match across providers.
    """
    matches: list[MatchResult] = []

    for lot_a, lot_b in combinations(lots, 2):
        # Skip same-provider pairs — no value in matching a provider against itself
        if lot_a.provider == lot_b.provider:
            continue

        result = _score_pair(lot_a, lot_b)
        if result is not None:
            matches.append(result)

    return matches


def _score_pair(
    lot_a: NormalizedParkingLot,
    lot_b: NormalizedParkingLot,
) -> MatchResult | None:
    """
    Score a single candidate pair and return a MatchResult if it passes
    the match threshold, or None if it does not.

    Steps:
    1. Geo block — if both have coords and are > 100m apart, skip immediately
    2. Compute geo score (None if either lot missing coords)
    3. Compute name similarity
    4. Compute address similarity
    5. Compute composite weighted score
    6. Apply threshold check
    """
    has_geo = (
        lot_a.latitude is not None and lot_a.longitude is not None
        and lot_b.latitude is not None and lot_b.longitude is not None
    )

    # --- Step 1: Geo block ---
    if has_geo:
        if not within_radius(
            lot_a.latitude, lot_a.longitude,
            lot_b.latitude, lot_b.longitude,
            GEO_BLOCK_RADIUS_METERS,
        ):
            # Too far apart — not a candidate pair, skip
            return None

    # --- Step 2: Geo score ---
    g_score = None
    geo_dist = None
    if has_geo:
        from utils.geo import haversine_distance
        geo_dist = haversine_distance(
            lot_a.latitude, lot_a.longitude,
            lot_b.latitude, lot_b.longitude,
        )
        g_score = geo_score(
            lot_a.latitude, lot_a.longitude,
            lot_b.latitude, lot_b.longitude,
        )

    # --- Step 3: Name similarity ---
    n_sim = name_similarity(lot_a.name, lot_b.name)

    # --- Step 4: Address similarity ---
    a_sim = address_similarity(lot_a.address, lot_b.address)

    # --- Step 5: Composite score ---
    score = composite_score(n_sim, g_score, a_sim)

    # --- Step 6: Threshold ---
    if not is_match(score, has_geo):
        return None

    return MatchResult(
        lot_a=lot_a,
        lot_b=lot_b,
        score=score,
        geo_distance_meters=round(geo_dist, 2) if geo_dist is not None else None,
        name_similarity=n_sim,
        match_method=match_method(has_geo),
    )


def aggregate(
    lots: list[NormalizedParkingLot],
    matches: list[MatchResult],
) -> list[AggregatedFacility]:
    """
    Group matched lots into canonical facilities and aggregate pricing.

    Strategy:
    - Build a union-find (disjoint set) structure to group all matched lots
    - For each group, collect prices per provider
    - Pick the canonical name from the highest-confidence lot
    - Identify cheapest provider

    Args:
        lots:    All normalized lots
        matches: All confirmed match pairs

    Returns:
        List of AggregatedFacility with multi-provider pricing
    """
    # Build ID -> lot index map
    id_map: dict[str, NormalizedParkingLot] = {
        f"{l.provider}:{l.provider_location_id}": l for l in lots
    }

    # Union-Find
    parent: dict[str, str] = {k: k for k in id_map}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]  # path compression
            x = parent[x]
        return x

    def union(x: str, y: str) -> None:
        parent[find(x)] = find(y)

    for match in matches:
        key_a = f"{match.lot_a.provider}:{match.lot_a.provider_location_id}"
        key_b = f"{match.lot_b.provider}:{match.lot_b.provider_location_id}"
        if key_a in parent and key_b in parent:
            union(key_a, key_b)

    # Group lots by canonical root
    groups: dict[str, list[NormalizedParkingLot]] = {}
    for key, lot in id_map.items():
        root = find(key)
        groups.setdefault(root, []).append(lot)

    # Build AggregatedFacility per group
    results: list[AggregatedFacility] = []

    for root, group_lots in groups.items():
        # Only include groups with multiple providers
        providers_in_group = {l.provider for l in group_lots}
        if len(providers_in_group) < 2:
            continue

        # Use the lot with coordinates as canonical reference
        canonical = next(
            (l for l in group_lots if l.latitude is not None), group_lots[0]
        )

        # Collect best price per provider (lowest if duplicates)
        provider_prices: dict[str, float] = {}
        for lot in group_lots:
            existing = provider_prices.get(lot.provider)
            if existing is None or lot.price_total < existing:
                provider_prices[lot.provider] = lot.price_total

        cheapest = min(provider_prices, key=provider_prices.get)

        # Confidence = highest match score involving this group
        confidence = max(
            (
                m.score for m in matches
                if (
                    f"{m.lot_a.provider}:{m.lot_a.provider_location_id}" in
                    {f"{l.provider}:{l.provider_location_id}" for l in group_lots}
                )
            ),
            default=0.0,
        )

        results.append(
            AggregatedFacility(
                canonical_name=canonical.name,
                latitude=canonical.latitude,
                longitude=canonical.longitude,
                airport_code=canonical.airport_code,
                providers=provider_prices,
                cheapest_provider=cheapest,
                confidence_score=round(confidence, 4),
            )
        )

    # Sort by confidence descending
    results.sort(key=lambda f: f.confidence_score, reverse=True)
    return results
