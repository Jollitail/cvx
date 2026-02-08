"""Base scraper with rate limiting, caching, and audit logging."""

import asyncio
import logging
from abc import ABC, abstractmethod
from datetime import datetime, timezone

import httpx

from tesseract.config import settings

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """Base class for all Tesseract scrapers.

    Provides rate limiting, HTTP client management, and standardized
    error handling. All scrapers should inherit from this class.
    """

    source_type: str = "unknown"

    def __init__(self) -> None:
        self._last_request_time: float = 0
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                headers={"User-Agent": settings.scraper_user_agent},
                timeout=30.0,
                follow_redirects=True,
            )
        return self._client

    async def _rate_limit(self) -> None:
        """Enforce rate limiting between requests."""
        now = asyncio.get_event_loop().time()
        elapsed = now - self._last_request_time
        if elapsed < settings.scraper_rate_limit:
            await asyncio.sleep(settings.scraper_rate_limit - elapsed)
        self._last_request_time = asyncio.get_event_loop().time()

    async def fetch(self, url: str) -> httpx.Response:
        """Fetch a URL with rate limiting and error handling."""
        await self._rate_limit()
        client = await self._get_client()

        logger.info("Fetching %s", url)
        response = await client.get(url)
        response.raise_for_status()
        return response

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    @abstractmethod
    async def scrape(self) -> list[dict]:
        """Run the scraper and return extracted records.

        Each record should be a dict with at minimum:
        - source_type: str (matching self.source_type)
        - source_url: str
        - raw_data: dict (original scraped data)
        - scraped_at: str (ISO timestamp)
        """
        ...

    def _make_record(self, source_url: str, raw_data: dict) -> dict:
        """Create a standardized scraper output record."""
        return {
            "source_type": self.source_type,
            "source_url": source_url,
            "raw_data": raw_data,
            "scraped_at": datetime.now(timezone.utc).isoformat(),
        }
