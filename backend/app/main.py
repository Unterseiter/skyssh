import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .db import init_db
from .geocode import geocode
from .locations import (
    add_location, cleanup_unused_locations, delete_location, ensure_default_location,
    get_forecast, get_location, list_locations, touch_location, update_all_forecasts,
    update_location_forecast,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("skyssh")

UPDATE_INTERVAL_SECONDS = 6 * 3600


async def _background_updater():
    while True:
        try:
            log.info("Background: updating forecasts")
            await update_all_forecasts()
            deleted = cleanup_unused_locations()
            if deleted:
                log.info("Background: removed %d unused locations", deleted)
        except Exception:
            log.exception("Background update failed")
        await asyncio.sleep(UPDATE_INTERVAL_SECONDS)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    ensure_default_location()
    task = asyncio.create_task(_background_updater())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AddLocationPayload(BaseModel):
    name: str
    display_name: str | None = None
    lat: float
    lon: float


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/geocode")
async def api_geocode(q: str = Query(..., min_length=1)):
    results = await geocode(q)
    if not results:
        raise HTTPException(404, "Location not found")
    return {"results": results}


@app.get("/api/locations")
def api_locations():
    return {"locations": list_locations()}


@app.post("/api/locations")
async def api_add_location(payload: AddLocationPayload):
    try:
        loc = add_location(
            payload.name,
            payload.display_name or payload.name,
            payload.lat,
            payload.lon,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))

    if loc["status"] == "created":
        try:
            await update_location_forecast(loc["id"], payload.lat, payload.lon)
        except Exception:
            log.exception("Initial fetch failed for location %s", loc["id"])

    return loc


@app.delete("/api/locations/{location_id}")
def api_delete_location(location_id: int):
    try:
        delete_location(location_id)
    except LookupError:
        raise HTTPException(404, "Location not found")
    except PermissionError as e:
        raise HTTPException(400, str(e))
    return {"status": "deleted"}


@app.get("/api/forecast/{location_id}")
def api_forecast(location_id: int):
    if not get_location(location_id):
        raise HTTPException(404, "Location not found")
    touch_location(location_id)
    return get_forecast(location_id)