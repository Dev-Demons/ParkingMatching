"""
Tests for the matching and aggregation logic.

Covers:
  - geo utilities (haversine distance, within_radius, geo_score)
  - text utilities (normalize_name, name_similarity, address_similarity)
  - scoring (composite_score, is_match, match_method)
  - matcher (same-provider skip, geo blocking, cross-provider matching)
  - aggregation (Union-Find grouping, cheapest provider, confidence score)
"""
import pytest

from models.normalized_models import (
    AggregatedFacility,
    NormalizedParkingLot,
)
from services.matcher import aggregate, find_matches
from utils.geo import geo_score, haversine_distance, within_radius
from utils.scoring import (
    GEO_AND_NAME_THRESHOLD,
    GEO_BLOCK_RADIUS_METERS,
    NAME_ONLY_THRESHOLD,
    composite_score,
    is_match,
    match_method,
)
from utils.text import (
    address_similarity,
    name_similarity,
    normalize_name,
)


# ─── Helpers ──────────────────────────────────────────────────────────────────

def make_lot(
    provider="spothero",
    loc_id="1",
    airport="JFK",
    name="Test Parking",
    lat=40.6413,
    lng=-73.7781,
    address="123 Main St",
    city="New York",
    state="NY",
    price=20.00,
) -> NormalizedParkingLot:
    return NormalizedParkingLot(
        provider=provider,
        provider_location_id=loc_id,
        airport_code=airport,
        name=name,
        latitude=lat,
        longitude=lng,
        address=address,
        city=city,
        state=state,
        postal_code="",
        price_total=price,
    )


# ─── Geo utilities ────────────────────────────────────────────────────────────

class TestHaversineDistance:
    def test_same_point_is_zero(self):
        assert haversine_distance(40.0, -73.0, 40.0, -73.0) == 0.0

    def test_known_distance(self):
        # JFK Airport to LGA Airport is roughly 17–18 km
        dist = haversine_distance(40.6413, -73.7781, 40.7772, -73.8726)
        assert 16_000 < dist < 19_000

    def test_symmetry(self):
        d1 = haversine_distance(40.6413, -73.7781, 40.7772, -73.8726)
        d2 = haversine_distance(40.7772, -73.8726, 40.6413, -73.7781)
        assert abs(d1 - d2) < 0.001

    def test_small_offset_under_100m(self):
        # ~0.0005 degrees latitude ≈ 55m
        dist = haversine_distance(40.6413, -73.7781, 40.6418, -73.7781)
        assert dist < 100


class TestWithinRadius:
    def test_same_point_is_within(self):
        assert within_radius(40.0, -73.0, 40.0, -73.0, 100) is True

    def test_nearby_point_is_within(self):
        # ~55m apart
        assert within_radius(40.6413, -73.7781, 40.6418, -73.7781, 100) is True

    def test_far_point_is_not_within(self):
        # JFK to LGA ~17km
        assert within_radius(40.6413, -73.7781, 40.7772, -73.8726, 100) is False

    def test_exact_boundary(self):
        # Points exactly 100m apart should pass (<=)
        dist = haversine_distance(40.6413, -73.7781, 40.6422, -73.7781)
        result = within_radius(40.6413, -73.7781, 40.6422, -73.7781, dist)
        assert result is True


class TestGeoScore:
    def test_same_point_is_one(self):
        assert geo_score(40.0, -73.0, 40.0, -73.0) == 1.0

    def test_missing_coords_returns_none(self):
        assert geo_score(None, None, 40.0, -73.0) is None
        assert geo_score(40.0, -73.0, None, None) is None
        assert geo_score(None, None, None, None) is None

    def test_score_decreases_with_distance(self):
        # Close pair
        s_close = geo_score(40.6413, -73.7781, 40.6418, -73.7781)
        # Farther pair
        s_far = geo_score(40.6413, -73.7781, 40.6450, -73.7781)
        assert s_close > s_far

    def test_score_between_zero_and_one(self):
        s = geo_score(40.6413, -73.7781, 40.6500, -73.7900)
        assert 0.0 <= s <= 1.0


# ─── Text utilities ───────────────────────────────────────────────────────────

class TestNormalizeName:
    def test_lowercases(self):
        assert normalize_name("JFK PARKING") == normalize_name("jfk parking")

    def test_removes_stopwords(self):
        result = normalize_name("JFK Airport Parking Lot")
        assert "parking" not in result
        assert "lot" not in result
        assert "airport" not in result

    def test_removes_punctuation(self):
        result = normalize_name("Park-N-Fly (JFK)")
        assert "(" not in result
        assert "-" not in result

    def test_empty_string(self):
        assert normalize_name("") == ""

    def test_all_stopwords_becomes_empty(self):
        result = normalize_name("parking lot garage")
        assert result == ""


class TestNameSimilarity:
    def test_identical_names_score_one(self):
        assert name_similarity("JFK Parking", "JFK Parking") == 1.0

    def test_completely_different_names_score_low(self):
        score = name_similarity("Marriott Hotel", "Beach Street Garage")
        assert score < 0.4

    def test_similar_names_score_high(self):
        score = name_similarity(
            "Purchase Park 2 Fly JFK",
            "Purchase Park 2 Fly JFK - Uncovered Valet"
        )
        assert score > 0.7

    def test_abbreviation_handling(self):
        # "LaGuardia" and "LGA" should normalize to the same token
        score = name_similarity("Airpark LaGuardia", "Airpark LGA")
        assert score > 0.8

    def test_empty_names_return_zero(self):
        assert name_similarity("", "JFK Parking") == 0.0
        assert name_similarity("JFK Parking", "") == 0.0


class TestAddressSimilarity:
    def test_identical_addresses_score_one(self):
        assert address_similarity("123 Main St", "123 Main St") == 1.0

    def test_different_addresses_score_low(self):
        score = address_similarity("123 Main St", "999 Ocean Ave")
        assert score < 0.5

    def test_normalizes_punctuation(self):
        score = address_similarity("128-10 South Conduit Ave.", "12810 South Conduit Ave")
        assert score > 0.8

    def test_empty_returns_zero(self):
        assert address_similarity("", "123 Main St") == 0.0


# ─── Scoring ──────────────────────────────────────────────────────────────────

class TestCompositeScore:
    def test_perfect_scores_return_one(self):
        assert composite_score(1.0, 1.0, 1.0) == 1.0

    def test_zero_scores_return_zero(self):
        assert composite_score(0.0, 0.0, 0.0) == 0.0

    def test_weights_sum_correctly_with_geo(self):
        # 0.45*1 + 0.35*1 + 0.20*0 = 0.80
        assert composite_score(1.0, 1.0, 0.0) == pytest.approx(0.80, abs=0.001)

    def test_no_geo_redistributes_weight(self):
        # Without geo: 0.692*1 + 0.308*1 = 1.0
        assert composite_score(1.0, None, 1.0) == pytest.approx(1.0, abs=0.001)

    def test_no_geo_name_only(self):
        # Without geo: 0.692*1 + 0.308*0 ≈ 0.692
        score = composite_score(1.0, None, 0.0)
        assert score == pytest.approx(0.692, abs=0.002)

    def test_score_between_zero_and_one(self):
        score = composite_score(0.8, 0.9, 0.5)
        assert 0.0 <= score <= 1.0


class TestIsMatch:
    def test_above_geo_threshold_is_match(self):
        assert is_match(GEO_AND_NAME_THRESHOLD, has_geo=True) is True

    def test_below_geo_threshold_not_match(self):
        assert is_match(GEO_AND_NAME_THRESHOLD - 0.01, has_geo=True) is False

    def test_above_name_only_threshold_is_match(self):
        assert is_match(NAME_ONLY_THRESHOLD, has_geo=False) is True

    def test_below_name_only_threshold_not_match(self):
        assert is_match(NAME_ONLY_THRESHOLD - 0.01, has_geo=False) is False

    def test_geo_threshold_lower_than_name_only(self):
        # geo+name threshold is more lenient than name_only
        assert GEO_AND_NAME_THRESHOLD < NAME_ONLY_THRESHOLD


class TestMatchMethod:
    def test_with_geo(self):
        assert match_method(True) == "geo+name"

    def test_without_geo(self):
        assert match_method(False) == "name_only"


# ─── Matcher — find_matches ───────────────────────────────────────────────────

class TestFindMatches:
    def test_empty_input_returns_empty(self):
        assert find_matches([]) == []

    def test_single_lot_returns_empty(self):
        assert find_matches([make_lot()]) == []

    def test_same_provider_not_matched(self):
        lot_a = make_lot(provider="spothero", loc_id="1", name="ARB Parking JFK")
        lot_b = make_lot(provider="spothero", loc_id="2", name="ARB Parking JFK")
        assert find_matches([lot_a, lot_b]) == []

    def test_different_airports_not_matched(self):
        lot_a = make_lot(provider="spothero",      airport="JFK", name="ARB Parking")
        lot_b = make_lot(provider="airportparking", airport="LGA", name="ARB Parking")
        assert find_matches([lot_a, lot_b]) == []

    def test_geo_blocked_pair_not_matched(self):
        # Place lots 5km apart — well outside 100m geo block radius
        lot_a = make_lot(provider="spothero",      lat=40.6413, lng=-73.7781)
        lot_b = make_lot(provider="airportparking", lat=40.6900, lng=-73.8200)
        assert find_matches([lot_a, lot_b]) == []

    def test_nearby_identical_name_is_matched(self):
        # Same coords, same name — should be a strong match
        lot_a = make_lot(provider="spothero",      loc_id="1",
                         name="ARB Parking JFK Airport",
                         lat=40.6632, lng=-73.8126)
        lot_b = make_lot(provider="airportparking", loc_id="2",
                         name="ARB Parking JFK Airport",
                         lat=40.6632, lng=-73.8126)
        matches = find_matches([lot_a, lot_b])
        assert len(matches) == 1
        assert matches[0].score >= GEO_AND_NAME_THRESHOLD

    def test_match_result_fields_populated(self):
        lot_a = make_lot(provider="spothero",      loc_id="1",
                         name="Purchase Park 2 Fly JFK",
                         lat=40.6647, lng=-73.8170)
        lot_b = make_lot(provider="airportparking", loc_id="2",
                         name="Purchase Park 2 Fly (JFK)",
                         lat=40.6647, lng=-73.8170)
        matches = find_matches([lot_a, lot_b])
        assert len(matches) == 1
        m = matches[0]
        assert m.geo_distance_meters is not None
        assert m.name_similarity > 0
        assert m.match_method == "geo+name"

    def test_no_coords_uses_name_only_method(self):
        lot_a = make_lot(provider="spothero",           loc_id="1",
                         name="Marriott JFK Airport",
                         lat=None, lng=None)
        lot_b = make_lot(provider="cheapairportparking", loc_id="2",
                         name="Marriott JFK Airport",
                         lat=None, lng=None)
        matches = find_matches([lot_a, lot_b])
        if matches:
            assert matches[0].match_method == "name_only"

    def test_multiple_providers_all_compared(self):
        # 3 providers, same location — should produce 3 pairs (A-B, A-C, B-C)
        lot_a = make_lot(provider="spothero",           loc_id="1",
                         name="Carvia Parking LGA", lat=40.7700, lng=-73.8600)
        lot_b = make_lot(provider="airportparking",     loc_id="2",
                         name="Carvia Parking LGA", lat=40.7700, lng=-73.8600)
        lot_c = make_lot(provider="parkwhiz",           loc_id="3",
                         name="Carvia Parking LGA", lat=40.7700, lng=-73.8600)
        matches = find_matches([lot_a, lot_b, lot_c])
        assert len(matches) == 3


# ─── Matcher — aggregate ─────────────────────────────────────────────────────

class TestAggregate:
    def test_empty_input_returns_empty(self):
        assert aggregate([], []) == []

    def test_single_provider_group_excluded(self):
        # No matches means no cross-provider groups → no aggregated facilities
        lot = make_lot(provider="spothero", loc_id="1")
        assert aggregate([lot], []) == []

    def test_matched_pair_produces_one_facility(self):
        lot_a = make_lot(provider="spothero",      loc_id="1",
                         name="ARB Parking JFK Airport",
                         lat=40.6632, lng=-73.8126, price=48.95)
        lot_b = make_lot(provider="airportparking", loc_id="2",
                         name="ARB Parking JFK Airport",
                         lat=40.6632, lng=-73.8126, price=79.90)
        matches = find_matches([lot_a, lot_b])
        facilities = aggregate([lot_a, lot_b], matches)
        assert len(facilities) == 1

    def test_cheapest_provider_correct(self):
        lot_a = make_lot(provider="spothero",      loc_id="1",
                         name="ARB Parking JFK Airport",
                         lat=40.6632, lng=-73.8126, price=48.95)
        lot_b = make_lot(provider="airportparking", loc_id="2",
                         name="ARB Parking JFK Airport",
                         lat=40.6632, lng=-73.8126, price=79.90)
        matches = find_matches([lot_a, lot_b])
        facilities = aggregate([lot_a, lot_b], matches)
        assert facilities[0].cheapest_provider == "spothero"

    def test_provider_prices_captured(self):
        lot_a = make_lot(provider="spothero",      loc_id="1",
                         name="ARB Parking JFK Airport",
                         lat=40.6632, lng=-73.8126, price=48.95)
        lot_b = make_lot(provider="airportparking", loc_id="2",
                         name="ARB Parking JFK Airport",
                         lat=40.6632, lng=-73.8126, price=79.90)
        matches = find_matches([lot_a, lot_b])
        facilities = aggregate([lot_a, lot_b], matches)
        f = facilities[0]
        assert "spothero" in f.providers
        assert "airportparking" in f.providers
        assert f.providers["spothero"] == pytest.approx(48.95)
        assert f.providers["airportparking"] == pytest.approx(79.90)

    def test_confidence_score_populated(self):
        lot_a = make_lot(provider="spothero",      loc_id="1",
                         name="ARB Parking JFK Airport",
                         lat=40.6632, lng=-73.8126)
        lot_b = make_lot(provider="airportparking", loc_id="2",
                         name="ARB Parking JFK Airport",
                         lat=40.6632, lng=-73.8126)
        matches = find_matches([lot_a, lot_b])
        facilities = aggregate([lot_a, lot_b], matches)
        assert facilities[0].confidence_score > 0

    def test_union_find_three_providers_one_facility(self):
        # 3 providers matching the same garage → should collapse into 1 facility
        lot_a = make_lot(provider="spothero",      loc_id="1",
                         name="Carvia Parking LGA",
                         lat=40.7700, lng=-73.8600, price=43.95)
        lot_b = make_lot(provider="airportparking", loc_id="2",
                         name="Carvia Parking LGA",
                         lat=40.7700, lng=-73.8600, price=39.95)
        lot_c = make_lot(provider="parkwhiz",      loc_id="3",
                         name="Carvia Parking LGA",
                         lat=40.7700, lng=-73.8600, price=17.39)
        matches = find_matches([lot_a, lot_b, lot_c])
        facilities = aggregate([lot_a, lot_b, lot_c], matches)
        assert len(facilities) == 1
        assert len(facilities[0].providers) == 3
        assert facilities[0].cheapest_provider == "parkwhiz"

    def test_results_sorted_by_confidence_descending(self):
        # Two separate matched pairs — result should be sorted high→low confidence
        lot_a1 = make_lot(provider="spothero",      loc_id="1",
                          name="ARB Parking JFK", lat=40.6632, lng=-73.8126)
        lot_a2 = make_lot(provider="airportparking", loc_id="2",
                          name="ARB Parking JFK", lat=40.6632, lng=-73.8126)
        lot_b1 = make_lot(provider="spothero",      loc_id="3",
                          name="Westin Hotel JFK", lat=40.6500, lng=-73.8000)
        lot_b2 = make_lot(provider="parkwhiz",      loc_id="4",
                          name="Westin Flushing Garage", lat=40.6500, lng=-73.8000)
        all_lots = [lot_a1, lot_a2, lot_b1, lot_b2]
        matches = find_matches(all_lots)
        facilities = aggregate(all_lots, matches)
        scores = [f.confidence_score for f in facilities]
        assert scores == sorted(scores, reverse=True)
