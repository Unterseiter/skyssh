import httpx

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"

DAILY_FIELDS = [
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "weather_code",
]


async def fetch_weather(lat: float, lon: float) -> dict:
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": ",".join(DAILY_FIELDS),
        "past_days": 3,
        "forecast_days": 14,
        "timezone": "auto",
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(OPEN_METEO_URL, params=params)
        resp.raise_for_status()
        return resp.json()


async def geocode(query: str) -> list[dict]:
    params = {"name": query, "count": 5, "language": "ru", "format": "json"}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(GEOCODE_URL, params=params)
        resp.raise_for_status()
        data = resp.json()
    results = data.get("results", [])
    return [
        {"name": r["name"], "country": r.get("country"), "lat": r["latitude"], "lon": r["longitude"]}
        for r in results
    ]


def build_aggregates(payload: dict) -> dict:
    daily = payload["daily"]
    tmax = daily["temperature_2m_max"]
    precip = daily["precipitation_sum"]

    past_count = 3
    past_tmax = [t for t in tmax[:past_count] if t is not None]
    future_tmax = [t for t in tmax[past_count:] if t is not None]
    past_precip = [p for p in precip[:past_count] if p is not None]
    future_precip = [p for p in precip[past_count:] if p is not None]

    avg_past = round(sum(past_tmax) / len(past_tmax), 1) if past_tmax else None
    avg_future = round(sum(future_tmax) / len(future_tmax), 1) if future_tmax else None
    diff = round(avg_future - avg_past, 1) if avg_past is not None and avg_future is not None else None

    return {
        "avg_past_tmax": avg_past,
        "avg_future_tmax": avg_future,
        "diff": diff,
        "past_rain_days": sum(1 for p in past_precip if p > 0),
        "future_rain_days": sum(1 for p in future_precip if p > 0),
    }