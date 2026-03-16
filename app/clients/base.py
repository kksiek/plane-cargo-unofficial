from __future__ import annotations

import httpx
from curl_cffi.requests import AsyncSession

_FR24_HEADERS = {
    "accept": "application/json",
    "accept-encoding": "gzip, deflate, br",
    "accept-language": "en-US,en;q=0.9",
    "cache-control": "no-cache",
    "origin": "https://www.flightradar24.com",
    "referer": "https://www.flightradar24.com/",
    "user-agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
}

_MT_HEADERS = {
    "x-requested-with": "XMLHttpRequest",
}

_MT_INIT_URL = "https://www.marinetraffic.com/en/ais/home/centerx:0/centery:30/zoom:3"


def create_fr24_client(timeout: float = 15.0) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        headers=_FR24_HEADERS,
        timeout=timeout,
        follow_redirects=True,
    )


class MTSession:
    """MarineTraffic session using curl_cffi to bypass Cloudflare.

    Usage:
        async with MTSession() as session:
            resp = await session.get(url)
    """

    def __init__(self, timeout: float = 15.0):
        self._timeout = timeout
        self._session: AsyncSession | None = None
        self._initialized = False

    async def __aenter__(self) -> "MTSession":
        self._session = AsyncSession(
            impersonate="chrome131",
            timeout=self._timeout,
        )
        await self._session.__aenter__()
        return self

    async def __aexit__(self, *exc):
        if self._session:
            await self._session.__aexit__(*exc)

    async def _ensure_init(self):
        """Visit the main page once to establish Cloudflare cookies."""
        if self._initialized:
            return
        await self._session.get(_MT_INIT_URL)
        self._initialized = True

    async def get(self, url: str, *, params: dict | None = None, referer: str | None = None):
        await self._ensure_init()
        headers = dict(_MT_HEADERS)
        if referer:
            headers["referer"] = referer
        else:
            headers["referer"] = _MT_INIT_URL
        return await self._session.get(url, params=params, headers=headers)


def create_mt_session(timeout: float = 15.0) -> MTSession:
    return MTSession(timeout=timeout)
