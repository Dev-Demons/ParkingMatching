import json
import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

from models.normalized_models import (
    AggregatedFacility,
    MatchResult,
    NormalizedParkingLot,
)

logger = logging.getLogger(__name__)

# Default DB path — override via config.py
DEFAULT_DB_PATH = Path(__file__).parent.parent / "output" / "parking.db"


class Database:
    """
    SQLite storage layer for normalized lots and match results.

    SQLite is used here because:
    - Zero setup, file-based, fully reproducible
    - Sufficient for this scope (hundreds to thousands of lots)
    - Storage layer is abstracted — swapping to Postgres
      requires only changing the connection string and driver

    For production scale:
    - Replace with Postgres + PostGIS for geospatial indexing
    - Add spatial index on (latitude, longitude) for O(log n) geo queries
    """

    def __init__(self, db_path: Path = DEFAULT_DB_PATH):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Generator[sqlite3.Connection, None, None]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")  # better concurrent read performance
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        """Create tables if they don't exist."""
        with self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS normalized_parking_lots (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    provider        TEXT NOT NULL,
                    provider_id     TEXT NOT NULL,
                    airport_code    TEXT NOT NULL,
                    name            TEXT,
                    latitude        REAL,
                    longitude       REAL,
                    address         TEXT,
                    city            TEXT,
                    state           TEXT,
                    postal_code     TEXT,
                    price_total     REAL,
                    currency        TEXT DEFAULT 'USD',
                    amenities       TEXT,   -- JSON array
                    fetched_at      TEXT,
                    UNIQUE(provider, provider_id, airport_code)
                );

                CREATE TABLE IF NOT EXISTS matches (
                    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                    lot_a_provider      TEXT NOT NULL,
                    lot_a_provider_id   TEXT NOT NULL,
                    lot_b_provider      TEXT NOT NULL,
                    lot_b_provider_id   TEXT NOT NULL,
                    score               REAL NOT NULL,
                    geo_distance_meters REAL,
                    name_similarity     REAL,
                    match_method        TEXT,
                    created_at          TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS aggregated_facilities (
                    id                INTEGER PRIMARY KEY AUTOINCREMENT,
                    canonical_name    TEXT,
                    latitude          REAL,
                    longitude         REAL,
                    airport_code      TEXT,
                    providers         TEXT,  -- JSON {provider: price}
                    cheapest_provider TEXT,
                    confidence_score  REAL,
                    created_at        TEXT DEFAULT (datetime('now'))
                );
            """)
        logger.info(f"[db] Schema initialized at {self.db_path}")

    # -----------------------------------------------------------------------
    # Insert methods
    # -----------------------------------------------------------------------

    def insert_lots(self, lots: list[NormalizedParkingLot]) -> int:
        """
        Insert normalized lots. Uses INSERT OR REPLACE to handle re-runs
        without creating duplicates.

        Returns number of rows inserted.
        """
        rows = [
            (
                lot.provider,
                lot.provider_location_id,
                lot.airport_code,
                lot.name,
                lot.latitude,
                lot.longitude,
                lot.address,
                lot.city,
                lot.state,
                lot.postal_code,
                lot.price_total,
                lot.currency,
                json.dumps(lot.amenities),
                lot.fetched_at.isoformat() if lot.fetched_at else None,
            )
            for lot in lots
        ]

        with self._connect() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO normalized_parking_lots
                    (provider, provider_id, airport_code, name,
                     latitude, longitude, address, city, state,
                     postal_code, price_total, currency, amenities, fetched_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                rows,
            )

        logger.info(f"[db] Inserted {len(rows)} lots")
        return len(rows)

    def insert_matches(self, matches: list[MatchResult]) -> int:
        """Insert match results."""
        rows = [
            (
                m.lot_a.provider,
                m.lot_a.provider_location_id,
                m.lot_b.provider,
                m.lot_b.provider_location_id,
                m.score,
                m.geo_distance_meters,
                m.name_similarity,
                m.match_method,
            )
            for m in matches
        ]

        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO matches
                    (lot_a_provider, lot_a_provider_id,
                     lot_b_provider, lot_b_provider_id,
                     score, geo_distance_meters, name_similarity, match_method)
                VALUES (?,?,?,?,?,?,?,?)
                """,
                rows,
            )

        logger.info(f"[db] Inserted {len(rows)} matches")
        return len(rows)

    def insert_aggregated(self, facilities: list[AggregatedFacility]) -> int:
        """Insert aggregated facility results."""
        rows = [
            (
                f.canonical_name,
                f.latitude,
                f.longitude,
                f.airport_code,
                json.dumps(f.providers),
                f.cheapest_provider,
                f.confidence_score,
            )
            for f in facilities
        ]

        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO aggregated_facilities
                    (canonical_name, latitude, longitude, airport_code,
                     providers, cheapest_provider, confidence_score)
                VALUES (?,?,?,?,?,?,?)
                """,
                rows,
            )

        logger.info(f"[db] Inserted {len(rows)} aggregated facilities")
        return len(rows)

    # -----------------------------------------------------------------------
    # Query methods
    # -----------------------------------------------------------------------

    def get_lots(self, airport_code: str | None = None) -> list[dict]:
        """Fetch normalized lots, optionally filtered by airport."""
        with self._connect() as conn:
            if airport_code:
                rows = conn.execute(
                    "SELECT * FROM normalized_parking_lots WHERE airport_code = ?",
                    (airport_code.upper(),),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM normalized_parking_lots"
                ).fetchall()
        return [dict(r) for r in rows]

    def get_matches(self) -> list[dict]:
        """Fetch all match results."""
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM matches ORDER BY score DESC").fetchall()
        return [dict(r) for r in rows]

    def get_aggregated(self, airport_code: str | None = None) -> list[dict]:
        """Fetch aggregated facilities, optionally filtered by airport."""
        with self._connect() as conn:
            if airport_code:
                rows = conn.execute(
                    "SELECT * FROM aggregated_facilities WHERE airport_code = ? ORDER BY confidence_score DESC",
                    (airport_code.upper(),),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM aggregated_facilities ORDER BY confidence_score DESC"
                ).fetchall()
        return [dict(r) for r in rows]

    def clear(self) -> None:
        """Clear all tables — useful for re-runs during development."""
        with self._connect() as conn:
            conn.executescript("""
                DELETE FROM normalized_parking_lots;
                DELETE FROM matches;
                DELETE FROM aggregated_facilities;
            """)
        logger.info("[db] All tables cleared")
