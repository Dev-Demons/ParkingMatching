import re
from difflib import SequenceMatcher

# Common parking-specific stopwords that add noise to name matching
_STOPWORDS = {
    "parking", "lot", "garage", "park", "airport", "valet",
    "international", "terminal", "express", "economy", "the",
    "and", "at", "by", "of", "in", "a", "an",
}

# Abbreviation expansions applied before comparison
# Ensures "LGA" and "LaGuardia" are treated as equivalent
_ABBREV = {
    "laguardia": "lga",
    "la guardia": "lga",
    "jfk": "jfk",
    "john f kennedy": "jfk",
    "ewr": "ewr",
    "newark": "ewr",
    "pkg": "parking",
    "pkng": "parking",
    "apt": "airport",
    "intl": "international",
    "uncovered": "",
    "covered": "",
    "self": "",
}


def normalize_name(name: str) -> str:
    """
    Normalize a facility name for comparison:
    1. Lowercase
    2. Remove punctuation
    3. Remove parking-specific stopwords
    4. Collapse whitespace

    Example:
        "JFK Long-Term Parking Lot A"  ->  "jfk long term"
        "JFK Airport Valet Garage"     ->  "jfk"

    This prevents superficial differences from causing missed matches.
    """
    name = name.lower()
    name = re.sub(r"[^\w\s]", " ", name)       # remove punctuation
    # Apply abbreviation expansions before tokenising
    for full, abbrev in _ABBREV.items():
        name = re.sub(r"\b" + re.escape(full) + r"\b", abbrev, name)
    tokens = name.split()
    tokens = [t for t in tokens if t not in _STOPWORDS]
    return " ".join(tokens).strip()


def name_similarity(name_a: str, name_b: str) -> float:
    """
    Compute fuzzy similarity between two facility names.
    Both names are normalized before comparison.

    Uses SequenceMatcher (similar to Levenshtein ratio).
    Returns a score between 0.0 (no match) and 1.0 (exact match).

    For geo+name matching:  threshold >= 0.75
    For name-only matching: threshold >= 0.90
                            (higher because no geo validation)

    Args:
        name_a: Raw facility name from provider A
        name_b: Raw facility name from provider B

    Returns:
        Similarity score 0.0 - 1.0
    """
    a = normalize_name(name_a)
    b = normalize_name(name_b)

    if not a or not b:
        return 0.0

    return round(SequenceMatcher(None, a, b).ratio(), 4)


def normalize_address(address: str) -> str:
    """
    Light normalization for address comparison.
    Lowercases, removes punctuation, collapses whitespace.

    Example:
        "156-08 Rockaway Blvd."  ->  "15608 rockaway blvd"
    """
    address = address.lower()
    address = re.sub(r"[^\w\s]", " ", address)
    return " ".join(address.split()).strip()


def address_similarity(addr_a: str, addr_b: str) -> float:
    """
    Compute fuzzy similarity between two address strings.
    Both are normalized before comparison.

    Returns:
        Similarity score 0.0 - 1.0
    """
    a = normalize_address(addr_a)
    b = normalize_address(addr_b)

    if not a or not b:
        return 0.0

    return round(SequenceMatcher(None, a, b).ratio(), 4)
