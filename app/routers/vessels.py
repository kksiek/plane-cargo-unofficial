from __future__ import annotations

from fastapi import APIRouter, Query

from app.clients import marinetraffic as mt
from app.models.vessels import (
    PortInfo,
    VesselBrief,
    VesselDetail,
    VesselSearchResult,
    VesselTileResponse,
)

router = APIRouter(prefix="/vessels", tags=["vessels"])


@router.get("/tile", response_model=VesselTileResponse)
async def vessels_by_tile(
    zoom: int = Query(..., ge=1, le=18, description="Map zoom level"),
    x: int = Query(..., ge=0, description="Tile X coordinate"),
    y: int = Query(..., ge=0, description="Tile Y coordinate"),
):
    """Vessels for a specific map tile (MT proprietary grid)."""
    return await mt.get_vessels_by_tile(zoom, x, y)


@router.get("/bounds", response_model=list[VesselBrief])
async def vessels_by_bounds(
    north: float = Query(..., ge=-90, le=90),
    south: float = Query(..., ge=-90, le=90),
    west: float = Query(..., ge=-180, le=180),
    east: float = Query(..., ge=-180, le=180),
    zoom: int = Query(3, ge=1, le=18, description="Tile zoom (3 works best without login)"),
):
    """Vessels within a bounding box. Scans tiles and filters by lat/lon."""
    return await mt.get_vessels_by_bounds(north, south, west, east, zoom)


@router.get("/total")
async def total_ships():
    """Total number of tracked ships globally."""
    count = await mt.get_total_ships()
    return {"total_ships": count}


@router.get("/search", response_model=list[VesselSearchResult])
async def search_vessels(
    q: str = Query(..., min_length=1),
):
    """Search vessels, ports, and articles."""
    return await mt.search_vessels(q)


@router.get("/detail/{ship_id}", response_model=VesselDetail)
async def vessel_detail(ship_id: int):
    """Complete vessel details: general (tonnage, TEU, DWT), position, voyage
    (ports, speeds), photos, companies, summary. Merges data from 8 MT endpoints."""
    return await mt.get_vessel_detail(ship_id)


@router.get("/port/{port_id}", response_model=PortInfo)
async def port_info(port_id: int):
    """Port details: name, coordinates, UNLOCODE, country, summary."""
    return await mt.get_port_info(port_id)
