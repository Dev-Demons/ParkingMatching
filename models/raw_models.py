from dataclasses import dataclass, field
from typing import Any


@dataclass
class RawParkingLot:
    """
    Preserves the original provider payload alongside basic identity fields.
    Keeping raw_payload enables:
    - Debugging normalization mismatches
    - Replaying normalization if schema changes
    - Full data auditability
    """
    provider: str           # "airportparking" | "spothero" | "parkwhiz" | "cheapairportparking"
    provider_id: str        # original ID from the provider (cast to str for uniformity)
    airport_code: str       # e.g. "JFK"
    raw_payload: dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Per-provider raw field reference (for documentation / adapter guidance)
# ---------------------------------------------------------------------------
#
# airportparking.com
#   Source:     window.microsite.search embedded JSON in <script> tag
#   id:         lot["id"]
#   name:       lot["name"]
#   lat:        lot["geo"]["latitude"]
#   lng:        lot["geo"]["longitude"]
#   price:      lot["products"]["data"][0]["rate_total"]  (float, USD)
#   address:    lot["address"]["street"], ["city"], ["state"], ["postal_code"]
#
# spothero
#   Source:     GET /transient → results[]
#   id:         result["facility"]["common"]["id"]
#   name:       result["facility"]["common"]["title"]
#   lat:        result["facility"]["common"]["addresses"][0]["latitude"]
#   lng:        result["facility"]["common"]["addresses"][0]["longitude"]
#   price:      result["rates"][0]["quote"]["total_price"]["value"]  (int cents ÷ 100)
#   amenities:  result["rates"][0]["transient"]["amenities"]
#
# parkwhiz
#   Source:     GET /quotes/ → data[]
#   id:         entry["location_id"]
#   name:       entry["location"]["name"]
#   lat:        entry["location"]["latitude"]
#   lng:        entry["location"]["longitude"]
#   price:      entry["purchase_options"][0]["price"]["USD"]  (string → float)
#
# cheapairportparking.com
#   Source:     Pure HTML DOM scraping via BeautifulSoup
#   id:         Derived from name slug (no stable ID available)
#   name:       Scraped from listing container text
#   lat:        May not be available — None
#   lng:        May not be available — None
#   price:      Scraped text, strip "$" → float
#   address:    Scraped from listing block
