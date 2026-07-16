"""VideoRepository port.

The contract the application uses to fetch videos. Adapters implement this
to talk to specific sources (YouTube Data API v3 today; maybe a different
provider or a local fixture store in tests).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from youtube_trending.domain.models import Language, Region, Video


class VideoRepository(Protocol):
    """Abstract source of trending videos.

    Implementations MUST return videos in the order the source provides
    (e.g. YouTube's own trending order). Sorting by `view_count` is the
    application layer's job (see `domain.sorting`).
    """

    async def fetch_trending(
        self,
        region: Region,
        language: Language,
        max_videos: int,
    ) -> list[Video]:
        """Fetch up to `max_videos` trending videos for the given region/language.

        Parameters
        ----------
        region:
            ISO 3166-1 alpha-2 region code (already validated).
        language:
            ISO 639-1 language code (already validated).
        max_videos:
            Upper bound on the number of videos to return. Implementations
            may return fewer if the source has fewer trending items.

        Raises
        ------
        YouTubeApiKeyMissingError
            When the underlying source requires an API key and it is not set.
        YouTubeQuotaExceededError
            When the source's daily quota is exhausted.
        YouTubeNetworkError
            When the network call to the source fails.
        YouTubeParseError
            When the response cannot be parsed into `Video` objects.
        """
        ...


__all__ = ["VideoRepository"]
