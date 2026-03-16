from __future__ import annotations

from pydantic import BaseModel, Field


class FlightBrief(BaseModel):
    flight_id: str
    icao24: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    heading: int | None = None
    altitude: int | None = None
    ground_speed: int | None = None
    squawk: str | None = None
    aircraft_type: str | None = None
    registration: str | None = None
    timestamp: int | None = None
    origin_iata: str | None = None
    destination_iata: str | None = None
    flight_number: str | None = None
    on_ground: bool = False
    vertical_speed: int | None = None
    callsign: str | None = None
    airline_icao: str | None = None


class FlightFeedResponse(BaseModel):
    full_count: int = 0
    version: int | None = None
    flights: list[FlightBrief] = []


# --------------- Trail / Track ---------------

class TrailPoint(BaseModel):
    lat: float
    lng: float
    alt: int = 0
    spd: int = 0
    ts: int = 0
    hd: int = 0


class PlaybackTrackPoint(BaseModel):
    latitude: float
    longitude: float
    altitude_feet: float = 0
    altitude_meters: float = 0
    speed_kts: float = 0
    speed_kmh: float = 0
    speed_mph: float = 0
    vertical_speed_fpm: float = 0
    vertical_speed_ms: float = 0
    heading: float = 0
    squawk: str | None = None
    timestamp: int = 0


# --------------- Airport ---------------

class AirportInfo(BaseModel):
    name: str | None = None
    iata: str | None = None
    icao: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    altitude: int | None = None
    country: str | None = None
    country_code: str | None = None
    city: str | None = None
    timezone: str | None = None
    terminal: str | None = None
    gate: str | None = None
    baggage: str | None = None


class AirportStats(BaseModel):
    delay_index: float | None = None
    delay_avg_min: int | None = None
    on_time: int | None = None
    delayed: int | None = None
    delayed_pct: float | None = None
    cancelled: int | None = None
    cancelled_pct: float | None = None
    trend: str | None = None


class AirportWeather(BaseModel):
    metar: str | None = None
    temp_celsius: float | None = None
    temp_fahrenheit: float | None = None
    dewpoint_celsius: float | None = None
    humidity: int | None = None
    pressure_hpa: int | None = None
    wind_direction_deg: int | None = None
    wind_direction_text: str | None = None
    wind_speed_kts: int | None = None
    wind_speed_kmh: int | None = None
    visibility_km: float | None = None
    sky_condition: str | None = None
    flight_category: str | None = None


class AirportRunway(BaseModel):
    name: str | None = None
    length_m: int | None = None
    length_ft: int | None = None
    surface: str | None = None


class AirportDetail(BaseModel):
    name: str | None = None
    iata: str | None = None
    icao: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    elevation: int | None = None
    country: str | None = None
    country_code: str | None = None
    city: str | None = None
    timezone: str | None = None
    website: str | None = None
    webcam: str | None = None
    wikipedia: str | None = None
    weather: AirportWeather | None = None
    runways: list[AirportRunway] = []
    aircraft_on_ground: int | None = None
    arrivals_stats: AirportStats | None = None
    departures_stats: AirportStats | None = None
    scheduled_routes_total: int | None = None
    airports_served: int | None = None
    countries_served: int | None = None
    schedule: dict | None = None
    raw: dict = Field(default_factory=dict)


# --------------- Flight detail ---------------

class FlightTime(BaseModel):
    scheduled_departure: int | None = None
    scheduled_arrival: int | None = None
    real_departure: int | None = None
    real_arrival: int | None = None
    estimated_departure: int | None = None
    estimated_arrival: int | None = None
    eta: int | None = None
    updated: int | None = None
    historical_flighttime: int | None = None
    historical_delay: int | None = None


class FlightDetail(BaseModel):
    flight_id: str
    flight_number: str | None = None
    flight_number_alt: str | None = None
    callsign: str | None = None
    status_text: str | None = None
    status_icon: str | None = None
    status_live: bool = False
    aircraft_model_code: str | None = None
    aircraft_model: str | None = None
    aircraft_registration: str | None = None
    aircraft_hex: str | None = None
    aircraft_age: str | None = None
    aircraft_country: str | None = None
    aircraft_images: list[str] = []
    aircraft_images_large: list[str] = []
    airline_name: str | None = None
    airline_short: str | None = None
    airline_iata: str | None = None
    airline_icao: str | None = None
    owner_name: str | None = None
    owner_iata: str | None = None
    owner_icao: str | None = None
    origin: AirportInfo | None = None
    destination: AirportInfo | None = None
    time: FlightTime | None = None
    trail: list[TrailPoint] = []
    flight_history: list[dict] = Field(default_factory=list)
    raw: dict = Field(default_factory=dict)


# --------------- Playback ---------------

class FlightPlayback(BaseModel):
    flight_id: str
    flight_number: str | None = None
    callsign: str | None = None
    aircraft_model: str | None = None
    aircraft_registration: str | None = None
    airline_name: str | None = None
    origin: AirportInfo | None = None
    destination: AirportInfo | None = None
    median_time: int | None = None
    median_delay: int | None = None
    track: list[PlaybackTrackPoint] = []
    raw: dict = Field(default_factory=dict)


# --------------- Flight list / history ---------------

class FlightHistoryEntry(BaseModel):
    flight_id: str | None = None
    flight_number: str | None = None
    callsign: str | None = None
    status: str | None = None
    aircraft_type: str | None = None
    aircraft_registration: str | None = None
    airline_name: str | None = None
    origin_iata: str | None = None
    origin_name: str | None = None
    destination_iata: str | None = None
    destination_name: str | None = None
    scheduled_departure: int | None = None
    real_departure: int | None = None
    scheduled_arrival: int | None = None
    real_arrival: int | None = None
    duration: int | None = None


class FlightListResponse(BaseModel):
    query: str
    fetch_by: str
    flights: list[FlightHistoryEntry] = []
    has_more: bool = False
    raw: dict = Field(default_factory=dict)


# --------------- Search ---------------

class SearchResult(BaseModel):
    id: str | None = None
    label: str | None = None
    detail: dict | None = None
    type: str | None = None
    match: str | None = None


# --------------- Disruptions ---------------

class DisruptionAirport(BaseModel):
    iata: str | None = None
    icao: str | None = None
    name: str | None = None
    city: str | None = None
    country: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    weather_temp_c: float | None = None
    weather_wind_kts: int | None = None
    weather_sky: str | None = None
    arrivals_delay_index: float | None = None
    arrivals_avg_delay_min: int | None = None
    arrivals_delayed_pct: float | None = None
    arrivals_cancelled_pct: float | None = None
    departures_delay_index: float | None = None
    departures_avg_delay_min: int | None = None
    departures_delayed_pct: float | None = None
    departures_cancelled_pct: float | None = None
