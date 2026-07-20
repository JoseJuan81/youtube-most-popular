"""Application settings loaded from environment via pydantic-settings.

All configuration flows through this module. Importing code never reads
os.environ directly. Validation happens once at startup, so the rest of the
app can trust its inputs.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration. All fields come from env vars or .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # YouTube Data API v3
    youtube_api_key: str | None = Field(
        default=None,
        description="YouTube Data API v3 key. If missing, endpoints return 503.",
    )
    youtube_region: str = Field(
        default="ES",
        description="ISO 3166-1 alpha-2 region code.",
        min_length=2,
        max_length=2,
    )
    youtube_language: str = Field(
        default="es",
        description="ISO 639-1 language code.",
        min_length=2,
        max_length=5,
    )
    youtube_fetch_pages: int = Field(
        default=5,
        description="Number of YouTube API pages to fetch on cache miss (50 videos each).",
        ge=1,
        le=20,
    )

    # API
    api_default_page_size: int = Field(
        default=25,
        description="Default page size for the internal API.",
        ge=1,
        le=50,
    )

    # Cache
    cache_ttl_seconds: int = Field(
        default=3600,
        description="Cache time-to-live in seconds.",
        ge=1,
    )
    # Shorter TTL for search results — keywords go stale faster than trending
    # charts, but a 15-min window still dedups bursts of identical queries.
    youtube_search_ttl_seconds: int = Field(
        default=900,
        description="Cache TTL for search results, in seconds (default 15 minutes).",
        ge=1,
    )

    # Server
    backend_port: int = Field(
        default=8000,
        ge=1,
        le=65535,
    )
    frontend_origin: str = Field(
        default="http://localhost:5173",
        description="Allowed CORS origin for the frontend dev server.",
    )

    # Logging
    log_level: str = Field(
        default="INFO",
        description="Log level: DEBUG, INFO, WARNING, ERROR.",
    )

    @field_validator("youtube_region")
    @classmethod
    def _validate_region(cls, value: str) -> str:
        """Force region to uppercase ISO 3166-1 alpha-2."""
        normalized = value.upper()
        if not normalized.isalpha() or len(normalized) != 2:
            msg = f"Invalid region code: {value!r}. Expected ISO 3166-1 alpha-2 (e.g. ES, US)."
            raise ValueError(msg)
        return normalized

    @field_validator("log_level")
    @classmethod
    def _validate_log_level(cls, value: str) -> str:
        """Normalize log level to upper and validate it is known."""
        normalized = value.upper()
        if normalized not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            msg = f"Invalid log level: {value!r}."
            raise ValueError(msg)
        return normalized


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a process-wide Settings singleton.

    Cached so reading .env happens exactly once. Tests can call
    Settings.model_construct or override env vars and clear the cache.
    """
    return Settings()


def reset_settings_cache() -> None:
    """Clear the settings cache. Intended for tests only."""
    get_settings.cache_clear()
