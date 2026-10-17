import os
import sqlite3
from pathlib import Path

DB_PATH = Path(os.getenv("DB_PATH", str(Path(__file__).parent.parent / "weather.db")))


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS locations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                display_name TEXT,
                lat REAL NOT NULL,
                lon REAL NOT NULL,
                is_default INTEGER NOT NULL DEFAULT 0,
                last_viewed_at INTEGER,
                created_at INTEGER NOT NULL,
                UNIQUE(lat, lon)
            );

            CREATE TABLE IF NOT EXISTS daily_forecast (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                location_id INTEGER NOT NULL,
                date TEXT NOT NULL,
                tmax REAL,
                tmin REAL,
                precipitation REAL,
                symbol_code TEXT,
                updated_at INTEGER NOT NULL,
                UNIQUE(location_id, date),
                FOREIGN KEY (location_id) REFERENCES locations(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS geocode_cache (
                query TEXT PRIMARY KEY,
                payload TEXT NOT NULL,
                fetched_at INTEGER NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_forecast_location_date
            ON daily_forecast(location_id, date);
        """)