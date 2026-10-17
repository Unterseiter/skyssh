import json
import os
import time

import httpx

from .db import get_conn

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = os.getenv("METNO_USER_AGENT", "SkySSH/1.0 wwwandromedix@yandex.ru")
CACHE_TTL = 7 * 24 * 3600


async def geocode(query: str) -> list[dict]:
    key = query.strip().lower()
    with get_conn() as conn:
        row = conn.execute(
            "SELECT payload, fetched_at FROM geocode_cache WHERE query = ?", (key,)
        ).fetchone()
    if row and time.time() - row["fetched_at"] < CACHE_TTL:
        return json.loads(row["payload"])

    params = {"q": query, "format": "json", "limit": 5, "addressdetails": 1}
    async with httpx.AsyncClient(timeout=10.0, trust_env=False) as client:
        resp = await client.get(NOMINATIM_URL, params=params, headers={"User-Agent": USER_AGENT})
        resp.raise_for_status()
        raw = resp.json()

    results = [
        {
            "name": (item.get("name") or item.get("display_name", "").split(",")[0]).strip(),
            "display_name": item.get("display_name", "").strip(),
            "lat": float(item["lat"]),
            "lon": float(item["lon"]),
        }
        for item in raw
    ]

    with get_conn() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO geocode_cache (query, payload, fetched_at) VALUES (?, ?, ?)",
            (key, json.dumps(results, ensure_ascii=False), int(time.time())),
        )
    return results