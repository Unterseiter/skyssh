from collections import Counter, defaultdict
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import os

import httpx

METNO_URL = "https://api.met.no/weatherapi/locationforecast/2.0/compact"
USER_AGENT = os.getenv("USER_AGENT", "SkySSH/1.0 wwwandromedix@yandex.ru")
TIMEZONE = ZoneInfo("Europe/Moscow")


async def fetch_forecast(lat: float, lon: float) -> dict:
    params = {"lat": lat, "lon": lon}
    async with httpx.AsyncClient(timeout=15.0, trust_env=False) as client:
        resp = await client.get(METNO_URL, params=params, headers={"User-Agent": USER_AGENT})
        resp.raise_for_status()
        return resp.json()


def _parse_time(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def aggregate_daily(payload: dict) -> tuple[dict[str, dict], int]:
    """Group hourly/6-hourly timeseries into local-date buckets.

    Returns ({date_iso: {tmax, tmin, precipitation, symbol_code}}, metno_updated_at_ts).
    """
    series = payload["properties"]["timeseries"]
    meta = payload["properties"]["meta"]
    updated_at_ts = int(_parse_time(meta["updated_at"]).timestamp())

    temps: dict[str, list[float]] = defaultdict(list)
    precip: dict[str, float] = defaultdict(float)
    symbols: dict[str, list[str]] = defaultdict(list)

    n = len(series)
    for i, entry in enumerate(series):
        t_utc = _parse_time(entry["time"])
        day = t_utc.astimezone(TIMEZONE).date().isoformat()
        data = entry["data"]

        temp = data["instant"]["details"].get("air_temperature")
        if temp is not None:
            temps[day].append(temp)

        # met.no tiles the timeline: use next_6_hours only where the next entry is 6h away,
        # otherwise next_1_hours. Avoids double-counting precipitation.
        use_6h = False
        if i + 1 < n:
            gap = _parse_time(series[i + 1]["time"]) - t_utc
            use_6h = gap >= timedelta(hours=6)
        else:
            use_6h = "next_6_hours" in data

        block = data.get("next_6_hours") if use_6h else (data.get("next_1_hours") or data.get("next_6_hours"))
        if not block:
            continue

        amount = block.get("details", {}).get("precipitation_amount")
        if amount is not None:
            precip[day] += amount

        sym = block.get("summary", {}).get("symbol_code")
        if sym:
            symbols[day].append(sym)

    result: dict[str, dict] = {}
    for day, values in temps.items():
        syms = symbols.get(day) or []
        if syms:
            common = Counter(syms).most_common(1)[0][0]
            sym = common.replace("_day", "").replace("_night", "")
        else:
            sym = None
        result[day] = {
            "tmax": round(max(values), 1),
            "tmin": round(min(values), 1),
            "precipitation": round(precip.get(day, 0.0), 2),
            "symbol_code": sym,
        }
    return result, updated_at_ts