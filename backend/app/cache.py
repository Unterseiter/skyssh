import json
import time
from .db import get_conn

CACHE_TTL_SECONDS = 3600


def read_cache(lat: float, lon: float) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT payload, fetched_at FROM weather_cache WHERE lat = ? AND lon = ?",
            (lat, lon),
        ).fetchone()
    if row is None:
        return None
    if time.time() - row["fetched_at"] > CACHE_TTL_SECONDS:
        return None
    return json.loads(row["payload"])


def write_cache(lat: float, lon: float, payload: dict) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO weather_cache (lat, lon, payload, fetched_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(lat, lon) DO UPDATE SET
                payload = excluded.payload,
                fetched_at = excluded.fetched_at
            """,
            (lat, lon, json.dumps(payload), int(time.time())),
        )


def purge_stale() -> int:
    cutoff = int(time.time()) - CACHE_TTL_SECONDS * 24
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM weather_cache WHERE fetched_at < ?", (cutoff,))
    return cur.rowcount