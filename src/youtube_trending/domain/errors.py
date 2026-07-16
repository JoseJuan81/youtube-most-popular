"""Domain errors.

Each error has a stable `code` (snake-case string identifier) used by the API
error contract, plus an HTTP status hint. The API layer (Phase 4) maps
`DomainError` → HTTP response with these fields.

Note: we use plain classes (not `@dataclass(frozen=True)`) because frozen
dataclasses clash with Python's exception machinery — pytest sets
`__traceback__` on caught exceptions, which frozen dataclasses reject.
"""

from __future__ import annotations

from typing import Any, Final

# ── Stable error codes (PRD §9.4) ──────────────────────────────────────────

INVALID_REGION: Final = "INVALID_REGION"
INVALID_LANGUAGE: Final = "INVALID_LANGUAGE"
INVALID_PAGE: Final = "INVALID_PAGE"
YOUTUBE_API_KEY_MISSING: Final = "YOUTUBE_API_KEY_MISSING"
YOUTUBE_QUOTA_EXCEEDED: Final = "YOUTUBE_QUOTA_EXCEEDED"
YOUTUBE_NETWORK_ERROR: Final = "YOUTUBE_NETWORK_ERROR"
YOUTUBE_PARSE_ERROR: Final = "YOUTUBE_PARSE_ERROR"
INTERNAL_ERROR: Final = "INTERNAL_ERROR"


class DomainError(Exception):
    """Base class for every error raised by the domain or the application.

    Subclasses set `code` (stable identifier) and `http_status` (response
    code the API layer should return). `details` is an optional dict for
    extra context the client might want.
    """

    code: str = INTERNAL_ERROR
    http_status: int = 500

    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details: dict[str, Any] = details if details is not None else {}

    def __str__(self) -> str:
        return f"[{self.code}] {self.message}"


# ── Validation errors (HTTP 400) ───────────────────────────────────────────


class InvalidRegionError(DomainError):
    """Region code is not a valid ISO 3166-1 alpha-2."""

    code = INVALID_REGION
    http_status = 400

    def __init__(self, value: object) -> None:
        super().__init__(
            message=f"Invalid region code: {value!r}. Expected ISO 3166-1 alpha-2 (e.g. 'ES').",
            details={"value": value},
        )


class InvalidLanguageError(DomainError):
    """Language code is not a valid ISO 639-1 (2-letter) code."""

    code = INVALID_LANGUAGE
    http_status = 400

    def __init__(self, value: object) -> None:
        super().__init__(
            message=f"Invalid language code: {value!r}. Expected ISO 639-1 (e.g. 'es').",
            details={"value": value},
        )


class InvalidPageError(DomainError):
    """Pagination parameters are out of range."""

    code = INVALID_PAGE
    http_status = 400

    def __init__(self, page: int, page_size: int, page_size_max: int) -> None:
        super().__init__(
            message=(
                f"Invalid pagination: page={page}, page_size={page_size}. "
                f"page must be >= 1 and page_size must be in [1, {page_size_max}]."
            ),
            details={"page": page, "page_size": page_size, "page_size_max": page_size_max},
        )


# ── YouTube / infrastructure errors (HTTP 502/503) ─────────────────────────


class YouTubeApiKeyMissingError(DomainError):
    """The YOUTUBE_API_KEY env var is not set."""

    code = YOUTUBE_API_KEY_MISSING
    http_status = 503

    def __init__(self) -> None:
        super().__init__(
            message=(
                "YOUTUBE_API_KEY is not configured. "
                "Set it in your .env file. See README §'How to get the API key'."
            ),
        )


class YouTubeQuotaExceededError(DomainError):
    """The YouTube Data API v3 daily quota has been exhausted."""

    code = YOUTUBE_QUOTA_EXCEEDED
    http_status = 503

    def __init__(self) -> None:
        super().__init__(
            message=(
                "YouTube Data API v3 daily quota exceeded (10,000 units/day). "
                "The cache will continue serving stale data until tomorrow (UTC)."
            ),
        )


class YouTubeNetworkError(DomainError):
    """Network call to YouTube failed (timeout, DNS, connection error)."""

    code = YOUTUBE_NETWORK_ERROR
    http_status = 502

    def __init__(self, cause: str) -> None:
        super().__init__(
            message=f"Network error while contacting YouTube Data API: {cause}",
            details={"cause": cause},
        )


class YouTubeParseError(DomainError):
    """The YouTube API returned a payload we cannot parse."""

    code = YOUTUBE_PARSE_ERROR
    http_status = 502

    def __init__(self, reason: str) -> None:
        super().__init__(
            message=f"Failed to parse YouTube API response: {reason}",
            details={"reason": reason},
        )


__all__ = [
    "INTERNAL_ERROR",
    "INVALID_LANGUAGE",
    "INVALID_PAGE",
    "INVALID_REGION",
    "YOUTUBE_API_KEY_MISSING",
    "YOUTUBE_NETWORK_ERROR",
    "YOUTUBE_PARSE_ERROR",
    "YOUTUBE_QUOTA_EXCEEDED",
    "DomainError",
    "InvalidLanguageError",
    "InvalidPageError",
    "InvalidRegionError",
    "YouTubeApiKeyMissingError",
    "YouTubeNetworkError",
    "YouTubeParseError",
    "YouTubeQuotaExceededError",
]
