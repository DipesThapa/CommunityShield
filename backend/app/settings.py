from __future__ import annotations

from functools import lru_cache
from pydantic import BaseSettings, HttpUrl


class Settings(BaseSettings):
    app_name: str = "CommunityShield Backend"
    blacklist_path: str = "app/data/uk_blacklist.json"
    reports_path: str = "app/data/community_reports.json"
    frontend_origin: HttpUrl | None = None
    safe_browsing_key: str | None = None

    class Config:
        env_prefix = "COMMUNITYSHIELD_"


@lru_cache
def get_settings() -> Settings:
    return Settings()
