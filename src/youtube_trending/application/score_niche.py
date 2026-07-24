"""`score_niche` use case.

Orchestrates the niche-opportunity computation:

  1. Validate the query + region + language at the boundary.
  2. Cache hit (fresh) → return cached `NicheScore`.
  3. Cache miss → `repo.fetch_search_for_scoring` returns the enriched
     search results plus `pageInfo.totalResults`.
  4. Compute the four formula inputs:
        - demand            (from `total_results`)
        - supply_weakness   (from top-10 videos' views/day)
        - monetization      (keyword heuristic)
        - top-channels rollup
  5. Blend → final score → verdict → explanation.
  6. Store + return.

All arithmetic lives in `_niche_score_formula.py` so this file stays a
thin orchestrator. The use case is where the cache lives because it's
the only piece of state across calls.
"""

from __future__ import annotations

from datetime import datetime

from youtube_trending.application._niche_score_formula import (
    aggregate_top_channels,
    build_explanation,
    compute_supply_inputs,
    count_small_channels_in_top,
    final_score,
    median_int,
    supply_weakness,
    verdict_for,
)
from youtube_trending.application._search_videos_helpers import resolve_language, resolve_region
from youtube_trending.application.get_channel_stats import GetChannelStats
from youtube_trending.application.search_videos import normalize_query
from youtube_trending.domain.errors import InvalidQueryError
from youtube_trending.domain.models import (
    ChannelId,
    Language,
    Region,
    Video,
)
from youtube_trending.domain.niche import (
    CachedNicheScore,
    NicheComponents,
    NicheScore,
    TopChannel,
    TopVideoStats,
    demand_component,
    monetization_potential,
)
from youtube_trending.ports.cache import Cache
from youtube_trending.ports.clock import Clock
from youtube_trending.ports.logger import Logger
from youtube_trending.ports.video_repository import VideoRepository

__all__ = ["ScoreNiche"]


# Cap the per-call fetch. YouTube's search.list single page is ≤50; we
# allow the use case to pull up to 50 (one page) so the demand signal
# (totalResults) is accurate while the supply slice is as rich as
# possible. Going beyond one page would double the quota cost without
# materially improving the top-10 view of a niche.
_MAX_VIDEOS: int = 50

# Cache TTL: 12 hours. The score depends on the trending slice of search
# results; a half-day window is the right balance between freshness and
# "user asks the same question twice in a row" dedup.
_DEFAULT_TTL_SECONDS: int = 12 * 60 * 60

# Cap how many distinct channels we enrich with subscriber counts per call.
# `aggregate_top_channels` returns at most 5, but each video carries a
# channel_id, so the top-of-search can have more — we cap at the same
# batch YouTube's `channels.list?maxResults=50` accepts. Real queries
# typically have ≤30 unique channels in the top 50 videos.
_CHANNEL_STATS_CAP: int = 50


class ScoreNiche:
    """Read-through cached niche-opportunity score for a free-form query."""

    def __init__(
        self,
        *,
        repo: VideoRepository,
        cache: Cache,
        clock: Clock,
        logger: Logger,
        channel_stats_uc: GetChannelStats,
        cache_ttl_seconds: int = _DEFAULT_TTL_SECONDS,
        youtube_language: str,
        max_videos: int = _MAX_VIDEOS,
    ) -> None:
        self._repo = repo
        self._cache = cache
        self._clock = clock
        self._logger = logger
        self._channel_stats_uc = channel_stats_uc
        self._cache_ttl_seconds = cache_ttl_seconds
        self._default_language = youtube_language
        self._max_videos = max_videos

    async def __call__(
        self,
        query: str,
        region: str | None,
        language: str | None,
    ) -> NicheScore:
        normalized = self._normalize_query(query)
        region_typed = resolve_region(region)
        language_typed = resolve_language(language, self._default_language)

        key = self._cache_key(normalized, region_typed, language_typed)
        cached = self._cache.get(key)
        if cached is not None and isinstance(cached, CachedNicheScore) and cached.is_fresh(self._clock.now()):
            self._logger.info(
                "niches.score.cache_hit",
                query=normalized,
                region=region_typed,
                language=language_typed,
            )
            return cached.score

        score = await self._compute_and_store(
            normalized, region_typed, language_typed, key
        )
        return score

    async def _compute_and_store(
        self,
        query: str,
        region: Region | None,
        language: Language,
        key: str,
    ) -> NicheScore:
        self._logger.info(
            "niches.score.cache_miss",
            query=query,
            region=region,
            language=language,
        )
        result = await self._repo.fetch_search_for_scoring(
            query=query,
            region=region,
            language=language,
            max_videos=self._max_videos,
        )
        # Enrich top channels with subscriber counts so the response can
        # surface "Canales líderes" properly. We dedupe channels from the
        # search slice and let `GetChannelStats` apply its own cache so a
        # repeat query (or a query that overlaps with another niche)
        # doesn't burn an extra `channels.list` quota call. Limited to the
        # top `_CHANNEL_STATS_CAP` ids to match YouTube's
        # `channels.list?maxResults=50` cap.
        channel_subscribers = await self._fetch_channel_subscribers(
            result.videos, limit=_CHANNEL_STATS_CAP
        )
        now = self._clock.now()
        score = compute_niche_score(
            query=query,
            region=region,
            language=language,
            videos=result.videos,
            total_results_youtube=result.total_results_youtube,
            channel_subscribers=channel_subscribers,
            now=now,
        )
        entry = CachedNicheScore(
            score=score,
            fetched_at=now,
            ttl_seconds=self._cache_ttl_seconds,
        )
        self._cache.set(key, entry)
        return score

    async def _fetch_channel_subscribers(
        self,
        videos: tuple[Video, ...],
        *,
        limit: int,
    ) -> dict[ChannelId, int | None]:
        """Dedupe channels from the search slice and resolve subscriber counts.

        Returns a `channel_id → subscriber_count` map missing entries for
        channels the niche-scoring aggregator won't need (i.e. any channel
        beyond the `limit` most-frequent ids, since `aggregate_top_channels`
        only consumes the top-N frequencies anyway).

        On error (quota, network, etc.) we swallow and return `{}` so the
        score still renders with `subscriber_count=None` — the niche signal
        itself (demand/supply/monetization) doesn't depend on this.
        """
        frequencies: dict[ChannelId, int] = {}
        for video in videos:
            frequencies[video.channel_id] = frequencies.get(video.channel_id, 0) + 1
        if not frequencies:
            return {}
        ranked = sorted(
            frequencies.items(),
            key=lambda kv: kv[1],
            reverse=True,
        )
        chosen = [cid for cid, _ in ranked[:limit]]
        try:
            stats = await self._channel_stats_uc(ids=chosen)
        except Exception as exc:  # noqa: BLE001 — degrade gracefully
            self._logger.warning(
                "niches.score.channel_stats_failed",
                error=type(exc).__name__,
                detail=str(exc),
            )
            return {}
        return {s.id: s.subscriber_count for s in stats}

    @staticmethod
    def _normalize_query(query: str) -> str:
        """Validate the raw query; reject empty/whitespace."""
        normalized = normalize_query(query)
        if not normalized:
            raise InvalidQueryError(query)
        return normalized

    def _cache_key(
        self,
        query: str,
        region: Region | None,
        language: Language,
    ) -> str:
        region_part = region if region is not None else "GLOBAL"
        return f"niche_score:{query}:{region_part}:{language}:{self._max_videos}"


def compute_niche_score(
    *,
    query: str,
    region: Region | None,
    language: Language,
    videos: tuple[Video, ...],
    total_results_youtube: int,
    now: datetime,
    channel_subscribers: dict[ChannelId, int | None] | None = None,
) -> NicheScore:
    """Build the full `NicheScore` from raw inputs."""
    if not videos:
        return NicheScore(
            query=query,
            region=region,
            language=language,
            n_results=0,
            total_results_youtube=total_results_youtube,
            score=0,
            verdict="DEAD",
            components=NicheComponents(
                demand=0.0,
                supply_weakness=0.0,
                monetization_potential=float(monetization_potential(query)),
            ),
            top_channels=(),
            top_video_stats=TopVideoStats(
                median_views=0,
                median_age_days=0,
                median_views_per_day=0,
                oldest_video_age_days=0,
                newest_video_age_days=0,
            ),
            explanation=build_explanation(
                query=query,
                total_results=0,
                median_views=0,
                median_age_days=0,
                small_channel_count=0,
                verdict="DEAD",
            ),
        )

    demand = demand_component(total_results_youtube)
    supply = compute_supply_inputs(videos, now=now)
    supply_weak = supply_weakness(supply.views_per_day)
    monetization = monetization_potential(query)
    score = final_score(
        demand=demand,
        supply_weakness_value=supply_weak,
        monetization=monetization,
    )
    verdict = verdict_for(score)

    channel_titles = _build_channel_titles(videos)
    channels = aggregate_top_channels(
        videos,
        channel_subscribers=channel_subscribers or {},
        channel_titles=channel_titles,
    )
    top_channels = tuple(
        TopChannel(
            id=cid,
            title=title,
            subscriber_count=subs,
            video_count_in_results=count,
        )
        for cid, title, subs, count in channels
    )
    small_channel_count = count_small_channels_in_top(channels)

    top_stats = TopVideoStats(
        median_views=median_int(supply.views_list),
        median_age_days=median_int(supply.ages_days),
        median_views_per_day=median_int(supply.views_per_day),
        oldest_video_age_days=max(supply.ages_days) if supply.ages_days else 0,
        newest_video_age_days=min(supply.ages_days) if supply.ages_days else 0,
    )
    explanation = build_explanation(
        query=query,
        total_results=total_results_youtube,
        median_views=top_stats.median_views,
        median_age_days=top_stats.median_age_days,
        small_channel_count=small_channel_count,
        verdict=verdict,
    )

    return NicheScore(
        query=query,
        region=region,
        language=language,
        n_results=len(videos),
        total_results_youtube=total_results_youtube,
        score=score,
        verdict=verdict,
        components=NicheComponents(
            demand=round(demand, 2),
            supply_weakness=round(supply_weak, 2),
            monetization_potential=float(monetization),
        ),
        top_channels=top_channels,
        top_video_stats=top_stats,
        explanation=explanation,
    )


def _build_channel_titles(videos: tuple[Video, ...]) -> dict[ChannelId, str]:
    """`channel_id → title` map derived from the video list.

    Used only when the niche rollup needs to display a channel name;
    the score already has `channel_title` per video but not per
    channel, so we collapse them here.
    """
    titles: dict[ChannelId, str] = {}
    for v in videos:
        titles.setdefault(v.channel_id, v.channel_title)
    return titles
