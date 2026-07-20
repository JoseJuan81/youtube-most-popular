"""Pure scoring math for the niche-opportunity endpoint.

Extracted from `score_niche.py` so the use-case file stays under the
300 LOC cap. No I/O, no datetime, no logging — only arithmetic on
caller-supplied data. Every function here is deterministic and total
over its inputs.

Formula reference (mirrors the PRD for Feature 2):
    demand            = log10(total_results) / log10(1M) * 100
    supply_strength   = min(median_views_per_day / 10_000, 1.0) * 100
    supply_weakness   = 100 - supply_strength
    monetization      = keyword-match (domain.niche.monetization_potential)
    score             = 0.35*demand + 0.40*supply_weakness + 0.25*monetization
    verdict:
        >= 75 → EXPLOITABLE
        >= 55 → PROMISING
        >= 35 → CROWDED
         < 35 → DEAD
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from youtube_trending.domain.models import ChannelId, Video

# ── score weights ───────────────────────────────────────────────────────────

_W_DEMAND: Final = 0.35
_W_SUPPLY_WEAKNESS: Final = 0.40
_W_MONETIZATION: Final = 0.25

# ── verdict thresholds ─────────────────────────────────────────────────────

_THRESHOLD_EXPLOITABLE: Final = 75
_THRESHOLD_PROMISING: Final = 55
_THRESHOLD_CROWDED: Final = 35

# `median_views_per_day` at which supply is considered "saturated":
# 10K views/day for the median top-10 video is the working definition
# of a strong niche.
_SUPPLY_SATURATION_VPD: Final = 10_000

# Number of top videos used for the supply-strength signal.
_TOP_N: Final = 10

# `views_per_subscriber` ceiling — used only for the explanation text
# (`"2 canales pequeños rankean"`).
_SMALL_CHANNEL_THRESHOLD: Final = 50_000


@dataclass(frozen=True, slots=True)
class _SupplyInputs:
    """The slice of video data needed to compute supply-side stats."""

    views_list: tuple[int, ...]
    ages_days: tuple[int, ...]
    views_per_day: tuple[int, ...]


def _age_days(video: Video, *, now: datetime) -> int:
    """Days since upload, clamped to >= 1 to keep `views/day` sane.

    YouTube occasionally returns videos uploaded seconds ago; dividing
    by zero would inflate the per-day rate to infinity. Clamping at 1
    matches the use case spec (`max(age_days, 1)`).
    """
    delta = (now - video.published_at).total_seconds()
    return max(1, int(delta // 86_400))


def compute_supply_inputs(
    videos: tuple[Video, ...],
    *,
    now: datetime,
    top_n: int = _TOP_N,
) -> _SupplyInputs:
    """Slice the top-N videos into the three parallel lists the formula needs.

    Top-N is determined by view_count desc — the same proxy YouTube's
    relevance ranking uses for "popular in this niche".
    """
    top = tuple(sorted(videos, key=lambda v: v.view_count, reverse=True)[:top_n])
    ages = tuple(_age_days(v, now=now) for v in top)
    vpd = tuple(int(v.view_count // age) for v, age in zip(top, ages, strict=True))
    return _SupplyInputs(
        views_list=tuple(v.view_count for v in top),
        ages_days=ages,
        views_per_day=vpd,
    )


def supply_weakness(views_per_day: tuple[int, ...]) -> float:
    """Higher = weaker competition (lower median views/day).

    Saturates at 100 when median_views_per_day == 0 (cold niche) and
    bottoms out at 0 when median_views_per_day >= 10K/day.
    """
    if not views_per_day:
        return 100.0
    median = statistics.median(views_per_day)
    strength = min(median / _SUPPLY_SATURATION_VPD, 1.0) * 100.0
    return max(0.0, 100.0 - strength)


def supply_strength_pct(views_per_day: tuple[int, ...]) -> float:
    """The inverse of `supply_weakness` — exposed for UI surfacing."""
    if not views_per_day:
        return 0.0
    median = statistics.median(views_per_day)
    return min(median / _SUPPLY_SATURATION_VPD, 1.0) * 100.0


def final_score(
    *,
    demand: float,
    supply_weakness_value: float,
    monetization: int,
) -> int:
    """Weighted blend; rounds to the nearest int in [0, 100]."""
    raw = (
        demand * _W_DEMAND
        + supply_weakness_value * _W_SUPPLY_WEAKNESS
        + monetization * _W_MONETIZATION
    )
    return round(min(max(raw, 0.0), 100.0))


def verdict_for(score: int) -> str:
    """Map a 0-100 score to one of the four verdict buckets."""
    if score >= _THRESHOLD_EXPLOITABLE:
        return "EXPLOITABLE"
    if score >= _THRESHOLD_PROMISING:
        return "PROMISING"
    if score >= _THRESHOLD_CROWDED:
        return "CROWDED"
    return "DEAD"


def median_int(values: tuple[int, ...]) -> int:
    """Median over a tuple of ints; `0` for the empty case."""
    if not values:
        return 0
    return int(statistics.median(values))


def aggregate_top_channels(
    videos: tuple[Video, ...],
    *,
    channel_subscribers: dict[ChannelId, int | None],
    channel_titles: dict[ChannelId, str],
    top_n: int = 5,
) -> tuple[tuple[ChannelId, str, int | None, int], ...]:
    """Roll up the top-N most-frequent channels in the result set.

    Returns `(channel_id, title, subscriber_count, video_count)` tuples
    already ordered by frequency desc, then view_count desc.
    """
    counts: dict[ChannelId, int] = {}
    for video in videos:
        counts[video.channel_id] = counts.get(video.channel_id, 0) + 1
    if not counts:
        return ()
    by_frequency = sorted(
        counts.items(),
        key=lambda kv: (kv[1], _channel_total_views(kv[0], videos)),
        reverse=True,
    )[:top_n]
    return tuple(
        (
            cid,
            channel_titles.get(cid, ""),
            channel_subscribers.get(cid),
            count,
        )
        for cid, count in by_frequency
    )


def _channel_total_views(channel_id: ChannelId, videos: tuple[Video, ...]) -> int:
    """Total views across the result set for a single channel.

    Used only as a secondary sort key for `aggregate_top_channels`.
    """
    return sum(v.view_count for v in videos if v.channel_id == channel_id)


def count_small_channels_in_top(
    channels: tuple[tuple[ChannelId, str, int | None, int], ...],
    *,
    threshold: int = _SMALL_CHANNEL_THRESHOLD,
) -> int:
    """How many of the top-N channels have `<= threshold` subscribers.

    Used by `build_explanation` to flag winnable niches.
    """
    return sum(
        1
        for _, _, subs, _ in channels
        if subs is not None and subs <= threshold
    )


def build_explanation(
    *,
    query: str,
    total_results: int,
    median_views: int,
    median_age_days: int,
    small_channel_count: int,
    verdict: str,
) -> str:
    """Human-readable explanation of the score.

    Spanish because the API's primary user is the orchestrator persona,
    which surfaces the response verbatim into a Spanish-locale UI.
    """
    # Demand phrasing. YouTube's `totalResults` is an estimate, so we
    # describe it as "búsquedas estimadas" rather than asserting a fact.
    if total_results >= 1_000_000:
        demand_phrase = f"demanda muy alta ({total_results // 1000}K búsquedas estimadas)"
    elif total_results >= 100_000:
        demand_phrase = f"demanda alta ({total_results // 1000}K búsquedas estimadas)"
    elif total_results >= 10_000:
        demand_phrase = f"demanda moderada ({total_results // 1000}K búsquedas estimadas)"
    elif total_results >= 1_000:
        demand_phrase = f"demanda baja ({total_results:,} búsquedas estimadas)"
    else:
        demand_phrase = "demanda muy baja o nula"

    # Freshness phrasing. Median age > 180 days is the "freshness gap"
    # signal: top videos are stale, so new entrants can rank.
    if median_age_days >= 365:
        freshness_phrase = (
            f"el contenido top tiene {median_age_days // 30} meses de antigüedad media "
            f"— brecha de freshness muy marcada"
        )
    elif median_age_days >= 180:
        freshness_phrase = (
            f"el contenido top tiene {median_age_days // 30} meses de antigüedad media "
            f"— brecha de freshness detectable"
        )
    else:
        freshness_phrase = (
            f"el contenido top es reciente ({median_age_days} días de antigüedad media)"
        )

    # Small-channel phrasing.
    if small_channel_count >= 2:
        small_phrase = (
            f"{small_channel_count} canales pequeños (<50K subs) rankean en el top "
            f"— nicho explotable para vídeos fresh sobre subtemas no cubiertos"
        )
    elif small_channel_count == 1:
        small_phrase = (
            "1 canal pequeño (<50K subs) rankea en el top — señal débil de "
            "nicho explotable"
        )
    else:
        small_phrase = (
            "los canales top son grandes (>50K subs) — difícil rankear sin "
            "producción de calidad profesional"
        )

    return (
        f"Query '{query}': {demand_phrase}; {freshness_phrase}. {small_phrase}. "
        f"Verdicto: {verdict}."
    )


__all__ = [
    "aggregate_top_channels",
    "build_explanation",
    "compute_supply_inputs",
    "count_small_channels_in_top",
    "final_score",
    "median_int",
    "supply_strength_pct",
    "supply_weakness",
    "verdict_for",
]
