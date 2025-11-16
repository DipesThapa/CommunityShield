from __future__ import annotations

import logging
from typing import Any

import httpx

from ..settings import get_settings

logger = logging.getLogger(__name__)


class SafeBrowsingClient:
    API_URL = "https://safebrowsing.googleapis.com/v4/threatMatches:find"

    def __init__(self, api_key: str | None) -> None:
        self.api_key = api_key

    async def is_malicious(self, url: str) -> bool:
        if not self.api_key:
            return False
        payload: dict[str, Any] = {
            "client": {"clientId": "communityshield", "clientVersion": "1.0"},
            "threatInfo": {
                "threatTypes": [
                    "MALWARE",
                    "SOCIAL_ENGINEERING",
                    "UNWANTED_SOFTWARE",
                    "POTENTIALLY_HARMFUL_APPLICATION",
                ],
                "platformTypes": ["ANY_PLATFORM"],
                "threatEntryTypes": ["URL"],
                "threatEntries": [{"url": url}],
            },
        }
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                response = await client.post(
                    f"{self.API_URL}?key={self.api_key}", json=payload
                )
                response.raise_for_status()
                body = response.json()
                return bool(body.get("matches"))
        except httpx.HTTPError as exc:
            logger.warning("Safe Browsing lookup failed: %s", exc)
            return False


settings = get_settings()
safe_browsing_client = SafeBrowsingClient(settings.safe_browsing_key)
