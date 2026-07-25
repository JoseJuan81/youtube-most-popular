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
INVALID_CHANNEL: Final = "INVALID_CHANNEL"
INVALID_QUERY: Final = "INVALID_QUERY"
INVALID_DATE_RANGE: Final = "INVALID_DATE_RANGE"
INVALID_TOPIC: Final = "INVALID_TOPIC"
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


class InvalidChannelError(DomainError):
    """Channel id is not a valid YouTube channel id.

    YouTube channel ids are 24 characters and start with `UC`.
    """

    code = INVALID_CHANNEL
    http_status = 400

    def __init__(self, value: object) -> None:
        super().__init__(
            message=(
                f"Invalid channel id: {value!r}. "
                "Expected a 24-char id starting with 'UC' (e.g. 'UC_x5XG1OV2P6uZZ5FSM9Ttw')."
            ),
            details={"value": value},
        )


class InvalidTopicError(DomainError):
    """Topic id is not a valid YouTube topic id.

    Accepts any non-empty string starting with `/` and containing at least
    one extra path segment — e.g. `/m/05zjc` (Gaming), `/m/04rlf` (Music).
    YouTube's documented format is `/m/<id>` but they reserve the right to
    add prefixes under the same hierarchy, so we stay loose to avoid
    rejecting a future-valid id.
    """

    code = INVALID_TOPIC
    http_status = 400

    def __init__(self, value: object) -> None:
        super().__init__(
            message=(
                f"Invalid topic id: {value!r}. "
                "Expected a non-empty path-like id (e.g. '/m/05zjc' for Gaming)."
            ),
            details={"value": value},
        )


class InvalidQueryError(DomainError):
    """Search query is empty or whitespace-only.

    Distinguishes the search-specific validation from the generic
    `INVALID_CHANNEL` / `INVALID_REGION` family. Over-long queries are
    silently truncated by the use case, not rejected here.
    """

    code = INVALID_QUERY
    http_status = 400

    def __init__(self, value: object) -> None:
        super().__init__(
            message=(
                f"Invalid search query: {value!r}. "
                "Query must be a non-empty, non-whitespace string."
            ),
            details={"value": value},
        )


class InvalidDateRangeError(DomainError):
    """Date range params are unparseable, or `published_after > published_before`.

    The same error code covers both bad shape (e.g. `published_after=banana`)
    and invalid ordering — the client doesn't need to disambiguate.
    """

    code = INVALID_DATE_RANGE
    http_status = 400

    def __init__(
        self,
        *,
        published_after: object,
        published_before: object,
        reason: str,
    ) -> None:
        super().__init__(
            message=(
                f"Invalid date range: published_after={published_after!r}, "
                f"published_before={published_before!r}. {reason}"
            ),
            details={
                "published_after": str(published_after),
                "published_before": str(published_before),
                "reason": reason,
            },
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

    def __init__(self, cause: str, *, status_code: int | None = None) -> None:
        super().__init__(
            message=f"Network error while contacting YouTube Data API: {cause}",
            details={"cause": cause},
        )
        # The upstream YouTube HTTP status, when known — lets callers special-case
        # e.g. a 404 on `chart=mostPopular` (no chart computed for that
        # category/region combo) as "empty results" instead of a hard failure.
        self.status_code = status_code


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
    "INVALID_CHANNEL",
    "INVALID_DATE_RANGE",
    "INVALID_LANGUAGE",
    "INVALID_PAGE",
    "INVALID_QUERY",
    "INVALID_REGION",
    "YOUTUBE_API_KEY_MISSING",
    "YOUTUBE_NETWORK_ERROR",
    "YOUTUBE_PARSE_ERROR",
    "YOUTUBE_QUOTA_EXCEEDED",
    "DomainError",
    "InvalidChannelError",
    "InvalidDateRangeError",
    "InvalidLanguageError",
    "InvalidPageError",
    "InvalidQueryError",
    "InvalidRegionError",
    "InvalidTopicError",
    "YouTubeApiKeyMissingError",
    "YouTubeNetworkError",
    "YouTubeParseError",
    "YouTubeQuotaExceededError",
]
