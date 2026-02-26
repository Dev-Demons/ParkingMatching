from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional

from models.raw_models import RawParkingLot


class BaseProvider(ABC):
    """
    Abstract base class for all parking provider adapters.

    Each provider implements:
    - fetch()  : hits the provider API/HTML and returns a list of RawParkingLot
    - name     : provider identifier string

    This design means:
    - API-specific logic is fully isolated per adapter
    - Adding a new provider = one new file, no changes elsewhere
    - The normalization layer never touches raw HTTP logic
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique provider identifier. e.g. 'spothero', 'parkwhiz'"""
        ...

    @abstractmethod
    def fetch(
        self,
        airport_code: str,
        start_time: datetime,
        end_time: datetime,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
    ) -> list[RawParkingLot]:
        """
        Fetch raw parking lots from the provider.

        Args:
            airport_code: IATA airport code (e.g. "JFK")
            start_time:   Parking start datetime
            end_time:     Parking end datetime
            lat:          Airport latitude (required by some providers)
            lng:          Airport longitude (required by some providers)

        Returns:
            List of RawParkingLot with provider, provider_id,
            airport_code, and full raw_payload preserved.
        """
        ...
