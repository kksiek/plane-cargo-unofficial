from __future__ import annotations

import re

from app.config import settings
from app.clients.base import create_mt_session
from app.models.vessels import (
    SHIP_TYPE_MAP,
    PortInfo,
    VesselBrief,
    VesselCompany,
    VesselDetail,
    VesselGeneral,
    VesselPhoto,
    VesselPosition,
    VesselSearchResult,
    VesselTileResponse,
    VesselVoyage,
)

# MT uses a non-standard tile grid at z:3 (5 cols x 4 rows).
# Higher zoom levels require authentication.
_Z3_TILES = [(x, y) for x in range(5) for y in range(4)]


def _tiles_for_zoom(zoom: int) -> list[tuple[int, int]]:
    if zoom == 3:
        return _Z3_TILES
    cols = zoom + 2
    return [(x, y) for x in range(cols) for y in range(4)]


def _parse_vessel_row(row: dict) -> VesselBrief:
    type_id = int(row.get("SHIPTYPE", 0) or 0)
    speed_raw = row.get("SPEED")
    speed = float(speed_raw) / 10.0 if speed_raw else None
    return VesselBrief(
        ship_id=str(row.get("SHIP_ID", "")),
        name=row.get("SHIPNAME"),
        latitude=float(row["LAT"]) if row.get("LAT") else None,
        longitude=float(row["LON"]) if row.get("LON") else None,
        speed=speed,
        course=float(row["COURSE"]) if row.get("COURSE") else None,
        heading=float(row["HEADING"]) if row.get("HEADING") else None,
        elapsed_minutes=int(row["ELAPSED"]) if row.get("ELAPSED") else None,
        destination=row.get("DESTINATION"),
        flag=row.get("FLAG"),
        length=float(row["LENGTH"]) if row.get("LENGTH") else None,
        width=float(row["WIDTH"]) if row.get("WIDTH") else None,
        ship_type_id=type_id,
        ship_type=SHIP_TYPE_MAP.get(type_id, "Unknown"),
        dwt=float(row["DWT"]) if row.get("DWT") else None,
    )


# ======================== TILE / BOUNDS ========================

async def get_vessels_by_tile(zoom: int, tile_x: int, tile_y: int) -> VesselTileResponse:
    url = f"{settings.mt_base}/getData/get_data_json_4/z:{zoom}/X:{tile_x}/Y:{tile_y}/station:0"
    async with create_mt_session(settings.request_timeout) as session:
        resp = await session.get(url)
        resp.raise_for_status()
        data = resp.json()
    rows = data.get("data", {}).get("rows", [])
    return VesselTileResponse(vessels=[_parse_vessel_row(r) for r in rows], total_in_tile=len(rows))


async def get_vessels_by_bounds(
    north: float, south: float, west: float, east: float, zoom: int = 3,
) -> list[VesselBrief]:
    tiles = _tiles_for_zoom(zoom)
    all_vessels: list[VesselBrief] = []
    seen_ids: set[str] = set()
    async with create_mt_session(settings.request_timeout) as session:
        for tx, ty in tiles:
            url = f"{settings.mt_base}/getData/get_data_json_4/z:{zoom}/X:{tx}/Y:{ty}/station:0"
            try:
                resp = await session.get(url)
                resp.raise_for_status()
                data = resp.json()
                for row in data.get("data", {}).get("rows", []):
                    sid = str(row.get("SHIP_ID", ""))
                    if sid and sid not in seen_ids:
                        lat = float(row.get("LAT", 0) or 0)
                        lon = float(row.get("LON", 0) or 0)
                        if south <= lat <= north and west <= lon <= east:
                            seen_ids.add(sid)
                            all_vessels.append(_parse_vessel_row(row))
            except Exception:
                continue
    return all_vessels


# ======================== TOTAL / SEARCH ========================

async def get_total_ships() -> int:
    async with create_mt_session(settings.request_timeout) as session:
        resp = await session.get(f"{settings.mt_base}/getData/get_total_ships")
        resp.raise_for_status()
        return int(resp.text.strip())


async def search_vessels(query: str) -> list[VesselSearchResult]:
    async with create_mt_session(settings.request_timeout) as session:
        resp = await session.get(
            f"{settings.mt_base}/en/global_search/search", params={"term": query}
        )
        resp.raise_for_status()
        data = resp.json()
    return [
        VesselSearchResult(
            id=item.get("id"),
            name=item.get("value"),
            type=item.get("type"),
            type_id=item.get("typeId"),
            description=item.get("desc"),
            url=item.get("url"),
            flag=item.get("flag"),
        )
        for item in data.get("results", [])
    ]


# ======================== VESSEL DETAIL ========================

def _parse_general(d: dict, ship_id: int) -> VesselGeneral:
    ct = d.get("commercial_type", {}) or {}
    return VesselGeneral(
        ship_id=d.get("shipId", ship_id),
        name=d.get("name"),
        ais_name=d.get("aisName"),
        imo=d.get("imo"),
        mmsi=d.get("mmsi"),
        callsign=d.get("callsign"),
        length=d.get("length"),
        width=d.get("width") or d.get("breadth"),
        country=d.get("country"),
        country_code=d.get("countryCode"),
        vessel_type=d.get("type"),
        vessel_type_id=d.get("typeId"),
        subtype=d.get("subtype") or d.get("typeSpecific"),
        commercial_type=ct.get("market_name") or d.get("comFleetGroupedTypeName"),
        commercial_size_class=ct.get("size_class_name"),
        transponder_class=d.get("aisTransponderClass"),
    )


def _parse_position(d: dict, ship_id: int) -> VesselPosition:
    return VesselPosition(
        ship_id=d.get("shipId", ship_id),
        latitude=d.get("lat"),
        longitude=d.get("lon"),
        speed=d.get("speed"),
        course=d.get("course"),
        heading=d.get("heading"),
        rate_of_turn=d.get("rateOfTurn"),
        draught=d.get("draught"),
        timestamp=d.get("timestamp"),
        timezone=d.get("timezone"),
        navigational_status=d.get("navigationalStatus"),
        area_name=d.get("areaName"),
        area_code=d.get("areaCode"),
        station_type=d.get("stationType"),
        station_name=d.get("stationName"),
        is_vessel_in_range=d.get("isVesselInRange"),
    )


def _parse_voyage(d: dict, ship_id: int) -> VesselVoyage:
    dep = d.get("departurePort", {}) or {}
    arr = d.get("arrivalPort", {}) or {}
    return VesselVoyage(
        ship_id=d.get("shipId", ship_id),
        eta=d.get("eta") or d.get("etaReported"),
        eta_timezone=d.get("etaTimezone") or (
            (d.get("etaReportedOffset") or 0) // 60 if d.get("etaReportedOffset") else None
        ),
        reported_destination=d.get("reportedDestination"),
        distance_to_go=d.get("distanceToGo") if not isinstance(d.get("distanceToGo"), dict) else None,
        progress=d.get("progress"),
        departure_port_id=int(dep["id"]) if dep.get("id") else d.get("departurePortId"),
        departure_port_name=dep.get("name"),
        departure_port_code=dep.get("code"),
        departure_port_country=dep.get("countryCode"),
        departure_timestamp=dep.get("timestamp") or d.get("departureTimestamp"),
        departure_label=dep.get("timestampLabel") or d.get("departureLabel"),
        arrival_port_id=int(arr["id"]) if arr.get("id") else d.get("arrivalPortId"),
        arrival_port_name=arr.get("name"),
        arrival_port_code=arr.get("code"),
        arrival_port_country=arr.get("countryCode"),
        arrival_timestamp=arr.get("timestamp") or d.get("arrivalTimestamp"),
        arrival_label=arr.get("timestampLabel") or d.get("arrivalLabel"),
        recorded_max_speed=d.get("recordedMaxSpeed"),
        recorded_avg_speed=d.get("recordedAverageSpeed"),
        draught_reported=d.get("draughtReported"),
        estimated_route_found=d.get("estimatedRouteFound"),
    )


async def get_vessel_detail(ship_id: int) -> VesselDetail:
    base = settings.mt_base
    raw: dict = {}
    general = None
    position = None
    voyage = None
    photos: list[VesselPhoto] = []
    photo_count = 0
    companies: list[VesselCompany] = []
    dest_port_id = None
    nearby_port_id = None
    summary_pos = None
    summary_part = None

    detail_ref = f"{base}/en/ais/details/ships/shipid:{ship_id}"

    async with create_mt_session(30.0) as session:
        await session.get(detail_ref)

        # Fetch all endpoints in sequence (same session)
        endpoints = {
            "general": f"/en/vessels/{ship_id}/general",
            "position": f"/en/vessels/{ship_id}/position",
            "voyage_simple": f"/en/vessels/{ship_id}/voyage",
            "summary": f"/en/vessels/{ship_id}/summary",
            "vessel_info": f"/vesselDetails/vesselInfo/shipid:{ship_id}",
            "voyage_detail": f"/vesselDetails/voyageInfo/shipid:{ship_id}",
            "photos": f"/vesselDetails/photos/shipid:{ship_id}",
            "companies": f"/vesselDetails/companies/shipid:{ship_id}",
        }

        for key, path in endpoints.items():
            try:
                r = await session.get(f"{base}{path}", referer=detail_ref)
                if r.status_code == 200:
                    raw[key] = r.json()
            except Exception:
                pass

        # Parse general (merge /general + /vesselInfo)
        if "general" in raw:
            general = _parse_general(raw["general"], ship_id)
        if "vessel_info" in raw:
            vi = raw["vessel_info"]
            if not general:
                general = _parse_general(vi, ship_id)
            else:
                general.year_built = general.year_built or vi.get("yearBuilt")
                general.gross_tonnage = vi.get("grossTonnage")
                general.deadweight = vi.get("deadweight")
                general.teu = vi.get("teu")
                general.liquid_gas = vi.get("liquidGas")
                general.status = vi.get("status")
                general.home_port = vi.get("homePort")

        # Position
        if "position" in raw:
            position = _parse_position(raw["position"], ship_id)

        # Voyage (prefer detailed)
        if "voyage_detail" in raw:
            voyage = _parse_voyage(raw["voyage_detail"], ship_id)
        elif "voyage_simple" in raw:
            voyage = _parse_voyage(raw["voyage_simple"], ship_id)

        # Summary
        if "summary" in raw:
            summary_pos = raw["summary"].get("position")
            summary_part = raw["summary"].get("particulars")

        # Photos
        if "photos" in raw:
            pd = raw["photos"]
            photo_count = pd.get("count", 0)
            for url in pd.get("photoUrl", []):
                m = re.search(r"photo_id=(\d+)", url)
                if m:
                    photos.append(VesselPhoto(photo_id=int(m.group(1)), url=url))

        # Companies
        if "companies" in raw:
            cd = raw["companies"]
            dest_port_id = cd.get("destinationPortId")
            nearby_port_id = cd.get("nearbyPortId")
            for c in cd.get("companiesList", []):
                companies.append(VesselCompany(
                    id=c.get("id"),
                    name=c.get("name"),
                    activity=c.get("activity"),
                    country=c.get("country"),
                    status=c.get("status"),
                    link=c.get("link"),
                    port_id=c.get("portId"),
                ))

    return VesselDetail(
        general=general,
        position=position,
        voyage=voyage,
        photos=photos,
        photo_count=photo_count,
        companies=companies,
        destination_port_id=dest_port_id,
        nearby_port_id=nearby_port_id,
        summary_position=summary_pos,
        summary_particulars=summary_part,
        raw=raw,
    )


# ======================== PORT ========================

async def get_port_info(port_id: int) -> PortInfo:
    base = settings.mt_base
    async with create_mt_session(settings.request_timeout) as session:
        await session.get(f"{base}/en/ais/details/ports/{port_id}")
        ref = f"{base}/en/ais/details/ports/{port_id}"

        general = {}
        summary_text = None

        try:
            r = await session.get(f"{base}/en/ports/{port_id}/general", referer=ref)
            if r.status_code == 200:
                general = r.json()
        except Exception:
            pass

        try:
            r = await session.get(f"{base}/en/ports/{port_id}/summary", referer=ref)
            if r.status_code == 200:
                summary_text = r.json().get("location")
        except Exception:
            pass

    country = general.get("country", {}) or {}
    return PortInfo(
        id=port_id,
        name=general.get("name"),
        unlocode=general.get("unlocode"),
        type=general.get("type"),
        size=general.get("size"),
        latitude=general.get("lat"),
        longitude=general.get("lon"),
        timezone=general.get("timezone"),
        country=country.get("name"),
        country_code=country.get("code"),
        alternative_names=general.get("alternativeNames", []),
        summary=summary_text,
    )
