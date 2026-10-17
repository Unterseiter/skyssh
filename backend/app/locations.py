import logging
import time
from datetime import datetime, timedelta

from .db import get_conn
from .metno import TIMEZONE, aggregate_daily, fetch_forecast

log = logging.getLogger("skyssh")

KRASNODAR = {
    "name": "Краснодар",
    "display_name": "Краснодар, Краснодарский край, Россия",
    "lat": 45.0351532,
    "lon": 38.9772396,
}

MAX_LOCATIONS = 10
HISTORY_DAYS = 7
FORECAST_DAYS = 7
RETENTION_DAYS = 7


def _today():
    return datetime.now(TIMEZONE).date()


def ensure_default_location() -> int:
    with get_conn() as conn:
        row = conn.execute("SELECT id FROM locations WHERE is_default = 1").fetchone()
        if row:
            return row["id"]
        cur = conn.execute(
            "INSERT INTO locations (name, display_name, lat, lon, is_default, created_at) "
            "VALUES (?, ?, ?, ?, 1, ?)",
            (KRASNODAR["name"], KRASNODAR["display_name"], KRASNODAR["lat"], KRASNODAR["lon"], int(time.time())),
        )
        return cur.lastrowid


def list_locations() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, name, display_name, lat, lon, is_default, last_viewed_at "
            "FROM locations ORDER BY is_default DESC, COALESCE(last_viewed_at, 0) DESC, name"
        ).fetchall()
    return [dict(r) for r in rows]


def get_location(location_id: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, name, display_name, lat, lon, is_default FROM locations WHERE id = ?",
            (location_id,),
        ).fetchone()
    return dict(row) if row else None


def add_location(name: str, display_name: str, lat: float, lon: float) -> dict:
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT id FROM locations WHERE lat = ? AND lon = ?", (lat, lon)
        ).fetchone()
        if existing:
            return {"id": existing["id"], "status": "exists"}

        count = conn.execute("SELECT COUNT(*) AS c FROM locations").fetchone()["c"]
        if count >= MAX_LOCATIONS:
            raise ValueError(f"Maximum {MAX_LOCATIONS} locations allowed")

        cur = conn.execute(
            "INSERT INTO locations (name, display_name, lat, lon, is_default, created_at) "
            "VALUES (?, ?, ?, ?, 0, ?)",
            (name, display_name, lat, lon, int(time.time())),
        )
        return {"id": cur.lastrowid, "status": "created"}


def delete_location(location_id: int) -> None:
    with get_conn() as conn:
        row = conn.execute("SELECT is_default FROM locations WHERE id = ?", (location_id,)).fetchone()
        if not row:
            raise LookupError("Location not found")
        if row["is_default"]:
            raise PermissionError("Cannot delete default location")
        conn.execute("DELETE FROM locations WHERE id = ?", (location_id,))


def touch_location(location_id: int) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE locations SET last_viewed_at = ? WHERE id = ?",
            (int(time.time()), location_id),
        )


async def update_location_forecast(location_id: int, lat: float, lon: float) -> None:
    payload = await fetch_forecast(lat, lon)
    daily, metno_updated_ts = aggregate_daily(payload)

    with get_conn() as conn:
        for day, v in daily.items():
            conn.execute(
                """
                INSERT INTO daily_forecast (location_id, date, tmax, tmin, precipitation, symbol_code, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(location_id, date) DO UPDATE SET
                    tmax = excluded.tmax,
                    tmin = excluded.tmin,
                    precipitation = excluded.precipitation,
                    symbol_code = excluded.symbol_code,
                    updated_at = excluded.updated_at
                """,
                (location_id, day, v["tmax"], v["tmin"], v["precipitation"], v["symbol_code"], metno_updated_ts),
            )

        cutoff = (_today() - timedelta(days=HISTORY_DAYS)).isoformat()
        conn.execute(
            "DELETE FROM daily_forecast WHERE location_id = ? AND date < ?",
            (location_id, cutoff),
        )


async def update_all_forecasts() -> None:
    with get_conn() as conn:
        rows = conn.execute("SELECT id, lat, lon FROM locations").fetchall()
    for row in rows:
        try:
            await update_location_forecast(row["id"], row["lat"], row["lon"])
        except Exception:
            log.exception("Failed to update location %s", row["id"])


def cleanup_unused_locations() -> int:
    cutoff = int(time.time()) - RETENTION_DAYS * 24 * 3600
    with get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM locations WHERE is_default = 0 "
            "AND (last_viewed_at IS NULL OR last_viewed_at < ?)",
            (cutoff,),
        )
    return cur.rowcount


def get_forecast(location_id: int) -> dict:
    today = _today()
    start = (today - timedelta(days=HISTORY_DAYS)).isoformat()
    end = (today + timedelta(days=FORECAST_DAYS)).isoformat()

    with get_conn() as conn:
        rows = conn.execute(
            "SELECT date, tmax, tmin, precipitation, symbol_code, updated_at "
            "FROM daily_forecast WHERE location_id = ? AND date BETWEEN ? AND ? ORDER BY date",
            (location_id, start, end),
        ).fetchall()
    by_date = {r["date"]: dict(r) for r in rows}

    days = []
    today_iso = today.isoformat()
    d = today - timedelta(days=HISTORY_DAYS)
    while d <= today + timedelta(days=FORECAST_DAYS):
        iso = d.isoformat()
        entry = by_date.get(iso)
        if entry:
            days.append({**entry, "date": iso, "has_data": True})
        else:
            days.append({"date": iso, "has_data": False})
        d += timedelta(days=1)

    past = [x for x in days if x["has_data"] and x["date"] < today_iso]
    future = [x for x in days if x["has_data"] and x["date"] >= today_iso]

    def _avg(values):
        values = [v for v in values if v is not None]
        return round(sum(values) / len(values), 1) if values else None

    past_tmax = [x["tmax"] for x in past]
    future_tmax = [x["tmax"] for x in future]
    avg_past = _avg(past_tmax)
    avg_future = _avg(future_tmax)

    last_update = max((x["updated_at"] for x in days if x["has_data"]), default=None)

    return {
        "days": days,
        "aggregates": {
            "avg_past_tmax": avg_past,
            "avg_future_tmax": avg_future,
            "diff": round(avg_future - avg_past, 1) if avg_past is not None and avg_future is not None else None,
            "past_rain_days": sum(1 for x in past if (x.get("precipitation") or 0) > 0),
            "future_rain_days": sum(1 for x in future if (x.get("precipitation") or 0) > 0),
        },
        "last_update_ts": last_update,
    }