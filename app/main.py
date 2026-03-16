from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers.flights import router as flights_router
from app.routers.vessels import router as vessels_router

app = FastAPI(
    title="Plane & Cargo Tracker API",
    description=(
        "Unified proxy API for FlightRadar24 (flights) and MarineTraffic (vessels). "
        "Collects real-time positions, details, and trail coordinates for map overlay."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(flights_router)
app.include_router(vessels_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
