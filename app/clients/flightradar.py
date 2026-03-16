from __future__ import annotations

from app.config import settings
from app.clients.base import create_fr24_client
from app.models.flights import (
    AirportDetail,
    AirportInfo,
    AirportRunway,
    AirportStats,
    AirportWeather,
    DisruptionAirport,
    FlightBrief,
    FlightDetail,
    FlightFeedResponse,
    FlightHistoryEntry,
    FlightListResponse,
    FlightPlayback,
    FlightTime,
    PlaybackTrackPoint,
    SearchResult,
    TrailPoint,
)

# Feed array indices
_IDX = dict(
    ICAO24=0, LAT=1, LNG=2, HEADING=3, ALT=4, SPD=5, SQUAWK=6,
    RADAR=7, ACTYPE=8, REG=9, TS=10, ORIG=11, DEST=12, FNUM=13,
    GND=14, VSPD=15, CALLSIGN=16, SRC=17, AIRLINE=18,
)


def _safe(arr: list, idx: int, default=None):
    try:
        v = arr[idx]
        return v if v != "" else default
    except (IndexError, TypeError):
        return default


def _parse_feed_entry(fid: str, data: list) -> FlightBrief:
    return FlightBrief(
        flight_id=fid,
        icao24=_safe(data, _IDX["ICAO24"]),
        latitude=_safe(data, _IDX["LAT"]),
        longitude=_safe(data, _IDX["LNG"]),
        heading=_safe(data, _IDX["HEADING"]),
        altitude=_safe(data, _IDX["ALT"]),
        ground_speed=_safe(data, _IDX["SPD"]),
        squawk=_safe(data, _IDX["SQUAWK"]),
        aircraft_type=_safe(data, _IDX["ACTYPE"]),
        registration=_safe(data, _IDX["REG"]),
        timestamp=_safe(data, _IDX["TS"]),
        origin_iata=_safe(data, _IDX["ORIG"]),
        destination_iata=_safe(data, _IDX["DEST"]),
        flight_number=_safe(data, _IDX["FNUM"]),
        on_ground=bool(_safe(data, _IDX["GND"], 0)),
        vertical_speed=_safe(data, _IDX["VSPD"]),
        callsign=_safe(data, _IDX["CALLSIGN"]),
        airline_icao=_safe(data, _IDX["AIRLINE"]),
    )


def _extract_airport(raw: dict | None) -> AirportInfo | None:
    if not raw:
        return None
    code = raw.get("code", {})
    pos = raw.get("position", {})
    tz = raw.get("timezone", {})
    info = raw.get("info", {})
    country = pos.get("country", {})
    region = pos.get("region", {})
    return AirportInfo(
        name=raw.get("name"),
        iata=code.get("iata"),
        icao=code.get("icao"),
        latitude=pos.get("latitude"),
        longitude=pos.get("longitude"),
        altitude=pos.get("altitude"),
        country=country.get("name"),
        country_code=country.get("code"),
        city=region.get("city"),
        timezone=tz.get("name"),
        terminal=info.get("terminal"),
        gate=info.get("gate"),
        baggage=info.get("baggage"),
    )


def _extract_images(aircraft: dict, size: str = "thumbnails") -> list[str]:
    imgs = []
    for img in aircraft.get("images", {}).get(size, []):
        src = img.get("src")
        if src:
            imgs.append(src)
    return imgs


# ======================== FEED ========================

async def get_flight_feed(
    bounds: str,
    airline: str | None = None,
    aircraft_type: str | None = None,
    registration: str | None = None,
    limit: int = 5000,
) -> FlightFeedResponse:
    params: dict = {
        "bounds": bounds, "faa": "1", "satellite": "1", "mlat": "1",
        "flarm": "1", "adsb": "1", "gnd": "1", "air": "1",
        "vehicles": "1", "estimated": "1", "maxage": "14400",
        "gliders": "1", "stats": "1", "limit": str(limit),
    }
    if airline:
        params["airline"] = airline
    if aircraft_type:
        params["type"] = aircraft_type
    if registration:
        params["reg"] = registration

    async with create_fr24_client(settings.request_timeout) as client:
        resp = await client.get(
            f"{settings.fr24_feed_base}/zones/fcgi/feed.js", params=params
        )
        resp.raise_for_status()
        data = resp.json()

    flights = []
    for key, val in data.items():
        if isinstance(val, list):
            flights.append(_parse_feed_entry(key, val))

    return FlightFeedResponse(
        full_count=data.get("full_count", 0),
        version=data.get("version"),
        flights=flights,
    )


# ======================== FLIGHT DETAIL ========================

async def get_flight_detail(flight_id: str) -> FlightDetail:
    async with create_fr24_client(settings.request_timeout) as client:
        resp = await client.get(
            f"{settings.fr24_detail_base}/clickhandler/",
            params={"flight": flight_id},
        )
        resp.raise_for_status()
        data = resp.json()

    ident = data.get("identification", {})
    aircraft = data.get("aircraft", {})
    airline = data.get("airline", {})
    owner = data.get("owner") or {}
    airport = data.get("airport", {})
    status = data.get("status", {})
    time_data = data.get("time", {})
    history = data.get("flightHistory", {})

    trail = [
        TrailPoint(lat=t["lat"], lng=t["lng"], alt=t.get("alt", 0),
                   spd=t.get("spd", 0), ts=t.get("ts", 0), hd=t.get("hd", 0))
        for t in data.get("trail", []) if isinstance(t, dict)
    ]

    number = ident.get("number", {})
    sched = time_data.get("scheduled", {})
    real = time_data.get("real", {})
    est = time_data.get("estimated", {})
    other = time_data.get("other", {})
    hist = time_data.get("historical") or {}

    airline_code = airline.get("code", {}) if isinstance(airline.get("code"), dict) else {}
    owner_code = owner.get("code", {}) if isinstance(owner.get("code"), dict) else {}

    return FlightDetail(
        flight_id=flight_id,
        flight_number=number.get("default"),
        flight_number_alt=number.get("alternative"),
        callsign=ident.get("callsign"),
        status_text=status.get("text"),
        status_icon=status.get("icon"),
        status_live=status.get("live", False),
        aircraft_model_code=(aircraft.get("model") or {}).get("code"),
        aircraft_model=(aircraft.get("model") or {}).get("text"),
        aircraft_registration=aircraft.get("registration"),
        aircraft_hex=aircraft.get("hex"),
        aircraft_age=aircraft.get("age"),
        aircraft_country=(aircraft.get("country") or {}).get("name") if isinstance(aircraft.get("country"), dict) else None,
        aircraft_images=_extract_images(aircraft, "thumbnails"),
        aircraft_images_large=_extract_images(aircraft, "large"),
        airline_name=airline.get("name"),
        airline_short=airline.get("short"),
        airline_iata=airline_code.get("iata"),
        airline_icao=airline_code.get("icao"),
        owner_name=owner.get("name"),
        owner_iata=owner_code.get("iata"),
        owner_icao=owner_code.get("icao"),
        origin=_extract_airport(airport.get("origin")),
        destination=_extract_airport(airport.get("destination")),
        time=FlightTime(
            scheduled_departure=sched.get("departure"),
            scheduled_arrival=sched.get("arrival"),
            real_departure=real.get("departure"),
            real_arrival=real.get("arrival"),
            estimated_departure=est.get("departure"),
            estimated_arrival=est.get("arrival"),
            eta=other.get("eta"),
            updated=other.get("updated"),
            historical_flighttime=int(hist["flighttime"]) if hist.get("flighttime") else None,
            historical_delay=int(hist["delay"]) if hist.get("delay") else None,
        ),
        trail=trail,
        flight_history=history.get("aircraft", []),
        raw=data,
    )


# ======================== FLIGHT PLAYBACK ========================

async def get_flight_playback(flight_id: str, timestamp: int | None = None) -> FlightPlayback:
    params: dict = {"flightId": flight_id}
    if timestamp:
        params["timestamp"] = str(timestamp)

    async with create_fr24_client(30.0) as client:
        resp = await client.get(
            f"{settings.fr24_api_base}/common/v1/flight-playback.json",
            params=params,
        )
        resp.raise_for_status()
        data = resp.json()

    flight = data.get("result", {}).get("response", {}).get("data", {}).get("flight", {})
    ident = flight.get("identification", {})
    ac = flight.get("aircraft", {})
    ac_ident = ac.get("identification", {})
    airline = flight.get("airline", {})
    airport = flight.get("airport", {})
    median = flight.get("median", {})

    track = []
    for pt in flight.get("track", []):
        alt = pt.get("altitude", {})
        spd = pt.get("speed", {})
        vs = pt.get("verticalSpeed", {})
        track.append(PlaybackTrackPoint(
            latitude=pt.get("latitude", 0),
            longitude=pt.get("longitude", 0),
            altitude_feet=alt.get("feet", 0),
            altitude_meters=alt.get("meters", 0),
            speed_kts=spd.get("kts", 0),
            speed_kmh=spd.get("kmh", 0),
            speed_mph=spd.get("mph", 0),
            vertical_speed_fpm=vs.get("fpm", 0),
            vertical_speed_ms=vs.get("ms", 0),
            heading=pt.get("heading", 0),
            squawk=pt.get("squawk"),
            timestamp=pt.get("timestamp", 0),
        ))

    return FlightPlayback(
        flight_id=flight_id,
        flight_number=(ident.get("number") or {}).get("default"),
        callsign=ident.get("callsign"),
        aircraft_model=(ac.get("model") or {}).get("text"),
        aircraft_registration=ac_ident.get("registration"),
        airline_name=airline.get("name"),
        origin=_extract_airport(airport.get("origin")),
        destination=_extract_airport(airport.get("destination")),
        median_time=median.get("time"),
        median_delay=median.get("delay"),
        track=track,
        raw=data,
    )


# ======================== FLIGHT LIST / HISTORY ========================

async def get_flight_list(
    query: str,
    fetch_by: str = "flight",
    limit: int = 25,
    page: int = 1,
) -> FlightListResponse:
    async with create_fr24_client(settings.request_timeout) as client:
        resp = await client.get(
            f"{settings.fr24_api_base}/common/v1/flight/list.json",
            params={
                "query": query, "fetchBy": fetch_by,
                "limit": str(limit), "page": str(page),
            },
        )
        resp.raise_for_status()
        data = resp.json()

    response = data.get("result", {}).get("response", {})
    flights = []
    for item in response.get("data", []):
        f = item.get("flight", item)
        ident = f.get("identification", {})
        st = f.get("status") or {}
        ac = f.get("aircraft") or {}
        al = f.get("airline") or {}
        ap = f.get("airport") or {}
        tm = f.get("time", {})
        sched = tm.get("scheduled", {})
        real = tm.get("real", {})
        other = tm.get("other", {})

        orig = ap.get("origin") or {}
        dest = ap.get("destination") or {}
        orig_code = orig.get("code") or {}
        dest_code = dest.get("code") or {}

        flights.append(FlightHistoryEntry(
            flight_id=ident.get("id"),
            flight_number=(ident.get("number") or {}).get("default"),
            callsign=ident.get("callsign"),
            status=(st.get("generic", {}).get("status", {}) or {}).get("text"),
            aircraft_type=(ac.get("model") or {}).get("code"),
            aircraft_registration=ac.get("registration"),
            airline_name=al.get("name"),
            origin_iata=orig_code.get("iata") if isinstance(orig_code, dict) else None,
            origin_name=orig.get("name"),
            destination_iata=dest_code.get("iata") if isinstance(dest_code, dict) else None,
            destination_name=dest.get("name"),
            scheduled_departure=sched.get("departure"),
            real_departure=real.get("departure"),
            scheduled_arrival=sched.get("arrival"),
            real_arrival=real.get("arrival"),
            duration=other.get("duration"),
        ))

    page_info = response.get("page", {})
    return FlightListResponse(
        query=query,
        fetch_by=fetch_by,
        flights=flights,
        has_more=page_info.get("more", False),
        raw=data,
    )


# ======================== SEARCH ========================

async def search(query: str, limit: int = 50) -> list[SearchResult]:
    async with create_fr24_client(settings.request_timeout) as client:
        resp = await client.get(
            f"{settings.fr24_web_base}/v1/search/web/find",
            params={"query": query, "limit": str(limit)},
        )
        resp.raise_for_status()
        data = resp.json()

    return [
        SearchResult(
            id=str(item.get("id", "")),
            label=item.get("label"),
            detail=item.get("detail"),
            type=item.get("type"),
            match=item.get("match"),
        )
        for item in data.get("results", [])
    ]


# ======================== AIRPORT ========================

def _parse_airport_weather(w: dict | None) -> AirportWeather | None:
    if not w:
        return None
    temp = w.get("temp", {})
    dp = w.get("dewpoint", {})
    wind = w.get("wind", {})
    wind_dir = wind.get("direction", {})
    wind_spd = wind.get("speed", {})
    sky = w.get("sky", {})
    vis = sky.get("visibility", {})
    return AirportWeather(
        metar=w.get("metar"),
        temp_celsius=temp.get("celsius"),
        temp_fahrenheit=temp.get("fahrenheit"),
        dewpoint_celsius=dp.get("celsius"),
        humidity=w.get("humidity"),
        pressure_hpa=w.get("qnh"),
        wind_direction_deg=wind_dir.get("degree"),
        wind_direction_text=wind_dir.get("text"),
        wind_speed_kts=wind_spd.get("kts"),
        wind_speed_kmh=wind_spd.get("kmh"),
        visibility_km=vis.get("km"),
        sky_condition=(sky.get("condition") or {}).get("text"),
        flight_category=(w.get("flight") or {}).get("category"),
    )


def _parse_airport_stats(s: dict | None) -> AirportStats | None:
    if not s:
        return None
    recent = s.get("recent", {})
    pct = recent.get("percentage", {})
    qty = recent.get("quantity", {})
    return AirportStats(
        delay_index=recent.get("delayIndex"),
        delay_avg_min=recent.get("delayAvg"),
        on_time=qty.get("onTime"),
        delayed=qty.get("delayed"),
        delayed_pct=pct.get("delayed"),
        cancelled=qty.get("canceled"),
        cancelled_pct=pct.get("canceled"),
        trend=pct.get("trend"),
    )


async def get_airport(code: str, limit: int = 100, page: int = 1) -> AirportDetail:
    async with create_fr24_client(settings.request_timeout) as client:
        resp = await client.get(
            f"{settings.fr24_api_base}/common/v1/airport.json",
            params={"code": code, "format": "json", "limit": str(limit), "page": str(page)},
        )
        resp.raise_for_status()
        data = resp.json()

    plugin = (
        data.get("result", {}).get("response", {})
        .get("airport", {}).get("pluginData", {})
    )
    details = plugin.get("details", {})
    pos = details.get("position", {})
    code_obj = details.get("code", {})
    tz = details.get("timezone", {})
    country = pos.get("country", {})
    region = pos.get("region", {})
    urls = details.get("url", {})
    stats = details.get("stats", {})
    srs = plugin.get("scheduledRoutesStatistics", {})

    runways = []
    for rw in plugin.get("runways", []):
        length = rw.get("length", {})
        surface = rw.get("surface", {})
        runways.append(AirportRunway(
            name=rw.get("name"),
            length_m=length.get("m"),
            length_ft=length.get("ft"),
            surface=surface.get("name"),
        ))

    ac_count = plugin.get("aircraftCount", {})

    return AirportDetail(
        name=details.get("name"),
        iata=code_obj.get("iata"),
        icao=code_obj.get("icao"),
        latitude=pos.get("latitude"),
        longitude=pos.get("longitude"),
        elevation=pos.get("elevation"),
        country=country.get("name"),
        country_code=country.get("code"),
        city=region.get("city"),
        timezone=tz.get("name"),
        website=urls.get("homepage"),
        webcam=urls.get("webcam"),
        wikipedia=urls.get("wikipedia"),
        weather=_parse_airport_weather(plugin.get("weather")),
        runways=runways,
        aircraft_on_ground=ac_count.get("ground") or (ac_count.get("onGround") or {}).get("total"),
        arrivals_stats=_parse_airport_stats(stats.get("arrivals")),
        departures_stats=_parse_airport_stats(stats.get("departures")),
        scheduled_routes_total=srs.get("totalFlights") if srs else None,
        airports_served=srs.get("airportsServed") if srs else None,
        countries_served=srs.get("countriesServed") if srs else None,
        schedule=plugin.get("schedule"),
        raw=data,
    )


# ======================== OTHER ========================

async def get_most_tracked() -> dict:
    async with create_fr24_client(settings.request_timeout) as client:
        resp = await client.get(f"{settings.fr24_web_base}/flights/most-tracked")
        resp.raise_for_status()
        return resp.json()


async def get_airlines() -> list[dict]:
    feed = await get_flight_feed(bounds="72,-60,-180,180", limit=10000)
    seen: dict[str, dict] = {}
    for f in feed.flights:
        icao = f.airline_icao
        if not icao or icao in seen:
            continue
        iata = f.flight_number[:2] if f.flight_number and len(f.flight_number) >= 2 else ""
        seen[icao] = {"icao": icao, "iata": iata, "flight_count": 0}
        seen[icao]["flight_count"] = sum(
            1 for fl in feed.flights if fl.airline_icao == icao
        )
    return sorted(seen.values(), key=lambda x: x["flight_count"], reverse=True)


async def get_zones() -> dict:
    async with create_fr24_client(settings.request_timeout) as client:
        resp = await client.get(f"{settings.fr24_web_base}/js/zones.js.php")
        resp.raise_for_status()
        return resp.json()


async def get_airport_disruptions() -> list[DisruptionAirport]:
    async with create_fr24_client(settings.request_timeout) as client:
        resp = await client.get(f"{settings.fr24_web_base}/webapi/v1/airport-disruptions")
        resp.raise_for_status()
        data = resp.json()

    result = []
    for item in data.get("data", {}).get("rank", []):
        ap = item.get("airport", {})
        code = ap.get("code", {})
        country = ap.get("country", {})
        weather = ap.get("weather", {})
        arr = item.get("arrivals", {}).get("live", {})
        dep = item.get("departures", {}).get("live", {})

        result.append(DisruptionAirport(
            iata=code.get("iata"),
            icao=code.get("icao"),
            name=ap.get("name"),
            city=ap.get("city"),
            country=country.get("name"),
            latitude=ap.get("latitude"),
            longitude=ap.get("longitude"),
            weather_temp_c=(weather.get("temp") or {}).get("celsius"),
            weather_wind_kts=(weather.get("wind", {}).get("speed") or {}).get("kts"),
            weather_sky=(weather.get("sky", {}).get("condition") or {}).get("text"),
            arrivals_delay_index=arr.get("index"),
            arrivals_avg_delay_min=arr.get("averageDelayMin"),
            arrivals_delayed_pct=arr.get("delayedPercentage"),
            arrivals_cancelled_pct=arr.get("cancelledPercentage"),
            departures_delay_index=dep.get("index"),
            departures_avg_delay_min=dep.get("averageDelayMin"),
            departures_delayed_pct=dep.get("delayedPercentage"),
            departures_cancelled_pct=dep.get("cancelledPercentage"),
        ))
    return result
