from datetime import datetime
from models.normalized_models import NormalizedParkingLot
from models.raw_models import RawParkingLot


def test_normalized_model_instantiation():
    lot = NormalizedParkingLot(
        provider="spothero",
        provider_location_id="123",
        airport_code="JFK",
        name="JFK Long Term Parking",
        latitude=40.6413,
        longitude=-73.7781,
        address="123 Airport Rd",
        city="Queens",
        state="NY",
        postal_code="11430",
        price_total=39.99,
        start_time=datetime.utcnow(),
        end_time=datetime.utcnow(),
    )

    assert lot.provider == "spothero"
    assert lot.currency == "USD"
    assert isinstance(lot.amenities, list)


def test_raw_model_instantiation():
    raw = RawParkingLot(
        provider="parkwhiz",
        provider_id="abc",
        airport_code="LAX",
        raw_payload={"some": "data"},
    )

    assert raw.provider == "parkwhiz"
    assert isinstance(raw.raw_payload, dict)