from pydantic import BaseModel


class Settings(BaseModel):
    fr24_feed_base: str = "https://data-cloud.flightradar24.com"
    fr24_detail_base: str = "https://data-live.flightradar24.com"
    fr24_api_base: str = "https://api.flightradar24.com"
    fr24_web_base: str = "https://www.flightradar24.com"

    mt_base: str = "https://www.marinetraffic.com"

    request_timeout: float = 15.0


settings = Settings()
