from __future__ import annotations

from fastapi import APIRouter, Query

from app.clients import flightradar as fr24
from app.models.flights import (
    AirportDetail,
    DisruptionAirport,
    FlightDetail,
    FlightFeedResponse,
    FlightListResponse,
    FlightPlayback,
    SearchResult,
)

router = APIRouter(prefix="/flights", tags=["flights"])


@router.get("/feed", response_model=FlightFeedResponse)
async def flight_feed(
    bounds: str = Query(
        ...,
        description="Viewport bounds: north_lat,south_lat,west_lon,east_lon",
        examples=["54.5,49.5,14,24"],
    ),
    airline: str | None = Query(None, description="ICAO airline code (e.g. LOT)"),
    aircraft_type: str | None = Query(None, description="ICAO type (e.g. B738)"),
    registration: str | None = Query(None, description="Aircraft registration"),
    limit: int = Query(5000, ge=1, le=10000),
):
    """Real-time flights within map bounds."""
    return await fr24.get_flight_feed(
        bounds=bounds, airline=airline,
        aircraft_type=aircraft_type, registration=registration, limit=limit,
    )


@router.get("/detail/{flight_id}", response_model=FlightDetail)
async def flight_detail(flight_id: str):
    """Full flight details: aircraft, airline, airports, trail coordinates, times, history."""
    return await fr24.get_flight_detail(flight_id)


@router.get("/playback/{flight_id}", response_model=FlightPlayback)
async def flight_playback(
    flight_id: str,
    timestamp: int | None = Query(None, description="Unix timestamp for historical playback"),
):
    """Flight track playback with detailed speed/altitude/vertical speed per point."""
    return await fr24.get_flight_playback(flight_id, timestamp=timestamp)


@router.get("/history", response_model=FlightListResponse)
async def flight_history(
    q: str = Query(..., description="Query: flight number (LO29), registration (SP-LSA), or route (WAW-ORD)"),
    fetch_by: str = Query("flight", description="Search by: flight, reg, or route"),
    limit: int = Query(25, ge=1, le=100),
    page: int = Query(1, ge=1),
):
    """Flight history by flight number, registration, or route."""
    return await fr24.get_flight_list(q, fetch_by=fetch_by, limit=limit, page=page)


@router.get("/search", response_model=list[SearchResult])
async def flight_search(
    q: str = Query(..., min_length=1),
    limit: int = Query(50, ge=1, le=200),
):
    """Search flights, airlines, airports, aircraft."""
    return await fr24.search(q, limit=limit)


@router.get("/airport/{code}", response_model=AirportDetail)
async def airport_detail(
    code: str,
    limit: int = Query(100, ge=1, le=500),
    page: int = Query(1, ge=1),
):
    """Airport: details, weather, runways, schedule, stats."""
    return await fr24.get_airport(code, limit=limit, page=page)


@router.get("/most-tracked")
async def most_tracked():
    """Currently most tracked flights worldwide."""
    return await fr24.get_most_tracked()


@router.get("/airlines")
async def airlines():
    """Active airlines extracted from the live feed."""
    return await fr24.get_airlines()


@router.get("/zones")
async def zones():
    """Map zone/region definitions with bounding boxes."""
    return await fr24.get_zones()


@router.get("/disruptions", response_model=list[DisruptionAirport])
async def disruptions():
    """Airport disruptions with delay/cancellation stats and weather."""
    return await fr24.get_airport_disruptions()
