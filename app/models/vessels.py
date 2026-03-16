from __future__ import annotations

from pydantic import BaseModel, Field

SHIP_TYPE_MAP: dict[int, str] = {
    0: "Unknown",
    1: "Reserved",
    2: "High Speed Craft",
    3: "Special Craft",
    4: "Fishing",
    5: "Tug",
    6: "Passenger",
    7: "Cargo",
    8: "Tanker",
    9: "Pleasure Craft / Sailing",
}


class VesselBrief(BaseModel):
    ship_id: str
    name: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    speed: float | None = None
    course: float | None = None
    heading: float | None = None
    elapsed_minutes: int | None = None
    destination: str | None = None
    flag: str | None = None
    length: float | None = None
    width: float | None = None
    ship_type_id: int | None = None
    ship_type: str | None = None
    dwt: float | None = None


class VesselTileResponse(BaseModel):
    vessels: list[VesselBrief] = []
    total_in_tile: int = 0


class VesselPosition(BaseModel):
    ship_id: int
    latitude: float | None = None
    longitude: float | None = None
    speed: float | None = None
    course: float | None = None
    heading: float | None = None
    rate_of_turn: float | None = None
    draught: float | None = None
    timestamp: int | None = None
    timezone: int | None = None
    navigational_status: str | None = None
    area_name: str | None = None
    area_code: str | None = None
    station_type: str | None = None
    station_name: str | None = None
    is_vessel_in_range: bool | None = None


class VesselVoyage(BaseModel):
    ship_id: int
    eta: int | None = None
    eta_timezone: int | None = None
    reported_destination: str | None = None
    distance_to_go: float | None = None
    progress: float | None = None
    departure_port_id: int | None = None
    departure_port_name: str | None = None
    departure_port_code: str | None = None
    departure_port_country: str | None = None
    departure_timestamp: int | None = None
    departure_label: str | None = None
    arrival_port_id: int | None = None
    arrival_port_name: str | None = None
    arrival_port_code: str | None = None
    arrival_port_country: str | None = None
    arrival_timestamp: int | None = None
    arrival_label: str | None = None
    recorded_max_speed: float | None = None
    recorded_avg_speed: float | None = None
    draught_reported: float | None = None
    estimated_route_found: bool | None = None


class VesselGeneral(BaseModel):
    ship_id: int
    name: str | None = None
    ais_name: str | None = None
    imo: int | None = None
    mmsi: int | None = None
    callsign: str | None = None
    length: float | None = None
    width: float | None = None
    country: str | None = None
    country_code: str | None = None
    vessel_type: str | None = None
    vessel_type_id: int | None = None
    subtype: str | None = None
    commercial_type: str | None = None
    commercial_size_class: str | None = None
    transponder_class: str | None = None
    year_built: int | None = None
    gross_tonnage: int | None = None
    deadweight: int | None = None
    teu: int | None = None
    liquid_gas: int | None = None
    status: str | None = None
    home_port: str | None = None


class VesselPhoto(BaseModel):
    photo_id: int
    url: str


class VesselCompany(BaseModel):
    id: str | None = None
    name: str | None = None
    activity: str | None = None
    country: str | None = None
    status: str | None = None
    link: str | None = None
    port_id: int | None = None


class VesselDetail(BaseModel):
    general: VesselGeneral | None = None
    position: VesselPosition | None = None
    voyage: VesselVoyage | None = None
    photos: list[VesselPhoto] = []
    photo_count: int = 0
    companies: list[VesselCompany] = []
    destination_port_id: int | None = None
    nearby_port_id: int | None = None
    summary_position: str | None = None
    summary_particulars: str | None = None
    raw: dict = Field(default_factory=dict)


class VesselSearchResult(BaseModel):
    id: int | None = None
    name: str | None = None
    type: str | None = None
    type_id: int | None = None
    description: str | None = None
    url: str | None = None
    flag: str | None = None


class PortInfo(BaseModel):
    id: int
    name: str | None = None
    unlocode: str | None = None
    type: str | None = None
    size: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    timezone: int | None = None
    country: str | None = None
    country_code: str | None = None
    alternative_names: list[str] = []
    summary: str | None = None
